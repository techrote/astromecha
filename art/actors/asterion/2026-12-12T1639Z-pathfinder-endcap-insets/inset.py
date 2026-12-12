import bpy as b,bmesh,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene;M=b.data.objects;s.frame_set(1)
arc=M['Detach_RingArc_01']; keeper=M['Service_Keeper_RingArc01']
moving=[q for q in arc.children_recursive if q.type=='MESH' and not q.hide_render]
fixed=[q for q in s.objects if q.type=='MESH' and q not in moving and not q.hide_render]
caps=[M['Cap of separable ring root.002'],M['Cap of separable ring root.007']]
children=[[q for q in o.parent.children if q.type=='MESH' and q!=o] for o in caps]
old={o.name:o.matrix_world.copy() for o in s.objects}
data={o.name:[v.co.copy() for v in o.data.vertices] for o in caps}
def world(o):
 e=o.evaluated_get(b.context.evaluated_depsgraph_get());m=e.to_mesh();p=[e.matrix_world@v.co for v in m.vertices];f=[tuple(p.vertices) for p in m.polygons];e.to_mesh_clear();return p,f
def T(m,d=Vector()):
 v,p=m;return BVHTree.FromPolygons([q+d for q in v],p)
def form(o,f):
 V=data[o.name];q=sum(V,Vector())/len(V)
 for k,v in zip(o.data.vertices,V):k.co=(q.x+(v.x-q.x)*f,q.y+(v.y-q.y)*f,v.z)
 o.data.update();b.context.view_layer.update()
def mate(o, where):
 X=T(world(o));return sorted(q.name for q in where if X.overlap(T(world(q))))
keeper.location=keeper['release_loc_local_xyz'];b.context.view_layer.update()
A=[(o.name,world(o)) for o in moving]; exit_dir=Vector((math.sqrt(.5),0,math.sqrt(.5)))
oresult=[]; best=[]
for o,others in zip(caps,children):
 baseline=mate(o,others); trial=[]
 for f in [1,.97,.94,.91,.88,.85,.82,.78,.74,.7,.64]:
  form(o,f); BV=T(world(o))
  m=mate(o,others); hit=[i for i in range(60) if any(T(q,exit_dir*(i*.001)).overlap(BV) for _,q in A)]
  trial.append(dict(factor=f,mate=m,exit_samples=hit))
 good=[r for r in trial if not r['exit_samples'] and any('Closed ivory ring segment' in i for i in r['mate']) and all(x in baseline for x in r['mate'])]
 selected=good[0] if good else None
 form(o,selected['factor'] if selected else 1)
 best.append(selected)
 oresult.append(dict(cap=o.name,baseline_seat_mate=baseline,variants=trial,selected=selected))
B=[(o.name,T(world(o))) for o in fixed]
post={}
for i in range(61):
 last={n for m,q in A for n,U in B if (lambda X:X.overlap(U))(T(q,exit_dir*i*.001))}
 for n in last:post[n]=i
keeper.location=keeper['rest_loc_local_xyz'];b.context.view_layer.update()
assert all(o.matrix_world==old[o.name] for o in s.objects)
for o in caps:
 bm=bmesh.new();bm.from_mesh(o.data);assert all(e.is_manifold for e in bm.edges);bm.free()
Path('qc.json').write_text(json.dumps(dict(decisions=oresult,all_fixed_last_samples_mm=post,all_object_transforms_intact=len(old)),indent=2)+'\n')
if any(best):
 s.camera=M['Ring view'];s.render.image_settings.color_mode='RGBA';s.render.film_transparent=True
 s.cycles.samples=15;s.cycles.use_denoising=False;s.render.resolution_percentage=55
 b.ops.wm.save_as_mainfile(filepath=str(Path('pathfinder-cap-inset.blend').absolute()),compress=True)
 s.render.filepath=str(Path('inset.png').absolute());b.ops.render.render(write_still=True)
print('RESULT',best,post)
