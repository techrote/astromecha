import bpy as b
from pathlib import Path
d=Path.cwd()
s=b.context.scene; s.frame_set(1)
root=b.data.objects['ActorRoot']
src=list(root.children_recursive)
s.render.resolution_x=640;s.render.resolution_y=480;s.render.resolution_percentage=100
s.render.image_settings.color_mode='RGBA'
s.render.film_transparent=True
s.cycles.samples=12
s.cycles.use_denoising=False
s.render.threads_mode='FIXED';s.render.threads=4
b.context.view_layer.update()
def render(prefix):
 for v in ('hero','front','side'):
  s.camera=b.data.objects['vellen review-'+v]
  s.render.filepath=str(d/(prefix+'-'+v+'.png'))
  b.ops.render.render(write_still=True)
render('source')
for o in src: o.hide_render=True
for file,prefix in [('bramble-review.glb','export'),('bramble-palette-preview.glb','palette')]:
 before=set(b.data.objects)
 b.ops.import_scene.gltf(filepath=str(d/file))
 new=set(b.data.objects)-before
 for o in new:o.animation_data_clear()
 b.context.view_layer.update()
 print('Imported visible meshes',prefix,sum(o.type=='MESH' for o in new))
 render(prefix)
 for o in new:b.data.objects.remove(o,do_unlink=True)
