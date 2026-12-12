import bpy as b, math as m, json
from mathutils import Vector, Matrix
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
def mkcoll(n):
 c=b.data.collections.new(n);s.collection.children.link(c);return c
actor=mkcoll('01 Actor A · extraction');alt=mkcoll('02 Spare scoop cassette');studio=mkcoll('03 Inspection only')
def mat(n,c,mt,r,em=0):
 a=b.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1);p=a.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=mt;p.inputs['Roughness'].default_value=r
 if em:p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=em
 return a
iron=mat('Gunmetal',(.09,.13,.16),.71,.40);steel=mat('Machined grey',(.27,.30,.30),.85,.27);black=mat('Deep recess',(.018,.026,.03),.55,.42);orange=mat('Heat worn orange',(.56,.125,.024),.48,.34);copper=mat('Old copper',(.43,.19,.074),.67,.36);amber=mat('Tawny pressure glazing',(.50,.215,.035),.38,.18,.28);lens=mat('Warm indicator',(.91,.43,.09),.2,.24,2.1);white=mat('Warm enamel',(.41,.42,.36),.29,.43)
def place(o,n,c=actor,color=None):
 o.name=n
 for q in tuple(o.users_collection):q.objects.unlink(o)
 c.objects.link(o)
 if color:o.data.materials.append(color)
 return o
def bind(o,parent):
 if parent is not None:
  b.context.view_layer.update();w=o.matrix_world.copy();o.parent=parent;o.matrix_world=w
 return o
def group(n,p,parent=None,c=actor):
 o=b.data.objects.new(n,None);c.objects.link(o);o.location=p;o.empty_display_size=.15
 return bind(o,parent)
root=group('ActorRoot',(0,0,0));root['units']='m';root['front']='+Y'
def finish(o,n,ma,pa=None,c=actor,w=.027):
 place(o,n,c,ma)
 if w:
  v=o.modifiers.new('Machined corners','BEVEL');v.width=w;v.segments=2
  o.modifiers.new('Panel normals','WEIGHTED_NORMAL')
 return bind(o,pa)
def box(n,p,d,ma,pa=root,c=actor,w=.025):
 b.ops.mesh.primitive_cube_add(size=1,location=p);o=b.context.object;o.dimensions=d;b.ops.object.transform_apply(location=False,rotation=False,scale=True)
 return finish(o,n,ma,pa,c,w)
def rod(n,p,q,r,ma,pa=root,v=16,c=actor):
 p,q=Vector(p),Vector(q);d=q-p
 b.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d.length,location=(p+q)/2)
 o=b.context.object;o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
 return finish(o,n,ma,pa,c,.012)
def solid(n,V,F,ma,pa=root,c=actor,w=.026):
 me=b.data.meshes.new(n);me.from_pydata(V,[],F);me.update();o=b.data.objects.new(n,me);c.objects.link(o)
 b.context.view_layer.objects.active=o;o.select_set(True);b.ops.object.mode_set(mode='EDIT');b.ops.mesh.select_all(action='SELECT');b.ops.mesh.normals_make_consistent(inside=False);b.ops.object.mode_set(mode='OBJECT')
 return finish(o,n,ma,pa,c,w)
def wedge(n,p,width,length,z0,z1,topw,topFront,ma,pa=root,c=actor):
 x,y,z=p;w0=width*.5;w1=topw*.5;l0=length*.5;l1=topFront
 v=[(x-w0,y-l0,z+z0),(x+w0,y-l0,z+z0),(x+w0,y+l0,z+z0),(x-w0,y+l0,z+z0),(x-w1,y-l0,z+z1),(x+w1,y-l0,z+z1),(x+w1,y+l1,z+z1),(x-w1,y+l1,z+z1)]
 return solid(n,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],ma,pa,c,.061)
cage=group('Retained pressure cage',(0,0,.2),root)
wedge('Closed pressure vessel',(0,0,0),2.53,2.56,-.48,.83,1.89,.69,iron,cage)
wedge('Thin bevel crown',(0,-.16,0),2.04,1.86,.72,1.01,1.76,.66,steel,cage)
box('Low cradle',(0,-.22,-.42),(2.64,2.3,.30),black,cage)
box('Underbody sealed battery',(0,-.42,-.61),(1.12,1.64,.24),iron,cage)
box('Back manifold mounting face',(0,-1.345,.05),(1.4,.18,.72),iron,cage)
for i in range(8):
 box('Cab rear cooling slit',((i-3.5)*.15,-1.453,.16),(.086,.035,.38),black,cage,w=.008)
