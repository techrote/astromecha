from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
I=Image.new('RGB',(1030,760),'#262d35');d=ImageDraw.Draw(I)
font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',n)
d.text((20,16),'CARBON CONTROL / MAP-SPACE DIAGNOSTICS',font=font(27),fill='#e5ede8')
d.text((20,52),'NOT AN ENGINE RENDER',font=font(14),fill='#b2c1c9')
n=np.array(Image.open(D/'carbon-normal-gl.png')).astype(float)/127.5-1
n/=np.linalg.norm(n,axis=-1,keepdims=True)
p=n.copy();p[:,:,1]*=-1
L=np.array([0,.75,np.sqrt(1-.75**2)])
l=lambda a:np.clip(a@L,0,1)
def rgb(a):return Image.fromarray(np.uint8(np.clip(a,0,1)*255)).convert('RGB')
a=Image.open(D/'carbon-orm.png').getchannel('G')
items=[('ALBEDO / EXTERIOR',Image.open(D/'carbon-base.png')),('G / ROUGHNESS',a.convert('RGB')),('STORED TANGENT NORMAL / +Y',rgb(l(n))),('NEGATIVE CONTROL / FLIPPED Y',rgb(l(p))),('ABSOLUTE SIGN DIFFERENCE, X4',rgb(4*np.abs(l(n)-l(p)))),('BASE REFLECTANCE / FRACTURE',Image.open(D/'carbon-fracture-base.png'))]
for i,(name,img) in enumerate(items):
 x=20+i%3*336;y=91+i//3*326
 d.text((x,y),name,font=font(14),fill='#a6c2c7')
 I.paste(img.resize((310,290)),(x,y+25))
I.save(D/'map-space-witness.jpg',quality=90)
