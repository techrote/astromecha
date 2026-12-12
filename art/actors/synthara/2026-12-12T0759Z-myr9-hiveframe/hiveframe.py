import bpy as b, math as m, json
from mathutils import Vector, Matrix
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
def mkcoll(n):
 c=b.data.collections.new(n);s.collection.children.link(c);return c
actor=mkcoll('01 MYR-9 Hiveframe');alt=mkcoll('02 Service bioreactor');studio=mkcoll('03 Inspection only')
def mat(n,c,mt,r,em=0):
 a=b.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1);p=a.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=mt;p.inputs['Roughness'].default_value=r
 if em:p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=em
 return a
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
ivory=mat('Cool enamel ceramic',(.54,.66,.59),.29,.28)
white=mat('Chalk ceramic',(.78,.79,.65),.21,.32)
jade=mat('Glazed oxidized teal',(.034,.33,.29),.56,.22)
deep=mat('Nacre dark teal',(.024,.091,.092),.63,.34)
gold=mat('Honey alloy',(.53,.27,.074),.68,.29)
pink=mat('Cultivated violet membrane',(.43,.07,.51),.30,.31,.28)
lip=mat('Glowing amethyst tips',(.66,.12,.76),.25,.29,.75)
sea=mat('Ion eye',(.048,.58,.52),.22,.20,1.3)
black=mat('Black pressure seal',(.017,.028,.030),.43,.37)
def egg(n,p,d,ma,pa=root,c=actor):
 b.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=p)
 o=b.context.object;o.scale=d;b.ops.object.transform_apply(location=False,rotation=False,scale=True)
 for f in o.data.polygons:f.use_smooth=True
 return finish(o,n,ma,pa,c,0)
def ann(n,x,z,profile,ma,pa,c=actor,N=32):
 v=[(x+r*m.cos(k*m.tau/N),y,z+r*m.sin(k*m.tau/N)) for y,r in profile for k in range(N)]
 f=[(i*N+k,i*N+(k+1)%N,((i+1)%len(profile))*N+(k+1)%N,((i+1)%len(profile))*N+k) for i in range(len(profile)) for k in range(N)]
 return solid(n,v,f,ma,pa,c,.006)
def anim(o,i,d,attr='rotation_euler',peak=45):
 for f,v in ((1,0),(peak,d),(90,0)):
  getattr(o,attr)[i]+=0 if f==1 else (v-prior)
  prior=v
  o.keyframe_insert(attr,index=i,frame=f)
 o.animation_data.action.name=o.name+'_travel'
