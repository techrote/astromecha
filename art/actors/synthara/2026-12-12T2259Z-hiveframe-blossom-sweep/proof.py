import bpy as b
from pathlib import Path
from mathutils import Vector
s=b.context.scene
f=b.data.objects['Detach_dorsal_flower']
data=b.data.cameras.new('Witness');cam=b.data.objects.new('Witness',data);s.collection.objects.link(cam)
s.camera=cam
data.type='ORTHO';data.ortho_scale=1.73
s.render.resolution_x=400;s.render.resolution_y=300;s.render.resolution_percentage=100
s.cycles.samples=12;s.cycles.use_denoising=False
for frame in (1,29,54,89):
 s.frame_set(frame)
 t=f.matrix_world.translation+Vector((0,0,.20))
 cam.location=t+Vector((1.2,-2.2,3.9))
 cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=str(Path('frame-%s.png'%frame).resolve())
 b.ops.render.render(write_still=True)
