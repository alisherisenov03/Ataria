import cv2,numpy as np,sys
sys.path.insert(0,'/home/user/Ataria/brand/instagram/серия_изумруд/_скрипты'); from find_bezel import bezel
S='/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
cap=cv2.VideoCapture('genA3.mp4');F=[]
while True:
    ok,f=cap.read()
    if not ok: break
    F.append(f)
N=len(F); L=N-1; Hh,Ww=F[0].shape[:2]
# --- geometry in last frame
headpoly=np.int32([[100,330],[705,330],[705,640],[600,640],[600,560],[100,560]])
toppoly=np.int32([[100,335],[705,330],[705,420],[300,425],[100,412]])
cappoly=np.int32([[92,365],[160,365],[160,490],[92,490]])
SCR_T=np.float32([[575,552],[656,550],[656,619],[575,620]])
LOGO_T=np.float32([[381,453],[485,453],[485,477],[381,477]])
PILL_T=np.float32([[586,446],[650,446],[586,506]])
# --- sources
ref=cv2.imread('/home/user/Ataria/brand/product/sm23/refs/24_display_on_0030.jpg').astype(np.float32)
RI=np.float32([[113,378],[329,385],[331,551],[114,545]])
rmask=np.zeros(ref.shape[:2],np.float32); cv2.fillPoly(rmask,[RI.astype(np.int32)],1)
rg=ref.mean(2); rbg=cv2.medianBlur(ref.astype(np.uint8),21).astype(np.float32).mean(2)
line=np.clip((rg-rbg-6)/40,0,1); pm=np.zeros(rg.shape,np.float32); cv2.rectangle(pm,(120,68),(300,298),1,-1); line*=pm
lg=cv2.imread(S+'logo_white.png',cv2.IMREAD_UNCHANGED); yy,xx=np.nonzero(lg[...,3]>128); lg=lg[yy.min():yy.max()+1,xx.min():xx.max()+1]
lh,lw=lg.shape[:2]; LSRC=np.float32([[0,0],[lw,0],[lw,lh],[0,lh]]); la=lg[...,3].astype(np.float32)/255
# --- tracking: H maps last-frame coords -> frame i
sift=cv2.SIFT_create(4000); bf=cv2.BFMatcher()
gL=cv2.cvtColor(F[L],cv2.COLOR_BGR2GRAY); mL=np.zeros_like(gL); cv2.fillPoly(mL,[headpoly],255)
kL,dL=sift.detectAndCompute(gL,mL)
H={L:np.eye(3)}
for i in range(L-1,29,-1):
    g=cv2.cvtColor(F[i],cv2.COLOR_BGR2GRAY); k,d=sift.detectAndCompute(g,None)
    m=bf.knnMatch(dL,d,k=2); gd=[a for a,b in m if a.distance<0.72*b.distance]
    ok=False
    if len(gd)>=20:
        pa=np.float32([kL[a.queryIdx].pt for a in gd]); pb=np.float32([k[a.trainIdx].pt for a in gd])
        h,inl=cv2.findHomography(pa,pb,cv2.RANSAC,2.5)
        if h is not None and inl.sum()>=18: H[i]=h; ok=True
    if not ok:
        # chain from i+1 using local matches
        ga=cv2.cvtColor(F[i+1],cv2.COLOR_BGR2GRAY); mm=cv2.warpPerspective(mL,H[i+1],(Ww,Hh))
        ka,da=sift.detectAndCompute(ga,mm); mt=bf.knnMatch(da,d,k=2); gd=[a for a,b in mt if a.distance<0.75*b.distance]
        pa=np.float32([ka[a.queryIdx].pt for a in gd]); pb=np.float32([k[a.trainIdx].pt for a in gd])
        h,inl=cv2.findHomography(pa,pb,cv2.RANSAC,2.5); H[i]=h@H[i+1]
        print('chain',i,len(gd))
