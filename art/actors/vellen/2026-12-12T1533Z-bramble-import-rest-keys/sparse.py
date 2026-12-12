import sys,json,math,struct,hashlib
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes(); assert raw[:4]==b'glTF'
j,t=struct.unpack_from('<I4s',raw,12);assert t==b'JSON';o=20+j; bin_sz,typ=struct.unpack_from('<I4s',raw,o);assert typ==b'BIN\x00'
payload=raw[o+8:o+8+bin_sz]; assert len(payload)==bin_sz
d=json.loads(raw[20:o]);nodes=d['nodes']
def unit(x):
 l=math.sqrt(sum(v*v for v in x));return [v/l for v in x]
def exact_rest(c,s):
 target=c['target']
 if target['path']!='rotation' or s.get('interpolation','LINEAR') not in ['LINEAR','STEP']:return False
 a=d['accessors'][s['output']]
 if a.get('sparse') or a['type']!='VEC4' or a['componentType']!=5126 or a.get('normalized'):return False
 v=d['bufferViews'][a['bufferView']];assert v['buffer']==0
 q=unit(nodes[target['node']].get('rotation',[0,0,0,1]))
 for idx in range(a['count']):
  u=unit(struct.unpack_from('<4f',payload,v.get('byteOffset',0)+a.get('byteOffset',0)+idx*v.get('byteStride',16)))
  if min(max(abs(a-b) for a,b in zip(u,q)),max(abs(a+b) for a,b in zip(u,q)))>1e-6:return False
 return True
report=[]
for a in d['animations']:
 cs=a['channels'];ss=a['samplers'];keep=[c for c in cs if not exact_rest(c,ss[c['sampler']])];assert len(keep)>0
 # Leave sampler/accessor arrays untouched. This is channel ownership, not mesh repacking.
 a['channels']=keep;report.append(dict(clip=a['name'],before=len(cs),after=len(keep)))
jout=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode();jout+=b' '*(-len(jout)%4)
result=struct.pack('<4sII',b'glTF',2,12+8+len(jout)+8+len(payload))+struct.pack('<I4s',len(jout),b'JSON')+jout+struct.pack('<I4s',len(payload),b'BIN\x00')+payload
Path(sys.argv[2]).write_bytes(result)
print(json.dumps(dict(bin_sha256=hashlib.sha256(payload).hexdigest(),channels=report),indent=2))
