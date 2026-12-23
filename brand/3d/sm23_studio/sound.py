"""Свой звук без чужих лицензий: тёплый пэд, мягкие вздохи света и низкие удары на склейках. python3 sound.py OUT.wav"""
import numpy as np, sys
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
R=48000; T=16.25; n=int(R*T); t=np.arange(n)/R; g=np.random.default_rng(3); out=np.zeros((n,2))
def env(a,b,fi,fo): return np.clip((t-a)/fi,0,1)**1.5*np.clip((b-t)/fo,0,1)**1.3
def pad(fs,a,b,v):
    for f in fs:
        for d,p in ((-.0025,.25),(0,.5),(.0027,.75)):
            s=sum(np.sin(2*np.pi*f*(1+d)*k*t+g.uniform(0,6.28))/k**2.1 for k in (1,2,3,4))*(1+.15*np.sin(2*np.pi*g.uniform(.08,.2)*t))
            out[:,0]+=s*env(a,b,1.6,2.0)*v*(1-p); out[:,1]+=s*env(a,b,1.6,2.0)*v*p
D2=73.42; pad([D2,D2*1.5,D2*2,D2*3],0,5.6,.10); pad([D2*.8909,D2*1.3348,D2*2,D2*2.9966],3.8,11.2,.10); pad([D2,D2*1.5,D2*2.5198,D2*3],9.4,16.25,.11)
def boom(a,v):
    q=np.maximum(t-a,0); s=np.sin(2*np.pi*(42*q+16*(1-np.exp(-q*9))/9))*np.exp(-q*2.3)*(t>=a)*np.clip(q/.012,0,1); out[:]+=(s*v)[:,None]
def air(a,l,v):
    w=np.sin(np.clip((t-a)/l,0,1)*np.pi)**2
    for c in (0,1): out[:,c]+=sosfilt(butter(2,[250,2200],'band',fs=R,output='sos'),g.normal(size=n))*w*v
for a,v in ((0.05,.35),(2,.5),(5,.55),(10,.8)): boom(a,v)
air(.2,1.8,.05); air(2.1,1.7,.045); air(5.1,4.8,.05); air(10.6,4.2,.035)
q=np.maximum(t-2.95,0); out+=(np.sin(2*np.pi*1900*q)*np.exp(-q*170)*(t>=2.95)*.22+np.sin(2*np.pi*520*q)*np.exp(-q*70)*(t>=2.95)*.2)[:,None]  # щелчок ручки
# тонкий хрустальный призвук в финале
for f,a in ((1174.7,13.6),(1762,13.75),(2349.3,13.9)):
    q=np.maximum(t-a,0); out+=(np.sin(2*np.pi*f*q)*np.exp(-q*1.8)*(t>=a)*np.clip(q/.01,0,1)*.018)[:,None]
for f,a in ((1560,5.6),(1870,6.7),(2210,7.7),(1480,8.6),(1980,9.2)):   # тихий звон стали: насадки проходят в кадре
    q=np.maximum(t-a,0)
    for k,v in ((1,1),(2.76,.45),(5.4,.2)): out+=(np.sin(2*np.pi*f*k*q)*np.exp(-q*(3.5+k))*(t>=a)*np.clip(q/.004,0,1)*.022*v)[:,None]
m=np.zeros_like(out)
for d,k in ((.11,.3),(.23,.22),(.37,.16),(.61,.1)): s=int(d*R); m[s:]+=out[:-s,::-1]*k
out=(out+m)*np.clip((T-t)/1.6,0,1)[:,None]; out=np.tanh(out/np.abs(out).max()*1.3)*.8
wavfile.write(sys.argv[1],R,(out*32767).astype(np.int16))
