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
from hashlib import sha256
core=D/'Dossier-R1-Industrial-Skeleton.glb'
assert sha256(core.read_bytes()).hexdigest()=='2502f2662ac83053ff4ac6fd30a11e5734e1b7f56a87cafbc5224a2094e19eb3'
H=json.loads((D/'hardpoints.json').read_text())
A.name='KETRA SYNDICATE / body kit 01'
bpy.data.objects.remove(body,do_unlink=True);bpy.data.objects.remove(root,do_unlink=True);NE.clear()
root=joint('Ketra_Syndicate_Body_Kit',(0,0,0))
swatches=[(.75,.69,.62),(.22,.22,.24),(.57,.13,.162),(.27,.047,.062),(.067,.069,.075),(.31,.30,.286),(.027,.045,.052),(1,.64,.27),(.40,.28,.238),(1.0,.46,.071)]
def image(name,colors):
 im=bpy.data.images.new(name,64,8,alpha=False);im.colorspace_settings.name='sRGB';im.pixels.foreach_set([v for y in range(8) for x in range(64) for v in (*colors[min(x//6,9)],1)]);im.pack();return im
imgs=[image('Ketra | armoured palette',swatches),image('Ketra | vent glow',[(0,0,0)]*7+[(1,.48,.026),(0,0,0),(1.0,.42,.061)])]
M=bpy.data.materials.new('Ketra | opaque material atlas');M.use_nodes=True
P=M.node_tree.nodes.get('Principled BSDF');P.inputs['Metallic'].default_value=.48;P.inputs['Roughness'].default_value=.48;P.inputs['Emission Strength'].default_value=.73
for im,dest in zip(imgs,['Base Color','Emission Color']):
 n=M.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;n.interpolation='Closest';M.node_tree.links.new(n.outputs['Color'],P.inputs[dest])
W={}
def anchor(n):
 if n not in W:W[n]=joint('Kit__'+n,H[n]['world_blender_xyz'],root)
 return W[n]
def slab(n,a,b,w,h,g,m=teal,edge=t2):
 c=min(w*.15,h*.44)
 loft(n,a,b,[(0,w*.69,h*.64,c*.76),(.20,w,h,c),(.80,w*.91,h*.94,c),(1,w*.70,h*.69,c*.77)],m,g,edge)
def rib(n,a,b,w,h,g,m=steel):
 beam(n,a,b,w,h,m,g,min(w,h)*.23)
def brace(n,a,b,w,h,g,m=steel):
 rib(n,a,b,w,h,g,m)
g=anchor('Cab_Cradle')
loft('long tapered forward spine',(0,-2.13,.43),(0,-.62,.89),[(0,.29,.10,.039),(.20,.45,.18,.064),(.64,.58,.26,.084),(1,.59,.19,.063)],teal,g,t2)
loft('angular recessed cab ribbon',(0,-1.98,.64),(0,-.75,1.34),[(0,.31,.07,.028),(.28,.49,.098,.043),(.77,.47,.115,.054),(1,.36,.095,.041)],black,g,iv2)
for s in [-1,1]:
 rib('long pitched window shoulder',(s*.33,-2.02,.61),(s*.48,-.85,1.26),.082,.082,g,bone)
 rib('under prow black runner',(s*.26,-2.10,.375),(s*.51,-.96,.494),.069,.061,g,dark)
 for j in [0,1]:
  x=s*(.10+.16*j)
  rib('front inset light',(x-.045,-2.115,.485),(x+.045,-2.115,.485),.031,.024,g,amber)
g=anchor('Dorsal_Bridge')
slab('central graphite spine',(0,-.95,1.36),(0,1.24,1.55),.48,.164,g,iv2,dark)
slab('tapered raised red brow',(0,-1.10,1.43),(0,-.24,1.58),.59,.145,g,teal,t2)
for x in [-.22,0,.22]:
 rib('Dorsal traffic lamps',(x-.062,-1.06,1.46),(x+.062,-1.06,1.46),.037,.032,g,amber)
g=anchor('Aft_Loop_Mount')
slab('long rear bridge on stock mount',(0,1.31,.83),(0,2.00,.99),.67,.225,g,iv2,t2)
slab('flat rear cargo knee',(0,1.33,1.08),(0,1.93,1.56),.42,.183,g,t2,dark)
for s in [-1,1]:
 rib('lower bridge truss',(s*.52,1.48,.51),(s*.89,1.83,.93),.114,.096,g,steel)
 rib('rooted asymmetrical aft service spire',(s*.44,1.75,1.24),(s*.52,2.02,2.49 if s>0 else 1.99),.111,.065,g,t2)
 rib('inset straight spire marker',(s*.52,2.017,2.40 if s>0 else 1.90),(s*.52,2.02,2.50 if s>0 else 2.0),.045,.042,g,amber)
slab('raised aft pennant blade showing flat panel',(0,1.34,1.33),(-.15,1.75,2.27),.22,.077,g,teal,t2)
g=anchor('Ventral_Service')
slab('long underbelly utility rail',(0,-1.09,-.55),(0,.65,-.70),.45,.153,g,dark,iv2)
for s in [-1,1]:
 rib('arm gap lower inset rail',(s*.37,-.70,-.59),(s*.37,.39,-.72),.069,.062,g,steel)
for s,T in [(-1,'Port'),(1,'Starboard')]:
 g=anchor(T+'_Armour_Socket')
 slab('red polygon fore cheek',(s*.84,-1.67,.74),(s*1.23,-.18,1.0),.43,.41,g,teal,t2)
 rib('short ivory underside seam',(s*1.10,-1.32,.55),(s*1.45,-.32,.64),.068,.067,g,bone)
 rib('thick inset diagonal cheek frame',(s*1.37,-.95,.82),(s*1.48,-.39,1.15),.038,.068,g,iv2)
 g=anchor(T+'_Upper_Box')
 slab('long upper flanking rail',(s*1.0,-.38,1.38),(s*1.08,1.18,1.64),.32,.171,g,t2,iv2)
 rib('red cap rail',(s*1.16,-.27,1.48),(s*1.27,.96,1.75),.074,.058,g,teal)
 g=anchor(T+'_Side_Bank')
 x=s*1.69; yr=1.95 if s>0 else 1.78
 rib('rooted outboard lateral carrier',(s*1.43,.31,.73),(x,.67,.87),.153,.146,g,steel)
 slab('long external thrust support bank',(x,-.21,.77),(s*1.91,yr,1.06),.36,.274,g,t2,dark)
 slab('protruding red angular tail cap',(s*1.90,yr-.43,1.04),(s*1.91,yr+.22,.92),.35,.287,g,teal,t2)
 for j in range(3):
  y=yr-.88+j*.24
  rib('long side bank dark deep rib',(s*2.01,y,.96),(s*2.025,y+.07,1.20),.041,.038,g,iv2)
 rib('upper amber bank marker',(s*1.81,yr-.11,1.20),(s*2.02,yr-.13,1.20),.047,.043,g,amber)
 g=anchor(T+'_Shoulder_Yaw')
 rib('open upper arm strut',(s*1.16,-.27,.64),(s*1.56,-.51,-.27),.142,.150,g,steel)
 slab('flanged upper hinge panel',(s*1.23,-.34,.61),(s*1.53,-.53,-.093),.217,.157,g,iv2,dark)
 g=anchor(T+'_Elbow_Pitch')
 slab('long forward red arm brace',(s*1.55,-.56,-.21),(s*1.77,-1.36,-.91),.246,.172,g,teal,t2)
 rib('slab external forearm face',(s*1.74,-.68,-.24),(s*1.96,-1.22,-.77),.077,.082,g,bone)
 g=anchor(T+'_Tool_Socket')
 slab('forward nonfunctional cargo fork housing',(s*1.77,-.98,-.89),(s*1.94,-1.66,-1.09),.232,.131,g,iv2,dark)
 for i in [-.103,.103]:
  rib('extended solid fork cap',(s*1.88+i,-1.36,-1.01),(s*1.94+i,-1.90 if s>0 else -1.72,-1.12),.061,.062,g,steel)
 rib('arm end signal notch',(s*1.95-.11,-1.62,-1.075),(s*1.95+.11,-1.62,-1.075),.027,.031,g,amber)
 g=anchor(T+'_Lift_Gimbal')
 loft('downward angular compact thrust stock',(s*.67,.58,-.62),(s*.72,.59,-1.15),[(0,.295,.275,.058),(.42,.34,.31,.07),(1,.20,.19,.049)],iv2,g,t2)
 slab('inset blank amber thrust plane',(s*.72,.59,-1.04),(s*.73,.59,-1.20),.18,.16,g,amber,steel)
for g,(P,F,I) in CPU.items():
 mesh=bpy.data.meshes.new(g+'__Rigid');mesh.from_pydata(P,[],F);mesh.update();assert not mesh.validate()
 o=bpy.data.objects.new(g+'__Shell',mesh);A.objects.link(o);o.parent=bpy.data.objects[g];mesh.materials.append(M)
 uv=mesh.uv_layers.new(name='Palette')
 for p,i in zip(mesh.polygons,I):
  assert not p.use_smooth
  for li in p.loop_indices:uv.data[li].uv=((i*6+3)/64,.5)
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'Ketra-Syndicate-Kit.glb'),use_selection=True,export_yup=True,export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Ketra-Syndicate-Kit.blend'),compress=True)
bpy.ops.import_scene.gltf(filepath=str(core))
for n,ob in W.items():
 ob.parent=bpy.data.objects[n];ob.location=(0,0,0);ob.rotation_euler=(0,0,0);ob.scale=(1,1,1)
bpy.data.objects.remove(root,do_unlink=True)
bpy.ops.export_scene.gltf(filepath=str(D/'Ketra-Syndicate-Assembled.glb'),export_yup=True,export_animations=False)
def aim(o,p,t):
 o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def stage(n,d,p,t):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);aim(o,p,t);return o
for n,p,e,w,colour in [('key',(3,-5,7),1700,5,(.89,.94,1)),('fill',(-5,-2,5),1000,5,(.83,.90,1)),('rim',(4,6,7),2000,4,(1,.88,.74))]:
 d=bpy.data.lights.new(n,'AREA');d.energy=e;d.size=w;d.color=colour;stage(n,d,p,(0,0,.2))
S.world=bpy.data.worlds.new('Neutral stage');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[1].default_value=.32
S.render.engine='CYCLES';S.cycles.samples=28;S.cycles.use_denoising=False;S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
S.render.resolution_x=1000;S.render.resolution_y=770
for name,p,t,sz in [('hero',(7,-10,3.9),(0,.00,.53),6.8),('front',(0,-13,-.03),(0,.12,.60),6.2),('side',(14,0,-.03),(0,.12,.61),6.4),('rear',(0,15,-.03),(0,.12,.60),6.2)]:
 d=bpy.data.cameras.new(name);S.camera=stage(name,d,p,t);d.type='ORTHO';d.ortho_scale=sz
 S.render.resolution_percentage=100 if name=='hero' else 55
 S.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)
