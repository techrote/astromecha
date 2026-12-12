import json,struct,hashlib
from pathlib import Path
import numpy as np
p=Path('hiveframe.glb'); src=p.read_bytes();out=bytearray(src)
size,tag=struct.unpack_from('<I4s',src,12);assert tag==b'JSON'
j=json.loads(src[20:20+size]);offset=20+size
n,k=struct.unpack_from('<I4s',src,offset);assert k==b'BIN\0' and n==len(src)-offset-8
anim=next(a for a in j['animations'] if a['name']=='Bell_yaw_travel')
assert len(anim['channels'])==1
c=anim['channels'][0];assert c['target']['path']=='rotation' and j['nodes'][c['target']['node']]['name']=='Bell_yaw'
ch=anim['samplers'][c['sampler']];assert ch.get('interpolation','LINEAR')=='LINEAR'
num=ch['output'];assert sum(x.get('output')==num for a in j['animations'] for x in a['samplers'])==1
assert all(num not in [p.get('indices'),*p['attributes'].values()] for m in j['meshes'] for p in m['primitives'])
a=j['accessors'][num];v=j['bufferViews'][a['bufferView']]
assert a.get('sparse') is None and a['componentType']==5126 and a['type']=='VEC4' and v['buffer']==0 and v.get('byteStride',16)==16
start=offset+8+v.get('byteOffset',0)+a.get('byteOffset',0); end=start+16*a['count']
assert start>=offset+8 and end<=len(out)
q=np.frombuffer(src[start:end],dtype='<f4').reshape(-1,4).astype(float)
q/=np.linalg.norm(q,axis=1)[:,None]
base=q[0]
factor=.25
for i,x in enumerate(q):
 d=float(base@x)
 if d<0:x=-x;d=-d
 theta=np.arccos(np.clip(d,-1,1))
 q[i]=base if theta<1e-7 else (np.sin((1-factor)*theta)*base+np.sin(factor*theta)*x)/np.sin(theta)
out[start:end]=q.astype('<f4').tobytes()
assert src[:start]==out[:start] and src[end:]==out[end:]
Path('hiveframe-quarter-yaw.glb').write_bytes(out)
r=dict(accessor_id=num,quaternion_keys=a['count'],byte_window=[start,end],bytes_changed=sum(i!=k for i,k in zip(src,out)),source_sha256=hashlib.sha256(src).hexdigest(),output_sha256=hashlib.sha256(out).hexdigest(),file_bytes=len(out))
Path('patch.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
