from PIL import Image
import numpy as np,json
from pathlib import Path
import struct
views=('hero','front','side')
paths=[Path('bramble-review.glb'),Path('bramble-palette-preview.glb')]
def split(path):
 b=path.read_bytes();n=struct.unpack_from('<I',b,12)[0]
 return json.loads(b[20:20+n]),b[20+n:]
j0,b0=split(paths[0]);j1,b1=split(paths[1])
assert b0==b1
fixes=json.loads(Path('repaired-factors.json').read_text())
for m in fixes:
 dst=next(c for c in j1['materials'] if c['name']==m['name'])
 src=next(c for c in j0['materials'] if c['name']==m['name'])
 dst['pbrMetallicRoughness']=src['pbrMetallicRoughness']
assert j1==j0
qa={'binary_chunk_byte_exact':True,'json_except_pbr_factors_exact':True,'views':{}}
pr=Image.new('RGB',(1200,900))
def buf(path):return np.asarray(Image.open(path)).astype('int16')
def mat(path):
 i=Image.open(path).convert('RGBA');m=Image.new('RGBA',i.size,(31,35,42,255));m.alpha_composite(i)
 return m.convert('RGB').resize((400,300))
for row,v in enumerate(views):
 a=buf('source-'+v+'.png')
 d=qa['views'][v]={}
 for col,n in enumerate(('source','export','palette')):
  p=n+'-'+v+'.png';pr.paste(mat(p),(col*400,row*300))
  if col==0:continue
  b=buf(p)
  a1=a[:,:,3]>127;b1=b[:,:,3]>127;common=a1&b1
  d[n]={'silhouette_iou':round(float(common.sum()/(a1|b1).sum()),6),'overlap_rgb_mae_8bit':round(float(np.abs(a[:,:,:3]-b[:,:,:3])[common].mean()),3)}
Path('parity.json').write_text(json.dumps(qa,indent=2)+'\n')
pr.save('parity-comparison.jpg',quality=90)
print(qa)
