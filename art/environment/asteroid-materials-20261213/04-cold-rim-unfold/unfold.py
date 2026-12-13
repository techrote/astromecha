"""Compare no-extra-sample UV candidates on authored cold rock. CPU albedo only."""
from collections import defaultdict
from pathlib import Path
import numpy as np,json,hashlib
from PIL import Image,ImageDraw
D=Path(__file__).parent
r=json.loads((D/'fixture.json').read_text())['split']
j=json.loads((D/'maps-manifest.json').read_text())
for n in ['cold-base.png','cold-fracture-base.png']:
 assert hashlib.sha256((D/n).read_bytes()).hexdigest()==j['files'][n]['sha256']
v=np.array(r['points']); f=r['faces']; cp=set(r['cap_faces']); e=defaultdict(list)
for i,row in enumerate(f):
 for a,b in zip(row,row[1:]+row[:1]):e[tuple(sorted((a,b)))].append(i)
rim=[edge for edge,sides in e.items() if len(sides)==2 and sum(k in cp for k in sides)==1]
vp={n for edge in rim for n in edge};p=v[np.array(f)]
N=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);N/=np.linalg.norm(N,axis=1)[:,None]
ax=np.argmax(abs(N),axis=1)
assert len(set(ax[list(cp)]))==1
axes=((1,2),(0,2),(0,1)); ca=int(ax[min(cp)]); base=[tri[:,axes[axis]]/1.5 for tri,axis in zip(p,ax)]
patch=[x.copy() for x in base]
work=defaultdict(list)
for edge in rim:
 i=next(i for i in e[edge] if i not in cp)
 work[i].append(edge)
def signed(A,B):return A[0]*B[1]-A[1]*B[0]
replaced=[]
for i,ed in sorted(work.items()):
 if len(ed)!=1:raise ValueError(f'Outside face {i} has multiple pinned edges: solve as polygon before trial')
 a,b=ed[0]; ia=f[i].index(a);ib=f[i].index(b);ic=3-ia-ib
 A3,B3,C3=v[a],v[b],v[f[i][ic]]
 axis=B3-A3;w=np.linalg.norm(axis);t=(C3-A3)@axis/(w*w)
 h=np.linalg.norm(C3-(A3+t*axis))
 qa,qb=v[[a,b]][:,axes[ca]]/1.5
 d=qb-qa; mag=np.linalg.norm(d); n=np.array([-d[1],d[0]])/mag
 old=base[i]
 orient=np.sign(signed(old[ib]-old[ia],old[ic]-old[ia]))
 patch[i][ia]=qa;patch[i][ib]=qb;patch[i][ic]=qa+t*d+orient*h*mag/w*n
 replaced.append(i)
A=np.asarray(Image.open(D/'cold-base.png').convert('RGB'),dtype=float)
B=np.asarray(Image.open(D/'cold-fracture-base.png').convert('RGB'),dtype=float)
def sample(T,q):
 z=(q%1)*512-.5
 ij=np.floor(z).astype(int)
 sm=z-ij
 a,b=np.moveaxis(ij,-1,0);s,t=np.moveaxis(sm,-1,0)
 return sum(w[:,None]*T[(b+j)%512,(a+i)%512] for i,j,w in [(0,0,(1-s)*(1-t)),(1,0,s*(1-t)),(0,1,(1-s)*t),(1,1,s*t)])
def score(uv):
 groups=defaultdict(list)
 for edge,sides in e.items():
  if len(sides)!=2:continue
  i,k=sides
  t=np.linspace(0,1,17)[1:-1,None]
  a,b=edge
  E=[uv[tq][f[tq].index(a)]*(1-t)+uv[tq][f[tq].index(b)]*t for tq in sides]
  label='cap edge' if edge in rim else 'other edge'
  groups[(label,'phase-only')].extend(np.abs(sample(A,E[0])-sample(A,E[1])).mean(axis=1))
  groups[(label,'authored')].extend(np.abs(sample(B if i in cp else A,E[0])-sample(B if k in cp else A,E[1])).mean(axis=1))
 def stats(q):return {'n':len(q),'mean':round(float(np.mean(q)),4),'p95':round(float(np.percentile(q,95)),4)}
 return {' / '.join(k):stats(r) for k,r in sorted(groups.items())}
def distort(k,uv):
 p0,p1,p2=p[k];t=p1-p0;t/=np.linalg.norm(t);bt=np.cross(N[k],t)
 edge=np.array([[(p1-p0)@t,(p2-p0)@t],[(p1-p0)@bt,(p2-p0)@bt]])
 u=uv[k]; M=np.array([u[1]-u[0],u[2]-u[0]]).T@np.linalg.inv(edge)
 return np.linalg.svd(M,compute_uv=False),np.linalg.det(M)
d=[]
for i in replaced:
 x,a=distort(i,base);y,b=distort(i,patch)
 d.append(dict(face=i,axis=int(ax[i]),area_ratio=round(abs(float(b/a)),5),dominant_texel_scale_ratio=round(float(y[0]/x[0]),5),minor_texel_scale_ratio=round(float(y[1]/x[1]),5),mirrored=bool(a*b<0)))
out={'mesh_faces':len(f),'cap_edge_count':len(rim),'boundary_vertices':len(vp),'touched_faces':len(replaced),'baseline':score(base),'unfolded_rim_uv':score(patch),'distortion_relative_to_base':d}
out['per_face_uv_candidate']={str(i):patch[i].round(9).tolist() for i in replaced}
(D/'cold-unfold-probe.json').write_text(json.dumps(out,indent=2)+'\n')
img=Image.new('RGB',(910,275),(23,31,41));g=ImageDraw.Draw(img)
g.text((18,10),'COLD CRUST / p95 RGB8 STEP / SAME ALBEDO ON BOTH SIDES',fill=(231,240,251))
for i,(key,label,bg) in enumerate([('baseline','Face UV',(217,148,80)),('unfolded_rim_uv','Winding-preserving unfold',(89,187,196))]):
 for ix,e in enumerate(['cap edge','other edge']):
  y=56+44*(2*i+ix);x=out[key][e+' / phase-only']['p95']
  g.text((20,y),label+' / '+e,fill=(206,221,236));g.rectangle((270,y-6,270+max(2,10*x),y+13),fill=bg);g.text((279+10*x,y),str(x),fill=(232,238,246))
g.text((20,249),'Analytic texture-only witness, not render or performance evidence.',fill=(174,190,213))
img.save(D/'unfold-probe-proof.jpg',quality=87)
print(json.dumps({**out,'distortion_relative_to_base':{'min_area':min(q['area_ratio'] for q in d),'max_area':max(q['area_ratio'] for q in d),'mirrored_faces':sum(q['mirrored'] for q in d)}},indent=2))
