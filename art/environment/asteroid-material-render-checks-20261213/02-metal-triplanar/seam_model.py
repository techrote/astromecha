"""Analytic RGB8 material phase test, not a simulation of Godot normal blending."""
import numpy as np
from PIL import Image, ImageDraw
from pathlib import Path
from collections import defaultdict
import json, hashlib
p=Path(__file__).parent
meta=json.loads((p/'maps-manifest.json').read_text())
for file,o in meta['files'].items():
 if 'micro' not in file: assert hashlib.sha256((p/file).read_bytes()).hexdigest()==o['sha256']
def im(n):return np.asarray(Image.open(p/n).convert('RGB'),dtype=np.float32)
rock=im('breccia-base.png')
fresh=im('breccia-fracture-base.png')
data=json.loads((p/'fixture.json').read_text())
axes=((1,2),(0,2),(0,1))
def sample(tex,q,k):
 i,j=axes[k];uv=q[:,[i,j]]/1.5
 z=np.floor((uv%1)*512).astype(np.int32)
 return tex[z[:,1],z[:,0]]
def face(tex,q,n,tri):
 if not tri:return sample(tex,q,int(np.argmax(abs(n))))
 w=abs(n)**2; w=w/w.sum()
 return sum(w[i]*sample(tex,q,i) for i in range(3))
def assess(m):
 ed=defaultdict(list); v=np.asarray(m['points']); normals=[]
 cp=m.get('cap_faces',[])
 for i,f in enumerate(m['faces']):
  n=np.cross(v[f[1]]-v[f[0]],v[f[2]]-v[f[0]]);normals.append(n/np.linalg.norm(n))
  for a,b in zip(f,f[1:]+f[:1]):ed[tuple(sorted((a,b)))].append(i)
 groups=defaultdict(list); c=defaultdict(int)
 for (a,b),fs in ed.items():
  if len(fs)!=2: continue
  i,j=fs
  P=v[[a,b]]
  q=np.linspace(P[0],P[1],17)[1:-1]
  c['edges']+=1
  if int(np.argmax(abs(normals[i])))!=int(np.argmax(abs(normals[j]))): c['different_dominant_axes']+=1
  for name,maps in [('phase-only',(rock,rock)),('authored',(fresh if i in cp else rock,fresh if j in cp else rock))]:
   edge='fracture-boundary' if (i in cp)!=(j in cp) else 'other-edges'
   for mode,t in [('face-UV',False),('tri-weighted',True)]:
    err=abs(face(maps[0],q,normals[i],t)-face(maps[1],q,normals[j],t)).mean(1)
    groups[f'{name} / {edge} / {mode}'].extend(err.tolist())
 return {'counts':c,'samples':{k:dict(n=len(x),mean=round(float(np.mean(x)),3),p95=round(float(np.percentile(x,95)),3)) for k,x in sorted(groups.items())}}
out={k:assess(data[k]) for k in ['uncut','split']}
(p/'seam-model.json').write_text(json.dumps(out,indent=2)+'\n')
im=Image.new('RGB',(1040,410),(24,31,42)); d=ImageDraw.Draw(im)
d.text((25,12),'ASTROMECHA / BRECCIA FRACTURE BOUNDARY / RGB8 P95 EDGE STEP',fill=(230,239,249))
for i,(label,mode,name) in enumerate([('Same albedo on both sides','face-UV','phase-only'),('Same albedo on both sides','tri-weighted','phase-only'),('Author exterior and cut albedos','face-UV','authored'),('Author exterior and cut albedos','tri-weighted','authored')]):
 row=out['split']['samples'][f'{name} / fracture-boundary / {mode}']
 y=75+i*66;v=row['p95'];d.text((26,y),label+' | '+mode,fill=(216,229,245))
 d.rectangle((339,y-5,339+max(1,11*v),y+19),fill=(229,151,74) if mode=='face-UV' else (85,185,190))
 d.text((345+11*v,y),str(v),fill=(231,241,248))
d.text((26,367),'Numerical texture model only. No engine render, shading, normal response or performance claim.',fill=(171,192,214))
im.save(p/'edge-step-proof.jpg',quality=85,optimize=True)
print(json.dumps(out['split'],indent=2))
