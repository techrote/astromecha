import bpy as b, itertools,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
scene=b.context.scene;root=b.data.objects['Detach_dorsal_flower']
petals=sorted((o for o in root.children_recursive if o.name.startswith('Shaped ceramic flower diaphragm')),key=lambda o:o.name)
assert len(petals)==7
fixed=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o not in petals]
def geo(o,dep):
 v=o.evaluated_get(dep);mesh=v.to_mesh();mesh.calc_loop_triangles()
 vs=[v.matrix_world@q.co for q in mesh.vertices];tri=[tuple(t.vertices) for t in mesh.loop_triangles];v.to_mesh_clear()
 return vs,tri
def bounds(v):
 return [(min(z[i] for z in v),max(z[i] for z in v)) for i in range(3)]
def test(a,c):
 return all(x[0]<=y[1] and y[0]<=x[1] for x,y in zip(a,c))
def tree(g):
 return BVHTree.FromPolygons(*g,all_triangles=True)
counts={};sample=[]
for i in range(179):
 f=1+i//2; sub=(i%2)*.5
 scene.frame_set(f,subframe=sub)
 dep=b.context.evaluated_depsgraph_get()
 pg=[geo(o,dep) for o in petals]
 p=[(bounds(g[0]),tree(g)) for g in pg]
 frank=[]
 for o in fixed:
  g=geo(o,dep)
  if not g[0]:continue
  q=bounds(g[0]); relevant=[(j,T) for j,(v,T) in enumerate(p) if test(q,v)]
  if not relevant:continue
  k=tree(g)
  for j,T in relevant:
   key=o.name; v=counts.setdefault(key,dict(checks=0,hits=0,half_hits=0,triangles_max=0))
   v['checks']+=1
   n=len(T.overlap(k))
   if n:
    v['hits']+=1;v['half_hits']+=bool(sub);v['triangles_max']=max(v['triangles_max'],n)
    frank.append([j,key,n])
 sample.append(dict(frame=f+sub,contacts=frank))
summary=dict(fixed=len(fixed),integer=90,half=89,broadphase=counts,samples=sample)
Path('results.json').write_text(json.dumps(summary,indent=2)+'\n')
print({k:v for k,v in counts.items() if v['hits']})
