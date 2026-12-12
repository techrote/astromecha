import bpy,json,struct,pathlib,collections,hashlib
p=pathlib.Path.cwd();s=bpy.context.scene;vl=bpy.context.view_layer
s.frame_set(1)
root=bpy.data.objects["ActorRoot"]
own=[root,*root.children_recursive]
visible=lambda o:not o.hide_render and not o.hide_get()
curves=[o for o in own if o.type=='CURVE' and visible(o)]
curve_names=sorted(o.name for o in curves)
curve_witness={o.name:(o.parent.name if o.parent else None,o.matrix_world.copy()) for o in curves}
for o in s.objects:o.select_set(False)
for o in curves:o.select_set(True)
if curves:
 vl.objects.active=curves[0]
 bpy.ops.object.convert(target='MESH')
vl.update()
own=[root,*root.children_recursive]
for name,(parent,mat) in curve_witness.items():
 o=bpy.data.objects[name]
 assert o.type=='MESH' and (o.parent.name if o.parent else None)==parent and o.matrix_world==mat
kept=[o for o in own if ((o.type=='MESH' and visible(o)) or o.type=='EMPTY')]
allowed={o.name for o in kept if o.type=='MESH'}
excluded={o.name for o in own if o.type=='MESH' and o.name not in allowed}
anchor={"Angular crowned cockpit brow","Broad central exposed belly bell collar 0","Broad central exposed belly bell recessed throat","Lower-profile rear coupling pack 0","Lower-profile rear coupling pack 1","Lower-profile rear coupling pack 2","Visible amethyst growth assembly","Visible amethyst growth assembly.007"}
assert anchor<=allowed
assert "Broad sculpted thrust bell" in excluded
assert not [o.name for o in own if visible(o) and o.type not in ('EMPTY','MESH')]
for o in s.objects:o.select_set(False)
for o in kept:o.select_set(True)
vl.objects.active=root
f=p/"hiveframe-root-review.glb"
bpy.ops.export_scene.gltf(filepath=str(f),export_format='GLB',use_selection=True,use_visible=True,use_renderable=True,export_animations=True)
b=f.read_bytes();sz,ty=struct.unpack_from('<II',b,12);assert ty==0x4e4f534a
j=json.loads(b[20:20+sz]);nodes=j['nodes']
actual={n['name'] for n in nodes if 'mesh' in n}
assert actual==allowed, {'missing':allowed-actual,'extra':actual-allowed}
anim={nodes[ch['target']['node']]['name'] for clip in j['animations'] for ch in clip['channels'] if 'node' in ch['target']}
assert 'Bell_pitch' in anim and 'Bell_yaw' in anim and len(anim)==22
orig=bpy.data.collections['01 MYR-9 Hiveframe'];old={o.name for o in orig.all_objects if o.type=='MESH' and visible(o)}
assert len(old)==96 and old<actual and not anchor & old
record={'blender':bpy.app.version_string,'owned_meshes':sorted(actual),'omitted_by_prior_collection_filter':sorted(actual-old),'hidden_excluded':sorted(excluded),'positive_art_witnesses':sorted(anchor),'node_root':root.name,'animation_targets':sorted(anim),'animation_clip_count':len(j['animations']),'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'extras_count':len(actual-old),'converted_spline_witnesses':curve_names,'root_objects_by_type':dict(collections.Counter(o.type for o in own))}
(p/'manifest.json').write_text(json.dumps(record,indent=2)+'\n');print("VERIFIED",len(actual),len(old),len(excluded),len(anim),len(j['animations']),record['sha256'])
