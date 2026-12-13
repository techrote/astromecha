from pathlib import Path
from collections import defaultdict
from math import cos, sin, pi
import argparse, json, struct, hashlib, sys, zlib
import bpy
from mathutils import Vector as V

P=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--chassis',type=Path,default=P.parent/'shared-astro-chassis')
ap.add_argument('--out',type=Path,default=P)
ap.add_argument('--no-render',action='store_true')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
C=args.chassis.resolve(); D=args.out.resolve(); D.mkdir(parents=True,exist_ok=True)
hp=json.loads((C/'hardpoints.json').read_text())
pos={k:V(v['world_blender_xyz']) for k,v in hp.items()}
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
A=bpy.data.collections.new('KD-9 Sentinel | detachable shell');S.collection.children.link(A)
root=bpy.data.objects.new('KD9_Sentinel_Shell',None); A.objects.link(root)
W={};G=defaultdict(lambda:([],[],[]))
names=('Pale ceramic','Ceramic shadow','Slate outer armour','Dark slate facet','Gunmetal','Steel contact','Vent recess','Amber seam','Hot amber aperture','Warm gold marking','Grey-black canopy','Copper panel edge')
col=[(.69,.65,.60),(.308,.290,.275),(.24,.274,.36),(.109,.135,.19),(.053,.061,.085),(.19,.2,.238),(.016,.019,.028),(1,.28,.028),(1,.49,.073),(.79,.50,.145),(.034,.056,.082),(.263,.135,.056)]
metal=[.28,.43,.44,.51,.59,.59,.31,.19,.16,.48,.81,.56]
rough=[.35,.45,.38,.42,.45,.4,.49,.35,.30,.4,.20,.39]
emi=[0,0,0,0,0,0,0,1.55,3.65,.08,0,0]
IV,ITS,SL,SD,GM,ST,BK,AM,HT,AU,GL,CU=range(12)
mat=[]
for i,n in enumerate(names):
 m=bpy.data.materials.new(n);m.diffuse_color=(*col[i],1);m.use_nodes=True
 q=m.node_tree.nodes.get('Principled BSDF').inputs
 q['Base Color'].default_value=(*col[i],1);q['Metallic'].default_value=metal[i];q['Roughness'].default_value=rough[i]
 q['Emission Color'].default_value=(*col[i],1);q['Emission Strength'].default_value=emi[i];mat.append(m)

def wrap(anchor):
 if anchor not in W:
  o=bpy.data.objects.new('Kit__'+anchor,None);A.objects.link(o);o.parent=root;o.location=pos[anchor];o.empty_display_size=.15;W[anchor]=o
 return W[anchor]
def xyz(anchor,p,f,mi):
 wrap(anchor);a,b,c=G[anchor]; n=len(a)
 a.extend(V(i)-pos[anchor] for i in p)
 b.extend(tuple(n+j for j in x) for x in f); c.extend(mi)
def slab(anchor,coords,normal,thick,fac,edge,bevel=.06):
 '''Planar contour, normal, face thickness; one flat bevel belt.'''
 P=[V(p) for p in coords]; q=V(normal).normalized()
 if (P[1]-P[0]).cross(P[2]-P[0]).dot(q)<0:P.reverse()
 n=len(P); centre=sum(P,V())/n
 U=[p.lerp(centre,bevel) + q*.052 for p in P]
 L=[p-q*thick for p in P]
 faces=[tuple(range(2*n,3*n)),tuple(range(n-1,-1,-1))]
 mats=[fac,edge]
 for i in range(n):
  j=(i+1)%n;faces.extend(((i,j,j+n,i+n),(i+n,j+n,j+2*n,i+2*n)));mats.extend((edge,edge))
 xyz(anchor,L+P+U,faces,mats)
def top(a,xy,z,m,e=GM,t=.16,pitch=0,roll=0,bevel=.055):
 slab(a,[(x,y,z+y*pitch+x*roll) for x,y in xy],(-roll,-pitch,1),t,m,e,bevel)
def side(a,s,yz,x,m,e=GM,t=.16,sweep=0,tilt=0,bevel=.065):
 slab(a,[(s*(x+y*sweep+z*tilt),y,z) for y,z in yz],(s,-sweep,-tilt),t,m,e,bevel)
