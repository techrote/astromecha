import bpy, math, random, os
from mathutils import Vector
from math import pi,sin,cos
from pathlib import Path
D=Path(os.getenv('OUT_DIR',str(Path(__file__).resolve().parent))); D.mkdir(parents=True,exist_ok=True); random.seed(63)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
def mat(n,c,metal=.45,rough=.37,wear=0,em=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True
 N=m.node_tree.nodes; L=m.node_tree.links; p=N.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 if em:p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=em
 if wear:
  co=N.new('ShaderNodeTexCoord'); no=N.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=5;no.inputs['Detail'].default_value=5;L.new(co.outputs['Object'],no.inputs['Vector'])
  ramp=N.new('ShaderNodeValToRGB'); e=ramp.color_ramp.elements;e[0].position=.31;e[0].color=(.055,.020,.007,1);e[1].position=.48;e[1].color=(*c,1); r=e.new(.43);r.color=(*(v*.63 for v in c),1)
  L.new(no.outputs['Fac'],ramp.inputs[0]);L.new(ramp.outputs[0],p.inputs['Base Color'])
  f=N.new('ShaderNodeTexNoise');f.inputs['Scale'].default_value=47; f.inputs['Detail'].default_value=3;L.new(co.outputs['Object'],f.inputs['Vector'])
  b=N.new('ShaderNodeBump');b.inputs['Strength'].default_value=.19;b.inputs['Distance'].default_value=.009;L.new(f.outputs['Fac'],b.inputs['Height']);L.new(b.outputs[0],p.inputs['Normal'])
 return m
steel=mat('Slate · baked enamel over steel',(.037,.062,.081),.42,.43,1)
pale=mat('Chalk ceramic · stained edges',(.48,.404,.31),.33,.46,1)
deep=mat('Cast carbon steel',(.026,.034,.039),.66,.42,1)
edge=mat('Burnished forged steel',(.20,.23,.23),.78,.29,1)
brass=mat('Ochre tubing · exposed alloy',(.87,.41,.064),.54,.37,1)
orange=mat('Vellen · oxide-orange warning paint',(.73,.18,.026),.25,.42,1)
dark=mat('Hard rubber and dark socket interiors',(.012,.018,.022),.2,.52)
amber=mat('Amber instrument / thruster ceramic', (1,.31,.038),.15,.27,0,4.8)
lamp=mat('Work lighting · hot core', (1,.46,.15),.2,.24,0,3.5)
glass=mat('Smoke bronze laminated cockpit',(.012,.007,.003),.14,.27)
gp=glass.node_tree.nodes.get('Principled BSDF');gp.inputs['Coat Weight'].default_value=.09;gp.inputs['Coat Roughness'].default_value=.42;gp.inputs['Specular IOR Level'].default_value=.11;gp.inputs['Metallic'].default_value=.02
# Tinted, non-mirror windshield. Deliberate gentle direction-dependent lobe avoids
# reflecting the entire studio key as an opaque grey rectangle.
gt=glass.node_tree; gn=gt.nodes; gl=gt.links
dif=gn.new('ShaderNodeEmission'); dif.inputs['Color'].default_value=(.036,.019,.008,1); dif.inputs['Strength'].default_value=.42
gloss=gn.new('ShaderNodeBsdfGlossy'); gloss.inputs['Color'].default_value=(.52,.34,.15,1); gloss.inputs['Roughness'].default_value=.38
mx=gn.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.009;gl.new(dif.outputs[0],mx.inputs[1]);gl.new(gloss.outputs[0],mx.inputs[2]);gl.new(mx.outputs[0],gn.get('Material Output').inputs['Surface'])
stencil=mat('Stencilled warm chalk',(.66,.62,.49),.22,.56)
floor=mat('Studio only',(.039,.046,.050),.10,.7)
root=None
def orient(o,v,axis='Z'):o.rotation_euler=Vector(v).to_track_quat(axis,'Y').to_euler();return o
def reg(o,n,m,b):
 o.name=n; o.data.materials.append(m)
 if root:o.parent=root
 if b:
  mod=o.modifiers.new('Rounded machined edges','BEVEL');mod.width=b*.40;mod.segments=1
  mod=o.modifiers.new('Area-weighted normals','WEIGHTED_NORMAL')
 return o
def group(n,p=(0,0,0),parent=None):
 o=bpy.data.objects.new(n,None);S.collection.objects.link(o);o.empty_display_type='PLAIN_AXES';o.empty_display_size=.25
 if parent:o.parent=parent
 o.location=p;return o
def box(n,p,d,m,b=.06,rot=None):
 bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object
 for v in o.data.vertices:
  for i in range(3):v.co[i]*=d[i]
 if rot:o.rotation_euler=rot
 return reg(o,n,m,b)
def poly(n,v,f,m,b=.035):
 me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.validate();me.update()
 o=bpy.data.objects.new(n,me);S.collection.objects.link(o);return reg(o,n,m,b)
def wedge(n,p,d,m,b=.10,taper=.16):
 x,y,z=p;w,l,h=(i/2 for i in d)
 a=[(-w,-l+.18*h,-h),(w,-l+.18*h,-h),(w,l,-h),(-w,l,-h),(-w*(1-taper),-l+.85*h,h),(w*(1-taper),-l+.85*h,h),(w*(1-taper),l-.22*h,h),(-w*(1-taper),l-.22*h,h)]
 return poly(n,[(x+i,y+j,z+k) for i,j,k in a],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,b)
def cyl(n,a,b,r,m,verts=16,r2=None,bev=.022):
 a,b=Vector(a),Vector(b);p=(a+b)/2;d=(b-a).length
 bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=r,radius2=r if r2 is None else r2,depth=d,location=p)
 o=orient(bpy.context.object,b-a);return reg(o,n,m,bev)
