from pathlib import Path
import bpy, math, json
from mathutils import Vector
from collections import defaultdict
D=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
A=bpy.data.collections.new("MODULAR ROW 2 | actor"); S.collection.children.link(A)
V=Vector
def mat(n,c,m=.45,r=.43,e=0):
 a=bpy.data.materials.new(n); a.diffuse_color=(*c,1);a.use_nodes=True
 p=a.node_tree.nodes.get("Principled BSDF")
 for k,val in [('Base Color',(*c,1)),('Metallic',m),('Roughness',r),('Emission Color',(*c,1)),('Emission Strength',e)]:p.inputs[k].default_value=val
 return a
bone=mat('01 | machined faces',(.30,.34,.38),.53)
iv2=mat('02 | dark facets',(.105,.132,.165),.53)
teal=mat('03 | removable socket collar',(.20,.31,.36),.49)
t2=mat('04 | collar cuts',(.092,.153,.188),.49)
dark=mat('05 | graphite chassis',(.052,.061,.075),.64)
steel=mat('06 | structural spars',(.18,.205,.23),.58)
black=mat('07 | recess',(.013,.019,.025),.22)
amber=mat('08 | no use',(.56,.50,.34),.2)
gold=mat('09 | hardpoint keys',(.43,.295,.143),.54)
white=mat('10 | no use',(.65,.66,.65),.2)
MS=[bone,iv2,teal,t2,dark,steel,black,amber,gold,white]
CPU=defaultdict(lambda:[[],[],[]]); NE= {}
def joint(n,p,parent=None):
 o=bpy.data.objects.new(n,None);A.objects.link(o);o.empty_display_size=.18
 o.parent=parent;o.location=V(p)-(NE[parent.name] if parent else V((0,0,0)));NE[n]=V(p)
 return o
root=joint('Shared_Frame',(0,0,0))
body=joint('Core_Keel',(0,0,0),root)
def part(n,P,F,M,g):
 a,b,c=CPU[g.name]; idx=len(a); a.extend(V(p)-NE[g.name] for p in P); b.extend(tuple(idx+i for i in f) for f in F); c.extend(MS.index(m) for m in M)
def cross(w,h,f):
 return [(-w+f,-h),(w-f,-h),(w,-h+f),(w,h-f),(w-f,h),(-w+f,h),(-w,h-f),(-w,-h+f)] if f else [(-w,-h),(w,-h),(w,h),(-w,h)]
def loft(n,a,b,sections,m,g=body,trim=None,roll=0):
 a,b=V(a),V(b); u=(b-a).normalized();k=V((0,0,1))
 if abs(u.dot(k))>.96:k=V((0,1,0))
 x=u.cross(k).normalized(); y=u.cross(x); x,y=x*math.cos(roll)+y*math.sin(roll), y*math.cos(roll)-x*math.sin(roll)
 P=[]
 for t,w,h,c,*off in sections:
  ox,oy=(off or [0,0]);P.extend(a+(b-a)*t+x*(px+ox)+y*(py+oy) for px,py in cross(w,h,c))
 k=len(P)//len(sections); F=[tuple(reversed(range(k)))]; M=[trim or m]
 for j in range(len(sections)-1):
  z=j*k
  for i in range(k):
   q=(i+1)%k; F.append((z+i,z+q,z+k+q,z+k+i));M.append((trim or m) if k==8 and i%2 else m)
 F.append(tuple(range(len(P)-k,len(P))));M.append(trim or m);part(n,P,F,M,g)
def beam(n,a,b,w,h,m=steel,g=body,f=0):
 loft(n,a,b,[(0,w,h,f),(1,w,h,f)],m,g)
