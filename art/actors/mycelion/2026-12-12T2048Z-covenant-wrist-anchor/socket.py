"""blender -b source.blend --python-exit-code 1 -P socket.py"""
import bpy as b
from pathlib import Path
from mathutils import Vector
import hashlib, json, struct, copy
name="Covenant_Grab_Anchor"
wrist="Manipulator_wrist"
raw=Path("covenant.glb").read_bytes()
assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()=="1e2deb6a99cf8482325206f2d9eb19ce6b33f325"
assert struct.unpack_from("<4sII",raw)==(b"glTF",2,len(raw))
length,typ=struct.unpack_from("<II",raw,12)
assert typ==0x4e4f534a
src=json.loads(raw[20:20+length])
doc=copy.deepcopy(src)
orig_count=len(src["nodes"])
parent_id,= [i for i,n in enumerate(src["nodes"]) if n["name"]==wrist]
assert not any(n["name"]==name for n in src["nodes"])
assert not any(ch["target"].get("node")==orig_count for a in src["animations"] for ch in a["channels"])
# Blender local Z-up to glTF local Y-up; units are metres.
bl=(0,.190,0); gl=(bl[0],bl[2],-bl[1])
anchor=b.data.objects.new(name,None)
b.data.objects[wrist].users_collection[0].objects.link(anchor)
anchor.parent=b.data.objects[wrist]
anchor.location=bl
anchor.empty_display_type="SPHERE"
anchor.empty_display_size=.030
anchor["proxy_radius_m"]=.030
b.ops.wm.save_as_mainfile(filepath=str(Path("covenant-socket.blend").resolve()),compress=True)
doc["nodes"][parent_id]["children"].append(orig_count)
doc["nodes"].append({"name":name,"translation":list(gl),"extras":{"proxy_radius_m":.03}})
test=copy.deepcopy(doc);test["nodes"][parent_id]["children"].pop();test["nodes"].pop()
assert src==test
payload=json.dumps(doc,separators=(",",":"),ensure_ascii=False).encode()
payload+=b" "*(-len(payload)%4)
tail=raw[20+length:]
new=struct.pack("<4sIIII",b"glTF",2,20+len(payload)+len(tail),len(payload),typ)+payload+tail
Path("covenant-socket.glb").write_bytes(new)
b.ops.wm.open_mainfile(filepath=str(Path("covenant-socket.blend").resolve()))
assert b.data.objects[name].parent.name==wrist and tuple(b.data.objects[name].location)==tuple(Vector(bl))
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(Path("covenant-socket.glb").resolve()))
o=b.data.objects[name]
assert o.type=="EMPTY" and o.parent.name==wrist and (o.location-Vector(bl)).length<1e-6
assert len([n for n in b.context.scene.objects if n.type=="MESH"])==252
assert len(src["animations"])==18
result={"baseline_glb_sha256":hashlib.sha256(raw).hexdigest(),"output_glb_sha256":hashlib.sha256(new).hexdigest(),
 "output_blend_sha256":hashlib.sha256(Path("covenant-socket.blend").read_bytes()).hexdigest(),"unchanged_binary_chunk_sha256":hashlib.sha256(tail).hexdigest(),
 "gltf_wrist_index":parent_id,"gltf_anchor_index":orig_count,"old_wrist_children":src["nodes"][parent_id]["children"],
 "blender_reimport_position_m":list(o.location),"gltf_translation_m":list(gl),"geometry_meshes":252,"retained_clips":18}
Path("qc-blender.json").write_text(json.dumps(result,indent=2)+"\n")
