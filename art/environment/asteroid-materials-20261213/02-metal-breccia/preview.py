import bpy as b,json
from mathutils import Vector
from pathlib import Path
D=Path(__file__).resolve().parent
b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
f=json.loads((D/'fixture.json').read_text())
pbr=[]
def material(name,albedo):
 m=b.data.materials.new(name);m.use_nodes=True;pbr.append(m);n=m.node_tree.nodes;l=m.node_tree.links.new
 p=n.get('Principled BSDF');p.inputs['Metallic'].default_value=0
 def img(nm,data=False):
  t=n.new('ShaderNodeTexImage');t.image=b.data.images.load(str(D/nm),check_existing=True);t.extension='REPEAT'
  if data:t.image.colorspace_settings.name='Non-Color'
  t.image.pack();return t
 uv=n.new('ShaderNodeTexCoord')
 a=img(albedo);l(a.outputs[0],p.inputs['Base Color'])
 rms=img('breccia-orm.png',True);sep=n.new('ShaderNodeSeparateColor');l(rms.outputs[0],sep.inputs[0]);l(sep.outputs['Green'],p.inputs['Roughness']);l(sep.outputs['Blue'],p.inputs['Metallic'])
 macro=img('breccia-normal-gl.png',True)
 micro=img('breccia-micro-normal-gl.png',True)
 uf=n.new('ShaderNodeVectorMath');uf.operation='SCALE';uf.inputs['Scale'].default_value=3.0
 l(uv.outputs['UV'],uf.inputs[0]);l(uf.outputs['Vector'],micro.inputs['Vector'])
 u=n.new('ShaderNodeVectorMath');u.operation='SUBTRACT';u.inputs[1].default_value=(.5,.5,.5);l(micro.outputs[0],u.inputs[0])
 v=n.new('ShaderNodeVectorMath');v.operation='SCALE';v.name='Micro strength';v.inputs['Scale'].default_value=0.
 l(u.outputs['Vector'],v.inputs[0])
 a=n.new('ShaderNodeVectorMath');a.operation='ADD';l(macro.outputs[0],a.inputs[0]);l(v.outputs['Vector'],a.inputs[1])
 normal=n.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=1.0
 l(a.outputs['Vector'],normal.inputs['Color']);l(normal.outputs[0],p.inputs['Normal'])
 return m
ext=material('Breccia exterior','breccia-base.png');cut=material('Breccia fracture','breccia-fracture-base.png')
for key,x in [('uncut',-1.26),('split',1.27)]:
 r=f[key];m=b.data.meshes.new(key);m.from_pydata(r['points'],[],r['faces']);m.update()
 assert not m.validate()
 rock=b.data.objects.new('Breccia fixture | '+key,m);S.collection.objects.link(rock);rock.location.x=x
 m.materials.append(ext);m.materials.append(cut);u=m.uv_layers.new(name='FaceProjection')
 for p in m.polygons:
  if p.index in r.get('cap_faces',[]):p.material_index=1
  k=max(range(3),key=lambda k:abs(p.normal[k]));axes=[j for j in range(3) if j!=k]
  for i in p.loop_indices:
   pos=m.vertices[m.loops[i].vertex_index].co
   u.data[i].uv=(pos[axes[0]]/1.5,pos[axes[1]]/1.5)
def new(n,d,position,target):
 o=b.data.objects.new(n,d);S.collection.objects.link(o);o.location=position;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
cam=new('Material check camera',b.data.cameras.new('Material check camera'),(0,-7.6,3.3),(0,0,.14));cam.data.type='ORTHO';cam.data.ortho_scale=5.35;S.camera=cam
l=b.data.lights.new('Moving key','AREA');l.energy=680;l.size=1.35
light=new('Moving key',l,(-3.6,-4.2,3.8),(0,0,0))
ll=b.data.lights.new('Soft reference fill','AREA');ll.energy=47;ll.size=5
new('Soft reference fill',ll,(0,-4,1.5),(0,0,0))
S.world=b.data.worlds.new('Charcoal studio');S.world.use_nodes=True
S.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.03,.037,.047,1);S.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.35
S.render.engine='CYCLES';S.cycles.samples=22;S.cycles.use_denoising=False;S.render.film_transparent=True;S.render.image_settings.color_mode='RGBA'
S.render.resolution_x=1080;S.render.resolution_y=505;S.render.resolution_percentage=100
b.ops.wm.save_as_mainfile(filepath=str(D/'Breccia-PBR-Fixture.blend'),compress=True)
def draw(n,loc,micro):
 light.location=loc;light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()
 for m in pbr:m.node_tree.nodes['Micro strength'].inputs['Scale'].default_value=micro
 S.render.filepath=str(D/(n+'.png'));b.ops.render.render(write_still=True)
draw('key-left',(-3.6,-4.2,3.8),0)
draw('key-right',(3.6,-4.2,3.8),0)
draw('optional-micro',(-3.6,-4.2,3.8),.31)

