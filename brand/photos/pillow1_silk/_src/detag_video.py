# usage: detag_video.py in.mp4 out.mp4 x0 y0 x1 y1 dy thr
import sys, cv2, numpy as np
inp,out=sys.argv[1],sys.argv[2]; x0,y0,x1,y1,dy,thr=map(int,sys.argv[3:9])
cap=cv2.VideoCapture(inp); fps=cap.get(cv2.CAP_PROP_FPS)
w=int(cap.get(3)); h=int(cap.get(4))
vw=cv2.VideoWriter(out,cv2.VideoWriter_fourcc(*'mp4v'),fps,(w,h))
n=0
while True:
    ok,f=cap.read()
    if not ok: break
    g=cv2.cvtColor(f[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY)
    m=(g<thr).astype(np.uint8)
    m=cv2.dilate(m,np.ones((3,3),np.uint8),2).astype(np.float32)
    mask=np.zeros((h,w),np.float32); mask[y0:y1,x0:x1]=m
    mask=cv2.GaussianBlur(mask,(5,5),0)[...,None]
    src=np.roll(f,dy,axis=0).astype(np.float32)
    f=(f*(1-mask)+src*mask).astype(np.uint8)
    vw.write(f); n+=1
vw.release(); print(n,'frames')
