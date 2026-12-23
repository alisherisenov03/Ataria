# Reels cut: hook on globe -> real pillow photos -> New Year end card. 1080x1920, 30fps.
import numpy as np, cv2, subprocess
from PIL import Image, ImageDraw, ImageFont
B='/home/user/Ataria/brand/photos/'
W,H,FPS=1080,1920,30
FONT=B+'pillow1_silk/_src/fonts/CormorantGaramond[wght].ttf'
wine=(125,58,69); cream=(247,236,228)
def font(sz,wt):
    f=ImageFont.truetype(FONT,sz)
    try: f.set_variation_by_axes([wt])
    except Exception: pass
    return f
def text_layer(lines, y, panel=False):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    fs=[font(sz,wt) for _,sz,wt in lines]
    hs=[sz*1.18 for _,sz,_ in lines]
    if panel:
        wmax=max(d.textlength(t,font=f) for (t,_,_),f in zip(lines,fs))
        d.rounded_rectangle(((W-wmax)/2-48,y-34,(W+wmax)/2+48,y+sum(hs)+20),radius=36,fill=cream+(235,))
    yy=y
    for (t,sz,wt),f,h in zip(lines,fs,hs):
        d.text(((W-d.textlength(t,font=f))/2,yy),t,font=f,fill=wine+(255,)); yy+=h
    a=np.asarray(im).astype(np.float32)/255
    return a[...,:3][...,::-1]*255, a[...,3:]          # BGR, alpha
def read_all(path):
    c=cv2.VideoCapture(path); out=[]
    while True:
        ok,f=c.read()
        if not ok: break
        out.append(f)
    return out
def zoom(img, z, cy_frac=0.5):
    h,w=img.shape[:2]; nw,nh=int(w/z),int(h/z)
    x0=(w-nw)//2; y0=int((h-nh)*cy_frac)
    return cv2.resize(img[y0:y0+nh,x0:x0+nw],(w,h),interpolation=cv2.INTER_CUBIC)
def photo_frame(path):
    im=cv2.imread(path); h,w=im.shape[:2]
    s=max(W/w,H/h); bg=cv2.resize(im,(int(w*s)+2,int(h*s)+2)); bx=(bg.shape[1]-W)//2; by=(bg.shape[0]-H)//2
    bg=cv2.GaussianBlur(bg[by:by+H,bx:bx+W],(0,0),28).astype(np.float32)
    bg=bg*0.55+np.array(cream[::-1],np.float32)*0.45
    s2=W/w; fg=cv2.resize(im,(W,int(h*s2)),interpolation=cv2.INTER_AREA)
    y=(H-fg.shape[0])//2+80; bg[y:y+fg.shape[0]]=fg
    return bg.astype(np.uint8)
class Seq:
    def __init__(s,path,skip=0):
        s.c=cv2.VideoCapture(path)
        for _ in range(skip): s.c.read()
    def next(s):
        ok,f=s.c.read(); return f
p1=photo_frame(B+'pillow1_silk/real_detail/02_top_button_pocket.jpg')
p2=photo_frame(B+'pillow1_silk/real_detail/03_two_at_headboard.jpg')
hook=text_layer([('Мы нарядили ёлку',96,600),('нашими подушками',96,700)],330)
real=text_layer([('А вот она — настоящая',72,600),('шёлковая «Бабочка»',84,700)],250,panel=True)
snow=Seq(B+'snow_globe/ataria_snow_globe_tree_snowfall_9x16.mp4')
ny=Seq(B+'snow_globe/ataria_snow_globe_tree_newyear_9x16.mp4',150)
def sA(i,n): return zoom(snow.next(),1.0+0.10*i/n,0.56).astype(np.float32)
def sB(i,n): return zoom(p1,1.0+0.06*i/n).astype(np.float32)
def sC(i,n): return zoom(p2,1.06-0.06*i/n).astype(np.float32)
def sD(i,n): return ny.next().astype(np.float32)
scenes=[(int(6.0*FPS),sA,'A'),(int(2.6*FPS),sB,'B'),(int(2.6*FPS),sC,'C'),(int(3.0*FPS),sD,'D')]
XF=9
cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
     '-c:v','libx264','-profile:v','high','-pix_fmt','yuv420p','-crf','17','-preset','slow','-movflags','+faststart',
     B+'snow_globe/ataria_snow_globe_reels_hook_9x16.mp4']
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
def emit(f): p.stdin.write(np.clip(f,0,255).astype(np.uint8).tobytes())
buf=[]; total=0
for si,(n,fn,tag) in enumerate(scenes):
    for i in range(n):
        f=fn(i,n)
        if tag=='A':
            a=hook[1]*np.clip(min((i-6)/10,(int(4.2*FPS)-i)/10),0,1); f=f*(1-a)+hook[0]*a
        if tag in 'BC':
            k=i if tag=='B' else i+n
            a=real[1]*np.clip(min((k-4)/8,(2*n-6-k)/8),0,1); f=f*(1-a)+real[0]*a
        if si>0 and i<XF:
            w=(i+1)/(XF+1); buf[i]=buf[i]*(1-w)+f*w
            if i==XF-1:
                for b in buf: emit(b); total+=1
                buf=[]
            continue
        buf.append(f)
        if si<len(scenes)-1:
            while len(buf)>XF: emit(buf.pop(0)); total+=1
        else:
            emit(buf.pop(0)); total+=1
for b in buf: emit(b); total+=1
p.stdin.close(); p.wait(); print(total/FPS,'s')
