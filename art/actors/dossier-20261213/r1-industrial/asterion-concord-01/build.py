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
A.name='ASTERION CONCORD / body kit 01'
bpy.data.objects.remove(body,do_unlink=True);bpy.data.objects.remove(root,do_unlink=True);NE.clear()
root=joint('Asterion_Concord_Body_Kit',(0,0,0))
swatches=[(.63,.665,.685),(.31,.36,.40),(.91,.49,.067),(.47,.23,.031),(.079,.095,.118),(.24,.303,.354),(.018,.057,.071),(1,.65,.25),(.48,.25,.112),(.09,.79,.92)]
def image(name,colors):
 im=bpy.data.images.new(name,64,8,alpha=False);im.colorspace_settings.name='sRGB';im.pixels.foreach_set([v for y in range(8) for x in range(64) for v in (*colors[min(x//6,9)],1)]);im.pack();return im
imgs=[image('Asterion | armoured palette',swatches),image('Asterion | vent glow',[(0,0,0)]*7+[(1,.48,.026),(0,0,0),(.10,.77,.94)])]
M=bpy.data.materials.new('Asterion | opaque material atlas');M.use_nodes=True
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
g=anchor('Cab_Cradle')
panel('tapered nose bottom',(0,-1.81,.16),(0,-.69,.64),.75,.18,g,teal,t2)
panel('cab side deck',(0,-1.44,.58),(0,-.40,.79),.76,.31,g,bone)
for s in [-1,1]:
 beam('sloped canopy jamb',(s*.55,-1.68,.34),(s*.49,-1.02,1.41),.095,.12,teal,g,.035)
 beam('solid sight frame',(s*.15,-1.63,.45),(s*.16,-1.05,1.31),.044,.035,dark,g,.013)
 beam('forward cheek support',(s*.57,-1.61,.34),(s*.59,-.85,.72),.17,.129,bone,g,.054)
panel('deep inset opaque viewing pane',(0,-1.66,.43),(0,-1.10,1.41),.46,.076,g,black)
beam('angular top brow',(-.69,-1.04,1.42),(.69,-1.04,1.42),.156,.14,dark,g,.040)
for x in [-.37,-.10,.10,.37]:
 beam('corner task slit',(x-.082,-1.178,1.418),(x+.082,-1.178,1.418),.027,.046,amber,g,.011)
g=anchor('Dorsal_Bridge')
panel('tall duty deck',(0,-.82,1.35),(0,.93,1.49),.74,.21,g,bone)
panel('bevel top scoop',(0,-.54,1.61),(0,.57,1.66),.44,.13,g,iv2)
beam('top rail',(-.49,.12,1.72),(.49,.12,1.72),.061,.066,teal,g,.029)
g=anchor('Ventral_Service')
panel('belly saddle',(0,-1.04,-.45),(0,.17,-.80),.44,.18,g,dark)
panel('cyan service light',(0,-1.02,-.58),(0,-.50,-.65),.24,.06,g,white)
g=anchor('Aft_Loop_Mount')
# A twelve-sided frame with one mount. Angular segments only, no curve geometry.
centre=V((.39,1.91,.92)); U=V((.21,.977,0)); Z=V((0,0,1)); X=V((.977,-.21,0))
pattern=12
def ring(n,rin,rout,depth,offset,mat1,mat2):
 pts=[];faces=[];mats=[]
 for i in range(pattern):
  ang=(i+.5)*2*math.pi/pattern
  vec=math.cos(ang)*U+math.sin(ang)*Z
  pts += [centre+vec*r+X*(offset+t) for r,t in [(rin,-depth),(rout,-depth),(rout,depth),(rin,depth)]]
 for i in range(pattern):
  j=(i+1)%pattern
  for k in range(4):
   l=(k+1)%4;faces.append((i*4+k,j*4+k,j*4+l,i*4+l));mats.append(mat2 if k==1 or i%3==0 else mat1)
 part(n,pts,faces,mats,g)
ring('outer twelve-sector frame',.87,1.17,.113,0,teal,t2)
ring('inboard structural liner',.78,.90,.079,0,steel,dark)
ring('inner optical trim, geometry only',.761,.79,.035,.003,white,steel)
for k in range(pattern):
 ang=(k+.5)*2*math.pi/pattern;v=math.cos(ang)*U+math.sin(ang)*Z
 a=centre+v*1.01; b=centre+v*1.22
 beam('thick paired facet brackets',a,b,.136,.088,bone,g,.054)
for z in [.48,1.12]:
 beam('socket load bridge',(0,1.56,z),(.39,1.14,z),.17,.15,steel,g,.047)
 bar('left bridge shoe',(-.25,1.55,z),(.29,1.58,z),.13,.12,dark,g,.043)
for s,t in [(-1,'Port'),(1,'Starboard')]:
 g=anchor(t+'_Upper_Box')
 panel('stacked shoulder brick',(s*.96,-.27,1.35),(s*.99,.85,1.40),.34,.25,g,bone)
 panel('top shoulder hinge plate',(s*.96,-.02,1.54),(s*.98,.60,1.56),.22,.11,g,teal,t2)
 vent('two outboard worklights',(s*.94,-.24,1.37),.226,g)
 g=anchor(t+'_Side_Bank')
 panel('side carrier shelf',(s*1.38,-.04,.71),(s*1.61,1.05,.77),.31,.23,g,dark)
 panel('raised outer panel',(s*1.68,.14,.76),(s*1.82,.95,.82),.19,.15,g,teal,t2)
 g=anchor(t+'_Armour_Socket')
 panel('trapezoid white cheek',(s*1.03,-1.15,.54),(s*1.30,-.32,.97),.29,.16,g,bone)
 panel('amber corner rim',(s*1.16,-1.15,.53),(s*1.43,-.57,.81),.116,.108,g,teal,t2)
 g=anchor(t+'_Shoulder_Yaw')
 panel('arm hinge shoulder casing',(s*1.17,-.28,.54),(s*1.40,-.48,.09),.23,.17,g,iv2,dark)
 g=anchor(t+'_Elbow_Pitch')
 panel('tapered lower service arm',(s*1.60,-.49,-.18),(s*1.80,-1.16,-.87),.25,.16,g,bone)
 panel('flat outer elbow cover',(s*1.70,-.62,-.24),(s*1.98,-.90,-.64),.14,.106,g,teal,t2)
 g=anchor(t+'_Tool_Socket')
 panel('tapered service shroud',(s*1.76,-1.09,-.89),(s*1.89,-1.57,-1.14),.21,.155,g,iv2)
 for j in [-1,1]:
  x=s*1.89+j*.106
  beam('blunt service toe',(x,-1.48,-1.06),(x,-1.74,-1.22),.057,.062,teal,g,.026)
 g=anchor(t+'_Lift_Gimbal')
 beam('lift plate housing',(s*.67,.59,-.64),(s*.67,.67,-1.08),.34,.33,iv2,g,.10)
 beam('small metallic lift collar',(s*.67,.67,-.99),(s*.67,.67,-1.16),.269,.269,steel,g,.083)
 beam('pale cyan underside grille',(s*.67,.67,-1.14),(s*.67,.67,-1.19),.197,.19,white,g,.056)
for g,(P,F,I) in CPU.items():
 mesh=bpy.data.meshes.new(g+'__Rigid');mesh.from_pydata(P,[],F);mesh.update();assert not mesh.validate()
 o=bpy.data.objects.new(g+'__Shell',mesh);A.objects.link(o);o.parent=bpy.data.objects[g];mesh.materials.append(M)
 uv=mesh.uv_layers.new(name='Palette')
 for p,i in zip(mesh.polygons,I):
  assert not p.use_smooth
  for li in p.loop_indices:uv.data[li].uv=((i*6+3)/64,.5)
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'Asterion-Concord-Kit.glb'),use_selection=True,export_yup=True,export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Asterion-Concord-Kit.blend'),compress=True)
bpy.ops.import_scene.gltf(filepath=str(core))
for n,ob in W.items():
 ob.parent=bpy.data.objects[n];ob.location=(0,0,0);ob.rotation_euler=(0,0,0);ob.scale=(1,1,1)
bpy.data.objects.remove(root,do_unlink=True)
bpy.ops.export_scene.gltf(filepath=str(D/'Asterion-Concord-Assembled.glb'),export_yup=True,export_animations=False)
def aim(o,p,t):
 o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def stage(n,d,p,t):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);aim(o,p,t);return o
for n,p,e,w,colour in [('key',(3,-5,7),1700,5,(.89,.94,1)),('fill',(-5,-2,5),1000,5,(.83,.90,1)),('rim',(4,6,7),2000,4,(1,.88,.74))]:
 d=bpy.data.lights.new(n,'AREA');d.energy=e;d.size=w;d.color=colour;stage(n,d,p,(0,0,.2))
S.world=bpy.data.worlds.new('Neutral stage');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[1].default_value=.32
S.render.engine='CYCLES';S.cycles.samples=28;S.cycles.use_denoising=False;S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
S.render.resolution_x=1000;S.render.resolution_y=660
for name,p,t,sz in [('hero',(7,-10,4.6),(0,.12,.23),7.0),('front',(0,-13,-.03),(0,.12,.26),5.85),('side',(14,0,-.03),(0,.43,.25),6.6),('rear',(0,15,-.03),(0,.12,.26),5.85)]:
 d=bpy.data.cameras.new(name);S.camera=stage(name,d,p,t);d.type='ORTHO';d.ortho_scale=sz
 S.render.resolution_percentage=100 if name=='hero' else 55
 S.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)
