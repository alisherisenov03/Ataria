# grey turn (0-1.4s) + light sweep + silk turn (4.62-end) -> clean 9:16 transformation
import cv2,numpy as np,subprocess
S='/tmp/claude-0/s/712538678099/scratchpad/'; W,H,FPS=1080,1920,30
def rd(p):
    c=cv2.VideoCapture(p); o=[]
    while True:
        ok,x=c.read()
        if not ok: return o
        o.append(x)
A,B=rd(S+'ga.mp4'),rd(S+'sb.mp4'); print(len(A),len(B))
NA,NB,X=int(2.5*FPS),int(3.0*FPS),12
fa=lambda u:u**1.6                      # accelerate into the flash
fb=lambda u:1-(1-u)**2.2                # ease out of it
def fr(L,v):
    v=min(max(v,0),1)*(len(L)-1); a=int(v); b=min(a+1,len(L)-1); x=cv2.addWeighted(L[a],1-(v-a),L[b],v-a,0)
    z=H/x.shape[0]; x=cv2.resize(x,(round(x.shape[1]*z),H),interpolation=cv2.INTER_LANCZOS4); o=(x.shape[1]-W)//2
    return x[:,max(o,0):max(o,0)+W].astype(np.float32) if o>=0 else cv2.resize(x,(W,H)).astype(np.float32)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); g=np.exp(-(((xx-540)/520)**2+((yy-950)/430)**2))[...,None]
T=NA+NB-X
q=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-profile:v','high','-pix_fmt','yuv420p','-crf','17','-preset','fast','-movflags','+faststart','ataria_turn_silk_9x16.mp4'],stdin=subprocess.PIPE)
for i in range(T):
    j=i-(NA-X)
    if j<0: x=fr(A,fa(i/(NA-1)))
    elif j<X:
        u=(j+1)/(X+1); u=u*u*(3-2*u); x=fr(A,fa(i/(NA-1)))*(1-u)+fr(B,fb(j/(NB-1)))*u
    else: x=fr(B,fb(j/(NB-1)))
    f=np.exp(-((j-X/2)/6.0)**2)                       # light burst centred on the swap
    if f>.01: x=x+(np.array([236,246,255],np.float32)-x)*np.clip(g*f*.93+f*.12,0,1)
    q.stdin.write(np.clip(x,0,255).astype(np.uint8).tobytes())
q.stdin.close(); q.wait(); print(T/FPS)
