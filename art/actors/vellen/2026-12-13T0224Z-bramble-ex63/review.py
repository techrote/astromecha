import bpy,json,math,os
from pathlib import Path
from collections import Counter
from mathutils import Vector
import bmesh
S=bpy.context.scene
root=bpy.data.objects["V63 · heavy recovery frame"]
parts=root.children_recursive
groups=[o for o in parts if o.type=="EMPTY"];objects=[o for o in parts if o.type=="MESH"]
assert len(bpy.data.collections["01 · Engineered vehicle"].objects)==len(parts)+1
assert not any(i.source=="FILE" for i in bpy.data.images)
assert all(math.isfinite(v) for o in objects for pt in o.data.vertices for v in pt.co)
reports={}
for prefix in ["Thick cast bell","Forged chalk crusher","Abrasi","Continuous faceted load","Diago"]:
 a=[o for o in objects if o.name.startswith(prefix)]; assert a
 for o in a:
  B=bmesh.new(); B.from_mesh(o.data)
  nonm=sum(not e.is_manifold for e in B.edges); B.free()
  assert not nonm,(o.name,nonm)
 reports[prefix]=len(a)
def state(f):
 S.frame_set(f)
 return {o.name:tuple(v for row in o.matrix_world for v in row) for o in parts}
pose,mid,end=state(1),state(25),state(90)
assert pose==end
changes=sum(pose[n]!=mid[n] for n in pose);assert changes>=100
S.frame_set(25);pick=bpy.data.objects["Extraction head hardpoint"]; seq=[pick,*pick.children_recursive];before={o.name:o.matrix_world.copy() for o in seq}
pick.parent=None;pick.matrix_parent_inverse.identity();pick.matrix_world=before[pick.name];bpy.context.view_layer.update()
err=max(abs(o.matrix_world[i][j]-before[o.name][i][j]) for o in seq for i in range(4) for j in range(4)); assert err<1e-5,err
# Use the rebound test for result only; never save a detached review scene.
res={"blender":bpy.app.version_string,"scene_reopened":True,"vehicle_only":dict(Counter(o.type for o in parts)),"articulation_groups":[o.name for o in groups],"animated_group_count":sum(bool(o.animation_data and o.animation_data.action) for o in groups),"moved_objects_at_frame_25":changes,"bind_pose_exact_at_90":True,"detached_parts_held_pose":len(seq),"detach_max_world_transform_error":err,"closed_mesh_groups":reports,"external_image_dependencies":0,"not_run":["full rig limits; cyclic load or collision","GLB/Godot material transfer","owner visual acceptance"]}
print(json.dumps(res));Path(__file__).with_name("review.json").write_text(json.dumps(res,indent=2)+"\n")
