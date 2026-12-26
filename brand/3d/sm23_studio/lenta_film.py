"""Сборка «Ленты»: python3 lenta_film.py КАДРЫ OUT.mp4 [STEP]. Музыка своя (синтез), шумы Epidemic Sound."""
import sys,os,glob,subprocess,cv2,numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
sys.path.insert(0,'/home/user/Ataria/brand/3d/sm23_studio'); import montazh as m
SH=[('l1',92),('l2',80),('l3',84),('l4',132)]; FPS=24; A={}; t=0
for s,n in SH: A[s]=t/FPS; t+=n
T=t/FPS; R=48000; D,O=sys.argv[1:3]; ST=int(sys.argv[3]) if len(sys.argv)>3 else 1; X=os.path.dirname(os.path.abspath(__file__))+'/../sfx_lenta/'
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
    z=A['l4']; bt=z/18   # 18 долей до финала: склейки попадают почти на долю
    H=[(0,(62,66,69),38),(4.5,(59,62,66),35),(9,(55,59,62,66),31),(13.5,(57,61,64,67),33)]
    for i,(a,c,b) in enumerate(H): e=(H[i+1][0] if i<3 else 18); pad(c,a*bt,(e-a)*bt+.5,.011+.003*i); bass(b,a*bt,3,.10)
    for i,k in enumerate((74,81,78,81,86,81, 78,83,78,81,83,78, 79,83,86,83,79,83, 81,85,88,85,81,91)): cel(k,.35+i*bt*.75,.040+.012*i/24,2.4,.3+.4*(i%2)) if .35+i*bt*.75<z-.15 else 0
    pad((62,66,69,74,78),z,T-z,.017,.12,1.6,2200); bass(38,z,3.4,.17); bass(38,z+2.4,3,.10)
    for i,(k,d) in enumerate(((86,0),(90,.13),(93,.26),(98,.42),(93,1.2),(90,1.6),(86,2.0),(90,2.7),(93,3.1),(98,3.6))): cel(k,z+d,.062,3,.25+.5*(i%2))
    fx('swoosh',.15,.55,.3,3,rv=.4,hp=250); fx('click',1.12,.8,rv=.2); fx('cloth',.5,.7,2,3.2,hp=300); fx('cloth',A['l2'],.7,8,3.0,hp=300); fx('swoosh',A['l2']+.2,.4,4.5,2.6,hp=300)
    fx('cloth',A['l3'],.9,14,3.2,hp=300); fx('shimmer',A['l3']+1.55,.33,0,5,.2,1.5,.6); fx('swoosh',A['l3']+1.5,.5,.3,1.8,hp=250); fx('bells',z+.02,.30,0,4.8,.02,1.8,.6,hp=500)
    g=np.random.default_rng(3); L=int(2.0*R); ir=g.normal(size=(L,2))*np.exp(-np.arange(L)/R*3.0)[:,None]; ir=sosfilt(butter(2,[250,5200],'band',fs=R,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0)); w=np.stack([fftconvolve(wet[:,i],ir[:,i])[:n] for i in(0,1)],1)
    x=mus+dry+w*.55; e=np.ones(n); k=int(1.1*R); e[-k:]=np.linspace(1,0,k)**1.3; x*=e[:,None]; x*=.5/np.abs(x).max(); wavfile.write(out,R,(x*32767).astype(np.int16))
W=O[:-4]+'.wav'; sound(W)
p=subprocess.run(['ffmpeg','-i',W,'-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr; I=float(p.split('I:')[-1].split('LUFS')[0]); g=-14-I; print('громкость',I)
K=O[:-4]+'_k'; os.makedirs(K,exist_ok=True); IV,GO=(246,240,230,255),(236,208,160,255); i=0; c=0
for s,n in SH:
    for f in range(0,n,ST):
        u=(c+f)/FPS; im=cv2.imread(f'{D}/{s}_{f:04d}.png'); im=cv2.resize(im,(1080,1920),interpolation=cv2.INTER_LANCZOS4)
        if s=='l3':   # текст только на свободном фоне, над бантом
            v=u-A['l3']; q=ez((A['l4']-.25-u)/.3); m.over(im,m.line('Кому-то',88,3,IV),540,290,ez((v-.15)/.45)*q); m.over(im,m.line('очень повезёт',88,3,IV),540,405,ez((v-.75)/.45)*q)
        if s=='l4':   # фон под логотипом чуть темнее, чтобы огоньки не мешали читать
            v=u-A['l4']; h=np.clip((800-np.arange(1920))/640,0,1); k=h*h*(3-2*h)*.55*ez((v-.3)/1.6); im=(im*(1-k)[:,None,None]).astype(np.uint8)
            m.over(im,m.logo(560),540,330,ez((v-1.0)/.8)); m.over(im,m.line('С Новым годом!',78,3,GO),540,480,ez((v-1.6)/.8))
        m.over(im,m.line('3D-визуализация',26,1,(205,205,205,255)),540,1862,.55); im=(im*(.72+.28*ez(u/.35))*(1-ez((u-(T-.4))/.4))).astype(np.uint8); cv2.imwrite(f'{K}/{i:04d}.jpg',im,[1,96]); i+=1
    c+=n
subprocess.run(['ffmpeg','-y','-v','error','-framerate',str(FPS/ST),'-i',K+'/%04d.jpg','-i',W,'-r','24','-c:v','libx264','-preset','slow','-crf','17','-pix_fmt','yuv420p','-af',f'volume={g}dB,alimiter=limit=.82:level=0','-ar','48000','-c:a','aac','-b:a','256k','-t',str(T),'-movflags','+faststart',O],check=True)
