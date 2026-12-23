# 3 Hailuo clips -> one 9:16 reel with captions. Usage: build_reel.py [seconds_per_clip]
import cv2,numpy as np,subprocess,sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
D='/home/user/Ataria/brand/photos/positions_reel/'; W,H,FPS=1080,1920,30
SEC=float(sys.argv[1]) if len(sys.argv)>1 else 4.6; XF=8
FONT='/home/user/Ataria/brand/photos/pillow1_silk/_src/fonts/CormorantGaramond[wght].ttf'
def font(s,w):
    f=ImageFont.truetype(FONT,s); f.set_variation_by_axes([w]); return f
def layer(lines):
    t=Image.new('L',(W,H),0); d=ImageDraw.Draw(t)
    for s,f,y in lines: d.text(((W-d.textlength(s,font=f))/2,y),s,font=f,fill=255)
    g=np.asarray(t.filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.GaussianBlur(26))).astype(np.float32)/255*.62
    return g[...,None],(np.asarray(t).astype(np.float32)/255)[...,None]
def put(x,l,a):
    if a<=0: return x
    g,t=l; x=x*(1-g*a)+np.array([236,244,252],np.float32)*g*a
    return x*(1-t*a)+np.array([69,58,125],np.float32)*t*a
T='/tmp/claude-0/s/712538678099/scratchpad/'
# trimmed sources (clean parts only): s1 0-5s @30, s2 0-2.0s @60 interp, s3 0-1.6s @60 interp
C=[('s1.mp4',4.8,1.0),('s2.mp4',3.8,.95),('s3.mp4',5.2,.8)]   # file, seconds in reel, speed
def pp(t,L):                                   # smooth forward/back (breathing) time map
    return (1-np.cos(np.pi*(t%(2*L))/L))/2*L
hook=layer([('Одна подушка —',font(84,600),300),('три любимые позы',font(92,700),396)])
cap=[layer([(s,font(104,700),340)]) for s in ('На спине','На боку','На животе')]
end=layer([('Шёлковая «Бабочка»',font(88,700),310),('ATARIA',font(76,600),420)])
def frames(p):
    c=cv2.VideoCapture(T+p); s=c.get(cv2.CAP_PROP_FPS); o=[]; i=0
    while True:
        ok,x=c.read()
        if not ok: return s,o
        o.append(x)
fade=lambda i,a,b:float(np.clip(min((i-a)/8,(b-i)/8),0,1))
q=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-profile:v','high','-pix_fmt','yuv420p','-crf','17','-preset','fast','-movflags','+faststart',D+'ataria_positions_reel_9x16.mp4'],stdin=subprocess.PIPE)
tail=[]; tot=0
def emit(x):
    global tot; q.stdin.write(np.clip(x,0,255).astype(np.uint8).tobytes()); tot+=1
for k,(p,sec,sp) in enumerate(C):
    s,F=frames(p); n=int(sec*FPS); L=(len(F)-1)/s; seg=[]
    for i in range(n):
        tt=i/FPS*sp; tt=min(tt,L) if k==0 else pp(tt,L); x=F[min(int(round(tt*s)),len(F)-1)]
        h,w=x.shape[:2]; z=max(W/w,H/h); x=cv2.resize(x,(round(w*z),round(h*z)),interpolation=cv2.INTER_LANCZOS4)
        yy=(x.shape[0]-H)//2; xx=(x.shape[1]-W)//2; x=x[yy:yy+H,xx:xx+W].astype(np.float32)
        if k==0: x=put(x,hook,fade(i,-8,66)); x=put(x,cap[0],fade(i,68,n-6))
        elif k==1: x=put(x,cap[1],fade(i,8,n-6))
        else: x=put(x,cap[2],fade(i,8,n-66)); x=put(x,end,fade(i,n-62,n+9))
        if tail and i<XF: u=(i+1)/(XF+1); emit(tail[i]*(1-u)+x*u); continue
        seg.append(x)
        while len(seg)>XF: emit(seg.pop(0))
    tail=seg
for x in tail: emit(x)
q.stdin.close(); q.wait(); print(round(tot/FPS,2),'s')
