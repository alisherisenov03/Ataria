"""Бирка-флажок: тканая бирка ATARIA, выходящая из шва наружу и лежащая под углом (по разметке владельца 12.12).
python3 flagtag.py in.png out.png ax,ay,fx,fy,halfw[,blur]
  ax,ay — точка у шва (корень бирки), fx,fy — свободный конец, halfw — половина ширины, px."""
import sys, cv2, numpy as np
src,dst,spec=sys.argv[1],sys.argv[2],sys.argv[3]
v=[float(t) for t in spec.split(',')]; ax,ay,fx,fy,hw=v[:5]; bl=v[5] if len(v)>5 else 0.8
im=cv2.imread(src).astype(np.float32); H,W=im.shape[:2]
A=np.array([ax,ay]); F=np.array([fx,fy]); L=np.linalg.norm(F-A); r=(A-F)/L; up=np.array([r[1],-r[0]])
if up[1]>0: up=-up
s=8; TW,TH=int(L*s),int(2*hw*s)
rng=np.random.default_rng(3)
tex=np.zeros((TH,TW,3),np.float32); tex[:]= (46,34,30)   # BGR тёмно-синяя ткань
weave=(np.sin(np.arange(TW)[None,:]*0.9)*0.5+np.sin(np.arange(TH)[:,None]*0.9)*0.5)*5+rng.normal(0,3,(TH,TW))
tex+=weave[...,None]
logo=cv2.imread('/home/user/Ataria/brand/photos/pillow1_silk/ataria_label_logo.jpg',0)
lh=int(TH*0.78); lw=int(lh*logo.shape[1]/logo.shape[0])
if lw>TW*0.62: lw=int(TW*0.62); lh=int(lw*logo.shape[0]/logo.shape[1])
lg=cv2.resize(logo,(lw,lh),interpolation=cv2.INTER_AREA).astype(np.float32)/255
oy,ox=(TH-lh)//2,(TW-lw)//2+int(TW*0.04)
col=np.array([200,202,205],np.float32)
reg=tex[oy:oy+lh,ox:ox+lw]; tex[oy:oy+lh,ox:ox+lw]=reg*(1-lg[...,None]*0.9)+col*lg[...,None]*0.9
# лёгкое затемнение краёв и у корня (уходит в шов)
yy,xx=np.mgrid[0:TH,0:TW]; edge=np.minimum(np.minimum(yy,TH-1-yy),np.minimum(xx,TW-1-xx))/(TH*0.12)
tex*=np.clip(0.75+0.25*edge,0.75,1)[...,None]; tex*=(0.65+0.35*np.clip((TW-xx)/(TW*0.18),0,1))[...,None]
src_q=np.float32([[0,0],[TW,0],[TW,TH],[0,TH]])
dq=np.float32([F+up*hw, A+up*hw, A-up*hw, F-up*hw])
M=cv2.getPerspectiveTransform(src_q,dq)
w=cv2.warpPerspective(tex,M,(W,H),flags=cv2.INTER_AREA)
m=cv2.warpPerspective(np.ones((TH,TW),np.float32),M,(W,H),flags=cv2.INTER_AREA)
# освещение места
pad=im[int(ay-3*hw):int(ay+3*hw),int(min(ax,fx)-hw):int(max(ax,fx)+hw)]
shade=float(np.clip(cv2.cvtColor(pad.astype(np.uint8),cv2.COLOR_BGR2GRAY).mean()/175,0.6,1.15)); w*=shade
sh=cv2.GaussianBlur(np.roll(np.roll(m,int(hw*0.25),0),int(hw*0.12),1),(0,0),hw*0.35)*0.45
out=im*(1-sh[...,None])
if bl>0: w=cv2.GaussianBlur(w,(0,0),bl); m=cv2.GaussianBlur(m,(0,0),bl*0.8)
out=out*(1-m[...,None])+w*m[...,None]
cv2.imwrite(dst,np.clip(out,0,255).astype(np.uint8))
