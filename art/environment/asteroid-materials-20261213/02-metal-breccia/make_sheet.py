from pathlib import Path
from PIL import Image,ImageDraw
d=Path(__file__).parent
a=Image.new('RGB',(1240,1450),(15,20,27)); p=ImageDraw.Draw(a)
p.text((28,12),'ASTROMECHA / METAL-RICH BRECCIA / FIXED LOW-POLY FIXTURE',fill=(238,242,247))
for i,(n,s) in enumerate([('key-left','KEY LEFT / STOCK'),('key-right','KEY RIGHT / STOCK'),('optional-micro','KEY LEFT / OPTIONAL MICRO NORMAL')]):
 y=34+470*i
 b=Image.open(d/(n+'.png')).convert('RGBA');b.thumbnail((1080,420))
 p.rectangle((24,y,1216,y+459),fill=(38,47,58));a.paste(b,((1240-b.width)//2,y+3),b)
 p.text((45,y+434),s+'  |  UNCUT 38 TRIS (LEFT) / CUT 54 TRIS (RIGHT)',fill=(217,229,239))
a.save(d/'Breccia-PBR-Comparison.jpg',quality=88,optimize=True)
