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
import bmesh
S=o['Independent carrier strut']
base=[v.co.copy() for v in S.data.vertices]
F_without=[(n,t) for n,t in F if n!=S.name]
st=tree(geo(S))
fixed_b=[(n,t) for n,t in F_without if st.overlap(t)]
Ax=[]
for step in range(61):
 Ax.append([(n,tree(g,step*.001)) for n,g in A])
def assess():
 T=tree(geo(S))
 rest=sorted(n for n,B in F_without if T.overlap(B))
 samples=[(i,[(n,len(U.overlap(T))) for n,U in a if U.overlap(T)]) for i,a in enumerate(Ax)]
 last=max((i for i,s in samples if s),default=-1)
 return dict(fixed_mates=rest,last_mm=last,start_pairs=samples[0][1],sample_contacts=sum(bool(s) for _,s in samples))
control=assess()
base_support=set(control['fixed_mates'])
trials=[]
best=None
for end in ('positive','negative'):
 for shift in [.008,.012,.016,.020,.025,.035,.050,.065,.08,.10,.125,.15,.18]:
  # Preserve the opposite end ring, all transforms and the fitted strut diameter.
  for v,p0 in zip(S.data.vertices,base):
   v.co=p0+Vector((0,0,-shift if end=='positive' and p0.z>0 else shift if end=='negative' and p0.z<0 else 0))
  S.data.update();b.context.view_layer.update()
  a0=assess()
  trials.append(dict(end=end,shift_m=shift,**a0))
  if set(a0['fixed_mates'])==base_support and a0['last_mm']<control['last_mm'] and (best is None or (a0['last_mm'],shift)<(best['last_mm'],best['shift_m'])):
   best=trials[-1]
m=dict(control=control,trials=trials,eligible=best)
Path('trial.json').write_text(json.dumps(m,indent=2)+'\n')
print(json.dumps(m),flush=True)
