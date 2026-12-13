import bpy,math,json
from mathutils import Vector,Euler
from pathlib import Path
D=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;A=bpy.data.collections.new('V63 | rectilinear asset');S.collection.children.link(A)
def mat(n,l):
 a=bpy.data.materials.new(n); a.diffuse_color=(l,l,l,1);a.use_nodes=True
 b=a.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(l,l,l,1);b.inputs['Roughness'].default_value=.62
 return a
iron=mat('Assembly clay',.25); armor=mat('Cast plate clay',.46); shadow=mat('Internal structure clay',.11); glass=mat('Glazing clay',.08)
def point(n,xyz,p=None):
 a=bpy.data.objects.new(n,None);A.objects.link(a);a.empty_display_size=.24;a.parent=p
 if p:a.location=Vector(xyz)-Vector(p['design_pos'])
 else:a.location=xyz
 a['design_pos']=list(xyz)
 return a
root=point('V63_BRAMBLE',(0,0,0))
def b(n,c,s,p=root,m=iron,r=(0,0,0),ch=0):
 assert len(c)==3 and min(s)>0
 x,y,z=[v*.5 for v in s]
 vertices=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
 faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 mesh=bpy.data.meshes.new(n);mesh.from_pydata(vertices,[],faces);mesh.update();o=bpy.data.objects.new(n,mesh);A.objects.link(o);o.parent=p;o.location=Vector(c)-Vector(p['design_pos']);o.rotation_euler=[math.radians(q) for q in r];mesh.materials.append(m)
 if ch:
  q=o.modifiers.new('One flat chamfer','BEVEL');q.width=ch;q.segments=1;q.affect='EDGES'
 return o
def bar(n,a,z,wide,deep,p=root,m=iron):
 d=Vector(z)-Vector(a)
 o=b(n,(Vector(a)+Vector(z))/2,(wide,deep,d.length),p,m)
 o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
 return o
# Load-bearing rectangular chassis; layered along the aircraft's sagittal section.
b('Pressure core',(0,.32,4.41),(2.8,6.46,2.31),m=shadow,ch=.12)
b('Aft body trunk',(0,3.62,3.91),(3.83,4.52,2.88),m=iron,ch=.12)
b('Raised roof spine',(0,.00,6.08),(2.02,3.12,.58),m=iron,ch=.09)
b('Roof spine neck',(0,1.60,5.72),(1.63,4.60,.56),m=shadow,ch=.07)
b('Aft optics bridge',(0,3.81,6.08),(4.23,.64,.38),m=shadow,ch=.08)
b('Ventral rack upper cage',(0,-.42,2.27),(3.45,4.63,.61),m=shadow,ch=.10)
b('Aft square nozzle gimbal',(0,1.73,1.16),(1.11,1.45,.73),m=shadow,ch=.07)
b('Roof sensor stack',(0,-.29,6.83),(1.68,1.48,.56),m=shadow,ch=.08)
b('Roof sensor front plate',(0,-1.08,6.82),(1.56,.19,.28),m=armor)
b('Cab lower torque frame',(0,-2.51,3.48),(2.08,2.29,.76),m=iron,ch=.08)
b('Chin recess',(0,-4.59,2.96),(1.36,1.05,.61),m=shadow)
b('Chin skew guard',(0,-4.42,2.71),(1.83,.26,.40),m=armor,r=(-33,0,0),ch=.045)
b('Belly structure',(0,-.35,1.86),(4.52,4.62,1.12),m=shadow,ch=.10)
b('Belly central hanging cover',(0,-2.21,1.17),(1.11,1.32,1.01),m=iron,ch=.10)
# Model the window as a plane-like rectangle in an independent physically recessed metal frame.
cab=(0,-4.75,4.50); ang=-34; Q=Euler((math.radians(ang),0,0))
def frame(n,local,dims,m,ch=0):
 return b(n,Vector(cab)+Q.to_matrix()@Vector(local),dims,m=m,r=(ang,0,0),ch=ch)
