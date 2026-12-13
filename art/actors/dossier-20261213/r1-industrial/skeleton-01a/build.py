from pathlib import Path
import bpy, math, json
from mathutils import Vector
from collections import defaultdict
D=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
A=bpy.data.collections.new("INDUSTRIAL ROW 1 | actor"); S.collection.children.link(A)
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
# Compact upright open cab and bridge, long articulated service arms, low paired lift mounts.
cab=joint('Cab_Cradle',(0,-.98,.69),body)
roof=joint('Dorsal_Bridge',(0,.06,1.44),body)
rear=joint('Aft_Loop_Mount',(0,1.56,.78),body)
aux=joint('Ventral_Service',(0,-.39,-.58),body)
loft('lower saddle',(0,-1.47,-.43),(0,1.43,-.14),[(0,.58,.21,.09),(.22,.86,.30,.13),(.63,.91,.31,.13),(1,.59,.22,.10)],dark,body,steel)
for s in [-1,1]:
 tag='Port' if s<0 else 'Starboard'
 a=(s*.65,-1.69,.09); c=(s*.48,-1.22,1.44); d=(s*.70,-.46,1.30); e=(s*.91,-.50,.10)
 for f,t,m in [(a,c,bone),(c,d,steel),(d,e,steel),(a,e,bone)]:
  beam('cab frame',f,t,.105,.10,m,cab,.040)
 beam('shoulder mast',(s*.89,.07,-.19),(s*.97,.10,1.38),.14,.13,steel,body,.051)
 beam('rear brace',(s*.81,1.45,.13),(s*.73,.32,1.31),.13,.14,steel,body,.051)
 beam('inner cheek',(s*.71,-1.35,.09),(s*1.24,.15,.63),.119,.13,dark,body,.043)
 shoulder=joint(tag+'_Shoulder_Yaw',(s*1.14,-.27,.65),body)
 elbow=joint(tag+'_Elbow_Pitch',(s*1.59,-.53,-.25),shoulder)
 tool=joint(tag+'_Tool_Socket',(s*1.77,-1.14,-.91),elbow)
 bank=joint(tag+'_Upper_Box',(s*1.0,.27,1.26),roof)
 skim=joint(tag+'_Side_Bank',(s*1.58,.57,.72),body)
 thrust=joint(tag+'_Lift_Gimbal',(s*.67,.57,-.66),body)
 armeye=joint(tag+'_Armour_Socket',(s*1.16,-.59,.75),shoulder)
 beam('shoulder bridge',(s*.97,-.96,.94),(s*1.54,.63,.86),.18,.16,bone,shoulder,.055)
 beam('shoulder axis',(s*1.00,-.27,.65),(s*1.52,-.27,.65),.23,.22,dark,shoulder,.085)
 for j in [-1,1]:
  beam('upper arm rail',(s*(1.30+j*.14),-.24,.57),(s*(1.61+j*.14),-.49,-.25),.094,.11,steel,shoulder,.033)
  beam('lower arm rail',(s*(1.59+j*.12),-.53,-.25),(s*(1.77+j*.13),-1.08,-.90),.105,.099,bone,elbow,.036)
 beam('elbow faceted hinge',(s*1.37,-.53,-.25),(s*1.80,-.53,-.25),.19,.20,dark,elbow,.069)
 beam('underslung socket',(s*1.76,-1.01,-.82),(s*1.82,-1.32,-1.04),.185,.157,teal,tool,.055)
 beam('shoulder plate key',(s*1.21,-.84,.72),(s*1.34,-.51,.74),.12,.077,gold,armeye,.031)
 for dx in [-.18,.18]:
  beam('upper box socket',(s*1.0+dx,-.05,1.25),(s*1.0+dx,.75,1.29),.108,.107,steel,bank,.034)
 beam('bank socket',(s*1.38,.50,.73),(s*1.78,.80,.75),.18,.11,teal,skim,.043)
 for j in [-1,1]:
  beam('trunnion frame leg',(s*.67+j*.25,.39,-.43),(s*.67+j*.31,.69,-.85),.105,.089,bone,thrust,.031)
 beam('lift stage shroud',(s*.67,.57,-.62),(s*.67,.62,-.97),.29,.30,steel,thrust,.085)
 beam('lift mount face',(s*.67,.60,-.96),(s*.67,.63,-1.05),.23,.24,teal,thrust,.083)
