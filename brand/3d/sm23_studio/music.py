"""Своя музыка и звуки для роликов, без чужих лицензий. python3 music.py ПЛАН.json OUT.wav
ПЛАН: {"T":сек,"bpm":120,"drop":сек,"cuts":[...],"click":[...],"motor":[[a,b,тон]],"flour":[[a,b]],"ring":[...],"chords":[[корень,...],...],"bar":сек}"""
import numpy as np, sys, json
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
R=48000; J=json.load(open(sys.argv[1])); T=J['T']; n=int(R*T); t=np.arange(n)/R; g=np.random.default_rng(11); B=60/J['bpm']; bar=J.get('bar',B*4); drop=J.get('drop',0); dry=np.zeros((n,2)); wet=np.zeros((n,2)); duck=np.ones(n)
def put(x,a,v=1,p=.5,w=.2):
    i=int(a*R)
    if i<0: x=x[-i:]; i=0
    m=min(len(x),n-i)
    if m<=0: return
    x=x[:m]*v; s=np.stack([x*np.cos(p*np.pi/2),x*np.sin(p*np.pi/2)],1)*1.41; dry[i:i+m]+=s; wet[i:i+m]+=s*w
def bp(x,a,b,o=2): return sosfilt(butter(o,[a,b],'band',fs=R,output='sos'),x)
def lp(x,a,o=2): return sosfilt(butter(o,a,'low',fs=R,output='sos'),x)
def tt(l): return np.arange(int(l*R))/R
def hz(m): return 440*2**((m-69)/12)
def kick(): q=tt(.5); return np.sin(2*np.pi*(46*q+70*(1-np.exp(-q*28))/28))*np.exp(-q*7.5)*np.clip(q/.002,0,1)+bp(g.normal(size=len(q)),1500,6000)*np.exp(-q*220)*.12
def clap(): q=tt(.35); return bp(g.normal(size=len(q)),900,4200)*(np.exp(-q*22)+.6*np.exp(-np.abs(q-.012)*400))*.5
def hat(l=30): q=tt(.15); return sosfilt(butter(2,7500,'high',fs=R,output='sos'),g.normal(size=len(q)))*np.exp(-q*l*1.6)*.35
def pluck(f,l=1.1): q=tt(l); return sum(np.sin(2*np.pi*f*k*q+.3*k)*np.exp(-q*(3.2+k*2.2))/k**1.25 for k in range(1,7))*np.clip(q/.004,0,1)
def bass(f,l): q=tt(l); return np.tanh(1.6*(np.sin(2*np.pi*f*q)+.25*np.sin(4*np.pi*f*q)))*np.clip(q/.01,0,1)*np.clip((l-q)/.06,0,1)*np.exp(-q*.9)
CH=J.get('chords',[[38,57,62,65,69],[34,58,62,65,69],[41,57,60,65,72],[36,55,60,64,67]])   # Dm Bb F C
k=0; a=0.0
if J.get('align') and drop%bar>.01: a=drop%bar-bar   # такты отсчитываются от вступления ритма
while a<T:   # гармония
    c=CH[k%len(CH)]; l=min(bar+.9,T-a+.5); q=tt(l); e=np.clip(q/.7,0,1)**1.3*np.clip((l-q)/.9,0,1)
    for i,m in enumerate(c[1:]):
        for d in (-.004,.003): put(lp(sum(np.sin(2*np.pi*hz(m)*(1+d)*h*q+g.uniform(0,6.28))/h**1.7 for h in range(1,6)),1500 if a>=drop else 700)*e,a,.030,.5+.32*(1 if d>0 else -1)*((i%2)*2-1),.5)
    if a>=drop-1e-6:
        for s in (0,1.5,2.5,3): put(bass(hz(c[0]),B*(.9 if s!=1.5 else .7)),a+s*bar/4,.17,.5,0)
        if J.get('stab'):   # мягкие аккорды «клавиш» в синкопу
            for s,v in ((0,1),(.75,.7),(1.5,.9),(2.5,.8),(3.25,.65)):
                for i,m in enumerate(c[1:]): put(lp(pluck(hz(m),.9),2600),a+s*bar/4,J['stab']*v,.3+.13*i,.45)
        for i,s in enumerate(np.arange(0,4,.5)): put(pluck(hz(c[1+(i*3)%4]+12)),a+s*bar/4,.040*(1.25 if i%4==0 else .85),.25+.5*(i%2),.75)
    else:
        for i,s in enumerate((0,1.5,3)): put(pluck(hz(c[1+i]+12),1.6),a+s*bar/4,.032,.3+.2*i,.9)
    a+=bar; k+=1
