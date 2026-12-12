import bpy as b, itertools,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
scene=b.context.scene
root=b.data.objects['Detach_dorsal_flower']
petals=sorted((o for o in root.children_recursive if o.name.startswith('Shaped ceramic flower diaphragm')),key=lambda o:o.name)
others=[b.data.objects[n] for n in ('Flower mechanical hub','Raised articulating dish mast','Dorsal flower base')]
assert len(petals)==7 and len(others)==3
ticks=list(range(1,91))
records=[]
def tree(o,dep):
 v=o.evaluated_get(dep)
 vertices=[v.matrix_world@q.co for q in v.data.vertices]
 return BVHTree.FromPolygons(vertices,[tuple(p.vertices) for p in v.data.polygons])
for frame in ticks:
 scene.frame_set(frame)
 dep=b.context.evaluated_depsgraph_get()
 p=[tree(o,dep) for o in petals]
 a=[tree(o,dep) for o in others]
 pp=[(i,j,len(p[i].overlap(p[j]))) for i,j in itertools.combinations(range(7),2)]
 po=[(i,j,len(p[i].overlap(a[j]))) for i in range(7) for j in range(3)]
 records.append({"frame":frame,"petal_pairs":[v for v in pp if v[2]],"mounted_pairs":[v for v in po if v[2]],
 "pivot_0_quaternion":list(petals[0].parent.matrix_world.to_quaternion())})
a={'petals':[o.name for o in petals],'mounted_checks':[o.name for o in others],'frame_count':len(ticks),
   'petal_pair_checks':len(ticks)*21,'mount_pair_checks':len(ticks)*21,
   'frames_with_petal_intersections':[r['frame'] for r in records if r['petal_pairs']],
   'frames_with_mount_intersections':[r['frame'] for r in records if r['mounted_pairs']],
   'samples':records}
assert max(sum((q-z)**2 for q,z in zip(r['pivot_0_quaternion'],records[0]['pivot_0_quaternion'])) for r in records)>1e-4
Path('flower-sweep.json').write_text(json.dumps(a,indent=2)+'\n')
print({k:v for k,v in a.items() if k!='samples'})

