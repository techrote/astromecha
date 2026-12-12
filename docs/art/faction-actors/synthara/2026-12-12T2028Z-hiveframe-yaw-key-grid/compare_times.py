import json,struct
from pathlib import Path
import numpy as np
def raw(path):
 f=Path(path+'.glb').read_bytes()
 n,j=struct.unpack_from('<I4s',f,12);assert j==b'JSON'
 obj=json.loads(f[20:20+n]);bin_at=28+n
 anim=next(k for k in obj['animations'] if k['name']=='Bell_yaw_travel')
 ch=anim['channels'][0];assert obj['nodes'][ch['target']['node']]['name']=='Bell_yaw'
 s=anim['samplers'][ch['sampler']];assert s.get('interpolation','LINEAR')=='LINEAR'
 def floats(k,n):
  a=obj['accessors'][s[k]];v=obj['bufferViews'][a['bufferView']]
  assert a['componentType']==5126 and v.get('byteStride',4*n)==4*n and not a.get('sparse')
  off=bin_at+a.get('byteOffset',0)+v.get('byteOffset',0)
  return np.frombuffer(f,dtype='<f4',offset=off,count=a['count']*n).reshape(-1,n).astype(float)
 return np.hstack((floats('input',1),floats('output',4)))
engine={}
for line in Path('keys.log').read_text().splitlines():
 if line.startswith('{'):
  row=json.loads(line)
  if row['track'].endswith('/Bell_yaw'):engine[row['asset']]=np.asarray(row['keys'])
def yaw(a):
 assert np.max(np.abs(a[:,[1,3]]))<1e-7
 return a[:,0],np.degrees(np.unwrap(2*np.arctan2(a[:,2],a[:,4])))
r={k:yaw(raw(k)) for k in ('control','quarter')}
g={k:yaw(engine[k]) for k in ('control','quarter')}
assert np.array_equal(r['control'][0],r['quarter'][0])
start=max(*(v[0][0] for v in r.values()),*(v[0][0] for v in g.values()))
stop=min(*(v[0][-1] for v in r.values()),*(v[0][-1] for v in g.values()))
grid=np.linspace(start,stop,10001)
ri={k:np.interp(grid,*v) for k,v in r.items()}
gi={k:np.interp(grid,*v) for k,v in g.items()}
diff=gi['quarter']-.25*gi['control']; raw_diff=ri['quarter']-.25*ri['control']
same=set(np.round(g['control'][0]*90_000).astype(int))&set(np.round(g['quarter'][0]*90_000).astype(int))
j=dict(raw_keys={k:len(v[0]) for k,v in r.items()},godot_keys={k:len(v[0]) for k,v in g.items()},
    imported_shared_times=len(same),comparison_interval=[float(start),float(stop)],samples=len(grid),
    raw_quarter_max_degrees=float(np.max(np.abs(raw_diff))),
    imported_quarter_max_degrees=float(np.max(np.abs(diff))),
    imported_quarter_worst_seconds=float(grid[np.argmax(np.abs(diff))]),
    raw_vs_imported_max_degrees={k:float(np.max(np.abs(ri[k]-gi[k]))) for k in r},
    first_five_import_times={k:v[0][:5].tolist() for k,v in g.items()})
assert j['raw_quarter_max_degrees']<.00001 and len(same)<len(g['quarter'][0]) and j['imported_quarter_max_degrees']>.01
Path('qc.json').write_text(json.dumps(j,indent=2)+'\n')
print(j)
