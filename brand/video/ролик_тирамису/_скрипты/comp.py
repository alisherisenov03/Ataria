import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
ref=cv2.imread('/home/user/Ataria/brand/product/sm23/refs/24_display_on_0030.jpg').astype(np.float32)
RO=np.float32([[93,354],[347,362],[349,577],[95,570]])
RI=np.int32([[113,378],[329,385],[331,551],[114,545]])
rm=np.zeros(ref.shape[:2],np.float32); cv2.fillPoly(rm,[RI],1.0); rm=cv2.GaussianBlur(rm,(0,0),2)
def read(p):
    c=cv2.VideoCapture(p); L=[]
    while True:
        ok,f=c.read()
        if not ok: break
        L.append(f)
    return L
A=read('genA.mp4'); Q=np.load('quads2.npy'); B=read('gen.mp4'); src=read('notext.mp4')
# fix genA screen
for i in range(len(A)):
    q=Q[i]
    if np.isnan(q).any() or q[:,0].min()>715: continue
    M=cv2.getPerspectiveTransform(RO,q.astype(np.float32))
    w=cv2.warpPerspective(ref,M,(720,1280),flags=cv2.INTER_AREA)
    m=cv2.warpPerspective(rm,M,(720,1280))[...,None]
    A[i]=np.clip(A[i]*(1-m)+w*m,0,255).astype(np.uint8)
# B: remove leftover badge
bm=np.zeros((1280,720),np.uint8); bm[10:100,0:115]=255
B=[cv2.inpaint(f,bm,7,cv2.INPAINT_TELEA) for f in B]
# title text
F='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/Manrope-Medium.ttf'
font=ImageFont.truetype(F,22); txt=Image.new('RGBA',(720,1280),(0,0,0,0)); d=ImageDraw.Draw(txt)
for line,y in [('тирамису',618),('с biscoff и шоколадом',645)]:
    w=d.textlength(line,font=font); d.text((360-w/2,y),line,font=font,fill=(255,255,255,235))
sh=np.array(txt.split()[3].filter(ImageFilter.GaussianBlur(2))).astype(np.float32)[...,None]/255*0.35
T=np.array(txt).astype(np.float32); TA=T[...,3:4]/255; TC=T[...,:3][...,::-1]
a=115
segA=A[24:90]          # 2.2 s
segB=B[10:82]          # 2.4 s
out=src[:a]+segA+segB+src[190:]
Wr=cv2.VideoWriter('v2.mp4',cv2.VideoWriter_fourcc(*'mp4v'),30,(720,1280))
for i,f in enumerate(out):
    if i<a:
        f=f.astype(np.float32)*(1-sh); f=np.clip(f*(1-TA)+TC*TA,0,255).astype(np.uint8)
    Wr.write(f)
Wr.release(); print(len(out),len(out)/30)
