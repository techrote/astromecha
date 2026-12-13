import bpy as b,math,os,json
from mathutils import Vector
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
c=b.data.collections.new('Covenant wrist survey cassette');s.collection.children.link(c)
root=b.data.objects.new('COV_SURVEY_MOUNT_METRIC',None);c.objects.link(root)
def mat(n,v,metal,rough,glow=0):
 m=b.data.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*v,1);m.diffuse_color=(*v,1)
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 p.inputs['Emission Color'].default_value=(*v,1);p.inputs['Emission Strength'].default_value=glow
 return m
frame=mat('Basalt ceramic',(.08,.094,.088),.59,.43);jade=mat('Weathered jade glazes',(.055,.27,.22),.38,.31)
ivory=mat('Cracked ceramic covers',(.59,.57,.43),.43,.45);gold=mat('Amber inspection lamp',(.859,.24,.04),.21,.29,.3)
def box(n,loc,size,material,edge=.001):
 b.ops.mesh.primitive_cube_add(size=1,location=loc);o=b.context.object
 o.name=n;o.scale=size;b.ops.object.transform_apply(location=False,rotation=False,scale=True)
 for col in list(o.users_collection):col.objects.unlink(o)
 c.objects.link(o);o.parent=root;o.data.materials.append(material)
 if edge:
  v=o.modifiers.new('Pressed radius','BEVEL');v.width=edge;v.segments=2
  o.modifiers.new('Facing normals','WEIGHTED_NORMAL')
 return o
box('Recessed ceramic carrier',(0,0,0),(.023,.050,.026),frame,.002)
box('Axial jade cap',(0,.021,0),(.025,.011,.030),jade,.0016)
box('Offset saddle plate',(-.004,.000,.014),(.013,.027,.004),ivory)
box('Thin lateral trim',(.011,-.004,.003),(.004,.034,.016),jade)
for i in range(3):
 box('Sensor indicator '+str(i),(-.007+i*.006,.027,0),(.003,.0018,.005),gold,.00035)
for i in range(3):
 box('Ceramic fastener '+str(i),(-.006,.011-i*.008,-.013),(.004,.005,.003),ivory,.00055)
b.context.view_layer.update()
coords=[o.matrix_world@Vector(w) for o in root.children for w in o.bound_box]
extent=[max(abs(x[i]) for x in coords) for i in range(3)]
assert all(v<=q for v,q in zip(extent,(.014,.030,.018))),extent
b.ops.object.select_all(action='DESELECT')
for o in [root,*root.children]:o.select_set(True)
b.ops.export_scene.gltf(filepath=os.path.abspath('survey-cassette.glb'),export_format='GLB',use_selection=True)
b.ops.import_scene.gltf(filepath=os.path.abspath('actor.glb'))
anchor=b.data.objects['Covenant_Grab_Anchor'];root.parent=anchor;root.location=(0,0,0);root.rotation_euler=(0,0,0)
b.context.view_layer.update();assert (root.matrix_world.translation-anchor.matrix_world.translation).length<1e-7
for o in root.children:assert o.parent==root
j=dict(parts=len(root.children),extent_mm=[v*1000 for v in extent],placement=list(root.matrix_world.translation),exact_anchor_root=True)
open('proof.json','w').write(json.dumps(j,indent=2))
def cam(n,c,v,scale):
 d=b.data.cameras.new(n);d.type='ORTHO';d.ortho_scale=scale;o=b.data.objects.new(n,d);s.collection.objects.link(o);o.location=c+Vector(v);o.rotation_euler=(c-o.location).to_track_quat('-Z','Y').to_euler();return o
center=root.matrix_world.translation.copy()
s.camera=cam('Seated inspection',center,(.4,-.3,.28),.23)
for n,v,e,z in [('Warm key',(-.3,-.15,.5),22,(1,.80,.58)),('Cool return',(.2,.2,.4),18,(.55,.81,1))]:
 d=b.data.lights.new(n,'AREA');d.energy=e;d.color=z;d.size=.23;o=b.data.objects.new(n,d);s.collection.objects.link(o);o.location=center+Vector(v);o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
s.world=b.data.worlds.new('Slate showroom');s.world.color=(.22,.25,.27)
s.render.engine='CYCLES';s.cycles.samples=18;s.cycles.use_denoising=False;s.render.film_transparent=True;s.render.image_settings.color_mode='RGBA';s.render.resolution_x=680;s.render.resolution_y=440;s.render.resolution_percentage=100
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('covenant-survey-wrist.blend'),compress=True)
s.render.filepath=os.path.abspath('mounted.png');b.ops.render.render(write_still=True)
for o in s.objects:
 if o.type=='MESH' and o.parent!=root:o.hide_render=True
s.camera=cam('Coupon view',center,(.2,.3,.17),.093);s.render.filepath=os.path.abspath('inspection.png');b.ops.render.render(write_still=True)
