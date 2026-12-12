from PIL import Image
import numpy as np,json
per={}
for v in ['hero','side']:
 im=[Image.open(v+'-'+s+'.png').convert('RGBA') for s in ['source','before','fallback']]
 a,b,c=[np.array(i).astype('int16') for i in im];m=[i[:,:,3]>127 for i in [a,b,c]];co=m[0]&m[1]&m[2]
 d=lambda k:float(np.abs(a[:,:,:3]-k[:,:,:3])[co].mean())
 out=Image.new('RGB',(im[0].width*3,im[0].height))
 for e,p in enumerate(im):
  matte=Image.new('RGBA',p.size,(26,28,34,255));matte.alpha_composite(p);out.paste(matte.convert('RGB'),(e*p.width,0))
 out.save(v+'-comparison.jpg',quality=91)
 per[v]={'common_pixels':int(co.sum()),'before_MAE':d(b),'after_MAE':d(c),'before_after_silhouette_equal':bool(np.array_equal(m[1],m[2]))}
print(per);open('render-result.json','w').write(json.dumps(per,indent=2)+'\n')
