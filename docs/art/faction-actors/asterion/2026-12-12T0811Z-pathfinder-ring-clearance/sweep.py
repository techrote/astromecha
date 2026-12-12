import bpy as b,itertools,json
from mathutils.bvhtree import BVHTree
s=b.context.scene
sectors=[o for o in s.objects if o.name.startswith('Closed ivory ring segment')]
bells=[o for o in s.objects if o.name.startswith('Ochre bell shell with open throat')]
assert len(sectors)==4 and len(bells)==2
def tree(o,dg):
 e=o.evaluated_get(dg);m=e.to_mesh()
 T=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[tuple(p.vertices) for p in m.polygons])
 e.to_mesh_clear();return T
mx={};first={};last={}
for f in range(1,74):
 s.frame_set(f);dg=b.context.evaluated_depsgraph_get()
 ts={o.name:tree(o,dg) for o in sectors+bells}
 for l,r in list(itertools.combinations(sectors,2))+list(itertools.product(sectors,bells)):
  pair=l.name+' / '+r.name
  count=len(ts[l.name].overlap(ts[r.name]))
  mx[pair]=max(mx.get(pair,0),count)
  if count:first.setdefault(pair,f);last[pair]=f
# Negative control: deliberately overlap a 3mm-translated copy of one sector.
s.frame_set(37);dg=b.context.evaluated_depsgraph_get()
from mathutils import Matrix,Vector
def localmesh(o):
 e=o.evaluated_get(dg);m=e.to_mesh()
 pts=[e.matrix_world@v.co for v in m.vertices];p=[tuple(f.vertices) for f in m.polygons];e.to_mesh_clear()
 return pts,p
P,F=localmesh(sectors[0])
Fa=BVHTree.FromPolygons(P,F);Fb=BVHTree.FromPolygons([v+Vector((.003,0,0)) for v in P],F)
ctrl=len(Fa.overlap(Fb));assert ctrl>0
print(json.dumps(dict(sampled_frames=73,maximum_face_pairs=mx,first_overlap=first,last_overlap=last,adverse_same_shell_offset_3mm=ctrl),indent=2))
