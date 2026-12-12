import bpy as b, math as m, json
from mathutils import Vector, Matrix
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
def mkcoll(n):
 c=b.data.collections.new(n);s.collection.children.link(c);return c
actor=mkcoll('01 Actor A · Covenant');alt=mkcoll('02 Satellite cradle spare');studio=mkcoll('03 Inspection only')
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
import random
R=random.Random(941)
bone=[mat('Mineral plate '+str(i),c,.24,.48) for i,c in enumerate(((.38,.34,.27),(.61,.58,.45),(.68,.64,.55),(.31,.35,.33)))]
petrol=mat('Oxidized teal nodules',(.034,.23,.193),.64,.38)
dark=mat('Carbon lattice',(.034,.044,.039),.66,.44)
hot=mat('Warm sensor gap',(.82,.17,.031),.25,.28,2.2)
def ico(n,p,d,ma,pa=root,sub=1,c=actor):
 b.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=p);o=b.context.object;o.scale=d
 return finish(o,n,ma,pa,c,0)
def shard(n,p,sx,sy,sz,ma,pa=root,c=actor,rot=0):
 x,y,z=p
 coords=[(-.88,-.16),(-.54,-.80),(.26,-.82),(.93,-.28),(.72,.74),(-.18,.98)]
 vv=[(x+(a*m.cos(rot)-q*m.sin(rot))*sx,y+(a*m.sin(rot)+q*m.cos(rot))*sy,z+z2+(a*.19-q*.21)*sz) for z2 in (-sz*.33,sz*.67) for a,q in coords]
 ff=[tuple(reversed(range(6))),tuple(range(6,12))]+[(k,(k+1)%6,(k+1)%6+6,k+6) for k in range(6)]
 return solid(n,vv,ff,ma,pa,c,.015)
spine=group('PressureNodeSpine',(0,0,0),root)
ico('Closed faceted gas envelope',(0,.12,.17),(1.05,1.56,.79),dark,spine,2)
for i in range(13):
 t=i*m.tau/13;x=.83*m.cos(t);zz=.21+.64*m.sin(t)
 rod('External conductive spine',(x,-1.40,zz),(x*.90,1.36,zz),.038,copper,spine,8)
 if i%2==0:ico('Bone leading socket shell',(x*.85,1.31,zz),(.19,.22,.18),bone[i%4],spine)
for i in range(7):
 ico('Deep amber segmented vision',((i-3)*.179,1.49,.29+abs(i-3)*.028),(.077,.14,.094),hot,spine)
shard('Crown armor low lip',(0,.62,.73),.81,.54,.17,bone[1],spine,rot=.18)
hatch=group('Hatch_rock',(.23,-.45,.72),spine)
shard('Service scale hatch',(.08,-.14,.81),.47,.56,.14,bone[2],hatch,rot=-.32)
sensor=group('Sensor_pan',(-.51,.28,.71),spine)
ico('Tapered socket turret',(-.51,.28,.92),(.25,.31,.21),dark,sensor,2)
ico('Amber inspection bead',(-.51,.545,.94),(.12,.085,.10),hot,sensor)
def anim(o,prop,i,v):
 for t,d in ((1,0),(31,v),(61,0)):
  getattr(o,prop)[i]=d;o.keyframe_insert(prop,index=i,frame=t)
 o.animation_data.action.name='operate_'+o.name
anim(hatch,'rotation_euler',0,.80);anim(sensor,'rotation_euler',2,.98)
dets=[]
for i,(x,y,z) in enumerate([(-1.18,.75,.12),(1.26,-.58,.32),(-1.24,-.86,-.10),(1.06,.83,-.29)]):
 tag=f'{i+1:02}'
 seat=(x*.75,y,z);pod=group('Detach_Cluster_'+tag,seat,root);dets.append(pod)
 rod('Capped node socket',seat,(x,y,z),.24,steel,spine,10)
 joint=group('ClusterTrim_'+tag,seat,pod);anim(joint,'rotation_euler',1,(-1)**i*.24)
 ico('Cluster load-bearing kernel',(x,y,z),(.67,.79,.59),dark,joint,2)
 for j in range(9):
  t=j*m.tau/9+.2*i;xx=x+.55*m.cos(t);yy=y+.55*m.sin(t);zz=z+.13+R.uniform(-.10,.21)
  rr=R.uniform(.16,.28);ico('Load-linked carbon nodule',(xx,yy,zz),(rr,rr*.92,rr*.64),dark,joint)
  if j%2:
   rod('Capped cluster nerve',(xx,yy,zz),(x,y,z),.044,copper,joint,8)
  if j%3==0:ico('Local ember signal',(xx,yy,zz+.14),(.06,.065,.047),hot,joint)
 for j in range(5):
  t=j*m.tau/5+.37*i;xx=x+.48*m.cos(t);yy=y+.41*m.sin(t);zz=z+.44+R.uniform(-.1,.13)
  shard('Faceted overworn tessera',(xx,yy,zz),R.uniform(.27,.39),R.uniform(.24,.42),.119,petrol if (j+i)%3==0 else bone[(i+j)%4],joint,rot=t)
 # Each cluster has solid undersurface, not skin only.
 shard('Ventropod resin lining',(x,y,z-.41),.57,.53,.16,dark,joint,rot=.4*i)
