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
stop=M['Carrier machined stop']; assert stop
rest=P
steps=[direction*(j*.025) for j in range(11)]
arc=[[(x.name,T(x,shi)) for x in rest] for shi in steps]
fixed=[(n,q) for n,q in obs if n!=stop.name]
out=[]
for ax in (0,1,2):
 for dist in (0,-.05,.05,-.10,.10,-.15,.15,-.20,.20):
  v=Vector((0,0,0));v[ax]=dist;q=T(stop,v)
  route=[[(n,o) for n,g in t for o,h in fixed+[(stop.name,q)] if g.overlap(h)] for t in arc]
  out.append({'axis':'XYZ'[ax],'m':dist,'counts':[len(c) for c in route],
    'last':max([i for i,c in enumerate(route) if c],default=-1)*.025,
    'new_keeper_surface_contacts':sorted(n for n,h in fixed if q.overlap(h) and not T(stop).overlap(h))})
Path('keeper-axis-audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(sorted(out,key=lambda d:(d['last'],len(d['new_keeper_surface_contacts']),abs(d['m'])))[:7])
