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

from mathutils import Vector
import hashlib
data=Path('donor.blend').read_bytes()
assert hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()=='52e699e73c6b914237a1579a9aeaa673766b60aa'
records=[]
for f in [1,45,90]:
 scene.frame_set(f);dep=b.context.evaluated_depsgraph_get()
 solids={o:geo(o,dep) for o in scene.objects if o.type=='MESH' and not o.hide_render}
 stat={o:(bounds(g[0]),tree(g)) for o,g in solids.items() if g[0]}
 for p in petals:
  pair=[o for o in p.parent.children if o in stat and (o==p or 'conductor' in o.name.lower())]
  assert len(pair)==2
  rad=p.parent.matrix_world.translation-root.matrix_world.translation;rad.z=0
  if rad.length<.0001:rad=sum(solids[p][0],Vector())/len(solids[p][0])-root.matrix_world.translation;rad.z=0
  rad.normalize()
  for label,dir in [('radial',rad),('lift',Vector((0,0,1))),('diagonal',(rad+Vector((0,0,1))).normalized())]:
   hit={};samples=61
   for j in range(samples):
    delta=dir*(j*.005)
    for m in pair:
     V,F=solids[m];V=[a+delta for a in V];bd=bounds(V)
     candidates=[(o,k) for o,(bb,k) in stat.items() if o not in pair and test(bd,bb)]
     if not candidates:continue
     T=tree((V,F))
     for o,k in candidates:
      if T.overlap(k):hit.setdefault(o.name,set()).add(j)
   observed={}
   for name,s in sorted(hit.items()):
    observed[name]={'count':len(s),'first_mm':min(s)*5,'last_mm':max(s)*5}
   records.append(dict(frame=f,petal=p.name,direction=label,contacts=observed))
summ=dict(rows=len(records),poses=[1,45,90],axis_units_m=True,offset_mm=[0,300,5],trials=records)
Path('release.json').write_text(json.dumps(summ,indent=2)+'\n')
for label in ['radial','lift','diagonal']:
 rr=[r for r in records if r['direction']==label]
 print('RESULT',label,len(rr),sum(any(v['last_mm']==300 for v in r['contacts'].values()) for r in rr),sorted(set(k for r in rr for k in r['contacts'])))

