import bpy, os, math, random
from pathlib import Path
from mathutils import Vector, Matrix
from math import sin,cos,pi
V=Vector; D=Path(os.environ.get("OUT_DIR",Path(__file__).resolve().parent));D.mkdir(exist_ok=True,parents=True)
DETAIL=os.getenv("BLOCK")!="1"; random.seed(630071)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
def collection(n):
 c=bpy.data.collections.new(n);S.collection.children.link(c);return c
C=collection("01 · Engineered vehicle"); ST=collection("02 · Studio only")
P=None
def place(o,n,m=None,b=0,c=None):
 o.name=n
 for k in list(o.users_collection):k.objects.unlink(o)
 (c or C).objects.link(o)
 if m:o.data.materials.append(m)
 if P and not c:
  world=o.matrix_world.copy()
  o.parent=P
  o.matrix_parent_inverse=Matrix.Translation(-P.matrix_world.translation)
 if b:
  d=o.modifiers.new("Hard edges machined to scale","BEVEL");d.width=b;d.segments=2
  d=o.modifiers.new("Face-weighted cast normals","WEIGHTED_NORMAL")
 return o
def empty(n,pos=(0,0,0),par=None):
 o=bpy.data.objects.new(n,None);C.objects.link(o);o.empty_display_size=.35
 if par:
  o.parent=par;o.location=V(pos)-par.matrix_world.translation
 else:o.location=pos
 bpy.context.view_layer.update();return o
def mat(n,d0,d1=None,met=.5,rough=.39,emit=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*d0,1);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links
 p=N.get("Principled BSDF");p.inputs["Base Color"].default_value=(*d0,1);p.inputs["Metallic"].default_value=met;p.inputs["Roughness"].default_value=rough
 if emit:p.inputs["Emission Color"].default_value=(*d0,1);p.inputs["Emission Strength"].default_value=emit
 if d1:
  g=N.new("ShaderNodeTexCoord"); q=N.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=4.7;q.inputs["Detail"].default_value=4.6;L.new(g.outputs["Object"],q.inputs["Vector"])
  c=N.new("ShaderNodeValToRGB");e0,e1=c.color_ramp.elements;e0.position=.27;e0.color=(*d1,1);e1.position=.54;e1.color=(*d0,1); el=c.color_ramp.elements.new(.40);el.color=(*(x*.64 for x in d0),1)
  L.new(q.outputs["Fac"],c.inputs[0]);L.new(c.outputs[0],p.inputs["Base Color"])
  fine=N.new("ShaderNodeTexNoise");fine.inputs["Scale"].default_value=45;fine.inputs["Detail"].default_value=2.4;L.new(g.outputs["Object"],fine.inputs["Vector"])
  b=N.new("ShaderNodeBump");b.inputs["Distance"].default_value=.025;b.inputs["Strength"].default_value=.27;L.new(fine.outputs["Fac"],b.inputs["Height"]);L.new(b.outputs["Normal"],p.inputs["Normal"])
 return m
blue=mat("Slate baked enamel",(.082,.129,.172),(.08,.035,.015),.60,.40)
deep=mat("Black mill scale",(.040,.044,.046),(.065,.035,.016),.67,.49)
steel=mat("Machined collar steel",(.23,.235,.234),(.081,.047,.031),.81,.31)
ivory=mat("Aged beige sacrificial plate",(.57,.49,.36),(.11,.061,.029),.31,.41)
ochre=mat("Yellow powder coat",(.86,.34,.040),(.12,.052,.013),.43,.33)
rust=mat("Oxide safety orange",(.80,.245,.028),(.11,.049,.013),.35,.47)
rubber=mat("Oil black elastomer",(.009,.012,.014),None,.19,.60)
oxide=mat("Dark hot bronze",(.159,.068,.027),(.048,.024,.014),.77,.41)
glow=mat("Electric amber", (1,.31,.039),None,.28,.29,4)
coreglow=mat("Hot ceramic", (1,.58,.17),None,.07,.3,13)
marker=mat("Dim rear identification lens",(.9,.057,.013),None,.13,.36,1.8)
labelm=mat("Worn ivory stencil",(.67,.59,.46),(.26,.22,.16),.19,.47)
glass=mat("Canopy smoke amber",(.024,.012,.005),None,.17,.2)
N=glass.node_tree.nodes;L=glass.node_tree.links
T=N.new("ShaderNodeBsdfTransparent");T.inputs[0].default_value=(.68,.40,.17,1)
p=N.get("Principled BSDF");p.inputs["Base Color"].default_value=(.022,.010,.005,1);p.inputs["IOR"].default_value=1.46
p.inputs["Specular IOR Level"].default_value=.21
mix=N.new("ShaderNodeMixShader");mix.inputs[0].default_value=.20;L.new(p.outputs[0],mix.inputs[1]);L.new(T.outputs[0],mix.inputs[2]);L.new(mix.outputs[0],N.get("Material Output").inputs["Surface"])
def mesh(n,v,f,m,b=.025):
 d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.validate();d.update();o=bpy.data.objects.new(n,d)
 return place(o,n,m,b)
