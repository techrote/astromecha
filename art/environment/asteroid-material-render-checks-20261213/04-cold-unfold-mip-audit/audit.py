"""Exact remap hold audit: numerical mip proxy, not Godot output."""
from itertools import combinations
from pathlib import Path
import numpy as np
import hashlib,json,csv
from PIL import Image,ImageDraw
p=Path(__file__).parent
loads=lambda f:json.loads((p/f).read_text())
def sha(f):return hashlib.sha256((p/f).read_bytes()).hexdigest()
names=['cold-base.png','cold-fracture-base.png']
manifest=loads('maps-manifest.json')
assert all(sha(n)==manifest['files'][n]['sha256'] for n in names)
src=loads('fixture.json')['split']; old=loads('cold-unfold-probe.json')
v=np.array(src['points']); f=np.array(src['faces']); V=v[f]; C=set(src['cap_faces'])
major=np.abs(np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0])).argmax(1)
dims=((1,2),(0,2),(0,1)); U=np.array([verts[:,dims[d]]/1.5 for verts,d in zip(V,major)]); W=U.copy()
updates={int(k):x for k,x in old['per_face_uv_candidate'].items()};assert len(updates)==16
for k,x in updates.items():W[k]=x
def oriented(U):
 a,b=U[:,1]-U[:,0],U[:,2]-U[:,0]; return a[:,0]*b[:,1]-a[:,1]*b[:,0]
j0,j1=oriented(U),oriented(W);assert np.all(j0*j1>0)
e={}
for i,tri in enumerate(f):
 for a,b in combinations(sorted(tri),2):e.setdefault((a,b),[]).append(i)
T=np.linspace(0,1,17)[1:-1,None]
def uv(U,k,a,b):
 coords=U[k]; ids=list(f[k]); return (1-T)*coords[ids.index(a)]+T*coords[ids.index(b)]
def from_srgb(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def to_srgb(x):return np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)*255.
inputs=[from_srgb(np.asarray(Image.open(p/n).convert('RGB'))/255.) for n in names]
def sample(A,q):
 n=A.shape[0]; xy=(q%1)*n-.5; ij=np.floor(xy).astype(int); xf,yf=(xy-ij).T;x,y=ij.T
 return to_srgb(sum(w[:,None]*A[(y+j)%n,(x+i)%n] for i,j,w in [(0,0,(1-xf)*(1-yf)),(1,0,xf*(1-yf)),(0,1,(1-xf)*yf),(1,1,xf*yf)]))
def p95(x):return float(np.percentile(x,95))
def stats(before,after):return [round(p95(np.concatenate(g)),4) for g in (before,after)]
rows=[]; summaries={}
for n in [512,128,32]:
 k=512//n; A,B=[x.reshape(n,k,n,k,3).mean((1,3)) for x in inputs]; groups={}
 for (a,b),ii in sorted(e.items()):
  if len(ii)!=2:continue
  i,j=ii; cap=(i in C)!=(j in C); touched=i in updates or j in updates
  group='rim' if cap else 'touched-neighbor' if touched else 'untouched'
  materials=('phase','authored') if cap else ('authored',)
  for mode in materials:
   colors=(A,A) if mode=='phase' else (B if i in C else A,B if j in C else A)
   a0,a1=(np.abs(sample(colors[0],uv(u,i,a,b))-sample(colors[1],uv(u,j,a,b))).mean(1) for u in (U,W))
   groups.setdefault(group+'/'+mode,[]).append((a0,a1))
   rows.append([n,group,mode,a,b,i,j,round(p95(a0),4),round(p95(a1),4),round(p95(a1)-p95(a0),4)])
 summaries[n]={label:{'edge_count':len(g),'aggregate_p95_stock_unfold':stats(*zip(*g)),'edges_p95_worse_by_5':sum(p95(y)-p95(x)>5 for x,y in g),'edges_p95_better_by_5':sum(p95(x)-p95(y)>5 for x,y in g)} for label,g in groups.items()}
with (p/'per-edge.csv').open('w') as out:
 w=csv.writer(out);w.writerow(['mip_size','class','material_mode','vertex_a','vertex_b','face_a','face_b','stock_p95','unfold_p95','delta']);w.writerows(rows)
summary={'input_sha256':{i:sha(i) for i in names+['fixture.json','maps-manifest.json','cold-unfold-probe.json']},'updated_faces':len(updates),'negative_jacobian_changes':int(sum(j0*j1<0)),'absolute_area_ratio_on_updated':[round(float(fn(abs(j1/j0)[list(updates)])),6) for fn in [min,max]],'mips':summaries}
(p/'report.json').write_text(json.dumps(summary,indent=2)+'\n')
im=Image.new('RGB',(920,396),(21,29,40));dr=ImageDraw.Draw(im)
dr.text((18,12),'COLD CRUST / EXACT RIM UNFOLD / ANALYTIC ALBEDO',fill=(240,242,250))
for l,(n,g) in enumerate(summaries.items()):
 for j,(tag,label) in enumerate([('rim/authored','Fracture rim'),('touched-neighbor/authored','Adjacent hull edges')]):
  y=48+l*102+j*43;q=g[tag]['aggregate_p95_stock_unfold']
  dr.text((18,y),f'{n:3}px  {label}',fill='white')
  for idx,(x,c) in enumerate(zip(q,[(191,133,81),(77,182,188)])):
   yy=y+idx*14;dr.rectangle((255,yy,255+x*6,yy+10),fill=c);dr.text((264+x*6,yy-1),str(x),fill='white')
dr.text((18,370),'Stock (orange), unfold (cyan). No engine or camera capture.',fill=(177,194,212))
im.save(p/'mip-edge-chart.jpg',quality=90,optimize=True)
print(json.dumps(summary,indent=2))
