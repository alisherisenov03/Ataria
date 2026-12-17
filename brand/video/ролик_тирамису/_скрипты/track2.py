import cv2,numpy as np
cap=cv2.VideoCapture('genA.mp4'); F=[]
while True:
    ok,f=cap.read()
    if not ok: break
    F.append(f)
N=len(F); last=N-1
Q=np.float32([[627,493],[710,489],[708,570],[625,573]])
G=[cv2.GaussianBlur(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),(0,0),1.2).astype(np.float32) for f in F]
quads={last:Q.copy()}
for i in range(last,15,-1):
    q=quads[i]
    # template = region around badge in frame i (margin 40), find homography mapping it into frame i-1
    x0,y0=np.floor(q.min(0)-45).astype(int); x1,y1=np.ceil(q.max(0)+45).astype(int)
    x0=max(x0,0);y0=max(y0,0);x1=min(x1,719);y1=min(y1,1279)
    tpl=G[i][y0:y1,x0:x1]
    W=np.eye(3,dtype=np.float32); W[0,2]=x0; W[1,2]=y0
    try:
        cc,W=cv2.findTransformECC(tpl,G[i-1],W,cv2.MOTION_HOMOGRAPHY,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,100,1e-5),None,1)
    except cv2.error as e:
        print('ecc fail',i); quads[i-1]=q; continue
    # W maps template coords -> frame i-1 coords
    qt=(q-[x0,y0]).reshape(-1,1,2).astype(np.float32)
    quads[i-1]=cv2.perspectiveTransform(qt,W).reshape(4,2)
np.save('quads2.npy',np.array([quads.get(i,np.full((4,2),np.nan)) for i in range(N)]))
t=[]
for i in [20,30,40,47,55,62,70,89]:
    f=F[i].copy(); cv2.polylines(f,[quads[i].astype(np.int32)],True,(0,0,255),2); t.append(cv2.resize(f[250:850,380:720],(200,353)))
cv2.imwrite('qchk2.jpg',np.hstack(t))
