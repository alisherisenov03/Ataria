"""v5: экран комбайна 10-6 -> ручка -> часы 3-2-1 -> семья. python3 takt5_film.py КАДРЫ_ОТСЧЁТА КАДРЫ_РУЧКИ КАДРЫ_ЧАСОВ OUT.mp4 [МАКЕТ=1]"""
import sys,os,glob,subprocess,cv2,numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
sys.path.insert(0,'/home/user/Ataria/brand/3d/sm23_studio'); import montazh as m
SH=[('o1',96),('o2',72),('o3',72),('o4',180)]; FPS=24; A={}; t=0
for s,n in SH: A[s]=t/FPS; t+=n
T=t/FPS; R=48000; D,DP,DC,O=sys.argv[1:5]; X=os.path.dirname(os.path.abspath(__file__))+'/../sfx_one/'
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
    fx('swoosh',5.05,.42,.3,1.6,.1,.5,hp=220); fx('shimmer',5.75,.10,0,1.2,.05,.8,.6)
    fx('cheer',z+.45,.26,0,4.2,.35,2.0,.5,lp=5200,hp=180); fx('mom',z+2.6,.18,0,1.3,.02,.3,.35,hp=160); fx('boy',z+1.3,.22,0,2.0,.02,.4,.4,hp=160); fx('fire',z+.0,.50,.0,7.0,.02,2.6,.4,lp=2600); fx('shimmer',z+3.9,.2,0,2.0,.05,1.0,.6)
    g=np.random.default_rng(3); L=int(2.0*R); ir=g.normal(size=(L,2))*np.exp(-np.arange(L)/R*3.0)[:,None]; ir=sosfilt(butter(2,[250,5200],'band',fs=R,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0)); w=np.stack([fftconvolve(wet[:,i],ir[:,i])[:n] for i in(0,1)],1)
    x=mus+dry+w*.55; e=np.ones(n); k=int(1.1*R); e[-k:]=np.linspace(1,0,k)**1.3; x*=e[:,None]; x*=.5/np.abs(x).max(); wavfile.write(out,R,(x*32767).astype(np.int16))
W=O[:-4]+'.wav'; sound(W); p=subprocess.run(['ffmpeg','-i',W,'-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr; g=-14-float(p.split('I:')[-1].split('LUFS')[0])
IV,GO=(246,240,230,255),(236,208,160,255); rd=lambda f,k=1.0:np.clip(cv2.resize(cv2.imread(f),(1080,1920),interpolation=cv2.INTER_CUBIC).astype(np.float32)*k,0,255)
P=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','24','-i','-','-i',W,'-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-af',f'volume={g}dB,alimiter=limit=.82:level=0','-ar','48000','-c:a','aac','-b:a','192k','-t',str(T),'-movflags','+faststart',O],stdin=subprocess.PIPE)
for i in range(int(T*24)):
    u=i/24; x=ez((u-5.72)/.48)
    if i<72: im=rd(f'{D}/o1_{i:04d}.png')
    elif i<118: im=rd(f'{DP}/b_{i:04d}.png')
    else:
        if x<1: im=rd(f'{DP}/p_{min(53,i-96):04d}.png')
        if x>0: e=rd(f'{DC}/f{i:04d}.png',1+.3*ez((u-10)/1.5)); im=e if x>=1 else im*(1-x)+e*x
    im=im.astype(np.uint8)
    if i<96: m.over(im,m.line('До Нового года',88,3,IV),540,335,ez((u-.25)/.5)*ez((3.35-u)/.35))
    for k in (3,2,1):
        v=u-(10-k)
        if 0<=v<1: m.over(im,m.line(str(k),150,0,(250,236,212,255)),540,1560,ez(v/.18)*ez((1-v)/.16))
    v=u-15.2
    if v>0: m.over(im,m.logo(560),540,300,ez(v/.6)); m.over(im,m.line('С Новым годом!',82,3,GO),540,450,ez((v-.4)/.6))
    m.over(im,m.line('макет движения, Blender',30,1,(225,225,225,255)),540,1850,.6); im=(im*(.75+.25*ez(u/.35))*(1-ez((u-(T-.4))/.4))).astype(np.uint8); P.stdin.write(im.tobytes())
P.stdin.close(); P.wait()
