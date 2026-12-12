import bpy as b
s=b.context.scene;s.frame_set(1);s.camera=b.data.objects['Ring view']
s.render.image_settings.color_mode='RGBA';s.render.film_transparent=True;s.cycles.samples=15;s.cycles.use_denoising=False;s.render.resolution_percentage=55;s.render.filepath='//control.png'
b.ops.render.render(write_still=True)
