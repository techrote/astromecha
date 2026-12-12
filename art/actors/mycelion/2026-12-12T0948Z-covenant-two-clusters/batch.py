import bpy as b,hashlib,json
from pathlib import Path
s=b.context.scene;s.frame_set(1);J=b.data.objects['ClusterTrim_02']
coll=J.users_collection[0]
nodes=[o for o in J.children if o.type=='MESH' and o.name.startswith('Load-linked carbon nodule')]
assert len(nodes)>2 and all(o.parent==J and len(o.modifiers)==0 and not o.animation_data and o.data.users==1 for o in nodes)
assert len({o.data.materials[0].name for o in nodes})==1
s.render.resolution_percentage=90;s.cycles.samples=22;s.cycles.use_denoising=False
s.camera=b.data.objects['Covenant oblique']
def render(name,f):
 s.frame_set(f);s.render.filepath=str(Path(name+'.png').resolve());b.ops.render.render(write_still=True)
def geom(seq):
 dg=b.context.evaluated_depsgraph_get()
 coords=[]; faces=0
 for o in seq:
  e=o.evaluated_get(dg);m=e.to_mesh()
  coords+= [tuple(e.matrix_world@v.co) for v in m.vertices]
  faces+=len(m.polygons)
  e.to_mesh_clear()
 return sorted(coords),faces
g0={}
for f in (1,31):
 s.frame_set(f);g0[f]=geom(nodes);render('original-'+str(f),f)
s.frame_set(1);b.ops.object.select_all(action='DESELECT')
for o in nodes:o.select_set(True)
o=nodes[0];b.context.view_layer.objects.active=o
b.ops.object.join()
o=b.context.object;o.name='Cluster02 static carbon nodule batch'
assert o.parent==J and len(o.data.materials)==1
res={}
for f in (1,31):
 s.frame_set(f);g1,fc=geom([o]);prior,c=g0[f];assert fc==c and len(g1)==len(prior);b.context.view_layer.update()
 # float local baking can move final world translation by a few ulps
 import math
 err=max(math.dist(a,b) for a,b in zip(prior,g1))
 assert err<1e-4,err
 res[str(f)]={'pre_post_vertices':len(g1),'preserved_faces':fc,'max_position_delta_m':err}
 render('batch-'+str(f),f)
s.frame_set(1);Path('mesh-test.json').write_text(json.dumps(dict(rest_and_active=res,joined_nodules=len(nodes),only_carrier=J.name,new_mesh_count=sum(ob.type=='MESH' for ob in coll.objects)),indent=2)+'\n')
b.ops.wm.save_as_mainfile(filepath=str(Path('covenant-two-clusters.blend').resolve()),compress=True)
b.ops.object.select_all(action='DESELECT')
for ob in coll.objects:ob.select_set(True)
b.ops.export_scene.gltf(filepath=str(Path('covenant-two-clusters.glb').resolve()),use_selection=True,export_extras=True,export_format='GLB')
