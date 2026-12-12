import bpy as b, math as m, json
from mathutils import Vector, Matrix
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
def mkcoll(n):
 c=b.data.collections.new(n);s.collection.children.link(c);return c
actor=mkcoll('01 Actor A · coring');alt=mkcoll('02 Spare retort cassette');studio=mkcoll('03 Inspection only')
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
ivory=mat('Ceramic ivory',(.68,.60,.41),.28,.32);gold=mat('Brushed ochre',(.65,.32,.079),.76,.27);teal=mat('Polar survey glazing',(.02,.31,.31),.26,.22,.24);red=mat('Vermilion heat panels',(.40,.046,.031),.26,.33)
z=.08
body=group('PressureSpine',(0,0,0),root)
rod('Closed central pressure canister',(0,-1.58,.10),(0,1.22,.10),.66,ivory,body,12)
wedge('Forward visor wedge',(0,.70,0),1.45,1.16,.21,.96,1.17,.37,ivory,body)
wedge('Teal pressure canopy',(0,.91,.07),1.15,.94,.32,.82,.92,.25,teal,body)
for i in range(8):
 t=i*m.tau/8;x=.53*m.cos(t);zz=.10+.53*m.sin(t)
 rod('Retained back pressure cap studs',(x,-1.57,zz),(x,-1.67,zz),.048,steel,body,8)
rod('Retained capped central bus',(0,-1.53,.10),(0,-1.70,.10),.21,steel,body,10)
box('Dark lower chassis keel',(0,.34,-.40),(1.15,2.13,.38),iron,body)
for i in range(7):
 x=(i-3)*.128
 box('Milled vent',(x,1.42,-.24),(.061,.11,.16),black,body,w=.008)
for side,tag in [(-1,'L'),(1,'R')]:
 x=side*.91
 for k in range(4):
  y=-1.41+k*.61
  p=(x,y,.21);q=(x,y+.62,.21)
  rod('Ring-feed longitudinal truss',p,q,.045,gold,body,10)
  rod('Open triangular cross brace',p,(x*.86,y+.32,-.40),.043,ivory,body,10)
  rod('Return brace',(x*.86,y+.32,-.40),q,.043,ivory,body,10)
  box('Closed heat exchanger attachment',(x*.83,y,.22),(.16,.23,.31),red if k==2 else steel,body,w=.016)
 for y in (-1.30,.58):
  rod('Through spacer',(side*.53,y,.20),(side*1.14,y,.20),.097,steel,body)
hatch=group('Hatch_pin',(0,-.70,.75),body)
box('Hinged oval-edged hatch',(0,-.27,.80),(.76,.84,.113),ivory,hatch,w=.051)
for x in (-.28,.28):rod('Hatch hinge eye',(x-.08,-.68,.83),(x+.08,-.68,.83),.073,gold,hatch)
sensor=group('Sensor_yaw',(.01,-.73,.85),body)
rod('Sensor pedestal',(0,-.73,.81),(0,-.73,1.25),.09,iron,sensor)
box('Raked sensor head',(0,-.63,1.22),(.51,.29,.16),ivory,sensor)
box('Teal instrument slit',(0,-.46,1.22),(.38,.055,.095),teal,sensor,w=.012)
rim=group('RingCarrier',(0,-1.61,.13),root)
det=[]
for i in range(4):
 ang0=i*m.pi/2+.043;ang1=(i+1)*m.pi/2-.043
 node=group(f'Detach_RingArc_{i+1:02}',(1.72*m.cos((ang0+ang1)/2),-1.94,.13+1.72*m.sin((ang0+ang1)/2)),rim);det.append(node)
 def arc(n,rs,ys,ma):
  V=[(rr*m.cos(t),y,.13+rr*m.sin(t)) for t in [ang0+(ang1-ang0)*j/20 for j in range(21)] for rr,y in [(rs[0],ys[0]),(rs[1],ys[0]),(rs[1],ys[1]),(rs[0],ys[1])]]
  F=[(3,2,1,0),(80,81,82,83)]+[(4*j+k,4*j+(k+1)%4,4*(j+1)+(k+1)%4,4*(j+1)+k) for j in range(20) for k in range(4)]
  return solid(n,V,F,ma,node,w=.012)
 arc('Closed ivory ring segment',(1.46,1.88),(-2.12,-1.78),ivory)
 arc('Exterior ochre ring abrasion rail',(1.85,1.95),(-2.06,-1.83),gold)
 arc('Front pale marbled rim rail',(1.49,1.61),(-1.796,-1.746),steel)
 arc('Inset graphite conduit',(1.475,1.56),(-2.164,-2.10),black)
 for j in range(2,20,3):
  t=ang0+(ang1-ang0)*j/20;x=1.706*m.cos(t);zz=.13+1.706*m.sin(t)
  rod('Collar securing bolt',(x,-2.113,zz),(x,-2.20,zz),.049,gold,node,8)
  rod('Safety shear plug',(x,-1.79,zz),(x,-1.732,zz),.034,gold,node,8)
 for t in (ang0,ang1):
  x=1.67*m.cos(t);zz=.13+1.67*m.sin(t)
  rod('Cap of separable ring root',(x,-2.12,zz),(x,-1.77,zz),.083,red,node,10)
 front=(.83*m.cos((ang0+ang1)/2),-1.23,.12+.58*m.sin((ang0+ang1)/2))
 end=(1.53*m.cos((ang0+ang1)/2),-1.83,.13+1.53*m.sin((ang0+ang1)/2))
 rod('Independent carrier strut',front,end,.088,gold,rim,14)
 rod('Carrier machined stop',end,(end[0],-1.68,end[2]),.145,steel,rim,14)