# smooth: corner trajectories of a big quad
Q=np.float32([[150,350],[700,350],[700,640],[150,640]]).reshape(-1,1,2)
idx=list(range(30,N)); C=np.array([cv2.perspectiveTransform(Q,H[i]).reshape(8) for i in idx])
Cs=C.copy()
for j in range(8):
    y=np.pad(C[:,j],2,mode='edge'); Cs[:,j]=np.convolve(y,np.ones(5)/5,'valid')

GL=cv2.GaussianBlur(cv2.cvtColor(F[L],cv2.COLOR_BGR2GRAY),(0,0),1.0).astype(np.float32)
def refine(i,Hi,quad,margin=25):
    # quad in last-frame coords; returns refined H (last->i) for that local patch
    x0,y0=np.floor(quad.min(0)-margin).astype(int); x1,y1=np.ceil(quad.max(0)+margin).astype(int)
    tpl=GL[y0:y1,x0:x1]
    T=np.array([[1,0,x0],[0,1,y0],[0,0,1]],np.float32)
    W=(Hi@T).astype(np.float32)
    gi=cv2.GaussianBlur(cv2.cvtColor(F[i],cv2.COLOR_BGR2GRAY),(0,0),1.0).astype(np.float32)
    try:
        _,W=cv2.findTransformECC(tpl,gi,W,cv2.MOTION_HOMOGRAPHY,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,60,1e-5),None,1)
        Hr=W@np.linalg.inv(T)
        qa=cv2.perspectiveTransform(quad.reshape(-1,1,2).astype(np.float32),Hr); qb=cv2.perspectiveTransform(quad.reshape(-1,1,2).astype(np.float32),Hi)
        return Hr if np.abs(qa-qb).max()<10 else Hi
    except cv2.error:
        return Hi
def skin(f):
    ycc=cv2.cvtColor(f,cv2.COLOR_BGR2YCrCb); m=((ycc[...,1]>138)&(ycc[...,1]<178)&(ycc[...,2]>80)&(ycc[...,2]<128)).astype(np.uint8)
    return cv2.GaussianBlur(cv2.dilate(m,np.ones((9,9),np.uint8)).astype(np.float32),(0,0),3)