def beam(a,p1,p2,w,h,m,trim=None,ch=.028):
 p1,p2=V(p1),V(p2); v=(p2-p1).normalized(); seed=V((0,0,1)) if abs(v.z)<.90 else V((0,1,0))
 u=v.cross(seed).normalized(); t=v.cross(u); ch=min(ch,w*.48,h*.48)
 c=[(-w+ch,-h),(w-ch,-h),(w,-h+ch),(w,h-ch),(w-ch,h),(-w+ch,h),(-w,h-ch),(-w,-h+ch)]
 pts=[p+u*x+t*y for p in (p1,p2) for x,y in c]
 faces=[tuple(reversed(range(8))),tuple(range(8,16))]+[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)]
 xyz(a,pts,faces,[m,m]+[(trim if trim is not None and i%2 else m) for i in range(8)])
def rect(x,y,w,h):
 return [(x-w,y-h),(x+w,y-h),(x+w,y+h),(x-w,y+h)]
def clip(x,y,w,h,c):
 return [(x-w+c,y-h),(x+w-c,y-h),(x+w,y-h+c),(x+w,y+h-c),(x+w-c,y+h),(x-w+c,y+h),(x-w,y+h-c),(x-w,y-h+c)]
def rear(a,xy,y,m,e=GM,t=.16):
 slab(a,[(x,y,z) for x,z in xy],(0,1,0),t,m,e)
def front(a,xz,y,m,e=GM,t=.16):
 slab(a,[(x,y,z) for x,z in xz],(0,-1,0),t,m,e)
def lens_top(a,p,q,w):
 beam(a,p,q,w,.031,AM,CU,.012)
def rail_outline(a,s,yz,x,sweep,tilt,width):
 def coords(y,z):return V((s*(x+y*sweep+z*tilt),y,z))
 for i,(y,z) in enumerate(yz):
  yy,zz=yz[(i+1)%len(yz)]
  p,q=coords(y,z),coords(yy,zz)
  beam(a,p,q,width,width*.45,AU,AU,.005)

# Raked heavy center prow. The long ceramic surfaces form the silhouette; not just strips.
Prow='Prow_Cassette'; Roof='Dorsal_Shell'; Sensor='Sensor_Insert'; Tail='Aft_Drive_Bridge'
nose=[(-.21,-3.64),(-.53,-3.16),(-.72,-2.31),(-.71,-1.40),(-.51,-.59),(.51,-.59),(.71,-1.40),(.72,-2.31),(.53,-3.16),(.21,-3.64)]
top(Prow,nose,1.01,GM,GM,.26,pitch=.173,bevel=.04)
for s in (-1,1):
 for xy,z,pitch,m,e in [
  ([(.11,-3.58),(.36,-3.42),(.66,-2.69),(.77,-1.96),(.66,-1.35),(.43,-1.29),(.33,-2.06),(.11,-2.84)],1.07,.177,IV,ITS),
  ([(.40,-2.27),(.63,-2.13),(.75,-1.38),(.72,-.71),(.49,-.39),(.34,-.75),(.37,-1.49)],1.16,.168,IV,ITS),
  ([(.34,-3.38),(.58,-3.08),(.78,-2.37),(.73,-1.96),(.59,-2.04),(.44,-2.67)],.88,.155,SD,GM),
 ]:top(Prow,[(s*x,y) for x,y in xy],z,m,e,.18,pitch,roll=-s*.075)
 beam(Prow,(s*.51,-3.01,.38),(s*.81,-1.66,.55),.069,.057,GM,ST)
 for j in range(3):
  y=-2.91+j*.35;x=.50+j*.066
  beam(Prow,(s*x,y,.512+j*.058),(s*(x+.039),y+.17,.535+j*.058),.022,.019,AM,CU,.012)
 # Forceful lower horns, distinct from cabin outline. Narrow but point-forward, no limbs.
 wedge=[(-3.39,-.70),(-2.37,-.39),(-1.49,.10),(-1.08,-.06),(-1.36,-.45),(-2.71,-.89),(-3.26,-.91)]
 side(Prow,s,wedge,.768,GM,SD,.19,.10,.11)
 side(Prow,s,[(-3.27,-.76),(-2.62,-.50),(-1.84,-.24),(-1.63,-.31),(-2.46,-.68),(-3.19,-.86)],.785,ST,GM,.07,.10,.11)
 beam(Prow,(s*.521,-2.57,-.62),(s*.664,-2.10,-.38),.07,.035,GM,GM)
 front(Sensor,clip(s*.262,.225,.111,.057,.022),-3.652,HT,GM,.045)
 front(Sensor,rect(s*.388,.206,.024,.022),-3.599,AM,GM,.026)
