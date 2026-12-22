import cv2,numpy as np,sys
S='/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
lg=cv2.imread(S+'logo_white.png',cv2.IMREAD_UNCHANGED)
ys_,xs_=np.nonzero(lg[...,3]>128); lg=lg[ys_.min():ys_.max()+1,xs_.min():xs_.max()+1]
pos={1:(2645,1767,260),3:(2750,1825,260),4:(2094,2500,260),5:(2386,2376,240),6:(2423,2375,240)}
def run(k):
    im=cv2.imread(f'fix/{k}.png'); cx,cy,r=pos[k]
    x0,y0=cx-r,cy-r; c=im[y0:cy+r,x0:cx+r]
    g=cv2.cvtColor(c,cv2.COLOR_BGR2GRAY).astype(np.float32)
    bg=cv2.medianBlur(c,41).astype(np.float32).mean(2)
    sat=cv2.cvtColor(c,cv2.COLOR_BGR2HSV)[...,1]
    m=(((g-bg)>22)&(sat<50)).astype(np.uint8)
    n,lab,st,cen=cv2.connectedComponentsWithStats(m)
    # keep components of letter size near center cluster
    keep=[i for i in range(1,n) if 30<st[i,4]<20000 and 15<st[i,3]<90 and st[i,2]<140]
    cc=np.array([cen[i] for i in keep]); 
    d=np.linalg.norm(cc-[r,r],axis=1); keep=[keep[j] for j in np.argsort(d)[:12] if d[j]<r*0.8]
    mm=np.isin(lab,keep)
    ys,xs=np.nonzero(mm); pts=np.stack([xs+x0,ys+y0],1).astype(np.float32)
    c0=pts-pts.mean(0); _,_,vt=np.linalg.svd(c0,full_matrices=False); v=vt[0]
    if v[0]<0: v=-v
    th=np.degrees(np.arctan2(v[1],v[0]))
    proj=c0@v; L=proj.max()-proj.min(); perp=c0@np.array([-v[1],v[0]]); Hh=perp.max()-perp.min()
    mask=np.zeros(im.shape[:2],np.uint8); mask[ys+y0,xs+x0]=255
    mask=cv2.dilate(mask,np.ones((5,5),np.uint8),iterations=2)
    out=cv2.inpaint(im,mask,9,cv2.INPAINT_TELEA).astype(np.float32)
    # brightness of original letters
    col=np.median(im[ys+y0,xs+x0].astype(np.float32),0)
    sc=L/lg.shape[1]; lw,lh=int(round(lg.shape[1]*sc)),int(round(lg.shape[0]*sc))
    l2=cv2.resize(lg,(lw,lh),interpolation=cv2.INTER_AREA)
    pad=lw; cv=np.zeros((lh+2*pad,lw+2*pad,4),np.uint8); cv[pad:pad+lh,pad:pad+lw]=l2
    Mr=cv2.getRotationMatrix2D((cv.shape[1]/2,cv.shape[0]/2),-th,1); rot=cv2.warpAffine(cv,Mr,(cv.shape[1],cv.shape[0]),flags=cv2.INTER_CUBIC)
    mx,my=pts.mean(0); ox,oy=int(round(mx-rot.shape[1]/2)),int(round(my-rot.shape[0]/2))
    a=rot[...,3:4].astype(np.float32)/255*0.95
    roi=out[oy:oy+rot.shape[0],ox:ox+rot.shape[1]]; roi[:]=roi*(1-a)+col*a
    out=np.clip(out,0,255).astype(np.uint8); cv2.imwrite(f'fix/{k}.png',out)
    print(k,'theta',round(th,1),'L',round(L),'H',round(Hh),'col',col.round())
    t=out[cy-120:cy+120,cx-220:cx+220]; o=im[cy-120:cy+120,cx-220:cx+220]
    return np.vstack([o,t])
cv2.imwrite(S+'logos2.jpg',np.hstack([run(k) for k in map(int,sys.argv[1:])]))
