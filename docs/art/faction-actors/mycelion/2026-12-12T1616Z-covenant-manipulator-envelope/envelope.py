import bpy as b,json,itertools
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(Path('covenant.glb').absolute()))
M=b.data.objects
names=['Manipulator_swivel','Manipulator_hinge','Manipulator_wrist']
act={k:next(a for a in b.data.actions if a.name.startswith('operate_'+k+'_')) for k in names}
for o in M:
 if o.animation_data:o.animation_data_clear()
meshes=[o for o in b.context.scene.objects if o.type=='MESH']
moving=[o for o in M[names[0]].children_recursive if o.type=='MESH'];fixed=[o for o in meshes if o not in moving]
dg=b.context.evaluated_depsgraph_get()
def objtree(o):
 e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles()
 T=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[tuple(p.vertices) for p in m.loop_triangles],all_triangles=True);e.to_mesh_clear();return T
def set_pose(t):
 for k,f in zip(names,t):
  a=act[k];fr=a.frame_range[0]+f*(a.frame_range[1]-a.frame_range[0])
  o=M[k];o.rotation_mode='QUATERNION';o.rotation_quaternion=Quaternion([next(c for c in a.fcurves if c.array_index==i).evaluate(fr) for i in range(4)]).normalized()
 b.context.view_layer.update()
T=[(o.name,objtree(o)) for o in fixed]
def hits(t):
 set_pose(t)
 Q=[(o.name,objtree(o)) for o in moving]
 return {(n,m):len(P.overlap(F)) for n,P in Q for m,F in T if P.overlap(F)}
baseline=hits((0,0,0)); report=[]; additions={}; counts=[]
base={o.name:o.matrix_world.translation.copy() for o in moving}
exc={o.name:0.0 for o in moving}
forced_control=len(objtree(moving[-1]).overlap(objtree(moving[-1])))
assert forced_control>0
for combo in itertools.product((0,.25,.5,.75,1),repeat=3):
 contacts=hits(combo)
 for o in moving:exc[o.name]=max(exc[o.name],(o.matrix_world.translation-base[o.name]).length)
 new=sorted(set(contacts)-set(baseline))
 for k in new:additions.setdefault(k,[]).append(combo)
 counts.append(len(contacts))
 if new:report.append(dict(phase=combo,new_pairs=[[*k,contacts[k]] for k in new]))
data=dict(overlap_control_identical_mesh=forced_control,max_mesh_origin_excursion_m=exc,scene_meshes=len(meshes),moving_meshes=[o.name for o in moving],fixed_count=len(fixed),clips=[act[k].name for k in names],samples=125,count_bounds=[min(counts),max(counts)],initial_contacts=[[*k,v] for k,v in baseline.items()],novel_summary=[dict(names=k,poses=len(v),first=v[0]) for k,v in sorted(additions.items())],novel_poses=report)
Path('result.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
print('RECEIPT',len(moving),len(fixed),len(baseline),len(report),len(additions),min(counts),max(counts))
print('TOP',sorted([(len(v),k) for k,v in additions.items()],reverse=True)[:10])
