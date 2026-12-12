import bpy as b,sys
from pathlib import Path
from mathutils import Vector
n=sys.argv[-1];s=b.context.scene;s.frame_set(1)
cameras={'vellen':(-5.8,9,2.95),'asterion':(-6.3,9.2,3.5),'mycelion':(-6.1,9.15,3.45),'synthara':(-6.7,9.1,3.45)}
d=b.data.cameras.new('Review hero matched');o=b.data.objects.new('Review hero matched',d);s.collection.objects.link(o);o.location=cameras[n];o.rotation_euler=(Vector((0,.08,.05))-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=7.5 if n!='asterion' else 8.1;s.camera=o
for o in s.objects:
 if o.type=='LIGHT':o.hide_render=True
for a,powr,pos,size in [('warm face key',780,(-3,5,6),4),('cold side',690,(5,-4,4),5),('belly bounce',235,(0,3,-3),3)]:
 d=b.data.lights.new(a,'AREA');o=b.data.objects.new(a,d);s.collection.objects.link(o);o.location=pos;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler();d.energy=powr;d.shape='DISK';d.size=size
 if a=='warm face key':d.color=(1,.85,.70)
 elif a=='cold side':d.color=(.7,.83,1)
s.render.resolution_x=1280;s.render.resolution_y=960;s.render.resolution_percentage=70
s.cycles.samples=24;s.cycles.use_denoising=False;s.render.film_transparent=True;s.view_settings.view_transform='AgX'
s.render.filepath=str(Path(n+'-matched-before.png').resolve());b.ops.render.render(write_still=True)
