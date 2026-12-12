import bpy,collections,json,struct
from pathlib import Path
root=bpy.data.objects['ActorRoot']; own=[root,*root.children_recursive]
visible=[o for o in own if o.type in ('MESH','CURVE') and not o.hide_render and not o.hide_get()]
use=collections.Counter(m.name for o in visible for m in o.data.materials if m)
b=Path('hiveframe-root-review.glb').read_bytes();j=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]]); out={m['name']:m for m in j['materials']}
rows=[]
for name,n in use.most_common():
 m=bpy.data.materials[name]; bs=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None) if m.use_nodes else None
 data={}
 if bs:
  for k in ['Base Color','Roughness','Metallic','Normal','Emission Color']:
   if k not in bs.inputs:continue
   s=bs.inputs[k]; d=s.default_value; data[k]={'links':[l.from_node.bl_idname for l in s.links],'default':list(d) if hasattr(d,'__len__') else d}
 rows.append({'material':name,'slots':n,'source':data,'gltf':out.get(name)})
Path('materials.json').write_text(json.dumps({'visible':len(visible),'rows':rows,'gltf_images':len(j.get('images',[]))},indent=2)+'\n')
