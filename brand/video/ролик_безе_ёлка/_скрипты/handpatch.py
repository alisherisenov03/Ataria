import cv2,numpy as np,subprocess
REF_I=324
src=cv2.imread('hand_src.png'); fix=cv2.imread('hand_fix_1080.png'); H,W=src.shape[:2]
# align fix -> src using background outside the hand
g1=cv2.cvtColor(fix,cv2.COLOR_BGR2GRAY); g0=cv2.cvtColor(src,cv2.COLOR_BGR2GRAY)
m=np.full((H,W),255,np.uint8); m[1150:1700,0:650]=0
sift=cv2.SIFT_create(5000); k1,d1=sift.detectAndCompute(g1,m); k0,d0=sift.detectAndCompute(g0,m)
mm=cv2.BFMatcher().knnMatch(d1,d0,k=2); g=[a for a,b in (x for x in mm if len(x)==2) if a.distance<0.7*b.distance]
Hm,_=cv2.findHomography(np.float32([k1[a.queryIdx].pt for a in g]),np.float32([k0[a.trainIdx].pt for a in g]),cv2.RANSAC,2.0)
fix=cv2.warpPerspective(fix,Hm,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def skin(im):
    y=cv2.cvtColor(im,cv2.COLOR_BGR2YCrCb); s=((y[...,1]>138)&(y[...,1]<185)&(y[...,2]>80)&(y[...,2]<135)).astype(np.uint8)
    roi=np.zeros_like(s); roi[1150:1700,0:700]=1; s&=roi
    s=cv2.morphologyEx(s,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); s=cv2.morphologyEx(s,cv2.MORPH_CLOSE,np.ones((25,25),np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(s); k=1+np.argmax(st[1:,cv2.CC_STAT_AREA]); return (l==k).astype(np.uint8)
M=cv2.dilate(skin(src)|skin(fix),np.ones((21,21),np.uint8)).astype(np.float32)
M=cv2.GaussianBlur(M,(0,0),6)
# colour match fix to src inside mask ring
sel=M>0.5; fix=np.clip(fix.astype(np.float32)+(src[sel].mean(0)-fix[sel].mean(0))*0.7,0,255)
cv2.imwrite('handmask_v.jpg',(M*255).astype(np.uint8)[1100:1750,0:700])
# per-frame motion of the hand region relative to REF (ECC affine)
ys,xs=np.nonzero(M>0.3); x0,x1,y0,y1=max(0,xs.min()-30),xs.max()+30,max(0,ys.min()-30),ys.max()+30
tmpl=g0[y0:y1,x0:x1].astype(np.float32)
cap=cv2.VideoCapture('final7.mp4'); frames=[]
while True:
    ok,f=cap.read()
    if not ok: break
    frames.append(f)
p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-',
  '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p','hand_fixed_noaudio.mp4'],stdin=subprocess.PIPE)
I0=int(12.4*24); warp=np.eye(2,3,dtype=np.float32); log=[]
order=list(range(REF_I,len(frames)))+list(range(REF_I-1,I0-1,-1))
warps={}
w=np.eye(2,3,dtype=np.float32)
for i in range(REF_I,len(frames)):
    g=cv2.cvtColor(frames[i],cv2.COLOR_BGR2GRAY).astype(np.float32)[y0:y1,x0:x1]
    try: _,w=cv2.findTransformECC(tmpl,g,w.copy(),cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,80,1e-5),None,5)
    except cv2.error: pass
    warps[i]=w.copy()
w=np.eye(2,3,dtype=np.float32)
for i in range(REF_I-1,I0-1,-1):
    g=cv2.cvtColor(frames[i],cv2.COLOR_BGR2GRAY).astype(np.float32)[y0:y1,x0:x1]
    try: _,w=cv2.findTransformECC(tmpl,g,w.copy(),cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,80,1e-5),None,5)
    except cv2.error: pass
    warps[i]=w.copy()
for i,f in enumerate(frames):
    if i>=I0:
        w=warps[i]; T=np.vstack([w,[0,0,1]]).astype(np.float64)
        Sh=np.array([[1,0,x0],[0,1,y0],[0,0,1]],float); Tf=Sh@T@np.linalg.inv(Sh)   # crop-coords -> full
        A=Tf[:2]
        pf=cv2.warpAffine(fix.astype(np.float32),A,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        pm=cv2.warpAffine(M,A,(W,H))[...,None]
        a=min(1.0,(i-I0+1)/6)
        f=np.clip(f*(1-pm*a)+pf*pm*a,0,255).astype(np.uint8)
        if i%12==0: log.append((round(i/24,2),np.round(A[:,2],1).tolist()))
    p.stdin.write(f.tobytes())
p.stdin.close(); p.wait(); print(log)
