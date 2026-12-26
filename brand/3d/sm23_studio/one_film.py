"""«Последние 10 секунд», v3 один дубль: python3 one_film.py A.mp4 B.mp4 КАДРЫ_ОТСЧЁТА OUT.mp4 [B_СДВИГ]. Музыка своя, шумы Epidemic Sound."""
import sys,os,glob,subprocess,cv2,numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
sys.path.insert(0,'/home/user/Ataria/brand/3d/sm23_studio'); import montazh as m
SH=[('o1',96),('o2',72),('o3',72),('o4',180)]; FPS=24; A={}; t=0
for s,n in SH: A[s]=t/FPS; t+=n
T=t/FPS; R=48000; VA,VB,D,O=sys.argv[1:5]; X=os.path.dirname(os.path.abspath(__file__))+'/../sfx_one/'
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
    for i,(k,d) in enumerate(((86,0),(90,.12),(93,.24),(98,.38),(102,.52),(93,1.2),(98,1.6),(90,2.0),(93,2.6),(86,3.1),(90,3.7),(93,4.2),(98,4.9),(102,5.4),(93,6.0))): cel(k,z+d,.066,3,.25+.5*(i%2))
    fx('bells',z,.36,0,4.4,.01,1.6,.6,hp=500); fx('shimmer',z+.05,.34,0,4,.05,1.5,.6); fx('swoosh',z-.35,.6,.3,1.8,hp=250)
    # жизнь семьи поверх отсчёта
    fx('swoosh',1.35,.16,.3,1.2,hp=300); fx('boy',3.95,.30,0,1.5,.02,.3,.35,hp=160); fx('mom',4.25,.20,0,1.3,.02,.3,.35,hp=160); fx('run',5.0,.22,0,2.0,.03,.4,.35); fx('plate',7.72,.34,0,1.2,.01,.4,.3)
    fx('cheer',z+.08,.26,0,3.4,.06,1.8,.5,lp=5200,hp=180); fx('boy',z+.75,.22,0,2.0,.02,.4,.4,hp=160); fx('fire',z+.0,.50,.0,7.0,.02,2.6,.4,lp=2600); fx('shimmer',z+4.85,.26,0,2.6,.05,1.2,.6)
    g=np.random.default_rng(3); L=int(2.0*R); ir=g.normal(size=(L,2))*np.exp(-np.arange(L)/R*3.0)[:,None]; ir=sosfilt(butter(2,[250,5200],'band',fs=R,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0)); w=np.stack([fftconvolve(wet[:,i],ir[:,i])[:n] for i in(0,1)],1)
    x=mus+dry+w*.55; e=np.ones(n); k=int(1.1*R); e[-k:]=np.linspace(1,0,k)**1.3; x*=e[:,None]; x*=.5/np.abs(x).max(); wavfile.write(out,R,(x*32767).astype(np.int16))