# Black narrow canopy with three structural frames and a bright inset sensor.
can=[(-.123,-3.30),(-.36,-2.64),(-.43,-2.13),(-.34,-1.62),(.34,-1.62),(.43,-2.13),(.36,-2.64),(.123,-3.30)]
top(Prow,can,1.135,GL,GM,.022,.178,.0,.043)
for ya,yb,ww in [(-2.83,-2.779,.258),(-2.36,-2.305,.349),(-1.94,-1.89,.353)]:
 top(Prow,[(-ww,ya),(ww,ya),(ww,yb),(-ww,yb)],1.196,ST,GM,.012,.178,bevel=.031)
for s in (-1,1):
 for a,b in [(-2.84,-2.52),(-2.17,-1.99)]:
  lens_top(Prow,(s*.343,a,1.184+.178*a),(s*.366,b,1.184+.178*b),.016)
# Dorsal spine, coverage behind the slim canopy.
top(Roof,[(-.43,-1.37),(-.64,-.9),(-.71,.13),(-.57,1.34),(-.34,2.39),(.34,2.39),(.57,1.34),(.71,.13),(.64,-.9),(.43,-1.37)],.98,IV,ITS,.19,.052)
top(Roof,[(-.28,-.55),(-.34,.12),(-.31,1.40),(-.17,2.04),(.17,2.04),(.31,1.40),(.34,.12),(.28,-.55)],1.06,GM,SD,.062,.052)
for y in (-.16,.14,.44,.74,1.04,1.34,1.64):
 top(Roof,clip(0,y,.231,.088,.035),1.126,ST,GM,.021,.052)
for s in (-1,1):
 beam(Roof,(s*.42,-1.1,.95),(s*.36,2.26,1.14),.066,.052,GM,ST)
 for y in (.14,.46,.78,1.10,1.42,1.74):
  beam(Roof,(s*.50,y,1.076+.052*y),(s*.50,y+.106,1.083+.052*y),.027,.015,AM,CU,.009)
rear(Tail,clip(0,.41,.58,.25,.10),2.68,GM,ST,.32)
for z in (.26,.43,.58):
 rear(Tail,clip(0,z,.261,.033,.026),2.73,AM,CU,.031)