def plate(n,a,b,w,h,m=bone,g=body,split=.23,r=0):
 t=m if m in (steel,dark,black,gold,amber,white) else (iv2 if m in (bone,iv2) else t2)
 c=min(w*.16,h*.46)
 loft(n,a,b,[(0,w*.41,h*.54,c*.46),(split,w,h,c),(.78,w*.81,h*.85,c*.86),(1,w*.25,h*.47,c*.45)],m,g,t,r)
# Compact flat load spine; extension packs may project beyond its rest silhouette.
prow=joint('Fore_Keel_Seat',(0,-1.20,-.08),body)
upper=joint('Dorsal_Pallet',(0,-.08,.32),body)
aft=joint('Aft_Utility_Socket',(0,1.10,.04),body)
ring=joint('Aft_Field_Bridge',(0,1.22,.24),body)
belly=joint('Ventral_Reactor_Seat',(0,.10,-.29),body)
loft('central compressed spar',(0,-1.32,-.09),(0,1.28,-.05),[(0,.22,.10,.047),(.23,.51,.18,.07),(.70,.54,.20,.07),(1,.31,.14,.055)],dark,body,steel)
for s in [-1,1]:
 tag='Port' if s<0 else 'Starboard'
 rail=joint(tag+'_Pallet_Yaw',(s*.76,-.07,.01),body)
 bow=joint(tag+'_Fore_Kit',(s*.77,-.81,.01),rail)
 mid=joint(tag+'_Side_Kit',(s*.99,.03,.05),rail)
 end=joint(tag+'_Aft_Kit',(s*.77,.81,.02),rail)
 lift=joint(tag+'_Lift_Gimbal',(s*.60,.13,-.36),body)
 d=joint(tag+'_Dorsal_Bay',(s*.45,.25,.39),upper)
 beam('box spine long chord',(s*.42,-.99,.09),(s*.45,.95,.19),.112,.092,steel,body,.043)
 beam('box spine diagonal',(s*.39,-.68,.16),(s*.38,.85,-.18),.094,.091,steel,body,.030)
 beam('front yoke',(s*.25,-.56,.0),(s*.82,-.44,.04),.119,.099,bone,body,.047)
 beam('aft yoke',(s*.36,.52,.04),(s*.80,.51,.055),.122,.125,bone,body,.046)
 beam('rail backbone',(s*.74,-.97,.013),(s*.78,.99,.035),.143,.129,dark,rail,.051)
 beam('outer retaining chord',(s*.88,-.77,.17),(s*.92,.80,.17),.075,.070,steel,rail,.028)
 for gy in [-.69,.56]:
  beam('rail collar',(s*.75,gy,.03),(s*.91,gy,.17),.09,.082,steel,rail,.028)
 for obj,pt in [(bow,-.81),(mid,.03),(end,.81)]:
  beam('outboard kit tongue',(s*.73,pt,.035),(s*1.03,pt,.052),.122,.089,teal,obj,.039)
  beam('tongue key',(s*.97,pt-.072,.075),(s*.97,pt+.072,.075),.042,.046,gold,obj,.013)
 beam('dorsal support',(s*.42,.25,.12),(s*.45,.25,.405),.104,.099,steel,upper,.034)
 beam('dorsal mount plate',(s*.45,-.04,.40),(s*.45,.52,.40),.151,.075,teal,d,.036)
 beam('lift hanger',(s*.46,.14,-.09),(s*.60,.13,-.46),.127,.113,steel,body,.045)
 beam('lift cartridge guide',(s*.60,.13,-.34),(s*.60,.14,-.67),.24,.23,bone,lift,.091)
 beam('lift face',(s*.60,.14,-.64),(s*.60,.14,-.73),.186,.176,teal,lift,.070)
 beam('rear field mounting brace',(s*.39,.82,.09),(s*.31,1.21,.25),.11,.091,steel,ring,.044)
beam('detachable ring seat',(-.34,1.21,.25),(.34,1.21,.25),.132,.106,teal,ring,.047)
beam('aft utility bridge',(-.37,1.14,-.02),(.37,1.14,-.02),.128,.121,steel,aft,.038)
for y in [-.53,.23,.75]:
 beam('upper center cross member',(-.44,y,.25),(.44,y,.25),.101,.109,steel,upper,.043)