def prism(n,poly,vector,m,b=.02):
 k=len(poly); d=V(vector); vv=[V(i) for i in poly]+[V(i)+d for i in poly]
 f=[tuple(range(k-1,-1,-1)),tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
 return mesh(n,vv,f,m,b)
def box(n,c,size,m,b=.036,quat=None):
 a,d,e=(v*.5 for v in size)
 bpy.ops.mesh.primitive_cube_add(size=2,location=c);o=bpy.context.object
 for v in o.data.vertices:v.co.x*=a;v.co.y*=d;v.co.z*=e
 if quat:
  o.rotation_mode="QUATERNION";o.rotation_quaternion=quat
 return place(o,n,m,b)
def cylinder(n,a,b,r,m,r2=None,N=20):
 a,b=V(a),V(b);dr=b-a
 bpy.ops.mesh.primitive_cone_add(vertices=N,radius1=r,radius2=r if r2 is None else r2,depth=dr.length,location=(a+b)*.5)
 o=bpy.context.object;o.rotation_mode="QUATERNION";o.rotation_quaternion=dr.to_track_quat("Z","Y");return place(o,n,m,.019 if r>.11 else .007)
def pipe(n,ps,r,m,res=3):
 cu=bpy.data.curves.new(n,"CURVE");cu.dimensions="3D";cu.resolution_u=12;cu.bevel_depth=r;cu.bevel_resolution=res
 sp=cu.splines.new("BEZIER");sp.bezier_points.add(len(ps)-1)
 for k,v in zip(sp.bezier_points,ps):k.co=v;k.handle_left_type=k.handle_right_type="AUTO"
 return place(bpy.data.objects.new(n,cu),n,m)
def carve(n,center,axis,profile,m,N=48):
 c=V(center);w=V(axis).normalized();u=w.cross(V((0,1,0)))
 if u.length<.03:u=w.cross(V((1,0,0)))
 u.normalize();v=w.cross(u);coords=[c+w*z+r*(cos(i*2*pi/N)*u+sin(i*2*pi/N)*v) for z,r in profile for i in range(N)]; q=len(profile)
 f=[(j*N+i,j*N+(i+1)%N,((j+1)%q)*N+(i+1)%N,((j+1)%q)*N+i) for j in range(q) for i in range(N)]
 o=mesh(n,coords,f,m,.008)
 for p in o.data.polygons:p.use_smooth=True
 return o
def flange(n,c,axis,z,outer,inner,h,m,N=42):
 return carve(n,c,axis,[(z,outer*.98),(z+h*.16,outer),(z+h*.84,outer),(z+h,outer*.965),(z+h,inner),(z,inner)],m,N)
def socket(p,nrm,r=.076):
 if not DETAIL:return
 q=V(p);n=V(nrm).normalized()
 cylinder("Washer seat",q-n*.005,q+n*.038,r*1.19,deep,N=14)
 cylinder("Raised hex-head fastener",q+n*.04,q+n*.091,r,steel,N=6)
 cylinder("Oxidised hex crown",q+n*.091,q+n*.098,r*.63,oxide,N=6)
def panel_x(n,x,yz,thick,m,b=.05):
 return prism(n,[(x,y,z) for y,z in yz],(-math.copysign(thick,x),0,0),m,b)
def text_x(n,value,px,scale):
 cu=bpy.data.curves.new(n,'FONT');cu.body=value;cu.size=scale;cu.align_x="CENTER";cu.align_y="CENTER"
 ob=bpy.data.objects.new(n,cu);ob.location=px;ob.rotation_euler=(pi/2,0,pi/2);return place(ob,n,labelm)
root=empty("V63 · heavy recovery frame");P=root
# A torsion box built like heavy plant; its canopy is a narrow forward-sloping pressure capsule.
rings=[(-2.86,1.53,4.55,5.08),(-1.27,2.11,4.25,7.54),(.65,2.59,3.22,7.41),(2.63,2.43,3.53,7.09),(3.65,1.94,4.04,6.63)]
rr=[]
for y,x,z,h in rings:
 rr += [(-x*.76,y,z), (x*.76,y,z),(x,y,z+.48),(x,y,h-.38),(x*.73,y,h),(-x*.73,y,h),(-x,y,h-.38),(-x,y,z+.48)]
faces=[tuple(range(7,-1,-1)),tuple(range(32,40))]+[(i*8+k,i*8+(k+1)%8,(i+1)*8+(k+1)%8,(i+1)*8+k) for i in range(4) for k in range(8)]
mesh("Continuous faceted load-bearing vault",rr,faces,deep,.094)
box("Through chassis shoulder I beam",(0,.15,5.09),(6.86,1.61,.73),steel,.054)
box("Ventral pressure cage girder",(0,-.39,3.63),(4.36,2.84,.72),deep,.05)
# Deep framed cup rather than a solid slab: glass is the only material covering the dark interior.
g=[V((-1.15,-3.23,4.83)),V((1.15,-3.23,4.83)),V((.87,-1.92,7.26)),V((-.87,-1.92,7.26))]
back=V((0,.21,-.08))
corners=[g[i]+back for i in range(4)]
mesh("Dark inset pressure canopy cavity",corners,[(0,1,2,3)],rubber,0)
for k in range(4):
 j=(k+1)%4;mesh("Deep window jamb",[g[k],g[j],corners[j],corners[k]],[(0,1,2,3)],deep,0)
mesh("Transparent bonded bronze pressure glazing",g,[(0,1,2,3)],glass,0)
def pane(u,v,inset=0):
 return g[0].lerp(g[1],u).lerp(g[3].lerp(g[2],u),v)+V((0,inset,0))
for s in [-1,1]:
 a=g[0 if s<0 else 1];b=g[3 if s<0 else 2]
 cylinder("Forged external glass protection spar",a+V((s*.12,-.12,-.18)),b+V((s*.10,-.12,.10)),.113,ochre,N=12)
 pipe("Dogleg rail foot", [a+V((s*.14,.32,-.43)),a+V((s*.22,-.12,-.37)),a+V((s*.12,-.15,0))],.096,ochre)
for z,y,x in [(4.57,-3.11,2.51),(7.40,-1.72,2.16)]:
 prism("Clipped ceramic canopy lintel",[(-x*.5,y,z-.13),(-x*.39,y,z-.32),(x*.36,y,z-.32),(x*.5,y,z-.08),(x*.43,y,z+.23),(-x*.40,y,z+.22)],(0,.48,.08),ivory,.052)
 for a in [-.80,-.44,.43,.79]:socket((a,y-.025,z-.02),(0,-1,0),.071)
for s in [-1,1]:
 panel_x("Faceted cheek stand-off casting",s*2.65,[(-2.82,5.22),(-2.21,4.38),(.21,4.23),(2.06,4.57),(2.73,5.23),(2.48,6.88),(.41,7.05),(-1.35,7.02),(-2.43,6.49)],.66,deep,.088)
 panel_x("Slate armoured outer cheek",s*2.89,[(-2.28,5.1),(-1.78,4.57),(.96,4.52),(2.57,4.93),(2.78,5.42),(2.56,6.70),(.37,6.93),(-1.24,6.87),(-1.94,6.48)],.38,blue,.062)
 panel_x("Clipped sacrificial impact wedge",s*3.06,[(-2.87,5.25),(-2.48,4.82),(-1.73,4.78),(-1.33,5.08),(-1.29,6.51),(-1.67,6.85),(-2.53,6.67),(-2.89,6.16)],.36,ivory,.054)
 for j in [0,.32]:
  panel_x("Weathered warning slash",s*3.069,[(-2.84,5.49+j),(-2.82,5.68+j),(-1.38,6.31+j),(-1.37,6.12+j)],.012,rust,0)
 for y,z in [(-2.61,6.43),(-2.56,5.28),(-1.54,6.55),(-1.56,5.14),(-.88,4.83),(-.68,6.66),(2.42,6.38),(2.38,5.21),(.21,4.80),(1.48,4.85)]:
  x=s*(3.07 if y<-1.33 else 2.90);socket((x,y,z),(s,0,0),.079)
 for j in range(4):
  panel_x("Lower lapped armor girder",s*2.72,[(-1.28+j*.9,4.48),(-.57+j*.9,4.42),(-.59+j*.9,4.22),(-1.19+j*.9,4.24)],.28,blue,.032)
 # Rear surface is engineering, not a simple decorative face.
 for j in range(3):
  y=1.0+j*.87
  panel_x("External hot return manifold sleeve",s*2.75,[(y-.23,3.94),(y+.31,4.06),(y+.29,4.42),(y-.29,4.40)],.55,steel,.044)
 pipe("Long ochre exterior return",[ (s*2.91,2.77,6.33),(s*3.04,3.46,6.98),(s*3.10,4.14,6.93),(s*2.94,4.30,6.43)],.089,ochre)
 panel_x("Rear pressure-bearing wedge",s*2.91,[(2.80,6.60),(4.17,6.55),(4.28,6.09),(4.17,5.11),(2.79,5.01)],.45,blue,.059)
 for z in [5.22,6.30]:socket((s*2.925,3.86,z),(s,0,0))
 if DETAIL:
  for j in range(5):
   pipe("Shaped armored cable along shoulder throat",[(s*(2.61+j*.046),.27,6.32-j*.13),(s*(2.97+j*.055),-.7,6.05-j*.13),(s*(2.83+j*.061),-1.84,5.12-j*.10)],.043,ochre if j%3==0 else rubber)
text_x("Painted side ID","V-63",(2.906,.51,5.90),.74)
# Raised lamps are separate offset industrial tooling pods. Insets have their own shadow boxes.
for s in [-1,1]:
 x=s*(3.25 if s>0 else 2.70); y=.58 if s>0 else -.65;z=7.29 if s>0 else 6.87
 box("Low slung light-head carrier",(x,y+.19,z-.42),(1.22,1.42,.82),deep,.076)
 sh=[(-.76,-.32),(-.51,-.57),(.57,-.54),(.89,-.23),(.85,.35),(.63,.57),(-.48,.53),(-.77,.28)]
 prism("Offset angular lamp cluster body",[(x+a,y-.57,z+b) for a,b in sh],(0,1.39,.09),blue,.061)
 box("Deep black rectangular lamp cassette",(x+.08*s,y-.61,z),(.98,.09,.66),rubber,.034)
 for j in [-1,1]:
  for i in [-1,1]:
   if s<0 and j>0:continue
   a=x+.08*s+i*.222;b=z+j*.154 if s>0 else z+.015
   box("Recessed cast amber lens surround",(a,y-.68,b),(.39,.139,.266),steel,.026)
   box("Tungsten rectangular pane",(a,y-.757,b),(.26,.035,.156),coreglow,.024)
 for a in [-.51,.55]:
  for b in [-.36,.36]:socket((x+a,y-.65,z+b),(0,-1,0),.054)
 box("Projecting visor top fin",(x,y-.71,z+.39),(1.28,.46,.13),deep,.022)
# Hover engine pack, integrated not a small toy base. Three visible multi-stage bell cavities.
engineSpec=[(-1.19,-.83,.96),(1.094,-.79,1.04),(.40,1.52,.91)]
for idx,(x,y,r) in enumerate(engineSpec,1):
 P=empty("P thruster gimbal "+str(idx),(x,y,3.15),root);c=V((x,y,{1:1.49,2:1.19,3:1.27}[idx]));zaxis=(0,0,1)
 cylinder("Load collar with motor casing",(x,y,2.25),(x,y,3.81),r+ .16,deep,r+.09,N=12)
 carve("Thick cast bell with internal expansion wall",c,zaxis,[(0,r),( .10,r+.13),(.45,r+.20),(.93,r+.09),(1.22,r-.16),(1.22,r-.40),(.54,r-.53),(.10,r-.21),(0,r-.17)],steel)
 flange("Machined exterior throat rim",c,zaxis,-.02,r+.068,r-.169,.145,oxide)
 flange("Deep liner lip",c,zaxis,.117,r-.165,r-.29,.066,glow)
 flange("Lit inner heat tile",c,zaxis,.31,r-.27,r-.51,.081,coreglow)
 cylinder("Inboard hot ceramic throat",c+V((0,0,.37)),c+V((0,0,.46)),r-.45,glow,N=32)
 if DETAIL:
  for j in range(12):
   a=j*pi/6;u=V((cos(a),sin(a),0))
   p=c+u*(r+.14)+V((0,0,.65))
   box("Replaceable copper-lined bell skirt tile",p,(.27,.43,.68),blue if j%4 else ivory,.03,Matrix.Rotation(a,4,"Z").to_quaternion())
   socket(c+u*(r+.118)+V((0,0,.36)),u,.056)
  for k in [-1,1]:
   pipe("Short thrust vector hose",[(x+k*.35,y-.65,3.54),(x+k*.80,y-.94,3.32),(x+k*.87,y-.82,2.63)],.073,rubber)
# Two separate arm mechanisms. Cylinders set direction; armour is external and fastened.
def arm_block(n,a,b,w,depth,m,edge=.10):
 a,b=V(a),V(b);l=(b-a).length; Q=(b-a).to_track_quat("Z","Y")
 return box(n,(a+b)*.5,(w,depth,l),m,edge,Q)
for s in [-1,1]:
 a=V((s*3.02,.36,5.60));el=V((s*(4.20 if s<0 else 4.62),-.64,4.20 if s<0 else 4.16));wr=V((s*(4.38 if s<0 else 4.94),-2.45 if s<0 else -.95,3.51 if s<0 else 2.48))
 H=empty(("Port" if s<0 else "Starboard")+" bearing yaw",a,root);P=H
 cylinder("Shoulder hardpoint drive",a+V((-s*.34,0,0)),a+V((s*1.06,0,0)),.92,deep,N=26)
 flange("Bearing seat",a,(s,0,0),.39,.93,.64,.28,steel,N=32)
 cylinder("Visible shoulder piston",a,a.lerp(el,.77),.48,deep,N=10)
 arm_block("Tapered interrupted arm case",a+V((s*.51,-.16,0)),el+V((s*.28,-.03,.12)),1.48,1.37,blue,.085)
 for k in [-1,1]:
  delta=V((s*.4+k*.27,.32,.11));cylinder("Polished ram under arm shell",a+delta,el+delta,.138,steel,N=12)
  cylinder("Pressure sleeve",a+delta,a.lerp(el,.57)+delta,.239,deep,N=12)
 pipe("Heavy arm load return cable",[a+V((s*.38,-.51,.52)),a+V((s*1.03,-.44,.49)),el+V((s*.40,-.48,.25))],.116,ochre)
 E=empty(("Port" if s<0 else "Starboard")+" elbow trunnion",el,H);P=E
 cylinder("Interlocking elbow sleeve",el+V((-s*.39,0,0)),el+V((s*.64,0,0)),.70,deep,N=32)
 flange("Elbow external machined axle",el,(s,0,0),.46,.68,.39,.253,steel,N=28)
 if DETAIL:
  for i in range(8):
   q=i*pi/4;socket(el+V((s*.68,.52*cos(q),.52*sin(q))),(s,0,0),.072)
 arm_block("Structural forearm rack",el,wr,1.15,1.15,deep,.056)
 if s>0:
  x=4.94
  prism("Forged chalk crusher gauntlet",[(x-.81,-1.60,3.07),(x-.55,-1.72,2.59),(x+.57,-1.72,2.57),(x+.83,-1.62,2.99),(x+.85,-1.47,3.98),(x+.54,-1.48,4.28),(x-.50,-1.50,4.25),(x-.77,-1.54,3.91)],(0,1.31,.09),ivory,.071)
  for j in [0,.37]:
   prism("Diagonal painted service warning line",[(x-.72,-1.678,3.16+j),(x+.77,-1.678,3.55+j),(x+.76,-1.678,3.32+j),(x-.71,-1.678,2.94+j)],(0,.04,0),rust,.012)
  for xx in [x-.51,x+.55]:
   socket((xx,-1.695,3.88),(0,-1,0),.080); socket((xx,-1.74,2.80),(0,-1,0),.067)
  for k in [-1,1]:
   xx=x+k*.43;cylinder("Exposed ram to jaw bed",(xx,-1.27,2.79),(xx,-1.30,1.92),.19,steel,N=16)
   f=empty("Clamp jaw "+str(k),(xx,-1.28,2.28),E);P=f
   a0=(xx,-1.19,2.28);a1=(xx+k*.18,-1.25,1.47);a2=(xx-k*.12,-1.73,.94);a3=(xx-k*.32,-1.96,1.02)
   arm_block("Tapered jaw cast rib",a0,a1,.45,.49,deep,.041)
   arm_block("Weighted hooked jaw second link",a1,a2,.43,.43,blue,.048)
   arm_block("Replaceable clamp tooth",a2,a3,.32,.26,steel,.028)
   pipe("Twin ochre jaw guard",[a0,(xx+k*.14,-1.53,2.13),(xx+k*.16,-1.60,1.58)],.075,ochre)
 else:
  T=empty("Extraction head hardpoint",wr,E);P=T
  direction=V((-.18,-1,-.18)).normalized();forward=lambda d:wr+direction*d;Q=direction.to_track_quat("Z","Y");u=direction.cross(V((0,0,1))).normalized();v=direction.cross(u).normalized()
  box("Wide offset extraction motor housing",forward(.34),(1.74,1.59,1.58),blue,.104,Q)
  box("Forged motor noise shield",forward(.1)+v*.53,(1.61,.65,1.48),ivory,.047,Q)
  cylinder("Massive drive collar",forward(.94),forward(1.44),.73,steel,N=26)
  flange("Landed strain collar",wr,direction,1.08,.88,.60,.24,oxide,N=32)
  cylinder("Abrasive low speed milling crown",forward(1.32),forward(2.03),.72,deep,.60,N=24)
  cylinder("Tapered boring cone",forward(1.98),forward(2.83),.57,steel,.17,N=18)
  for k in range(10):
   t=k*pi/5;w=u*cos(t)+v*sin(t)
   cylinder("Radial extraction shoe",forward(1.66)+w*.65,forward(2.03)+w*.71,.196,steel,.138,N=8)
   cylinder("Oxide replaceable carbide tooth",forward(2.00)+w*.71,forward(2.25)+w*.68,.144,ochre,.090,N=8)
  for k in [-1,1]:
   for l in [-1,1]:
    q=u*(k*.73)+v*(l*.64)
    pipe("Exposed frame rail enclosing boring motor",[(forward(-.65)+q*.94),(forward(-.42)+q*1.21),(forward(.58)+q*1.17),(forward(.93)+q)],.083,ochre)
  if DETAIL:
   for i in range(7):
    t=i*pi*2/7;q=u*cos(t)+v*sin(t)
    cylinder("Tool flange recovery bolt",forward(.95)+q*.79,forward(1.03)+q*.79,.080,steel,N=6)
P=root
# Cab interior and belly plates: separate compositional detail, not a baked surface image.
if DETAIL:
 for s0 in [-1,1]:
  # Fixed busbar clamps, cutout cooling ports, and retained armor ribs.
  for j in range(4):
   y=-.43+j*.52
   panel_x("Vent cover with chamfered cut edge",s0*2.93,[(y-.15,4.92),(y+.15,4.92),(y+.18,5.17),(y-.11,5.23)],.125,deep,.02)
   panel_x("Recessed bright vent lip",s0*2.94,[(y-.115,5.12),(y+.120,5.12),(y+.105,5.19),(y-.095,5.19)],.025,steel,.016)
   socket((s0*2.949,y,4.98),(s0,0,0),.035)
  for y,z in [(-.10,6.73),(1.52,6.51),(1.95,6.17)]:
   panel_x("Thick gusset on side armor",s0*2.962,[(y-.23,z-.08),(y+.36,z-.06),(y+.32,z+.075),(y-.17,z+.108)],.18,deep,.025)
  for j in range(5):
   x=s0*(.43+j*.27)
   box("Ventral cast inboard bracket",(x,-2.23,3.70),(.177,.29,.37),blue,.025)
   socket((x,-2.401,3.69),(0,-1,0),.047)
  for j in range(2):
   x=s0*(.7+j*.35)
   pipe("Exposed underhull coolant loop",[(x,-1.44,3.7),(x,-2.53,3.19+j*.12),(x+s0*.42,-2.37,2.88),(x+s0*.60,-1.67,2.97)],.091,oxide)
 # Two deeper phased cockpit elements under the outer tint.
 for u in [.15,.29,.46,.63,.83]:
  cylinder("Low glass electrical graduation",pane(u,.17,.13),pane(u,.22,.12),.017,glow,N=10)
 for u1,u2,v in [(.18,.35,.28),(.59,.77,.23),(.70,.84,.37),(.26,.44,.43)]:
  pipe("Amber interior physical readout strip",[pane(u1,v,.18),pane((u1+u2)*.5,v,.17),pane(u2,v,.16)],.017,glow)
 for i in range(13):
  x=(i-6)*.121
  box("Recessed chin flood bar segment",(x,-3.06,4.13),(.086,.092,.12),glow,.014)
for s in [-1,1]:
 pts=[(s*.58,-2.43,4.29),(s*1.25,-1.84,3.58),(s*1.34,-1.44,2.99)]
 pipe("Load-bearing external power transfer",pts,.18,deep)
 cylinder("Exposed lower piston",pts[0],pts[1],.126,steel,N=16)
 for j in range(4):
  box("Replaceable belly skirt tile",(s*(.49+j*.27),-1.79,3.08),(.27,.37,.56),blue,.037,(V((0,0,1))).to_track_quat("Z","Y"))
  socket((s*(.49+j*.27),-1.99,3.30),(0,-1,0),.051)
for x,y,z,ext in [(-.47,.37,7.55,.67),(.55,1.31,7.51,1.33),(.85,1.88,7.5,1.53),(1.15,2.16,7.45,1.09)]:
 box("Antenna isolated foot",(x,y,z),(.22,.22,.27),deep,.026);cylinder("Radio whip",(x,y,z+.1),(x,y,z+ext),.031,steel,N=12);cylinder("Whip dark cap",(x,y,z+ext-.10),(x,y,z+ext+.055),.040,deep,N=10)
box("Auxiliary roof LIDAR module",(.07,-.52,7.73),(1.2,.78,.53),blue,.059)
for a in [-.33,.31]:
 cylinder("Protected roof instrument",(a,-.95,7.71),(a,-1.04,7.71),.144,oxide,N=16)
for c in [(-1.67,3.83,5.36),(1.55,3.83,5.36)]:
 box("Amber-red recessed aft annunciator",c,(.44,.14,.26),marker,.038)
for j in range(8):
 box("Aft exhaust grill",(0,3.90,4.59+j*.22),(2.46,.27,.125),steel,.016)
# Jig-ready articulation test. Only in final passes.
S.frame_start=1;S.frame_end=90
if DETAIL:
 for a in root.children_recursive:
  if a.type!="EMPTY" or ("hardpoint" in a.name): continue
  ax=2 if "yaw" in a.name else 0
  swing=.095 if "Port" in a.name else -.080
  if "jaw" in a.name: ax=1; swing=.161 if a.name.endswith("-1") else -.161
  for fr,k in [(1,0),(25,1),(53,-.7),(90,0)]:
   a.rotation_euler[ax]=swing*k;a.keyframe_insert("rotation_euler",index=ax,frame=fr)
S.frame_set(1);P=None
# Studio: plain translucent-weighted cyclorama, not included in the asset collection.
bg=V((-.57,.82,0)).normalized();across=V((bg.y,-bg.x,0));profile=[(-250,0),(15,0)]+[(15+10*sin(j*pi/24),10*(1-cos(j*pi/24))) for j in range(1,13)]+[(25,100)]
pnts=[bg*d+across*a+V((0,0,z)) for d,z in profile for a in [-250,250]]
F=[(i*2,i*2+1,i*2+3,i*2+2) for i in range(len(profile)-1)]
floor=mat("Neutral studio backdrop",(.17,.162,.15),None,.01,.67)
o=mesh("Studio cyclorama",pnts,F,floor,0);place(o,"Studio cyclorama",c=ST)
for p in o.data.polygons:p.use_smooth=True
def light(n,xyz,target,energy,size,color,typ="AREA"):
 data=bpy.data.lights.new(n,typ);data.energy=energy;data.color=color
 if typ=="AREA":data.shape="DISK";data.size=size
 else:data.shadow_soft_size=size
 o=bpy.data.objects.new(n,data);o.location=xyz;o.rotation_euler=(V(target)-o.location).to_track_quat("-Z","Y").to_euler();place(o,n,c=ST)
light("Warm softbox key",(-8,-11,16),(0,0,4),5800,8,(1,.89,.71))
light("Hard overhead rim",(6,8,13),(0,0,4.9),7600,5,(.84,.91,1))
light("Side recovery fill",(10,-8,6),(1,-.5,4.0),1900,7,(.73,.82,1))
light("Lower controlled bounce",(-1,-8,3),(0,0,4),460,5,(1,.82,.66))
for j,(x,y,r) in enumerate(engineSpec):light("Warm thrust reflection "+str(j),(x,y,1.22),(x,y,0),145,.33,(1,.34,.05),"POINT")
world=bpy.data.worlds.new("Cool residual sky");S.world=world;world.use_nodes=True;world.node_tree.nodes.get("Background").inputs[0].default_value=(.18,.195,.23,1);world.node_tree.nodes.get("Background").inputs[1].default_value=.24
def cam(n,p,target,ortho=None,lens=57):
 d=bpy.data.cameras.new(n); o=bpy.data.objects.new(n,d);o.location=p;o.rotation_euler=(V(target)-o.location).to_track_quat("-Z","Y").to_euler()
 if ortho:d.type="ORTHO";d.ortho_scale=ortho
 else:d.lens=lens
 place(o,n,c=ST);return o
hero=cam("01 · Low extraction hero",(12.1,-19.6,.98),(-.47,-.94,4.59),None,54)
front=cam("02 · Front orthographic",(0,-29,4.85),(-.12,0,4.82),15.4)
side=cam("03 · Side orthographic",(32,-1.15,4.99),(0,-1.15,4.82),15.4)
rear=cam("04 · Rear orthographic",(0,30,4.85),(0,0,4.82),15.4)
S.camera=hero; S.unit_settings.system="METRIC"
S.render.resolution_x=1450;S.render.resolution_y=1200;S.render.resolution_percentage=100
S.render.engine="CYCLES";S.cycles.use_denoising=False;S.cycles.samples=56;S.view_settings.view_transform="AgX"
S.use_nodes=True;n=S.node_tree.nodes;l=S.node_tree.links
rl=n.get("Render Layers");gg=n.new("CompositorNodeGlare");gg.glare_type="FOG_GLOW";gg.quality="HIGH";gg.threshold=1.75;gg.size=8;gg.mix=-.87
l.new(rl.outputs["Image"],gg.inputs["Image"]);l.new(gg.outputs["Image"],n.get("Composite").inputs["Image"])
S.render.filepath="//hero.png"
if DETAIL:
 for o in bpy.context.selected_objects:o.select_set(False)
 root.select_set(True);bpy.context.view_layer.objects.active=root
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=="VIEW_3D":area.spaces.active.region_3d.view_perspective="CAMERA"
 bpy.ops.wm.save_as_mainfile(filepath=str(D/"Bramble-EX63.blend"),compress=True)
if not DETAIL:
 S.render.engine="BLENDER_WORKBENCH";S.display.shading.light="FLAT";S.display.shading.color_type="SINGLE";S.display.shading.single_color=(.035,.042,.056);S.display.shading.show_shadows=False;S.display.shading.show_cavity=False;S.display.shading.show_object_outline=False;ST.hide_render=False;o.hide_render=True;S.render.film_transparent=True;S.use_nodes=False
 for c,name in [(hero,"block-hero"),(front,"block-front"),(side,"block-side")]:
  S.camera=c;S.render.resolution_percentage=36;S.render.filepath=str(D/(name+".png"));bpy.ops.render.render(write_still=True)
elif os.getenv("QUICK")=="1":
 S.camera=hero;S.cycles.samples=15;S.render.resolution_percentage=53;S.render.filepath=str(D/"quick.png");bpy.ops.render.render(write_still=True)
elif os.getenv("RENDER","1")=="1":
 for c,name,pc,samples in [(hero,"hero",100,56),(front,"front",56,24),(side,"side",56,24),(rear,"rear",56,24)]:
  S.camera=c;S.cycles.samples=samples;S.render.resolution_percentage=pc;S.render.filepath=str(D/(name+".png"));bpy.ops.render.render(write_still=True)