for s,lr in [(-1,'Port'),(1,'Starboard')]:
 rail=lr+'_Armour_Rail'; down=lr+'_Lift_Pod'; fin=lr+'_Ventral_Fin'
 aft=lr+'_Aft_Thruster'; dorsal=lr+'_Dorsal_Fin'; low=lr+'_Utility_Socket'; yaw=lr+'_Nacelle_Yaw'
 # Sponson base fixed to its own yaw frame. Keep the gutter to the center open.
 top(yaw,[(s*x,y) for x,y in [(1.12,-1.38),(1.89,-1.4),(2.36,-.80),(2.48,.44),(2.34,1.66),(1.88,2.31),(1.33,1.73),(1.19,.44)]],.707,GM,GM,.35,.033,roll=-s*.021)
 for i in range(3):
  y=-.92+i*.22
  beam(yaw,(s*1.32,y,.57),(s*1.50,y+.12,.67),.071,.073,ST,GM,.02)
 # Shoulder panels are substantial whitish slabs, distinctive dark slate heraldic sides.
 panel=[(-1.38,.70),(-1.09,1.03),(-.19,1.42),(.91,1.43),(1.25,1.13),(1.13,.53),(.58,.38),(-.59,.46)]
 side(rail,s,panel,2.10,SL,SD,.25,.037,.10,.052)
 top(rail,[(s*x,y) for x,y in [(1.26,-1.21),(1.99,-1.45),(2.38,-.90),(2.45,-.17),(2.21,.27),(1.39,.02)]],1.225,IV,ITS,.19,.157,roll=-s*.135)
 top(rail,[(s*x,y) for x,y in [(1.30,.16),(1.49,.25),(2.25,.43),(2.56,.75),(2.49,1.42),(2.23,1.83),(1.51,1.48)]],1.36,IV,ITS,.17,.039,roll=-s*.145)
 side(rail,s,[(.52,1.22),(.99,1.35),(1.75,1.19),(2.19,.82),(1.96,.57),(1.18,.51),(.56,.67)],2.342,SL,SD,.17,-.075,.073)
 side(rail,s,[(.77,1.20),(1.02,1.28),(1.61,1.19),(1.92,.97),(1.7,.85),(1.15,.91)],2.385,IV,ITS,.09,-.075,.073)
 for y,z in [(-1.15,.71),(-.86,.56),(-.11,1.29),(.84,1.30),(.90,.52),(1.44,.75),(1.84,.78)]:
  side(rail,s,rect(y,z,.028,.021),2.171 if y<1.0 else 2.406,CU,GM,.041,.037 if y<1.0 else -.075,.10 if y<1.0 else .073)
 for y in (-.81,-.63,-.45,.87,1.02,1.19,1.34):
  beam(rail,(s*(2.11+y*.052),y,.507),(s*(2.12+y*.052),y+.11,.516),.032,.028,BK,GM,.012)
  beam(rail,(s*(2.145+y*.052),y+.014,.507),(s*(2.15+y*.052),y+.086,.513),.022,.017,AM,CU,.007)
 # Faceted compass badge, intentionally side-mounted on the canted plate.
 cy,cz=-.09,.827
 for ys,zs in [(1,1),(1,-1),(-1,1),(-1,-1)]:
  side(rail,s,[(cy+.34*ys,cz),(cy+.11*ys,cz+.068*zs),(cy+.203*ys,cz+.163*zs)],2.189,AU,AU,.012,.037,.10,.006)
  side(rail,s,[(cy,cz+.276*zs),(cy+.054*ys,cz+.075*zs),(cy+.133*ys,cz+.173*zs)],2.189,AU,AU,.012,.037,.10,.006)
 rail_outline(rail,s,[(cy-.073,cz),(cy,cz-.064),(cy+.073,cz),(cy,cz+.064)],2.253,.037,.10,.015)
 # Deep lift housing with stacked angular heat shields, recessed face cell array.
 x=s*1.82;y=.53
 top(down,clip(x,y,.465,.419,.115),-.345,GM,SD,.316)
 top(down,clip(x,y,.456,.404,.092),-.595,ST,GM,.145)
 top(down,clip(x,y,.520,.445,.115),-.732,GM,ST,.143)
 top(down,clip(x,y,.461,.388,.092),-.844,CU,GM,.115)
 # Upward normal is reversed so visible sides and apertures are correctly below their shrouds.
 def bottom(x,y,hw,hh,zc,m,t,ch=.05):
  slab(down,[(xx,yy,zc) for xx,yy in clip(x,y,hw,hh,ch)],(0,0,-1),t,m,GM,.04)
 bottom(x,y,.467,.391,-.981,GM,.10,.112)
 bottom(x,y,.350,.285,-1.032,BK,.046,.085)
 for dx in (-.219,0,.219):
  bottom(x+dx,y,.078,.168,-1.046,HT,.045,.025)
 for dx in (-.37,.37):
  for yy in (-.249,0,.249):
   beam(down,(x+dx,y+yy-.074,-.827),(x+dx,y+yy+.074,-.827),.027,.034,AM,CU,.011)
 for dx in (-.29,0,.29):
  front(down,clip(x+dx,-.815,.080,.035,.023),y-.399,HT,CU,.038)
 # Heavy canted ventral fin shields are broad and swept, not independent legs.
 yz=[(.91,.15),(1.23,.43),(1.85,.14),(2.69,-.84),(2.75,-1.08),(2.50,-1.17),(1.77,-.92),(1.27,-.43)]
 side(fin,s,yz,2.09,SL,SD,.244,.110,-.256)
 side(fin,s,[(1.07,.085),(1.32,.304),(1.65,.104),(2.48,-.87),(2.53,-1.022),(2.34,-1.014),(1.72,-.58)],2.13,IV,ITS,.093,.110,-.256)
 side(fin,s,[(1.69,-.14),(1.83,-.14),(2.60,-1.01),(2.55,-1.07),(2.31,-.89)],2.19,SD,GM,.047,.110,-.256)
 for y,z in [(1.35,-.103),(1.71,-.417),(2.18,-.822),(2.40,-.951)]:
  side(fin,s,rect(y,z,.031,.023),2.194,CU,CU,.034,.110,-.256)
 # Distinct high, planed dorsal tails: wide base, pointed swept tip and small stepped aft slot.
 yzd=[(.48,.91),(.85,1.23),(1.29,1.58),(2.38,2.03),(2.80,2.03),(2.48,1.71),(2.21,1.48),(1.89,1.08),(1.37,.94)]
 side(dorsal,s,yzd,1.34,IV,ITS,.212,.119,.096)
 side(dorsal,s,[(.82,1.00),(1.26,1.28),(2.32,1.75),(2.57,1.91),(2.62,1.86),(2.27,1.61),(1.51,1.13)],1.409,SD,GM,.056,.119,.096)
 for y,z in [(1.28,1.25),(1.47,1.34),(1.66,1.40),(1.85,1.49),(2.04,1.58)]:
  side(dorsal,s,rect(y,z,.041,.023),1.473,AM,CU,.031,.119,.096)
 # Aft box housing with an inset ring defined by flat chamfers.
 x=s*1.82
 rear(aft,clip(x,.50,.346,.257,.086),2.94,GM,SD,.47)
 rear(aft,clip(x,.50,.312,.232,.065),3.045,ST,GM,.19)
 rear(aft,clip(x,.50,.226,.152,.055),3.091,BK,GM,.061)
 for dx in (-.132,0,.132):
  rear(aft,clip(x+dx,.50,.052,.101,.018),3.103,AM,CU,.039)
 # Ahead of the lift pods the equipment housings break up the clean armour profile.
 x=s*1.63; y=-.92
 top(low,clip(x,y,.247,.39,.07),.211,GM,SD,.31,.056)
 front(low,clip(x,-.025,.193,.126,.045),-1.31,ST,GM,.13)
 for dx in (-.10,.10):
  front(low,rect(x+dx,-.025,.044,.032),-1.358,AU,GM,.046)
