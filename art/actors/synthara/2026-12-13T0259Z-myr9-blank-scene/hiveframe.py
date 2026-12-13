# MYR-9. Blank scene, no imported meshes. Blender Z-up, forward -Y.
from math import pi, sin,cos
from mathutils import Vector
import bpy, json, os
from pathlib import Path
D=Path(__file__).parent
V=Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
G=bpy.data.collections.new('MYR-9 experimental assembly');S.collection.children.link(G)
def mat(n,r,metal=.25,rough=.43,em=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*r,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*r,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 if em: p.inputs['Emission Color'].default_value=(*r,1);p.inputs['Emission Strength'].default_value=em
 return m
bone=mat('Chalk shell',(.68,.62,.45),.22,.39);teal=mat('Oxidized blue green',(.024,.14,.127),.35);titan=mat('Pressure cast graphite',(.050,.042,.030),.55);gold=mat('Bronze edge collars',(.35,.21,.058),.72);violet=mat('Growth violet',(.27,.060,.48),.52,.27,.12);amber=mat('Amber optics',(.94,.28,.026),.28,.26,2.0);smoked=mat('Smoked amethyst glazing',(.09,.04,.14),.46,.19)
def own(o,p):
 for c in list(o.users_collection): c.objects.unlink(o)
 G.objects.link(o)
 if p:
  bpy.context.view_layer.update();t=o.matrix_world.copy();o.parent=p;o.matrix_world=t
 return o
def E(n,coords,p=None):
 o=bpy.data.objects.new(n,None);o.location=coords;return own(o,p)
def mesh(n,vs,fs,p,m,b=.04):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update()
 o=bpy.data.objects.new(n,me);own(o,p);o.data.materials.append(m)
 if b:
  w=o.modifiers.new('Cast edge','BEVEL');w.width=b;w.segments=2
  w=o.modifiers.new('Weighted surface normals','WEIGHTED_NORMAL')
 return o
def prism(n,outline,delta,p,m,b=.05):
 vs=[V(x) for x in outline];N=len(vs);d=V(delta)
 return mesh(n,vs+[x+d for x in vs],[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(j,(j+1)%N,(j+1)%N+N,j+N) for j in range(N)],p,m,b)
def rev(n,c,axis,profile,p,m,segments=24,b=.025):
 x=V(axis).normalized();d=V((0,0,1) if abs(x.z)<.8 else (0,1,0));u=d.cross(x).normalized();v=x.cross(u)
 out=[V(c)+x*z+(u*cos(t*2*pi/segments)+v*sin(t*2*pi/segments))*r for z,r in profile for t in range(segments)]
 return mesh(n,out,[(k*segments+t,k*segments+(t+1)%segments,((k+1)%len(profile))*segments+(t+1)%segments,((k+1)%len(profile))*segments+t) for k in range(len(profile)) for t in range(segments)],p,m,b)
def rod(n,a,b,r,p,m,r2=None):
 d=V(b)-V(a);L=d.length
 return rev(n,a,d,[(0,.001),(0,r),(L,r2 or r),(L,.001)],p,m,12,.014)
def ring(n,c,axis,r,p,m,t=.13):
 return rev(n,c,axis,[(-t,r-.093),(-t,r),(-.7*t,r+.035),(.7*t,r+.035),(t,r),(t,r-.093)],p,m)
def panel(n,xz,a,b,p,m,bevel=.10):
 return prism(n,[(x,a,z) for x,z in xz],(0,b-a,0),p,m,bevel)
def yz(n,s,x,yz,depth,p,m,b=.09):
 if s<0: yz=list(reversed(yz))
 return prism(n,[(s*x,y,z) for y,z in yz],(s*depth,0,0),p,m,b)
def fpanel(n,xz,run,p,m,th=.17,b=.065):
 return prism(n,[(x,run(z),z) for x,z in xz],(0,th,0),p,m,b)
def polygaunt(n,s,p,x,y,z,w,L,h,m):
 coords=[(-.44,-.4),(-.45,-.16),(-.38,.36),(-.2,.47),(.37,.44),(.49,.23),(.50,-.27),(.35,-.48)]
 vs=[(x+s*X*w,y+Y*L,z+(Y*.3-.45)*h) for X,Y in coords]
 return prism(n,vs,(0,-.12,h),p,m,.075)
root=E('MYR9_HIVEFRAME',(0,0,0))
h=E('core_cassette',(0,0,3.0),root)
panel('Angular pressure core', [(-1.4,3.0),(-1.0,4.52),(-.46,4.93),(.66,4.94),(1.39,4.3),(1.53,3.27),(.86,2.62),(-.93,2.68)],-1.6,1.84,h,titan,.19)
panel('Shoulder bridge', [(-2.2,3.18),(-2.43,3.64),(-2.08,4.15),(-1.71,4.37),(1.84,4.3),(2.35,3.87),(2.15,3.24),(1.03,2.88),(-1.06,2.88)],-.47,.77,root,titan,.12)
# Planted forward cockpit: stepped polygon, steep lower chin and open separate side shells.
plane=lambda z: -2.95+(z-3.32)*.80
fpanel('Ivory cockpit perimeter',[(-.76,3.32),(-.91,3.71),(-.85,4.47),(-.57,4.72),(.63,4.72),(.87,4.46),(.84,3.70),(.60,3.32)],lambda z:plane(z)+.035,root,bone,.31)
fpanel('Smoked canopy opening',[(-.55,3.65),(-.69,3.87),(-.63,4.46),(-.48,4.57),(.53,4.57),(.64,4.46),(.62,3.86),(.50,3.63)],lambda z:plane(z)-.09,root,smoked,.077,.036)
for i in [-1,1]:
 rod('Cab diagonal rib',(i*.66,plane(3.62)-.12,3.62),(i*.72,plane(4.6)-.07,4.60),.064,root,gold)
 rod('Cab rear roof brace',(i*.70,plane(4.7),4.70),(i*1.20,-.50,4.98),.076,root,bone)
for x in [-.49,-.17,.17,.49]: rod('Chin restraint lug',(x,-2.64,3.32),(x,-2.51,3.29),.10,root,titan)
# Shoulders are assembled from curved/scarfed fitted plates, not spherical masses.
for s,name in [(1,'starboard'),(-1,'port')]:
 shoulder=E(name+'_shoulder',(s*2.22,.13,3.65),root)
 upper=E(name+'_elbow',(s*2.84,-.72,2.59),shoulder)
 wrist=E(name+'_wrist',(s*3.12,-1.87 if s>0 else -2.17,2.01),upper)
 mount=E(name+'_primary_socket',(s*3.20,-2.30 if s>0 else -2.72,1.83),wrist)
 # Solid bolted yoke shaded behind a shell profile picked from the side elevation.
 yz(name+' shell inner frame',s,1.61,[(-2.20,3.66),(-.87,4.72),(.69,4.79),(1.83,4.24),(1.68,3.56),(.73,3.15),(-1.59,3.17)],.54,root,titan,.14)
 yz(name+' large carved ivory cheek',s,2.14,[(-2.02,3.61),(-1.45,4.27),(-.64,4.81),(.37,4.84),(.98,4.59),(1.21,4.16),(.91,3.89),(-.39,3.56),(-1.72,3.47)],.30,root,bone,.113)
 yz(name+' stepped teal sill',s,2.16,[(-2.00,3.60),(-1.76,3.48),(-.45,3.54),(.92,3.90),(1.21,4.16),(1.27,3.82),(.87,3.62),(-.52,3.28),(-1.64,3.26),(-1.99,3.38)],.32,root,teal,.062)
 yz(name+' separate trailing nacelle',s,1.97,[(1.28,3.60),(1.29,4.54),(1.62,4.80),(2.31,4.58),(2.52,4.19),(2.43,3.64),(1.84,3.37)],.37,root,bone,.11)
 for y,z in [(-1.84,3.64),(-1.21,4.31),(-.50,4.69),(.84,4.41),(.58,3.82),(-.36,3.62),(-1.63,3.55)]:
  rod('Flush cheek anchors',(s*2.41,y,z),(s*2.465,y,z),.062,root,gold)
 for a,b in [((s*1.55,-1.86,3.63),(s*1.93,-2.21,3.79)),((s*1.93,-2.21,3.79),(s*1.84,-1.03,4.61)),((s*1.84,-1.03,4.61),(s*1.50,-.69,4.93)),((s*1.85,1.31,4.72),(s*1.15,.83,5.13))]:
  rod('Separately stood-off crash rail',a,b,.070,root,gold)
 # Intermediate rams leave a legible gap beneath each fixed cheek.
 rod('Shoulder trunnion',(s*2.0,.07,3.5),(s*2.75,.07,3.5),.49,shoulder,titan)
 ring('Shoulder trunnion collar',(s*2.71,.07,3.5),(1,0,0),.43,shoulder,gold)
 for oi in [-.22,.22]:
  rod('Twin shoulder ram',(s*(2.49+oi),.03,3.42),(s*(2.83+oi),-.68,2.53),.16,shoulder,titan)
  rod('Twin hard piston',(s*(2.76+oi),-.60,2.70),(s*(3.01+oi),-1.18,2.28),.101,upper,gold)
 rod('Elbow yoke',(s*2.54,-.72,2.59),(s*3.2,-.72,2.59),.36,upper,titan)
 ring('Shoulder outward ram cover',(s*3.13,-.72,2.59),(1,0,0),.37,upper,gold,.09)
 yy=-1.73 if s>0 else -2.01
 polygaunt(name+' cast palm',s,wrist,s*3.16,yy,2.04,1.31,1.55,.81,titan)
 polygaunt(name+' separate ivory mantle',s,wrist,s*3.18,yy+.06,2.44,1.43,1.49,.39,bone)
 for j in [-1,1]:
  x=s*3.19+j*.33
  rod('Tool rail',(x,yy+.49,2.35),(x,yy-.86,2.02),.105,mount,gold)
  k=E(name+'_tool_finger_'+str(j),(x,yy-.79,2),mount)
  rod('Dark structural tool finger',(x,yy-.78,2),(x+j*.12,yy-1.49,1.78),.194,k,titan)
  rod('Second closed knuckle',(x+j*.12,yy-1.49,1.78),(x+j*.07,yy-1.64,1.58),.136,k,bone)
  ring('Tool end hinge',(x+j*.11,yy-1.47,1.78),(1,0,0),.205,k,gold,.06)
 rod('Clamp interior optic',(s*3.16,yy-.78,2.06),(s*3.16,yy-.9,2.03),.177,mount,amber)
 # Violet growth hides behind a rigid support web, not sprayed all over neutral plates.
 greenhouse=E(name+'_growth_cassette',(s*1.43,1.8,3.07),root)
 for j in range(6):
  a=(s*(1.1+.15*j),1.51+.139*j,3.34)
  b=(s*(1.25+.11*j),1.24+.235*j,2.82+.16*sin(j*1.5))
  rod('Facet-grown ceramic conductor',a,b,.13+.02*(j%2),greenhouse,violet,.035)
  rod('Cassette edge cradle',a,(a[0]*.92,a[1]-.15,3.56),.065,greenhouse,titan)
# Exposed belly web terminates in a cast gimbal immediately above the bell.
for sg in (-1,1):
 yz('Open ventral sill',sg,.68,[(-1.85,3.19),(-1.11,2.51),(-.72,2.36),(.75,2.42),(1.19,2.82),(.91,3.10),(-.88,3.09)],.34,root,teal,.064)
 rod('Ventral suspension spar',(sg*.72,.12,1.81),(sg*.85,-.20,2.81),.23,root,titan)
 rod('Ventral braced cylinder',(sg*.74,.51,1.87),(sg*1.03,1.12,2.86),.18,root,titan)
 rod('Manifold violet run',(sg*1.0,1.58,3.32),(sg*.95,.48,2.49),.104,root,violet,.12)
 rod('Manifold elbow run',(sg*.95,.48,2.49),(sg*.66,-.45,2.32),.102,root,violet)
 rod('Forward inset searchlight',(sg*.99,-2.20,4.18),(sg*.99,-2.32,4.18),.145,root,titan)
 ring('Forward inset searchlight cup',(sg*.99,-2.31,4.18),(0,1,0),.144,root,gold,.055)
 rod('Forward inset lens',(sg*.99,-2.315,4.18),(sg*.99,-2.35,4.18),.09,root,amber)
rev('Bell structural yaw housing',(0,.26,1.85),(0,0,1),[(0,.69),(.24,.77),(.64,.62),(.96,.66),(.99,.45),(.25,.50)],root,titan,28)
ring('Visible ring between bell and chassis',(0,.26,2.32),(0,0,1),.68,root,gold,.13)
# Broad bell is a functional open torus profile with layered casings and recessed optics.
bell=E('vectored_central_bell',(0,.26,1.92),root)
rev('Open central bell liner',(0,.26,.77),(0,0,1),[(0,1.17),(.18,1.29),(.41,1.27),(.77,1.10),(1.06,.82),(1.18,.82),(1.18,.59),(.88,.57),(.46,.79),(.08,.99)],bell,titan,36)
ring('Low bright bronze bell rim',(0,.26,.90),(0,0,1),1.19,bell,gold,.10)
ring('Ceramic vector collar',(0,.26,1.56),(0,0,1),1.21,bell,bone,.18)
for j in range(10):
 th=j*pi/5;x=sin(th);y=cos(th)
 rod('Bell shell flanged tie',(x*1.14,.26+y*1.14,1.22),(x*1.05,.26+y*1.05,1.81),.077,bell,gold)
rod('Recessed bell emitter',(0,.26,1.24),(0,.26,1.34),.56,bell,amber)
for x,z in [(0,3.14),(-.43,2.97),(.43,2.97),(0,2.72)]:
 c=(x,2.03,z);rod('Aft converging optic body',c,(x,2.33,z),.224,root,titan);ring('Aft optic ring',(x,2.32,z),(0,1,0),.205,root,gold,.05);rod('Aft recessed lens',(x,2.29,z),(x,2.335,z),.136,root,amber)
# Compact deployed silhouette. In the base configuration the field bloom stays a shallow dorsal saucer.
dish_mount=E('blossom_mast',(0,.76,4.83),root)
rod('Dorsal mast',(0,.76,4.74),(0,.76,5.66),.118,dish_mount,titan)
rev('Dorsal blossom formed membrane',(0,.76,5.53),(0,0,1),[(0,.40),(.12,.80),(.20,1.03),(.28,1.10),(.35,.86),(.53,.24),(.57,.04),(.29,.05),(.15,.29)],dish_mount,violet,32)
ring('Blossom rim',(0,.76,5.75),(0,0,1),1.067,dish_mount,gold,.045)
for j in range(12):
 th=j*pi/6
 rod('Blossom structural meridian',(0,.76,6.08),(.98*cos(th),.76+.98*sin(th),5.78),.031,dish_mount,gold)
for x,y,tx,ty,tz in [(-1.51,.19,-1.76,.32,5.96),(1.5,1.20,1.96,1.61,6.28),(-1.2,1.35,-1.46,1.55,5.79)]:
 rod('Whip mounting barrel',(x,y,4.63),(x,y,4.91),.08,root,titan)
 rod('Whip antenna',(x,y,4.89),(tx,ty,tz),.035,root,titan)
S.unit_settings.system='METRIC'
S.render.engine='CYCLES';S.cycles.samples=25;S.cycles.use_denoising=False
S.render.resolution_x=1050;S.render.resolution_y=760;S.render.resolution_percentage=100
S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'; S.view_settings.view_transform='AgX'
def camera(n,pos,target,ortho=None):
 d=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,d);S.collection.objects.link(o);o.location=pos;o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
 if ortho:d.type='ORTHO';d.ortho_scale=ortho
 else:d.lens=43
 return o