out=[f.copy() for f in F]
for n,i in enumerate(idx):
    Hi=cv2.getPerspectiveTransform(Q.reshape(4,2),Cs[n].reshape(4,2).astype(np.float32))
    f=F[i].astype(np.float32); sk0=1-np.clip(skin(F[i]),0,1)
    wgt=1.0 if i<=61 else (0.0 if i<=76 else min(1.0,(i-75)/3.0))
    sk=sk0
    # matte top + cap
    mm=np.zeros((Hh,Ww),np.uint8); cv2.fillPoly(mm,[toppoly,cappoly],255)
    mw=cv2.GaussianBlur(cv2.warpPerspective(mm,Hi,(Ww,Hh)).astype(np.float32)/255,(0,0),3)*sk
    bl=cv2.GaussianBlur(f,(0,0),7)
    cl=np.minimum(f,100.0); matte=np.minimum(f,cv2.GaussianBlur(cl,(0,0),9)+3)*0.9
    f=f*(1-mw[...,None])+matte*mw[...,None]
    cz=cv2.warpPerspective(cv2.fillPoly(np.zeros((Hh,Ww),np.uint8),[cappoly],255),Hi,(Ww,Hh))
    gg=f.mean(2); chm=((gg>115)&(cz>0)&(sk>0.5)).astype(np.uint8)*255; chm=cv2.dilate(chm,np.ones((5,5),np.uint8),iterations=2)
    f=cv2.inpaint(np.clip(f,0,255).astype(np.uint8),chm,7,cv2.INPAINT_TELEA).astype(np.float32)
    # screen
    Hs_=refine(i,Hi,SCR_T,30) if i!=L else Hi
    sq=cv2.perspectiveTransform(SCR_T.reshape(-1,1,2),Hs_).reshape(4,2)
    try:
        c0=sq.mean(0); bq=bezel(F[i],int(c0[0]),int(c0[1]),60)
        BZ_L=np.float32([[565,542],[662,540],[662,628],[565,630]])
        pb=cv2.perspectiveTransform(BZ_L.reshape(-1,1,2),Hs_).reshape(4,2)
        if np.abs(bq-pb).max()<14 and bq[:,0].max()<718:
            Hb=cv2.getPerspectiveTransform(BZ_L,bq); sq=cv2.perspectiveTransform(SCR_T.reshape(-1,1,2),Hb).reshape(4,2)
    except Exception: pass
    M=cv2.getPerspectiveTransform(RI,sq)
    w=cv2.warpPerspective(ref,M,(Ww,Hh),flags=cv2.INTER_AREA); a=cv2.warpPerspective(rmask,M,(Ww,Hh))
    a=cv2.GaussianBlur(a,(0,0),0.8)*sk*wgt; f=f*(1-a[...,None])+w*a[...,None]
    # pills: erase AI lines then draw ref line-art
    Hp_=refine(i,Hi,np.float32([[586,436],[650,436],[650,516],[586,516]]),20) if i!=L else Hi
    pt=cv2.perspectiveTransform(np.float32(PILL_T).reshape(-1,1,2),Hp_).reshape(3,2)
    A=cv2.getAffineTransform(np.float32([[130,100],[290,100],[130,260]]),pt)
    zone=cv2.warpAffine(pm,A,(Ww,Hh)); zone=cv2.dilate(zone,np.ones((5,5),np.uint8))
    g=f.mean(2); lb=cv2.medianBlur(np.clip(f,0,255).astype(np.uint8),15).astype(np.float32).mean(2)
    em=(((g-lb)>10)&(zone>0)&(sk>0.5)&(wgt>0)).astype(np.uint8)*255; em=cv2.dilate(em,np.ones((3,3),np.uint8),iterations=2)
    f=cv2.inpaint(np.clip(f,0,255).astype(np.uint8),em,5,cv2.INPAINT_TELEA).astype(np.float32)
    wl=cv2.warpAffine(line,A,(Ww,Hh),flags=cv2.INTER_AREA)*0.85*sk*wgt
    f=f*(1-wl[...,None])+np.array([210,210,213],np.float32)*wl[...,None]
    # logo: erase old letters, draw official
    Hl_=refine(i,Hi,LOGO_T,20) if i!=L else Hi
    lq=cv2.perspectiveTransform(LOGO_T.reshape(-1,1,2),Hl_).reshape(4,2)
    lz=np.zeros((Hh,Ww),np.uint8); cv2.fillPoly(lz,[lq.astype(np.int32)],255); lz=cv2.dilate(lz,np.ones((7,7),np.uint8))
    g=f.mean(2); lb=cv2.medianBlur(np.clip(f,0,255).astype(np.uint8),21).astype(np.float32).mean(2)
    em=(((g-lb)>12)&(lz>0)&(sk>0.5)&(wgt>0)).astype(np.uint8)*255; em=cv2.dilate(em,np.ones((3,3),np.uint8),iterations=2)
    f=cv2.inpaint(np.clip(f,0,255).astype(np.uint8),em,5,cv2.INPAINT_TELEA).astype(np.float32)
    Ml=cv2.getPerspectiveTransform(LSRC,lq.astype(np.float32))
    wa=cv2.warpPerspective(la,Ml,(Ww,Hh),flags=cv2.INTER_AREA)*0.95*sk*wgt
    f=f*(1-wa[...,None])+np.array([222,222,224],np.float32)*wa[...,None]
    out[i]=np.clip(f,0,255).astype(np.uint8)
Wr=cv2.VideoWriter('genA3f.mp4',cv2.VideoWriter_fourcc(*'mp4v'),30,(Ww,Hh))
for f in out: Wr.write(f)
Wr.release()
cv2.imwrite('hf_chk.jpg',np.hstack([cv2.resize(out[i][300:700,80:720],(320,200)) for i in [35,55,70,85,119]]))
cv2.imwrite('hf_last.jpg',cv2.resize(out[119][330:650,80:720],(1280,640),interpolation=cv2.INTER_CUBIC))
