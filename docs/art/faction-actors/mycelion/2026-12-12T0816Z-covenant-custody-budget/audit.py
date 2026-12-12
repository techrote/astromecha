import struct,json,sys
from pathlib import Path
b=Path(sys.argv[1]).read_bytes()
assert b[:4]==b'glTF'
n=struct.unpack_from('<I',b,12)[0]
g=json.loads(b[20:20+n])
rows=g['nodes'];meshes=g['meshes'];acc=g['accessors'];root=next(i for i,r in enumerate(rows) if r.get('name')=='ActorRoot')
def desc(i):return [i]+[k for c in rows[i].get('children',[]) for k in desc(c)]
root_all=set(desc(root)); assert len(root_all)==len(desc(root))
def sums(indices):
 r=[p for i in indices if 'mesh' in rows[i] for p in meshes[rows[i]['mesh']]['primitives']]
 return dict(meshes=sum('mesh' in rows[i] for i in indices),surfaces=len(r),triangles=sum(acc[p['indices']]['count']//3 for p in r))
parts={i for i in root_all if rows[i].get('name','').startswith('Detach_')}
own={}
for i in parts:
 for k in desc(i):
  if len(desc(k))==0:raise ValueError()
  if k==i or 'mesh' not in rows[k]:continue
  if k in own:raise ValueError('nested detach mesh needs nearest-root accounting')
  own[k]=i
core=root_all-set(own)
rec=dict(intact=sums(root_all),stripped=sums(core),detached={rows[i]['name']:sums([k for k,v in own.items() if v==i]) for i in sorted(parts)},material_names=[m.get('name') for m in g.get('materials',[])],embedded_buffer=len(g['buffers']),extensions=g.get('extensionsUsed',[]))
animated={c['target']['node'] for a in g.get('animations',[]) for c in a['channels']}
parent={j:i for i,n in enumerate(rows) for j in n.get('children',[])}
def carrier(i):
 while i not in animated and i not in parts and i!=root:
  i=parent[i]
 return i
def lower_bound(nodes):
 return len({(carrier(i),p.get('material',-1)) for i in nodes if 'mesh' in rows[i] for p in meshes[rows[i]['mesh']]['primitives']})
rec['candidate_surface_floor_rigid_exact_by_key']=lower_bound(root_all)
rec['candidate_core_floor_rigid_exact_by_key']=lower_bound(core)
rec['cluster_detail_floor']={rows[i]['name']:lower_bound([k for k,v in own.items() if v==i]) for i in sorted(parts) if rows[i]['name'].startswith('Detach_Cluster_')}
assert rec['intact']['meshes']==153
assert sum(v['meshes'] for v in rec['detached'].values())+rec['stripped']['meshes']==rec['intact']['meshes']
print(json.dumps(rec,indent=2))