W=O[:-4]+'.wav'; sound(W)
p=subprocess.run(['ffmpeg','-i',W,'-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr; I=float(p.split('I:')[-1].split('LUFS')[0]); g=-14-I; print('громкость',I)
def rd(v):
    c=cv2.VideoCapture(v); L=[]
    while 1:
        ok,f=c.read()
        if not ok: break
        L.append(f)
    g=[cv2.cvtColor(cv2.resize(f,(360,640),interpolation=3),6) for f in L]; d=[cv2.absdiff(a,b).mean() for a,b in zip(g,g[1:])]; n=0; dis=cv2.DISOpticalFlow_create(1); Y,X=np.mgrid[0:L[0].shape[0],0:L[0].shape[1]].astype(np.float32)
    for k in range(1,len(L)-1):   # сдвоенные кадры заменяем промежуточными
        if d[k-1]<.5 and d[k]>1 and (k<2 or d[k-2]>.9):
            a,b=L[k-1],L[k+1]; h=lambda q:cv2.cvtColor(q,6); w=lambda q,F,t:cv2.remap(q,X-F[...,0]*t,Y-F[...,1]*t,1,borderMode=1); L[k]=cv2.addWeighted(w(a,dis.calc(h(b),h(a),None)*-1,.5),.5,w(b,dis.calc(h(a),h(b),None)*-1,.5),.5,0); n+=1
    print(v,len(L),c.get(5),'исправлено',n); return L
def fl(a,b): D_=cv2.DISOpticalFlow_create(2); return cv2.GaussianBlur(D_.calc(cv2.cvtColor(a,6),cv2.cvtColor(b,6),None),(0,0),2)
def wp(a,F,t): Y,X=np.mgrid[0:a.shape[0],0:a.shape[1]].astype(np.float32); return cv2.remap(a,X-F[...,0]*t,Y-F[...,1]*t,1,borderMode=1)
def aff(a,b,box):
    x0,y0,x1,y1=box; m=np.zeros(a.shape[:2],np.uint8); m[y0-150:y1+90,x0-60:x1+60]=255; m[y0-2:y1+2,x0-2:x1+2]=0; ga,gb=cv2.cvtColor(a,6),cv2.cvtColor(b,6)
    p=cv2.goodFeaturesToTrack(ga,200,.01,4,mask=m); q,st,_=cv2.calcOpticalFlowPyrLK(ga,gb,p,None,winSize=(25,25),maxLevel=4); r,_,e=cv2.calcOpticalFlowPyrLK(gb,ga,q,None,winSize=(25,25),maxLevel=4); k=(st.ravel()==1)&(np.abs(p-r).reshape(-1,2).max(1)<.6); M,inl=cv2.estimateAffine2D(p[k],q[k],ransacReprojThreshold=.8); return M,int(inl.sum())
def fix10(L,a=12,b=23,sw=24):
    """кадры 13-22 показывали 00:19: цифры взяты из соседних кадров того же дубля по движению камеры; 10 -> 09 ровно на 1-й секунде"""
    mid=17.5; BX={a:(300,578,390,622),b:(249,591,334,632)}; P=list(L)
    for i in range(a+1,b):
        r=a if i<=17 else b; M,n=aff(L[r],L[i],BX[r]); x0,y0,x1,y1=BX[r]; m=np.zeros(L[0].shape[:2],np.float32); m[y0:y1,x0:x1]=1; m=cv2.GaussianBlur(m,(0,0),1.6); h,w=m.shape
        W=cv2.warpAffine(L[r],M,(w,h),flags=cv2.INTER_CUBIC,borderMode=1); m=cv2.warpAffine(m,M,(w,h))[...,None]; P[i]=(L[i]*(1-m)+W*m).astype(np.uint8); print(i,n,end='; ')
    O=[]
    for k in range(sw):
        p=k*mid/sw; i=int(p); u=p-i; j=i+1 if i+1<=17 else i
        O.append(P[i] if u<.03 or i==j else cv2.addWeighted(wp(P[i],fl(P[i],P[j]),u),1-u,wp(P[j],fl(P[j],P[i]),1-u),u,0))
    return O+P[18:]
LA,LB=rd(VA),rd(VB); LA=fix10(LA) if len(sys.argv)>5 else LA; print('A',len(LA)); IV,GO=(246,240,230,255),(236,208,160,255); N=int(T*FPS)
up=lambda f:(lambda a:cv2.addWeighted(a,1.35,cv2.GaussianBlur(a,(0,0),1.6),-.35,0))(cv2.resize(f,(1080,1920),interpolation=cv2.INTER_LANCZOS4))
P=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','24','-i','-','-i',W,'-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-af',f'volume={g}dB,alimiter=limit=.82:level=0','-ar','48000','-c:a','aac','-b:a','256k','-t',str(T),'-movflags','+faststart',O],stdin=subprocess.PIPE)
for i in range(N):
    u=i/FPS
    if i<192: im=up(LA[min(i,len(LA)-1)])
    elif i<240: im=cv2.resize(cv2.imread(f'{D}/o3_{i-168:04d}.png'),(1080,1920),interpolation=cv2.INTER_LANCZOS4)
    else:
        v=u-10; x=ez((v-4.85)/.75)
        if x<1: im=up(LB[min(i-240,len(LB)-1)])
        if x>0: e=cv2.resize(cv2.imread(f'{D}/o4_{min(107,48+int((v-4.85)*24)):04d}.png'),(1080,1920),interpolation=cv2.INTER_LANCZOS4); im=e if x>=1 else cv2.addWeighted(e,x,im,1-x,0)
        im=(im*(.25+.75*ez(v/.3))).astype(np.uint8); m.over(im,m.logo(560),540,330,ez((v-5.3)/.5)); m.over(im,m.line('С Новым годом!',82,3,GO),540,480,ez((v-5.6)/.5))
    if not 192<=i<240: m.over(im,m.line('Создано с помощью ИИ',26,1,(215,215,215,255)),540,1862,.6)
    im=(im*(.8+.2*ez(u/.3))*(1-ez((u-(T-.45))/.45))).astype(np.uint8); P.stdin.write(im.tobytes())
P.stdin.close(); P.wait()
