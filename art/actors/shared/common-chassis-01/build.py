from pathlib import Path
import bpy, math, json
from mathutils import Vector
from collections import defaultdict
D=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
A=bpy.data.collections.new("COMMON FOOTPRINT | actor"); S.collection.children.link(A)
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
# Front is -Y in Blender. Keel centre is the origin; engine spacers straddle the mid-aft mass.
j=joint
prow=j('Prow_Cassette',(0,-2.12,.17),body)
crown=j('Dorsal_Shell',(0,-.45,.76),body)
aft=j('Aft_Drive_Bridge',(0,2.39,.37),body)
look=j('Sensor_Insert',(0,-3.24,.24),prow)
# Lower and upper center rails, cut-down swept nose profile.
loft('central taper',(0,-3.52,.07),(0,2.68,.24),[(0,.13,.12,.048),(.24,.43,.24,.10),(.49,.75,.36,.17),(.70,.81,.40,.16),(.91,.70,.44,.15),(1,.53,.30,.13)],dark,body,steel)
for side in [-1,1]:
 s=side
 plate('swept upper keel rail',(s*.18,-3.38,.21),(s*.61,2.54,.73),.21,.128,steel,body)
 beam('lower rail',(s*.27,-2.37,-.29),(s*.68,2.43,-.16),.153,.136,steel,body,.044)
 # Open canopy bay is swept rather than a generic cube or ribcage.
 beam('canopy edge',(s*.12,-3.57,.32),(s*.58,-1.11,.94),.101,.082,bone,prow,.036)
 beam('rear canopy edge',(s*.58,-1.11,.94),(s*.55,.10,.85),.110,.089,bone,crown,.032)
 beam('canopy diagonals',(s*.18,-3.42,.27),(s*.50,-1.27,.08),.077,.092,steel,prow,.032)
 plate('forward lower horn',(s*.32,-2.84,-.02),(s*.72,-.90,-.61),.28,.16,dark,prow,r=s*.32)
 # Through-spine triangular load paths with air between centre and nacelles.
 beam('front shoulder spar',(s*.46,-1.37,.37),(s*1.70,-.15,.49),.145,.125,steel,body,.042)
 beam('upper aft shoulder spar',(s*.61,1.60,.72),(s*1.75,.31,.58),.148,.131,bone,body,.045)
 beam('lower extension brace',(s*.47,1.77,-.26),(s*1.60,.52,.37),.122,.110,steel,body,.034)
 # Shoulder, belly lift pod and canted trim fin share the chassis hardpoint.
 tag='Port' if s<0 else 'Starboard'
 g=j(tag+'_Nacelle_Yaw',(s*1.65,.35,.42),body)
 lift=j(tag+'_Lift_Pod',(s*1.82,.52,-.41),g)
 fin=j(tag+'_Ventral_Fin',(s*1.94,1.27,.12),g)
 shell=j(tag+'_Armour_Rail',(s*1.91,.35,.81),g)
 tool=j(tag+'_Utility_Socket',(s*1.59,-.72,.05),g)
 drive=j(tag+'_Aft_Thruster',(s*1.76,2.51,.46),g)
 wing=j(tag+'_Dorsal_Fin',(s*1.32,1.41,.90),body)
 # Actual skeleton ends at the rail lines rather than implying a selected faction shell.
 loft('nacelle spine',(s*1.63,-.91,.28),(s*1.81,2.66,.43),[(0,.20,.22,.07),(.26,.35,.30,.09),(.70,.35,.33,.09),(1,.24,.21,.06)],dark,g,steel)
 for x in [-.19,.19]:
  beam('exposed nacelle longitudinal rail',(s*1.65+x,-.83,.50),(s*1.80+x,2.34,.71),.076,.078,bone,g,.024)
 plate('raised aft rail',(s*1.21,.75,.89),(s*1.51,2.51,1.22),.183,.116,steel,wing)
 for yy in [.10,.54,1.16]:
  beam('outboard crosskey',(s*1.72,yy,.92),(s*2.25,yy+.14,.91),.103,.085,teal,shell,.028)
  beam('end key',(s*2.22,yy,.91),(s*2.32,yy+.16,.94),.058,.10,bone,shell,.021)
 beam('shoulder hinge plate',(s*1.50,-.09,.43),(s*1.85,.69,.46),.29,.23,dark,g,.071)
 beam('top witness plate',(s*1.65,.10,.68),(s*1.84,.61,.69),.23,.081,gold,g,.032)
 # Segmented square thrust mount, not a dressed-up faction nozzle.
 for dx in [-.29,.29]:
  beam('lift pod lateral rail',(s*1.82+dx,.17,-.48),(s*1.82+dx,.87,-.54),.095,.145,steel,lift,.045)
  beam('lift pad key',(s*1.82+dx,.41,-.52),(s*1.82+dx,.70,-.52),.112,.071,teal,lift,.024)
 for yy in [.22,.84]:
  beam('lift end rail',(s*1.48,yy,-.52),(s*2.12,yy,-.58),.084,.083,steel,lift,.025)
 beam('lift mount boss',(s*1.82,.52,-.14),(s*1.82,.60,-.49),.21,.19,dark,lift,.07)
 # Narrow diagonal fin spar with a large but readable negative-space gap.
 plate('ventral fin leading spar',(s*1.85,1.22,.07),(s*2.29,2.22,-.98),.205,.098,bone,fin,r=s*.32)
 beam('ventral fin trailing spar',(s*1.92,1.68,-.11),(s*2.29,2.22,-.98),.088,.099,steel,fin,.028)
 beam('ventral fin collar',(s*1.87,1.16,.13),(s*2.12,1.48,-.16),.17,.16,teal,fin,.045)
 # Fore service socket, stern box mount.
 beam('utility square rail',(s*1.58,-.38,.05),(s*1.68,-1.25,.03),.22,.19,dark,tool,.071)
 beam('utility collar',(s*1.68,-1.16,.03),(s*1.69,-1.29,.03),.205,.173,teal,tool,.07)
 for dx in [-.17,.17]:
  beam('aft drive registration',(s*1.77+dx,2.43,.47),(s*1.79+dx,2.94,.46),.102,.15,steel,drive,.034)
 beam('aft square drive adaptor',(s*1.78,2.48,.49),(s*1.79,2.63,.49),.27,.22,teal,drive,.075)
