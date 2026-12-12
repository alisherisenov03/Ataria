import cv2,numpy as np,sys
def frame_at(path,t):
    cap=cv2.VideoCapture(path); cap.set(cv2.CAP_PROP_POS_FRAMES,int(round(t*24))); ok,f=cap.read(); return f
sift=cv2.SIFT_create(4000); bf=cv2.BFMatcher()
def align(src,dst):
    H,W=dst.shape[:2]
    m=np.zeros(dst.shape[:2],np.uint8); m[int(H*0.12):int(H*0.85),int(W*0.5):]=255
    ka,da=sift.detectAndCompute(cv2.cvtColor(src,cv2.COLOR_BGR2GRAY),m)
    kb,db=sift.detectAndCompute(cv2.cvtColor(dst,cv2.COLOR_BGR2GRAY),m)
    mm=bf.knnMatch(da,db,k=2); g=[a for a,b in (x for x in mm if len(x)==2) if a.distance<0.72*b.distance]
    pa=np.float32([ka[a.queryIdx].pt for a in g]); pb=np.float32([kb[a.trainIdx].pt for a in g])
    Hm,_=cv2.findHomography(pa,pb,cv2.RANSAC,2.5); return cv2.warpPerspective(src,Hm,(W,H),borderMode=cv2.BORDER_REPLICATE)
def fgmask(f,clean):
    H,W=f.shape[:2]
    d=cv2.GaussianBlur(cv2.absdiff(f,clean).max(2),(0,0),3)
    m=(d>22).astype(np.uint8)
    m[:int(H*0.50)]=0; m[:,int(W*0.80):]=0
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((9,9),np.uint8))
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((41,41),np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(m)
    if n<=1: return m*0
    k=1+np.argmax(st[1:,cv2.CC_STAT_AREA]); m=(l==k).astype(np.uint8)
    # fill holes
    ff=m.copy(); h,w=m.shape; mk=np.zeros((h+2,w+2),np.uint8); cv2.floodFill(ff,mk,(w-1,0),1); m=m|(1-ff)
    return m
if __name__=='__main__':
    V='take5_detail.mp4'; clean=frame_at(V,10.4)
    out=[]
    for t in (11.2,12.0,13.0,14.9):
        f=frame_at(V,t); c=align(clean,f); m=fgmask(f,c)
        vis=f.copy(); vis[m>0]=(0.5*vis[m>0]+[0,0,127]).astype(np.uint8)
        out.append(cv2.resize(vis,(270,480)))
    cv2.imwrite('bowlmask.jpg',np.hstack(out))
