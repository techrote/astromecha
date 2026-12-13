from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
import hashlib,json
P=Path(__file__).resolve().parent
N=512
seed=202612130515
rng=np.random.default_rng(seed)
yy,xx=np.mgrid[:N,:N].astype(np.float32)
def noise(s):
 a=gaussian_filter(rng.standard_normal((N,N)),s,mode='wrap')
 return (a-a.mean())/a.std()
def delta(a,b): return (a-b+N/2)%N-N/2
def save(name,v,m):
 im=Image.fromarray(np.round(np.clip(v,0,1)*255).astype('uint8'))
 f=P/('breccia-'+name+'.png');im.save(f,optimize=True)
 b=np.asarray(im).astype(float)
 modes[f.name]={'space':m,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'wrap_mean_xy':[round(np.abs(b[:,0]-b[:,-1]).mean(),3),round(np.abs(b[0]-b[-1]).mean(),3)],'interior_mean_xy':[round(np.abs(np.diff(b,axis=1)).mean(),3),round(np.abs(np.diff(b,axis=0)).mean(),3)]}
def normal(h,g):
 x=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*g/2
 y=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*g/2
 return .5+.5*np.stack((-x,y,np.ones_like(h)),axis=-1)/np.sqrt(1+x*x+y*y)[...,None]
a,b,c=noise(27),noise(7),noise(2.0)
clast=xx*0; rim=xx*0; pit=xx*0
for i in range(34):
 cx,cy=rng.uniform(0,N,2);ang=rng.uniform(0,np.pi)
 x,y=delta(xx,cx),delta(yy,cy)
 u=(x*np.cos(ang)+y*np.sin(ang))/rng.uniform(11,24)
 v=(-x*np.sin(ang)+y*np.cos(ang))/rng.uniform(6,14)
 d=.65*np.maximum(abs(u),abs(v))+.54*(abs(.70*u+.72*v)+abs(-.70*u+.72*v))
 clast=np.maximum(clast,np.clip((1.03-d)*5.4,0,1))
 rim=np.maximum(rim,np.clip(1-8*abs(d-1.04),0,1))
for i in range(180):
 cx,cy=rng.uniform(0,N,2); r=rng.uniform(1.8,5.4)
 x,y=delta(xx,cx)/r,delta(yy,cy)/r
 pit=np.maximum(pit,np.clip(1-(.8*abs(x)+.9*abs(y)),0,1)**1.6)
clast=gaussian_filter(clast,.65,mode='wrap')
rim=gaussian_filter(rim,.55,mode='wrap')
blk=.28+.037*a+.025*b+.013*c-.025*rim-.065*pit
mineral=.49+.050*a+.024*b+.017*c
tone=blk*(1-clast)+mineral*clast
fresh=tone+.055-.027*a+.025*clast
ore=np.clip(clast*1.12-.055,0,1)*.87
rough=np.clip(.81+.043*b+.032*c+.06*pit-.36*clast,.30,.99)
h=.12*a+.067*b+.022*c+.115*clast-.10*pit-.054*rim
modes={}
save('base',np.stack([tone*1.14,tone*1.03,tone*.94],-1),'sRGB')
save('fracture-base',np.stack([fresh*1.09,fresh*1.02,fresh*.91],-1),'sRGB')
save('normal-gl',normal(h,10.5),'linear RGB normal OpenGL +Y')
save('orm',np.stack([np.ones_like(ore),rough,ore],-1),'linear: R=255, G=roughness, B=metalness')
micro=noise(1.4)
save('micro-normal-gl',normal(.033*micro,8.4),'linear RGB normal OpenGL +Y; optional')
save('micro-roughness',np.clip(.53+.082*micro,.29,.78),'linear L8, optional modulator')
(P/'maps-manifest.json').write_text(json.dumps({'seed':seed,'dimension':N,'tile_period':N,'type':'RGB8 unless L8 noted','dominant_normal_gain':10.5,'micro_normal_gain':8.4,'roughness_limits':list(map(float,[rough.min(),rough.max()])),'metallic_coverage_over_0_5':float(np.mean(ore>.5)),'files':modes},indent=2)+'\n')
