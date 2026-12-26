"""«Комфорт» на коричневом: вырезка подушки с верной формой (kaspi scene_C_fix, реальное фото низа) на студийный фон. Без ИИ, 0 кредитов."""
import cv2, numpy as np, os
D=os.path.dirname(os.path.abspath(__file__))+'/../'; K=D+'../../kaspi/comfort_40x60/gen/scene_C_fix.png'; Z=D+'../pillow3_comfort_40x60/real/03_bottom_zipper.jpg'
W,H=1800,2400; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); rng=np.random.default_rng(2)
def bg(cx,cy,rx,ry,hor):
    g=np.exp(-(((xx-cx)/rx)**2+((yy-cy)/ry)**2))[...,None]
    w=np.array([15,21,36],np.float32)+g*np.array([40,62,100],np.float32)
    f=np.array([24,33,54],np.float32)*(1.15-.45*np.abs(xx-cx)/900)[...,None]*(1.0-.25*(yy-hor)/(H-hor))[...,None]
    m=(1/(1+np.exp(-np.clip((yy-hor)/5,-50,50))))[...,None]; return w*(1-m)+f*m
def cut(im,poly,shrink=1,fg=None,it=6):
    m=np.full(im.shape[:2],cv2.GC_BGD,np.uint8); p=np.int32(poly); cv2.fillPoly(m,[p],cv2.GC_PR_FGD)
    r=np.zeros(im.shape[:2],np.uint8); cv2.fillPoly(r,[p],1)
    if fg is not None: cv2.fillPoly(m,[np.int32(q) for q in fg],cv2.GC_FGD)
    cv2.grabCut(im,m,None,np.zeros((1,65)),np.zeros((1,65)),it,cv2.GC_INIT_WITH_MASK)
    a=((m==1)|(m==3)).astype(np.uint8); a=cv2.morphologyEx(a,cv2.MORPH_OPEN,np.ones((9,9))); a=cv2.morphologyEx(a,cv2.MORPH_CLOSE,np.ones((25,25)))
    n,l,s,_=cv2.connectedComponentsWithStats(a); a=(l==1+s[1:,4].argmax()).astype(np.uint8)
    a=cv2.erode(a,np.ones((3,3)),iterations=shrink); return cv2.GaussianBlur(cv2.medianBlur(a*255,15).astype(np.float32)/255,(0,0),1.2)
def put(o,im,a,k,x,y):
    M=np.float32([[k,0,x],[0,k,y]]); i=cv2.warpAffine(im.astype(np.float32),M,(W,H),flags=cv2.INTER_CUBIC); m=np.clip(cv2.warpAffine(a,M,(W,H)),0,1)[...,None]
    return o*(1-m)+np.clip(i,0,255)*m,m[...,0]
