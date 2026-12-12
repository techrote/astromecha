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
allhits=[]
zero=set()
repeats=0
force=len(tree(bell[0]).overlap(tree(bell[0])));assert force>0
base={}
for flower,fold in itertools.product((0,.5,1),(0,.5,1)):
 pose('Flower_rise',flower)
 for n in names[3:]:pose(n,fold)
 b.context.view_layer.update()
 other=FT+[(o.name,tree(o)) for o in sorted(moving,key=lambda m:m.name)]
 for yaw,pitch in itertools.product((0,.25,.5,.75,1),repeat=2):
  for n,v in (('Bell_yaw',yaw),('Bell_pitch',pitch)):pose(n,v)
  b.context.view_layer.update()
  hits={}
  for o in bell:
   T=tree(o)
   for n,U in other:
    h=T.overlap(U)
    if h:hits[(o.name,n)]=len(h)
  if not(base or flower or fold or yaw or pitch):
   base={o.name:o.matrix_world.translation.copy() for o in bell};zero=set(hits)
  new=set(hits)-zero
  if hits:allhits.append(dict(flower=flower,fold=fold,yaw=yaw,pitch=pitch,pairs=[[*k,v] for k,v in sorted(hits.items())],new=[[*k,hits[k]] for k in sorted(new)]))
  repeats+=1
d=dict(total_meshes=len(meshes),bell_meshes=len(bell),flower_fold_moving_meshes=len(moving),fixed=len(fixed),poses=repeats,nominal_contacts=[list(z) for z in sorted(zero)],pose_contacts=allhits,coincident_surface_negative_control=force)
Path('result.json').write_text(json.dumps(d,separators=(',',':'))+'\n')
print('RESULT',d['total_meshes'],len(bell),len(moving),len(fixed),repeats,len(allhits),len(zero),sum(bool(r['new']) for r in allhits));print('FIRST',next((r for r in allhits if r['new']),None))
