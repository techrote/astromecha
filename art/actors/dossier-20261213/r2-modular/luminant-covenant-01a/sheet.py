from PIL import Image,ImageDraw
a=Image.new("RGB",(1500,1010),(20,25,35));d=ImageDraw.Draw(a)
d.text((25,12),"ASTROMECHA / LUMINANT COVENANT / DETACHABLE BODY KIT 01A",fill=(232,241,252))
for n,(x,y,w,h) in zip(['hero','front','side','rear'],[(12,36,1000,956),(1024,36,463,306),(1024,360,463,306),(1024,684,463,306)]):
 i=Image.open(n+".png").convert("RGBA");i.thumbnail((w-8,h-28));d.rectangle((x,y,x+w,y+h),fill=(39,50,63));a.paste(i,(x+(w-i.width)//2,y+(h-i.height)//2-9),i);d.text((x+10,y+h-18),n.upper(),fill=(221,228,235))
a.save("Luminant-Covenant-01a-Views.jpg",quality=86,optimize=True)