beam('center upper spine',(0,-.75,.17),(0,.90,.28),.137,.092,dark,upper,.050)
beam('front keel tongue',(0,-1.36,-.09),(0,-.99,-.09),.191,.117,teal,prow,.062)
beam('reactor seat',(0,-.27,-.24),(0,.43,-.29),.28,.114,steel,belly,.056)
for g,(P,F,I) in CPU.items():
 if not F:continue
 m=bpy.data.meshes.new(g+' | geometry');m.from_pydata(P,[],F);m.update();assert not m.validate()
 o=bpy.data.objects.new(g+'__Geometry',m);A.objects.link(o);o.parent=bpy.data.objects[g]
 for a in MS:m.materials.append(a)
 for p,i in zip(m.polygons,I):p.material_index=i;assert not p.use_smooth
# Neutral hardpoint list: no styling-specific shell required for any one faction.
slots={n:{'parent':bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None,'world_blender_xyz':[round(v,3) for v in p],'local_translate_blender_xyz':[round(v,3) for v in bpy.data.objects[n].location],'local_rotation':[0,0,0],'local_scale':[1,1,1],'side':('port' if n.startswith('Port') else 'starboard' if n.startswith('Starboard') else 'center')} for n,p in NE.items()}
(D/'hardpoints.json').write_text(json.dumps(slots,indent=2)+'\n')
for n,axis,degs in [('Port_Pallet_Yaw',2,12),('Starboard_Pallet_Yaw',2,-12),('Port_Lift_Gimbal',0,14),('Starboard_Lift_Gimbal',0,-14)]:
 o=bpy.data.objects[n]
 for f,d in [(1,0),(25,degs),(49,0)]:
  o.rotation_euler[axis]=math.radians(d);o.keyframe_insert('rotation_euler',index=axis,frame=f)
S.frame_start=1;S.frame_end=49;S.frame_set(1)
def aim(o,p,t):
 o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def stage(n,d,p,t):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);aim(o,p,t);return o
L=(('key',(3,-5,7),1650,5,(.89,.94,1)),('fill',(-5,-2,5),1100,5,(.83,.90,1)),('rim',(4,6,7),2200,4,(1,.88,.74)))
for n,p,e,w,colour in L:
 l=bpy.data.lights.new(n,'AREA');l.energy=e;l.size=w;l.color=colour;stage(n,l,p,(0,0,.2))
S.world=bpy.data.worlds.new('Neutral stage');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[1].default_value=.35
S.render.engine='CYCLES';S.cycles.samples=34;S.cycles.use_denoising=False
S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
C={}
for n,p,t,sz in [('hero',(6,-8,5.6),(0,-.10,0),4.7),('front',(0,-13,-.03),(0,0,-.03),3.3),('side',(14,0,-.03),(0,-.06,-.03),4.0),('rear',(0,15,-.03),(0,0,-.03),3.3),('top',(0,-.001,16),(0,0,0),4.2)]:
 d=bpy.data.cameras.new(n);o=stage(n,d,p,t);d.type='ORTHO';d.ortho_scale=sz;C[n]=o
S.camera=C['hero'];S.render.resolution_x=1100;S.render.resolution_y=700
# Unique Blender authoring materials are retained; the GLB has no helper cameras or lights.
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'Dossier-R2-Modular-Skeleton.glb'),use_selection=True,export_yup=True,export_animations=True,export_animation_mode='SCENE')
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Dossier-R2-Modular-Skeleton.blend'),compress=True)
for n,c in C.items():
 S.camera=c;S.render.resolution_percentage=100 if n=='hero' else 56
 S.render.filepath=str(D/(n+'.png'));bpy.ops.render.render(write_still=True)
