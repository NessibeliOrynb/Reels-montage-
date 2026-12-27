import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D='/tmp/claude-0/s/833764629132/scratchpad'
def font(n,s,v):
    f=ImageFont.truetype(f'{D}/fonts/{n}.ttf',s); f.set_variation_by_axes([v]); return f
W,H=1080,1920
bg=Image.open(f'{D}/cand4/c_1.5.jpg').convert('RGB')
z=1.10; cx,cy=470,640
bg=bg.resize((int(W*z),int(H*z)),Image.LANCZOS).crop((int(cx*z-cx),int(cy*z-cy),int(cx*z-cx)+W,int(cy*z-cy)+H))
# soft white fade at bottom for text area
y=np.arange(H)[:,None,None]; g=np.clip((y-980)/450,0,1)**1.2*0.85
a=np.array(bg).astype(np.float32)*(1-g)+255*g
im=Image.fromarray(a.astype(np.uint8)).convert('RGBA')
L=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(L)
INK=(22,22,22); GREEN=(40,160,90)
# pill top
fp=font('Montserrat',40,700)
def pill(x,y,text,fill,col):
    tw=fp.getlength(text); pw=tw+64
    d.rounded_rectangle((x,y,x+pw,y+78),39,fill=fill); d.text((x+32,y+39),text,font=fp,fill=col,anchor='lm'); return pw
ft=font('Oswald',150,700)
d.text((W/2,1230),'НАУРЫЗ',font=ft,fill=INK,anchor='mm')
d.text((W/2,1380),'ИПОТЕКАСЫ',font=ft,fill=INK,anchor='mm')
fh=font('Caveat',72,500); txt='2027 жыл, наурыз'
bb=fh.getbbox(txt); bw=bb[2]-bb[0]+150
d.rectangle((W/2-bw/2,1475,W/2+bw/2,1575),fill=INK)
d.text((W/2-20,1525),txt,font=fh,fill='white',anchor='mm')
for k in range(3): d.ellipse((W/2+bw/2-52+k*12,1535,W/2+bw/2-46+k*12,1541),fill='white')
items=[('7% бастап',GREEN,'white'),('30–36 млн ₸',INK,'white'),('3 шарт',(255,255,255),INK)]
ws=[fp.getlength(t)+64 for t,_,_ in items]; x=(W-sum(ws)-2*20)/2
for (t,f,c),w in zip(items,ws): pill(x,1640,t,f,c); x+=w+20
sh=L.split()[3].point(lambda v:v*60//255); S=Image.new('RGBA',(W,H),(255,255,255,255)); S.putalpha(sh)
out=im.copy(); out.alpha_composite(S.filter(ImageFilter.GaussianBlur(14))); out.alpha_composite(L)
out=out.convert('RGB')
out.save('/home/user/Reels-montage-/output/cover_nauryz_9x16.jpg',quality=95)
out.crop((0,285,1080,1635)).save('/home/user/Reels-montage-/output/cover_nauryz_grid_4x5.jpg',quality=92)
