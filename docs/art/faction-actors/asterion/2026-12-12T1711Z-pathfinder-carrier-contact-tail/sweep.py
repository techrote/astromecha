import bpy as b, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene;s.frame_set(1);o=b.data.objects;k=o['Service_Keeper_RingArc01'];a=o['Detach_RingArc_01']
k.location=k['release_loc_local_xyz'];b.context.view_layer.update()
mov=[m for m in a.children_recursive if m.type=='MESH' and not m.hide_render]
fixed=[m for m in s.objects if m.type=='MESH' and not m.hide_render and m not in mov]
D=Vector((math.sqrt(.5),0,math.sqrt(.5)))
dg=b.context.evaluated_depsgraph_get()
def geo(m):
 e=m.evaluated_get(dg); q=e.to_mesh(); q.calc_loop_triangles()
 v=[e.matrix_world@p.co for p in q.vertices];t=[tuple(x.vertices) for x in q.loop_triangles];e.to_mesh_clear()
 return v,t
def tree(g,offset=0.):
 v,t=g
 return BVHTree.FromPolygons([p+D*offset for p in v],t,all_triangles=True)
F=[(m.name,tree(geo(m))) for m in fixed]
A=[(m.name,geo(m)) for m in mov]
rows=[]; limits={}
for i in range(0,241):
 mm=i*.25; pairs={}
 for an,g in A:
  x=tree(g,mm*.001)
  for fn,y in F:
   p=x.overlap(y)
   if p:
    pairs[an+' > '+fn]=len(p)
    limits[an+' > '+fn]=mm
 rows.append({'mm':mm,'pairs':pairs})
first=next(r['mm'] for r in rows if not r['pairs'])
stable=next(r['mm'] for i,r in enumerate(rows) if all(not z['pairs'] for z in rows[i:]))
print(json.dumps({'moving':len(A),'fixed':len(F),'first_sampled_empty_mm':first,'persistent_empty_after_mm':stable,'latest':limits,'at_42':rows[168]}))
Path('sweep.json').write_text(json.dumps({'summary':{'moving':len(A),'fixed':len(F),'first_sampled_empty_mm':first,'persistent_empty_after_mm':stable,'latest':limits},'rows':rows},separators=(',',':'))+'\n')
