import cv2,numpy as np
S='/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
im=cv2.imread('raw/6.png').astype(np.float32)
H,W=im.shape[:2]
m=np.zeros((H,W),np.uint8); cv2.ellipse(m,(1668,3468),(186,182),0,0,360,255,-1); cv2.circle(m,(1610,3282),30,255,-1)
mb=m>0
out=im.copy()
ys=np.arange(H)
for x in range(1480,1860):
    col=mb[:,x]
    if not col.any(): continue
    idx=np.nonzero(col)[0]; a,b=idx.min()-1,idx.max()+1
    ta=im[a-6:a+1,x].mean(0); tb=im[b:b+7,x].mean(0)
    t=((ys[a+1:b]-a)/(b-a))[:,None]
    out[a+1:b,x]=ta*(1-t)+tb*t
# horizontal smoothing inside mask to remove column streaks
sm=cv2.GaussianBlur(out,(0,0),sigmaX=6,sigmaY=2)
f=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),4)[...,None]
res=im*(1-f)+sm*f
res+=np.random.normal(0,2.2,res.shape)*f
res=np.clip(res,0,255).astype(np.uint8)
cv2.imwrite('fix/6_bowl.png',res)
cv2.imwrite(S+'bowl6b.jpg',cv2.resize(res[3100:4250,1500:2750],(625,575)))
