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
A.name='GRAVEN CARTEL / body kit 01'
bpy.data.objects.remove(body,do_unlink=True);bpy.data.objects.remove(root,do_unlink=True);NE.clear()
root=joint('Graven_Cartel_Body_Kit',(0,0,0))
swatches=[(.30,.32,.35),(.17,.19,.22),(.83,.53,.062),(.46,.25,.025),(.079,.091,.108),(.225,.249,.277),(.014,.020,.027),(1,.65,.092),(.48,.25,.112),(1,.29,.046)]
def image(name,colors):
 im=bpy.data.images.new(name,64,8,alpha=False);im.colorspace_settings.name='sRGB';im.pixels.foreach_set([v for y in range(8) for x in range(64) for v in (*colors[min(x//6,9)],1)]);im.pack();return im
imgs=[image('Graven | armoured palette',swatches),image('Graven | vent glow',[(0,0,0)]*7+[(1,.48,.026),(0,0,0),(.97,.15,.023)])]
M=bpy.data.materials.new('Graven | opaque material atlas');M.use_nodes=True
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
g=anchor('Fore_Face_Seat')
panel('jaw wedge',(0,-1.62,.09),(0,-.64,.34),.43,.22,g,bone)
panel('brow rising to cab',(0,-1.35,.35),(0,-.49,.72),.43,.28,g,dark)
beam('black view slit',(-.355,-1.389,.49),(.355,-1.389,.49),.097,.098,black,g,.028)
for x in [-.23,0,.23]:
 beam('recessed amber face',(x-.076,-1.481,.49),(x+.076,-1.481,.49),.024,.047,white,g,.009)
panel('top wedge visor',(0,-1.57,.59),(0,-.74,.81),.46,.12,g,bone)
for s in [-1,1]:
 panel('jagged armour brows',(s*.39,-1.55,.58),(s*.48,-.91,.83),.127,.087,g,teal,t2)
g=anchor('Dorsal_Load_Deck')
panel('low cargo ramp',(0,-.72,.53),(0,1.27,.51),.65,.20,g,iv2,dark)
panel('offset elevated armour crest',(.20,-.45,.73),(.17,.88,.77),.31,.16,g,bone)
for s in [-1,1]:
 panel('fixed roof flanks',(s*.58,-.47,.51),(s*.68,.72,.48),.17,.14,g,steel)
g=anchor('Aft_Pack_Bridge')
panel('rear stepped yoke',(0,.78,.36),(0,1.65,.51),.63,.16,g,bone)
beam('rear bracket frame',(-.54,1.58,.44),(.54,1.58,.44),.16,.135,dark,g,.044)
for s in [-1,1]:
 for j in [0,1]:
  beam('stacked rear contact',(s*.37-.085,1.724,.39+j*.11),(s*.37+.085,1.724,.39+j*.11),.02,.030,amber,g,.007)
g=anchor('Ventral_Core_Seat')
panel('ventral prow reserve',(0,-.70,-.38),(0,.51,-.62),.34,.22,g,dark)
for s,tag in [(-1,'Port'),(1,'Starboard')]:
 g=anchor(tag+'_Cheek_Shell')
 x=s*.82
 panel('high shoulder wedge',(x,-1.21,.42),(s*1.03,.22,.54 if s<0 else .65),.36 if s<0 else .43,.29,g,bone)
 panel('hard yellow external cheek',(s*1.03,-1.07,.36),(s*1.26,-.21,.44),.21,.22,g,teal,t2)
 vent('cheek service vent',(s*.89,-1.00,.43),.206,g)
 rail_x=s*(1.18 if s>0 else .99)
 g=anchor(tag+'_Backpack_Socket')
 panel('separate aft carrier',(s*1.03,.24,.35),(rail_x,1.60,.50),.33 if s>0 else .27,.29 if s>0 else .23,g,dark)
 panel('aft shoulder side armour',(s*1.20,.59,.41),(s*1.30,1.42,.55),.22,.19,g,teal,t2)
 beam('rear transmission witness',(rail_x-.14,1.56,.53),(rail_x+.14,1.56,.53),.080,.058,amber,g,.023)
 for j in range(2 if s>0 else 1):
  sx=rail_x-.095+j*.21; ty=1.11+j*.21
  beam('square industrial aerial',(sx,ty,.67),(sx,ty,.98+j*.1),.041,.038,steel,g,.013)
  beam('aerial cap',(sx-.084,ty,.98+j*.1),(sx+.084,ty,.98+j*.1),.037,.030,dark,g,.012)
 g=anchor(tag+'_Arm_Swing')
 panel('faceted upper actuation shroud',(s*.96,-.68,-.10),(s*1.10,-1.04,-.68),.22 if s<0 else .31,.19,g,teal,t2)
 panel('flat outer plate',(s*1.11,-.79,-.24),(s*1.24,-1.02,-.56),.15,.12,g,bone)
 g=anchor(tag+'_Elbow')
 panel('heavy lower fore enclosure',(s*1.13,-1.00,-.64),(s*1.24,-1.63,-1.05),.25 if s<0 else .31,.15,g,bone)
 panel('yellow outer apron',(s*1.28,-1.15,-.70),(s*1.32,-1.59,-.96),.16,.10,g,teal,t2)
 for j in [-1,1]:
  dx=j*.137
  beam('forearm housing edge',(s*1.13+dx,-1.11,-.78),(s*1.23+dx,-1.63,-1.10),.060,.062,iv2,g,.020)
 g=anchor(tag+'_Tool_Seat')
 panel('gripper saddle',(s*1.16,-1.51,-1.01),(s*1.20,-1.85,-1.11),.20,.143,g,dark)
 for j in [-1,0,1]:
  dx=j*.114
  beam('plain mining grapple jaw',(s*1.20+dx,-1.76,-1.10),(s*1.21+dx,-2.07 if s<0 else -1.93,-1.19),.049,.056,bone,g,.016)
  beam('single chamfer tooth segment',(s*1.21+dx,-2.04 if s<0 else -1.91,-1.18),(s*1.21+dx,-2.16 if s<0 else -1.99,-1.30),.045,.047,steel,g,.017)
 g=anchor(tag+'_Lift_Gimbal')
 panel('deep underslung heat bank',(s*.64,.16,-.51),(s*.66,.47,-.87),.31,.28,g,dark)
 beam('engine block skirt',(s*.66,.39,-.82),(s*.66,.42,-1.03),.244,.223,iv2,g,.072)
 panel('armour face',(s*.65,.13,-.64),(s*.65,.10,-.92),.23,.10,g,teal,t2)
 vent('recessed drive face',(s*.65,.125,-.76),.141,g)
for g,(P,F,I) in CPU.items():
 mesh=bpy.data.meshes.new(g+'__Rigid');mesh.from_pydata(P,[],F);mesh.update();assert not mesh.validate()
 o=bpy.data.objects.new(g+'__Shell',mesh);A.objects.link(o);o.parent=bpy.data.objects[g];mesh.materials.append(M)
 uv=mesh.uv_layers.new(name='Palette')
 for p,i in zip(mesh.polygons,I):
  assert not p.use_smooth
  for li in p.loop_indices:uv.data[li].uv=((i*6+3)/64,.5)
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'Graven-Cartel-Kit.glb'),use_selection=True,export_yup=True,export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Graven-Cartel-Kit.blend'),compress=True)
bpy.ops.import_scene.gltf(filepath=str(core))
for n,ob in W.items():
 ob.parent=bpy.data.objects[n];ob.location=(0,0,0);ob.rotation_euler=(0,0,0);ob.scale=(1,1,1)
bpy.data.objects.remove(root,do_unlink=True)
bpy.ops.export_scene.gltf(filepath=str(D/'Graven-Cartel-Assembled.glb'),export_yup=True,export_animations=False)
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
