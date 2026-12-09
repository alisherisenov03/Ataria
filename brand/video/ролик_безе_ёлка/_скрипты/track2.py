import cv2,numpy as np
SRC='take6.mp4'; R=cv2.imread('G2_wide.png'); Rh,Rw=R.shape[:2]; W,H=1080,1920
sift=cv2.SIFT_create(6000); bf=cv2.BFMatcher()
def feats(box):
    m=np.zeros((Rh,Rw),np.uint8); x0,y0,x1,y1=box; m[y0:y1,x0:x1]=255
    return sift.detectAndCompute(cv2.cvtColor(R,cv2.COLOR_BGR2GRAY),m)
HEAD=feats((820,700,1536,1560))     # tilted head side face (logo, pills, display)
BASE=feats((900,1600,1400,2250))    # lower body (lever, knob)
corners=np.float32([[0,0],[Rw,0],[Rw,Rh],[0,Rh]]).reshape(-1,1,2)
cap=cv2.VideoCapture(SRC); i=0; rows=[]
while True:
    ok,f=cap.read()
    if not ok: break
    t=i/24
    if t>=6.5:
        up=cv2.resize(f,(W,H),interpolation=cv2.INTER_LANCZOS4); g=cv2.cvtColor(up,cv2.COLOR_BGR2GRAY)
        kf,df=sift.detectAndCompute(g,None)
        row=[i]
        for kr,dr in (HEAD,BASE):
            C=np.full(8,np.nan); n=0
            m=bf.knnMatch(dr,df,k=2); gd=[a for a,b in (x for x in m if len(x)==2) if a.distance<0.75*b.distance]
            if len(gd)>=10:
                pa=np.float32([kr[a.queryIdx].pt for a in gd]); pb=np.float32([kf[a.trainIdx].pt for a in gd])
                Hm,inl=cv2.findHomography(pa,pb,cv2.RANSAC,2.5)
                if Hm is not None: n=int(inl.sum()); C=cv2.perspectiveTransform(corners,Hm).reshape(-1)
            row+= [n]+list(C)
        rows.append(row)
    i+=1
A=np.array(rows,float); np.save('track6b.npy',A)
for r in A[::6]: print(round(r[0]/24,2),'head inl',int(r[1]),'base inl',int(r[10]))
