import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D='/tmp/claude-0/s/833764629132/scratchpad'
def font(n,s,v):
    f=ImageFont.truetype(f'{D}/fonts/{n}.ttf',s); f.set_variation_by_axes([v]); return f
W,H=1080,1920
bg=Image.open(f'{D}/cand/c_67.0.jpg').convert('RGB')
# slight push-in on the face
z=1.12; cx,cy=600,700
bg=bg.resize((int(W*z),int(H*z)),Image.LANCZOS).crop((int(cx*z-cx),int(cy*z-cy)-40,int(cx*z-cx)+W,int(cy*z-cy)-40+H))
# bottom dark gradient
g=np.zeros((H,W,1),np.float32); y=np.arange(H)[:,None,None]
g=np.clip((y-900)/600,0,1)**1.3*0.72
a=np.array(bg).astype(np.float32)*(1-g)
im=Image.fromarray(a.astype(np.uint8)).convert('RGBA')
def shadow(layer,blur,op):
    al=layer.split()[3].point(lambda v:v*op//255)
    sh=Image.new('RGBA',layer.size,(0,0,0,255)); sh.putalpha(al)
    return sh.filter(ImageFilter.GaussianBlur(blur))
L=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(L)
ft=font('Oswald',172,700)
for i,t in enumerate(['БІР БӨЛМЕЛІ','ПӘТЕР']):
    d.text((W/2,1215+i*172),t,font=ft,fill='white',anchor='mm')
# handwritten white box
fh=font('Caveat',84,500); txt='неге алдымен осы?'
bb=fh.getbbox(txt); bw=bb[2]-bb[0]+180
d.rectangle((W/2-bw/2,1480,W/2+bw/2,1594),fill='white')
d.text((W/2-25,1537),txt,font=fh,fill=(15,15,15),anchor='mm')
for k in range(3): d.ellipse((W/2+bw/2-58+k*13,1548,W/2+bw/2-52+k*13,1554),fill=(40,40,40))
# pills: car x, wedding x, flat check
fp=font('Montserrat',40,600)
def pill(x,y,text,ok):
    tw=fp.getlength(text); pw=tw+120
    d.rounded_rectangle((x,y,x+pw,y+80),22,fill=(255,255,255,240))
    c=(40,170,90) if ok else (226,60,60); mx,my=x+40,y+40
    if ok: d.line((mx-15,my,mx-4,my+12,mx+16,my-13),fill=c,width=7,joint='curve')
    else:
        d.line((mx-13,my-13,mx+13,my+13),fill=c,width=7); d.line((mx-13,my+13,mx+13,my-13),fill=c,width=7)
    d.text((x+74,my),text,font=fp,fill=(20,20,20),anchor='lm')
    if not ok: d.line((x+72,my+2,x+76+tw,my+2),fill=(20,20,20),width=4)
    return pw
xs=[]; items=[('көлік',0),('той',0),('пәтер',1)]
ws=[fp.getlength(t)+120 for t,_ in items]; tot=sum(ws)+2*24; x=(W-tot)/2
for (t,ok),w in zip(items,ws): pill(x,1030,t,ok); x+=w+24
out=im.copy(); out.alpha_composite(shadow(L,16,150)); out.alpha_composite(L)
out=out.convert('RGB')
out.save('/home/user/Reels-montage-/output/cover_9x16.jpg',quality=95)
# 4:5 grid preview (what the profile grid shows)
out.crop((0,285,1080,1635)).save('/home/user/Reels-montage-/output/cover_grid_preview_4x5.jpg',quality=92)
