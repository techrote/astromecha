from PIL import Image,ImageDraw
labels=['hero','front','side','rear','top']
base=Image.new('RGB',(1600,990),(20,24,32))
draw=ImageDraw.Draw(base); draw.text((32,13),'ASTROMECHA / R3 HEAVY WORKFRAME / BARE SKELETON 01',fill=(228,236,245))
for l,(x,y,w,h) in zip(labels,[(12,45,955,610),(980,45,598,300),(980,350,598,300),(12,660,780,310),(804,660,775,310)]):
 im=Image.open(l+'.png').convert('RGBA');im.thumbnail((w-8,h-29))
 draw.rectangle((x,y,x+w,y+h),fill=(40,47,58),outline=(64,80,98))
 base.paste(im,(x+(w-im.width)//2,y+4+(h-25-im.height)//2),im)
 draw.text((x+10,y+h-19),l.upper(),fill=(196,211,228))
base.save('workframe-views.jpg',quality=85,optimize=True)