dl=J.get('end',T-1.2); b=drop; i=0
while b<dl-1e-6:   # ритм
    if i%4 in ((0,) if J.get('half') else (0,1,2,3)): put(kick(),b,.42,.5,.03); j=int(b*R); m=min(n-j,int(.26*R)); duck[j:j+m]=np.minimum(duck[j:j+m],.45+.55*np.linspace(0,1,m)**.7)
    if i%4==2 if J.get('half') else i%2==1: put(clap(),b,.20,.5,.35)
    put(hat(),b+B/2,.16,.62,.1); 
    if i%2: put(hat(60),b+B*.75,.08,.36,.1)
    b+=B; i+=1
def whoosh(a,l,v): q=tt(l); w=np.sin(np.pi*q/l)**2.2; put(bp(g.normal(size=len(q)),300,3200)*w,a,v,.35,.3); put(bp(g.normal(size=len(q)),500,5200)*w,a+.03,v*.8,.68,.3)
def boom(a,v): q=tt(2.2); put(np.sin(2*np.pi*(38*q+22*(1-np.exp(-q*10))/10))*np.exp(-q*2.4)*np.clip(q/.006,0,1),a,v,.5,.12)
for c in J.get('cuts',[]): whoosh(c-.34,.62,.085); boom(c,.26)
if drop>0: boom(drop,.5); q=tt(1.4); put(bp(g.normal(size=len(q)),800,9000)*(q/1.4)**3,drop-1.4,.10,.5,.4)
for c in J.get('click',[]):
    q=tt(.09); put(np.sin(2*np.pi*2100*q)*np.exp(-q*190)+.8*np.sin(2*np.pi*610*q)*np.exp(-q*75)+bp(g.normal(size=len(q)),2500,9000)*np.exp(-q*320)*.6,c,.34,.55,.18)
for a,b,f in J.get('motor',[]):   # мягкий мотор с разгоном
    q=tt(b-a); up=1-np.exp(-q*1.8); ph=2*np.pi*np.cumsum(f*(.35+.65*up))/R; x=sum(np.sin(ph*k+k)/k**1.3 for k in (1,2,3,5,8))*(.85+.15*np.sin(ph/9)); w=bp(g.normal(size=len(q)),700,2600)*(.6+.4*np.sin(ph/14))*.7; put(lp(x*.5+w*up,2400)*np.clip(q/.25,0,1)*np.clip((b-a-q)/.5,0,1),a,.050,.5,.08)
for a,b in J.get('flour',[]): q=tt(b-a); put(sosfilt(butter(2,5200,'high',fs=R,output='sos'),g.normal(size=len(q)))*(.7+.3*np.sin(q*5.1)*np.sin(q*2.3))*np.clip(q/.5,0,1)*np.clip((b-a-q)/.9,0,1),a,.030,.4,.3)
for i,a in enumerate(J.get('ring',[])):   # звон стали
    f=(1560,1870,2210,1480,1980)[i%5]; q=tt(1.6); put(sum(v*np.sin(2*np.pi*f*m*q)*np.exp(-q*(3+m)) for m,v in ((1,1),(2.76,.45),(5.4,.2)))*np.clip(q/.003,0,1),a,.040,.35+.3*(i%2),.7)
ir=g.normal(size=(int(1.9*R),2))*np.exp(-np.arange(int(1.9*R))/R*3.4)[:,None]; rv=np.stack([fftconvolve(wet[:,c],ir[:,c])[:n] for c in (0,1)],1); rv=sosfilt(butter(2,[180,6500],'band',fs=R,output='sos'),rv,axis=0); rv*=.045
for d,v in ((B*.75,.30),(B*1.5,.16)): s=int(d*R); rv[s:]+=wet[:-s,::-1]*v*.5
hp=sosfilt(butter(2,28,'high',fs=R,output='sos'),dry+rv,axis=0)*(duck*.55+.45)[:,None]; hp*=np.clip((T-t)/1.1,0,1)[:,None]**1.2
o=np.tanh(hp/np.percentile(np.abs(hp),99.7)*.95)*.80; o*=(np.ones(n) if drop<=0 else J.get('pre',.55)+(1-J.get('pre',.55))*np.clip((t-drop+1.3)/1.25,0,1)**2)[:,None]; wavfile.write(sys.argv[2],R,(o*32767).astype(np.int16)); print('ok',T)
