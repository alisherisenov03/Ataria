import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
def read(p,size=None):
    c=cv2.VideoCapture(p); L=[]
    while True:
        ok,f=c.read()
        if not ok: break
        if size and f.shape[1]!=size[0]: f=cv2.resize(f,size,interpolation=cv2.INTER_LANCZOS4)
        L.append(f)
    return L
S=(1080,1920)
A=read('genA4.mp4'); B=read('gen.mp4',S); src=read('notext.mp4',S)
bm=np.zeros((1920,1080),np.uint8); bm[15:150,0:172]=255
B=[cv2.inpaint(f,bm,7,cv2.INPAINT_TELEA) for f in B]
Fnt='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/Manrope-Medium.ttf'
font=ImageFont.truetype(Fnt,33); txt=Image.new('RGBA',S,(0,0,0,0)); d=ImageDraw.Draw(txt)
for line,y in [('тирамису',927),('с biscoff и шоколадом',967)]:
    w=d.textlength(line,font=font); d.text((540-w/2,y),line,font=font,fill=(255,255,255,235))
sh=np.array(txt.split()[3].filter(ImageFilter.GaussianBlur(3))).astype(np.float32)[...,None]/255*0.35
T=np.array(txt).astype(np.float32); TA=T[...,3:4]/255; TC=T[...,:3][...,::-1]
a=115
out=src[:a]+A[20:120]+B[10:82]+src[190:]
W=cv2.VideoWriter('v6.mp4',cv2.VideoWriter_fourcc(*'mp4v'),30,S)
for i,f in enumerate(out):
    if i<a:
        f=f.astype(np.float32)*(1-sh); f=np.clip(f*(1-TA)+TC*TA,0,255).astype(np.uint8)
    W.write(f)
W.release(); print(len(out)/30)