for side,tag in ((-1,'L'),(1,'R')):
 x=side*1.09
 a=group('Detach_Petal_'+tag,(x,-.44,.49),root);dets.append(a)
 h=group('PetalFlex_'+tag,(x,-.44,.49),a);anim(h,'rotation_euler',1,side*.40)
 for i in range(3):shard('Outer bone shield flake',(x+side*(.3+i*.19),-.58+i*.32,.65-i*.082),.49,.29,.18,bone[(i+1)%4],h,rot=side*.5)
 rod('Petal cap pin',(x,-.52,.47),(x,-.34,.47),.106,steel,spine,10)
for side,tag in ((-1,'L'),(1,'R')):
 x=side*.76;y=-1.42;z=-.12
 body=group('Detach_Propulsion_'+tag,(x,y,z),root);dets.append(body);g=group('NozzleYaw_'+tag,(x,-1.58,z),body)
 h=group('NozzlePitch_'+tag,(x,-1.89,z),g);anim(g,'rotation_euler',2,side*.20);anim(h,'rotation_euler',0,-side*.13)
 rod('Permanent capped nozzle root',(x,-1.28,z),(x,-1.56,z),.222,steel,spine,12)
 P=[(.23,-1.65),(.27,-1.87),(.36,-2.18),(.35,-2.28),(.25,-2.28),(.22,-2.14),(.15,-1.90),(.14,-1.79)]
 V=[(x+rr*m.cos(j*m.tau/20),yy,z+rr*m.sin(j*m.tau/20)) for rr,yy in P for j in range(20)]
 F=[(i*20+j,i*20+(j+1)%20,((i+1)%len(P))*20+(j+1)%20,((i+1)%len(P))*20+j) for i in range(len(P)) for j in range(20)]
 solid('Closed annular pressure nozzle',V,F,petrol,h,w=.01)
 rod('Recessed emissive cup',(x,-1.89,z),(x,-1.92,z),.13,hot,h)
socket=group('Mount_Exchange',(0,1.47,-.30),spine)
tool=group('Detach_ExchangePod',(0,1.47,-.30),socket);dets.append(tool)
slide=group('Exchange_slide',(0,1.47,-.30),tool)
p0=slide.location.y
for f,v in [(1,0),(31,.29),(61,0)]:
 slide.location.y=p0+v;slide.keyframe_insert('location',index=1,frame=f)
slide.animation_data.action.name='operate_Exchange_slide'
ico('Closed node with amber locator',(0,1.93,-.30),(.42,.54,.33),dark,slide,2)
for j in range(3):
 x=(j-1)*.22
 shard('Shell of attached exchange node',(x,1.89,-.054),.21,.35,.104,bone[(j+1)%4],slide,rot=.19*j)
 ico('Node locator',(x,2.22,-.18),(.06,.085,.075),hot,slide)
# Two hinged grab fingers, an exchange mechanism rather than legs.
tel=group('Manipulator_swivel',(1.17,.98,-.33),spine);anim(tel,'rotation_euler',2,-.29)
el=group('Manipulator_hinge',(1.53,1.46,-.42),tel);anim(el,'rotation_euler',0,.37)
w=group('Manipulator_wrist',(1.68,1.82,-.42),el);anim(w,'rotation_euler',1,.27)
rod('Service tool upper link',(1.17,.98,-.33),(1.53,1.46,-.42),.109,petrol,tel,10)
rod('Service tool lower link',(1.53,1.46,-.42),(1.68,1.82,-.42),.097,steel,el,10)
for side,tag in ((-1,'L'),(1,'R')):
 f=group('Grab_'+tag,(1.68+side*.10,1.87,-.42),w);anim(f,'rotation_euler',2,side*.26)
 rod('Closed chitin grab member',(1.68+side*.10,1.86,-.42),(1.68+side*.18,2.16,-.42),.066,bone[1],f,8)
