"""Bounded one-hop stitch with exact cut pins and tile-aware exterior seams."""
from pathlib import Path
exec(compile(Path('mip-oracle.py').read_text().split('rows=[]; summaries={}')[0], 'mip-oracle.py', 'exec'))
re=np.array([sorted(list(k)) for k,ii in e.items() if len(ii)==2 and sum(i in C for i in ii)==1])
cut={tuple(x) for x in re}
rim={next(i for i in e[tuple(x)] if i not in C) for x in re}
band=rim|{k for ii in e.values() if len(ii)==2 and any(j in rim for j in ii) for k in ii if k not in C}
prior=U.copy()
for i in rim:prior[i]=W[i]
pins={}
for edge in cut:
 fa=next(i for i in e[edge] if i in rim); cp=next(i for i in e[edge] if i in C)
 for v0 in edge:
  j=list(f[fa]).index(v0); c=list(f[cp]).index(v0)
  pins[(fa,j)]=U[cp,c]
  prior[fa,j]=U[cp,c]
key=[(i,j) for i in sorted(band) for j in range(3) if (i,j) not in pins]
ix={x:i for i,x in enumerate(key)}
def fit(mix,lam,mode):
 q=U.copy()
 for k,val in pins.items():q[k]=val
 ref=prior if mode=='unfold' else U
 A,B=[],[]
 def put(strength,terms,want):
  row=np.zeros(len(key)); b=np.array(want, dtype=float)
  for k,sgn in terms:
   if k in ix:row[ix[k]]+=sgn
   else:b-=sgn*q[k]
  if np.any(row):
   A.append(row*strength);B.append(b*strength)
 for ed,ii in e.items():
  if len(ii)!=2 or ed in cut or any(i in C for i in ii) or not any(i in band for i in ii):continue
  i,j=ii
  # Choose ONE nearest repeat-period shift per edge, never different wraps at endpoints.
  K=[(i,list(f[i]).index(x)) for x in ed]; L=[(j,list(f[j]).index(x)) for x in ed]
  shift=np.round(np.mean([ref[k]-ref[l] for k,l in zip(K,L)],axis=0))
  for k,l in zip(K,L):put(mix if i in band and j in band else 1.,[(k,1),(l,-1)],shift)
 for k in key:put(lam,[(k,1)],prior[k])
 x=np.linalg.lstsq(A,B,rcond=None)[0]
 for k,i in ix.items():q[k]=x[i]
 return q
# Keep exact hard cut pins even while taking smaller UV updates.
sc=U.copy()
for i in rim:sc[i]=prior[i]
matrices={}
for n in [512,128,32]:
 k=512//n
 matrices[n]=[a.reshape(n,k,n,k,3).mean((1,3)) for a in inputs]
def runq(q):
 z={}
 for n,(A,B) in matrices.items():
  grp={'rim_phase':[],'rim_authored':[],'all_other':[],'band_exterior':[]}
  for ed,dd in e.items():
   if len(dd)!=2:continue
   i,j=dd; ab,cd=(uv(q,k,*ed) for k in (i,j))
   r=np.abs(sample(B if i in C else A,ab)-sample(B if j in C else A,cd)).mean(1)
   if ed in cut:
    grp['rim_phase'].extend(np.abs(sample(A,ab)-sample(A,cd)).mean(1))
    grp['rim_authored'].extend(r)
   else:
    grp['all_other'].extend(r)
    if i not in C and j not in C and any(k in band for k in dd):grp['band_exterior'].extend(r)
  z[n]={k:round(p95(x),4) for k,x in grp.items()}
 return z
base=runq(U); orig=runq(sc)
trials=[]; best=None; passn=0
for mode in ['stock','unfold']:
 for mx in [.25,1.,4.]:
  for lam in [.12,.45,1.,3.]:
   full=fit(mx,lam,mode)
   for step in [.125,.25,.5,.75,1.]:
    q=sc+(full-sc)*step
    area=oriented(q)/oriented(U)
    ok=(min(area)>=.5 and max(area)<=2.)
    record=dict(mode=mode,internal_edge_weight=mx,regularization=lam,step=step,area_range=[float(min(area)),float(max(area))],winding_flip_count=int(sum(area<=0)))
    if ok:
     S=runq(q);record['mips']=S
     guard=max((S[n][k]-base[n][k]) for n in S for k in ['all_other','band_exterior'])
     record['max_exterior_p95_excess']=round(guard,4)
     record['passes']=guard<=0 and all(S[n]['rim_phase']<.01 and S[n]['rim_authored']<base[n]['rim_authored'] for n in S)
     passn+=record['passes']
     if best is None or guard<best[0]:best=(guard,record,q.copy())
    trials.append(record)
assert np.array_equal(U[list(C)],sc[list(C)])
out=dict(fixture_triangles=len(f),rim_faces=sorted(rim),connected_band_faces=sorted(band),n_uv_pins=len(pins),stock=base,local_unfold=orig,fitted_trials=len(trials),area_feasible_trials=sum('mips' in r for r in trials),all_gate_passes=passn,best=best[1],all_results=trials)
out['held_best_uv']={str(i):best[2][i].round(9).tolist() for i in band}
Path('connected-result.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ['all_results','held_best_uv']},indent=2))
