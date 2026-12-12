"""Тканая бирка-петля ATARIA, выходящая из шва (как на «Волне» с оленёнком, одобрено владельцем 12.12).
python3 flagtag.py in.png out.png ax,ay,fx,fy,halfw[,blur]
  ax,ay — корень у шва, fx,fy — свободный конец (сгиб петли), halfw — половина ширины, px."""
import sys, cv2, numpy as np
src,dst,spec=sys.argv[1],sys.argv[2],sys.argv[3]
v=[float(t) for t in spec.split(',')]; ax,ay,fx,fy,hw=v[:5]; bl=v[5] if len(v)>5 else 0.6
im=cv2.imread(src).astype(np.float32); H,W=im.shape[:2]
A=np.array([ax,ay]); F=np.array([fx,fy]); L=np.linalg.norm(F-A); r=(A-F)/L; up=np.array([r[1],-r[0]])
if up[1]>0: up=-up
s=10; TW,TH=int(L*s),int(2*hw*s); rng=np.random.default_rng(3)
yy,xx=np.mgrid[0:TH,0:TW].astype(np.float32)
# чёрная тканая лента: мелкое переплетение
tw=(np.sin(xx*0.55)*np.sin(yy*0.55))*4+rng.normal(0,2.5,(TH,TW))
tex=np.dstack([np.full((TH,TW),18.0)+tw]*3)
# логотип, вытканный светло-серой нитью (полоски переплетения)
logo=cv2.imread('/home/user/Ataria/brand/photos/pillow1_silk/ataria_label_logo.jpg',0)
lh=int(TH*0.74); lw=int(lh*logo.shape[1]/logo.shape[0])
if lw>TW*0.66: lw=int(TW*0.66); lh=int(lw*logo.shape[0]/logo.shape[1])
lg=cv2.resize(logo,(lw,lh),interpolation=cv2.INTER_AREA).astype(np.float32)/255
oy,ox=(TH-lh)//2,int(TW*0.12)+(int(TW*0.80)-lw)//2
thread=0.78+0.22*np.abs(np.sin(xx[oy:oy+lh,ox:ox+lw]*0.9+yy[oy:oy+lh,ox:ox+lw]*0.9))
col=np.array([205,205,210],np.float32)
reg=tex[oy:oy+lh,ox:ox+lw]; a=(lg*thread)[...,None]
tex[oy:oy+lh,ox:ox+lw]=reg*(1-a)+col*a
# сгиб петли у свободного конца: светлая кромка толщины + тень под ней
fold=int(TW*0.09)
tex[:, :fold]*=0.82
edge=np.exp(-((xx-fold)/(TW*0.012))**2)[...,None]; tex+=edge*np.array([70,70,74],np.float32)
tex[:, :int(fold*0.35)]=np.clip(tex[:, :int(fold*0.35)]+38,0,255)   # торец сгиба ловит свет
# корень уходит в шов
tex*=(0.55+0.45*np.clip((TW-xx)/(TW*0.16),0,1))[...,None]
# мягкие края ткани
e=np.minimum(np.minimum(yy,TH-1-yy),np.minimum(xx,TW-1-xx))/(TH*0.06); tex*=np.clip(0.8+0.2*e,0.8,1)[...,None]
src_q=np.float32([[0,0],[TW,0],[TW,TH],[0,TH]])
dq=np.float32([F+up*hw, A+up*hw*0.92, A-up*hw*0.92, F-up*hw])
M=cv2.getPerspectiveTransform(src_q,dq)
w=cv2.warpPerspective(tex,M,(W,H),flags=cv2.INTER_AREA)
m=cv2.warpPerspective(np.ones((TH,TW),np.float32),M,(W,H),flags=cv2.INTER_AREA)
y0,y1=int(max(0,ay-3*hw)),int(min(H,ay+3*hw)); x0,x1=int(max(0,min(ax,fx)-hw)),int(min(W,max(ax,fx)+hw))
shade=float(np.clip(cv2.cvtColor(im[y0:y1,x0:x1].astype(np.uint8),cv2.COLOR_BGR2GRAY).mean()/170,0.6,1.2)); w*=shade
# тень: контактная плотная + мягкая
sh=cv2.GaussianBlur(np.roll(np.roll(m,int(hw*0.18),0),int(hw*0.10),1),(0,0),hw*0.18)*0.55+cv2.GaussianBlur(np.roll(m,int(hw*0.4),0),(0,0),hw*0.6)*0.25
out=im*(1-np.clip(sh,0,0.7)[...,None])
if bl>0: w=cv2.GaussianBlur(w,(0,0),bl); m=cv2.GaussianBlur(m,(0,0),bl*0.7)
out=out*(1-m[...,None])+w*m[...,None]
cv2.imwrite(dst,np.clip(out,0,255).astype(np.uint8))
