"""Independent numeric channel/UV checks. No offscreen engine render implied."""
from PIL import Image
from pathlib import Path
from collections import defaultdict
import hashlib,json,numpy as np
D=Path(__file__).resolve().parent
m=json.loads((D/'maps-manifest.json').read_text())
names=['carbon-base.png','carbon-fracture-base.png','carbon-normal-gl.png','carbon-orm.png']
maps={}
for name in names:
 p=D/name; a=np.array(Image.open(p))
 assert a.shape==(512,512,3)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==m['maps'][name]['sha256']
 maps[name]=a
a=maps['carbon-orm.png']; assert np.all(a[:,:,0]==255) and np.all(a[:,:,2]==0)
rough=a[:,:,1].astype(float)/255
n=maps['carbon-normal-gl.png'].astype(float)/127.5-1
length=np.linalg.norm(n,axis=-1);n=n/length[:,:,None]
assert n[:,:,2].min()>0
f=json.loads((D/'fixture.json').read_text())
def uv_edges(obj):
 p=np.array(obj['points']); edges=defaultdict(list); deg=0
 cap=set(obj.get('cap_faces',[]))
 for i, face in enumerate(obj['faces']):
  r=p[face]
  norm=np.cross(r[1]-r[0],r[2]-r[0])
  ax=int(np.argmax(abs(norm)));axes=[j for j in range(3) if j!=ax]
  uv=r[:,axes]/1.5
  if abs(np.linalg.det(np.array([uv[1]-uv[0],uv[2]-uv[0]])))<1e-10:deg+=1
  for z in range(3):
   v=(z+1)%3;x,y=face[z],face[v];uv0,uv1=uv[z],uv[v]
   edges[tuple(sorted((x,y)))].append((np.stack((uv0,uv1) if x<y else (uv1,uv0)),i in cap))
 fine=list(vals for vals in edges.values() if len(vals)==2)
 def dis(a,b):return np.max(np.abs((a-b+.5)%1-.5))>1e-6
 seams=sum(dis(a[0],b[0]) for a,b in fine)
 cut=list((a,b) for a,b in fine if a[1]!=b[1])
 return {'faces':len(obj['faces']),'degenerate_uv_faces':deg,'shared_edges':len(fine),'UV_phase_discontinuities':seams,'cut_outline_edges':len(cut),'cut_outline_phase_discontinuities':sum(dis(a[0],b[0]) for a,b in cut)}
# Only a numerical directional sign/control, not a reproduction of Godot lighting.
flat=np.array([0.,0.,1.])
def lobe(n,lam):
 return np.clip(n@lam,0,1)
L=np.array([0.,.75,np.sqrt(1-.75**2)])
mir=n.copy();mir[:,:,1]*=-1
fold=float(np.mean(abs(lobe(n,L)-lobe(mir,L))))
af=(-1,1)
mips={}
for size in [512,128,64,32,16]:
 # Texture-mip estimate only; excludes geometry motion and shader filtering.
 pole=np.array(Image.fromarray(maps['carbon-normal-gl.png']).resize((size,size),Image.Resampling.BOX)).astype(float)/127.5-1
 tilt=np.arccos(np.clip(pole[:,:,2]/np.linalg.norm(pole,axis=-1),-1,1))*180/np.pi
 mips[str(size)]={'median_tilt_deg':float(np.median(tilt)),'p95_tilt_deg':float(np.percentile(tilt,95)),'max_tilt_deg':float(tilt.max())}
report={'source_commit':'034ee4cde299d8b449ba49d976e08e6bb7984893','verified_map_hashes':names,'roughness_range':[float(rough.min()),float(rough.max())],'metallic_unique':[0],'AO_neutral_unique':[255],'normal_length_max_abs_error':float(abs(length-1).max()),'normal_Y_sign_control_mean_dot_lobe_difference':fold,'normal_flat_Y_control_mean_dot_lobe_difference':float(np.mean(abs(lobe(n,L)-lobe(flat,L)))),'analytic_box_mip_tilt':mips,'uncut_UV':uv_edges(f['uncut']),'fractured_UV':uv_edges(f['split']),'engine_display':'unavailable; Xorg display 88 and 89 could not open local listening sockets. Headless stock Godot import is separate.'}
(D/'review.json').write_text(json.dumps(report,indent=2,default=int)+'\n')
print(report)
