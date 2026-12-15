import cv2,numpy as np,subprocess
REF=324; A0=302
def grab(path,idx):
    c=cv2.VideoCapture(path); c.set(cv2.CAP_PROP_POS_FRAMES,idx); ok,f=c.read(); return f
def skin(im):
    y=cv2.cvtColor(im,cv2.COLOR_BGR2YCrCb); s=((y[...,1]>138)&(y[...,1]<185)&(y[...,2]>80)&(y[...,2]<135)).astype(np.uint8)
    roi=np.zeros_like(s); roi[1100:1750,0:760]=1; s&=roi
    s=cv2.morphologyEx(s,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); s=cv2.morphologyEx(s,cv2.MORPH_CLOSE,np.ones((25,25),np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(s)
    if n<2: return s
    k=1+np.argmax(st[1:,cv2.CC_STAT_AREA]); return (l==k).astype(np.uint8)
rawref=grab('final7.mp4',REF); fixref=grab('final8.mp4',REF).astype(np.float32)   # final8 @REF = clean 5-finger hand
gref=cv2.cvtColor(rawref,cv2.COLOR_BGR2GRAY); skref=skin(fixref.astype(np.uint8))
H,W=rawref.shape[:2]; gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
c7=cv2.VideoCapture('final7.mp4'); c8=cv2.VideoCapture('final8.mp4')
p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-',
  '-c:v','libx264','-crf','12','-preset','slow','-pix_fmt','yuv420p','hand1080_v2.mp4'],stdin=subprocess.PIPE)
masks=[]; i=0
while True:
    ok,r=c7.read(); ok8,f8=c8.read()
    if not ok: break
    out=r.copy(); region=np.zeros((H,W),np.float32)
    if i>=A0:
        gi=cv2.cvtColor(r,cv2.COLOR_BGR2GRAY)
        flow=cv2.calcOpticalFlowFarneback(gi,gref,None,0.5,5,31,5,7,1.5,0); flow=cv2.GaussianBlur(flow,(0,0),5)
        warped=cv2.remap(fixref,gx+flow[...,0],gy+flow[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        sk=skin(r); wref=cv2.remap(skref,gx+flow[...,0],gy+flow[...,1],cv2.INTER_NEAREST)
        u=np.maximum(sk,wref); ys,xs=np.nonzero(u)
        band=np.zeros_like(u)
        if ys.size:
            y0=int(ys.min()+0.38*(ys.max()-ys.min())); band[y0:,:]=1
        m=cv2.dilate(u&band,np.ones((13,13),np.uint8)).astype(np.float32); m=cv2.GaussianBlur(m,(0,0),5)[...,None]
        a=min(1.0,(i-A0+1)/6)
        out=np.clip(r*(1-m*a)+warped*m*a,0,255).astype(np.uint8)
        # region to replace in 4K: new hand + wherever old patch differed
        old=(cv2.absdiff(f8,r).max(2)>10).astype(np.uint8); old[:1050]=0; old[:,820:]=0
        region=np.maximum(cv2.dilate(old,np.ones((15,15),np.uint8)).astype(np.float32),m[...,0]>0.02)
    masks.append(cv2.resize(region,(W//4,H//4)))
    p.stdin.write(out.tobytes()); i+=1
p.stdin.close(); p.wait(); np.save('region_masks.npy',np.array(masks,np.float32)); print('ok',i)
