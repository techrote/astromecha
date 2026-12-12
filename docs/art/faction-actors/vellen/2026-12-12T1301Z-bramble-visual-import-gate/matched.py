import bpy as b
from pathlib import Path
s=b.context.scene;s.frame_set(1);s.render.film_transparent=True;s.render.resolution_percentage=40;s.cycles.samples=16
cams={i:b.data.objects['vellen review-'+i] for i in ('hero','side')}
def shot(state):
 for i,c in cams.items():
  s.camera=c;s.render.filepath=str(Path(i+'-'+state+'.png').resolve());b.ops.render.render(write_still=True)
shot('source')
for i,o in enumerate(list(s.objects)):
 if o.type not in ('CAMERA','LIGHT'):
  o.name=f'ORIG_{i:03d}_'+o.name;o.hide_render=True
b.ops.import_scene.gltf(filepath=str(Path('bramble-review.glb').resolve()))
s.frame_set(1);b.context.view_layer.update()
shot('gltf')
