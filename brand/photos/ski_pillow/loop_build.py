# ski_loop_raw.mp4 -> smooth 30fps seamless loops (4:5 and 9:16, with/without greeting)
import cv2,numpy as np,subprocess,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
D='/home/user/Ataria/brand/photos/ski_pillow/'; T='/tmp/claude-0/s/712538678099/scratchpad/'
FONT='/home/user/Ataria/brand/photos/pillow1_silk/_src/fonts/CormorantGaramond[wght].ttf'
def read(p):
    c=cv2.VideoCapture(p); o=[]
    while True:
        ok,x=c.read()
        if not ok: return o
        o.append(x)
U=[]
for x in read(D+'ski_loop_raw.mp4'):
    if not U or np.abs(x.astype(np.int16)-U[-1]).mean()>0.6: U.append(x)
n=len(U); PAD=6; OUT=300                 # 300 frames = 10 s
h,w=U[0].shape[:2]
def ff(args): return ['ffmpeg','-v','error','-y']+args
rate=n/10
p=subprocess.Popen(ff(['-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',f'{rate}','-i','-','-vf',
  'minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none','-c:v','libx264','-crf','8','-preset','veryfast',T+'mi.mp4']),stdin=subprocess.PIPE)
for x in U[-PAD:]+U+U[:PAD]: p.stdin.write(x.tobytes())
p.stdin.close(); p.wait()
M=read(T+'mi.mp4'); off=round(PAD/rate*30)
# pick start offset whose wrap is the cleanest
best=min(range(max(0,off-6),min(off+7,len(M)-OUT)),key=lambda o:np.abs(M[o].astype(np.int16)-M[o+OUT]).mean())
print('uniq',n,'interp',len(M),'offset',best,'wrap err',round(float(np.abs(M[best].astype(np.int16)-M[best+OUT]).mean()),3))
F=M[best:best+OUT]
def font(s,wt):
    f=ImageFont.truetype(FONT,s); f.set_variation_by_axes([wt]); return f
def overlay(W,H,lines,ly):
    gl=Image.new('L',(W,H),0); g=ImageDraw.Draw(gl)
    for t,f,y in lines: g.text(((W-g.textlength(t,font=f))/2,y),t,font=f,fill=255)
    ga=np.asarray(gl.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(22))).astype(np.float32)/255*0.5
    tx=Image.new('L',(W,H),0); d=ImageDraw.Draw(tx)
    for t,f,y in lines: d.text(((W-d.textlength(t,font=f))/2,y),t,font=f,fill=255)
    d.line(((W/2-52,ly),(W/2+52,ly)),fill=255,width=3)
    return ga[...,None],(np.asarray(tx).astype(np.float32)/255)[...,None]
def put(x,ov):
    if ov is None: return x
    g,t=ov; cream=np.array([233,240,250],np.float32); wine=np.array([69,58,125],np.float32)
    x=x.astype(np.float32); x=x*(1-g)+cream*g; return (x*(1-t)+wine*t).astype(np.uint8)
def writer(name,W,H): return subprocess.Popen(ff(['-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264',
  '-profile:v','high','-pix_fmt','yuv420p','-crf','17','-preset','medium','-movflags','+faststart',D+name]),stdin=subprocess.PIPE)
o45=overlay(1080,1350,[('С наступающим',font(70,600),44),('Новым годом!',font(88,700),120)],240)
o916=overlay(1080,1920,[('С наступающим',font(90,600),300),('Новым годом!',font(112,700),404)],560)
bg=cv2.imread(D+'ataria_ski_pillow_9x16.jpg').astype(np.float32); top=330; vh=1339
m=np.ones((vh,1,1),np.float32); k=60; r=np.linspace(0,1,k)[:,None,None]; m[:k]=r; m[-k:]=r[::-1]
ws=[writer('ataria_ski_loop_4x5.mp4',1080,1350),writer('ataria_ski_loop_4x5_newyear.mp4',1080,1350),
    writer('ataria_ski_loop_9x16.mp4',1080,1920),writer('ataria_ski_loop_9x16_newyear.mp4',1080,1920)]
for x in F:
    a=cv2.resize(x,(1090,1350),interpolation=cv2.INTER_LANCZOS4)[:,5:1085]
    b=bg.copy(); v=cv2.resize(x,(1080,vh),interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    b[top:top+vh]=b[top:top+vh]*(1-m)+v*m; b=np.clip(b,0,255).astype(np.uint8)
    for q,im in zip(ws,(a,put(a,o45),b,put(b,o916))): q.stdin.write(np.ascontiguousarray(im).tobytes())
for q in ws: q.stdin.close()
for q in ws: q.wait()
