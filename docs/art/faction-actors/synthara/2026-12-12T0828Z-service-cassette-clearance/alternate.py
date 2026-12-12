import bpy as b
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import json
s=b.context.scene
M=b.data.objects
holder=M['Mount_bioreactor']
alt=M['ServiceCassetteRoot'];capsule=M['Sealed teal exchange capsule']
shells=[o for o in s.objects if o.name.startswith('Scalloped upper ceramic carapace')]
assert len(shells)==2
def bv(o,dg):
 e=o.evaluated_get(dg);me=e.to_mesh()
 t=BVHTree.FromPolygons([e.matrix_world@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
 e.to_mesh_clear();return t
s.frame_set(1);b.context.view_layer.update();alt.matrix_world=holder.matrix_world
over=[]; controls=0
for f in range(1,91):
 s.frame_set(f);dg=b.context.evaluated_depsgraph_get();T=bv(capsule,dg)
 for o in shells:
  k=len(T.overlap(bv(o,dg)))
  if k:over.append((f,o.name,k))
s.frame_set(1);alt.location+=Vector((.2,0,.04));b.context.view_layer.update();dg=b.context.evaluated_depsgraph_get();t=bv(capsule,dg);controls=sum(len(t.overlap(bv(o,dg))) for o in shells);assert controls>0
print(json.dumps(dict(checks=180,as_articulated_shell_collisions=over,adverse_side_shift_m=[.2,0,.04],adverse_pair_overlap=controls),indent=2))
