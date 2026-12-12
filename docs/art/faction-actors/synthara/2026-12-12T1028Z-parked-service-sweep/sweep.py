import bpy as b, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene; root=b.data.objects['ServiceCassetteRoot']; obs=[o for o in s.objects if o.type=='MESH' and not o.hide_render and o.visible_get() and o not in root.children_recursive]
mov=[o for o in root.children_recursive if o.type=='MESH' and not o.hide_render and o.visible_get()]
flower=set(b.data.objects['Detach_dorsal_flower'].children_recursive)
s.frame_set(1);b.context.view_layer.update()
D=b.context.evaluated_depsgraph_get()
def shape(o):
 e=o.evaluated_get(D);me=e.to_mesh()
 pts=[e.matrix_world@v.co for v in me.vertices]; p=[tuple(f.vertices) for f in me.polygons]
 e.to_mesh_clear(); return o.name,pts,p
def tree(p,f,shift=None):return BVHTree.FromPolygons(p if shift is None else [v+shift for v in p],f)
def bb(p):return [min(v[d] for v in p) for d in range(3)],[max(v[d] for v in p) for d in range(3)]
def filt(a,c,d):return all(a[0][i]+d[i]<=c[1][i] and c[0][i]<=a[1][i]+d[i] for i in range(3))
M=[(n,p,f,bb(p)) for n,p,f in map(shape,mov)]
F=[(n,bb(p),tree(p,f)) for n,p,f in map(shape,obs)]
start=root.matrix_world.translation.copy()
def hits(shift):
 hits=[]
 for n,p,f,box in M:
  candidates=[(k,t) for k,c,t in F if filt(box,c,shift)]
  if candidates:
   v=tree(p,f,shift)
   hits.extend([n,k] for k,t in candidates if v.overlap(t))
 return hits
orig={o.name:o.matrix_world.copy() for o in obs}
records={}
for i in range(267):
 f=1+i*.5
 s.frame_set(int(f),subframe=f%1);b.context.view_layer.update()
 assert all(orig[o.name]==o.matrix_world for o in obs)
 d=root.matrix_world.translation-start
 case=hits(d)
 if case:records[f]=case
neg=hits(Vector((0,.32,0)))
assert neg, 'upside control failed'
flower_names={o.name for o in flower}
assert not any(b in flower_names for pairs in records.values() for a,b in pairs)
intervals=[]
for f in sorted(records):
 if not intervals or f>intervals[-1][-1]+.5:intervals.append([f,f])
 else:intervals[-1][1]=f
a={'visible_moving':len(M),'visible_obstacles':len(F),'parked_flower_obstacle_meshes':sum(o in flower for o in obs),'frames':267,'initial':records.get(1,[]),'negative_plus_y_offset':neg,'contact_ranges':intervals,'contacts':records}
Path('sweep.json').write_text(json.dumps(a,indent=2)+'\n')
print(len(records),len(neg),len(M),len(F))
