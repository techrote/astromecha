import bpy as b,json,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
s=b.context.scene
pod=b.data.objects['Detach_ExchangePod']
moving=[o for o in pod.children_recursive if o.type=='MESH' and not o.hide_render]
allfixed=[o for o in b.data.objects['ActorRoot'].children_recursive if o.type=='MESH' and o not in moving and not o.hide_render]
def tree(o):
 d=b.context.evaluated_depsgraph_get();e=o.evaluated_get(d);m=e.to_mesh();r=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[tuple(f.vertices) for f in m.polygons]);e.to_mesh_clear();return r
out={}
for i in (1,15,37,58,72):
 s.frame_set(i);b.context.view_layer.update()
 fixed=[(o.name,tree(o)) for o in allfixed]
 out[i]=sorted([o.name,n] for o in moving for q in [tree(o)] for n,r in fixed if q.overlap(r))
Path(sys.argv[-1]).write_text(json.dumps(out,indent=2)+'\n')