for j in (-1,1):
 x=j*1.17
 rod('Long low salvage rail',(x,-1.38,-.44),(x,1.38,-.44),.094,steel,cage,12)
 for y in (-1.03,0,.98):
  rod('Rail standoff',(x,y,-.39),(x+j*.34,y,-.48),.075,copper,cage,12)
  box('Rail end shoe',(x+j*.35,y,-.48),(.20,.24,.12),iron,cage)
 for k in range(5):
  box('Closed skirt fins',(j*1.09,-1+k*.29,-.32),(.23,.18,.13),steel,cage,w=.015)
# Front pressure glazing in its own closed sloped framed cells.
wedge('Armored glazing surround',(0,.88,.04),2.12,.70,.01,.66,1.68,.136,black,cage)
for j in (-1,1):
 wedge('Amber pressure pane',(j*.49,.98,.045),.91,.54,.075,.58,.72,.075,amber,cage)
 rod('Amber aperture divider',(j*.023,1.247,.153),(j*.023,1.085,.626),.045,steel,cage)
box('Lower amber work light',(0,1.352,-.259),(.88,.15,.094),lens,cage,w=.018)
for j in (-1,1):
 box('Lateral lamp visor',(j*.97,1.34,-.15),(.28,.14,.18),black,cage)
 for k in range(3):box('Small work emitter',(j*.97+(k-1)*.065,1.425,-.138),(.041,.03,.072),lens,cage,w=.005)