beam('cab upper transom',(-.51,-1.22,1.44),(.51,-1.22,1.44),.08,.098,bone,cab,.035)
beam('cab lower transom',(-.69,-1.69,.09),(.69,-1.69,.09),.102,.098,steel,cab,.040)
for y in [-.48,.46]:
 beam('dorsal link bridge',(-1.04,y,1.33),(1.04,y,1.33),.10,.13,steel,roof,.039)
for z in [.42,.98]:
 beam('aft bridge horizontal',(-.92,1.40,z),(.92,1.40,z),.145,.126,steel,rear,.055)
beam('aft socket floor',(-.58,1.56,.78),(.58,1.56,.78),.18,.18,teal,rear,.07)
# 01a: only the aft support meshes differ. The four beam endpoints
# overlap the pre-existing brace, both crossmembers and socket floor.
for side in [-1,1]:
 beam('aft short rise',(side*.803,1.405,.182),(side*.79,1.40,.985),.108,.102,steel,rear,.037)
 beam('aft socket diagonal',(side*.791,1.40,.595),(side*.492,1.56,.78),.098,.105,steel,rear,.033)
beam('central ventral cassette',(0,-.21,-.48),(0,-.55,-.78),.27,.21,dark,aux,.07)
for g,(P,F,I) in CPU.items():
 if not F:continue
 m=bpy.data.meshes.new(g+' | geometry');m.from_pydata(P,[],F);m.update();assert not m.validate()
 o=bpy.data.objects.new(g+'__Geometry',m);A.objects.link(o);o.parent=bpy.data.objects[g]
 for a in MS:m.materials.append(a)
 for p,i in zip(m.polygons,I):p.material_index=i;assert not p.use_smooth
# Neutral hardpoint list: no styling-specific shell required for any one faction.
slots={n:{'parent':bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None,'world_blender_xyz':[round(v,3) for v in p],'local_translate_blender_xyz':[round(v,3) for v in bpy.data.objects[n].location],'local_rotation':[0,0,0],'local_scale':[1,1,1],'side':('port' if n.startswith('Port') else 'starboard' if n.startswith('Starboard') else 'center')} for n,p in NE.items()}
(D/'hardpoints.json').write_text(json.dumps(slots,indent=2)+'\n')
for n,axis,degs in [('Port_Shoulder_Yaw',2,14),('Starboard_Shoulder_Yaw',2,-14),('Port_Elbow_Pitch',0,18),('Starboard_Elbow_Pitch',0,-18),('Port_Lift_Gimbal',0,11),('Starboard_Lift_Gimbal',0,-11)]:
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
S.render.engine='CYCLES';S.cycles.samples=14;S.cycles.use_denoising=False
S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
C={}
for n,p,t,sz in [('hero',(8,-11,5.0),(0,-.12,.24),6.9),('front',(0,-15,.22),(0,0,.22),5.5),('side',(14,0,.22),(0,-.12,.22),5.5),('rear',(0,15,.22),(0,0,.22),5.5),('aft_detail',(3,8,2.2),(0,1.30,.59),3.22),('aft_side',(12,1.40,.56),(0,1.40,.56),3.05)]:
 d=bpy.data.cameras.new(n);o=stage(n,d,p,t);d.type='ORTHO';d.ortho_scale=sz;C[n]=o
S.camera=C['hero'];S.render.resolution_x=1100;S.render.resolution_y=700
# Unique Blender authoring materials are retained; the GLB has no helper cameras or lights.
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'Dossier-R1-Industrial-Skeleton.glb'),use_selection=True,export_yup=True,export_animations=True,export_animation_mode='SCENE')
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Dossier-R1-Industrial-Skeleton.blend'),compress=True)
for n,c in C.items():
 S.camera=c;S.render.resolution_percentage=100 if n=='hero' else 56
 S.render.filepath=str(D/(n+'.png'));bpy.ops.render.render(write_still=True)
