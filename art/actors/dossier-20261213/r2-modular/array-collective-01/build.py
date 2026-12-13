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
from hashlib import sha256
core=D/'Dossier-R2-Modular-Skeleton.glb'
assert sha256(core.read_bytes()).hexdigest()=='1c38129860b4214798e2586f2c807dd623c37cba9416984bdc63cf4c7108ac2f'
H=json.loads((D/'hardpoints.json').read_text())
A.name='ARRAY COLLECTIVE / independent shell'
bpy.data.objects.remove(body,do_unlink=True);bpy.data.objects.remove(root,do_unlink=True);NE.clear()
root=joint('Array_Collective_Body_Kit',(0,0,0))
swatches=[(.49,.53,.59),(.24,.29,.36),(.064,.094,.13),(.10,.155,.218),(.027,.035,.054),(.30,.353,.395),(.009,.022,.035),(.99,.46,.058),(.48,.22,.041),(.060,.72,.78)]
def image(name,colors):
 im=bpy.data.images.new(name,64,8,alpha=False);im.colorspace_settings.name='sRGB';im.pixels.foreach_set([v for y in range(8) for x in range(64) for v in (*colors[min(x//6,9)],1)]);im.pack();return im
rows=[image('Array palette · base',swatches),image('Array palette · emit',[(0,0,0)]*9+[(.10,.74,.92)])]
M=bpy.data.materials.new('Array | packed opaque palette');M.use_nodes=True
P=M.node_tree.nodes.get('Principled BSDF');P.inputs['Metallic'].default_value=.38;P.inputs['Roughness'].default_value=.42;P.inputs['Emission Strength'].default_value=.60
for im,dest in zip(rows,['Base Color','Emission Color']):
 n=M.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;n.interpolation='Closest';M.node_tree.links.new(n.outputs['Color'],P.inputs[dest])
W={}
def anchor(n):
 if n not in W: W[n]=joint('Kit__'+n,H[n]['world_blender_xyz'],root)
 return W[n]
def pod(n,centre,length,w,h,side,tilt=0):
 g=anchor(n); p=V(centre)
 bank='_Side_Kit' in n; high='Dorsal' in n; low='Lift_Gimbal' in n
 a=p+V((side*(.24 if bank else .13),-length*.55,-tilt));b=p+V((-side*.04,length*.48,tilt*.32))
 loft('bevelled machine pod',a,b,[(0,w*.55,h*.48,w*.075),(.24,w,h,w*.20),(.63,w*(.69 if high else .93),h*(.75 if bank else .91),w*.17),(1,w*(.48 if bank or high else .74),h*(.48 if low else .73),w*.12)],bone,g,iv2)
 beam('skid hard tie',NE[g.name],p+V((0,0,-h*.29)),max(.075,w*.45),max(.056,h*.37),steel,g,.04)
 t=a+V((0,-.014,h*.02))
 beam('dark front bezel',t+V((-w*.43,0,0)),t+V((w*.43,0,0)),h*.22,h*.29,black,g,.021)
 for q in ([0.] if high else [-.29,.29]):
  l=t+V((q*w,-.045,0))
  beam('pair cold aperture',l+V((-.038,0,0)),l+V((.038,0,0)),.026,.036,white,g,.009)
 for q in [-1,1]:
  c=p+V((w*.91*q,0,h*.10))
  plate('guard rail',c+V((0,-length*.26,0)),c+V((0,length*.30,0)),.057,.045,dark,g)
  for j in ([1] if low or bank else [-1,1]):
   d=p+V((q*w*.64,j*length*.20,h*.86))
   beam('ochre corner lug',d+V((0,-.048,0)),d+V((0,.048,0)),.045,.030,amber,g,.011)
 for j in [-1,1]:
  c=p+V((j*w*.61,0,h*.92))
  beam('upper seam skin',(c.x,c.y-length*.22,c.z),(c.x,c.y+length*.22,c.z),.027,.023,iv2,g,.008)
pod('Fore_Keel_Seat',(0,-1.42,-.04),.80,.39,.29,0,.13)
pod('Dorsal_Pallet',(0,-.10,.73),.65,.35,.31,0,.02)
pod('Aft_Utility_Socket',(0,1.13,.22),.52,.34,.22,0)
pod('Ventral_Reactor_Seat',(0,-.20,-.42),.55,.26,.20,0)
# Palette-clad central bridge closes the bare core without covering the side bays.
g=anchor('Dorsal_Pallet')
loft('centre stacked bridge',(0,-.94,.13),(0,.72,.27),[(0,.34,.13,.056),(.27,.48,.17,.087),(.72,.31,.21,.075),(1,.23,.16,.061)],iv2,g,dark)
loft('bridge mantle',(0,-.84,.26),(0,.39,.40),[(0,.25,.095,.041),(.25,.40,.14,.058),(.75,.25,.11,.043),(1,.20,.11,.038)],bone,g,iv2)
beam('aperture housing',(-.185,-.914,.235),(.185,-.914,.235),.077,.083,black,g,.027)
beam('forward cyan gauge',(-.105,-.987,.235),(.105,-.987,.235),.023,.050,white,g,.011)
g=anchor('Aft_Utility_Socket')
beam('recessed rear utility cassette',(-.26,1.415,.24),(.26,1.415,.24),.079,.120,black,g,.028)
for x in [-.17,.17]:
 beam('rear cyan throat',(x-.051,1.493,.24),(x+.051,1.493,.24),.018,.037,white,g,.010)
for s,tag in [(-1,'Port'),(1,'Starboard')]:
 pod(tag+'_Fore_Kit',(s*1.01,-.91,.10),.76,.28,.24,s,.12)
 pod(tag+'_Side_Kit',(s*1.27,.03,.29),.63,.27,.31,s,.06)
 pod(tag+'_Aft_Kit',(s*1.04,.88,.17),.64,.21,.23,s)
 pod(tag+'_Dorsal_Bay',(s*.65,.34,.73),.47,.18,.22,s,.03)
 pod(tag+'_Lift_Gimbal',(s*.64,.17,-.70),.56,.28,.28,s,.02)
for g,(P,F,I) in CPU.items():
 mesh=bpy.data.meshes.new(g+'__Rigid');mesh.from_pydata(P,[],F);mesh.update();assert not mesh.validate()
 o=bpy.data.objects.new(g+'__Shell',mesh);A.objects.link(o);o.parent=bpy.data.objects[g];mesh.materials.append(M)
 uv=mesh.uv_layers.new(name='Palette')
 for p,i in zip(mesh.polygons,I):
  assert not p.use_smooth
  for li in p.loop_indices: uv.data[li].uv=((i*6+3)/64,.5)
for n in W: W[n].select_set(True)
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'Array-Collective-Kit.glb'),use_selection=True,export_yup=True,export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Array-Collective-Kit.blend'),compress=True)
bpy.ops.import_scene.gltf(filepath=str(core))
for n,ob in W.items():
 ob.parent=bpy.data.objects[n];ob.location=(0,0,0);ob.rotation_euler=(0,0,0);ob.scale=(1,1,1)
bpy.data.objects.remove(root,do_unlink=True)
bpy.ops.export_scene.gltf(filepath=str(D/'Array-Collective-Assembled.glb'),export_yup=True,export_animations=False)
def aim(o,p,t):
 o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def stage(n,d,p,t):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);aim(o,p,t);return o
for n,p,e,w,colour in [('key',(3,-5,7),1650,5,(.89,.94,1)),('fill',(-5,-2,5),1100,5,(.83,.90,1)),('rim',(4,6,7),2200,4,(1,.88,.74))]:
 d=bpy.data.lights.new(n,'AREA');d.energy=e;d.size=w;d.color=colour;stage(n,d,p,(0,0,.2))
S.world=bpy.data.worlds.new('Neutral stage');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[1].default_value=.35
S.render.engine='CYCLES';S.cycles.samples=28;S.cycles.use_denoising=False;S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
S.render.resolution_x=1000;S.render.resolution_y=660
for name,p,t,sz in [('hero',(6,-8,4.3),(0,-.10,0),4.65),('front',(0,-13,-.03),(0,0,-.03),4.05),('side',(14,0,-.03),(0,-.08,-.03),4.4),('rear',(0,15,-.03),(0,0,-.03),4.05)]:
 d=bpy.data.cameras.new(name);S.camera=stage(name,d,p,t);d.type='ORTHO';d.ortho_scale=sz
 S.render.resolution_percentage=100 if name=='hero' else 55
 S.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)
