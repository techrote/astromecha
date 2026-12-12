import bpy as b
from pathlib import Path
s=b.context.scene;s.frame_set(1)
C=next(c for c in s.collection.children if c.name.startswith('01 Actor'))
scene=b.data.objects['ActorRoot']
arm=b.data.objects['Mount_L_payload']
tool=b.data.objects['Detach_L_tool']
before={o.name:(o.parent.name if o.parent else None,o.animation_data.action.name if o.animation_data else None) for o in C.objects}
def mk(n,p,loc):
 o=b.data.objects.new(n,None); C.objects.link(o);o.empty_display_size=.08;o.parent=p;o.location=loc
mk('HP_tool_mount',arm,(0,0,0))
mk('HP_tool_muzzle',tool,(0,.72,0))
mk('HP_camera_target',scene,(0,0,.5))
assert all((b.data.objects[n].parent.name if b.data.objects[n].parent else None,b.data.objects[n].animation_data.action.name if b.data.objects[n].animation_data else None)==v for n,v in before.items())
b.context.view_layer.update();b.ops.wm.save_as_mainfile(filepath=str(Path('bramble-markers.blend').resolve()),compress=True)
b.ops.object.select_all(action='DESELECT')
for o in C.objects:o.select_set(True)
b.ops.export_scene.gltf(filepath=str(Path('bramble-markers.glb').resolve()),use_selection=True,export_extras=True,export_format='GLB')
print('PASS '+str(len(before))+' original nodes kept identical parents/actions; 3 markers added')
