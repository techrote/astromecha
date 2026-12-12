import bpy as b,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene; M=b.data.objects
s.frame_set(1); b.context.view_layer.update()
root=M['Detach_RingArc_01']; car=M['RingCarrier']; assert root.parent==car
P=[x for x in root.children_recursive if x.type=='MESH']
O=[o for i in (2,3,4) for o in M[f'Detach_RingArc_{i:02}'].children_recursive if o.type=='MESH']
O += [o for o in M['Detach_ThrustRack'].children_recursive if o.type=='MESH']
assert len(P)>=12
old=root.matrix_world.copy(); root.parent=None;root.matrix_world=old
b.context.view_layer.update()
err=max(abs(y-z) for i,j in zip(old,root.matrix_world) for y,z in zip(i,j));assert err<1e-6
base=root.location.copy()
def T(o,shift=Vector((0,0,0))):
 d=b.context.evaluated_depsgraph_get(); m=o.evaluated_get(d); k=m.to_mesh()
 t=BVHTree.FromPolygons([m.matrix_world@v.co+shift for v in k.vertices],[tuple(f.vertices) for f in k.polygons]);m.to_mesh_clear();return t
def pairs(obs, pshift):
 return [(x.name,n) for x in P for t in [T(x,pshift)] for n,q in obs if t.overlap(q)]
obs=[(x.name,T(x)) for x in O]
direction=Vector((1,0,1)).normalized()
route=[len(pairs(obs,direction*(j*.025))) for j in range(51)]
inward=len(pairs(obs,-direction*.2))
assert route[-1]==0 and inward>0
root.location=base+direction*1.25
b.context.view_layer.update()
angles=[]
initial=car.rotation_euler.copy()
for degree in range(-9,10):
 car.rotation_euler.x=initial.x+math.radians(degree);b.context.view_layer.update()
 angles.append([degree,len(pairs([(x.name,T(x)) for x in O],Vector((0,0,0))))])
assert not any(x[1] for x in angles)
car.rotation_euler.x=initial.x+math.radians(9);b.context.view_layer.update()
s.camera=M['Split ring inspection'];s.camera.data.ortho_scale=8.5
b.ops.wm.save_as_mainfile(filepath=str(Path('pathfinder-arc-service.blend').resolve()),compress=True)
s.cycles.samples=24;s.cycles.use_denoising=False;s.render.resolution_percentage=77;s.render.film_transparent=True
s.render.filepath=str(Path('arc-parked.png').resolve());b.ops.render.render(write_still=True)
Path('clearance.json').write_text(json.dumps({'pose_error':err,'translation_per_sample_m':.025,'park_offset_m':list(direction*1.25),'moving_meshes':len(P),'tested_obstacles':len(O),'route_overlap_counts':route,'inward_control_overlap_count':inward,'parked_ring_pitch':angles},indent=2)+'\n')