# Export one packed three-map atlas (PBR base, ORM, emission) and one draw surface per hardpoint.
def atlas(name,pts,noncolor=False):
 row=bytes(round(max(0,min(1,v))*255) for rgb in pts for v in rgb)
 def chunk(t,v):
  return struct.pack('>I',len(v))+t+v+struct.pack('>I',zlib.crc32(t+v))
 p=D/(name+'.png')
 p.write_bytes(bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',16,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0'+row+row[-3:]*(16-len(pts))))+chunk(b'IEND',b''))
 im=bpy.data.images.load(str(p));im.colorspace_settings.name='Non-Color' if noncolor else 'sRGB';im.pack()
 return im
def srgb(v):return 12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055
palette=bpy.data.materials.new('KD-9 | shared palette');palette.use_nodes=True
N=palette.node_tree.nodes;J=palette.node_tree.links.new; Q=N.get('Principled BSDF')
def img(im):
 n=N.new('ShaderNodeTexImage');n.image=im;n.interpolation='Closest';n.extension='EXTEND'
 return n.outputs['Color']
J(img(atlas('sentinel-albedo',[[srgb(x) for x in c] for c in col])),Q.inputs['Base Color'])
E=N.new('ShaderNodeSeparateColor');J(img(atlas('sentinel-rm',[(1,r,m) for r,m in zip(rough,metal)],True)),E.inputs[0]);J(E.outputs['Green'],Q.inputs['Roughness']);J(E.outputs['Blue'],Q.inputs['Metallic'])
J(img(atlas('sentinel-emission',[[srgb(x*e/3.65) for x in c] for c,e in zip(col,emi)])),Q.inputs['Emission Color']);Q.inputs['Emission Strength'].default_value=3.65
tris=0; items={}; saved=[]
for k,(p,f,mi) in G.items():
 me=bpy.data.meshes.new(k+'_plate_mesh');me.from_pydata(p,[],f);me.update();assert not me.validate()
 uv=me.uv_layers.new(name='Palette')
 for poly,i in zip(me.polygons,mi):
  assert not poly.use_smooth
  for li in poly.loop_indices:uv.data[li].uv=((i+.5)/16,.5)
 me.materials.append(palette)
 o=bpy.data.objects.new('KD9__'+k,me);A.objects.link(o);o.parent=W[k]
 me.calc_loop_triangles(); n=len(me.loop_triangles);tris+=n
 items[k]={'wrapper':W[k].name,'mesh':o.name,'world_blender_xyz':list(hp[k]['world_blender_xyz']),'triangles':n}
 saved.append((o,mi))
