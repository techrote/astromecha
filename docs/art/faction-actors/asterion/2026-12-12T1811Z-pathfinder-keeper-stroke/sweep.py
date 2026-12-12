import bpy as b, json,collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
sc=b.context.scene;sc.frame_set(1);k=b.data.objects['Service_Keeper_RingArc01'];arc=b.data.objects['Detach_RingArc_01']
r=Vector(k['rest_loc_local_xyz']);e=Vector(k['release_loc_local_xyz']);k.location=r;b.context.view_layer.update()
deps=b.context.evaluated_depsgraph_get()
moving=[q for q in [k,*k.children_recursive] if q.type=='MESH' and not q.hide_render]
def geo(q):
 oo=q.evaluated_get(deps);me=oo.to_mesh();me.calc_loop_triangles()
 vv=[oo.matrix_world@v.co for v in me.vertices];ff=[tuple(f.vertices) for f in me.loop_triangles];oo.to_mesh_clear()
 return vv,ff
def bounds(v):
 return [min(k[i] for k in v) for i in range(3)],[max(k[i] for k in v) for i in range(3)]
def cross(a,c):
 return all(a[0][i]<=c[1][i] and c[0][i]<=a[1][i] for i in range(3))
vr={q.name:geo(q) for q in moving};d=k.parent.matrix_world.to_3x3()@(e-r) if k.parent else e-r
broad=[bounds(v+[x+d for x in v]) for v,f in vr.values()]
fixed=[]
all_fixed=[q for q in sc.objects if q.type=='MESH' and not q.hide_render and q not in moving]
for q in all_fixed:
 v,f=geo(q)
 if v and any(cross(bounds(v),a) for a in broad):
  fixed.append((q.name,BVHTree.FromPolygons(v,f,all_triangles=True)))
N=240
poses=[]
for i in range(N+1):
 t=i/N;pairs=[]
 for n,(v,f) in vr.items():
  g=BVHTree.FromPolygons([p+d*t for p in v],f,all_triangles=True)
  for f,T in fixed:
   o=g.overlap(T)
   if o:pairs.append([n,f,len(o)])
 poses.append({'t':t,'world_mm':1000*d.length*t,'pairs':pairs})
groups={}
for p in poses:
 for n,f,c in p['pairs']:
  g=groups.setdefault(n+' vs '+f,{'count':0,'min_mm':p['world_mm'],'max_mm':p['world_mm'],'max_triangle_pairs':0})
  g['count']+=1;g['max_mm']=p['world_mm'];g['max_triangle_pairs']=max(c,g['max_triangle_pairs'])
out=dict(moving=list(vr),fixed_total=len(all_fixed),fixed_after_broadphase=[n for n,_ in fixed],world_stroke_mm=d.length*1000,poses_with_surface_pairs=sum(bool(p['pairs']) for p in poses),groups=groups,poses=poses)
Path('keeper-sweep.json').write_text(json.dumps(out,indent=2)+'\n')
print('QC',json.dumps({k:v for k,v in out.items() if k!='poses'}))
