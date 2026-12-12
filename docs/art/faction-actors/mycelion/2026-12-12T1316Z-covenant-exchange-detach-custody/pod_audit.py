import bpy as b,bmesh,json
from pathlib import Path
s=b.context.scene;pod=b.data.objects['Detach_ExchangePod']; r=b.data.objects['ActorRoot'];s.frame_set(29);b.context.view_layer.update()
P=[o for o in pod.children_recursive if o.type=='MESH' and not o.hide_render];A={o.name for o in r.children_recursive if o.type=='MESH' and not o.hide_render}
R={};pure=[o for o in P if o.name.startswith(('Asymmetric closed salvage rail jacket','Offset service-cell recess','Recessed rail pin light','Outer load spine ferrule'))]
for o in P:
 bm=bmesh.new();bm.from_mesh(o.data);R[o.name]={'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'faces':len(bm.faces),'parent':o.parent.name};bm.free()
before={o.name:o.matrix_world.copy() for o in P}
st=pod.matrix_world.copy();pod.parent=None;pod.matrix_world=st;b.context.view_layer.update()
maxerr=max(abs(x-y) for o in P for u,v in zip(before[o.name],o.matrix_world) for x,y in zip(u,v));assert maxerr<1e-5
remaining={o.name for o in r.children_recursive if o.type=='MESH' and not o.hide_render}
assert A==remaining|set(before) and not (remaining&set(before))
out={'pose':29,'mesh_detached':len(P),'remaining_meshes':len(remaining),'maximum_matrix_error':float(maxerr),'new_mesh_count':len(pure),'bad_new_meshes':[o.name for o in pure if R[o.name]['nonmanifold_edges']],'all_nonmanifold':[n for n,x in R.items() if x['nonmanifold_edges']],'records':R}
Path('pod-audit.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items() if k!='records'})
