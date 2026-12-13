import bpy as b
from mathutils import Vector
from pathlib import Path
s=b.context.scene;s.frame_set(1)
r=b.data.objects['Front pale marbled rim rail']
k=b.data.objects['Service_Keeper_RingArc01']
k.location=k['rest_loc_local_xyz'];b.context.view_layer.update()
s.camera=b.data.objects['Ring view'];s.cycles.samples=14;s.cycles.use_denoising=False;s.render.resolution_percentage=48;s.render.film_transparent=True;s.render.image_settings.color_mode='RGBA'
for n in ['seated','parked']:
    if n=='parked':
        m=r.matrix_world.copy();m.translation+=Vector((0,-.09,0));r.matrix_world=m;b.context.view_layer.update()
    s.render.filepath=str(Path(n+'.png').absolute());b.ops.render.render(write_still=True)
