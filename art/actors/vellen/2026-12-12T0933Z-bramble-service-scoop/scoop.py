import bpy as b,json
from pathlib import Path
from mathutils import Vector,Matrix
s=b.context.scene;s.frame_set(1)
M=b.data.objects
mount=M['Mount_L_payload'];drill=M['Detach_L_tool'];root=M['Scoop_spare_root']
src_coll=root.users_collection[0];src_coll.hide_render=False;src_coll.hide_viewport=False
s.view_layers[0].layer_collection.children[src_coll.name].exclude=False
kids=[o for o in root.children_recursive if o.type=='MESH'];assert len(kids)==4
def mm(o):
 return [o.matrix_world@v.co for v in o.data.vertices]
b.context.view_layer.update()
pts=[v for o in kids if o.name.startswith('Scoop tooth') for v in mm(o)]
maxy=max(v.y for v in pts);scoop_tip=Vector((sum(v.x for v in pts if v.y>maxy-.035)/sum(1 for v in pts if v.y>maxy-.035),maxy,sum(v.z for v in pts if v.y>maxy-.035)/sum(1 for v in pts if v.y>maxy-.035)))
def empty(name,p):
 o=M.new(name,None);src_coll.objects.link(o);o.parent=root;o.location=p;o.empty_display_size=.075;return o
tip=empty('HP_scoop_contact',scoop_tip);plug=empty('HP_scoop_coupler',(0,0,0))
# Export only replacement cassette, with non-drill sockets.
b.ops.object.select_all(action='DESELECT')
for o in [root,*root.children_recursive]:o.select_set(True)
b.context.view_layer.objects.active=root
b.ops.export_scene.gltf(filepath=str(Path('scoop-service.glb').resolve()),export_format='GLB',use_selection=True,export_animations=False)
root.parent=mount;root.matrix_parent_inverse=Matrix.Identity(4);root.matrix_basis=Matrix.Identity(4)
# Store an editable fitting fixture with original drill visible only as a separated physical prop.
before=drill.matrix_world.copy();drill.parent=None;drill.matrix_world=before
assert (drill.matrix_world.translation-before.translation).length<1e-6
drill.location+=Vector((-1.12,-.16,.19))
b.context.view_layer.update()
assert (root.matrix_world.translation-mount.matrix_world.translation).length<1e-6
assert not any(o.name=='HP_tool_muzzle' for o in mount.children_recursive)
assert (plug.matrix_world.translation-mount.matrix_world.translation).length<1e-6
for name in ('HP_tool_muzzle','HP_tool_mount','HP_camera_target'):
 assert name in M
s.camera=M['Hero'];s.camera.data.ortho_scale=8.3
b.ops.wm.save_as_mainfile(filepath=str(Path('bramble-service-fit.blend').resolve()),compress=True)
s.render.resolution_percentage=75;s.cycles.samples=20;s.cycles.use_denoising=False;s.render.film_transparent=True;s.render.filepath=str(Path('fitted-scoop.png').resolve());b.ops.render.render(write_still=True)
print(json.dumps({'scope':'editable fitting fixture and independent spare export, not the primary actor','tip_local':list(scoop_tip),'coupler_error':(plug.matrix_world.translation-mount.matrix_world.translation).length,'drill_marker_under_separated_drill':M['HP_tool_muzzle'].parent==drill,'mounted_meshes':len(kids)},indent=2))