ret=group('SurveySatelliteRoot',(0,0,0),None,alt)
ico('Satellite sealed core',(0,.49,0),(.31,.58,.25),petrol,ret,2,alt)
for j in (-1,1):shard('Survey satellite broad fin',(j*.36,.67,.07),.31,.31,.08,bone[2],ret,alt,rot=j*.31)
ico('Survey lens',(0,.98,0),(.12,.095,.087),hot,ret,2,alt)
alt.hide_render=True
def camera(n,p,w,target=(0,0,.10)):
 d=b.data.cameras.new(n);d.type='ORTHO';d.ortho_scale=w;o=b.data.objects.new(n,d);studio.objects.link(o);o.location=p;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
def light(n,p,w,c,siz):
 d=b.data.lights.new(n,'AREA');d.energy=w;d.color=c;d.size=siz;o=b.data.objects.new(n,d);studio.objects.link(o);o.location=p;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
hero=camera('Covenant oblique',(-5,8,5),7.7);rear=camera('Covenant rear',(6,-8,4),7.9);front=camera('Covenant forward',(0,9,0),7.2);side=camera('Covenant side',(9,0,0),7.4);ex=camera('Cluster breakup',(-5,8,5),10.9)
light('Warm star',(-4,5,7),2000,(1,.76,.50),6);light('Blue green bounce',(4,-6,5),2150,(.49,.84,.96),5);light('Quiet eye fill',(4,6,3),780,(.87,.95,1),5)
s.render.engine='CYCLES';s.cycles.samples=36;s.cycles.use_denoising=False;s.render.film_transparent=True;s.render.resolution_x=1024;s.render.resolution_y=700;s.render.resolution_percentage=100;s.render.image_settings.color_mode='RGBA';s.camera=hero;s.frame_end=61;s.frame_set(1);b.context.view_layer.update()
for o in list(actor.objects)+list(alt.objects):
 if o.type!='MESH':continue
 er={}
 for p in o.data.polygons:
  for edge in p.edge_keys:er[edge]=er.get(edge,0)+1
 assert set(er.values())=={2},o.name
info=dict(actor_objects=len(actor.objects),mesh_count=sum(o.type=='MESH' for o in actor.objects),source_faces=sum(len(o.data.polygons) for o in actor.objects if o.type=='MESH'),actions=sum(bool(o.animation_data) for o in actor.objects),detach={x.name:x.parent.name for x in dets},units='metres',mass_kg=None,proxy='convex groups, ignore decorative nodes')
Path('asset.json').write_text(json.dumps(info,indent=2)+'\n')
b.ops.wm.save_as_mainfile(filepath=str(Path('covenant.blend').resolve()),compress=True)
for c,n in ((actor,'covenant'),(alt,'satellite')):
 b.ops.object.select_all(action='DESELECT')
 for o in c.objects:o.select_set(True)
 b.ops.export_scene.gltf(filepath=str(Path(n+'.glb').resolve()),use_selection=True,export_extras=True,export_format='GLB')
def render(n,c,f=1):
 s.frame_set(f);s.camera=c;s.render.filepath=str(Path(n+'.png').resolve());b.ops.render.render(write_still=True)
render('hero',hero);render('rear',rear,31);render('front',front);render('side',side)
for o in [tool]+list(tool.children_recursive):o.hide_render=True
ret.matrix_world=socket.matrix_world;alt.hide_render=False;b.context.view_layer.update();assert (ret.matrix_world.translation-socket.matrix_world.translation).length<1e-6
render('swap',hero);alt.hide_render=True
for o in [tool]+list(tool.children_recursive):o.hide_render=False
s.frame_set(31)
for i,o in enumerate(dets):
 b.context.view_layer.update();w=o.matrix_world.copy();o.parent=None;o.matrix_world=w;b.context.view_layer.update();assert (o.matrix_world.translation-w.translation).length<1e-6
 d=w.translation.normalized();w.translation+=d*(.73+.10*(i%3));o.matrix_world=w
render('breakout',ex,31)
for o in dets:
 for a in [o]+list(o.children_recursive):a.hide_render=True
render('core',hero)
