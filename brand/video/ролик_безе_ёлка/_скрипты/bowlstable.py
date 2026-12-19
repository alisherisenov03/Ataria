import cv2,numpy as np,subprocess,sys
sys.path.insert(0,'.')
from bowl import align
V='take5_detail.mp4'; OUT=sys.argv[1]; S=float(sys.argv[2]) if len(sys.argv)>2 else 1.12
W,H=1080,1920; FPS=24
cap=cv2.VideoCapture(V); frames=[]
while True:
    ok,f=cap.read()
    if not ok: break
    frames.append(f)
clean=frames[int(10.4*FPS)]
def fgmask(f,c):
    d=cv2.GaussianBlur(cv2.absdiff(f,c).max(2),(0,0),3)
    m=(d>22).astype(np.uint8)
    m[:int(H*0.565)]=0; m[int(H*0.835):]=0; m[:,int(W*0.62):]=0
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((9,9),np.uint8))
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((41,41),np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(m)
    if n<=1: return None
    k=1+np.argmax(st[1:,cv2.CC_STAT_AREA])
    if st[k,cv2.CC_STAT_AREA]<4000: return None
    m=(l==k).astype(np.uint8)
    ff=m.copy(); mk=np.zeros((H+2,W+2),np.uint8); cv2.floodFill(ff,mk,(W-1,0),1); return m|(1-ff)
def anchor(m):
    ys,xs=np.nonzero(m>0.5); yb=ys.max(); low=xs[ys>yb-60]; return np.array([(low.min()+low.max())/2,yb],np.float32)
# pass 1: masks & anchors
i0=int(10.6*FPS); masks={}; anc={}
for i in range(i0,len(frames)):
    m=fgmask(frames[i],align(clean,frames[i]))
    if m is not None: masks[i]=m.astype(np.float32); anc[i]=anchor(m)
RS=int(13.2*FPS)
rest=[i for i in masks if i>=RS]
Ms=(np.mean([masks[i] for i in rest],0)>0.3).astype(np.uint8)
Ms=cv2.dilate(Ms,np.ones((11,11),np.uint8)).astype(np.float32)
As=np.median(np.array([anc[i] for i in rest]),0).astype(np.float32)
print('rest frames',len(rest),'static anchor',As)
p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-',
  '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p',OUT],stdin=subprocess.PIPE)
mE=None; A=None; T0=None
for i,f in enumerate(frames):
    t=i/FPS
    if i in masks or i>=RS:
        if i in masks:
            mE=masks[i] if mE is None else 0.5*mE+0.5*np.maximum(masks[i],mE*0.0)
            a=anc[i]; A=a if A is None else 0.7*A+0.3*a
        if T0 is None: T0=t
        b=np.clip((t-12.9)/0.3,0,1)                     # hand-over to static mask/anchor
        m=Ms*b+(mE if mE is not None else Ms)*(1-b); m=np.maximum(m, Ms*b)
        Au=As*b+A*(1-b)
        Se=1+(S-1)*min(1.0,(t-T0)/0.6)
        M=np.float32([[Se,0,Au[0]*(1-Se)],[0,Se,Au[1]*(1-Se)]])
        fs=cv2.warpAffine(f,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        ms=cv2.GaussianBlur(cv2.warpAffine(m,M,(W,H)),(0,0),3.0)[...,None]
        f=np.clip(f*(1-ms)+fs*ms,0,255).astype(np.uint8)
    p.stdin.write(f.tobytes())
p.stdin.close(); p.wait()
