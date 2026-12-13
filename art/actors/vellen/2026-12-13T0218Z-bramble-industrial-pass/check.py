import bpy, json, hashlib
from mathutils import Vector
from collections import Counter
from pathlib import Path
S=bpy.context.scene
r=bpy.data.objects['V63_BRAMBLE · vehicle root']
art=list(r.children_recursive)
C=Counter(x.type for x in art)
assert all(not i.filepath or i.source=='GENERATED' for i in bpy.data.images if i.type not in ['RENDER_RESULT','COMPOSITING'])
groups=[x for x in art if x.type=='EMPTY']
moves=[x for x in groups if x.animation_data and x.animation_data.action]
def state(frame):
 S.frame_set(frame)
 return {x.name:tuple(v for row in x.matrix_world for v in row) for x in art}
a=state(1); b=state(27); c=state(100)
assert all(a[k]==c[k] for k in a)
diff=sum(a[k]!=b[k] for k in a)
assert diff>100 and len(moves)==8, (diff,len(moves))
S.frame_set(27)
j=bpy.data.objects['Port primary hardpoint · extraction auger']
pre={x.name:x.matrix_world.copy() for x in [j,*j.children_recursive]}
m=j.matrix_world.copy();j.parent=None;j.matrix_world=m;bpy.context.view_layer.update()
err=max(abs(x.matrix_world[i][k]-pre[x.name][i][k]) for x in [j,*j.children_recursive] for i in range(4) for k in range(4))
assert err<1e-5, err
verts=sum(len(x.data.vertices) for x in art if x.type=='MESH')
faces=sum(len(x.data.polygons) for x in art if x.type=='MESH')
out={'reopened':True,'blender':bpy.app.version_string,'model_objects':dict(C),'named_groups':sorted(g.name for g in groups),'mesh_vertices_before_modifiers':verts,'mesh_faces_before_modifiers':faces,'no_external_image_dependencies':True,'animated_groups':len(moves),'world_transforms_changed_at_pose_27':diff,'restored_exactly_at_frame_100':True,'one_detach_world_transform_max_abs_error':err,'not_checked':['full joint clearance or gameplay collision','Godot import or GLB shader parity','optical equivalence to reference']}
print(json.dumps(out))
(Path(__file__).resolve().parent/'verification.json').write_text(json.dumps(out,indent=2)+'\n')