frame('Recessed glazing',(0,.11,0),(1.79,.16,2.21),glass)
frame('Cab backing bulkhead',(0,.58,.05),(2.19,.78,2.54),shadow,.08)
for side in (-1,1):
 for j in (0,1):
  bar('Rectangular cab-to-frame spar',(side*.96,-4.35+(.57 if j else -.40),3.50+j*2.05),(side*1.16,-2.15,4.12+j*1.57),.37,.39,m=iron)
  bar('Short inverted cab rail',(side*1.09,-3.17,3.41),(side*1.39,-2.15,4.79),.23,.33,m=shadow)
b('Cockpit rear rectangular housing',(0,-3.03,4.23),(2.19,1.55,1.64),m=shadow,ch=.10)
b('Raked cab to roof canopy eave',(0,-2.87,5.81),(2.10,1.51,.32),m=iron,r=(-12,0,0),ch=.064)
frame('Upper cab brow',(0,-.04,1.22),(2.43,.49,.46),armor,.075)
frame('Lower cab impact sill',(0,-.10,-1.23),(2.51,.49,.52),armor,.075)
for k in (-1,1):
 frame('Window jamb',(k*1.04,-.005,.04),(.20,.35,2.48),iron,.028)
 frame('Proud square cab guard',(k*1.22,-.30,.01),(.112,.126,2.49),armor)
 for j in (-1,1): frame('Squared cab restraint',(k*.91,-.305,j*1.20),(.21,.065,.185),shadow)
 for side in (-1,1):
  b('Lower row optic',(k*(.27+side*.13),-4.98,3.00),(.16,.105,.15),m=armor)
b('Rear panel recess',(0,5.85,4.14),(2.70,.32,2.42),m=shadow)
b('Rear floating service plate',(0,6.10,4.25),(2.54,.33,1.80),m=armor,ch=.12)
b('Rear cable sill',(0,6.04,3.06),(1.92,.36,.23),m=iron)
for l in range(4):
 b('Rear slit',(0,6.30,3.19+l*.11),(1.68,.115,.043),m=shadow)
for x in [-.92,1.05]:
 b('Rear hatch cap corner',(x,6.31,4.96),(.19,.09,.18),m=iron)
 bar('Upright rear hatch grip',(x,5.89,5.36),(x,5.89,6.40),.10,.13,m=armor)
bar('Rear hatch grip crossbeam',(-.92,5.89,6.40),(1.05,5.89,6.40),.12,.13,m=armor)
for x,y,z1 in [(-.84,2.2,8.27),(.16,2.7,8.55),(.64,3.05,8.10)]:
 b('Rectangular mast base',(x,y,6.71),(.22,.22,.66),m=shadow)
 bar('Square mast',(x,y,6.9),(x,y,z1),.071,.071,m=iron)
