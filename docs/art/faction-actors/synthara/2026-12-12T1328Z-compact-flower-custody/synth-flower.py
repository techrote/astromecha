import bpy,bmesh,json
s=bpy.context.scene
root=bpy.data.objects['Detach_dorsal_flower']
meshes=[o for o in root.children_recursive if o.type=='MESH']
actor=bpy.data.objects['ActorRoot']
tests={}
for o in meshes:
 bm=bmesh.new();bm.from_mesh(o.data)
 tests[o.name]=dict(vertices=len(bm.verts),bad_edges=sum(not e.is_manifold for e in bm.edges));bm.free()
w={}
for f in [1,28,54,76,112]:
 s.frame_set(f)
 before={o.name:o.matrix_world.copy() for o in meshes}
 parent=root.parent;mat=root.matrix_world.copy();basis=root.matrix_basis.copy();inv=root.matrix_parent_inverse.copy()
 root.parent=None;root.matrix_world=mat;bpy.context.view_layer.update()
 w[f]=max(abs(before[o.name][i][j]-o.matrix_world[i][j]) for o in meshes for i in range(4) for j in range(4))
 root.parent=parent;root.matrix_parent_inverse=inv;root.matrix_basis=basis;bpy.context.view_layer.update()
out=dict(dorsal_meshes=len(meshes),root_bound_actor_meshes=sum(o.type=='MESH' for o in actor.children_recursive),bad_meshes={k:v for k,v in tests.items() if v['bad_edges']},world_detach_matrix_delta=w,mesh_checks=tests)
open('/tmp/mesh1328/synth.json','w').write(json.dumps(out,indent=2)+'\n')
