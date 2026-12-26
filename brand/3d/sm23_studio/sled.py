"""Привязка к стене: движение кадра относительно первого. python3 sled.py CLIP.mp4 x0 y0 x1 y1 OUT.npy [partial|affine]  (координаты 1080x1920)"""
import cv2,sys,numpy as np
v,x0,y0,x1,y1,o=sys.argv[1:7]; c=cv2.VideoCapture(v); L=[]
while 1:
    k,f=c.read()
    if not k: break
    L.append(cv2.cvtColor(f,6))
h,w=L[0].shape; s=w/1080; m=np.zeros((h,w),np.uint8); m[int(int(y0)*s):int(int(y1)*s),int(int(x0)*s):int(int(x1)*s)]=255; T=np.eye(3); R=[T.copy()]; box=np.float32([[int(x0),int(y0)],[int(x1),int(y0)],[int(x1),int(y1)],[int(x0),int(y1)]])*s; bad=0
for a,b in zip(L,L[1:]):
    q=cv2.perspectiveTransform(box[None],T)[0]; m=np.zeros((h,w),np.uint8); cv2.fillConvexPoly(m,q.astype(np.int32),255)
    p=cv2.goodFeaturesToTrack(a,500,.004,6,mask=m); r,st,_=cv2.calcOpticalFlowPyrLK(a,b,p,None,winSize=(25,25),maxLevel=3); bk,s2,_=cv2.calcOpticalFlowPyrLK(b,a,r,None,winSize=(25,25),maxLevel=3); g=(st[:,0]==1)&(np.abs(bk-p).max((1,2))<.4)
    M,i=cv2.estimateAffinePartial2D(p[g],r[g],method=cv2.RANSAC,ransacReprojThreshold=.35,maxIters=5000,confidence=.999)
    if M is None: M=np.eye(3)[:2]; bad+=1
    T=np.vstack([M,[0,0,1]])@T; R.append(T.copy())
S=np.diag([1/s,1/s,1]); R=np.array([S@t@np.linalg.inv(S) for t in R]); 
from scipy.ndimage import gaussian_filter1d
R=gaussian_filter1d(R,2.0,axis=0,mode='nearest'); R[:]=[r@np.linalg.inv(R[0]) for r in R]; np.save(o,R); print(v,len(R),'сбоев',bad,'масштаб в конце %.3f'%np.hypot(R[-1][0,0],R[-1][1,0]),'сдвиг',R[-1][:2,2].round(1))
