"""Original wrap-periodic dark carbonaceous rubble / pale fracture seams."""
import json,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import ConvexHull
from PIL import Image
D=Path(__file__).resolve().parent
N=512; SEED=202612130415
rng=np.random.default_rng(SEED)
Y,X=np.mgrid[0:N,0:N].astype(np.float32)/N
def periodic_noise(s):
 t=gaussian_filter(rng.normal(0,1,(N,N)).astype(np.float32),s,mode='wrap')
 return np.clip((t-t.mean())/(t.std()*3.0),-1,1)
def dist(px,py):
 return np.maximum(np.abs((X-px+.5)%1-.5)*.97,np.abs((Y-py+.5)%1-.5)*1.03)*.43 + np.hypot((X-px+.5)%1-.5,(Y-py+.5)%1-.5)*.57
n0,n1,n2,n3=[periodic_noise(k) for k in [19,5,1.65,.55]]
p=rng.random((41,2)); field=np.stack([dist(*v) for v in p])
order=np.argpartition(field,1,axis=0)[:2]
first=np.take_along_axis(field,order,axis=0)
g=np.maximum(first[1]-first[0],0)
cell=order[0]
rockcell=rng.uniform(-1,1,len(p))[cell]
seam=(1-np.clip(g*88,0,1))**2
broken=seam*(.35+.65*np.clip((.22+n1+n0*.60)*1.5,0,1))
subp=rng.random((130,2)); dents=np.zeros((N,N),np.float32)
for t in subp:
 d=dist(*t)
 r=rng.uniform(.0028,.013)
 dents=np.maximum(dents,np.clip(1-d/r,0,1)**2*rng.uniform(.33,1))
strata=np.sin(np.pi*2*(5*X-8*Y+n0*.17))
mottle=np.clip(.5+.34*n0+.15*n1,0,1)
# Pure base reflectance pigments; deliberately no AO/shaded face information.
gamut=np.array([61,63,71])+14*n0[...,None]+9*n1[...,None]+4*n2[...,None]+8*rockcell[...,None]
base=gamut+broken[...,None]*np.array([36,29,22])+np.clip(strata-.76,0,1)[...,None]*np.array([17,15,12])
fresh=np.array([66,65,70])+13*n0[...,None]+10*n1[...,None]+5*n2[...,None]+10*rockcell[...,None]+(broken**.65)[...,None]*np.array([52,41,31])
h=.38+rockcell*.105*np.clip(g*61,0,1)+.12*n0+.05*n1+.008*n2-.14*seam-.15*dents
micro_h=.5+.15*n2+.051*n3+.03*strata
def normal(h, power):
 dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*.5
 dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*.5
 v=np.stack((-dx*power,dy*power,np.ones_like(h)),axis=-1)
 v/=np.linalg.norm(v,axis=-1,keepdims=True);return (v+1)*127.5
def rgb(n,a):
 x=np.clip(a,0,255).round().astype(np.uint8)
 Image.fromarray(x).save(D/n,optimize=True)
 return x
rough=(.84-.085*broken+.045*n1+.026*n2).clip(.61,.97)
orm=np.stack((np.full_like(rough,255),rough*255,np.zeros_like(rough)),axis=-1)
out={
 'carbon-base.png':rgb('carbon-base.png',base),
 'carbon-fracture-base.png':rgb('carbon-fracture-base.png',fresh),
 'carbon-normal-gl.png':rgb('carbon-normal-gl.png',normal(h,9.6)),
 'carbon-orm.png':rgb('carbon-orm.png',orm),
 'carbon-micro-normal-gl.png':rgb('carbon-micro-normal-gl.png',normal(micro_h,15.7)),
 'carbon-micro-roughness.png':rgb('carbon-micro-roughness.png',np.clip(.52+.25*n2+.08*n3,0,1)*255),
}
stats={}
for n,a in out.items():
 x=a.astype(np.int16)
 dx=np.abs(x-np.roll(x,1,axis=1));dy=np.abs(x-np.roll(x,1,axis=0))
 stats[n]={'dimensions':[N,N],'x_wrap_MAE':float(dx[:,0].mean()),'x_interior_MAE':float(dx[:,1:].mean()),'y_wrap_MAE':float(dy[0].mean()),'y_interior_MAE':float(dy[1:].mean()),'sha256':hashlib.sha256((D/n).read_bytes()).hexdigest(),'space':'sRGB' if 'base' in n else 'linear'}
 if 'normal' in n:
  l=np.linalg.norm(a.astype(float)/127.5-1,axis=-1)
  assert a[...,2].min()>145
  stats[n]['max_normal_length_error']=float(abs(l-1).max())
(D/'maps-manifest.json').write_text(json.dumps({'seed':SEED,'repeat_distance_fixture_units':1.5,'normal_convention':'+Y OpenGL, periodic central differences','normal_slope_gains':[9.6,15.7],'ORM':'R neutral AO; G linear roughness; B zero metallic','maps':stats},indent=2)+'\n')
# Neutral 58-triangle exterior; independent planar cut of exactly the same convex source.
r=np.random.default_rng(428)
u=r.normal(size=(31,3));u/=np.linalg.norm(u,axis=1,keepdims=True)
u*=r.uniform(.84,1.11,(31,1));u*=np.array([1.1,.87,.85])
def fixture(x):
 hull=ConvexHull(x); fs=[]
 for i,f in enumerate(hull.simplices):
  p,q,r=x[f]; z=np.cross(q-p,r-p)
  if np.dot(z,hull.equations[i,:3])<0:f=f[::-1]
  fs.append(f.tolist())
 return {'points':x.tolist(),'faces':fs}
a=fixture(u)
seam_y=-.25
pts=list(u[u[:,1]>=seam_y]); ed=set()
for v in a['faces']:
 for p,q in zip(v,v[1:]+v[:1]):
  e=tuple(sorted([p,q]))
  if e in ed:continue
  ed.add(e);p,q=u[p],u[q]
  if (p[1]-seam_y)*(q[1]-seam_y)<0:pts.append(p+(q-p)*(seam_y-p[1])/(q[1]-p[1]))
f=fixture(np.stack(pts))
f['cap_faces']=[i for i,t in enumerate(f['faces']) if all(abs(f['points'][j][1]-seam_y)<1e-7 for j in t)]
assert len(f['cap_faces'])>=3
(D/'fixture.json').write_text(json.dumps({'uncut':a,'split':f,'document':'Generated test fixture only: do not use as a production geometry claim.'},indent=2)+'\n')
