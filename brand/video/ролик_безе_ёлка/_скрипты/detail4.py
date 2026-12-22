import cv2,numpy as np,subprocess,sys
OUT=sys.argv[1]; R=cv2.imread('G2_wide.png'); Rh,Rw=R.shape[:2]; W,H=1080,1920
def median_filter(y,size):
    h=size//2; yp=np.pad(y,h,mode='edge'); return np.array([np.median(yp[i:i+size]) for i in range(len(y))])
def gsmooth(y,s):
    r=int(3*s); k=np.exp(-0.5*(np.arange(-r,r+1)/s)**2); k/=k.sum(); return np.convolve(np.pad(y,r,mode='edge'),k,'valid')
A=np.load('track6b.npy'); fr=A[:,0].astype(int)
def track(col_n,col_c,t0,minin):
    n=A[:,col_n]; C=A[:,col_c:col_c+8].copy()
    sel=fr/24>=t0; idx=np.where(sel)[0]; g=(n[idx]>=minin)&~np.isnan(C[idx]).any(1)
    Cs=C[idx].copy(); x=np.arange(len(idx))
    for k in range(8):
        y=Cs[:,k].copy(); y[~g]=np.interp(x[~g],x[g],y[g])
        med=median_filter(y,9); bad=np.abs(y-med)>12; y[bad]=np.interp(x[bad],x[~bad],y[~bad])
        Cs[:,k]=gsmooth(y,1.5)
    return {int(fr[j]):Cs[q] for q,j in enumerate(idx)}
HEAD=track(1,2,6.5,18); BASE=track(10,11,9.5,15)
panel=np.int32([(1270,1080),(1405,1170),(1305,1505),(1095,1475),(1085,1300)])
logo=np.int32(cv2.boxPoints(((1030,962),(250,95),35)))
mh=np.zeros((Rh,Rw),np.uint8); cv2.fillPoly(mh,[panel,logo],255); mh=cv2.GaussianBlur(mh.astype(np.float32)/255,(0,0),5)
mb=np.zeros((Rh,Rw),np.uint8); cv2.circle(mb,(1130,1930),122,255,-1); mb=cv2.GaussianBlur(mb.astype(np.float32)/255,(0,0),5)
src=np.float32([[0,0],[Rw,0],[Rw,Rh],[0,Rh]])
def apply(up,Cq,mask,a):
    Hs=cv2.getPerspectiveTransform(src,np.float32(Cq).reshape(4,2))
    wr=cv2.warpPerspective(R,Hs,(W,H),flags=cv2.INTER_AREA).astype(np.float32)
    wm=cv2.warpPerspective(mask,Hs,(W,H))[...,None]; s=wm[...,0]>0.5
    if s.sum()>300: wr=np.clip(wr+(up[s].mean(0)-wr[s].mean(0))*0.8,0,255)
    return (up*(1-wm*a)+wr*(wm*a)).astype(np.uint8)
cap=cv2.VideoCapture('take6.mp4')
p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-',
  '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p',OUT],stdin=subprocess.PIPE)
i=0; fb=None
while True:
    ok,f=cap.read()
    if not ok: break
    up=cv2.resize(f,(W,H),interpolation=cv2.INTER_LANCZOS4)
    bl=cv2.GaussianBlur(up,(0,0),1.2); up=cv2.addWeighted(up,1.6,bl,-0.6,0)
    if i in HEAD: up=apply(up,HEAD[i],mh,1.0)
    if i in BASE:
        fb=i if fb is None else fb; up=apply(up,BASE[i],mb,min(1.0,(i-fb+1)/12))
    p.stdin.write(up.tobytes()); i+=1
p.stdin.close(); p.wait(); print('ok',i)