rack=group('Detach_ThrustRack',(0,-1.32,-.22),root);det.append(rack)
box('Fixed rack backbone',(0,-1.38,-.34),(1.65,.37,.30),steel,body)
def key(o,i,deg):
 for f,d in ((1,0),(37,deg),(73,0)):
  o.rotation_euler[i]=m.radians(d);o.keyframe_insert('rotation_euler',index=i,frame=f)
 o.animation_data.action.name='operate_'+o.name
key(rim,0,9);key(hatch,0,51);key(sensor,2,70)
for side,tag in ((-1,'L'),(1,'R')):
 x=side*.59
 yaw=group(tag+'_ThrusterYaw',(x,-1.52,-.34),rack);pit=group(tag+'_ThrusterPitch',(x,-1.59,-.34),yaw)
 rod('Bell gimbal socket',(x,-1.26,-.34),(x,-1.72,-.34),.295,iron,pit,20)
 P=[(.21,-1.65),(.23,-1.86),(.36,-2.28),(.37,-2.41),(.299,-2.41),(.235,-2.28),(.16,-1.91),(.13,-1.78)]
 V=[(x+r*m.cos(m.tau*j/24),y,-.34+r*m.sin(m.tau*j/24)) for r,y in P for j in range(24)]
 F=[(i*24+j,i*24+(j+1)%24,((i+1)%len(P))*24+(j+1)%24,((i+1)%len(P))*24+j) for i in range(len(P)) for j in range(24)]
 solid('Ochre bell shell with open throat',V,F,gold,pit,w=.01)
 key(yaw,2,side*13);key(pit,0,side*8)
# Forward articulator, docking dogs and one swappable center tool.
arm=group('Detach_Manipulator',(1.04,.61,-.25),root);det.append(arm)
sh=group('Shoulder_yaw',(1.04,.61,-.25),arm);el=group('Elbow_pitch',(1.4,1.55,-.39),sh);wr=group('Wrist_roll',(1.16,2.08,-.37),el)
rod('Upper closed arm',sh.location if False else (1.04,.61,-.25),(1.4,1.55,-.39),.16,gold,sh)
rod('Return cuff',(1.4,1.55,-.39),(1.16,2.08,-.37),.15,ivory,el)
rod('Express actuator',(1.16,1.1,-.02),(1.34,1.57,-.13),.056,steel,sh)
box('Wrist gear housing',(1.16,2.08,-.37),(.32,.31,.26),iron,wr)
for side,tag in ((-1,'A'),(1,'B')):
 x=1.16+side*.10
 j=group('DockGrab_'+tag,(x,2.19,-.37),wr)
 rod('Gripper closed finger',(x,2.18,-.37),(x+side*.12,2.58,-.37),.067,gold,j,8)
 rod('Inset finger clamp',(x+side*.12,2.58,-.37),(x+side*.05,2.65,-.37),.056,steel,j,8)
 key(j,2,side*17)
key(sh,2,-20);key(el,0,-22);key(wr,1,36)
socket=group('Mount_CorePayload',(-.37,1.26,-.37),body)
tool=group('Detach_CoreDrill',(-.37,1.26,-.37),socket);det.append(tool)
rot=group('CoreDrill_spin',(-.37,1.57,-.37),tool)
rod('Core cartridge robust outer body',(-.37,1.30,-.37),(-.37,1.86,-.37),.31,steel,tool,12)
for i in range(4):
 y=1.80+i*.18
 rod('Carbide core cup band',(-.37,y,-.37),(-.37,y+.18,-.37),.28-i*.045,gold if i%2==0 else black,rot,11)
