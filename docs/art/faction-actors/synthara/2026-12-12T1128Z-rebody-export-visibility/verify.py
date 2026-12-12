import bpy,json,struct,pathlib
from collections import Counter
from mathutils import Vector
p=pathlib.Path.cwd()
scene=bpy.context.scene
vl=bpy.context.view_layer
lc=vl.layer_collection.children['01 MYR-9 Hiveframe']
vl.active_layer_collection=lc
objects=list(lc.collection.all_objects)
scene.frame_set(1);bpy.context.view_layer.update()
shown={o.name for o in objects if o.type=='MESH' and not o.hide_render and not o.hide_get()}
hidden={o.name for o in objects if o.type=='MESH' and o.name not in shown}
r={}
for n,flags in [('unfiltered',{}),('renderable',{'use_renderable':True}),('visible_and_renderable',{'use_visible':True,'use_renderable':True})]:
 f=p/(n+'.glb')
 bpy.ops.export_scene.gltf(filepath=str(f),export_format='GLB',use_active_collection=True,use_active_collection_with_nested=True,export_animations=True,**flags)
 b=f.read_bytes()
 size,kind=struct.unpack_from('<II',b,12)
 assert kind==0x4e4f534a
 j=json.loads(b[20:20+size]); nodes=j.get('nodes',[])
 names={x.get('name') for x in nodes if 'mesh' in x}
 anim_targets={nodes[ch['target']['node']].get('name','') for a in j.get('animations',[]) for ch in a['channels'] if 'node'in ch['target']}
 r[n]={'glb_bytes':len(b),'mesh_nodes':len(names),'node_count':len(nodes),'animations':len(j.get('animations',[])),'materials':len(j.get('materials',[])),'hidden_mesh_exports':sorted(names&hidden),'shown_mesh_missing':sorted(shown-names),'inspection_nodes':sorted(set(x.get('name') for x in nodes)&{o.name for o in scene.objects if o not in objects}), 'legacy_bell': 'Broad sculpted thrust bell' in names,'animation_targets':sorted(anim_targets)}
 print(n,len(names),len(names&hidden),len(shown-names),len(anim_targets))
 print('HERO',sorted(q for q in names if 'ell' in q or 'Flower' in q or 'Cassette' in q)[:30])
res={'blender':bpy.app.version_string,'frame':1,'actor_collection':lc.name,'visible_meshes':len(shown),'hidden_meshes':len(hidden),'records':r}
(p/'checks.json').write_text(json.dumps(res,indent=2)+'\n')