hatch=group('Hinge roof hatch',(0,.10,.88),cage)
box('Hatch closed plate',(0,.42,.942),(.83,.68,.14),orange,hatch)
rod('Hatch bar',(-.26,.55,1.04),(.26,.55,1.04),.031,steel,hatch)
turret=group('Yaw work sensor',(.58,-.66,1.0),cage)
rod('Turret cylinder',(.58,-.66,.92),(.58,-.66,1.20),.24,iron,turret)
box('Sensor shroud',(.58,-.52,1.19),(.40,.36,.20),steel,turret)
box('Sensor window',(.58,-.32,1.19),(.27,.045,.11),lens,turret,w=.012)
parts=[]
for j,tag in [(-1,'L'),(1,'R')]:
 side=group(f'Detach_{tag}_warning_cheek',(j*1.29,.13,.20),root);parts.append((side,None))
 wedge('Folded orange cheek skin',(j*1.38,.23,0),.55,1.68,-.17,.46,.38,.52,orange,side)
 for k in range(5):
  x=j*1.62;y=-.30+.21*k
  o=box('Replaceable wear key',(x,y,.073),(.064,.10,.27),black,side,w=.011)
  o.rotation_euler.x=.18
 for y in (-.46,.88):
  rod('Orange panel captive bolt',(j*1.57,y,.27),(j*1.64,y,.27),.055,steel,side,8)
  box('Fixed cheek attachment land',(j*1.221,y,.27),(.18,.28,.21),steel,cage)
 # Nozzle node uses nested yaw and pitch. Annular bell has sealed shell and real cavity.
 g=group(f'Detach_{tag}_bell_module',(j*1.34,-1.35,-.03),root);parts.append((g,None))
 rod('Core-side seated nozzle socket',(j*1.34,-1.00,-.03),(j*1.34,-1.34,-.03),.41,steel,cage,20)
 yaw=group(f'{tag}_nozzle_yaw',(j*1.34,-1.46,-.03),g)
 pitch=group(f'{tag}_nozzle_pitch',(j*1.34,-1.62,-.03),yaw)
 rod('Gimbal spherical cap',(j*1.34,-1.30,-.03),(j*1.34,-1.87,-.03),.37,iron,pitch,24)
 prof=[(.32,-1.57),(.36,-1.81),(.44,-2.11),(.55,-2.30),(.53,-2.37),(.43,-2.37),(.37,-2.19),(.26,-1.86)]
 V=[(j*1.34+rr*m.cos(k*m.tau/32),y,-.03+rr*m.sin(k*m.tau/32)) for rr,y in prof for k in range(32)]
 F=[(i*32+k,i*32+(k+1)%32,((i+1)%len(prof))*32+(k+1)%32,((i+1)%len(prof))*32+k) for i in range(len(prof)) for k in range(32)]
 solid('Sealed annular bell housing',V,F,steel,pitch,w=.014)
 rod('Recessed bell throat',(j*1.34,-1.86,-.03),(j*1.34,-1.90,-.03),.247,copper,pitch)
 for k in range(8):
  t=k*m.tau/8;u=m.cos(t);v=m.sin(t)
  rod('Nozzle cooling rib',(j*1.34+.38*u,-1.82,-.03+.38*v),(j*1.34+.47*u,-2.28,-.03+.47*v),.023,black,pitch,8)
 # Elbow and wrist axes are separate.
 a=(j*1.37,.80,-.32);e=(j*1.76,1.55,-.61);w=(j*1.84,2.03,-.58)
 arm=group(f'Detach_{tag}_arm',a,root);parts.append((arm,None))
 rod('Shoulder bus cap',(j*1.19,.81,-.33),(j*1.46,.81,-.33),.32,steel,cage)
 sh=group(f'{tag}_shoulder',a,arm);el=group(f'{tag}_elbow',e,sh);wr=group(f'{tag}_wrist',w,el)
 rod('Upper closed workarm',a,e,.19,iron,sh,12);rod('Upper actuator stem',(a[0],a[1]-.08,a[2]+.13),(e[0],e[1],e[2]+.17),.052,copper,sh)
 rod('Forearm actuator',e,w,.15,steel,el,12);box('Wrist square tool dock',w,(.48,.24,.41),orange,wr)
 socket=group(f'Mount_{tag}_payload',w,wr)
 t=group(f'Detach_{tag}_tool',w,socket);parts.append((t,arm))
 if j<0:
  drill=group('Drill_spin',w,t)
  for k in range(4):
   rr=.25-.041*k;y=2.10+k*.141
   rod('Removable bit tooth band',(w[0],y,w[2]),(w[0],y+.23,w[2]),rr,steel if k%2==0 else black,drill,9)
 else:
  jaw0=group('Jaw_L',(w[0]-.22,2.16,w[2]),t);jaw1=group('Jaw_R',(w[0]+.22,2.16,w[2]),t)
  for z1,q in [(-1,jaw0),(1,jaw1)]:
   xx=w[0]+z1*.22
   rod('Articulated grab finger',(xx,2.13,w[2]),(xx+z1*.18,2.58,w[2]),.093,steel,q,8)
   rod('Dull grab tip',(xx+z1*.18,2.58,w[2]),(xx+z1*.06,2.73,w[2]-.05),.075,copper,q,8)
 for o,idx,maxd in [(yaw,2,j*14),(pitch,0,11),(sh,2,j*12),(el,0,-19),(wr,1,16)]:
  o.rotation_mode='XYZ'
  for f,d in ((1,0),(36,maxd),(72,0)):
   o.rotation_euler[idx]=m.radians(d);o.keyframe_insert('rotation_euler',index=idx,frame=f)
for o,idx,value in [(hatch,0,47),(turret,2,62),(b.data.objects['Jaw_L'],2,-21),(b.data.objects['Jaw_R'],2,21),(b.data.objects['Drill_spin'],1,360)]:
 for f,d in ((1,0),(36,value),(72,0)):
  o.rotation_euler[idx]=m.radians(d);o.keyframe_insert('rotation_euler',index=idx,frame=f)
 for a in o.animation_data.action.fcurves:
  for k in a.keyframe_points:k.interpolation='LINEAR'
for o in actor.objects:
 if o.animation_data:o.animation_data.action.name='operate_'+o.name
def cam(n,p,t,w):
 d=b.data.cameras.new(n);d.type='ORTHO';d.ortho_scale=w;o=b.data.objects.new(n,d);studio.objects.link(o);o.location=p;o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler();return o
def light(n,p,t,energy,color,size):
 d=b.data.lights.new(n,'AREA');d.energy=energy;d.color=color;d.shape='DISK';d.size=size;o=b.data.objects.new(n,d);studio.objects.link(o);o.location=p;o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
