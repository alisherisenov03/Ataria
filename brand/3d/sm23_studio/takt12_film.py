"""v10: переход часы -> часы комнаты (12:00) -> отъезд; настройки комнат в ROOM, номер в N. Прежнее:  FIX=0 не чинить сдвоенные кадры (кукольный шаг), T_END длина концовки в кадрах, X0 начало наплыва. v5: экран комбайна 10-6 -> ручка -> часы 3-2-1 -> семья. python3 takt5_film.py КАДРЫ_ОТСЧЁТА КАДРЫ_РУЧКИ КАДРЫ_ЧАСОВ OUT.mp4 [МАКЕТ=1]"""
import sys,os,glob,subprocess,cv2,numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
sys.path.insert(0,'/home/user/Ataria/brand/3d/sm23_studio'); import montazh as m
SH=[('o1',96),('o2',72),('o3',72),('o4',int(os.environ.get('T_END',192)))]; FPS=24; A={}; t=0
for s,n in SH: A[s]=t/FPS; t+=n
T=t/FPS; R=48000; D,DP,DC,VB,O=sys.argv[1:6]; X=os.path.dirname(os.path.abspath(__file__))+'/../sfx_one/'
ez=lambda u:(lambda u:u*u*u*(u*(6*u-15)+10))(max(0,min(1,u)))
def sound(out):
    n=int(R*T); mus=np.zeros((n,2)); dry=np.zeros((n,2)); wet=np.zeros((n,2)); hz=lambda k:440*2**((k-69)/12); q=lambda l:np.arange(int(l*R))/R
    def add(b,x,a,v,p=.5):
        i=int(a*R); x=x[:max(0,n-i)]
        if len(x)==0: return
        if x.ndim==1: x=x[:,None]*np.array([np.cos(p*np.pi/2),np.sin(p*np.pi/2)])*1.41
        b[i:i+len(x)]+=x*v
    def fx(k,a,v,s=0,l=99,fi=.02,fo=.3,rv=.3,lp=None,hp=None):
        x=wavfile.read(X+k+'.wav')[1].astype(float)/32768; x=x[int(s*R):int((s+l)*R)].copy(); c=np.arange(len(x)); x*=(np.minimum(1,c/(fi*R+1))*np.minimum(1,(len(x)-c)/(fo*R+1)))[:,None]
        if lp: x=sosfilt(butter(2,lp,'low',fs=R,output='sos'),x,axis=0)
        if hp: x=sosfilt(butter(2,hp,'high',fs=R,output='sos'),x,axis=0)
        add(dry,x,a,v); add(wet,x,a,v*rv)
    def cel(k,a,v,l=2.6,p=.5):   # челеста: мягкий колокольчик
        c=q(l); f=hz(k); x=(np.sin(2*np.pi*f*c)+.34*np.sin(2*np.pi*f*4*c)*np.exp(-c*7)+.12*np.sin(2*np.pi*f*10.1*c)*np.exp(-c*16))*np.exp(-c*2.3)*np.minimum(1,c/.003)*np.clip((l-c)/.3,0,1); add(mus,x,a,v,p); add(wet,x,a,v*1.1,1-p)
    def pad(ks,a,l,v,at=.8,re=1.0,br=1300):
        c=q(l); e=np.clip(c/at,0,1)**1.4*np.clip((l-c)/re,0,1)
        for i,k in enumerate(ks):
            for j,d in enumerate((-.003,0,.0032)):
                ph=2*np.pi*np.cumsum(hz(k)*(1+d)*(1+.0016*np.sin(2*np.pi*(4.6+.3*i)*c+i+j)))/R; x=sum(np.sin(h*ph+h*i)/h**1.3 for h in range(1,8)); x=sosfilt(butter(2,br,'low',fs=R,output='sos'),x)*e; add(mus,x,a,v,.5+.32*(j-1)); add(wet,x,a,v*.5,.5-.32*(j-1))
    def bass(k,a,l,v): c=q(l); add(mus,(np.sin(2*np.pi*hz(k)*c)+.25*np.sin(4*np.pi*hz(k)*c))*np.minimum(1,c/.02)*np.exp(-c*.9)*np.clip((l-c)/.3,0,1),a,v)
    z=A['o4']   # ровно 10 с: удар на каждую секунду, гармония поднимается, перед нулём тишина
    def tok(a,v,k=38):
        c=q(.5); x=np.sin(2*np.pi*(hz(k)*c+2.2*(1-np.exp(-c*38))))*np.exp(-c*11)*np.minimum(1,c/.001); add(mus,x,a,v); add(wet,x,a,v*.35)
        c=q(.12); add(dry,np.sin(2*np.pi*2400*c)*np.exp(-c*70),a,v*.16); add(wet,np.sin(2*np.pi*2400*c)*np.exp(-c*70),a,v*.2)
    for i in range(10): tok(i,.15+.014*i,36+(i>=4)+(i>=7)*2); fx('click',i,.28+.03*i,l=.2,fo=.08,rv=.25)
    for i in range(6,10): tok(i+.5,.09+.02*(i-6),40)
    for a,e,c,b in ((0,4,(62,65,69),38),(4,7,(62,67,70),43),(7,9.55,(61,64,69,73),45)): pad(c,a,e-a+.35,.010+.0011*a,1.0 if a else 1.6,.35,900+130*a); bass(b,a,e-a,.09)
    for i,k in enumerate((74,77,81,86, 79,82,86, 85,88,93)): cel(k,i+.5 if i<7 else i+.25,.030+.003*i,1.8,.3+.4*(i%2))
    c=q(2.55); r_=np.random.default_rng(8).normal(size=len(c)); r_=sosfilt(butter(2,[900,6000],'band',fs=R,output='sos'),r_)*(c/2.55)**3.2; add(dry,r_,7.0,.030); add(wet,r_,7.0,.03)
    pad((62,66,69,74,78),z,T-z,.021,.05,1.6,2400); bass(38,z,4,.20); bass(26,z,2,.16); tok(z,.26,33)
    for i,(k,d) in enumerate(((86,0),(90,.12),(93,.24),(98,.38),(102,.52),(93,1.2),(98,1.6),(90,2.0),(93,2.6),(86,3.1),(90,3.7),(93,4.2),(98,4.9),(102,5.6),(93,6.3))): cel(k,z+d,.066,3,.25+.5*(i%2))
    fx('bells',z,.36,0,4.4,.01,1.6,.6,hp=500); fx('shimmer',z+.05,.34,0,4,.05,1.5,.6); fx('swoosh',z-.35,.6,.3,1.8,hp=250)
    # жизнь семьи поверх отсчёта
    fx('swoosh',6.1,.16,.2,1.8,.3,.8,hp=300,lp=3500)
    fx('cheer',z+.9,.11,0,4.5,.8,2.4,.6,lp=3800,hp=180); fx('mom',z+3.4,.15,0,1.3,.02,.3,.35,hp=160); [cel(k,z+5.25+d,.05,1.6,.5) for k,d in ((98,0),(105,.03))]; fx('boy',z+6.1,.22,0,2.0,.02,.4,.4,hp=160); fx('fire',z+.0,.50,.0,7.0,.02,2.6,.4,lp=2600); fx('shimmer',z+3.9,.2,0,2.0,.05,1.0,.6)
    g=np.random.default_rng(3); L=int(2.0*R); ir=g.normal(size=(L,2))*np.exp(-np.arange(L)/R*3.0)[:,None]; ir=sosfilt(butter(2,[250,5200],'band',fs=R,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0)); w=np.stack([fftconvolve(wet[:,i],ir[:,i])[:n] for i in(0,1)],1)
    x=mus+dry+w*.55; e=np.ones(n); k=int(1.1*R); e[-k:]=np.linspace(1,0,k)**1.3; x*=e[:,None]; x*=.5/np.abs(x).max(); wavfile.write(out,R,(x*32767).astype(np.int16))
