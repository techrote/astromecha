from PIL import Image,ImageDraw,ImageFont
im=Image.new('RGB',(1340,1100),'#262c35');d=ImageDraw.Draw(im)
def font(n):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',n)
def view(n,b):
 r=Image.open(n+'.png').convert('RGBA');r=r.crop(r.getbbox());r.thumbnail((b[2],b[3]),Image.Resampling.LANCZOS)
 im.paste(r,(b[0]+(b[2]-r.width)//2,b[1]+(b[3]-r.height)//2),r)
d.text((26,20),'ASTROMECHA / INDUSTRIAL ROW 1',font=font(30),fill='#e8edea')
d.text((27,64),'BARE SHARED SKELETON / ASTERION · VELLEN · KETRA',font=font(17),fill='#94b5b9')
d.rectangle((22,105,1317,727),fill='#343e48');view('hero',(74,114,1190,595))
for i,n in enumerate(['front','side','rear']):
 x=22+436*i;d.rectangle((x,746,x+423,1056),fill='#343e48')
 d.text((x+13,762),n.upper(),font=font(16),fill='#91b2ba')
 view(n,(x+11,804,400,222))
d.text((22,1070),'OPEN CAB · SEPARATE ARMS · PAIRED LIFT MOUNTS · AFT MODULE BRIDGE',font=font(14),fill='#94b5b9')
im.save('Dossier-R1-Industrial-Views.jpg',quality=91)
im.thumbnail((920,650));im.save('small.jpg')
