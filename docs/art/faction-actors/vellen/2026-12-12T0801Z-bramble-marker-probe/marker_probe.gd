extends SceneTree
func _initialize(): call_deferred("run")
func expect(ok: bool, why: String):
 if not ok:
  push_error(why)
  quit(2)
 return ok
func mk(parent: Node3D, name_: String, local: Vector3, owner_root: Node):
 var marker := Marker3D.new()
 marker.name = name_
 marker.position = local
 parent.add_child(marker)
 marker.owner = owner_root
 return marker
func run():
 var script := load("res://loader.gd") as GDScript
 var document := GLTFDocument.new()
 var state := GLTFState.new()
 if not expect(document.append_from_file(ProjectSettings.globalize_path("res://bramble.glb"),state)==OK,"GLB failed"):return
 var art := document.generate_scene(state) as Node3D
 var raw := PackedScene.new()
 if not expect(raw.pack(art)==OK,"raw pack failed"):return
 var placeholder := Node3D.new()
 placeholder.set_script(script)
 placeholder.external_visual_scene = raw
 root.add_child(placeholder)
 if not expect(placeholder.find_child("ReactorChassis",true,false)!=null, "raw asset did not take known fallback"):return
 var wrist := art.find_child("Mount_L_payload",true,false) as Node3D
 var tool := art.find_child("Detach_L_tool",true,false) as Node3D
 if not expect(wrist!=null and tool.get_parent()==wrist,"lost art socket chain"):return
 mk(wrist,"HP_tool_mount",Vector3.ZERO,art)
 # Measure from the held tool origin; this is a provisional proxy for a forwarding marker.
 mk(tool,"HP_tool_muzzle",Vector3(0,0,-0.72),art)
 mk(art,"HP_camera_target",Vector3(0,0.50,0),art)
 var packet := PackedScene.new()
 if not expect(packet.pack(art)==OK, "visual fixture pack failed"):return
 art.free()
 var wrapped := Node3D.new()
 wrapped.set_script(script)
 wrapped.external_visual_scene=packet
 root.add_child(wrapped)
 if not expect(wrapped.find_child("ReactorChassis",true,false)==null, "wrapped art unexpectedly fell back"):return
 var mount := wrapped.get_hardpoint("tool_mount") as Node3D
 var muzzle := wrapped.get_hardpoint("tool_muzzle") as Node3D
 var target := wrapped.get_hardpoint("camera_target") as Node3D
 if not expect(mount!=null and muzzle!=null and target!=null and muzzle.is_inside_tree(),"required mapping failed"):return
 if not expect(absf(mount.global_position.z+2.03)<0.0001 and absf(muzzle.global_position.z+2.75)<0.0001,"bad neutral metres or orient"):return
 var ap := wrapped.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var before := muzzle.global_position
 var key := "operate_L_shoulder"
 if not expect(ap.has_animation(key),"imported clip missing"):return
 ap.play(key)
 ap.seek(ap.get_animation(key).length*.49,true)
 ap.advance(0)
 if not expect(muzzle.global_position.distance_to(before)>.05,"the imported shoulder did not move the marker"):return
 print("PASS real loader: raw falls back, 3-marker wrapper admitted, mount -2.03m, muzzle -2.75m, animated point moved %.4fm." % muzzle.global_position.distance_to(before))
 print("HOLD: wrapper has no aim pivot or gameplay physics; no projectile fired.")
 quit()