W=O[:-4]+'.wav'; sound(W); p=subprocess.run(['ffmpeg','-i',W,'-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr; g=-14-float(p.split('I:')[-1].split('LUFS')[0])
IV,GO=(246,240,230,255),(236,208,160,255); rdi=lambda f,k=1.0:np.clip(cv2.resize(cv2.imread(f),(1080,1920),interpolation=cv2.INTER_CUBIC).astype(np.float32)*k,0,255)
def rd(v):
    c=cv2.VideoCapture(v); L=[]
    while 1:
        ok,f=c.read()
        if not ok: break
        L.append(f)
    g=[cv2.cvtColor(cv2.resize(f,(360,640),interpolation=3),6) for f in L]; d=[cv2.absdiff(a,b).mean() for a,b in zip(g,g[1:])]; n=0; dis=cv2.DISOpticalFlow_create(1); Y,X=np.mgrid[0:L[0].shape[0],0:L[0].shape[1]].astype(np.float32)
    for k in range(1,len(L)-1):   # сдвоенные кадры заменяем промежуточными
        if os.environ.get('FIX','1')=='1' and d[k-1]<.62 and d[k]>1 and (k<2 or d[k-2]>.9):
            a,b=L[k-1],L[k+1]; h=lambda q:cv2.cvtColor(q,6); w=lambda q,F,t:cv2.remap(q,X-F[...,0]*t,Y-F[...,1]*t,1,borderMode=1); L[k]=cv2.addWeighted(w(a,dis.calc(h(b),h(a),None)*-1,.5),.5,w(b,dis.calc(h(a),h(b),None)*-1,.5),.5,0); n+=1
    print(v,len(L),c.get(5),'исправлено',n); return L
LB=rd(VB)
up=lambda f:(lambda a:cv2.addWeighted(a,1.35,cv2.GaussianBlur(a,(0,0),1.6),-.35,0))(cv2.resize(f,(1080,1920),interpolation=cv2.INTER_LANCZOS4)).astype(np.float32)
q0=cv2.resize(cv2.imread(f'{DC}/f0240.png'),(720,1280)).astype(np.float32); w0=lambda a:np.array([a[60:380,300:660].reshape(-1,3).mean(0),a[900:1200,300:660].reshape(-1,3).mean(0)]).mean(0); GN=np.ones(3,np.float32); I0=int(os.environ.get('I0',262)); TT=T-3.2; SHY=float(os.environ.get('SHY',0)); print('цвет',GN)
ROOM={   # часы, центр и радиус на первом кадре (1080x1920), яркость b,g,r, фото для резкости, перспектива стены
 '1':('grafit',(925,259),62,(.66,.68,.70),'s1',0),'2':('emal',(326,575),72,(.66,.72,.78),None,1),'3':('krem',None,87,(.62,.68,.74),None,0),
 '4':('mult',(545,322),56,(.70,.76,.86),'c4',0),'5':('voilok',(890,335),100,(1.0,1.0,1.0),'c5',0),'6':('guash',(890,335),98,(.80,.86,.90),'c6b',0)}
NR=os.environ['N']; V9=os.path.dirname(VB)+'/'; cn_,pc,rc,tint,st_,pers=ROOM[NR]; TR=np.load(V9+'t%s.npy'%os.path.basename(VB)[1:-4])
if pc is None:
    g_=cv2.medianBlur(cv2.cvtColor(cv2.resize(LB[0],(1080,1920)),6),5)[480:760,840:]; h_=cv2.HoughCircles(g_,3,1,400,param1=90,param2=30,minRadius=60,maxRadius=100)[0,0]; pc=(h_[0]+840,h_[1]+480); print('старые часы',pc,h_[2])
tx=cv2.imread(V9+'clk/%s.png'%cn_,-1); tx=cv2.resize(tx,(900,900),interpolation=3).astype(np.float32); al=tx[...,3:]/255; rgb=tx[...,:3]*np.float32(tint); PAD=150
sq=lambda c,r:np.float32([[c[0]-r,c[1]-r],[c[0]+r,c[1]-r],[c[0]+r,c[1]+r],[c[0]-r,c[1]+r]])
k_=1/.92; QT=np.float32([[PAD,PAD],[PAD+900,PAD],[PAD+900,PAD+900],[PAD,PAD+900]])   # вся картинка часов = радиус/0,92
big=np.zeros((900+2*PAD,900+2*PAD,4),np.float32); big[PAD:-PAD,PAD:-PAD,:3]=rgb*al; big[PAD:-PAD,PAD:-PAD,3:]=al
shd=cv2.GaussianBlur(np.roll(big[...,3],(34,(-30 if NR=='2' else 26)),(0,1)),(0,0),26)*.62
# секундная стрелка: в полночь на 12, дальше тик каждую секунду (быстрый шаг с лёгкой отдачей)
SH_={'1':(.66,15,(38,40,205),19,0),'2':(.66,15,(36,38,195),19,0),'3':(.66,15,(36,38,195),19,0),'4':(.73,15,(95,48,22),0,.072),'5':(.61,24,(52,96,30),0,.072),'6':(.62,17,(38,46,196),0,.056)}[NR]
_yy,_xx=np.mgrid[0:big.shape[0],0:big.shape[1]].astype(np.float32); _xx-=PAD+450; _yy-=PAD+450
def SECF(i):
    n=max(0,(i-240)/24.); j=int(n); f=(n-j)*24; st=0 if j==0 else j-1+(1.0 if f>=6 else [0,.45,1.05,1.14,1.05,.98][int(f)]); a=2*np.pi*st/60; ux,uy=np.sin(a),-np.cos(a); ln,wd,c,hub,cap=SH_
    al_=(_xx*ux+_yy*uy)/414; pe=-_xx*uy+_yy*ux; w=wd/2*(1.0 if NR!='6' else 1)*np.clip(1.12-.32*al_/ln,.7,1.2)
    if NR=='6': w=w*(1+.14*np.sin(al_*31)); pe=pe+2.2*np.sin(al_*13)
    m=np.clip(w-np.abs(pe)+.5,0,1)*np.clip((ln-al_)*414,0,1)*np.clip((al_+.19)*414,0,1); r_=np.hypot(_xx,_yy)
    if hub: m=np.maximum(m,np.clip(hub-r_,0,1))
    if cap: m=m*np.clip(r_-cap*414,0,1)
    m=m.astype(np.float32); sh=cv2.GaussianBlur(np.roll(m,(9,8),(0,1)),(0,0),6)*(.42 if NR!='6' else .12); c_=np.float32(c)[None,None]*np.float32(tint)
    if NR=='5': c_=c_*(.80+.32*np.sin(al_*150+pe*.28))[...,None]          # витая пряжа
    elif NR=='6': c_=c_*(1+.10*np.sin(pe*1.3+al_*5))[...,None]
    else: c_=c_*(1.12-.30*np.clip(pe/wd+.5,0,1))[...,None]
    b_=big.copy(); b_[...,:3]*=1-(sh*big[...,3])[...,None]; b_[...,:3]=b_[...,:3]*(1-m[...,None])+c_*m[...,None]; return b_
if pers:   # часы на боковой стене уходят в перспективу
    f=1510.; vx,vy=606*2.16,340*2.16; cx=540.; d=np.array([vx-cx,0,f]); d/=np.linalg.norm(d); P0=np.array([(pc[0]-cx)/f,(pc[1]-vy)/f,1.]); rw=rc/f; pr=lambda q:[f*q[0]/q[2]+cx,f*q[1]/q[2]+vy]
    QN=np.float32([pr(P0+d*a*rw*k_+np.array([0,b*rw*k_,0])) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))])
