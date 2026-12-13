from PIL import Image,ImageDraw,ImageFont
im=Image.new('RGB',(1340,1070),'#252d34');d=ImageDraw.Draw(im)
def font(n):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',n)
def view(n,b):
 r=Image.open(n+'.png').convert('RGBA');r=r.crop(r.getbbox());r.thumbnail((b[2],b[3]),Image.Resampling.LANCZOS)
 im.paste(r,(b[0]+(b[2]-r.width)//2,b[1]+(b[3]-r.height)//2),r)
d.text((26,20),'ASTROMECHA / MODULAR ROW 2',font=font(29),fill='#e8edea')
d.text((27,62),'BARE SHARED SKELETON / ARRAY · SCAV · LUMINANT',font=font(17),fill='#94b5b9')
d.rectangle((22,105,1317,717),fill='#343e48');view('hero',(74,110,1190,587))
for i,n in enumerate(['front','side','rear','top']):
 x=22+327*i;d.rectangle((x,736,x+314,1016),fill='#343e48')
 d.text((x+13,750),n.upper(),font=font(16),fill='#91b2ba')
 view(n,(x+11,785,292,213))
d.text((22,1032),'COMPACT BRIDGE · THREE SIDE MOUNTS PER RAIL · TWO LIFT STATIONS · AFT SOCKET',font=font(14),fill='#94b5b9')
im.save('Dossier-R2-Modular-Views.jpg',quality=91)
im.thumbnail((920,650));im.save('small.jpg')
