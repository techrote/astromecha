import bpy as b,json
from pathlib import Path
from mathutils import Vector
s=b.context.scene;M=b.data.objects
s.frame_set(45);b.context.view_layer.update()
flower=M['Detach_dorsal_flower'];fixed=M['Mount_bioreactor'];sp=M['ServiceCassetteRoot'];stock=M['Detach_growth_cassette']
base=fixed.matrix_world.translation.copy()
# Pose-only inspection fixture, not a replacement for the rig. Preserve reference pose by freezing each current local transform.
animated=[o for o in s.objects if o.animation_data and o.animation_data.action]
poses={o.name:o.matrix_basis.copy() for o in animated}
for o in animated:
 o.animation_data_clear(); o.matrix_basis=poses[o.name]
b.context.view_layer.update()
for o in [stock,*stock.children_recursive]:o.hide_render=True;o.hide_set(True)
sp.users_collection[0].hide_render=False
w=flower.matrix_world.copy()
flower.parent=None;flower.matrix_world=w;b.context.view_layer.update()
err=(w.translation-flower.matrix_world.translation).length
assert err<1e-6
flower.location+=Vector((0,-.60,1.20))
b.context.view_layer.update()
fpark=flower.matrix_world.copy()
b.context.view_layer.update()
for f,off in [(1,(0,0,0)),(20,(0,-.32,.39)),(56,(0,-.32,1.65)),(80,(0,-.32,1.65)),(115,(0,-.32,.39)),(134,(0,0,0))]:
 sp.location=base+Vector(off);sp.keyframe_insert('location',frame=f)
sp.animation_data.action.name='cassette_service_flower_already_parked'
for fc in sp.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_start=1;s.frame_end=134
seen={}
for f in (1,20,56,80,115,134):
 s.frame_set(f);b.context.view_layer.update();assert max(abs(z-w) for a,c in zip(flower.matrix_world,fpark) for z,w in zip(a,c))<1e-6
 seen[str(f)]=list(sp.matrix_world.translation-base)
assert (Vector(seen['56'])-Vector((0,-.32,1.65))).length<1e-6 and Vector(seen['134']).length<1e-6
s.frame_set(56);s.camera=M['Bell and exposed lattice'];s.camera.data.ortho_scale=9.9
b.ops.wm.save_as_mainfile(filepath=str(Path('hiveframe-service-fixture.blend').resolve()),compress=True)
s.render.resolution_percentage=77;s.cycles.samples=28;s.cycles.use_denoising=False;s.render.film_transparent=True
s.render.filepath=str(Path('hiveframe-service-park.png').resolve());b.ops.render.render(write_still=True)
Path('service.json').write_text(json.dumps({'frozen_source_tracks':len(animated),'flower_release_pose_error_m':err,'cassette_offset_by_frame_m':seen,'flower_park_offset_m':[0,-.6,1.2]},indent=2)+'\n')
