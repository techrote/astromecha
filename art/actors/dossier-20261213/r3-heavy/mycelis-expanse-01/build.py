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
from hashlib import sha256
core=D/'Dossier-R3-Heavy-Skeleton.glb'
assert sha256(core.read_bytes()).hexdigest()=='bbd046d30fe86a060ffe6b65ede2e5f1eef58b6373fbe957b2f2aedce67ceda3'
H=json.loads((D/'hardpoints.json').read_text())
A.name='MYCELIS EXPANSE / body kit 01'
bpy.data.objects.remove(body,do_unlink=True);bpy.data.objects.remove(root,do_unlink=True);NE.clear()
root=joint('Mycelis_Expanse_Body_Kit',(0,0,0))
swatches=[(.55,.34,.27),(.37,.218,.220),(.43,.46,.22),(.22,.28,.12),(.094,.105,.085),(.39,.35,.235),(.015,.034,.020),(.40,.58,.16),(.50,.38,.23),(.54,.91,.14)]
def image(name,colors):
 im=bpy.data.images.new(name,64,8,alpha=False);im.colorspace_settings.name='sRGB';im.pixels.foreach_set([v for y in range(8) for x in range(64) for v in (*colors[min(x//6,9)],1)]);im.pack();return im
imgs=[image('Mycelis | armoured palette',swatches),image('Mycelis | vent glow',[(0,0,0)]*7+[(.52,.78,.12),(0,0,0),(.63,.96,.14)])]
M=bpy.data.materials.new('Mycelis | opaque material atlas');M.use_nodes=True
P=M.node_tree.nodes.get('Principled BSDF');P.inputs['Metallic'].default_value=.23;P.inputs['Roughness'].default_value=.61;P.inputs['Emission Strength'].default_value=.73
for im,dest in zip(imgs,['Base Color','Emission Color']):
 n=M.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;n.interpolation='Closest';M.node_tree.links.new(n.outputs['Color'],P.inputs[dest])
W={}
def anchor(n):
 if n not in W:W[n]=joint('Kit__'+n,H[n]['world_blender_xyz'],root)
 return W[n]
def bar(n,a,b,w,h,m,g,c=0):
 beam(n,a,b,w,h,m,g,c)
def panel(n,a,b,w,h,g,m=bone,trim=iv2):
 c=min(w*.24,h*.48)
 loft(n,a,b,[(0,w*.51,h*.71,c*.6),(.27,w,h,c),(.74,w*.91,h*.72,c*.84),(1,w*.57,h*.53,c*.69)],m,g,trim)
def vent(n,p,width,g,s=0):
 x,y,z=p
 beam(n,(x-width,y,z),(x+width,y,z),.077,.074,black,g,.025)
 for j in [-2,-1,0,1,2]:
  cx=x+j*width*.32
  beam('warm service slit',(cx-width*.118,y-.064,z),(cx+width*.118,y-.064,z),.023,.036,amber if j%2 else white,g,.008)
def shard(p,angle,w,d,h,g,main=bone,side=iv2):
 # Irregular pentagonal perimeter, flat triangles around a biased ridge.
 p=V(p); X=V((math.cos(angle),math.sin(angle),0));Y=V((-math.sin(angle),math.cos(angle),0));Z=V((0,0,1))
 outline=[(-.53,-.83),(.29,-1),(.92,-.42),(1,.35),(.39,.96),(-.57,.76),(-1,.09)]
 pts=[p+X*(u*w)+Y*(v*d) for u,v in outline]
 pts+= [q-Z*(.12*h) for q in pts]
 pts += [p-X*(.12*w)-Y*(.22*d)+Z*h,p+X*(.19*w)+Y*(.42*d)+Z*(.57*h)]
 ff=[(0,1,14),(1,2,14),(2,3,14),(3,15,14),(3,4,15),(4,5,15),(5,6,15),(6,14,15),(6,0,14)]
 mats=[main,main,side,teal,main,main,side,teal,main]
 for i in range(7):
  j=(i+1)%7;ff.append((i,i+7,j+7,j));mats.append(side)
 ff.append(tuple(reversed(range(7,14))));mats.append(dark)
 part('folded asymmetrical shield',pts,ff,mats,g)
def pod(n,a,b,w,h,g):
 # Flat-sided irregular canister and visible lime wedges; no round forms.
 loft(n,a,b,[(0,w*.55,h*.5,w*.12),(.22,w,h,w*.26),(.65,w*.86,h*.8,w*.19),(1,w*.58,h*.53,w*.11)],t2,g,dark,roll=.28)
 a,b=V(a),V(b)
 c=a.lerp(b,.28)
 loft('green resin indicator',a-(b-a)*.05,c,[(0,w*.43,h*.41,w*.06),(1,w*.67,h*.63,w*.08)],white,g,amber,roll=.28)
def vein(n,aa,bb,g):
 a,b=V(aa),V(bb);beam(n,a,b,.033,.029,teal,g,.012)
def strut(n,a,b,g,w=.08):
 beam(n,a,b,w,w*.77,t2,g,w*.32)
g=anchor('Fore_Face_Seat')
shard((-.05,-1.14,.33),-.26,.57,.62,.29,g,bone,iv2)
shard((.09,-1.37,.36),.11,.38,.39,.21,g,bone,iv2)
strut('tied forward throat',(0,-1.13,.22),(0,-1.55,.24),g,.15)
pod('flat-sided forward soil chamber',(0,-1.63,.21),(0,-1.08,.27),.29,.19,g)
vein('bright ridge marker',(-.21,-1.27,.55),(.022,-1.45,.49),g)
g=anchor('Dorsal_Load_Deck')
shard((-.21,-.015,.58),.07,.72,.69,.29,g,bone,iv2)
shard((.20,.51,.57),-.22,.62,.72,.32,g,iv2,bone)
shard((.01,-.55,.43),.21,.48,.47,.21,g,iv2,bone)
strut('closed carapace seats',(0,.05,.34),(.04,.96,.51),g,.23)
vein('short green fracture on ridge',(-.27,-.07,.83),(-.10,-.29,.69),g)
vein('secondary ridge seam',(.09,.45,.83),(.32,.76,.72),g)
g=anchor('Aft_Pack_Bridge')
shard((.15,1.24,.39),.24,.59,.47,.25,g,iv2,bone)
strut('tall stalk foot',(.32,1.25,.40),(.35,1.26,.96),g,.079)
strut('angled fork A',(.35,1.26,.96),(.56,1.39,1.22),g,.061)
strut('angled fork B',(.35,1.26,.96),(.11,1.51,1.15),g,.060)
shard((.56,1.39,1.21),.35,.19,.18,.075,g,teal,t2)
shard((.11,1.51,1.14),-.27,.20,.154,.067,g,teal,t2)
g=anchor('Ventral_Core_Seat')
pod('ventral compound cut canister',(0,-.48,-.43),(0,.39,-.53),.32,.23,g)
for s,tag in [(-1,'Port'),(1,'Starboard')]:
 g=anchor(tag+'_Cheek_Shell')
 x=s*(.88 if s<0 else .97);y=-.69 if s<0 else -.59
 strut('growth chamber base mount',NE[g.name],(x,y,.38),g,.16)
 shard((x,y,.43),s*.28,.48 if s<0 else .42,.58,.29 if s<0 else .40,g,bone,iv2)
 shard((x+s*.18,y+.20,.40),s*.52,.34,.42,.21,g,iv2,bone)
 pod('cheek resin reservoir',(x+s*.18,y-.36,.36),(x+s*.08,y+.20,.41),.21,.17,g)
 g=anchor(tag+'_Backpack_Socket')
 x=s*(1.19 if s<0 else 1.30);y=.91 if s<0 else .71
 strut('side growth cluster tether',(s*1.08,.80,.27),(x,y,.29),g,.16)
 pod('side cut-facet growth tank',(x+s*.14,y-.29,.31),(x,y+.41,.43),.28 if s<0 else .35,.25,g)
 shard((x,y+.11,.56),s*.41,.40,.40,.24,g,iv2,bone)
 g=anchor(tag+'_Arm_Swing')
 strut('branching upper chassis conduit',(s*.94,-.63,-.08),(s*1.13,-.98,-.58),g,.105)
 shard((s*1.10,-.87,-.31),s*.05,.22,.29,.17,g,bone,iv2)
 g=anchor(tag+'_Elbow')
 pod('tilted elbow armour',(s*1.17,-1.42,-.89),(s*1.13,-1.00,-.67),.205,.14,g)
 strut('outer two segment tube',(s*1.29,-1.12,-.74),(s*1.29,-1.53,-.94),g,.086)
 shard((s*1.24,-1.23,-.72),-s*.28,.23,.23,.16,g,bone,iv2)
 g=anchor(tag+'_Tool_Seat')
 pod('short nonfunctional sample bay',(s*1.20,-1.88,-1.05),(s*1.19,-1.54,-.95),.142,.125,g)
 for dx in [-.10,.11]:
  strut('plain beveled collection toe',(s*1.19+dx,-1.67,-1.04),(s*1.21+dx,-1.88,-1.16),g,.048)
 g=anchor(tag+'_Lift_Gimbal')
 pod('biocell drive shroud',(s*.64,.12,-.63),(s*.65,.57,-.71),.29,.25,g)
 strut('drive support housing',(s*.65,.31,-.51),(s*.65,.34,-.88),g,.19)
for g,(P,F,I) in CPU.items():
 mesh=bpy.data.meshes.new(g+'__Rigid');mesh.from_pydata(P,[],F);mesh.update();assert not mesh.validate()
 o=bpy.data.objects.new(g+'__Shell',mesh);A.objects.link(o);o.parent=bpy.data.objects[g];mesh.materials.append(M)
 uv=mesh.uv_layers.new(name='Palette')
 for p,i in zip(mesh.polygons,I):
  assert not p.use_smooth
  for li in p.loop_indices:uv.data[li].uv=((i*6+3)/64,.5)
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'Mycelis-Expanse-Kit.glb'),use_selection=True,export_yup=True,export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Mycelis-Expanse-Kit.blend'),compress=True)
bpy.ops.import_scene.gltf(filepath=str(core))
for n,ob in W.items():
 ob.parent=bpy.data.objects[n];ob.location=(0,0,0);ob.rotation_euler=(0,0,0);ob.scale=(1,1,1)
bpy.data.objects.remove(root,do_unlink=True)
bpy.ops.export_scene.gltf(filepath=str(D/'Mycelis-Expanse-Assembled.glb'),export_yup=True,export_animations=False)
def aim(o,p,t):
 o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def stage(n,d,p,t):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);aim(o,p,t);return o
for n,p,e,w,colour in [('key',(3,-5,7),1700,5,(.89,.94,1)),('fill',(-5,-2,5),1000,5,(.83,.90,1)),('rim',(4,6,7),2000,4,(1,.88,.74))]:
 d=bpy.data.lights.new(n,'AREA');d.energy=e;d.size=w;d.color=colour;stage(n,d,p,(0,0,.2))
S.world=bpy.data.worlds.new('Neutral stage');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[1].default_value=.32
S.render.engine='CYCLES';S.cycles.samples=28;S.cycles.use_denoising=False;S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
S.render.resolution_x=1000;S.render.resolution_y=660
for name,p,t,sz in [('hero',(6,-8,4.3),(0,-.34,-.16),6.25),('front',(0,-13,-.03),(0,0,-.05),4.15),('side',(14,0,-.03),(0,-.17,-.05),5.1),('rear',(0,15,-.03),(0,0,-.05),4.15)]:
 d=bpy.data.cameras.new(name);S.camera=stage(name,d,p,t);d.type='ORTHO';d.ortho_scale=sz
 S.render.resolution_percentage=100 if name=='hero' else 55
 S.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)
