import bpy,struct,json,pathlib,hashlib
p=pathlib.Path.cwd()
root=bpy.data.objects['ActorRoot']; s=bpy.context.scene; s.frame_set(1)
own=[root,*root.children_recursive]
def vis(o):return not o.hide_render and not o.hide_get()
wanted={o.name for o in own if vis(o) and o.type in ('MESH','CURVE')}
visible_curves=[o for o in own if o.type=='CURVE' and vis(o)]
for o in s.objects:o.select_set(False)
for o in visible_curves:o.select_set(True)
if visible_curves:
 bpy.context.view_layer.objects.active=visible_curves[0]
 bpy.ops.object.convert(target='MESH')
for o in s.objects:o.select_set(False)
for o in [root,*root.children_recursive]:
 if o.type=='EMPTY' or o.name in wanted:o.select_set(True)
bpy.context.view_layer.objects.active=root
f=p/'bramble-review.glb'
bpy.ops.export_scene.gltf(filepath=str(f),export_format='GLB',use_selection=True,use_visible=True,use_renderable=True,export_animations=True)
b=f.read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);nodes=j['nodes'];actual={n['name'] for n in nodes if 'mesh' in n};assert actual==wanted,(wanted-actual,actual-wanted)
print('ANIMATIONS',[a['name'] for a in j.get('animations',[])])
audit={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'visible_meshes':len(wanted),'hidden_meshes':sorted(o.name for o in own if o.type=='MESH' and o.name not in wanted),'exported_mesh_names':sorted(wanted),'animations':[a['name'] for a in j.get('animations',[])],'images':len(j.get('images',[])),'materials':len(j.get('materials',[]))}
(p/'export-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