# Stacked plates, outboard light boxes stood away from core, joint blocks and hardpoint ladders.
for sg,n in [(-1,'Port'),(1,'Starboard')]:
 def x(a):return sg*a
 y0=.68 if sg>0 else .86
 b(n+' outer volume',(x(2.04),y0,4.54),(1.08,4.99,1.97),m=shadow,ch=.09)
 b(n+' main slab',(x(2.62),.25,4.54),(.41,3.85,1.67),m=iron,ch=.115)
 b(n+' inset forward cheek',(x(2.67),-2.21,4.61),(.46,1.61,1.62),m=armor,r=(18,x(13),0),ch=.10)
 b(n+' cheek upper cleat',(x(2.85),-1.37,5.42),(.16,2.42,.20),m=armor)
 b(n+' cheek underplate',(x(2.51),-.24,3.57),(.65,3.05,.24),m=armor,r=(8,0,0),ch=.06)
 b(n+' aft box',(x(2.23),4.50,4.03),(.99,2.52,1.17),m=iron,ch=.16)
 b(n+' aft lower pack',(x(2.41),4.42,3.09),(.93,2.19,.69),m=iron,ch=.09)
 for a,z in [(-.93,4.05),(1.67,4.99),(1.87,4.01)]:
  b('Flush plate square',(x(2.89),a,z),(.07,.13,.13),m=armor)
 U=[(x(2.79),-2.73,5.41),(x(3.03),-2.03,5.87),(x(3.04),3.10,5.87),(x(3.04),3.10,5.05),(x(3.04),2.07,4.07),(x(2.79),1.52,4.06)]
 for a,z in zip(U,U[1:]):bar('Square side service cage',a,z,.128,.128,m=armor)
 # Open space between the two high lamp pods and the shoulder drill drive is deliberate.
 b(n+' upper light standoff',(x(2.53),3.81,6.13),(1.30,.51,.35),m=shadow)
 b(n+' upper optics box',(x(3.23),4.06,6.20),(1.28,1.64,1.25),m=iron,ch=.155)
 b(n+' four-lamp inset backing',(x(3.23),3.213,6.20),(1.02,.13,1.01),m=shadow,ch=.07)
 for i in [-1,1]:
  for j in [-1,1]: b(n+' square lens',(x(3.23)+i*.238,3.128,6.20+j*.235),(.33,.105,.32),m=armor,ch=.04)
 shp=(x(2.81),.05,3.86);elp=(x(3.92),-1.42,3.15);wr=(x(4.77),-3.17 if sg<0 else -2.40,2.20)
 sy=point(n+'_shoulder_yaw',shp,root); e=point(n+'_elbow_pitch',elp,sy); w=point(n+'_wrist',wr,e)
 sck=point(n+'_tool_socket',(x(4.76),wr[1]-.70,1.99),w)
 b(n+' shoulder step',(x(4.00),-.17,4.25),(2.04,1.85,.56),sy,iron,r=(9,0,x(3.)),ch=.14)
 b(n+' gusset behind shoulder',(x(3.45),.04,4.11),(1.23,1.14,.77),sy,shadow,ch=.09)
 b(n+' shoulder top armour',(x(4.16),-.03,4.66),(1.48,1.27,.36),sy,armor,r=(10,0,0),ch=.09)
 bar(n+' under-arm linkage',(x(2.87),.01,3.68),elp,.57,.60,sy,shadow)
 b(n+' elbow box',(x(3.85),-1.37,3.13),(1.08,1.28,.93),e,shadow,ch=.10)
 b(n+' elbow lock plate',(x(4.36),-1.37,3.15),(.17,.73,.74),e,armor,ch=.07)
 for k in [-1,1]:
  bar(n+' forearm twin ram',(x(3.95)+k*.34,-1.44,3.19),(x(4.72)+k*.36,wr[1],2.40),.25,.20,e,iron)
 b(n+' wearing plate',(x(4.62),wr[1]+.05,2.92),(1.69,2.01,.57),e,armor,r=(22,x(7),0),ch=.11)
 b(n+' lower wrist yoke',(x(4.71),wr[1]-.56,2.00),(1.42,1.25,.52),w,shadow,r=(18,0,0),ch=.07)
 b(n+' forearm underarm casting',(x(4.62),wr[1]+.14,2.34),(1.40,1.47,.67),e,iron,r=(18,0,0),ch=.09)
 g0=(x(5.28),wr[1]+.42,3.22);g1=(x(5.66),wr[1]+.25,3.78);g2=(x(5.79),wr[1]-.67,3.66);g3=(x(5.66),wr[1]-.87,2.73)
 for a,z in zip([g0,g1,g2],[g1,g2,g3]):bar('Square guarded forearm handle',a,z,.11,.11,e,armor)
 if sg<0:
  # A stylised, non-functional twin opening tool for the game silhouette.
  b('Port heavy tool outer jacket',(x(4.76),-5.15,1.72),(1.51,3.22,1.57),sck,iron,ch=.135)
  b('Port tool forward face',(x(4.76),-6.78,1.74),(1.42,.28,1.49),sck,armor,ch=.11)
  for panel in [1.37,2.10]:
   for d in [-.24,.24]:b('Rectangular tool nose rail',(x(4.76)+d,-7.05,panel),(.185,1.32,.29),sck,shadow)
   b('Black recess between rectangular nose rails',(x(4.76),-6.87,panel),(.3,.16,.25),sck,shadow)
  b('Port tool upper wear seam',(x(4.76),-6.13,2.54),(1.56,.29,.10),sck,armor)
 else:
  b('Grapple palm',(x(4.77),-3.34,1.92),(1.45,1.15,.82),sck,iron,ch=.11)
  for j in range(3):
   a=(x(4.28+j*.49),-3.79,1.51);p=point(f'Grapple_jaw_{j+1:02d}',a,sck)
   q=(a[0],-4.02,.86); r=(a[0],-4.25,.81)
   bar('Square grapple finger',a,q,.27,.32,p,shadow)
   bar('Flat finger return',q,r,.24,.26,p,armor)
 # Square hollow engine ring around existing stylised exhaust opening: four flat wall panels.
 bell=point(n+'_thruster_mount',(x(1.32),-.61,1.06),root)
 b(n+' engine block collar',(x(1.32),-.61,1.13),(2.24,2.27,.49),bell,iron,ch=.15)
 b(n+' recessed nozzle floor',(x(1.32),-.61,.77),(1.63,1.61,.16),bell,shadow)
 for j in [-1,1]:
  b('Engine square side wall',(x(1.32)+j*.91,-.61,.48),(.32,2.15,.57),bell,iron,ch=.045)
  b('Engine square end wall',(x(1.32),-.61+j*.91,.48),(1.65,.32,.57),bell,iron,ch=.045)
