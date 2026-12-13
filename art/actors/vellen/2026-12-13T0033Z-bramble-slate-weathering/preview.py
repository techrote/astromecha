import bpy as b,os
from mathutils import Vector
from pathlib import Path
for f,label in [('donor.glb','control'),('bramble-one-panel.glb','weathered')]:
 b.ops.wm.read_factory_settings(use_empty=True);b.ops.import_scene.gltf(filepath=str(Path(f).absolute()))
 sc=b.context.scene;ob=b.data.objects['Bolt-on deep slate side armour']
 assert len(b.data.actions)>0
 for p in sc.objects:
  if p.type=='MESH' and p!=ob:p.hide_render=True
 box=[ob.matrix_world@Vector(c) for c in ob.bound_box];c=sum(box,Vector())/8
 cam=b.data.cameras.new('Coupon camera');cam.type='ORTHO';cam.ortho_scale=2.2
 o=b.data.objects.new('Coupon camera',cam);sc.collection.objects.link(o);o.location=c+Vector((-4,-2.3,1.8));o.rotation_euler=(c-o.location).to_track_quat('-Z','Y').to_euler();sc.camera=o
 l=b.data.lights.new('Grazing warm strip','AREA');l.shape='RECTANGLE';l.size=1.7;l.size_y=.3;l.energy=290;l.color=(1,.83,.68)
 o=b.data.objects.new('Grazing warm strip',l);sc.collection.objects.link(o);o.location=c+Vector((-1.25,-1.1,2.3));o.rotation_euler=(c-o.location).to_track_quat('-Z','Y').to_euler()
 sc.world=b.data.worlds.new('Neutral studio');sc.world.color=(.24,.24,.24)
 sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=False;sc.cycles.seed=62
 sc.render.resolution_x=560;sc.render.resolution_y=400;sc.render.resolution_percentage=100
 sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA'
 sc.render.filepath=os.path.abspath(label+'.png');b.ops.render.render(write_still=True)
 if label=='weathered':
  for p in sc.objects:
   if p.type=='MESH':p.hide_render=False
  b.ops.file.pack_all();b.ops.wm.save_as_mainfile(filepath=os.path.abspath('bramble-panel-study.blend'),compress=True)
