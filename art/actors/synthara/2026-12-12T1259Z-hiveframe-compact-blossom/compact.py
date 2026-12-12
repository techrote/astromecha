import bpy as b,json
from pathlib import Path
s=b.context.scene; root=b.data.objects['ActorRoot']; original=[root,*root.children_recursive]
frames=[1,15,37,58,72]
def witness():
 q={}
 for f in frames:
  s.frame_set(f);b.context.view_layer.update()
  q[f]={o.name:[list(r) for r in o.matrix_world] for o in original}
 return q
baseline=witness();o=b.data.objects['Detach_dorsal_flower']
P=[p for p in o.children_recursive if p.type=='MESH' and p.name.startswith(('Shaped ceramic flower diaphragm','Membrane conductor'))];assert len(P)==14
assert len({p.data for p in P})==14
def xy():
 s.frame_set(29);b.context.view_layer.update()
 x=[tuple(p.matrix_world@v.co) for p in P for v in p.data.vertices]
 return [max(v[i] for v in x)-min(v[i] for v in x) for i in range(3)]
a=xy();s.frame_set(1);b.context.view_layer.update()
for p in P:
 J=p.parent.matrix_world.inverted()@p.matrix_world;Ji=J.inverted()
 for v in p.data.vertices:
  w=J@v.co;w.x*=.81; w.y*=.81;w.z*=.91;v.co=Ji@w
 p.data.update()
z=xy()
assert baseline==witness()
s.cycles.samples=24;s.render.resolution_percentage=50;s.render.threads_mode='FIXED';s.render.threads=4
s.frame_set(29);s.camera=b.data.objects['synthara review-hero']; b.ops.wm.save_as_mainfile(filepath=str(Path('hiveframe-compact-flower.blend').absolute()),compress=True)
receipt={'scale_in_petal_pivot_space':[.81,.81,.91],'frame29_petal_group_aabb_m_before':a,'frame29_petal_group_aabb_m_after':z,'petal_and_membrane_meshes':len(P),'all_original_actor_matrices_exact':len(original),'pose_frames':frames,'actions':len(b.data.actions)}
Path('compact.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
for key in ('hero','side'):
 s.camera=b.data.objects['synthara review-'+key]; s.render.filepath=str(Path('compact-'+key+'.png').absolute());b.ops.render.render(write_still=True)
