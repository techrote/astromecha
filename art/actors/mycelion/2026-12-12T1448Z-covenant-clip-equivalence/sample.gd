extends SceneTree
func matrices(n: Node, prefix: String, out: Dictionary):
 var k=prefix+"/"+n.name
 if n is Node3D:
  out[k]=n.transform
 for child in n.get_children():
  matrices(child,k,out)
func staged(asset: String)->Node:
 var n=(load("res://"+asset+".glb") as PackedScene).instantiate()
 root.add_child(n)
 return n
func run():
 var first=staged("original")
 var fix=staged("fallback")
 var a=first.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var b=fix.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var mismatches=[]
 var changing_clips=0
 var poses=0
 for clip in a.get_animation_list():
  var start={}
  for f in [0.0,0.25,0.5,0.75,1.0]:
   var aa={}; var bb={}
   a.play(clip); b.play(clip)
   a.seek(a.get_animation(clip).length*f,true); b.seek(b.get_animation(clip).length*f,true)
   for ch in first.get_children(): matrices(ch,"",aa)
   for ch in fix.get_children(): matrices(ch,"",bb)
   poses+=1
   # Imported GLB root names come from their filename. Compare by children.
   var ca=aa.values();var cb=bb.values()
   if aa!=bb:
    mismatches.append([clip,f,aa.size(),bb.size()])
   if f==0:
    start=aa.duplicate()
   if f==0.5 and start!=aa:
    changing_clips+=1
 print(JSON.stringify({"clips_original":a.get_animation_list().size(),"clips_fallback":b.get_animation_list().size(),"changed_midpoint":changing_clips,"poses":poses,"pose_mismatches":mismatches}))
 quit(0 if mismatches.is_empty() else 1)
func _initialize():
 run.call_deferred()