key(rot,1,350)
ret=group('RetortRoot',(0,0,0),None,alt)
wedge('Survey retort ceramic cover',(0,.38,0),.78,.91,-.21,.29,.63,.38,ivory,ret,alt)
rod('Sample inspection eye',(0,.80,.015),(0,.90,.015),.20,teal,ret,24,alt)
for i in range(5):
 box('Retort cooling key',((i-2)*.132,.37,.293),(.061,.25,.070),gold,ret,alt,w=.012)
alt.hide_render=True
def camera(n,p,w,target=(0,0,.05)):
 d=b.data.cameras.new(n);d.type='ORTHO';d.ortho_scale=w;o=b.data.objects.new(n,d);studio.objects.link(o);o.location=p;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
def light(n,p,w,c,sz):
 d=b.data.lights.new(n,'AREA');d.energy=w;d.color=c;d.size=sz;o=b.data.objects.new(n,d);studio.objects.link(o);o.location=p;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
hero=camera('Oblique entry',(-6,8,4.8),8.8);rear=camera('Ring view',(5,-9,3.3),8.3);front=camera('Front',(0,9,0),6.8);side=camera('Beam profile',(9,0,0),7.25);explode=camera('Split ring inspection',(5,-9,4),10.7)
light('Gold key',(-4,4,6),1750,(1,.78,.57),5);light('Cool ring',(-3,-5,5),2310,(.58,.73,1),4);light('Soft teal fill',(5,3,2),580,(.81,.94,1),5)
s.render.engine='CYCLES';s.cycles.samples=36;s.cycles.use_denoising=False;s.render.film_transparent=True;s.render.resolution_x=1000;s.render.resolution_y=680;s.render.resolution_percentage=100;s.render.image_settings.color_mode='RGBA';s.camera=hero;s.frame_end=73
s.frame_set(1);b.context.view_layer.update()
for obj in list(actor.objects)+list(alt.objects):
 if obj.type!='MESH':continue
 edges={}
 for p in obj.data.polygons:
  for e in p.edge_keys:edges[e]=edges.get(e,0)+1
 assert set(edges.values())=={2},obj.name
info={'actor_objects':len(actor.objects),'meshes':sum(o.type=='MESH' for o in actor.objects),'source_faces':sum(len(o.data.polygons) for o in actor.objects if o.type=='MESH'),'actions':sum(bool(o.animation_data) for o in actor.objects),'detachable':{o.name:o.parent.name for o in det},'nominal_mass':None,'units':'metres','basis_blender':'+Y forward/+Z up','core_proxy':'few convex groups; separate tangential sectors, not disk'}
Path('asset.json').write_text(json.dumps(info,indent=2)+'\n')
b.ops.wm.save_as_mainfile(filepath=str(Path('pathfinder.blend').resolve()),compress=True)
for c,n in ((actor,'pathfinder'),(alt,'retort')):
 b.ops.object.select_all(action='DESELECT')
 for o in c.objects:o.select_set(True)
 b.ops.export_scene.gltf(filepath=str(Path(n+'.glb').resolve()),use_selection=True,export_extras=True,export_format='GLB')
def render(n,c,f=1):
 s.frame_set(f);s.camera=c;s.render.filepath=str(Path(n+'.png').resolve());b.ops.render.render(write_still=True)
render('hero',hero);render('rear',rear,37);render('front',front);render('side',side)
for o in [tool]+list(tool.children_recursive):o.hide_render=True
ret.matrix_world=socket.matrix_world;alt.hide_render=False
b.context.view_layer.update();assert (ret.matrix_world.translation-socket.matrix_world.translation).length<1e-6
render('swap',hero)
alt.hide_render=True
for o in [tool]+list(tool.children_recursive):o.hide_render=False
s.frame_set(37)
for i,o in enumerate(det[:4]):
 b.context.view_layer.update();a=o.matrix_world.copy();p=o.parent
 o.parent=None;o.matrix_world=a;b.context.view_layer.update()
 assert (o.matrix_world.translation-a.translation).length<1e-6
 t=(i+.5)*m.pi/2;a.translation+=Vector((.68*m.cos(t),-.43,.68*m.sin(t)));o.matrix_world=a
render('breakout',explode,37)
for o in det+[rim]:
 for c in [o]+list(o.children_recursive):c.hide_render=True
render('spine',rear)
