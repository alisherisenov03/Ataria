"""Свой звук без чужих лицензий: тёплый пэд, мягкие вздохи света и низкие удары на склейках. python3 sound.py OUT.wav"""
import numpy as np, sys
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
R=48000; T=12.0; n=int(R*T); t=np.arange(n)/R; g=np.random.default_rng(3); out=np.zeros((n,2))
def env(a,b,fi,fo): return np.clip((t-a)/fi,0,1)**1.5*np.clip((b-t)/fo,0,1)**1.3
def pad(fs,a,b,v):
    for f in fs:
        for d,p in ((-.0025,.25),(0,.5),(.0027,.75)):
            s=sum(np.sin(2*np.pi*f*(1+d)*k*t+g.uniform(0,6.28))/k**2.1 for k in (1,2,3,4))*(1+.15*np.sin(2*np.pi*g.uniform(.08,.2)*t))
            out[:,0]+=s*env(a,b,1.6,2.0)*v*(1-p); out[:,1]+=s*env(a,b,1.6,2.0)*v*p
D2=73.42; pad([D2,D2*1.5,D2*2,D2*3],0,5.6,.10); pad([D2*.8909,D2*1.3348,D2*2,D2*2.9966],3.6,9.2,.10); pad([D2,D2*1.5,D2*2.5198,D2*3],7.2,12,.11)
def boom(a,v):
    q=np.maximum(t-a,0); s=np.sin(2*np.pi*(42*q+16*(1-np.exp(-q*9))/9))*np.exp(-q*2.3)*(t>=a)*np.clip(q/.012,0,1); out[:]+=(s*v)[:,None]
def air(a,l,v):
    w=np.sin(np.clip((t-a)/l,0,1)*np.pi)**2
    for c in (0,1): out[:,c]+=sosfilt(butter(2,[250,2200],'band',fs=R,output='sos'),g.normal(size=n))*w*v
for a,v in ((0.05,.35),(2,.5),(4.5,.75)): boom(a,v)
air(.2,1.8,.05); air(2.1,1.7,.045); air(5.8,4.5,.035)
q=np.maximum(t-2.95,0); out+=(np.sin(2*np.pi*1900*q)*np.exp(-q*170)*(t>=2.95)*.22+np.sin(2*np.pi*520*q)*np.exp(-q*70)*(t>=2.95)*.2)[:,None]  # щелчок ручки
# тонкий хрустальный призвук в финале
for f,a in ((1174.7,9.3),(1762,9.45),(2349.3,9.6)):
    q=np.maximum(t-a,0); out+=(np.sin(2*np.pi*f*q)*np.exp(-q*1.8)*(t>=a)*np.clip(q/.01,0,1)*.018)[:,None]
m=np.zeros_like(out)
for d,k in ((.11,.3),(.23,.22),(.37,.16),(.61,.1)): s=int(d*R); m[s:]+=out[:-s,::-1]*k
out=(out+m)*np.clip((T-t)/1.6,0,1)[:,None]; out=np.tanh(out/np.abs(out).max()*1.3)*.8
wavfile.write(sys.argv[1],R,(out*32767).astype(np.int16))
