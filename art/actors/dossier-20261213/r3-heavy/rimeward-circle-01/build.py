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
A.name='RIMEWARD CIRCLE / body kit 01'
bpy.data.objects.remove(body,do_unlink=True);bpy.data.objects.remove(root,do_unlink=True);NE.clear()
root=joint('Rimeward_Circle_Body_Kit',(0,0,0))
swatches=[(.78,.81,.87),(.23,.30,.42),(.09,.52,.84),(.10,.16,.26),(.068,.08,.14),(.35,.43,.54),(.017,.029,.05),(.99,.52,.16),(.44,.53,.64),(.12,.68,1.0)]
def image(name,colors):
 im=bpy.data.images.new(name,64,8,alpha=False);im.colorspace_settings.name='sRGB';im.pixels.foreach_set([v for y in range(8) for x in range(64) for v in (*colors[min(x//6,9)],1)]);im.pack();return im
imgs=[image('Rimeward | armoured palette',swatches),image('Rimeward | vent glow',[(0,0,0)]*7+[(.97,.42,.07),(0,0,0),(.10,.64,1.0)])]
M=bpy.data.materials.new('Rimeward | opaque material atlas');M.use_nodes=True
P=M.node_tree.nodes.get('Principled BSDF');P.inputs['Metallic'].default_value=.23;P.inputs['Roughness'].default_value=.61;P.inputs['Emission Strength'].default_value=.73
for im,dest in zip(imgs,['Base Color','Emission Color']):
 n=M.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;n.interpolation='Closest';M.node_tree.links.new(n.outputs['Color'],P.inputs[dest])
W={}
def anchor(n):
 if n not in W:W[n]=joint('Kit__'+n,H[n]['world_blender_xyz'],root)
 return W[n]
def slab(n,a,b,w,h,g,m=bone,edge=iv2):
    c=min(w*.18,h*.35)
    loft(n,a,b,[(0,w*.79,h*.79,c*.85),(.12,w,h,c),(.86,w,h,c),(1,w*.82,h*.82,c*.86)],m,g,edge)
def strip(n,a,b,w,h,g,m=steel):
    beam(n,a,b,w,h,m,g,min(w,h)*.27)
g=anchor('Fore_Face_Seat')
slab('squat inset pilothouse brow',(0,-1.65,.45),(0,-.72,.54),.67,.22,g)
slab('stepped lower central frost plate',(0,-1.68,.13),(0,-1.12,.24),.42,.13,g,bone,iv2)
slab('recessed dark weather glazing',(0,-1.65,.404),(0,-1.36,.48),.46,.095,g,black,t2)
for s in [-1,1]:
    strip('short block beside inset glazing',(s*.48,-1.64,.44),(s*.55,-1.33,.52),.11,.077,g,bone)
    strip('amber status slot',(s*.21,-1.742,.173),(s*.05,-1.742,.173),.052,.024,g,amber)
g=anchor('Dorsal_Load_Deck')
slab('broad low double-height center deck',(0,-.72,.46),(0,1.12,.51),.64,.28,g,iv2,t2)
slab('segmented insulated deck cap',(0,-.64,.73),(0,.76,.75),.57,.098,g)
for s in [-1,1]:
    strip('dark service inset on deck',(s*.47,-.37,.805),(s*.47,.59,.826),.056,.026,g,t2)
    strip('straight rib cap',(s*.27,-.31,.82),(s*.27,.64,.826),.033,.019,g,steel)
g=anchor('Aft_Pack_Bridge')
slab('horizontal exposed utility spine',(0,.92,.28),(0,1.77,.34),.75,.167,g,iv2,t2)
slab('upper rear deck riser',(0,.91,.57),(0,1.67,.74),.43,.21,g,steel,t2)
strip('folded survey blade rooted at rear',(0,1.42,.81),(0,1.62,1.49),.083,.058,g,bone)
strip('compact blade base',(0,1.24,.90),(0,1.67,.91),.144,.059,g,iv2)
g=anchor('Ventral_Core_Seat')
slab('low enclosed belly raft',(0,-.64,-.42),(0,.57,-.52),.45,.185,g,iv2,t2)
for s in [-1,1]:
    strip('recessed belly sled',(s*.32,-.36,-.60),(s*.32,.55,-.63),.075,.062,g,steel)
for s,tag in [(-1,'Port'),(1,'Starboard')]:
    g=anchor(tag+'_Cheek_Shell')
    slab('large frost-grey raked shoulder slab',(s*.86,-1.55,.31),(s*1.06,-.29,.56),.40,.285,g)
    slab('upper angular brow reinforcement',(s*.89,-1.40,.58),(s*1.04,-.18,.765),.28,.126,g,bone,iv2)
    strip('recessed cheek cut',(s*1.16,-1.16,.47),(s*1.33,-.58,.56),.065,.030,g,t2)
    strip('dual frost vent bars',(s*1.21,-.65,.37),(s*1.31,-.28,.46),.057,.039,g,teal)
    g=anchor(tag+'_Backpack_Socket')
    cy=1.05 if s>0 else .91
    slab('mount root hard frame',(s*1.01,.50,.35),(s*1.56,.73,.39),.206,.204,g,t2,steel)
    slab('large squared outboard cooler pack',(s*1.37,cy-.61,.34),(s*1.47,cy+.77,.43),.38,.43,g,iv2,t2)
    slab('white lateral cover plate',(s*1.63,cy-.51,.49),(s*1.74,cy+.70,.57),.13,.33,g)
    slab('raised square frost exchanger',(s*1.43,cy-.14,.68),(s*1.45,cy+.69,.74),.31,.23,g,bone,iv2)
    for j in range(3):
        x=s*(1.25+.18*j)
        strip('top deck service fin',(x,cy+.19,.94),(x,cy+.59,.98),.037,.048,g,steel)
    for j in [-1,0,1]:
        z=.22+j*.157
        strip('straight rear bank grille',(s*1.28,cy+.73,z),(s*1.66,cy+.76,z),.038,.038,g,black)
    strip('station cap sensor plate',(s*1.40,cy+.57,.89),(s*1.45,cy+.62,1.21 if s>0 else 1.10),.075,.035,g,steel)
    g=anchor(tag+'_Arm_Swing')
    slab('short slope arm hinge cover',(s*.975,-.62,-.12),(s*1.10,-.91,-.49),.216,.139,g,iv2,t2)
    strip('visible outer hinge cap',(s*1.12,-.66,-.14),(s*1.24,-.83,-.35),.081,.085,g,bone)
    g=anchor(tag+'_Elbow')
    slab('thick white angular forearm plate',(s*1.14,-1.02,-.66),(s*1.24,-1.62,-.95),.230,.186,g)
    strip('straight raised arm spine',(s*1.28,-1.06,-.54),(s*1.39,-1.52,-.79),.068,.077,g,bone)
    strip('open side power cover',(s*1.31,-1.17,-.79),(s*1.43,-1.57,-.94),.052,.051,g,t2)
    g=anchor(tag+'_Tool_Seat')
    slab('short rectangular utility jaw housing',(s*1.18,-1.55,-1.00),(s*1.20,-1.91,-1.15),.180,.120,g,iv2,t2)
    for dx in [-.091,.091]:
        strip('short squared forward gripper silhouette',(s*1.20+dx,-1.79,-1.16),(s*1.21+dx,-2.10,-1.30),.058,.067,g,bone)
    g=anchor(tag+'_Lift_Gimbal')
    loft('paired chamfered downward-facing drive',(s*.65,.31,-.45),(s*.65,.36,-1.05),[(0,.235,.22,.065),(.37,.288,.288,.082),(.78,.251,.258,.067),(1,.182,.19,.043)],iv2,g,t2)
    loft('blue flat facet nozzle indicator',(s*.65,.345,-.93),(s*.65,.35,-1.10),[(0,.164,.172,.048),(.65,.154,.162,.041),(1,.115,.126,.029)],teal,g,white)
    strip('rear lift blue facet inset',(s*.80,.57,-.76),(s*.80,.57,-.96),.079,.053,g,white)
    strip('forward lift blue facet inset',(s*.65,.067,-.813),(s*.65,.093,-.992),.029,.089,g,white)
for g,(P,F,I) in CPU.items():
 mesh=bpy.data.meshes.new(g+'__Rigid');mesh.from_pydata(P,[],F);mesh.update();assert not mesh.validate()
 o=bpy.data.objects.new(g+'__Shell',mesh);A.objects.link(o);o.parent=bpy.data.objects[g];mesh.materials.append(M)
 uv=mesh.uv_layers.new(name='Palette')
 for p,i in zip(mesh.polygons,I):
  assert not p.use_smooth
  for li in p.loop_indices:uv.data[li].uv=((i*6+3)/64,.5)
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'Rimeward-Circle-Kit.glb'),use_selection=True,export_yup=True,export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Rimeward-Circle-Kit.blend'),compress=True)
bpy.ops.import_scene.gltf(filepath=str(core))
for n,ob in W.items():
 ob.parent=bpy.data.objects[n];ob.location=(0,0,0);ob.rotation_euler=(0,0,0);ob.scale=(1,1,1)
bpy.data.objects.remove(root,do_unlink=True)
bpy.ops.export_scene.gltf(filepath=str(D/'Rimeward-Circle-Assembled.glb'),export_yup=True,export_animations=False)
def aim(o,p,t):
 o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
def stage(n,d,p,t):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);aim(o,p,t);return o
for n,p,e,w,colour in [('key',(3,-5,7),1700,5,(.89,.94,1)),('fill',(-5,-2,5),1000,5,(.83,.90,1)),('rim',(4,6,7),2000,4,(1,.88,.74)),('low bounce',(1,-4,-4),420,5,(.78,.88,1))]:
 d=bpy.data.lights.new(n,'AREA');d.energy=e;d.size=w;d.color=colour;stage(n,d,p,(0,0,.2))
S.world=bpy.data.worlds.new('Neutral stage');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[1].default_value=.32
S.render.engine='CYCLES';S.cycles.samples=28;S.cycles.use_denoising=False;S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
S.render.resolution_x=1000;S.render.resolution_y=770
for name,p,t,sz in [('hero',(6,-9,3.25),(0,-.15,.04),6.0),('front',(0,-13,-.03),(0,0,.09),4.8),('side',(14,0,-.03),(0,-.14,.08),5.2),('rear',(0,15,-.03),(0,0,.09),4.8)]:
 d=bpy.data.cameras.new(name);S.camera=stage(name,d,p,t);d.type='ORTHO';d.ortho_scale=sz
 S.render.resolution_percentage=100 if name=='hero' else 55
 S.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)
