import bpy as b,itertools,json
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(Path('hiveframe.glb').absolute()))
M=b.data.objects
names=['Bell_yaw','Bell_pitch','Flower_rise']+[f'Diaphragm_fold_{k:02d}' for k in range(7)]
act={k:next(a for a in b.data.actions if a.name.startswith(k+'_travel')) for k in names}
for o in M:
 if o.animation_data:o.animation_data_clear()
meshes=[o for o in b.context.scene.objects if o.type=='MESH']
bell=[o for o in M[names[0]].children_recursive if o.type=='MESH']
moving=set(o for j in names[2:] for o in M[j].children_recursive if o.type=='MESH')-set(bell)
fixed=[o for o in meshes if o not in bell and o not in moving]
dg=b.context.evaluated_depsgraph_get()
def tree(o):
 e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles()
 T=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[tuple(p.vertices) for p in m.loop_triangles],all_triangles=True);e.to_mesh_clear();return T
def pose(k,f):
 o=M[k];r=act[k];fr=r.frame_range[0]+f*(r.frame_range[1]-r.frame_range[0]);o.rotation_mode='QUATERNION';o.rotation_quaternion=Quaternion([next(c for c in r.fcurves if c.array_index==i).evaluate(fr) for i in range(4)]).normalized()
FT=[(o.name,tree(o)) for o in fixed]

from mathutils import Quaternion
base={}
runs=[]
def sample_yaw(f):
 r=act['Bell_yaw'];fr=r.frame_range[0]+f*(r.frame_range[1]-r.frame_range[0])
 return Quaternion([next(c for c in r.fcurves if c.array_index==i).evaluate(fr) for i in range(4)]).normalized()
neutral=sample_yaw(0)
def run(f,ys):
 hits=[]
 peak_angle=0
 for flower,fold in itertools.product((0,.5,1),(0,.5,1)):
  pose('Flower_rise',flower)
  for n in names[3:]:pose(n,fold)
  b.context.view_layer.update()
  B=FT+[(o.name,tree(o)) for o in sorted(moving,key=lambda m:m.name)]
  for y,p in itertools.product(ys,(0,.25,.5,.75,1)):
   q=neutral.slerp(sample_yaw(y),f)
   peak_angle=max(peak_angle,min(neutral.rotation_difference(q).angle,2*3.141592654-neutral.rotation_difference(q).angle))
   M['Bell_yaw'].rotation_mode='QUATERNION';M['Bell_yaw'].rotation_quaternion=q;pose('Bell_pitch',p);b.context.view_layer.update()
   pairs={(o.name,n) for o in bell for T in [tree(o)] for n,U in B if T.overlap(U)}
   if not(flower or fold or y or p):base['nominal']=pairs
   extra=sorted(pairs-base['nominal'])
   if pairs:hits.append((flower,fold,y,p,len(pairs),extra))
 return dict(factor=f,phases=len(ys)*45,peak_angle_rad=peak_angle,poses_with_contacts=len(hits),novel_poses=sum(bool(k[-1]) for k in hits),novel_examples=[k for k in hits if k[-1]][:4])
for f in (1,.5,.35,.25,.15,.1,0):
 runs.append(run(f,[0,.25,.5,.75,1]))
sel=next((r for r in runs if r['factor']>0 and not r['novel_poses']),None)
fine=run(sel['factor'],[k/20 for k in range(21)]) if sel else None
d=dict(meshes_total=len(meshes),bell=len(bell),flower_fold=len(moving),other=len(fixed),nominal=sorted(base['nominal']),coarse=runs,selected=sel,fine=fine)
Path('envelope.json').write_text(json.dumps(d,indent=2)+'\n')
print(d)
