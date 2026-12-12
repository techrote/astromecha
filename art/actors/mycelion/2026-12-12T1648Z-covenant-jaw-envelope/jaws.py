import bpy as b,itertools,json
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(Path('covenant.glb').absolute()))
s=b.context.scene;M=b.data.objects
joints=['Grab_L','Grab_R','Manipulator_wrist']
acts={n:next(a for a in b.data.actions if a.name.startswith('operate_'+n+'_')) for n in joints}
for e in M:
 if e.animation_data:e.animation_data_clear()
def pose(t):
 for n,f in zip(joints,t):
  a=acts[n];t=a.frame_range[0]+f*(a.frame_range[1]-a.frame_range[0])
  o=M[n];o.rotation_mode='QUATERNION';o.rotation_quaternion=Quaternion([next(c for c in a.fcurves if c.array_index==i).evaluate(t) for i in range(4)]).normalized()
 b.context.view_layer.update()
def tree(name):
 e=M[name].evaluated_get(b.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();p=[e.matrix_world@v.co for v in m.vertices];T=BVHTree.FromPolygons(p,[tuple(f.vertices) for f in m.loop_triangles],all_triangles=True);e.to_mesh_clear();return p,T
N=['Closed chitin grab member','Closed chitin grab member.001','Service tool lower link','Service tool upper link']
combinations=[]
for w in (0,.5,1):
 for l,r in itertools.product([i/8 for i in range(9)],repeat=2):
  pose((l,r,w)); meshes=[tree(n) for n in N]; intersections={}
  for a,c in ((0,1),(0,2),(1,2),(0,3),(1,3)):
   A,B=meshes[a],meshes[c];z=len(A[1].overlap(B[1]))
   if z:intersections[N[a]+' / '+N[c]]=z
  # Vertex-to-opposite-surface witnesses, not an exact arbitrary edge/edge minimum.
  A,B=meshes[:2];d=min(min(B[1].find_nearest(q)[3] for q in A[0]),min(A[1].find_nearest(q)[3] for q in B[0]))
  centers=[sum(q[0],q[0][0]*0)/len(q[0]) for q in meshes[:2]]
  combinations.append(dict(phases=[l,r,w],intersections=intersections,jaw_vertex_surface_witness_m=d,jaw_centers_spacing_m=(centers[0]-centers[1]).length))
pose((0,0,0));A=tree(N[0]);control=len(A[1].overlap(A[1]));assert control>0
base=set(combinations[0]['intersections']); fresh=[q for q in combinations if set(q['intersections'])-base]
d=dict(asset_meshes=sum(o.type=='MESH' for o in s.objects),samples=len(combinations),baseline_pairs=sorted(base),active_new_samples=len(fresh),bilateral_intersecting_samples=sum((N[0]+' / '+N[1]) in x['intersections'] for x in combinations),strongest_vertex_surface_witness=min(combinations,key=lambda q:q['jaw_vertex_surface_witness_m']),min_center_separation=min(combinations,key=lambda q:q['jaw_centers_spacing_m']),max_center_separation=max(combinations,key=lambda q:q['jaw_centers_spacing_m']),coincident_negative_control=control)
Path('summary.json').write_text(json.dumps(d,indent=2)+'\n')
Path('samples.json').write_text(json.dumps(combinations,separators=(',',':'))+'\n')
print(d)
