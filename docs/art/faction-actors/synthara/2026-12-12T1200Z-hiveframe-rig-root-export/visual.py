import bpy,json,pathlib
p=pathlib.Path.cwd()
s=bpy.context.scene
scopes=json.loads((p/'manifest.json').read_text())
scope=set(scopes['owned_meshes'])
s.frame_set(1)
s.render.film_transparent=True;s.render.resolution_percentage=50
s.render.image_settings.color_mode="RGBA";s.cycles.samples=16
s.render.threads_mode='FIXED';s.render.threads=4
cams={x:bpy.data.objects['synthara review-'+x] for x in ('front','side')}
for label,cam in cams.items():
 s.camera=cam;s.render.filepath=str(p/(label+'-source.png'));bpy.ops.render.render(write_still=True)
orig=list(s.objects);names={o.name:o for o in orig}
for i,o in enumerate(orig):
 if o.type not in ('CAMERA','LIGHT'):
  o.name='Source%04d_'%i+o.name
  o.hide_render=True
bpy.ops.import_scene.gltf(filepath=str(p/'hiveframe-root-review.glb'))
s.frame_set(1);bpy.context.view_layer.update()
imported={name:bpy.data.objects.get(name) for name in scope}
assert all(o and o.type=='MESH' for o in imported.values())
for label,cam in cams.items():
 s.camera=cam;s.render.filepath=str(p/(label+'-import.png'));bpy.ops.render.render(write_still=True)