def shadow(m,dy,s,k): return 1-k*cv2.GaussianBlur(np.roll(m,dy,0),(0,0),s)[...,None]
# 1. Подушка с рукой
im=cv2.imread(K); s=2048/1100
out=np.array([(180,625),(190,600),(370,585),(520,570),(600,525),(700,520),(716,560),(705,595),(790,598),(815,640),(880,665),(897,700),(885,735),(800,765),(725,790),(630,825),(500,835),(420,875),(330,880),(285,865),(190,765),(185,735),(230,700),(200,650)])*s
a=cut(im,out,2); lit=(im/255.)**.80; lit=np.where(lit>.62,.62+.34*np.tanh((lit-.62)/.42),lit)*255
o=bg(900,1000,950,620,1180)
sh=np.zeros((H,W),np.uint8); cv2.ellipse(sh,(880,1600),(790,130),-9,0,360,255,-1); o*=1-.75*cv2.GaussianBlur(sh,(0,0),60)[...,None]/255.
_,m=put(o,lit,a,1.19,-285,-200); o*=shadow(m,34,16,.8); o,m=put(o,lit,a,1.19,-285,-200); clean=o.copy(); mp=m
h=cv2.imread(D+'comfort/gen/41.jpg'); s=1792/480
hp=np.array([(478,155),(480,300),(440,300),(395,322),(360,318),(300,316),(296,300),(330,282),(380,250),(430,205)])*s-np.array([18,15]); hp[:2,0]=1791
b=cut(h,hp,1); skin=(h[...,2].astype(int)-h[...,0]>28).astype(np.uint8); skin=cv2.morphologyEx(skin,cv2.MORPH_CLOSE,np.ones((15,15)))
ns,ls,st,_=cv2.connectedComponentsWithStats(skin*(b>.3).astype(np.uint8)); hand=(ls==1+st[1:,4].argmax()).astype(np.uint8); cn,_=cv2.findContours(hand,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
hand=cv2.GaussianBlur(cv2.drawContours(np.zeros_like(hand),cn,-1,1,-1).astype(np.float32),(0,0),1.2)
_,mh=put(o,h,hand,1,8,0); hs=np.roll(np.roll(mh,38,0),-6,1); o*=1-.62*(cv2.GaussianBlur(hs,(0,0),16)*mp)[...,None]
o,_=put(o,h,hand,1,8,0)
def save(n,o): cv2.imwrite(D+f'comfort/gen/fix/{n}.jpg',np.clip(o+rng.normal(0,1.5,(H,W,1)),0,255).astype(np.uint8),[1,95])
save('45',o); save('46',clean)
# 2. Низ с молнией: реальное фото владельца
z=cv2.imread(Z); zp=[(0,205),(80,215),(85,160),(125,110),(160,82),(480,92),(480,60),(542,60),(545,82),(620,100),(632,380),(690,480),(690,620),(645,700),(645,950),(600,1000),(185,1000),(120,770),(45,720),(35,600),(45,510),(85,320),(0,300)]
c=cut(z,zp,1,[[(135,115),(165,90),(370,92),(400,100),(400,330),(200,320),(140,200)],[(486,66),(538,66),(540,92),(488,92)]])
sk=cv2.GaussianBlur((((z[...,2].astype(int)-z[...,0])>38)&(np.mgrid[0:1000,0:750][0]<360)).astype(np.float32),(0,0),4); sk=np.clip(sk*1.6,0,1)
w=((c>.9)&(sk<.1)&(z.mean(2)>90)).astype(np.float32); f=z.astype(np.float32)
low=np.stack([cv2.GaussianBlur(f[...,i]*w,(0,0),22)/(cv2.GaussianBlur(w,(0,0),22)+1e-3) for i in range(3)],2); g=np.clip(np.array([212,219,226],np.float32)/np.maximum(low,60),.7,1.7)
g=1+(g-1)*(1-sk)[...,None]*.92; f=np.clip(f*g,0,255); f=np.where(sk[...,None]>.3,f*1.08,f); dt=(f/255-.84)*1.25+.84; f=np.clip(dt*255*(1-sk[...,None])+f*sk[...,None],0,250)
Y=f.mean(2,keepdims=True); f=np.where((sk[...,None]<.25)&(Y>95),Y*np.array([.945,.985,1.02]),f); f=np.clip(np.where(sk[...,None]>.3,f*np.array([1.05,1.12,1.18]),f),0,250).astype(np.float32); cv2.fillConvexPoly(c,np.int32([(482,68),(537,64),(540,91),(485,95)]),1.)
nl=np.zeros(c.shape,np.float32)
for x,y,an in ((250,100,-10),(315,128,5),(346,152,5),(371,225,5),(309,338,10)): cv2.ellipse(nl,(x,y),(14,8),an,0,360,1,-1)
f=np.clip(f*(1+cv2.GaussianBlur(nl,(0,0),2)[...,None]*np.array([.12,.17,.26])),0,250).astype(np.float32)
f=cv2.resize(f,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC); f=f+.6*(f-cv2.GaussianBlur(f,(0,0),2)); c=cv2.resize(c,None,fx=2,fy=2)
o=bg(960,1250,1050,900,2600); _,m=put(o,f,c,1.2,0,560); o*=1-.6*cv2.GaussianBlur(np.vstack([np.zeros((40,W),np.float32),m[:-40]]),(0,0),45)[...,None]
o,m=put(o,f,c,1.2,0,560); fall=np.clip((yy-1500)/900,0,1)[...,None]; o=o*(1-.62*fall)
save('47',o)
