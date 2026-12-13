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
A.name='LUMINANT COVENANT / independent shell 01a'
bpy.data.objects.remove(body,do_unlink=True);bpy.data.objects.remove(root,do_unlink=True);NE.clear()
root=joint('Luminant_Covenant_Body_Kit',(0,0,0))
swatches=[(.82,.79,.89),(.45,.41,.64),(.66,.66,.83),(.30,.29,.50),(.06,.061,.105),(.27,.28,.37),(.039,.040,.095),(.81,.60,.22),(.71,.48,.14),(.99,.72,.33)]
def image(name,colors):
 im=bpy.data.images.new(name,64,8,alpha=False);im.colorspace_settings.name='sRGB';im.pixels.foreach_set([v for y in range(8) for x in range(64) for v in (*colors[min(x//6,9)],1)]);im.pack();return im
rows=[image('Luminant palette · base',swatches),image('Luminant palette · emit',[(0,0,0)]*9+[(.99,.45,.11)])]
M=bpy.data.materials.new('Luminant | packed opaque palette');M.use_nodes=True
P=M.node_tree.nodes.get('Principled BSDF');P.inputs['Metallic'].default_value=.38;P.inputs['Roughness'].default_value=.42;P.inputs['Emission Strength'].default_value=.60
for im,dest in zip(rows,['Base Color','Emission Color']):
 n=M.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;n.interpolation='Closest';M.node_tree.links.new(n.outputs['Color'],P.inputs[dest])
W={}
def anchor(n):
 if n not in W: W[n]=joint('Kit__'+n,H[n]['world_blender_xyz'],root)
 return W[n]
def solid(n,verts,faces,material,g):
 volume=sum(V(verts[f[0]]).dot(V(verts[f[j]]).cross(V(verts[f[j+1]]))) for f in faces for j in range(1,len(f)-1))
 if volume<0: faces=[tuple(reversed(f)) for f in faces]
 part(n,verts,faces,material,g)
def diamond(n, nose, a, aft, d, crown, keel, g):
 p=[nose,a,aft,d,crown,keel]
 f=[(0,4,1),(1,4,2),(2,4,3),(3,4,0),(0,1,5),(1,2,5),(2,3,5),(3,0,5)]
 solid(n,p,f,[bone,teal,iv2,bone,iv2,t2,iv2,bone],g)
g=anchor('Fore_Keel_Seat')
diamond('six-plane crystalline bow',(0,-2.30,.02),(-.67,-1.12,.055),(0,-.48,.01),(.67,-1.12,.055),(0,-1.02,.45),(0,-1.31,-.28),g)
for s in [-1,1]:
 beam('continuous thin gold prow edge',(s*.026,-2.235,.035),(s*.64,-1.145,.064),.023,.022,gold,g,.008)
 beam('inset prow light',(s*.13,-1.93,.066),(s*.37,-1.55,.078),.012,.013,white,g)
g=anchor('Dorsal_Pallet')
loft('canopy bridge',(0,-1.26,.32),(0,.67,.37),[(0,.11,.04,.022),(.28,.47,.17,.071),(.61,.46,.22,.082),(1,.23,.13,.054)],black,g,gold)
diamond('folded crown shield',(0,-.57,.61),(-.38,-.08,.57),(0,.54,.56),(.38,-.08,.57),(0,.10,.91),(0,.13,.45),g)
for s in [-1,1]:
 beam('canopy frame',(s*.32,-.75,.44),(s*.425,-.09,.61),.024,.023,gold,g)
g=anchor('Ventral_Reactor_Seat')
diamond('deep tapered ventral keel',(0,-.86,-.34),(-.36,.14,-.41),(0,.79,-.32),(.36,.14,-.41),(0,.14,-.26),(0,-.04,-1.39),g)
for s in [-1,1]:
 beam('ventral ridge',(s*.013,-.055,-1.354),(s*.29,.10,-.54),.019,.018,gold,g)
beam('keel tip lamp',(0,-.065,-1.245),(0,-.056,-1.344),.024,.025,white,g,.009)
g=anchor('Aft_Utility_Socket')
loft('narrow afterbody',(0,.58,.10),(0,2.32,.20),[(0,.38,.20,.082),(.33,.32,.16,.058),(.74,.21,.105,.044),(1,.067,.050,.020)],iv2,g,gold)
for s in [-1,1]:
 beam('swept rear brace',(s*.40,.69,.27),(s*.24,1.47,.39),.052,.049,teal,g,.020)
g=anchor('Aft_Field_Bridge')
def rim(k,rx,rv):
 t=(k+.5)*math.tau/16
 yy=rx*math.cos(t); zz=rv*math.sin(t)
 return V((.36*yy,1.67+yy,.36+zz))
pts=[]
for k in range(16):
 for rx,rv,dx in [(.76,1.00,-.055),(.67,.89,-.055),(.67,.89,.055),(.76,1.00,.055)]:
  pts.append(rim(k,rx,rv)+V((dx,0,0)))
f=[]; mm=[]
for k in range(16):
 for j in range(4):
  f.append((k*4+j,((k+1)%16)*4+j,((k+1)%16)*4+(j+1)%4,k*4+(j+1)%4))
  mm.append([gold,iv2,gold,white if k in (2,3,8,9,13) else amber][j])
solid('joined 16-sided open aft halo',pts,f,mm,g)
for k in [5,7,10,14]:
 a=rim(k,.715,.95)
 beam('halo support / rooted at collar',(0,1.23,.24),a,.045,.047,steel,g,.012)
beam('independent collar',(0,1.09,.24),(0,1.44,.24),.157,.125,gold,g,.029)
def tongue_shroud(x,y,g):
 # Width covers the existing tongue and the gold key; only the extra inboard/outboard ends taper.
 loft('chamfered tongue and key shroud',(x*.67,y,.044),(x*1.102,y,.044),[(0,.085,.067,.017),(.12,.138,.107,.015),(.86,.138,.116,.018),(1,.076,.054,.017)],bone,g,iv2)
for s,T in [(-1,'Port'),(1,'Starboard')]:
 g=anchor(T+'_Fore_Kit')
 diamond('angled fore wing root',(s*.29,-1.46,.075),(s*1.12,-.69,.115),(s*.58,-.40,.142),(s*.31,-.63,.235),(s*.64,-.78,.37),(s*.62,-.79,-.11),g)
 tongue_shroud(s,-.81,g)
 beam('fore chord cap',(s*.897,-.87,.229),(s*.901,-.34,.239),.086,.030,bone,g,.014)
 beam('fine leading rail',(s*.31,-1.407,.080),(s*1.076,-.71,.13),.021,.027,gold,g)
 g=anchor(T+'_Side_Kit')
 diamond('broad folded wing',(s*.49,-.97,.105),(s*1.72,-.145,.079),(s*.96,.47,.14),(s*.47,.36,.21),(s*.985,-.19,.37),(s*.95,-.10,-.15),g)
 tongue_shroud(s,.03,g)
 beam('mid chord cap',(s*.901,-.342,.239),(s*.914,.397,.239),.086,.030,bone,g,.014)
 beam('diagonal wing edge',(s*.77,-.77,.097),(s*1.66,-.155,.083),.021,.024,gold,g,.007)
 beam('split wing spar',(s*.94,.38,.08),(s*1.66,-.131,.07),.024,.025,amber,g)
 g=anchor(T+'_Aft_Kit')
 tongue_shroud(s,.81,g)
 beam('aft chord cap',(s*.914,.395,.239),(s*.927,.861,.229),.086,.030,bone,g,.014)
 loft('narrow outriding spar',(s*1.03,.17,.104),(s*.62,1.67,.26),[(0,.22,.134,.045),(.24,.235,.15,.059),(.7,.104,.081,.030),(1,.037,.046,.011)],iv2,g,gold)
 g=anchor(T+'_Dorsal_Bay')
 beam('shoulder interface dress',(s*.448,-.052,.405),(s*.448,.534,.405),.162,.084,iv2,g,.014)
 diamond('raked crown shoulder',(s*.35,-.28,.33),(s*.69,.17,.42),(s*.41,.63,.42),(s*.26,.36,.45),(s*.46,.28,.70),(s*.49,.25,.28),g)
 beam('cold crown facet accent',(s*.365,-.187,.385),(s*.453,.257,.679),.018,.020,white,g)
 g=anchor(T+'_Lift_Gimbal')
 loft('faceted recessed lift housing',(s*.60,.15,-.30),(s*.60,.16,-.71),[(0,.218,.24,.035),(.43,.237,.232,.064),(1,.127,.14,.036)],iv2,g,gold)
 beam('recessed lamps',(s*.60,.16,-.66),(s*.60,.166,-.73),.113,.12,white,g,.032)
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
bpy.ops.export_scene.gltf(filepath=str(D/'Luminant-Covenant-01a-Kit.glb'),use_selection=True,export_yup=True,export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Luminant-Covenant-01a-Kit.blend'),compress=True)
bpy.ops.import_scene.gltf(filepath=str(core))
for n,ob in W.items():
 ob.parent=bpy.data.objects[n];ob.location=(0,0,0);ob.rotation_euler=(0,0,0);ob.scale=(1,1,1)
bpy.data.objects.remove(root,do_unlink=True)
bpy.ops.export_scene.gltf(filepath=str(D/'Luminant-Covenant-01a-Assembled.glb'),export_yup=True,export_animations=False)
def aim(o,p,t):
 o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def stage(n,d,p,t):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);aim(o,p,t);return o
for n,p,e,w,colour in [('key',(3,-5,7),1650,5,(.89,.94,1)),('fill',(-5,-2,5),1100,5,(.83,.90,1)),('rim',(4,6,7),2200,4,(1,.88,.74)),('bounce',(1,-3,-5),640,5,(.73,.69,1))]:
 d=bpy.data.lights.new(n,'AREA');d.energy=e;d.size=w;d.color=colour;stage(n,d,p,(0,0,.2))
S.world=bpy.data.worlds.new('Neutral stage');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[1].default_value=.35
S.render.engine='CYCLES';S.cycles.samples=36;S.cycles.use_denoising=False;S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
S.render.resolution_x=1000;S.render.resolution_y=660
for name,p,t,sz in [('hero',(7,-8,3.3),(0,.15,.05),5.45),('front',(0,-13,-.03),(0,.08,.05),5.3),('side',(14,0,-.03),(0,.18,.06),5.8),('rear',(0,15,-.03),(0,.08,.05),5.3)]:
 d=bpy.data.cameras.new(name);S.camera=stage(name,d,p,t);d.type='ORTHO';d.ortho_scale=sz
 S.render.resolution_percentage=100 if name=='hero' else 55
 S.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)