def petal(n,pa,side,lower,ma):
 # A watertight double skin with amber-colored edge and independently graded panels.
 N=14;M=7;xlo=.12 if lower else .23;xhi=1.73 if lower else 1.63
 y0=-1.32 if lower else -1.39;y1=1.23 if lower else 1.30
 verts=[]
 for layer in (0,1):
  for i in range(N+1):
   u=i/N;yy=y0+(y1-y0)*u;span=m.sin(m.pi*(.08+.84*u))**.60
   for j in range(M+1):
    v=j/M;xx=side*(xlo+v*(xhi-xlo)*span)
    z= (.13 +span*(.95-.63*v**1.5)) if not lower else (-.34-span*(.38-.19*v)*m.sin(.1+v*2.5))
    z+= (-1 if not lower else 1)*layer*.094
    verts.append((xx,yy,z))
 S=(N+1)*(M+1);f=[]
 for l in (0,S):
  for i in range(N):
   for j in range(M):
    k=l+i*(M+1)+j;f.append((k,k+1,k+M+2,k+M+1))
 border=list(range(M+1))+[i*(M+1)+M for i in range(1,N+1)]+[N*(M+1)+j for j in range(M-1,-1,-1)]+[i*(M+1) for i in range(N-1,0,-1)]
 f.extend((a,d,d+S,a+S) for a,d in zip(border,border[1:]+border[:1]))
 o=solid(n,verts,f,ma,pa,w=.011);o.data.materials.append(gold);o.data.materials.append(jade)
 for k,p in enumerate(o.data.polygons):
  p.material_index=1 if k>=2*N*M else (2 if k<N*M and (k%M==M-1 or k//M<2) else 0)
  p.use_smooth=(k<2*N*M)
 return o
cage=group('Retained pressure spine',(0,0,0),root)
egg('Capped axial hull',(0,-.20,-.11),(.69,1.44,.62),deep,cage)
egg('Capped forward pressure cabin',(0,1.025,.29),(.76,.66,.51),black,cage)
egg('Glazed dark teal canopy',(0,1.24,.43),(.63,.56,.40),jade,cage)
ann('Forward joining rim',0,.31,[(.74,.67),(.91,.74),(.97,.70),(.83,.64)],gold,cage)
ann('Aft spine port',0,-.10,[(-.95,.61),(-1.26,.70),(-1.33,.63),(-1.11,.53)],gold,cage)
for x in (-.62,.62):
 rod('Cantilevered shoulder spar',(x,.98,-.14),(x*2.1,.74,-.24),.138,gold,cage,12)
 rod('Closed long exchanger manifold',(x,-.98,-.26),(x,.61,-.24),.128,jade,cage,16)
for i in range(7):
 yy=-.91+i*.21
 ann('Ribbed diaphragm segment',0,-.06,[(yy,.63),(yy+.043,.71),(yy+.097,.67),(yy+.08,.61)],gold if i%3==0 else deep,cage,N=20)
for j in (-1,1):
 for i in range(3):
  egg('Raised trim inset',(j*(.14+i*.125),1.70-.045*i,.46-.035*i),(.066,.062,.043),sea,cage)
sensor=group('Sensor_yaw',(0,1.07,.73),cage)
egg('Sensor cab crown',(0,1.08,.805),(.23,.27,.13),ivory,sensor)
egg('Instrument window',(0,1.31,.81),(.145,.059,.055),sea,sensor)
anim(sensor,2,.52)
dets=[]
for side,tag in ((-1,'L'),(1,'R')):
 g=group('Detach_'+tag+'_ceramic_petals',(side*1.02,0,.58),root);dets.append(g)
 upper=group(tag+'_shell_hinge',(side*1.14,0,.70),g)
 petal('Scalloped upper ceramic carapace',upper,side,False,white)
 anim(upper,1,side*1.04)
 for i in range(6):
  yy=-.82+i*.198
  span=m.sin(m.pi*(.08+.84*(yy+1.39)/2.69))**.60
  cross=(1.10-.23)/(1.40*span)
  zz=.13+span*(.95-.63*cross**1.5)
  vent=egg('Seated nacre ventilation louver',(side*1.10,yy,zz+.009),(.108,.038,.021),deep,upper)
  vent.rotation_euler.y=side*.50
  pin=egg('Ceramic witness bead',(side*.86,yy,.13+span*(.95-.63*((.86-.23)/(1.40*span))**1.5)),(.020,.020,.014),gold,upper)
 for yy in (-.65,.42):
  rod('Ceramic hinge locked pin',(side*1.17,yy-.10,.56),(side*1.17,yy+.10,.56),.065,gold,upper,10)
 g=group('Detach_'+tag+'_undershell',(side*1.06,0,-.49),root);dets.append(g)
 petal('Closed lower nacre skirt',g,side,True,jade)
 for yy in (-.72,.05,.81):
  egg('Skirt ceramic bolted stud',(side*1.27,yy,-.45),(.105,.095,.072),ivory,g)
 x=side
 a=(1.32*x,.79,-.27);e=(1.59*x,1.36,-.54);w=(1.68*x,1.86,-.48)
 arm=group('Detach_'+tag+'_tool_bow',a,root);dets.append(arm)
 sh=group(tag+'_shoulder',a,arm);el=group(tag+'_elbow',e,sh);wr=group(tag+'_wrist',w,el)
 for n,p,q,joint in [('upper',a,e,sh),('lower',e,w,el)]:
  rod('Closed tool bow '+n,p,q,.152,jade,joint,14)
  mid=(Vector(p)+Vector(q))/2
  o=egg('Convex ceramic fairing',mid+Vector((x*.09,-.007,.080)),(.15,.15,(Vector(q)-Vector(p)).length*.51),ivory,joint)
  o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('Z','Y').to_euler()
  rod('Detachable gold mooring stub',(q[0]-.18,q[1],q[2]),(q[0]+.18,q[1],q[2]),.103,gold,joint,12)
 socket=group('Mount_'+tag+'_tool',w,wr);tool=group('Detach_'+tag+'_terminal',w,socket);dets.append(tool)
 egg('Tool pressure case',w,(.23,.22,.17),deep,tool)
 if side<0:
  bit=group('Cultivation_auger_roll',w,tool);anim(bit,1,m.tau)
  for k in range(4):
   ann('Auger fin root',w[0],w[2],[(1.94+.105*k,.205-.031*k),(2.04+.105*k,.192-.033*k),(2.10+.105*k,.126-.019*k),(1.96+.105*k,.135-.014*k)],gold if k%2 else jade,bit,N=12)
 else:
  for sign,word in [(-1,'inside'),(1,'outside')]:
   p=(w[0]+sign*.14,1.99,w[2]);finger=group('Clamp_'+word,p,tool)
   rod('Fitted golden clamp link',p,(p[0]+sign*.11,2.31,p[2]),.063,gold,finger,10)
   rod('Fitted ceramic tool pad',(p[0]+sign*.11,2.31,p[2]),(p[0]+sign*.028,2.47,p[2]+.025),.071,ivory,finger,10)
   anim(finger,2,sign*.31)
 for o,i,d in [(sh,2,-side*.34),(el,0,-.32),(wr,1,side*.47)]:
  anim(o,i,d)
aft=group('Detach_broad_bell',(0,-1.28,-.08),root);dets.append(aft)
yaw=group('Bell_yaw',(0,-1.33,-.08),aft);pitch=group('Bell_pitch',(0,-1.55,-.08),yaw)
ann('Broad sculpted thrust bell',0,-.08,[(-1.25,.45),(-1.48,.60),(-1.80,.76),(-2.15,.91),(-2.26,.88),(-2.25,.79),(-2.02,.69),(-1.81,.55),(-1.45,.43)],jade,pitch)
ann('Warm mouth ring',0,-.08,[(-2.08,.887),(-2.18,.925),(-2.28,.879),(-2.25,.821),(-2.19,.871)],gold,pitch)
rod('Deep bell throat',(0,-1.49,-.08),(0,-1.68,-.08),.401,black,pitch,24)
ann('Amethyst ignition rim',0,-.08,[(-1.67,.23),(-1.69,.30),(-1.73,.29),(-1.72,.23)],pink,pitch, N=24)
for i in range(12):
 th=i*m.tau/12;u=m.cos(th);v=m.sin(th)
 rod('Ribbed external bell stiffener',(.55*u,-1.49,.55*v-.08),(.86*u,-2.12,.86*v-.08),.040,gold,pitch,8)
anim(yaw,2,.25);anim(pitch,0,-.22)
dock=group('Mount_bioreactor',(0,-.28,.68),cage)
rod('Capped cassette saddle',(-.46,-.66,.63),(.46,-.66,.63),.135,gold,cage,18)
rod('Capped cassette saddle B',(-.46,.10,.63),(.46,.10,.63),.135,gold,cage,18)
bio=group('Detach_growth_cassette',dock.matrix_world.translation,dock);dets.append(bio)
egg('Sealed amethyst growth pressure capsule',(0,-.27,.80),(.242,.65,.23),pink,bio)
for i in range(10):
 y=-.81+i*.105;x=.176*m.cos(.87*i);z=.93+.072*m.sin(.67*i)
 rod('Connected crystal transmission branch',(x*.27,y,.81),(x,y+.15,z),.055,pink,bio,6)
 rod('Violet grown facet',(x,y+.15,z),(x*1.19,y+.20,z+.073),.069,lip,bio,6)
for yy in (-.90,.29):
 rod('Ceramic pressure capsule end',(0,yy-.07,.80),(0,yy+.065,.80),.22,gold,bio,16)
flower=group('Detach_dorsal_flower',(0,-.92,1.08),root);dets.append(flower)
mast=group('Flower_rise',(0,-.92,1.08),flower)
rod('Raised articulating dish mast',(0,-.95,.59),(0,-.92,1.35),.071,deep,mast)
egg('Flower mechanical hub',(0,-.92,1.38),(.19,.19,.115),gold,mast)
for i in range(7):
 angle=i*m.tau/7;u=Vector((m.cos(angle),m.sin(angle),0));v=Vector((-u.y,u.x,0));origin=Vector((0,-.92,1.38))
 hinge=group('Diaphragm_fold_%02d'%i,origin+.15*u,mast)
 p0=origin+.14*u;p1=origin+.42*u+Vector((0,0,.12));p2=origin+.59*u+Vector((0,0,.19))
 vs=[p0-v*.065,p1-v*.16,p2-v*.06,p2+v*.06,p1+v*.16,p0+v*.065]
 sld=solid('Shaped ceramic flower diaphragm',[tuple(p+Vector((0,0,z))) for z in (0,.046) for p in vs],[(0,1,2,3,4,5),(11,10,9,8,7,6)]+[(j,(j+1)%6,(j+1)%6+6,j+6) for j in range(6)],ivory,hinge,w=.013)
 rod('Membrane conductor',p0+Vector((0,0,.053)),p2+Vector((0,0,.055)),.018,pink,hinge,8)
 anim(hinge,0,.25*m.sin(angle));anim(hinge,1,-.25*m.cos(angle))
anim(mast,0,.42)
spare=group('ServiceCassetteRoot',(0,0,0),None,alt)
egg('Sealed teal exchange capsule',(0,.01,.12),(.242,.65,.23),deep,spare,alt)
for yy in (-.57,.55):
 rod('Keyed service terminal',(0,yy-.07,.12),(0,yy+.065,.12),.22,gold,spare,16,alt)
for i in range(5):
 egg('Field diagnostic light',((i-2)*.077,.04,.33),(.025,.11,.020),sea,spare,alt)
alt.hide_render=True
def camera(n,p,w,target=(0,0,.10),lens='ORTHO'):
 d=b.data.cameras.new(n);d.type=lens;d.ortho_scale=w;o=b.data.objects.new(n,d);studio.objects.link(o);o.location=p;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
def light(n,p,w,c,siz):
 d=b.data.lights.new(n,'AREA');d.energy=w;d.color=c;d.size=siz;o=b.data.objects.new(n,d);studio.objects.link(o);o.location=p;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
hero=camera('Hiveframe daylight',(-5,8,4.7),7.5);rear=camera('Bell and exposed lattice',(5,-8,5.7),8.0);front=camera('Orthographic front',(0,8,0),6.8);side=camera('Orthographic port',(9,0,0),7.5);under=camera('Ventral check',(-2,-5,-7),8.7);ex=camera('Breakaway couplings',(-6,7,7),11.7)
light('Warm key',(-5,5,7),2000,(1,.89,.7),5);light('Cyan rim',(4,-6,6),2330,(.47,.83,.98),4);light('Cabin bounce',(3,5,2),760,(.76,.89,1),5);light('Ventral reflector',(-3,-2,-4),680,(.56,.76,.84),4)
s.render.engine='CYCLES';s.cycles.samples=52;s.cycles.use_denoising=False;s.render.film_transparent=True;s.render.resolution_x=1024;s.render.resolution_y=700;s.render.resolution_percentage=100;s.render.image_settings.color_mode='RGBA';s.camera=hero;s.frame_end=90;s.frame_set(1);b.context.view_layer.update()
for o in list(actor.objects)+list(alt.objects):
 if o.type!='MESH':continue
 er={}
 for p in o.data.polygons:
  for edge in p.edge_keys:er[edge]=er.get(edge,0)+1
 assert set(er.values())=={2},o.name
info=dict(actor_objects=len(actor.objects),mesh_count=sum(o.type=='MESH' for o in actor.objects),source_faces=sum(len(o.data.polygons) for o in actor.objects if o.type=='MESH'),actions=sum(bool(o.animation_data) for o in actor.objects),detachment_parent={x.name:x.parent.name for x in dets},units='metres',blender_aim='+Y',godot_aim='-Z',mass_kg=None,com_hint='pressure spine local origin; not measured',proxy_intentions=['Pressure spine + canopy: capsule and convex hull','Ceramic petals: thin shaped convex sets, keep hinge reveal clear','Bell: coarse shell with an honest open cavity','Tools/cassette: one simple proxy per rigid root; no proxy for fine veins'])
Path('asset.json').write_text(json.dumps(info,indent=2)+'\n')
b.ops.wm.save_as_mainfile(filepath=str(Path('hiveframe.blend').resolve()),compress=True)
for c,n in ((actor,'hiveframe'),(alt,'service-cassette')):
 b.ops.object.select_all(action='DESELECT')
 for o in c.objects:o.select_set(True)
 b.ops.export_scene.gltf(filepath=str(Path(n+'.glb').resolve()),use_selection=True,export_extras=True,export_format='GLB')
def render(n,c,f=1):
 s.frame_set(f);s.camera=c;s.render.filepath=str(Path(n+'.png').resolve());b.ops.render.render(write_still=True)
render('hero',hero);render('rear-open',rear,45);render('front',front);render('side',side);render('underside',under)
for o in [bio]+list(bio.children_recursive):o.hide_render=True
spare.matrix_world=dock.matrix_world;alt.hide_render=False;b.context.view_layer.update();assert (spare.matrix_world.translation-dock.matrix_world.translation).length<1e-6
render('cassette-swap',rear,45);alt.hide_render=True
for o in [bio]+list(bio.children_recursive):o.hide_render=False
s.frame_set(45);b.context.view_layer.update()
worlds={o:o.matrix_world.copy() for o in dets}
for i,o in enumerate(dets):
 w=worlds[o].copy();o.parent=None;o.matrix_world=w;b.context.view_layer.update();assert max(abs((o.matrix_world-w)[a][j]) for a in range(4) for j in range(4))<1e-6
 d=(w.translation+Vector((0,0,.05))).normalized();w.translation+=d*(.69+.12*(i%4));o.matrix_world=w
render('breakout',ex,45)
for o in dets:
 for a in [o]+list(o.children_recursive):a.hide_render=True
render('core',hero)
print('PASS: closed source shells, neutral socket match, 11 non-neutral detach transforms, studio poses.')
