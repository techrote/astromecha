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
A.name='SCAV COALITION / independent shell'
bpy.data.objects.remove(body,do_unlink=True);bpy.data.objects.remove(root,do_unlink=True);NE.clear()
root=joint('Scav_Coalition_Body_Kit',(0,0,0))
swatches=[(.51,.42,.28),(.21,.27,.28),(.22,.42,.43),(.12,.26,.29),(.06,.075,.086),(.27,.336,.343),(.024,.038,.043),(.71,.43,.17),(.48,.205,.097),(.97,.56,.14)]
def image(name,colors):
 im=bpy.data.images.new(name,64,8,alpha=False);im.colorspace_settings.name='sRGB';im.pixels.foreach_set([v for y in range(8) for x in range(64) for v in (*colors[min(x//6,9)],1)]);im.pack();return im
rows=[image('Scav palette · base',swatches),image('Scav palette · emit',[(0,0,0)]*9+[(.99,.45,.11)])]
M=bpy.data.materials.new('Scav | packed opaque palette');M.use_nodes=True
P=M.node_tree.nodes.get('Principled BSDF');P.inputs['Metallic'].default_value=.38;P.inputs['Roughness'].default_value=.42;P.inputs['Emission Strength'].default_value=.60
for im,dest in zip(rows,['Base Color','Emission Color']):
 n=M.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;n.interpolation='Closest';M.node_tree.links.new(n.outputs['Color'],P.inputs[dest])
W={}
def anchor(n):
 if n not in W: W[n]=joint('Kit__'+n,H[n]['world_blender_xyz'],root)
 return W[n]
def box(n,x,y,z,wx,wy,wz,g,m=steel,clip=0):
 beam(n,(x,y-wy,z),(x,y+wy,z),wx,wz,m,g,clip)
def stripes(x,y,z,dx,g):
 for k in [-1,0,1]:
  beam('contact lights',(x,y+k*.097-.030,z),(x,y+k*.097+.030,z),.029,.033,white,g,.008)
def alcove(n,x,ya,yb,z,h,g,m):
 beam(n+' canopy',(x,ya,z+h),(x,yb,z+h),.22,.036,m,g,.012)
 for y in [ya+.016,yb-.016]:
  beam(n+' upright',(x,y,z),(x,y,z+h),.044,.046,dark,g,.011)
 beam(n+' sill',(x,ya,z),(x,yb,z),.245,.048,steel,g,.012)
g=anchor('Fore_Keel_Seat')
loft('split loading prow',(0,-1.85,-.04),(0,-.73,.02),[(0,.29,.09,.04),(.19,.56,.14,.061),(.75,.55,.17,.07),(1,.40,.14,.05)],teal,g,t2)
for s in [-1,1]:
 box('jaw landing guide',s*.47,-1.65,.015,.092,.19,.085,g,dark,.036)
 box('front work bank',s*.30,-1.69,.082,.102,.070,.059,g,white,.020)
 beam('edge sheet starter',(s*.39,-1.61,.047),(s*.52,-1.05,.12),.091,.06,amber,g,.021)
g=anchor('Dorsal_Pallet')
box('tier zero deck',-.04,.04,.36,.61,.97,.074,g,iv2,.036)
box('asymmetric pilothouse',-.19,.21,.63,.38,.55,.23,g,teal,.091)
box('roundless upper observation annex',-.37,.42,.84,.30,.30,.14,g,bone,.058)
box('observe forward window',-.19,-.35,.67,.28,.052,.081,g,dark,.022)
for off in [-.19,.014,.20]:
 box('amber window inset',-.19+off,-.406,.67,.053,.020,.052,g,white,.014)
for y in [-.52,-.27]:
 alcove('narrow forecastle balcony',.37,y,y+.24,.44,.22,g,amber)
beam('gantry root',(-.57,.32,.87),(-.57,.32,1.33),.051,.059,steel,g,.015)
beam('gantry tall tipped mast',(-.57,.32,1.33),(-.47,.40,1.60),.039,.048,steel,g,.013)
beam('gantry sweep boom',(-.48,.36,1.48),(.52,.56,1.43),.040,.049,steel,g,.013)
beam('folded straight antenna',(-.30,.405,1.474),(-.04,.93,1.56),.024,.026,dark,g)
beam('winch brace',(-.57,.34,.96),(.20,.53,1.42),.032,.040,steel,g,.012)
# Add distinct welded plate runs rather than loose simulated debris.
for k,(x,y,z,w) in enumerate([(-.34,-.69,.44,.13),(-.02,-.72,.443,.15),(.25,-.66,.442,.15),(-.20,-.42,.445,.14),(.09,-.45,.445,.12)]):
 box('replacement deck plate',x,y,z,w,.112,.025,g,[teal,steel,iv2,amber,dark][k],.014)
for k in [-1,0,1]:
 x=-.19+k*.19
 beam('fitted ventilation strip',(x-.059,.11,.874),(x+.059,.28,.884),.028,.028,dark,g,.011)
g=anchor('Aft_Utility_Socket')
box('aft stacked container',.24,1.19,.47,.49,.44,.156,g,teal,.05)
box('offset caramel top chest',.51,1.27,.72,.26,.39,.11,g,amber,.035)
beam('raft trunk',(0,1.03,.04),(.25,1.50,.44),.15,.13,steel,g,.038)
g=anchor('Aft_Field_Bridge')
beam('rear gantry carrier',(-.49,1.20,.23),(.65,1.25,.29),.14,.117,steel,g,.041)
for s,z in [(-1,.90),(1,1.36)]:
 beam('aft asymmetric mast',(s*.53,1.20,.29),(s*.66,1.57,z),.052,.056,steel,g,.015)
 beam('aft crossbar',(s*.66-.19,1.57,z),(s*.66+.19,1.57,z),.032,.032,steel,g,.011)
 beam('aft triangulation',(s*.17,1.21,.33),(s*.64,1.55,z-.14),.033,.04,dark,g,.009)
g=anchor('Ventral_Reactor_Seat')
box('underslung salvage drum substitute',.02,.13,-.36,.31,.49,.16,g,dark,.061)
box('underface solid amber bar',.02,-.28,-.447,.13,.085,.050,g,white,.021)
for s,tag in [(-1,'Port'),(1,'Starboard')]:
 g=anchor(tag+'_Fore_Kit')
 x=s*(1.04 if s<0 else .91);d=.37 if s<0 else .57
 box('long clipped side guide',x,-1.09,.085,.29,d,.078,g,steel,.031)
 for j in [-1,0,1]:
  q=-1.12+j*.23
  beam('raked scrap cladding',(x+s*.22,q,.35),(x+s*.36,q-.04,-.06),.086,.047,teal if (j+s)%3 else amber,g,.022)
 beam('nose edge strut',(s*.90,-.84,.046),(x+s*.18,-1.56,.02),.054,.064,iv2,g,.021)
 g=anchor(tag+'_Side_Kit')
 x=s*(1.14 if s<0 else 1.34)
 alcove('open salvage balcony',x,-.40,.53,.12,.45,g,teal if s<0 else amber)
 box('lower walk surface',x,.02,.10,.29,.57,.05,g,bone,.023)
 beam('projecting mounting fork',(s*.92,.03,.055),(x+s*.22,.16,.13),.09,.081,dark,g,.028)
 for j in [-1,0,1,2]:
  q=-.27+j*.21
  beam('balcony edge uprights',(x+s*.27,q,.12),(x+s*.27,q,.36),.028,.029,steel,g,.010)
 beam('balcony rail',(x+s*.27,-.28,.36),(x+s*.27,.42,.36),.032,.033,steel,g,.011)
 if s>0:
  P=[(x+.18,-.37,.65),(x+.26,.36,.63),(x+.38,.47,.28),(x+.27,.04,.38),(x+.35,-.49,.32)]
  F=[(0,1,3),(1,2,3),(0,3,4)]
  part('planar repaired cladding skirt',P,F,[gold,amber,gold],g)
 g=anchor(tag+'_Aft_Kit')
 x=s*(1.01 if s<0 else 1.28)
 box('side aft box',x,.98,.30,.27,.45 if s<0 else .68,.18,g,iv2,.051)
 for j in [-1,0,1]:
  box('patch plate',x+s*.264,.96+j*.18,.36,.046,.071,.102,g,teal if j!=0 else amber,.019)
 stripes(x+s*.273,.91,.24,s,g)
 g=anchor(tag+'_Dorsal_Bay')
 x=s*(.61 if s<0 else .71)
 box('asymmetric rooftop shed',x,.34,.61 if s<0 else .78,.18,.26,.19,g,amber if s<0 else teal,.045)
 beam('low tie',NE[g.name],(x,.34,.60),.10,.081,steel,g,.031)
 g=anchor(tag+'_Lift_Gimbal')
 x=s*.60
 beam('reclaimed thrust housing',(x,.12,-.37),(x,.27,-.83),.235,.25,iv2,g,.067)
 beam('paired warm vent',(x,.25,-.77),(x,.27,-.87),.173,.172,white,g,.053)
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
bpy.ops.export_scene.gltf(filepath=str(D/'Scav-Coalition-Kit.glb'),use_selection=True,export_yup=True,export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Scav-Coalition-Kit.blend'),compress=True)
bpy.ops.import_scene.gltf(filepath=str(core))
for n,ob in W.items():
 ob.parent=bpy.data.objects[n];ob.location=(0,0,0);ob.rotation_euler=(0,0,0);ob.scale=(1,1,1)
bpy.data.objects.remove(root,do_unlink=True)
bpy.ops.export_scene.gltf(filepath=str(D/'Scav-Coalition-Assembled.glb'),export_yup=True,export_animations=False)
def aim(o,p,t):
 o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def stage(n,d,p,t):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);aim(o,p,t);return o
for n,p,e,w,colour in [('key',(3,-5,7),1650,5,(.89,.94,1)),('fill',(-5,-2,5),1100,5,(.83,.90,1)),('rim',(4,6,7),2200,4,(1,.88,.74))]:
 d=bpy.data.lights.new(n,'AREA');d.energy=e;d.size=w;d.color=colour;stage(n,d,p,(0,0,.2))
S.world=bpy.data.worlds.new('Neutral stage');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[1].default_value=.35
S.render.engine='CYCLES';S.cycles.samples=28;S.cycles.use_denoising=False;S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
S.render.resolution_x=1000;S.render.resolution_y=660
for name,p,t,sz in [('hero',(6,-8,4.3),(0,.04,.35),5.8),('front',(0,-13,-.03),(0,.08,.38),4.8),('side',(14,0,-.03),(0,.07,.35),5.2),('rear',(0,15,-.03),(0,.08,.38),4.8)]:
 d=bpy.data.cameras.new(name);S.camera=stage(name,d,p,t);d.type='ORTHO';d.ortho_scale=sz
 S.render.resolution_percentage=100 if name=='hero' else 55
 S.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)
