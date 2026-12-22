"""«Варежка»: иней стирается ТОЛЬКО там, где прошла варежка. Всё кодом, 0 кр.
python3 стекло.py OUTDIR [кадр,кадр…]   (без списка — все кадры)"""
import cv2,numpy as np,sys,os
cv2.setNumThreads(1)
H0=os.path.dirname(os.path.abspath(__file__));OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True)
want=set(map(int,sys.argv[2].split(','))) if len(sys.argv)>2 else None
W,H,FPS,N=1080,1920,30,300
rng=np.random.default_rng(7)
def load(f):
    im=cv2.imdecode(np.fromfile(f'{H0}/{f}.png',np.uint8),1);return cv2.resize(im,(1080,1935),interpolation=cv2.INTER_AREA)[7:1927].astype(np.float32)
A,F,G=load('k2c_вар2'),load('k1d_плотный_иней'),load('k1_стекло_в_инее')
bl=lambda x,s:cv2.GaussianBlur(x,(0,0),s)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def noise(s,seed):
    r=np.random.default_rng(seed);n=bl(r.standard_normal((H,W)).astype(np.float32),s);return n/n.std()
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
# ---------- варежка ----------
def cut():
    m=np.full((H,W),cv2.GC_BGD,np.uint8)
    p=np.array([(655,1330),(690,1265),(780,1240),(860,1275),(900,1350),(925,1450),(960,1560),(985,1610),(1010,1670),(1080,1680),(1080,1920),(915,1920),(840,1800),(850,1770),(800,1720),(755,1660),(690,1590),(590,1510),(580,1450),(620,1425),(690,1460),(715,1500),(690,1430)],np.int32)
    b=np.zeros_like(m);cv2.fillPoly(b,[p],1);k=lambda n:np.ones((n,n),np.uint8)
    m[cv2.dilate(b,k(25))>0]=cv2.GC_PR_BGD;m[b>0]=cv2.GC_PR_FGD;m[cv2.erode(b,k(45),borderValue=1)>0]=cv2.GC_FGD
    A8=A.astype(np.uint8);cv2.grabCut(A8,m,None,np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_MASK)
    a=((m==1)|(m==3)).astype(np.uint8);a[bl(A,2)[...,0]>bl(A,2)[...,2]+4]=0
    a=cv2.morphologyEx(cv2.morphologyEx(a,cv2.MORPH_OPEN,k(9)),cv2.MORPH_CLOSE,k(13))
    n,l,s,_=cv2.connectedComponentsWithStats(a);return (l==1+s[1:,4].argmax()).astype(np.float32)