def bolts_x(x,y,z,sy,sz,sign=1,size=.058):
 for yy in [-sy,sy]:
  for zz in [-sz,sz]:cyl('Recessed hex anchor',(x,y+yy,z+zz),(x+.045*sign,y+yy,z+zz),size,edge,6,bev=.008)
def boltF(x,y,z,size=.06):cyl('Face hex anchor',(x,y,z),(x,y-.045,z),size,edge,6,bev=.009)
def tube(n,pts,r,m):
 cu=bpy.data.curves.new(n,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=3;cu.resolution_u=12
 sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
 for v,p in zip(sp.bezier_points,pts):v.co=p;v.handle_left_type=v.handle_right_type='AUTO'
 ob=bpy.data.objects.new(n,cu);S.collection.objects.link(ob);return reg(ob,n,m,0)
def ann(n,c,r1,r2,h,m):
 x,y,z=c; k=40; vv=[]
 for zz,r in [(z-h/2,r1),(z+h/2,r1),(z-h/2,r2),(z+h/2,r2)]:vv.extend((x+r*cos(2*pi*i/k),y+r*sin(2*pi*i/k),zz) for i in range(k))
 ff=[]
 for i in range(k):
  j=(i+1)%k;ff += [(i,j,k+j,k+i),(2*k+j,2*k+i,3*k+i,3*k+j),(j,i,2*k+i,2*k+j),(k+i,k+j,3*k+j,3*k+i)]
 return poly(n,vv,ff,m,.014)
def quad(n,v,m):return poly(n,v,[(0,1,2,3)],m,0)
body=group('V63_BRAMBLE · vehicle root');root=body
wedge('Forged central pressure chassis',(0,.40,3.35),(3.25,4.50,2.35),deep,.17)
wedge('Lower equipment saddle',(0,-.12,2.39),(2.67,3.00,.86),steel,.10)
box('Arm through-frame',(0,.02,3.78),(6.25,1.20,.76),deep,.13)
box('Backpack radiator-cage',(0,1.90,3.96),(3.6,1.46,1.91),deep,.12)
for x in [-.95,0,.95]:
 box('Rear removable service panel',(x,2.75,4.02),(.8,.22,1.08),steel)
 for z in [3.68,3.84,4.0,4.16,4.32]:box('Recessed cooling vane',(x,2.884,z),(.59,.06,.07),edge,.012)
for z in [3.0,3.27]:
 box('Reactor rear strake',(0,2.24,z),(3.3,.54,.12),edge)
wedge('Slanted crew pressure wedge',(0,-1.58,3.96),(2.57,2.3,1.91),deep,.12,.19)
wedge('Chalk brow with bolted mounting pads',(0,-1.48,4.88),(2.47,.72,.38),pale,.075)
wedge('Chalk chin beam',(0,-2.27,3.35),(2.51,.68,.44),pale,.085,.04)
g=[(-1.04,-2.65,3.53),(1.04,-2.65,3.53),(.93,-2.08,4.77),(-.93,-2.08,4.77)]
quad('Single dark slanted windscreen',g,glass)
for i in range(4):
 a=g[i];b=g[(i+1)%4]
 cyl('Windscreen frame rebate',a,b,.073,edge,12,bev=.012)
for k in [-1,1]:
 tube('Ochre welded grab and glass protection rail',[(k*1.18,-2.28,3.22),(k*1.27,-2.63,3.49),(k*1.16,-2.25,4.34),(k*1.06,-1.89,4.78),(k*.94,-1.76,4.96)],.057,brass)
 for x in [.38,.95]:
  boltF(k*x,-2.57,3.33,.071);boltF(k*x,-1.87,4.89,.065)
 # double armor shoulders: rough chalk nose with orange diagonal, tapering slate wedge behind
 q=wedge('Slate cheek outer cowl',(k*1.79,-.50,4.17),(1.08,2.50,1.34),steel,.07,.14);
 q=wedge('Chalk replaceable nose cheek',(k*1.65,-1.76,4.0),(.82,1.04,1.23),pale,.075,.03)
 x=k*2.063
 for u in [0,.30]:
  quad('Screenprinted diagonal hazard slash',[(x,-2.236,3.76+u),(x,-2.236,3.89+u),(x,-1.39,4.29+u),(x,-1.39,4.16+u)],orange)
 bolts_x(x,-1.74,4,.35,.40,k)
 bolts_x(k*2.33,-.28,4.13,.70,.48,k)
 # lamp pod on elevated mount: four optical bores within worn pod
 box('Raised headlight mounting foot',(k*2.23,.03,4.99),(.55,.66,.78),deep)
 w=wedge('Chamfered four-element flood pod',(k*2.36,-.15,5.34),(1.20,1.19,.75),steel,.12)
 box('Cast flood surround',(k*2.36,-.791,5.35),(.91,.15,.67),edge)
 for xx in [-.195,.195]:
  for zz in [-.148,.148]:
   x0=k*2.36+xx; z=5.35+zz
   cyl('Flood occlusion cup',(x0,-.878,z),(x0,-.971,z),.165,dark,12)
   cyl('Warm worklight lens',(x0,-.956,z),(x0,-.982,z),.112,lamp,20)
 # moveable plates and yellow handles on rear cassette
 box('Rear power cassette',(k*1.96,1.65,4.25),(1.03,1.33,1.13),steel,.11)
 box('Cassette layered external face',(k*2.49,1.67,4.24),(.10,1.09,.87),pale,.047)
 bolts_x(k*2.55,1.67,4.24,.42,.32,k)
 tube('Cassette U grab rail',[(k*2.18,1.07,4.80),(k*2.21,1.11,5.05),(k*2.21,1.96,5.05),(k*2.18,2.09,4.79)],.052,brass)
 for j in range(4):
  y=-.72+j*.23
  box('Paired cabin cooling slot',(k*1.0,y,2.96),(.17,.155,.68),edge,.022)
# equipment roof, stub aerials
for x,y,h in [(-.83,.7,.62),(.46,.90,1.27),(.78,1.15,1.49),(1.02,1.32,1.26)]:
 box('Aerial insulated foot',(x,y,4.96),(.132,.132,.28),edge,.025)
 cyl('Insulated aerial',(x,y,5.08),(x,y,5.08+h),.022,deep,12,bev=.006)
 cyl('Aerial cap',(x,y,5.05+h),(x,y,5.085+h),.042,edge,12)
box('Roof survey and comms block',(0,-.38,5.15),(.93,.62,.42),steel)
for x in [-.28,.06,.29]:cyl('Survey sensor blank',(x,-.72,5.15),(x,-.75,5.15),.087,edge,12)
# warm chin lamps
box('Chin landing-light socket',(0,-2.27,3.07),(1.20,.46,.29),deep,.063)
for i in range(6):box('Warm landing-light lens',((i-2.5)*.155,-2.52,3.07),(.095,.075,.10),lamp,.022)
# Low reflection-lines across dark glazing, geometric instrument suggestion without UI
for x1,x2,z in [(-.73,-.38,3.78),(-.34,-.06,3.78),(.48,.79,3.72)]:
 y=-2.65+.57*(z-3.53)/1.24-.012
 cyl('Induction-lit lower canopy seam',(x1,y,z),(x2,y,z),.009,amber,8,bev=.002)
# modular side manipulators, strong broad shoulder and heavy elbows
for s in [-1,1]:
 root=group(('Port' if s<0 else 'Starboard')+' shoulder yaw',parent=body)
 cyl('Shoulder yaw steel swivel',(s*2.37,-.12,3.73),(s*3.10,-.12,3.73),.73,deep,28)
 cyl('Shoulder actuator cap',(s*2.94,-.12,3.73),(s*3.36,-.12,3.73),.59,edge,24)
 a=(s*3.18,-.32,3.36); b=(s*3.53,-.77,2.70 if s>0 else 2.49)
 cyl('Powerful diagonal upper link',a,b,.49,deep,8)
 for dx in [-.30,.30]:
  cyl('Hydraulic rod',(s*3.02+dx,-.15,3.55),(s*3.51+dx,-.80,b[2]),.097,edge)
  cyl('Hydraulic jacket',(s*3.02+dx,-.15,3.55),(s*3.32+dx,-.54,b[2]+.39),.157,deep)
 box('Upper arm blunt armor hood',(s*3.30,-.42,3.40),(1.27,1.34,1.12),steel,.17,(-.38,0,s*.06))
 box('Pale shoulder forward patch',(s*3.29,-1.04,3.51),(.95,.13,.64),pale,.073,(-.12,0,0))
 tube('Tethered top-side cable',[(s*2.2,.25,3.81),(s*2.84,.65,4.44),(s*3.36,.08,4.22),(s*3.57,-.48,3.12)],.057,brass)
 for x in [-.29,.29]: boltF(s*3.31+x,-1.11,3.55)
 shoulder=root
 root=group(('Port' if s<0 else 'Starboard')+' elbow pitch',parent=shoulder)
 cyl('Joint rotating elbow face',(s*3.16,b[1],b[2]),(s*3.95,b[1],b[2]),.46,edge,24)
 for ang in range(0,360,60):
  t=math.radians(ang);yy=b[1]+.32*cos(t);zz=b[2]+.32*sin(t)
  cyl('Elbow cap button',(s*3.95,yy,zz),(s*4.0,yy,zz),.066,deep,8)
 if s>0:
  arm=box('Wide chalk clamp shoulder',(3.75,-1.05,2.58),(1.26,1.48,1.22),pale,.15,(-.28,.14,-.08))
  box('Slate forearm bottom sheath',(3.77,-.95,1.90),(1.08,1.11,.56),steel,.12)
  box('Orange clamp safety band',(3.82,-1.735,2.51),(1.02,.09,.18),orange,.027)
  for x in [3.42,4.08]:
   boltF(x,-1.77,2.84)
   cyl('Clamp two-stage piston',(x,-1.14,2.22),(x,-1.32,1.27),.092,edge)
   cyl('Piston shroud',(x,-1.14,2.25),(x,-1.25,1.65),.151,deep)
  wr=root;root=group('Starboard utility wrist · jaw',parent=wr)
  box('Replaceable grapple knuckle',(3.75,-1.20,1.56),(1.15,.78,.55),deep,.083)
  for k in [-1,1]:
   x=3.75+k*.44
   tube('Ochre jaw cover rail',[(x,-1.62,1.81),(x+k*.13,-1.72,1.65),(x+k*.07,-1.74,1.36)],.057,brass)
   p0=(x,-1.31,1.52);p1=(x+k*.10,-1.30,.98);p2=(x-k*.15,-1.68,.70);p3=(x-k*.31,-1.87,.85)
   cyl('Boxed grapple proximal span',p0,p1,.223,deep,8,.18)
   cyl('Boxed grapple curved lower link',p1,p2,.179,steel,8,.14)
   cyl('Worn replaceable jaw finger',p2,p3,.138,edge,8,.086)
 else:
  wrist=root;root=group('Port primary hardpoint · extraction auger',parent=wrist)
  p0=Vector((-3.59,-1.22,2.44)); direction=Vector((-.13,-1,-.22)).normalized()
  at=lambda k:p0+direction*k
  mount=orient(box('Massive replaceable drive casing',at(.25),(1.36,1.28,1.32),steel,.132),direction)
  rim=orient(box('Hazard orange collar frame',at(.83),(1.08,1.04,.34),orange,.082),direction)
  side=orient(box('Dark drive face',at(1.02),(1.0,.99,.24),deep,.07),direction)
  cyl('Machined supported shaft',at(.84),at(1.49),.38,edge,24)
  cyl('Auger shank',at(1.30),at(2.82),.34,deep,24,.095)
  U=direction.cross(Vector((0,0,1))).normalized();V=direction.cross(U).normalized()
  vv=[];ff=[]; steps=116
  for i in range(steps+1):
   t=i/steps; ang=t*2*pi*2.45; rr=.54*(1-.78*t); pos=at(1.30+t*1.54); q=(U*cos(ang)+V*sin(ang)); inr=.26*(1-.74*t)
   vv += [pos+q*inr,pos+q*rr,pos+q*rr+direction*.073,pos+q*inr+direction*.073]
   if i:
    k=(i-1)*4
    for j in range(4):ff.append((k+j,k+(j+1)%4,k+4+(j+1)%4,k+4+j))
  ff.extend([(3,2,1,0),tuple(steps*4+j for j in range(4))])
  poly('Continuous profiled extraction helix',vv,ff,edge,.022)
  cyl('Replaceable carbide tip',at(2.73),at(3.02),.115,brass,12,.023)
  for j in range(4):
   x=at(.29)+U*(.60 if j%2 else -.60)+V*(.60 if j//2 else -.60)
   cyl('External repair tube',x,x+direction*.70,.063,brass)
# removable clustered hovering engines, real nested throat geometry
for i,(x,y,r) in enumerate([(-.72,-.62,.56),(.72,-.62,.59),(0,.81,.57)]):
 root=group('Detachable main hover bell %d'%(i+1),parent=body)
 cyl('Bell actuator pack',(x,y,2.22),(x,y,1.56),r+0.12,deep,22)
 ann('Machined outside bell',(x,y,1.27),r+.135,r-.09,.44,edge)
 ann('Dark middle collar',(x,y,1.52),r+.185,r+.01,.34,deep)
 ann('Recessed fiery ceramic ring',(x,y,1.055),r-.10,r-.24,.13,amber)
 cyl('Deep warm engine core',(x,y,1.04),(x,y,1.09),r-.235,lamp,28)
 for j in range(8):
  t=2*pi*j/8;p=(x+(r+.03)*cos(t),y+(r+.03)*sin(t),1.57)
  o=box('Alternating bolted bell armour',p,(.24,.13,.40),steel if j%3 else pale,.037,(0,0,t+pi/2))
root=body
# primary nameplate on right slate cheek, recorded as 3D model marking
def letters(n,string,p,scale,rot):
 c=bpy.data.curves.new(n,'FONT');c.body=string;c.size=scale;c.align_x='CENTER';c.align_y='CENTER'
 o=bpy.data.objects.new(n,c);S.collection.objects.link(o);o.location=p;o.rotation_euler=rot;reg(o,n,stencil,0)
letters('Vellen asset stencil','V-63',(2.390,.09,4.21),.44,(pi/2,0,pi/2))

# Exposed conduits on the protected hull and asymmetrical bolt-on appliques
for k in [-1,1]:
 x=k*2.28
 for y in [-.55,.07,.70]:
  # Side armor plate construction deliberately breaks up thickness and face size
  box('Cheek lock clamp',(x,y,3.52),(.21,.23,.28),edge,.033)
  cyl('Cheek bracket pin',(x,y,3.44),(x+k*.18,y,3.44),.061,deep,8)
 for y,z in [(.45,4.52),(.62,3.91),(-.38,3.67)]:
  box('Side cold-rolled doubler',(k*2.23,y,z),(.13,.42,.19),deep,.028)
  cyl('Side doubler pin',(k*2.30,y,z),(k*2.38,y,z),.041,brass,8)
 for j in range(3):
  tube('Protected power loop on flank',[(k*1.48,.96,2.56+j*.11),(k*2.10,1.00,2.68+j*.13),(k*2.02,.48,2.76+j*.13),(k*1.64,.22,2.88+j*.13)],.040,edge if j!=1 else brass)
 for y in [-1.07,-.70,-.33]:
  box('Ventral skirt patch',(k*1.36,y,2.14),(.37,.31,.65),steel,.083,(-.15,-k*.25,0))
 for j in range(4):
  x=k*(.84+.13*j)
  box('Protected belly vent slot',(x,-1.98,2.77),(.079,.12,.19),dark,.013)
 # Bank of notched metal parts under brow
 for j in range(4):
  x=k*(1.08+.123*j)
  box('Recessed cheek sill vent',(x,-2.28,3.15),(.09,.09,.16),deep,.016)
# Give the compact cockpit a deep copper-black pane etched only at the lower corners
for k in [-1,1]:
 for j in range(3):
  a=k*(.55+.112*j)
  def pane(x,z):return (x,-2.65+.57*(z-3.53)/1.24-.015,z)
  cyl('Copper behind-glass trace',pane(a,3.70),pane(a,3.80+.026*j),.008,amber,8,bev=.001)
  cyl('Copper trace terminal',pane(a,3.80+.026*j),pane(a-k*.053,3.85+.026*j),.008,amber,8,bev=.001)

# Heavier cheek-to-engine transition: individual hanging rollers, skirts and service doors.
for k in [-1,1]:
 wedge('Ceramic articulated lower cheek',(k*1.10,-1.37,2.72),(.48,.90,.90),pale,.048,.11)
 cyl('Side vent gate wheel',(k*1.43,-.65,2.73),(k*1.59,-.65,2.73),.22,edge,18)
 cyl('Visible lower-brace cylinder',(k*.94,-1.28,3.23),(k*1.23,-1.37,2.32),.125,edge,12)
 cyl('Visible lower-brace sleeve',(k*.94,-1.28,3.23),(k*1.13,-1.34,2.72),.182,deep,10)
 tube('Lower torque rail return',[(k*1.53,-.52,2.13),(k*1.63,-1.00,2.22),(k*1.52,-1.33,2.40)],.061,brass)
 for j in range(3):
  box('Gapped sloping bell skirt tile',(k*(.39+j*.40),-.99,1.88),(.34,.14,.53),steel,.053,(.22,k*.20,k*.12))
  boltF(k*(.39+j*.4),-1.09,1.91,.039)
 for j in range(2):
  x=k*(.47+j*.38)
  box('Undercab electrical cassette',(x,-1.71,2.50),(.33,.35,.44),steel,.044,(.08,k*.13,0))
  box('Oxide grounding tab',(x,-1.919,2.48),(.13,.07,.19),orange,.025)
 # Riveted panels, bent seams, and anchor bolts on primary outer side
 for y in [-1.37,-.92,-.46,.04,.52]:
  cyl('Recessed slate-panel rivet',(k*2.34,y,3.84),(k*2.39,y,3.84),.037,edge,8)
 for x in [-.76,-.42,.42,.76]:
  box('Chalk brow segmented bracket',(x,-1.96,4.99),(.23,.25,.13),edge,.037)
# Warm tips expose thrust geometry below the flared cowls, without a detached VFX plume.
for i,(x,y,r) in enumerate([(-.72,-.62,.56),(.72,-.62,.59),(0,.81,.57)]):
 root=bpy.data.objects['Detachable main hover bell %d'%(i+1)]
 ann('Hot split exit gasket',(x,y,1.033),r-.014,r-.10,.08,amber)
 root=body


def slab(n,c,verts,thickness,m,axis='x',sign=1):
 # lengths in plate-local coordinates. The clipped contour is extruded, not painted.
 ax,ay,az=c
 def point(u,v,k):
  if axis=='x': return ax+k,ay+u,az+v
  if axis=='y': return ax+u,ay+k,az+v
  return ax+u,ay+v,az+k
 k=len(verts);v=[point(x,y,d*thickness*.5) for d in [-1,1] for x,y in verts]
 f=[tuple(range(k-1,-1,-1)),tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
 return poly(n,v,f,m,.026)
root=body
# Remove bluff rectangular badges and replace with distinctly angular multi-layer structural shells.
for ob in list(bpy.data.objects):
 if ob.name.startswith(('Slate cheek outer cowl','Chalk replaceable nose cheek','Screenprinted diagonal hazard slash','Chamfered four-element flood pod','Cast flood surround','Flood occlusion cup','Warm worklight lens','Wide chalk clamp shoulder','Orange clamp safety band','Vellen asset stencil')):
  bpy.data.objects.remove(ob,do_unlink=True)
for k in [-1,1]:
 # deep flanges and contrasting chamfered side carapace
 x=k*2.21
 outline=[(-1.28,-.28),(-1.13,-.58),(.86,-.62),(1.15,-.28),(1.17,.45),(.83,.63),(-.86,.68),(-1.24,.40)]
 slab('Forged stepped cheek bulkhead',(x,-.56,4.07),outline,.63,deep)
 outline=[(-1.21,-.21),(-1.01,-.48),(.67,-.53),(1.08,-.34),(1.09,.48),(.79,.60),(-.67,.57),(-1.13,.38)]
 slab('Ribbed slate broadside armor',(k*2.58,-.58,4.10),outline,.20,steel)
 slab('Chalk sacrificial beveled cheek',(k*2.67,-1.16,4.17),[(-.56,-.34),(-.36,-.51),(.27,-.49),(.57,-.26),(.52,.53),(.34,.64),(-.32,.56),(-.59,.34)],.22,pale)
 # flush orange hazard bands limited to the nose face
 for dz in [-.13,.13]:
  slab('Literal oxide diagonal cheek stripe',(k*2.785,-1.15,4.24+dz),[(-.55,-.19),(-.53,-.04),(.51,.32),(.50,.18)],.007,orange)
 for y,z in [(-1.52,4.56),(-1.52,3.89),(-.82,4.65),(-.83,3.86),(.13,4.48),(.27,3.94)]:
  cyl('Countersunk armour hold-down',(k*2.68,y,z),(k*2.82,y,z),.055,edge,8,bev=.008)
 for y in [-.39,-.08,.22]:
  slab('Riveted long corner cleat',(k*2.69,y,3.64),[(-.12,-.07),(.10,-.07),(.14,.05),(-.09,.13)],.10,edge)
 # Deep lamp pockets. Rectangular amber slits behind shadowed separation walls, not luminous eyes.
 xx=k*(2.35 if k==1 else 2.20); h=5.38 if k==1 else 5.08
 box('Light bar forged foot',(xx,.16,h-.29),(1.42,.94,.67),deep,.10)
 slab('Slanted lamp visor and heat sink',(xx,-.55,h),[(-.77,-.25),(-.62,-.47),(.55,-.43),(.81,-.21),(.81,.25),(.59,.47),(-.52,.43),(-.78,.26)],.76,steel,axis='y')
 box('Black lamp recess',(xx,-.965,h),(.83,.13,.50),dark,.062)
 box('Light visor top lip',(xx,-1.07,h+.31),(1.12,.33,.17),deep,.039)
 for a in [-1,1]:
  box('Protected rectangular lamp',(xx+a*.18,-1.055,h),(.27,.095,.26),lamp,.039)
  box('Visor cheek protection',(xx+a*.47,-1.04,h),(.18,.22,.56),edge,.045)
 for x1 in [-.54,.53]:
  for z1 in [-.26,.28]:boltF(xx+x1,-1.17,h+z1,.057)
 # Split plates and register maintenance wedges on power stack.
 for yy in [1.06,1.70,2.34]:
  slab('Reactor deck lower spliced armour',(k*1.63,yy,2.89),[(-.22,-.27),(.16,-.31),(.25,-.11),(.16,.19),(-.18,.26),(-.29,.06)],.29,steel)
 for yy in [1.15,1.55,1.87]:
  cyl('Rear service-panel end pin',(k*2.45,yy,4.04),(k*2.61,yy,4.04),.07,edge,8)
root=bpy.data.objects['Starboard elbow pitch']
slab('Forged trapezoid outer clamp carapace',(3.90,-1.31,2.48),[(-.60,-.37),(-.50,-.56),(.29,-.56),(.63,-.34),(.56,.51),(.31,.66),(-.38,.58),(-.55,.32)],.67,pale,axis='y')
for z in [2.37,2.62]:
 slab('Bespoke safety slash on clamp',(3.90,-1.648,z),[(-.44,-.06),(.43,.15),(.43,.27),(-.44,.06)],.013,orange,axis='y')
for x in [3.52,4.20]:
 for z in [2.10,2.91]:boltF(x,-1.69,z,.062)
root=bpy.data.objects['Starboard utility wrist · jaw']
for k in [-1,1]:
 x=3.75+k*.52
 cyl('External cast jaw backbone',(x,-1.22,1.60),(x+k*.06,-1.36,.93),.22,edge,8,.15)
 box('Impact pad with drilled exposed studs',(x,-1.62,1.25),(.29,.36,.53),deep,.040,(-.26,k*.17,0))
root=bpy.data.objects['Port primary hardpoint · extraction auger']
p0=Vector((-3.59,-1.22,2.44)); direction=Vector((-.13,-1,-.22)).normalized()
U=direction.cross(Vector((0,0,1))).normalized();V=direction.cross(U).normalized()
for i in range(8):
 t=i*pi/4;q=U*cos(t)+V*sin(t)
 p=p0+direction*1.20+q*.43
 cyl('Heavy replaceable extraction head shoe',p,p+direction*.38,.155,edge,8,.132)
 cyl('Carbide insert on roughing collar',p+direction*.31,p+direction*.48,.088,brass,7,.069)
for k in [-1,1]:
 p=p0+U*k*.65+V*.15
 tube('External bending tube round drive casing',[p+direction*.02,p+direction*.18+V*.22,p+direction*.70+V*.22,p+direction*.91],.047,brass)
root=body

# Pivot origins move to the actual bearings. Reparent offsets are kept in bind pose.
bpy.context.view_layer.update()
for g in list(body.children_recursive):
 if g.type!='EMPTY': continue
 side=-1 if g.name.startswith('Port') else 1
 pivot=None
 if 'shoulder yaw' in g.name:pivot=(side*2.70,-.12,3.73)
 elif 'elbow pitch' in g.name:pivot=(side*3.53,-.77,2.70 if side>0 else 2.49)
 elif 'utility wrist' in g.name:pivot=(3.75,-1.20,1.56)
 elif 'primary hardpoint' in g.name:pivot=(-3.59,-1.22,2.44)
 elif 'hover bell' in g.name:
  i=int(g.name[-1])-1;x,y,_=[(-.72,-.62,.56),(.72,-.62,.59),(0,.81,.57)][i];pivot=(x,y,1.98)
 if pivot:
  children=[(ch,ch.matrix_world.copy()) for ch in g.children]
  bpy.context.view_layer.update()
  old=g.matrix_world.copy();old.translation=Vector(pivot);g.matrix_world=old
  bpy.context.view_layer.update()
  for ch,m in children:ch.matrix_world=m
  bpy.context.view_layer.update()
  g['part_role']=g.name
  g['review_note']='Articulation pivot for posing and separation; physical envelopes and collisions not yet qualified.'

letters('Side maintenance stencil','V-63',(2.705,.09,4.25),.38,(pi/2,0,pi/2))
# separate presentation objects
root=None
studio=group('PRESENTATION · lights and ground')
def light(n,p,w,size,c,target=(0,0,3),kind='AREA'):
 d=bpy.data.lights.new(n,kind);d.energy=w;d.color=c
 if kind=='AREA':d.shape='DISK';d.size=size
 else:d.shadow_soft_size=size
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);o.parent=studio;o.location=p;orient(o,Vector(target)-o.location,'-Z')
light('Large soft key',(-6,-8,11),3000,4.2,(1,.80,.61))
light('Cool high rim',(5,5,8),2900,3.6,(.54,.66,.85))
light('Hull front fill',(6,-7,6),620,5,(.60,.74,1))
light('Wide overhead',(-1,1,11),930,5,(.93,.85,.75))
for p in [(-.72,-.62,.86),(.72,-.62,.86),(0,.81,.86)]:light('Warm hover spill',p,78,.30,(1,.31,.065),kind='POINT')
# Seamless curved studio sweep, separate from the editable asset.
bg=Vector((-13,16,0)).normalized(); across=Vector((bg.y,-bg.x,0))
profile=[(-75,.20),(20,.20)]+[(20+7*sin(j*pi/24),.20+7*(1-cos(j*pi/24))) for j in range(1,13)]+[(27,70)]
vv=[list(bg*d+across*a+Vector((0,0,z))) for d,z in profile for a in [-85,85]]
ff=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(profile)-1)]
o=poly('Studio cyclorama only',vv,ff,floor,0);o.parent=studio
for f0 in o.data.polygons:f0.use_smooth=True
W=bpy.data.worlds.new('Cool neutral dock');S.world=W;W.use_nodes=True;W.node_tree.nodes.get('Background').inputs[0].default_value=(.15,.19,.24,1);W.node_tree.nodes.get('Background').inputs[1].default_value=.21
def cam(n,p,tar,sc):
 d=bpy.data.cameras.new(n);d.type='ORTHO';d.ortho_scale=sc
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);o.location=p;orient(o,Vector(tar)-o.location,'-Z');return o
hero=cam('01 · Hero front starboard',(13,-16,4.25),(-.18,-.82,3.42),11.95)
front=cam('02 · Front orthographic',(0,-19,3.42),(0,0,3.37),10.1)
side=cam('03 · Side orthographic',(18,-.52,3.30),(0,-.52,3.26),10.0)
back=cam('04 · Rear three quarter',(-11,15,7.6),(0,0,3.22),10.4)