A=cam('Hero',(-6,8,4.8),(0,0,0),7.4);B=cam('Rear',(6,-8,3.8),(0,0,0),7.4);C=cam('Front',(0,9,0),(0,0,0),6.9);D=cam('Side',(9,0,0),(0,0,0),6.9);E=cam('Exploded',(-6,8,4.8),(0,0,.35),11.5)
light('Warm broad key',(-4,5,7),(0,0,0),2100,(1,.77,.60),6);light('Cold rim',(4,-5,6),(0,0,0),2450,(.58,.74,1),6);light('Front fill',(5,6,2),(0,0,0),650,(.84,.90,1),5)
s.render.engine='CYCLES';s.cycles.samples=40;s.cycles.use_denoising=False;s.render.film_transparent=True;s.render.resolution_x=1024;s.render.resolution_y=700;s.render.resolution_percentage=100;s.render.image_settings.color_mode='RGBA';s.camera=A;s.frame_end=72
s.frame_set(1)
scoop=group('Scoop_spare_root',(0,0,0),None,alt)
wedge('Scoop closed replaceable shell',(0,.40,0),.68,.90,-.18,.04,.52,.43,orange,scoop,alt)
for x in (-.23,0,.23):rod('Scoop tooth',(x,.68,-.11),(x,1.02,-.15),.045,steel,scoop,8,alt)
alt.hide_render=True
# Body-source checks and modular export. Art-only; no runtime colliders.
def stable(o):
 b.context.view_layer.update();return o.matrix_world.copy()
partspec={q.name:dict(parent=p.name if p else 'ActorRoot') for q,p in parts}
q=b.data.objects['Detach_L_tool'];s.frame_set(36);orig=stable(q);p=q.parent;q.parent=None;q.matrix_world=orig;assert max(abs(x-y) for row,other in zip(stable(q),orig) for x,y in zip(row,other))<1e-6
q.parent=p;q.matrix_world=orig;s.frame_set(1)
for o in list(actor.objects)+list(alt.objects):
 if o.type=='MESH':
  e={}
  for poly in o.data.polygons:
   for k in poly.edge_keys:e[k]=e.get(k,0)+1
  assert set(e.values())=={2},o.name
def export(c,name):
 b.ops.object.select_all(action='DESELECT')
 for o in c.objects:o.select_set(True)
 b.ops.export_scene.gltf(filepath=str(Path(name).resolve()),use_selection=True,export_format='GLB',export_extras=True)
b.ops.wm.save_as_mainfile(filepath=str(Path('bramble.blend').resolve()),compress=True)
export(actor,'bramble.glb');export(alt,'scoop.glb')
nfaces=sum(len(o.data.polygons) for o in actor.objects if o.type=='MESH')
Path('asset.json').write_text(json.dumps(dict(name='V-63 Bramble',orientation_blender='+Y forward, +Z up',units='metres',actor_objects=len(actor.objects),source_faces=nfaces,breakable=partspec,authoritative_mass=None,core_proxy='few convex shapes',tool_proxy='coarse hull/capsules',animation=[1,36,72]),indent=2)+'\n')
def render(n,c,f=1):
 s.frame_set(f);s.camera=c;s.render.filepath=str(Path(n+'.png').resolve());b.ops.render.render(write_still=True)
render('hero',A);render('rear',B,36);render('front',C);render('side',D)
q=b.data.objects['Detach_L_tool'];q.hide_render=True
for o in q.children_recursive:o.hide_render=True
mount=stable(b.data.objects['Mount_L_payload']);scoop.matrix_world=mount;alt.hide_render=False
assert max(abs(x-y) for row,other in zip(stable(scoop),mount) for x,y in zip(row,other))<1e-6
render('scoop-swap',A);alt.hide_render=True
q.hide_render=False
for o in q.children_recursive:o.hide_render=False
# Explode parent groups once and move each own child out from attached assembly.
b.context.view_layer.update()
for i,(o,p) in enumerate(parts):
 ob=stable(o);tag=-1 if '_L_' in o.name else 1
 v=Vector((tag*(.80 if 'warning' in o.name else .52),-.95 if 'bell' in o.name else .2 if 'tool' in o.name else 0,.76 if 'warning' in o.name else -.03))
 if 'tool' in o.name:v.y=1.04
 o.parent=None;ob.translation+=v;o.matrix_world=ob;b.context.view_layer.update()
render('exploded',E)
for q,p in parts:
 q.hide_render=True
 for o in q.children_recursive:o.hide_render=True
render('core',A)