# Backbone transverse ties: enough structure, not enough to obscure the bare hull cavity.
for y,z,w in [(-1.19,.43,.53),(-.45,.51,.65),(.62,.69,.68),(1.82,.62,.62)]:
 beam('dorsal tie',(-w,y,z),(w,y,z),.073,.070,steel,crown,.023)
for z,w in [(.42,.93),(.72,.74),(.03,.63)]:
 beam('stern cross member',(-w,2.39,z),(w,2.61,z),.128,.093,steel,aft,.045)
beam('sensor cassette',(0,-3.56,.19),(0,-3.23,.32),.164,.125,teal,look,.046)
beam('sensor insertion',(0,-3.63,.20),(0,-3.53,.21),.091,.057,black,look,.020)
for g,(P,F,I) in CPU.items():
 if not F:continue
 m=bpy.data.meshes.new(g+' | geometry');m.from_pydata(P,[],F);m.update();assert not m.validate()
 o=bpy.data.objects.new(g+'__Geometry',m);A.objects.link(o);o.parent=bpy.data.objects[g]
 for a in MS:m.materials.append(a)
 for p,i in zip(m.polygons,I):p.material_index=i;assert not p.use_smooth
# Neutral hardpoint list: no styling-specific shell required for any one faction.
slots={n:{'parent':bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None,'world_blender_xyz':[round(v,3) for v in p]} for n,p in NE.items()}
(D/'hardpoints.json').write_text(json.dumps(slots,indent=2)+'\n')
for n,axis,degs in [('Port_Nacelle_Yaw',2,13),('Starboard_Nacelle_Yaw',2,-13),('Port_Lift_Pod',0,17),('Starboard_Lift_Pod',0,-17),('Port_Ventral_Fin',1,12),('Starboard_Ventral_Fin',1,-12)]:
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
S.render.engine='CYCLES';S.cycles.samples=20;S.cycles.use_denoising=False
S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
C={}
for n,p,t,sz in [('hero',(8,-12,6.2),(0,-.26,.2),9.1),('top',(0,0,15),(0,0,0),9.2),('side',(14,0,.45),(0,-.25,.45),8.1),('front',(0,-15,.40),(0,0,.40),6.4)]:
 d=bpy.data.cameras.new(n);o=stage(n,d,p,t);d.type='ORTHO';d.ortho_scale=sz;C[n]=o
S.camera=C['hero'];S.render.resolution_x=1100;S.render.resolution_y=700
# Unique Blender authoring materials are retained; the GLB has no helper cameras or lights.
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'ASTROMECHA-Shared-Chassis.glb'),use_selection=True,export_yup=True,export_animations=True,export_animation_mode='SCENE')
bpy.ops.wm.save_as_mainfile(filepath=str(D/'ASTROMECHA-Shared-Chassis.blend'),compress=True)
for n,c in C.items():
 S.camera=c;S.render.resolution_percentage=100 if n=='hero' else 56
 S.render.filepath=str(D/(n+'.png'));bpy.ops.render.render(write_still=True)
