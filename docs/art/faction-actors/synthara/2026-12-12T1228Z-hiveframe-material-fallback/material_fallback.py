import json, struct, sys
from pathlib import Path
audit, src, dest=map(Path,sys.argv[1:])
b=src.read_bytes(); n,t=struct.unpack_from('<II',b,12)
assert t==0x4e4f534a
g=json.loads(b[20:20+n]);tail=b[20+n:]
rules={}
for row in json.loads(audit.read_text())['rows']:
 c=row['source'].get('Base Color')
 if c and c['links']:
  rules[row['material']]=c['default']
assert len(rules)==5
for m in g['materials']:
 if m['name'] not in rules: continue
 p=m.setdefault('pbrMetallicRoughness',{})
 assert 'baseColorFactor' not in p and 'baseColorTexture' not in p
 p['baseColorFactor']=rules.pop(m['name'])
assert not rules
j=json.dumps(g,ensure_ascii=True,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
dest.write_bytes(struct.pack('<4sIIII',b'glTF',2,20+len(j)+len(tail),len(j),t)+j+tail)