mk=cut();SW,SH=800,3400;CX=440
M=cv2.getRotationMatrix2D((880,1700),-24,1);M[0,2]+=400-880;M[1,2]+=700-1700
spr=cv2.warpAffine(A,M,(SW,SH),flags=cv2.INTER_CUBIC);sa=cv2.warpAffine(mk,M,(SW,SH))
sy,sx=np.mgrid[0:SH,0:SW].astype(np.float32)
# рукав дальше манжеты: вязка + складки
u=(sx-CX-3)/(100+16*ss(880,1500,sy)+10*np.sin(sy/170))
px=np.arcsin(np.clip(u,-1,1))*105
v=np.abs((px/15)%1-.5)*2;row=((sy+v*9)/13)%1
kn=.62+.38*np.sin(np.pi*row)*(.55+.45*np.sin(np.pi*((px/15)%1)*2)**2)
r=np.random.default_rng(3);fold=cv2.resize(bl(r.standard_normal((SH//8,SW//8)).astype(np.float32),5),(SW,SH),interpolation=cv2.INTER_CUBIC);fold/=fold.std()
fz=bl(r.standard_normal((SH,SW)).astype(np.float32),1.1);fz/=fz.std()
sh=np.sqrt(np.clip(1-u*u,0,1))*.62+.38;sh=sh*(1+.20*fold)*(1+.17*fz)*kn*(1-.45*np.exp(-((sy-895)/26)**2)*(sy>880))
slv=np.array([30,13,148],np.float32)*sh[...,None]
slA=((np.abs(u)+.012*fz)<1).astype(np.float32)
t=ss(872,892,sy+10*np.sin((sx-300)/70));t=t*(sy>860)
sa2=np.where(sy>872,0,sa);base=spr*sa[...,None]+slv*(1-sa[...,None])
spr=base*(1-t[...,None])+slv*t[...,None];sa=np.maximum(sa*(1-t),slA*(sy>800)*ss(815,880,sy))
# ворсинки по краю + чистый цвет края
inn=cv2.erode(sa,np.ones((9,9)));w=bl(inn,6)+1e-3;ext=bl(spr*inn[...,None],6)/w[...,None]
e=np.clip(bl(sa,2.0)+.16*fz*(bl(sa,5)>.12)*(bl(sa,5)<.9),0,1);sa=ss(.32,.78,e)
spr=np.where(inn[...,None]>.5,spr,ext)
spr*=(1+.05*fz)[...,None]
# ---------- стекло ----------
def nosnow(I,reg):
    g=I.min(2);th=g-cv2.morphologyEx(g,cv2.MORPH_OPEN,np.ones((31,31),np.uint8))
    m=((th>52)&reg).astype(np.uint8);m=cv2.dilate(m,np.ones((7,7),np.uint8));return cv2.inpaint(I.astype(np.uint8),m,5,cv2.INPAINT_TELEA).astype(np.float32)
F=nosnow(F,(yy<330)|(yy>1430))
AF=nosnow(A,(yy>1300))
lim=((xx-548)/500)**2;lim=np.abs((xx-573)/472)**2.3+np.abs((yy-925)/632)**2.3   # <1 = чисто протёртая часть k2c
hand=np.zeros((H,W),np.float32);cv2.fillPoly(hand,[np.array([(-60,1080),(60,740),(330,730),(450,900),(430,1010),(250,1270),(150,1430),(60,1620),(-60,1800)])],1);hand=bl(hand,28)
# перистый узор из кадра k1 (без варежки)
hp=lambda I,s:(I.mean(2)-bl(I.mean(2),s))
Gt=hp(G,26);top=Gt[45:328,95:1010];rt=Gt[45:380,560:1010];bot=Gt[1320:1650,70:1010]
def rs(p,h,fl=0):
    p=p if not fl else p[:,::-1];return cv2.resize(p,(W,h),interpolation=cv2.INTER_CUBIC)
tex=np.zeros((H,W),np.float32);wt=np.zeros((H,W),np.float32)
for p,y0,h,fl in((top,-60,400,0),(rt,250,760,1),(bot,560,470,0),(rt,850,760,0),(bot,1290,470,1),(top,1600,420,1)):
    q=rs(p,h,fl);k=np.minimum(np.arange(h),np.arange(h)[::-1])/90.;k=np.clip(k,0.01,1)[:,None]*np.ones((1,W))
    a,b=max(0,y0),min(H,y0+h);tex[a:b]+=(q*k)[a-y0:b-y0];wt[a:b]+=k[a-y0:b-y0]
tex/=np.maximum(wt,1e-3)
C=A.copy();hm=bl(cv2.dilate(mk,np.ones((41,41),np.uint8)),9)[...,None];C=C*(1-hm)+F*hm
warm=bl(C,34);cool=np.array([176,150,128],np.float32)*(.92+.05*noise(120,5))[...,None]
D=np.minimum(warm*1.2,235)*.42+cool*.60+tex[...,None]*np.array([1.05,1,.95],np.float32)*1.15+noise(1.0,9)[...,None]*2.2
zone=np.clip(ss(1.55,.75,lim)*.93+hand,0,1)[...,None]
P=(F*.80+cool*.16+tex[...,None]*.55)*(1-zone)+D*zone
# ---------- движение ----------
K=[(-.1,1180,2150),(.45,900,1500),(.95,300,900),(1.15,215,790),(1.45,300,560),(1.8,560,455),(2.15,860,520),(2.4,915,690),(2.75,600,690),(3.1,235,860),(3.3,215,1000),(3.65,520,930),(4.0,890,850),(4.2,920,1010),(4.5,620,1080),(4.85,270,1190),(5.05,300,1330),(5.3,470,1330),(5.65,760,1190),(6.05,1010,1650),(6.45,1250,2500)]
from scipy.interpolate import PchipInterpolator,CubicSpline
kt=np.array([k[0] for k in K]);kp=np.array([k[1:] for k in K],float)
cs=PchipInterpolator(kt,kp);c2=CubicSpline(kt,kp)
def pos(t):
    t=np.clip(t,kt[0],kt[-1]);p=.35*cs(t)+.65*c2(t);return p
def ang(t):
    p=pos(t);v=(pos(t+.05)-pos(t-.05))/.1;lean=np.degrees(np.arctan2(1330-p[0],2700-p[1]));return lean+np.clip(v[0]*.004,-7,7)*1.0
T0,T1=.98,5.62    # варежка прижата к стеклу
def spriteM(t,dx=0,dy=0,sc=1.):
    p=pos(t);a=np.radians(ang(t));c,s=np.cos(a)*sc,np.sin(a)*sc
    R=np.array([[c,s],[-s,c]]);o=p+np.array([dx,dy])-R@np.array([CX,430.]);return np.hstack([R,o[:,None]])
nE=tex/ (tex.std()+1e-3);nF=noise(2.2,21);nM=noise(9,22);st1=bl(np.random.default_rng(4).standard_normal((1,600)).astype(np.float32),1.2)[0];st1/=np.abs(st1).max()
cov=np.zeros((H,W),np.float32);res=np.zeros((H,W),np.float32)
bul=((A[...,2]>228)&(A[...,1]>165)&(A[...,0]<215)&~((xx>520)&(xx<965)&(yy>725)&(yy<1175))&(yy>600)&(yy<1000)).astype(np.float32);bul=bl(bul,7);ph=noise(16,31)*4
def stamp(t):
    global cov,res
    p=pos(t);a=np.radians(ang(t));dx,dy=xx-p[0],yy-p[1];lx=np.cos(a)*dx-np.sin(a)*dy;ly=np.sin(a)*dx+np.cos(a)*dy
    d=(np.abs(lx/112)**2.6+np.abs((ly+25)/195)**2.6)**(1/2.6);s=np.clip((1.18-d)/.36,0,1)
    v=pos(t+.02)-pos(t-.02);n=np.array([-v[1],v[0]])/(np.hypot(*v)+1e-3);q=dx*n[0]+dy*n[1]
    stv=np.interp(q+300,np.arange(600),st1);new=s>.5
    res=np.where(new,np.clip(stv,0,1)**1.3,res);cov=np.maximum(cov,s)
parts=[];sn=[(rng.uniform(0,W),rng.uniform(0,H),z:=rng.uniform(0,1)**2.2,rng.uniform(0,6.3)) for _ in range(150)]
def dot(I,x,y,r,a):
    r2=int(r*2.2)+2;xi,yi=int(x),int(y);x0,x1,y0,y1=max(0,xi-r2),min(W,xi+r2+1),max(0,yi-r2),min(H,yi+r2+1)
    if x0>=x1 or y0>=y1:return
    g=ss(r*1.25,r*.45,np.hypot(xx[y0:y1,x0:x1]-x,yy[y0:y1,x0:x1]-y))[...,None]*a;I[y0:y1,x0:x1]=I[y0:y1,x0:x1]*(1-g)+np.array([255,248,240],np.float32)*g
for f in range(N):
    t=f/FPS
    for k in range(5):
        tt=t-(4-k)/5/FPS
        if T0<=tt<=T1:stamp(tt)
    if T0<=t<=T1 and np.hypot(*(pos(t+.02)-pos(t-.02)))>6:
        p=pos(t);v=(pos(t+.02)-pos(t-.02))/.04
        for _ in range(7):
            o=rng.uniform(-1,1);parts.append([p[0]+np.sign(v[0])*rng.uniform(60,115),p[1]-30+o*170,v[0]*rng.uniform(.05,.3)+rng.normal(0,40),v[1]*.1+rng.uniform(-90,60),rng.uniform(1.2,4.2),t])
    for q in parts:q[3]+=1500/FPS;q[0]+=q[2]/FPS;q[1]+=q[3]/FPS;q[2]*=.97
    parts=[q for q in parts if q[1]<H+20]
    if want is not None and f not in want:continue
    c=cov*ss(1.13,.93,lim+.03*nM)
    e=c+.085*np.clip(nE,-2,2)+.05*nF+.05*nM;e=np.where(c>.02,e,0)
    m=ss(.48,.60,e)
    tw=1+.30*np.sin(t*2.6+ph)*bul;cl=C*tw[...,None]
    film=res*(.05+.30*ss(.25,1.,lim))
    cl=cl*(1-film[...,None])+(P*.35+np.array([225,215,205],np.float32)*.65)*film[...,None]
    edge=ss(.27,.42,e)*ss(.62,.47,e)*(c>.02)*np.clip(.55+.5*nF+.25*nM,0,1)
    # толщина льда: тень от края на чистое стекло
    shd=bl(m,5);shd=np.roll(shd,(4,3),(0,1))
    I=P*(1-m[...,None])+cl*(.72+.28*shd)[...,None]*m[...,None]
    I=I*(1-edge[...,None]*.85)+np.array([252,243,234],np.float32)*edge[...,None]*.85
    if t<6.6:
        # тень и варежка со смазом
        ac=np.zeros((H,W),np.float32);cc=np.zeros((H,W,3),np.float32);n=5
        lift=1-ss(T0-.35,T0,t)+ss(T1,T1+.35,t);sc=1.04+.05*lift
        for k in range(n):
            MM=spriteM(t+(k/n-.5)*.55/FPS,sc=sc);a=cv2.warpAffine(sa,MM,(W,H));ac+=a;cc+=cv2.warpAffine(spr*sa[...,None],MM,(W,H))
        ac/=n;cc/=n;s=bl(ac,14+22*lift);s=cv2.warpAffine(s,np.float32([[1,0,9+26*lift],[0,1,12+40*lift]]),(W,H))
        I=I*(1-.42*(1-.4*lift)*s[...,None]);I=I*(1-ac[...,None])+cc*ac[...,None]**0*np.array([1.03,.98,.95],np.float32)
    for q in parts:dot(I,q[0],q[1],q[4],.9)
    z=1+.055*ss(5.6,10,t)*1.0+.012*t/10
    MZ=np.array([[z,0,(1-z)*735],[0,z,(1-z)*950]],np.float32);I=cv2.warpAffine(I,MZ,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
    for x,y,zz,p0 in sn:
        sp=70+260*zz;yv=(y+sp*t)%(H+40)-20;xv=(x+28*np.sin(t*.9+p0)*(0.5+zz)+18*t)%W;dot(I,xv,yv,1.6+8.5*zz**1.5,.80-.35*zz)
    vg=1-.20*ss(.75,1.5,np.hypot((xx-540)/540,(yy-960)/960));I=I*vg[...,None]
    cv2.imencode('.jpg',np.clip(I,0,255).astype(np.uint8),[1,95])[1].tofile(f'{OUT}/f{f:04d}.jpg')
