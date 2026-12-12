import bpy as b, json, struct, hashlib
from pathlib import Path
s=b.context.scene;s.frame_set(1)
actor=b.data.objects['ActorRoot'];allnodes=[actor]+list(actor.children_recursive)
vis=[o for o in allnodes if not o.hide_render and o.type in {'MESH','CURVE','EMPTY','ARMATURE'}]
for o in b.context.view_layer.objects:o.select_set(False)
converted=[]
for o in vis:
 o.hide_set(False)
 if o.type=='CURVE':
  o.select_set(True);b.context.view_layer.objects.active=o;b.ops.object.convert(target='MESH');o.select_set(False);converted.append(o.name)
for o in vis:o.select_set(True)
actors_before={a.name for a in b.data.actions}
b.ops.export_scene.gltf(filepath=str(Path('hiveframe-compact-review.glb').resolve()),export_format='GLB',use_selection=True,export_animations=True)
p=Path('hiveframe-compact-review.glb');bb=p.read_bytes();n=struct.unpack_from('<I',bb,12)[0];g=json.loads(bb[20:n+20])
expected={o.name for o in vis if o.type=='MESH'}
nodes={x['name'] for x in g['nodes'] if 'mesh' in x}
assert expected==nodes,(expected-nodes,nodes-expected)
prior={o.name for o in b.data.objects}
for i,o in enumerate(list(s.objects)):
 if o.type not in ('LIGHT','CAMERA'):
  o.name='src_'+str(i)+'_'+o.name;o.hide_render=True
prior={o.as_pointer() for o in b.data.objects}
b.ops.import_scene.gltf(filepath=str(p.resolve())); re=[o for o in b.data.objects if o.as_pointer() not in prior]
assert len([o for o in re if o.type=='MESH'])==len(nodes)
data=dict(visible_meshes=len(expected),reimport_meshes=len([o for o in re if o.type=='MESH']),converted_curves=len(converted),action_names_in_blend=sorted(actors_before),glb_actions=[a.get('name') for a in g.get('animations',[])],sha256=hashlib.sha256(bb).hexdigest(),bytes=len(bb),glb_material_records=len(g['materials']))
Path('export-qc.json').write_text(json.dumps(data,indent=2)+'\n');print(data)