# One review pose animation: independent mechanical group usage, not rig-range qualification.
S.frame_start=1;S.frame_end=100
for g in body.children_recursive:
 if g.type!='EMPTY':continue
 if 'shoulder yaw' in g.name: ax=2; swing=.105 if g.name.startswith('Port') else -.105
 elif 'elbow pitch' in g.name: ax=0; swing=.18 if g.name.startswith('Port') else -.13
 elif 'utility wrist' in g.name: ax=1; swing=.16
 elif 'hover bell' in g.name: ax=0; swing=.073
 else:continue
 for frame,m in [(1,0),(27,1),(50,0),(74,-.55),(100,0)]:
  g.rotation_euler[ax]=swing*m;g.keyframe_insert(data_path='rotation_euler',index=ax,frame=frame,group='Review sweep')
 if g.animation_data and g.animation_data.action:g.animation_data.action.name='Pose check | '+g.name
S.frame_set(1)

S.camera=hero;S.render.engine='CYCLES';S.cycles.samples=28;S.cycles.use_denoising=False
S.render.resolution_x=1400;S.render.resolution_y=1100;S.render.resolution_percentage=100
S.view_settings.view_transform='AgX';S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGB'
S.unit_settings.system='METRIC'
for o in bpy.context.selected_objects:o.select_set(False)
body.select_set(True);bpy.context.view_layer.objects.active=body
for scr in bpy.data.screens:
 for a in scr.areas:
  if a.type=='VIEW_3D':
   a.spaces.active.region_3d.view_perspective='CAMERA'
S.render.filepath='//bramble-hero.png'
bpy.ops.wm.save_as_mainfile(filepath=str(D/'v63-bramble.blend'),compress=True)
if os.getenv('RENDER','1')=='1':
 for c,name,pct in [(hero,'bramble-hero',100),(front,'bramble-front',61),(side,'bramble-side',61),(back,'bramble-rear',64)]:
  S.camera=c; S.render.filepath=str(D/name)+'.png'; S.render.resolution_percentage=pct; S.cycles.samples=37 if pct==100 else 18
  bpy.ops.render.render(write_still=True)