for n,p,power,size,c in [('Key',(3,-7,10),2400,7,(1,.90,.78)),('Cool fill',(-7,-2,6),1600,7,(.75,.83,1)),('Rim',(4,6,10),2300,5,(.92,.78,1))]:
 d=bpy.data.lights.new(n,'AREA');d.energy=power;d.size=size;d.color=c
 ob=bpy.data.objects.new(n,d);S.collection.objects.link(ob);ob.location=p;ob.rotation_euler=(V((0,0,3.1))-ob.location).to_track_quat('-Z','Y').to_euler()
world=bpy.data.worlds.new('Neutral world');world.use_nodes=True;S.world=world;world.node_tree.nodes.get('Background').inputs[1].default_value=.29
views=[('three-quarter',(10,-16,4.9),(0,-.6,3.2),None),('front',(0,-20,3.4),(0,0,3.4),8.5),('side',(20,0,3.4),(0,0,3.4),8.5),('rear',(0,20,3.4),(0,0,3.4),8.5)]
cams=[(n,camera(*v)) for v in views for n in v[:1]]
S.camera=cams[0][1]
bpy.ops.wm.save_as_mainfile(filepath=str(D/'MYR9-blank-scene.blend'),compress=True)
for n,c in cams:
 S.camera=c;S.render.filepath=str(D/(n+'.png'))
 bpy.ops.render.render(write_still=True)
