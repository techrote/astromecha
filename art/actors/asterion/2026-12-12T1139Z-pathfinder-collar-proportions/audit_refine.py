import bpy as b,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene; M=b.data.objects
s.frame_set(1); b.context.view_layer.update()
root=M['Detach_RingArc_01']; car=M['RingCarrier']; assert root.parent==car
P=[x for x in root.children_recursive if x.type=='MESH' and not x.hide_render]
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
all_obstacles=[x for x in s.objects if x.type=='MESH' and x not in P and not x.hide_render]
obs=[(x.name,T(x)) for x in all_obstacles]
direction=Vector((1,0,1)).normalized()
route=[pairs(obs,direction*(j*.025)) for j in range(51)]
inward=pairs(obs,-direction*.2)
root.location=base+direction*1.25
b.context.view_layer.update()
angles={}
initial=car.rotation_euler.copy()
for degree in range(-9,10):
 car.rotation_euler.x=initial.x+math.radians(degree);b.context.view_layer.update()
 angles[degree]=pairs([(x.name,T(x)) for x in all_obstacles],Vector((0,0,0)))
out={'pose_error':err,'interval_m':.025,'samples':len(route),'moving_meshes':len(P),'whole_actor_obstacle_meshes':len(obs),
'initial_contact':route[0],'nonempty_samples':{i:v for i,v in enumerate(route) if v},'parked_pitch_contacts':{a:v for a,v in angles.items() if v},'parked_pitch_sample_count':len(angles),'negative_control_inward_0p2m':inward}
Path('arc-audit.json').write_text(json.dumps(out,indent=2)+'\n')
assert inward
