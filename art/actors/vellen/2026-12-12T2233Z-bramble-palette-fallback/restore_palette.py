import bpy as b,struct,json
from pathlib import Path
d=Path('.')
src=d/'bramble-review.glb'
data=src.read_bytes();magic,ver,size,n,kind=struct.unpack_from('<4sIIII',data)
assert (magic,ver,size,kind)==(b'glTF',2,len(data),0x4e4f534a)
j=json.loads(data[20:20+n]); binchunk=data[20+n:]; repaired=[]
for gm in j['materials']:
 m=b.data.materials.get(gm['name'])
 if not m or not m.use_nodes:continue
 nodes=[v for v in m.node_tree.nodes if v.type=='BSDF_PRINCIPLED']
 if len(nodes)!=1 or not nodes[0].inputs['Base Color'].is_linked:continue
 p=gm.setdefault('pbrMetallicRoughness',{})
 if 'baseColorTexture' in p:continue
 old=p.get('baseColorFactor',[1,1,1,1])
 if old!=[1,1,1,1]:continue
 p['baseColorFactor']=list(m.diffuse_color)
 repaired.append({'name':m.name,'before':old,'after':p['baseColorFactor']})
assert repaired
js=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode()
js+=b' '*((-len(js))%4)
(d/'bramble-palette-preview.glb').write_bytes(struct.pack('<4sIIII',magic,ver,20+len(js)+len(binchunk),len(js),kind)+js+binchunk)
(d/'repaired-factors.json').write_text(json.dumps(repaired,indent=2)+'\n')