else: QN=sq(pc,rc*k_)
CN=np.float32(pc); Bf=np.arange(226,241,2); Br=np.interp(np.arange(226,241),Bf,[379.5,368.3,356.3,345,333.8,322.5,310.5,299.3])*295/299.3; By=np.interp(np.arange(226,241),Bf,[994.5,993.8,992.3,990,986.3,982.5,978,972.8])-5.5; Z1=int(os.environ.get('Z1',335))
def view(i):
    j=min(max(i,226),240)-226; R_=Br[j]; c0=np.float32([534.5,By[j]]); Z0=R_/rc
    if i<=240: lz=np.log(Z0); 
    else: t=min(1,(i-240)/(Z1-240)); lz=np.log(Z0)*(2*t**3-3*t*t+1)-.018*(Z1-240)*(t**3-2*t*t+t)
    Z=np.exp(lz); s_=lz/np.log(Z0); F_=(Z0*CN-c0)/(Z0-1); c=F_+Z*(CN-F_); w=max(0,min(1,(s_-.15)/.85)); w=w*w*(3-2*w) if pers else 1
    off=(QN-CN)*(1-w)+sq((0,0),rc*k_)*w; return cv2.getPerspectiveTransform(QN,(c+Z*off).astype(np.float32)),Z
if st_: ST=cv2.imread(V9+st_+'.png').astype(np.float32); ST*=(cv2.resize(LB[0],(90,160),interpolation=3).reshape(-1,3).mean(0)/cv2.resize(ST,(90,160),interpolation=3).reshape(-1,3).mean(0)).astype(np.float32)
if NR=='3':   # старые часы закрываем ровной стеной
    for k in range(len(LB)):
        q=cv2.perspectiveTransform(np.float32([[pc,(pc[0]+rc,pc[1])]]),TR[k])[0]*(720/1080); R_=np.linalg.norm(q[1]-q[0])*1.32; x0,y0=int(q[0][0]),int(q[0][1]); Yy,Xx=np.mgrid[0:1280,0:720].astype(np.float32); d=np.hypot(Xx-x0,Yy-y0)/R_
        xa=max(0,int(x0-R_*1.02)); ya,yb=int(y0-R_),int(y0+R_); L=LB[k].astype(np.float32); top=cv2.GaussianBlur(L[ya-8:ya],(0,0),5).mean(0); bot=cv2.GaussianBlur(L[yb:yb+8],(0,0),5).mean(0); w=np.clip((Yy[...,None]-ya)/(yb-ya),0,1); fl=top[None]*(1-w)+bot[None]*w+np.random.default_rng(k).normal(size=(1280,720,1))*1.2; m_=np.clip((1-d)/.12,0,1)[...,None]; LB[k]=np.clip(L*(1-m_)+fl*m_,0,255).astype(np.uint8)
