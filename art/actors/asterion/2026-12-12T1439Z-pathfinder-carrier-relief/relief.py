import bpy as b,bmesh,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene; M=b.data.objects;s.frame_set(1)
pivot=M['Service_Keeper_RingArc01']; old=pivot.location.copy();pivot.location=pivot['release_loc_local_xyz'];b.context.view_layer.update()
F=M['Independent carrier strut']; mesh=F.data; D=Vector((math.sqrt(.5),0,math.sqrt(.5)))
arc=M['Detach_RingArc_01']; movable=[o for o in arc.children_recursive if o.type=='MESH' and not o.hide_render]
dg=b.context.evaluated_depsgraph_get()
def cache(o):
 e=o.evaluated_get(dg); me=e.to_mesh(); p=[tuple(f.vertices) for f in me.polygons];v=[e.matrix_world@n.co for n in me.vertices];e.to_mesh_clear();return v,p
def tree(q,v=Vector()):
 return BVHTree.FromPolygons([x+v for x in q[0]],q[1])
P=[cache(o) for o in movable]; controls={o.name:tree(cache(o)) for o in s.objects if o.type=='MESH' and o not in movable and o.name.startswith('Cap of separable ring root') and not o.hide_render}
bound=max(D.dot(F.matrix_world@v.co) for v in mesh.vertices); point=F.matrix_world.inverted()@(D*bound); normal=F.matrix_world.to_3x3().transposed()@D
def variant(depth):
 m=mesh.copy(); bm=bmesh.new();bm.from_mesh(m);v0=abs(bm.calc_volume(signed=True))
 if depth:
  ret=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-6,plane_co=point-normal*depth,plane_no=normal,clear_outer=True)
  boundary=[e for e in ret['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
  faces=bmesh.ops.holes_fill(bm,edges=boundary,sides=0)['faces'];assert faces
  bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 man=all(e.is_manifold for e in bm.edges); v1=abs(bm.calc_volume(signed=True));bm.to_mesh(m);bm.free();return m,man,1-v1/v0
def sweep(depth):
 m,closed,loss=variant(depth);F.data=m;b.context.view_layer.update(); fixed={F.name:tree(cache(F)),**controls}; last={}; samples={}
 for i in range(111):
  for q in P:
   p=tree(q,D*(.001*i))
   for n,z in fixed.items():
    if p.overlap(z):last[n]=i;samples.setdefault(n,set()).add(i)
 F.data=mesh;b.data.meshes.remove(m)
 return dict(depth_mm=round(depth*1000),closed=closed,volume_fraction_removed=loss,last_overlap_mm=last,blocked_samples={n:len(v) for n,v in samples.items()})
results=[sweep(d) for d in (0,.012,.024,.036,.048,.06)]
key=F.name;base=results[0]
v=[r for r in results[1:] if r['closed'] and r['last_overlap_mm'].get(key,-1)<base['last_overlap_mm'][key] and r['volume_fraction_removed']<.16]
best=min(v,key=lambda r:(r['last_overlap_mm'].get(key,-1),r['volume_fraction_removed'])) if v else None
Path('relief.json').write_text(json.dumps(dict(direction=list(D),results=results,selected=best),indent=2)+'\n')
print(results,best)
if best:
 F.data=variant(best['depth_mm']/1000)[0];F.data.name='Carrier local end relief'
 pivot.location=old;b.context.view_layer.update()
 b.ops.wm.save_as_mainfile(filepath=str(Path('pathfinder-relief.blend').absolute()),compress=True)
 s.camera=M['Ring view'];s.render.resolution_percentage=50;s.cycles.samples=16;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=6
 s.render.filepath=str(Path('ring-preview.png').absolute());b.ops.render.render(write_still=True)
