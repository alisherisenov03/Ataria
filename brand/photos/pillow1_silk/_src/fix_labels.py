"""Ручная ретушь бирок: убрать лишние и наложить настоящий логотип ATARIA (без генерации).
python3 fix_labels.py in.png out.png --keep x,y ... --remove x,y ...
"""
import sys, argparse, cv2, numpy as np
ap=argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--keep',nargs='*',default=[]); ap.add_argument('--remove',nargs='*',default=[])
ap.add_argument('--offset',nargs=2,type=int,default=[40,70],help='shift of source patch (positive = take from up-left)')
ap.add_argument('--box',nargs='*',default=[],help='explicit label boxes x0,y0,x1,y1')
ap.add_argument('--grow',type=float,default=1.25)
ap.add_argument('--r',type=int,default=50,help='search radius around --keep point (use ~200 for 4K)')
ap.add_argument('--logo',default='/home/user/Ataria/brand/photos/pillow1_silk/ataria_label_logo.jpg')
a=ap.parse_args()
im=cv2.imread(a.src); H,W=im.shape[:2]
dark=(cv2.cvtColor(im,cv2.COLOR_BGR2HSV)[...,2]<70).astype(np.uint8)*255
logo=cv2.imread(a.logo,cv2.IMREAD_GRAYSCALE)

def tag_box(cx,cy,r=None):
    r=r or a.r
    x0,y0=max(0,cx-r),max(0,cy-r)
    win=cv2.morphologyEx(dark[y0:cy+r,x0:cx+r],cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(win)
    # component nearest the given centre
    d=[np.hypot(*(np.mean(np.column_stack(np.where(lab==k))[:,::-1],0)-[cx-x0,cy-y0])) for k in range(1,n)]
    k=1+int(np.argmin(d)); comp=(lab==k).astype(np.uint8)
    pts=np.column_stack(np.where(comp))[:,::-1].astype(np.float32)
    return cv2.boxPoints(cv2.minAreaRect(cv2.convexHull(pts)))+[x0,y0], comp, (x0,y0)

# 1) remove extra labels: inpaint
for s in a.remove:
    cx,cy=map(int,s.split(','))
    _,comp,(x0,y0)=tag_box(cx,cy)
    m=np.zeros((H,W),np.uint8); m[y0:y0+comp.shape[0],x0:x0+comp.shape[1]]=comp*255
    m=cv2.dilate(m,np.ones((11,11),np.uint8))
    # copy a clean patch shifted along the pillow edge (keeps edge + background texture)
    dx,dy=a.offset
    shifted=np.roll(np.roll(im,dy,0),dx,1)
    f=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),3)[...,None]
    im=(im*(1-f)+shifted*f).astype(np.uint8)

out=im.astype(np.float32); rng=np.random.default_rng(7)
items=[('k',v) for v in a.keep]+[('b',v) for v in a.box]
for kind,s in items:
    if kind=='k':
        cx,cy=map(int,s.split(',')); box,_,_=tag_box(cx,cy)
    else:
        x0,y0,x1,y1=map(float,s.split(',')); box=np.float32([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])
    e=[np.linalg.norm(box[(i+1)%4]-box[i]) for i in range(4)]
    if e[0]<e[1]: box=np.roll(box,-1,0)
    c0=box.mean(0); box=c0+(box-c0)*a.grow; e=[x*a.grow for x in e]
    L,S=max(e),min(e)
    # pick the corner order whose 'up' points most upward in the photo (logo always upright)
    cands=[np.roll(box,k,0) for k in range(4)]
    if L/S>1.8:   # long narrow label: run the logo along its length
        cands=[c for c in cands if np.linalg.norm(c[1]-c[0])>=np.linalg.norm(c[3]-c[0])]
    def upness(b): u=(b[0]+b[1])/2-(b[3]+b[2])/2; return -u[1]/(np.linalg.norm(u)+1e-6)
    b=max(cands,key=upness).astype(np.float32)
    s_=14; cw,ch=int(np.linalg.norm(b[1]-b[0])*s_),int(np.linalg.norm(b[3]-b[0])*s_)
    lab=np.full((ch,cw),16,np.float32)
    lh=int(ch*0.88); lw=int(lh*logo.shape[1]/logo.shape[0])
    if lw>cw*0.92: lw=int(cw*0.92); lh=int(lw*logo.shape[0]/logo.shape[1])
    lg=cv2.resize(logo,(lw,lh),interpolation=cv2.INTER_AREA).astype(np.float32)
    oy,ox=(ch-lh)//2,(cw-lw)//2
    lab[oy:oy+lh,ox:ox+lw]=np.maximum(lab[oy:oy+lh,ox:ox+lw],lg*0.93)
    lab+=rng.normal(0,5,lab.shape)            # woven texture
    lab=cv2.GaussianBlur(lab,(0,0),s_*0.12)    # match photo sharpness
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[cw,0],[cw,ch],[0,ch]]),b)
    w=cv2.warpPerspective(lab,M,(W,H),flags=cv2.INTER_LINEAR)
    m=cv2.GaussianBlur(cv2.warpPerspective(np.ones((ch,cw),np.float32),M,(W,H)),(3,3),0)
    rgb=np.stack([w+np.where(w<60,12,0),w+np.where(w<60,2,0),w],-1)   # BGR: navy fabric, white logo
    out=out*(1-m[...,None])+rgb*m[...,None]
cv2.imwrite(a.dst,np.clip(out,0,255).astype(np.uint8))
