import math,struct,hashlib,json,io,copy
from pathlib import Path
from PIL import Image
data=Path('donor.glb').read_bytes()
assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()=='25293e9358b34eff5550c1d4cf3b37db92066ec1'
n,tag=struct.unpack_from('<II',data,12);assert tag==0x4e4f534a
d=json.loads(data[20:20+n]);n0,t0=struct.unpack_from('<II',data,20+n);assert t0==0x004e4942
buf=bytearray(data[28+n:28+n+n0]);original=bytes(buf);before=copy.deepcopy(d)
mi=next(x['mesh'] for x in d['nodes'] if x.get('name')=='Bolt-on deep slate side armour')
p=d['meshes'][mi]['primitives'][0]
def vectors(k):
 a=d['accessors'][p['attributes'][k]];v=d['bufferViews'][a['bufferView']]
 return [struct.unpack_from('<fff',buf,v.get('byteOffset',0)+a.get('byteOffset',0)+i*v.get('byteStride',12)) for i in range(a['count'])]
v=vectors('POSITION');norm=vectors('NORMAL')
lo=[min(q[i] for q in v) for i in range(3)];hi=[max(q[i] for q in v) for i in range(3)]
uv=[]; counts=[0]*3
for q,normal in zip(v,norm):
 axis=max(range(3),key=lambda i:abs(normal[i]));counts[axis]+=1
 j,k=[i for i in range(3) if i!=axis];sgn=int(normal[axis]>0)
 u0=.06+.88*(q[j]-lo[j])/(hi[j]-lo[j]);v0=.06+.88*(q[k]-lo[k])/(hi[k]-lo[k])
 uv.extend(((axis+u0)/3,(sgn+v0)/2))
def view(b,target=None):
 buf.extend(b'\0'*(-len(buf)%4));values=dict(buffer=0,byteOffset=len(buf),byteLength=len(b));buf.extend(b)
 if target:values['target']=target
 a=len(d['bufferViews']);d['bufferViews'].append(values);return a
i=view(struct.pack('<'+'f'*len(uv),*uv),34962)
p['attributes']['TEXCOORD_0']=len(d['accessors']);d['accessors'].append(dict(bufferView=i,componentType=5126,count=len(v),type='VEC2'))
m=copy.deepcopy(d['materials'][p['material']]);m['name']='Cobalt slate steel | armour weathering study';q=m['pbrMetallicRoughness']
q['roughnessFactor']=1.0;q['metallicRoughnessTexture']={'index':0};p['material']=len(d['materials']);d['materials'].append(m)
w,h=192,128;im=Image.new('RGB',(w,h));px=im.load()
for y in range(h):
 for x in range(w):
  a=x%64;z=y%64
  band=math.sin(a*.17+z*.08)*math.sin(a*.087-z*.16)
  scuff=max(0,math.sin(z*.65+a*.068)-.91)*min(1,max(0,math.cos(a*.21-z*.3)+.5))
  t=.425+.095*band+.035*math.sin(a*1.9+z*.37)+1.25*scuff
  px[x,y]=(255,round(255*min(.62,max(.27,t))),255)
im.save('roughness.png')
img=view(Path('roughness.png').read_bytes())
assert not d.get('textures') and not d.get('images')
d['images']=[dict(name='Packed slate roughness, green only',mimeType='image/png',bufferView=img)]
d['textures']=[dict(source=0)]
buf.extend(b'\0'*(-len(buf)%4));d['buffers'][0]['byteLength']=len(buf)
assert before['nodes']==d['nodes'] and before['animations']==d['animations'] and original==buf[:len(original)]
assert all(m==n for j,(m,n) in enumerate(zip(before['meshes'],d['meshes'])) if j!=mi)
encoded=json.dumps(d,separators=(',',':')).encode();encoded+=b' '*(-len(encoded)%4)
Path('bramble-one-panel.glb').write_bytes(struct.pack('<III',0x46546c67,2,28+len(encoded)+len(buf))+struct.pack('<II',len(encoded),0x4e4f534a)+encoded+struct.pack('<II',len(buf),0x004e4942)+buf)
print('Preserved',len(d['nodes']),'nodes',len(d['animations']),'clips; panel vertices',len(v),'axis counts',counts,'packed image',im.size)