b('Third aft engine casing',(0,1.78,.58),(1.77,1.79,.85),m=iron,ch=.16)
b('Third aft engine square inset',(0,1.78,.10),(1.30,1.31,.17),m=shadow)
# Demonstration clip on one arm. Leave rest pose clean and do not claim game integration.
for n,axis,angle in [('Starboard_shoulder_yaw',2,17),('Starboard_elbow_pitch',0,19),('Grapple_jaw_01',0,15),('Grapple_jaw_03',0,-18)]:
 o=bpy.data.objects[n]
 for t,h in [(1,0),(25,angle),(49,0)]:
  o.rotation_euler[axis]=math.radians(h);o.keyframe_insert('rotation_euler',index=axis,frame=t)
S.frame_start=1;S.frame_end=49;S.frame_set(1)
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
stats={'boxes':0,'chamfered':0,'triangles':0}
for o in A.objects:
 if o.type!='MESH':continue
 assert len(o.data.vertices)==8 and len(o.data.polygons)==6
 assert all(m.type=='BEVEL' and m.segments==1 for m in o.modifiers)
 assert not any(p.use_smooth for p in o.data.polygons)
 g=o.evaluated_get(dg);me=g.to_mesh();me.calc_loop_triangles();stats['triangles']+=len(me.loop_triangles);g.to_mesh_clear()
 stats['boxes']+=1;stats['chamfered']+=int(bool(o.modifiers))
(D/'shape-check.json').write_text(json.dumps(stats,indent=2)+'\n')
bpy.ops.object.select_all(action='DESELECT')
for o in A.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(D/'Bramble-Rectilinear.glb'),export_format='GLB',use_selection=True,export_apply=True,export_yup=True,export_animations=True,export_animation_mode='SCENE')
def stage(n,d,pos,to):
 o=bpy.data.objects.new(n,d);S.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(to)-o.location).to_track_quat('-Z','Y').to_euler();return o
for n,p,e,w in [('Front broad key',(1,-9,13),4300,10),('Outboard fill',(-9,-6,7),2600,8),('Rear hard rim',(7,9,13),3900,6)]:
 l=bpy.data.lights.new(n,'AREA');l.energy=e;l.size=w;stage(n,l,p,(0,0,3.7))
S.world=bpy.data.worlds.new('Neutral');S.world.use_nodes=True;S.world.node_tree.nodes.get("Background").inputs[1].default_value=.36
S.render.engine='CYCLES';S.cycles.samples=30;S.cycles.use_denoising=False;S.render.resolution_x=1120;S.render.resolution_y=780;S.render.resolution_percentage=100;S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
views=[('hero',(15,-23,4.88),(-.14,-.66,4.15)),('front',(0,-37,4.25),(0,0,4.25)),('side',(38,0,4.25),(0,0,4.25)),('rear',(0,38,4.25),(0,0,4.25))]
C=[]
for n,p,t in views:
 d=bpy.data.cameras.new(n);o=stage(n,d,p,t);d.lens=47
 if n!='hero':d.type='ORTHO';d.ortho_scale=17.3
 C.append((n,o))
S.camera=C[0][1]
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Bramble-Rectilinear.blend'),compress=True)
for n,c in C:
 S.camera=c;S.render.resolution_percentage=92 if n=='hero' else 65;S.render.filepath=str(D/(n+'.png'));bpy.ops.render.render(write_still=True)
