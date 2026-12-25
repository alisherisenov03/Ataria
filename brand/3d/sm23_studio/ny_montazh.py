"""Сборка «Последние 10 секунд»: python3 ny_montazh.py КАДРЫ ВЫХОД.mp4 [ГРУБО=1]. Звук свой, синтез."""
import sys,os,subprocess,numpy as np,cv2
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D); import montazh as m
LEN={'s0':24,'s1':36,'s2':18,'s3':36,'s4':18,'s5':36,'s6':18,'s7':42,'s8':36}; T0={}; n=0
for k,v in LEN.items(): T0[k]=n/12; n+=v
T=n/12; R=48000
def sound(out):
    N=int(R*T); d=np.zeros((N,2)); w=np.zeros((N,2)); g=np.random.default_rng(3); q=lambda l:np.arange(int(l*R))/R
    def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=R,output='sos'),x)
    def put(x,a,v,p=.5,r=.3):
        i=int(a*R); k=min(len(x),N-i)
        if k<=0:return
        s=x[:k,None]*v*np.array([np.cos(p*np.pi/2),np.sin(p*np.pi/2)])*1.41; d[i:i+k]+=s; w[i:i+k]+=s*r
    hz=lambda k:440*2**((k-69)/12)
    def tick(a,hi): t=q(.12); put(np.sin(2*np.pi*(2300 if hi else 1700)*t)*np.exp(-t*130)+bp(g.normal(size=len(t)),2500,7000)*np.exp(-t*260)*.5,a,.16,.5,.5)
    def bell(k,a,v,l=3.5,p=.5): t=q(l); put(sum(c*np.sin(2*np.pi*hz(k)*h*t)*np.exp(-t*(1.1+h*.55)) for h,c in ((1,1),(2.0,.55),(3.01,.28),(4.17,.2),(5.43,.12))),a,v,p,.8)
    def pad(ks,a,l,v):
        t=q(l); e=np.clip(t/.8,0,1)*np.clip((l-t)/.9,0,1)
        for i,k in enumerate(ks):
            for de in (-.003,.003): put(sosfilt(butter(2,1300,'low',fs=R,output='sos'),sum(np.sin(2*np.pi*hz(k)*(1+de)*h*t+i)/h**1.7 for h in range(1,6)))*e,a,v,.5+de*90,.5)
    def boom(a,v): t=q(1.8); put(np.sin(2*np.pi*(36*t+3*(1-np.exp(-t*9))))*np.exp(-t*2.6),a,v,.5,.15)
    z=T0['s6']+9/12   # 00:00
    for i in range(int(z)+1):
        if i<z-.3: tick(i,i%2==0); tick(i+.5,False) if i>=9 else None
    tick(z,True)
    for a,l,c in ((0,5.2,(38,50,57,62,65)),(5,4.7,(34,50,58,62,65)),(9.5,5.1,(43,50,58,62,67))): pad(c,a,l,.022)
    for i,a in enumerate(np.arange(2,z-.4,.5)): bell((74,69,65,69,77,74,69,65)[i%8],a,.014+.0009*i,1.6,.3+.4*(i%2))
    a=T0['s2']; t=q(1.5); ph=2*np.pi*np.cumsum(118*(.6+.4*(1-np.exp(-t*4))))/R; put((sum(np.sin(ph*k)/k**1.3 for k in (1,2,3,5))*.5+bp(g.normal(size=len(t)),700,2600)*.5)*np.clip(t/.12,0,1)*np.clip((1.5-t)/.2,0,1),a,.055,.5,.1)
    a=T0['s1']+.8; t=q(1.9); put(bp(g.normal(size=len(t)),350,1400)*(.6+.4*np.sin(t*31)*np.sin(t*13))*np.clip(t/.3,0,1)*np.clip((1.9-t)/.4,0,1),a,.045,.4,.2)
    a=T0['s3']+.1; t=q(.7); put(bp(g.normal(size=len(t)),1800,8000)*np.exp(-t*6)*np.clip(t/.02,0,1),a,.10,.4,.3)
    for c in ('s1','s2','s3','s4','s5','s6'): boom(T0[c],.16)
    b=T0['s7']; boom(b,.5)
    for i in range(3): bell(50+12*(i%2),b+i*1.75,.11,4)
    for i,k in enumerate((93,98,90,95)): bell(k,b+11/12+i*.035,.05,1.3,.3+.13*i)
    t=q(3.4); put(sosfilt(butter(2,5000,'high',fs=R,output='sos'),g.normal(size=len(t)))*(g.random(len(t))>.9)*np.clip(t/.2,0,1)*np.clip((3.4-t)/.5,0,1),b,.05,.2,.3)
    for f in (0,8,16,24,32): boom(b+f/12+.15,.22); x=q(.6); put(bp(g.normal(size=len(x)),900,5000)*np.exp(-x*7),b+f/12+.35,.03,.7,.7)
    for a0,l,c in ((b,3.6,(43,59,62,67,71)),(b+3.4,T-b-3.3,(38,57,62,66,69))): pad(c,a0,l,.032)
    for i,k in enumerate((67,71,74,79,78,74,71,74,69,74,78,81,86)): bell(k,b+.25+i*.42,.034,2.2,.3+.4*(i%2))
    ir=g.normal(size=(int(2.2*R),2))*np.exp(-np.arange(int(2.2*R))/R*2.8)[:,None]; o=d+np.stack([fftconvolve(w[:,c],ir[:,c])[:N] for c in (0,1)],1)*.022; o*=np.clip((T-np.arange(N)/R)/1.0,0,1)[:,None]; o=np.tanh(o/np.percentile(np.abs(o),99.8)*.95)*.7; wavfile.write(out,R,(o*32767).astype(np.int16))
def main():
    L,out=sys.argv[1:3]; tmp=out[:-4]+'_f'; os.makedirs(tmp,exist_ok=True); sound(out[:-4]+'.wav'); i=0; ez=m.ez
    for s,k in LEN.items():
        for f in range(k):
            im=cv2.resize(cv2.imread(f'{L}/{s}/f{f:04d}.png'),(1080,1920),interpolation=cv2.INTER_CUBIC); t=f/12
            if s=='s1': a=ez((t-.15)/.35)*ez((2.85-t)/.3); m.over(im,m.line('До Нового года',74,3,(246,240,230,255)),690,1490,a); m.over(im,m.line('10 секунд',74,3,(236,208,160,255)),690,1590,a)
            if s=='s8': g=m.logo(470); m.over(im,g,540,250,ez((t-.5)/.7)); m.over(im,m.line('С Новым годом!',62,3,(236,208,160,255)),540,360,ez((t-.9)/.7)); im=(im*(1 if t<2.7 else 1-ez((t-2.7)/.32))).astype(np.uint8)
            c=m.line('черновик Blender',26,1,(200,200,200,255)); m.over(im,c,900,1860,.6); cv2.imwrite(f'{tmp}/{i:04d}.png',im); i+=1
    subprocess.run(['ffmpeg','-y','-v','error','-framerate','12','-i',tmp+'/%04d.png','-i',out[:-4]+'.wav','-r','24','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-af','loudnorm=I=-15:TP=-2','-ar','48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out],check=True); print(out,T)
if __name__=='__main__': main()
