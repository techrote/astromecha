import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
s=bpy.context.scene
objects=bpy.data.objects
assert s.unit_settings.scale_length==1 and len(bpy.data.collections['01 MYR-9 Hiveframe'].objects)==179
names=('Scalloped upper ceramic carapace','Scalloped upper ceramic carapace.001','Sealed amethyst growth pressure capsule')
nodes=[objects[n] for n in names]
def bvh(o):
 return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons],all_triangles=False)
print('Frame,pairs between outer surfaces [left-right, left-capsule, right-capsule]')
stats=[]
for f in range(1,91,4):
 s.frame_set(f);bpy.context.view_layer.update()
 a,b,c=[bvh(o) for o in nodes]
 stats.append((f,len(a.overlap(b)),len(a.overlap(c)),len(b.overlap(c))))
for row in stats:print(*row,sep=',')
assert not any(sum(v[1:]) for v in stats)
print('PASS: reopened source; un-bevelled surfaces in the two petals and main cassette do not cross at 23 sampled frames.')