YL={'1':400,'4':470,'5':540,'6':470}.get(NR,0); STM=np.repeat(np.clip((YL-np.arange(1920,dtype=np.float32))/70+.5,0,1)[:,None],1080,1)   # резкое фото только на стене, люди всегда из видео
def pyr(a,q):   # уменьшаем без ряби
    while q<.5: a=cv2.pyrDown(a); q*=2
    return a
gr=np.random.default_rng(1); GRN=[cv2.GaussianBlur(gr.normal(size=(1920,1080)).astype(np.float32),(0,0),.8)[...,None]*3.2 for _ in range(6)]; _,Z_E=view(9999)
def room(i):
    k=min(max(0,i-I0),len(LB)-1); H,Z=view(i); wp=lambda a,M,bm=1:cv2.warpPerspective(a,M,(1080,1920),flags=cv2.INTER_CUBIC,borderMode=bm)
    sc=lambda a:np.diag([1080/a.shape[1],1920/a.shape[0],1.]); src=up(LB[k]) if Z<1.02 else LB[k].astype(np.float32); o=wp(src,H@sc(src)) if Z>1.0005 else src
    if Z>=1.02 and Z<1.35: q=(1.35-Z)/.33; o=o*(1-q)+wp(up(LB[k]),H)*q
    if st_:
        q=max(0,min(1,(Z-1.5)/.8)); 
        if q>0: q=cv2.warpPerspective(STM,H@TR[k],(1080,1920),flags=1,borderMode=1)[...,None]*q; o=o*(1-q)+wp(ST,H@TR[k]@sc(ST))*q
    M=H@TR[k]@cv2.getPerspectiveTransform(QT,QN); q=cv2.perspectiveTransform(QT[None],M)[0]; sz=min(np.linalg.norm(q[0]-q[1]),np.linalg.norm(q[1]-q[2]))/900; b=SECF(i); n=1
    S_=np.dstack([b,shd])
    while sz*n<.5: S_=cv2.pyrDown(S_); n*=2
    L_=cv2.warpPerspective(S_,M@np.array([[n,0,(n-1)/2],[0,n,(n-1)/2],[0,0,1.]]),(1080,1920),flags=1,borderMode=0); L_=cv2.GaussianBlur(L_,(0,0),.9) if Z<1.6 else L_
    o=o*(1-L_[...,4:5]*(1-L_[...,3:4])); o=o*(1-L_[...,3:4])+L_[...,:3]
    if Z>1.02: o=o+GRN[i%6]*min(1,(Z-1)/1.5)
    return np.clip(o,0,255).astype(np.float32)
