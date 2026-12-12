import bpy as b,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene; M=b.data.objects;s.frame_set(1)
pivot=M['Service_Keeper_RingArc01'];pivot.location=pivot['release_loc_local_xyz'];b.context.view_layer.update()
arc=M['Detach_RingArc_01']; movable=[o for o in arc.children_recursive if o.type=='MESH' and not o.hide_render]
fixed=[o for o in s.objects if o.type=='MESH' and o not in movable and not o.hide_render]
dg=b.context.evaluated_depsgraph_get()
def cache(o):
 e=o.evaluated_get(dg);m=e.to_mesh();a=[e.matrix_world@v.co for v in m.vertices];p=[tuple(f.vertices) for f in m.polygons];e.to_mesh_clear();return a,p
def bv(m,v=Vector()):
 a,p=m;return BVHTree.FromPolygons([q+v for q in a],p)
P=[cache(o) for o in movable];F=[(o.name,bv(cache(o))) for o in fixed]
def test(v):
 hit=set()
 for m in P:
  A=bv(m,v)
  for n,B in F:
   if A.overlap(B): hit.add(n)
 return hit


from mathutils import Matrix
origin=arc.matrix_world.translation
D=Vector((math.sqrt(.5),0,math.sqrt(.5)))
def probe(theta,axis,t):
 R=Matrix.Rotation(math.radians(theta),3,axis)
 results=set()
 for verts,polys in P:
  A=BVHTree.FromPolygons([origin+R@(q-origin)+t for q in verts],polys)
  for n,B in F:
   if A.overlap(B):results.add(n)
 return results
runs=[]
for axis in ('X','Y','Z'):
 for deg in [-6,-3,-1,1,3,6]:
  prep=[probe(deg*i/6,axis,Vector()) for i in range(7)]
  hits={}
  for i in range(111):
   for n in probe(deg,axis,D*i*.001):hits[n]=i
  runs.append(dict(axis=axis,deg=deg,prep_overlap_count=sum(map(bool,prep)),prep_obstacles=sorted(set().union(*prep)),last_hit_mm=hits))
Path('rotate.json').write_text(json.dumps(dict(pivot_world_m=list(origin),moving=len(P),fixed=len(F),runs=runs),indent=2)+'\n')
