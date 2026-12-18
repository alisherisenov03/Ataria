# usage: screen_insert.py in.mp4 content.jpg out.mp4
import sys, cv2, numpy as np
sys.path.insert(0,'/tmp/claude-0/s/712538678099/scratchpad/tools')
from screen_find2 import find_quad
inp,cimg,out=sys.argv[1:4]
cap=cv2.VideoCapture(inp); fps=cap.get(5); frames=[]
while True:
    ok,f=cap.read()
    if not ok: break
    frames.append(f)
h,w=frames[0].shape[:2]
# detect
qs=[]
for f in frames:
    q=find_quad(f)
    ok=q is not None and 23000<cv2.contourArea(q)<32000
    if ok:
        e=np.linalg.norm(q[1]-q[0]); s=np.linalg.norm(q[3]-q[0])
        ok=180<e<320 and 60<s<140
    qs.append(q if ok else None)
first=next(i for i in range(len(qs)) if all(qs[j] is not None for j in range(i,min(i+5,len(qs)))))
# fill gaps & smooth
for i in range(first,len(qs)):
    if qs[i] is None: qs[i]=qs[i-1]
arr=np.array(qs[first:])
sm=arr.copy()
for i in range(len(arr)):
    sm[i]=np.median(arr[max(0,i-3):i+4],axis=0)
C=cv2.imread(cimg); ch,cw=C.shape[:2]
# fake display look: slight softness, lower contrast
C=cv2.addWeighted(C,0.92,np.full_like(C,20),0.08,0)
src=np.array([[0,0],[cw,0],[cw,ch],[0,ch]],np.float32)
vw=cv2.VideoWriter(out,cv2.VideoWriter_fourcc(*'mp4v'),fps,(w,h))
for i,f in enumerate(frames):
    if i>=first:
        q=sm[i-first].copy()
        c=q.mean(0); q=c+(q-c)*0.965   # inset from bezel
        M=cv2.getPerspectiveTransform(src,q.astype(np.float32))
        warped=cv2.warpPerspective(C,M,(w,h),flags=cv2.INTER_AREA)
        poly=np.zeros((h,w),np.uint8); cv2.fillConvexPoly(poly,q.astype(np.int32),255)
        v=cv2.cvtColor(f,cv2.COLOR_BGR2HSV)[...,2]
        occ=((v<110)&(poly>0)).astype(np.float32)
        occ=cv2.GaussianBlur(occ,(5,5),0)
        fade=min(1.0,(i-first)/9.0)
        a=(occ*0.93*fade)[...,None]
        # keep faint reflections of hands
        comp=warped.astype(np.float32)*0.9+f.astype(np.float32)*0.25
        f=(f*(1-a)+np.clip(comp,0,255)*a).astype(np.uint8)
    vw.write(f)
vw.release(); print('first frame',first, first/fps)
