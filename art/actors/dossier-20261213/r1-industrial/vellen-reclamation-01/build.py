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
A.name='VELLEN RECLAMATION / body kit 01'
bpy.data.objects.remove(body,do_unlink=True);bpy.data.objects.remove(root,do_unlink=True);NE.clear()
root=joint('Vellen_Reclamation_Body_Kit',(0,0,0))
swatches=[(.63,.665,.685),(.31,.36,.40),(.91,.49,.067),(.47,.23,.031),(.079,.095,.118),(.24,.303,.354),(.018,.057,.071),(1,.65,.25),(.48,.25,.112),(1.0,.46,.071)]
def image(name,colors):
 im=bpy.data.images.new(name,64,8,alpha=False);im.colorspace_settings.name='sRGB';im.pixels.foreach_set([v for y in range(8) for x in range(64) for v in (*colors[min(x//6,9)],1)]);im.pack();return im
imgs=[image('Vellen | armoured palette',swatches),image('Vellen | vent glow',[(0,0,0)]*7+[(1,.48,.026),(0,0,0),(1.0,.42,.061)])]
M=bpy.data.materials.new('Vellen | opaque material atlas');M.use_nodes=True
P=M.node_tree.nodes.get('Principled BSDF');P.inputs['Metallic'].default_value=.48;P.inputs['Roughness'].default_value=.48;P.inputs['Emission Strength'].default_value=.73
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
def block(n,x,y,z,w,d,h,g,m,f=.04):
 beam(n,(x,y-d,z),(x,y+d,z),w,h,m,g,f)
def slats(x,y,z,g,s):
 for i in range(4):
  beam('side heat slat',(x,y+i*.105,z-.080),(x+s*.018,y+i*.105,z+.083),.024,.030,dark,g,.008)
g=anchor('Cab_Cradle')
block('square cab lower',0,-1.24,.58,.65,.39,.34,g,dark,.10)
loft('stubby window wedge',(0,-1.62,.58),(0,-.84,1.13),[(0,.49,.10,.04),(.25,.62,.138,.066),(.86,.63,.159,.071),(1,.51,.118,.057)],bone,g,iv2)
block('deep windshield bore',0,-1.49,.91,.44,.16,.27,g,black,.071)
for s in [-1,1]:
 beam('amber side bumper',(s*.482,-1.68,.63),(s*.48,-1.57,1.21),.069,.065,teal,g,.021)
 beam('steel outer cheek', (s*.57,-1.66,.57),(s*.66,-1.05,.77),.135,.111,steel,g,.032)
block('straight cab roof',0,-1.14,1.28,.66,.38,.117,g,bone,.047)
block('dark window upper strip',0,-1.64,1.10,.44,.04,.052,g,iv2,.020)
for x in [-.31,-.16,0,.16,.31]:
 block('bar signal',x,-1.708,1.16,.053,.042,.025,g,amber,.010)
block('front solid square bumper',0,-1.67,.41,.60,.104,.095,g,steel,.031)
g=anchor('Dorsal_Bridge')
block('flat machine spine',0,.16,1.49,.48,.76,.12,g,iv2,.046)
block('tail lock plate',0,.62,1.62,.28,.24,.083,g,teal,.023)
g=anchor('Aft_Loop_Mount')
# Compact solid refinery aft cabinet, deliberately no loop.
block('aft flat reclamation chest',0,1.43,.78,.62,.40,.30,g,dark,.108)
block('cut stern shelf',0,1.58,.42,.69,.31,.12,g,steel,.045)
for x in [-.35,0,.35]:
 block('recovery plate',x,1.85,.70,.126,.053,.173,g,iv2,.024)
 block('short amber witness',x,1.91,.68,.076,.021,.037,g,amber,.010)
g=anchor('Ventral_Service')
block('belly cast keel',0,-.29,-.49,.53,.41,.24,g,dark,.088)
block('belly orange terminal',0,-.53,-.69,.34,.24,.091,g,teal,.028)
for s,tag in [(-1,'Port'),(1,'Starboard')]:
 g=anchor(tag+'_Upper_Box')
 x=s*1.03
 block('tall sided shoulder transport box',x,.25,1.43,.365,.64,.281,g,bone,.09)
 block('oversize amber front bezel',x,-.403,1.43,.307,.084,.179,g,teal,.049)
 for z in [1.395,1.495]:
  for u in [-.17,0,.17]:
   block('square embedded worklight',x+u,-.494,z,.061,.025,.037,g,white,.010)
 slats(x+s*.35,.14,1.42,g,s)
 g=anchor(tag+'_Side_Bank')
 x=s*1.55
 block('stocky side recovery case',x,.55,.79,.32,.49,.30,g,iv2,.070)
 block('segmented outer box',x+s*.239,.70,.75,.131,.35,.183,g,teal,.045)
 slats(x+s*.367,.56,.76,g,s)
 g=anchor(tag+'_Armour_Socket')
 panel('wide arm socket bracket',(s*1.12,-.93,.75),(s*1.49,-.21,.91),.27,.18,g,bone)
 block('outer armour key',s*1.47,-.57,.79,.115,.19,.09,g,teal,.034)
 g=anchor(tag+'_Shoulder_Yaw')
 panel('short rectangular upper service enclosure',(s*1.31,-.30,.62),(s*1.53,-.48,-.10),.282,.19,g,dark)
 panel('plate on upper fork',(s*1.50,-.48,.39),(s*1.59,-.59,.02),.173,.129,g,iv2)
 g=anchor(tag+'_Elbow_Pitch')
 panel('slab lower recovery arm',(s*1.59,-.55,-.21),(s*1.77,-1.13,-.91),.30,.22,g,bone)
 beam('heavy elbow block',(s*1.69,-.59,-.29),(s*1.87,-.70,-.46),.13,.15,teal,g,.036)
 g=anchor(tag+'_Tool_Socket')
 block('modular recovery tool saddle',s*1.80,-1.27,-.91,.248,.28,.156,g,dark,.055)
 for o in [-.115,.115]:
  panel('short blunt tool face',(s*1.80+o,-1.56,-.91),(s*1.79+o,-1.33,-.89),.091,.075,g,steel)
  block('tip amber mounting key',s*1.8+o,-1.588,-.91,.060,.051,.056,g,amber,.016)
 g=anchor(tag+'_Lift_Gimbal')
 beam('angled wide lift pressure case',(s*.66,.57,-.63),(s*.70,.65,-1.04),.387,.351,iv2,g,.093)
 beam('visible stepped thrust ring, polygonal',(s*.70,.65,-.99),(s*.70,.65,-1.24),.275,.29,steel,g,.091)
 beam('amber inset thrust plane',(s*.70,.65,-1.18),(s*.70,.65,-1.28),.167,.187,white,g,.058)
for g,(P,F,I) in CPU.items():
 mesh=bpy.data.meshes.new(g+'__Rigid');mesh.from_pydata(P,[],F);mesh.update();assert not mesh.validate()
 o=bpy.data.objects.new(g+'__Shell',mesh);A.objects.link(o);o.parent=bpy.data.objects[g];mesh.materials.append(M)
 uv=mesh.uv_layers.new(name='Palette')
 for p,i in zip(mesh.polygons,I):
  assert not p.use_smooth
  for li in p.loop_indices:uv.data[li].uv=((i*6+3)/64,.5)
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'Vellen-Reclamation-Kit.glb'),use_selection=True,export_yup=True,export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Vellen-Reclamation-Kit.blend'),compress=True)
bpy.ops.import_scene.gltf(filepath=str(core))
for n,ob in W.items():
 ob.parent=bpy.data.objects[n];ob.location=(0,0,0);ob.rotation_euler=(0,0,0);ob.scale=(1,1,1)
bpy.data.objects.remove(root,do_unlink=True)
bpy.ops.export_scene.gltf(filepath=str(D/'Vellen-Reclamation-Assembled.glb'),export_yup=True,export_animations=False)
def aim(o,p,t):
 o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def stage(n,d,p,t):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);aim(o,p,t);return o
for n,p,e,w,colour in [('key',(3,-5,7),1700,5,(.89,.94,1)),('fill',(-5,-2,5),1000,5,(.83,.90,1)),('rim',(4,6,7),2000,4,(1,.88,.74))]:
 d=bpy.data.lights.new(n,'AREA');d.energy=e;d.size=w;d.color=colour;stage(n,d,p,(0,0,.2))
S.world=bpy.data.worlds.new('Neutral stage');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[1].default_value=.32
S.render.engine='CYCLES';S.cycles.samples=28;S.cycles.use_denoising=False;S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
S.render.resolution_x=1000;S.render.resolution_y=660
for name,p,t,sz in [('hero',(7,-10,4.6),(0,-.04,.22),6.65),('front',(0,-13,-.03),(0,.12,.26),5.85),('side',(14,0,-.03),(0,.43,.25),6.6),('rear',(0,15,-.03),(0,.12,.26),5.85)]:
 d=bpy.data.cameras.new(name);S.camera=stage(name,d,p,t);d.type='ORTHO';d.ortho_scale=sz
 S.render.resolution_percentage=100 if name=='hero' else 55
 S.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)
