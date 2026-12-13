from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
import hashlib,json
P=Path(__file__).resolve().parent
N=512
seed=202612130615
rng=np.random.default_rng(seed)
yy,xx=np.mgrid[:N,:N].astype(np.float32)
def noise(s):
 a=gaussian_filter(rng.standard_normal((N,N)),s,mode='wrap')
 return (a-a.mean())/a.std()
def delta(a,b): return (a-b+N/2)%N-N/2
def sat(a):return np.clip(a,0,1)
def save(name,v,m):
 im=Image.fromarray(np.round(sat(v)*255).astype('uint8'))
 f=P/('cold-'+name+'.png');im.save(f,optimize=True)
 b=np.asarray(im).astype(float)
 modes[f.name]={'space':m,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'wrap_mean_xy':[round(np.abs(b[:,0]-b[:,-1]).mean(),3),round(np.abs(b[0]-b[-1]).mean(),3)],'interior_mean_xy':[round(np.abs(np.diff(b,axis=1)).mean(),3),round(np.abs(np.diff(b,axis=0)).mean(),3)]}
def normal(h,g):
 x=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*g/2
 y=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*g/2
 return .5+.5*np.stack((-x,y,np.ones_like(h)),axis=-1)/np.sqrt(1+x*x+y*y)[...,None]
macro=noise(30); mid=noise(8); grain=noise(2.1); select=noise(18)
d0=np.full_like(xx,1000);d1=d0.copy()
for x,y in rng.uniform(0,N,size=(38,2)):
 d=np.hypot(delta(xx+2.8*mid,x),delta(yy+1.9*macro,y))
 d1=np.minimum(d1,np.maximum(d0,d));d0=np.minimum(d0,d)
gap=d1-d0
gate=sat((select+.04)*1.7)
ice=sat(1-gap/(3.4+1.85*sat(macro)))*gate
soft=sat(1-gap/11.0)*sat((select+.23)*1.27)
h=.064*macro+.048*mid+.013*grain-.052*soft+.020*ice
rough=np.clip(.86+.035*mid+.020*grain-.48*ice-.08*soft,.39,.97)
stone=sat(.238+.036*macro+.029*mid+.009*grain)
cut=sat(.276+.039*macro+.025*mid+.009*grain)
colour=lambda base,a,b:np.stack((base*.88+a*ice,base*.96+b*ice,base*1.11+(b+.08)*ice),axis=-1)
modes={}
save('base',colour(stone,.25,.38),'sRGB')
save('fracture-base',colour(cut,.29,.42),'sRGB')
save('normal-gl',normal(h,10.8),'linear RGB tangent normal OpenGL +Y')
save('orm',np.stack((np.ones_like(rough),rough,np.zeros_like(rough)),axis=-1),'linear R=255 neutral AO, G=roughness, B=0')
micro=noise(1.8)
save('micro-normal-gl',normal(.016*micro,7.8),'optional linear positive-Y normal')
save('micro-roughness',np.clip(.52+.068*micro,.32,.73),'optional linear L8 roughness signal')
(P/'maps-manifest.json').write_text(json.dumps({'seed':seed,'dimension':N,'normal_gain':10.8,'micro_gain':7.8,'dominant_ice_area_gt_0_4_percent':round(100*float(np.mean(ice>.4)),3),'roughness_range':list(map(float,[rough.min(),rough.max()])),'repeat_units':1.5,'files':modes},indent=2)+'\n')
