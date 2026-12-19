import cv2,numpy as np,subprocess,sys
sys.path.insert(0,'.')
from bowl import frame_at,align
V='take5_detail.mp4'; OUT=sys.argv[1]; S=float(sys.argv[2]) if len(sys.argv)>2 else 1.12
clean=frame_at(V,10.4)
def fgmask(f,c):
    H,W=f.shape[:2]
    d=cv2.GaussianBlur(cv2.absdiff(f,c).max(2),(0,0),3)
    m=(d>22).astype(np.uint8)
    m[:int(H*0.56)]=0; m[int(H*0.835):]=0; m[:,int(W*0.64):]=0
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((9,9),np.uint8))
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((41,41),np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(m)
    if n<=1: return None
    k=1+np.argmax(st[1:,cv2.CC_STAT_AREA])
    if st[k,cv2.CC_STAT_AREA]<4000: return None
    m=(l==k).astype(np.uint8)
    ff=m.copy(); h,w=m.shape; mk=np.zeros((h+2,w+2),np.uint8); cv2.floodFill(ff,mk,(w-1,0),1); m=m|(1-ff)
    return m
cap=cv2.VideoCapture(V); fps=24; W,H=1080,1920
p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-',
  '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p',OUT],stdin=subprocess.PIPE)
i=0; A=None; dbg=[]; T0=None
while True:
    ok,f=cap.read()
    if not ok: break
    t=i/fps
    if t>=10.6:
        c=align(clean,f); m=fgmask(f,c)
        if m is not None:
            ys,xs=np.nonzero(m); yb=ys.max()
            low=xs[ys>yb-60]; ax=(low.min()+low.max())/2
            a=np.array([ax,yb],np.float32)
            A=a if A is None else 0.7*A+0.3*a
            if T0 is None: T0=t
            Se=1+(S-1)*min(1.0,(t-T0)/0.6)
            M=np.float32([[Se,0,A[0]*(1-Se)],[0,Se,A[1]*(1-Se)]])
            fs=cv2.warpAffine(f,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
            ms=cv2.warpAffine(m.astype(np.float32),M,(W,H))
            ms=cv2.GaussianBlur(ms,(0,0),2.5)[...,None]
            f=(f*(1-ms)+fs*ms).astype(np.uint8)
            if i%24==0: dbg.append((round(t,1),int(A[0]),int(A[1])))
    p.stdin.write(f.tobytes()); i+=1
p.stdin.close(); p.wait(); print(dbg)
