import json,struct,math,collections,sys
d=memoryview(open(sys.argv[1],'rb').read())
n,ty=struct.unpack_from('<II',d,12);assert ty==0x4e4f534a
g=json.loads(bytes(d[20:20+n]))
b=d[28+n:]
i=next(i for i,m in enumerate(g['materials']) if m.get('name')=='Cobalt slate steel')
nodes=collections.defaultdict(list)
for node in g['nodes']:
 if 'mesh' in node:nodes[node['mesh']].append(node.get('name',''))
out=[]
for j,m in enumerate(g['meshes']):
 for p,prim in enumerate(m['primitives']):
  if prim.get('material')!=i:continue
  u=prim['attributes'].get('TEXCOORD_0')
  r=dict(mesh=j,primitive=p,nodes=nodes[j],uv=u)
  if u is not None:
   a=g['accessors'][u];v=g['bufferViews'][a['bufferView']];assert a['componentType']==5126 and a['type']=='VEC2'
   start=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',8)
   xy=[struct.unpack_from('<ff',b,start+stride*q) for q in range(a['count'])]
   r.update(vertices=len(xy),unique=len(set(xy)),withinUnit=sum(0<=x<=1 and 0<=y<=1 for x,y in xy),degenerateBounds=(len({x for x,y in xy})<2 or len({y for x,y in xy})<2))
  out.append(r)
answer=dict(images=len(g.get('images',[])),textures=len(g.get('textures',[])),clips=len(g.get('animations',[])),primitives=len(out),nodes=len(set(n for p in out for n in p['nodes'])),missingUV=sum(p['uv'] is None for p in out),degenerateUVBounds=sum(p.get('degenerateBounds',False) for p in out),material=g['materials'][i],uses=out)
open('uv.json','w').write(json.dumps(answer,indent=2)+'\n')
print(json.dumps({k:v for k,v in answer.items() if k!='uses'}))
