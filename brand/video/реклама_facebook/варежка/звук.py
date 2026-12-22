"""Звук «Варежки» 10 с, синтез: ветер → шорох варежки по стеклу (по скорости руки) → тёплый аккорд и колокольчики."""
import numpy as np,sys
from scipy.signal import butter,sosfilt
from scipy.interpolate import PchipInterpolator
from scipy.io import wavfile
sr=48000;n=10*sr;t=np.arange(n)/sr;r=np.random.default_rng(2)
bp=lambda x,a,b:sosfilt(butter(2,[a,b],'band',fs=sr,output='sos'),x)
lp=lambda x,b:sosfilt(butter(2,b,'low',fs=sr,output='sos'),x)
nz=lambda:r.standard_normal(n)
K=[(.45,900,1500),(.95,300,900),(1.15,215,790),(1.45,300,560),(1.8,560,455),(2.15,860,520),(2.4,915,690),(2.75,600,690),(3.1,235,860),(3.3,215,1000),(3.65,520,930),(4.0,890,850),(4.2,920,1010),(4.5,620,1080),(4.85,270,1190),(5.05,300,1330),(5.3,470,1330),(5.65,760,1190)]
k=np.array(K);p=PchipInterpolator(k[:,0],k[:,1:]);g=np.linspace(.45,5.64,600);v=np.hypot(*np.gradient(p(g),g,axis=0).T);v=np.interp(t,g,v)*((t>.95)&(t<5.62));v=lp(v,9)/1300;v=np.clip(v,0,1.4)
op=np.clip((t-1)/5,0,1)   # стекло открывается — ветер глохнет, тепло растёт
out=[]
for ch in range(2):
    wind=bp(nz(),180,700)*(.6+.4*np.sin(2*np.pi*.17*t+ch))*(1-.65*op)*.35
    rub=(bp(nz(),700,3200)*.55+bp(nz(),3500,9000)*.22*(.6+.4*np.sign(np.sin(2*np.pi*31*t))))*v**1.3
    ice=np.zeros(n)
    for _ in range(170):
        a=r.uniform(1.0,5.7);i=int(a*sr);m=int(.05*sr);q=np.arange(m)/sr;ice[i:i+m]+=np.sin(2*np.pi*r.uniform(3500,8500)*q)*np.exp(-q*140)*r.uniform(.02,.09)*min(1,v[i]+.2)
    pad=np.zeros(n)
    for f,a in ((130.8,.5),(196,.4),(261.6,.35),(329.6,.3),(392,.2),(493.9,.12)):
        for d in (-.4,.5):pad+=a*np.sin(2*np.pi*(f+d*(1+ch*.3))*t+r.uniform(0,6))
    pad=lp(pad,1400)*.085*op**1.6
    bell=np.zeros(n)
    for a,f in ((2.0,1046.5),(3.0,1318.5),(4.1,1568),(5.0,1975.5),(6.2,1046.5),(6.5,1318.5),(6.8,1568),(7.1,2093),(8.4,1568)):
        i=int((a+ch*.012)*sr);q=t[:n-i];bell[i:]+=(np.sin(2*np.pi*f*q)+.35*np.sin(2*np.pi*f*2.76*q)*np.exp(-q*5))*np.exp(-q*2.2)*np.minimum(q*400,1)*.075
    x=wind+rub*.55+ice+pad+bell
    out.append(x*np.clip(t/.4,0,1)*np.clip((10-t)/1.1,0,1))
o=np.array(out).T;wavfile.write(sys.argv[1],sr,(o/np.abs(o).max()*.8*32767).astype(np.int16))