hashes={n:hashlib.sha256((C/n).read_bytes()).hexdigest() for n in ('ASTROMECHA-Shared-Chassis.blend','ASTROMECHA-Shared-Chassis.glb','hardpoints.json')}
metadata={'kit':'KD-9 Sentinel','root':root.name,'shell_only':True,'shape_rule':'flat planar faces and straight edges, single chamfers only','chassis_sha256':hashes,'axis':'Blender -Y nose/+Z up; glTF +Z nose/+Y up','bind':'Parent wrapper to equally named chassis anchor without Kit__ prefix, then set wrapper local translation/rotation to zero and scale to one. Preserve child mesh transforms.','triangles':tris,'mesh_parts':len(items),'material_count':1,'tessellation':'flat faces and straight segments','mounts':items}
(D/'sentinel-mounts.json').write_text(json.dumps(metadata,indent=2)+'\n')
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'KD9-Sentinel-Shell.glb'),use_selection=True,export_yup=True,export_animations=False)
for o,mi in saved:
 o.data.materials.clear()
 for m in mat:o.data.materials.append(m)
 for p,i in zip(o.data.polygons,mi):p.material_index=i
bpy.ops.wm.save_as_mainfile(filepath=str(D/'KD9-Sentinel-Shell.blend'),compress=True)
if not args.no_render:
 # Import the pinned chassis only after export/saving: never duplicate it in the shell deliverable.
 bpy.ops.import_scene.gltf(filepath=str(C/'ASTROMECHA-Shared-Chassis.glb'))
 # Keep shell and skeleton at rest; Blender animation data is preview-only and excluded from shell.
 S.frame_set(1)
 def stage(n,d,p,a):
  o=bpy.data.objects.new(n,d);S.collection.objects.link(o);o.location=p;o.rotation_euler=(V(a)-V(p)).to_track_quat('-Z','Y').to_euler();return o
 for name,p,e,size,tint in [
  ('Key',(4,-6,9),2200,5,(1,.91,.82)), ('Fill',(-5,-5,4.5),1000,4,(.76,.84,1)),
  ('Rim',(1.5,6,7),1700,4,(.80,.87,1)),('Bounce',(3,-1,-3),270,3,(1,.74,.55))
 ]:
  l=bpy.data.lights.new(name,'AREA');l.energy=e;l.size=size;l.color=tint;stage(name,l,p,(0,0,.15))
 S.world=bpy.data.worlds.new('Slate hangar');S.world.use_nodes=True
 S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.075,.083,.11,1)
 S.world.node_tree.nodes.get('Background').inputs[1].default_value=.48
 S.render.engine='CYCLES';S.cycles.samples=24;S.cycles.use_denoising=False
 S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA';S.render.resolution_x=1200;S.render.resolution_y=750
 for n,p,aim,scale in [('hero',(8,-11,4.3),(0,-.15,.38),9.40),('front',(0,-12,1.1),(0,0,.35),6.6),('side',(12,0,.6),(0,-.15,.35),8.15),('back',(0,12,1.5),(0,0,.35),6.6)]:
  c=bpy.data.cameras.new(n);o=stage(n,c,p,aim);c.type='ORTHO';c.ortho_scale=scale;S.camera=o
  S.render.resolution_percentage=100 if n=='hero' else 53
  S.render.filepath=str(D/('sentinel-'+n+'.png'));bpy.ops.render.render(write_still=True)
