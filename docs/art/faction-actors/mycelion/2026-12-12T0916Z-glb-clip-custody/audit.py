import hashlib,struct,json,sys
from collections import Counter
def digest(b):return hashlib.sha256(b).hexdigest()
def probe(f):
 b=open(f,'rb').read()
 magic,v,size,n,kind=struct.unpack_from('<4s4I',b)
 assert (magic,v,size,kind)==(b'glTF',2,len(b),0x4e4f534a)
 g=json.loads(b[20:20+n]); data=b[28+n:]
 nodes=g['nodes']; p={}
 for i,o in enumerate(nodes):
  for c in o.get('children',[]):
   assert c not in p
   p[c]=i
 def owner(i):
  while i in p:
   if nodes[i]['name'].startswith('Detach_'):return nodes[i]['name']
   i=p[i]
  return 'retained'
 def acc(i):
  a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]
  assert 'sparse' not in a and 'byteStride' not in v and a['componentType']==5126
  pos=v.get('byteOffset',0)+a.get('byteOffset',0)
  width={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
  return (a['type'],a['count'],digest(data[pos:pos+4*width*a['count']]))
 anim={}
 for clip in g.get('animations',[]):
  for x in clip['channels']:
   s=clip['samplers'][x['sampler']]; target=x['target']; n=target['node']
   k=(clip.get('name'),nodes[n]['name'],target['path'])
   assert k not in anim
   anim[k]=(owner(n),s.get('interpolation','LINEAR'),acc(s['input']),acc(s['output']))
 counts=Counter()
 for i,n in enumerate(nodes):
  if 'mesh' in n:counts[owner(i)] += len(g['meshes'][n['mesh']]['primitives'])
 return digest(b),anim,dict(counts)
sa,aa,ca=probe(sys.argv[1]);sb,ab,cb=probe(sys.argv[2])
mismatch=[k for k in aa.keys()|ab.keys() if aa.get(k)!=ab.get(k)]
assert not mismatch,mismatch
assert ca.keys()==cb.keys()
delta={k:ca[k]-cb[k] for k in ca if ca[k]!=cb[k]}
print('delta',delta)
assert delta=={'Detach_Cluster_01':8},delta
# Force a single false ownership and verify channel comparison rejects it.
negative=dict(ab); k=next(k for k,v in ab.items() if v[0]=='Detach_Cluster_01')
negative[k]=('retained',*negative[k][1:])
assert [x for x in aa if aa[x]!=negative[x]]==[k]
print(json.dumps({'original_sha256':sa,'batched_sha256':sb,'clips':len({k[0] for k in aa}),'exact_channels':len(aa),'original_primitives':ca,'batched_primitives':cb,'negative_channel':k},indent=2))
