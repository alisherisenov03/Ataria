import cv2,numpy as np,sys
cap=cv2.VideoCapture('genA3.mp4');F=[]
while True:
    ok,f=cap.read()
    if not ok: break
    F.append(f)
N=len(F); L=N-1; Hh,Ww=F[0].shape[:2]
headpoly=np.int32([[100,330],[705,330],[705,640],[600,640],[600,560],[100,560]])
band=np.int32([[92,362],[705,342],[712,402],[230,426],[92,422]])
corner=np.int32([[96,378],[152,378],[152,414],[96,414]])
sift=cv2.SIFT_create(4000); bf=cv2.BFMatcher()
gL=cv2.cvtColor(F[L],cv2.COLOR_BGR2GRAY); mL=np.zeros_like(gL); cv2.fillPoly(mL,[headpoly],255)
kL,dL=sift.detectAndCompute(gL,mL)
H={L:np.eye(3)}
for i in range(L-1,29,-1):
    g=cv2.cvtColor(F[i],cv2.COLOR_BGR2GRAY); k,d=sift.detectAndCompute(g,None)
    m=bf.knnMatch(dL,d,k=2); gd=[a for a,b in m if a.distance<0.72*b.distance]; h=None
    if len(gd)>=20:
        pa=np.float32([kL[a.queryIdx].pt for a in gd]); pb=np.float32([k[a.trainIdx].pt for a in gd])
        h,inl=cv2.findHomography(pa,pb,cv2.RANSAC,2.5)
        if h is None or inl.sum()<18: h=None
    if h is None:
        ga=cv2.cvtColor(F[i+1],cv2.COLOR_BGR2GRAY); mm=cv2.warpPerspective(mL,H[i+1],(Ww,Hh))
        ka,da=sift.detectAndCompute(ga,mm); mt=bf.knnMatch(da,d,k=2); gd=[a for a,b in mt if a.distance<0.75*b.distance]
        pa=np.float32([ka[a.queryIdx].pt for a in gd]); pb=np.float32([k[a.trainIdx].pt for a in gd])
        hh,_=cv2.findHomography(pa,pb,cv2.RANSAC,2.5); h=hh@H[i+1]
    H[i]=h
Q=np.float32([[95,350],[710,350],[710,420],[95,420]]).reshape(-1,1,2)
idx=list(range(30,N)); C=np.array([cv2.perspectiveTransform(Q,H[i]).reshape(8) for i in idx]); Cs=C.copy()
for j in range(8):
    y=np.pad(C[:,j],3,mode='edge'); Cs[:,j]=np.convolve(y,np.ones(7)/7,'valid')
def skin(f):
    ycc=cv2.cvtColor(f,cv2.COLOR_BGR2YCrCb); m=((ycc[...,1]>138)&(ycc[...,1]<178)&(ycc[...,2]>80)&(ycc[...,2]<128)).astype(np.uint8)
    return cv2.GaussianBlur(cv2.dilate(m,np.ones((3,3),np.uint8)).astype(np.float32),(0,0),3)
SK={i:skin(F[i]) for i in idx}
fw={};prev=None
for i in idx:
    prev=SK[i] if prev is None else np.maximum(SK[i],prev*0.7); fw[i]=prev
bw={};prev=None
for i in reversed(idx):
    prev=SK[i] if prev is None else np.maximum(SK[i],prev*0.7); bw[i]=prev
out=[f.copy() for f in F]
for n,i in enumerate(idx):
    Hi=cv2.getPerspectiveTransform(Q.reshape(4,2),Cs[n].reshape(4,2).astype(np.float32))
    f=F[i]
    mb=np.zeros((Hh,Ww),np.uint8); cv2.fillPoly(mb,[band],255); mb=cv2.warpPerspective(mb,Hi,(Ww,Hh))
    if i>=72: cv2.rectangle(mb,(150,330),(715,428),255,-1)
    pz=np.zeros((Hh,Ww),np.uint8); cv2.rectangle(pz,(566,422),(672,530),255,-1); pz=cv2.warpPerspective(pz,Hi,(Ww,Hh))
    pz=cv2.dilate(pz,np.ones((15,15),np.uint8)); mb[pz>0]=0
    mc=np.zeros((Hh,Ww),np.uint8); cv2.fillPoly(mc,[corner],255); mc=cv2.warpPerspective(mc,Hi,(Ww,Hh))
    op1=cv2.morphologyEx(f,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
    op2=cv2.morphologyEx(f,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13)))
    op1=cv2.GaussianBlur(op1,(0,0),1.2); op2=cv2.GaussianBlur(op2,(0,0),2)
    a1=cv2.GaussianBlur(mb.astype(np.float32)/255,(0,0),3)*0.9
    a2=cv2.GaussianBlur(mc.astype(np.float32)/255,(0,0),4)*0.75
    sk=1-np.clip(np.maximum(fw[i],bw[i]),0,1)
    ff=f.astype(np.float32)
    sk=sk*min(1.0,(i-29)/6.0)
    t1=np.minimum(ff,op1.astype(np.float32)); t2=np.minimum(ff,op2.astype(np.float32))
    ff=ff*(1-(a1*sk)[...,None])+t1*(a1*sk)[...,None]
    ff=ff*(1-(a2*sk)[...,None])+t2*(a2*sk)[...,None]
    out[i]=np.clip(ff,0,255).astype(np.uint8)
Wr=cv2.VideoWriter('genA3s.mp4',cv2.VideoWriter_fourcc(*'mp4v'),30,(Ww,Hh))
for f in out: Wr.write(f)
Wr.release()
np.save('dummy.npy',0)
rows=[]
for i in [40,70,95,119]:
    a=F[i][300:560,60:720]; b=out[i][300:560,60:720]
    rows.append(np.hstack([cv2.resize(a,(495,195)),np.full((195,6,3),255,np.uint8),cv2.resize(b,(495,195))]))
cv2.imwrite('strip_cmp.jpg',np.vstack(rows))
