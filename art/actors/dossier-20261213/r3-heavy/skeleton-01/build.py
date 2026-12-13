from pathlib import Path
import bpy, math, json
from mathutils import Vector
from collections import defaultdict
D=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
A=bpy.data.collections.new("HEAVY ROW 3 | actor"); S.collection.children.link(A)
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
# Broad swept workframe, independently pinned underslung arm chains.
prow=joint('Fore_Face_Seat',(0,-1.23,.28),body)
upper=joint('Dorsal_Load_Deck',(0,.31,.48),body)
aft=joint('Aft_Pack_Bridge',(0,1.26,.27),body)
belly=joint('Ventral_Core_Seat',(0,.10,-.47),body)
loft('deep center torsion box',(0,-1.35,.20),(0,1.42,.12),[(0,.34,.22,.07),(.27,.59,.32,.11),(.70,.58,.33,.095),(1,.36,.24,.07)],dark,body,steel)
beam('heavy transom',(-1.22,.78,.25),(1.22,.78,.25),.21,.185,steel,body,.075)
beam('upper load deck',(0,-.63,.43),(0,.91,.49),.40,.13,steel,upper,.055)
beam('aft spine',(0,.87,.29),(0,1.39,.30),.36,.17,bone,aft,.073)
beam('shallow center core',(0,-.44,-.32),(0,.64,-.47),.36,.13,steel,belly,.050)
beam('prow interface',(0,-1.40,.24),(0,-1.09,.27),.32,.23,teal,prow,.065)
for s in [-1,1]:
 tag='Port' if s<0 else 'Starboard'
 sh=(s*.94,-.59,-.08); el=(s*1.11,-1.03,-.74); wr=(s*1.18,-1.61,-1.01)
 shoulder=joint(tag+'_Arm_Swing',sh,body)
 elbow=joint(tag+'_Elbow',el,shoulder)
 tip=joint(tag+'_Tool_Seat',wr,elbow)
 d=joint(tag+'_Cheek_Shell',(s*.78,-.79,.36),body)
 bp=joint(tag+'_Backpack_Socket',(s*1.09,.82,.28),body)
 pod=joint(tag+'_Lift_Gimbal',(s*.65,.30,-.49),body)
 beam('forward load yoke',(s*.34,-.78,.26),(s*1.18,-.55,.24),.22,.19,bone,body,.081)
 beam('swept long root',(s*.83,-.65,.28),(s*1.10,.92,.27),.18,.161,steel,body,.062)
 beam('aft oblique strut',(s*.52,.28,.35),(s*.98,.78,.41),.115,.11,steel,body,.046)
 beam('cheek attachment backbone',(s*.77,-1.00,.35),(s*.79,-.45,.37),.185,.11,teal,d,.040)
 beam('high rear pack key',(s*1.07,.63,.28),(s*1.25,1.13,.31),.165,.13,teal,bp,.053)
 beam('support at shoulder',(s*.94,-.58,.29),sh,.183,.164,steel,body,.075)
 beam('arm box housing',(s*.79,-.59,-.075),(s*1.15,-.61,-.075),.171,.170,bone,shoulder,.065)
 loft('upper reach',sh,el,[(0,.185,.18,.052),(.25,.18,.14,.05),(.75,.14,.118,.042),(1,.14,.14,.05)],steel,shoulder,iv2)
 beam('upper side spar',(s*1.08,-.58,-.19),(s*1.23,-.99,-.69),.082,.092,bone,shoulder,.024)
 beam('square elbow journal',(s*.94,-1.03,-.74),(s*1.28,-1.03,-.74),.146,.144,dark,elbow,.050)
 loft('lower reach',el,wr,[(0,.171,.155,.055),(.46,.165,.13,.046),(1,.11,.095,.030)],steel,elbow,iv2)
 beam('tip collar',(s*1.18,-1.54,-.97),(s*1.19,-1.70,-1.07),.139,.117,teal,tip,.043)
 beam('lift bridge',(s*.48,.24,-.18),(s*.65,.30,-.54),.18,.157,steel,body,.053)
 beam('lower thrust box',(s*.65,.30,-.48),(s*.66,.38,-.87),.224,.247,bone,pod,.085)
 beam('mechanical thrust socket',(s*.65,.39,-.82),(s*.65,.40,-.94),.168,.188,dark,pod,.063)
for g,(P,F,I) in CPU.items():
 if not F:continue
 m=bpy.data.meshes.new(g+' | geometry');m.from_pydata(P,[],F);m.update();assert not m.validate()
 o=bpy.data.objects.new(g+'__Geometry',m);A.objects.link(o);o.parent=bpy.data.objects[g]
 for a in MS:m.materials.append(a)
 for p,i in zip(m.polygons,I):p.material_index=i;assert not p.use_smooth
# Neutral hardpoint list: no styling-specific shell required for any one faction.
slots={n:{'parent':bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None,'world_blender_xyz':[round(v,3) for v in p],'local_translate_blender_xyz':[round(v,3) for v in bpy.data.objects[n].location],'local_rotation':[0,0,0],'local_scale':[1,1,1],'side':('port' if n.startswith('Port') else 'starboard' if n.startswith('Starboard') else 'center')} for n,p in NE.items()}
(D/'hardpoints.json').write_text(json.dumps(slots,indent=2)+'\n')
for n,axis,degs in [(s+'_'+joint,axis,deg * sign) for s,sign in [('Port',1),('Starboard',-1)] for joint,axis,deg in [('Arm_Swing',2,14),('Elbow',0,18),('Lift_Gimbal',0,12)]]:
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
S.render.engine='CYCLES';S.cycles.samples=22;S.cycles.use_denoising=False
S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
C={}
for n,p,t,sz in [('hero',(6,-8,5.6),(0,-.16,-.12),5.55),('front',(0,-13,-.03),(0,0,-.03),3.3),('side',(14,0,-.03),(0,-.06,-.03),4.0),('rear',(0,15,-.03),(0,0,-.03),3.3),('top',(0,-.001,16),(0,-.12,0),5.45)]:
 d=bpy.data.cameras.new(n);o=stage(n,d,p,t);d.type='ORTHO';d.ortho_scale=sz;C[n]=o
S.camera=C['hero'];S.render.resolution_x=1100;S.render.resolution_y=700
# Unique Blender authoring materials are retained; the GLB has no helper cameras or lights.
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'Dossier-R3-Heavy-Skeleton.glb'),use_selection=True,export_yup=True,export_animations=True,export_animation_mode='SCENE')
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Dossier-R3-Heavy-Skeleton.blend'),compress=True)
for n,c in C.items():
 S.camera=c;S.render.resolution_percentage=100 if n=='hero' else 56
 S.render.filepath=str(D/(n+'.png'));bpy.ops.render.render(write_still=True)