if NR=='2':   # ужин: настоящая камера по глубине вместо растягивания картинки
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from kamera3d import Room
    RM=Room(os.environ['DEP'],TR,pc,606*2.16); M0,M1=np.log(295/(rc*RM.crop)),np.log(1.07); up3=lambda f:cv2.resize(f,(1440,2560),interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    CQ=np.array([P0+d*a*rw*k_+np.array([0,b*rw*k_,0]) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))])/P0[2]   # часы в пространстве, стена на глубине 1
    def cam2(i):
        k=min(max(0,i-I0),len(LB)-1); j=min(max(i,226),240)-226; t=min(1,max(0,(i-240)/(Z1-240))); lm=M1+(M0-M1)*(2*t**3-3*t*t+1)-.018*(Z1-240)*(t**3-2*t*t+t); lm+=np.log(Br[j]/295); s_=(lm-M1)/(M0-M1); w=min(1,max(0,s_)); w=w*w*(3-2*w) if w<1 else 1
        lm=lm-.04*ez((i-345)/85.); C=RM.cam(k,np.exp(lm),w,(534.5,By[j]),i); q=C[5]-P0/P0[2]; xy,_=RM.proj(CQ+np.array([q[0],q[1],0]),C); return k,C,xy.astype(np.float32)
    def room(i):
        k,C,xy=cam2(i); o,ok=RM.draw(up3(LB[k]),k,C); M=cv2.getPerspectiveTransform(QT,xy); sz=min(np.linalg.norm(xy[0]-xy[1]),np.linalg.norm(xy[1]-xy[2]))/900; S_=np.dstack([SECF(i),shd]); n=1
        while sz*n<.5: S_=cv2.pyrDown(S_); n*=2
        L_=cv2.warpPerspective(S_,M@np.array([[n,0,(n-1)/2],[0,n,(n-1)/2],[0,0,1.]]),(1080,1920),flags=1,borderMode=0); o=o*(1-L_[...,4:5]*(1-L_[...,3:4])); o=o*(1-L_[...,3:4])+L_[...,:3]
        yy=np.arange(1920,dtype=np.float32)[:,None,None]; xx=np.arange(1080,dtype=np.float32)[None,:,None]; vg=1-.34*np.clip(1-yy/760,0,1)**1.6*np.clip((i-262)/70,0,1)-.16*np.clip(np.abs(xx-540)/540-.45,0,1)   # верх комнаты уходит в тень
        return np.clip(o*vg+GRN[i%6]*.75,0,255).astype(np.float32)
    if 'GEN' in os.environ:   # после часов идёт заново снятый дубль: кадр 5 дубля = кадр 248 фильма
        GL=rd(os.environ['GEN']); room3=room
        def room(i):
            k=i-248+5; y=ez((i-243)/9.)
            b=np.clip(up(GL[min(max(k,0),len(GL)-1)])+GRN[i%6]*.45,0,255) if y>0 else 0
            return (b if y>=1 else room3(i) if y<=0 else room3(i)*(1-y)+b*y).astype(np.float32)
    def turn(im,i):   # наши часы чуть заранее поворачиваются под угол стены
        w=ez((i-206)/34.)
        if w<=0: return im
        g=min(1,(i-206)/12.); a=im.copy(); ya_=np.linspace(0,1,1920,dtype=np.float32)[:,None,None]; ref=im[:300,100:140].mean((0,1))*(1-ya_)+im[-300:,100:140].mean((0,1))*ya_; m=(np.clip((95-np.arange(1080))/30.,0,1)*g)[None,:,None].astype(np.float32); a=a*(1-m)+ref*m
        j=min(max(i,226),240)-226; R_=Br[j] if i>=226 else 295*(1+.0185*(240-i)); c=np.float32([534.5,By[j]+(226-i if i<226 else 0)*.4]); _,_,xy=cam2(i); s0=sq((0,0),R_*k_); q=(xy-np.float32([534.5,By[j]]))*(R_/Br[j]); a=cv2.copyMakeBorder(a,0,0,700,700,cv2.BORDER_REPLICATE)
        return cv2.warpPerspective(a,cv2.getPerspectiveTransform(c+s0+np.float32([700,0]),(c+s0*(1-w)+q*w).astype(np.float32)),(1080,1920),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
def zoom(a,z): M=np.float32([[z,0,540*(1-z)],[0,z,1000*(1-z)]]); return cv2.warpAffine(a,M,(1080,1920),flags=cv2.INTER_CUBIC,borderMode=1)
P=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','24','-i','-','-i',W,'-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-af',f'volume={g}dB,alimiter=limit=.82:level=0','-ar','48000','-c:a','aac','-b:a','192k','-t',str(T),'-movflags','+faststart',O],stdin=subprocess.PIPE)
for i in (map(int,os.environ['F'].split(',')) if 'F' in os.environ else range(int(T*24))):
    u=i/24; x=ez((u-6.3)/1.15)
    if x<1: im=rdi(f'{DP}/d_{min(172,i):04d}.png')
    if x>0:
        y=ez((u-9.62)/.5)   # стык часов из Blender и живой съёмки
        if y<1: e=rdi(f'{DC}/f{min(i,240):04d}.png',.45+.55*ez((u-6.3)/1.7))*(1+(GN-1)*ez((u-7.4)/2.4)).astype(np.float32)
        if NR=='2' and x>0 and y<1: e=turn(e,i)
        if y>0: b=room(i); e=b if y>=1 else e*(1-y)+b*y
        im=e if x>=1 else im*(1-x)+e*x
    im=np.clip(im,0,255).astype(np.uint8)
    for k in (3,2,1):
        v=u-(10-k)
        if 0<=v<1: m.over(im,m.line(str(k),150,0,(250,236,212,255)),540,1560,ez((v-(.25 if k==3 else 0))/.28)*ez((1-v)/.22))
    sh=SHY*ez((u-TT+1.4)/2.6)   # подъём кадра под титр, чтобы не закрывать лица
    if sh>.05:
        im=cv2.warpAffine(im,np.float32([[1,0,0],[0,1,-sh]]),(1080,1920),flags=1,borderMode=cv2.BORDER_REFLECT); e_=np.clip((np.arange(1920,dtype=np.float32)-(1920-sh-170))/170,0,1)[:,None,None]; im=(im*(1-e_*e_*(3-2*e_)*.97)).astype(np.uint8)
    v=u-TT
    if v>0:
        yy=np.arange(1920,dtype=np.float32)[:,None,None]; g1=np.clip((yy-1330)/150,0,1); g1=g1*g1*(3-2*g1); g2=np.clip((420-yy)/330,0,1); im=(im*(1-(.62*g1+.30*g2)*ez(v/1.4))).astype(np.uint8)
        m.over(im,m.logo(560),540,190,ez(v/1.0)); m.over(im,m.line('Поздравляем вас',58,2,GO),540,1452,ez((v-.7)/1.0)); m.over(im,m.line('с наступающим Новым годом!',58,2,GO),540,1534,ez((v-.9)/1.0))
    im=(im*(.75+.25*ez(u/.35))*(1-ez((u-(T-.4))/.4))).astype(np.uint8); (cv2.imwrite(O[:-4]+'_%04d.png'%i,im) if 'F' in os.environ else P.stdin.write(im.tobytes()))
P.stdin.close(); P.wait()
