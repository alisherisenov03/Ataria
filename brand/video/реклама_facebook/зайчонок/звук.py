"""Музыка «Зайчонка»: своя мелодия музыкальной шкатулки, без чужих лицензий. python3 звук.py OUT.wav СЕК СЕК_КАПЛИ СЕК_ЛОГО"""
import numpy as np,sys
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
R=48000;T,C,L=map(float,sys.argv[2:5]);n=int(R*T);t=np.arange(n)/R;g=np.random.default_rng(5);o=np.zeros((n,2));w=np.zeros((n,2));hz=lambda m:440*2**((m-69)/12)
f=lambda x,a,b:sosfilt(butter(2,[a,b],'band',fs=R,output='sos'),x)
def put(x,a,v,p=.5,r=.5):
    i=int(a*R);x=x[:max(0,n-i)]*v;s=np.stack([x*np.cos(p*np.pi/2),x*np.sin(p*np.pi/2)],1)*1.41;o[i:i+len(x)]+=s;w[i:i+len(x)]+=s*r
def box(m,l=2.2):
    q=np.arange(int(l*R))/R;h=hz(m);return (np.sin(2*np.pi*h*q)*np.exp(-q*2.6)+.4*np.sin(2*np.pi*h*2.01*q)*np.exp(-q*5)+.18*np.sin(2*np.pi*h*5.4*q)*np.exp(-q*14))*np.clip(q/.002,0,1)
B=.40;bar=3*B;CH=[(48,55,64),(45,52,60),(41,53,57),(43,50,59)]
M=[[(0,76),(1,79),(2,84)],[(0,83),(2,81)],[(0,77),(1,81),(2,84)],[(0,83),(1,79),(2,74)],[(0,76),(1,79),(2,88)],[(0,84),(2,81)],[(0,81),(1,84),(2,86)],[(0,83),(1,86),(2,79)]]
k=0;a=.1
while a<T-1.2:
    c=CH[k%4];q=np.arange(int((bar+.8)*R))/R;e=np.clip(q/.35,0,1)*np.clip((bar+.8-q)/.7,0,1)
    for i,m in enumerate(c):
        for d in(-.003,.003):put(sosfilt(butter(2,900,'low',fs=R,output='sos'),sum(np.sin(2*np.pi*hz(m)*(1+d)*h*q)/h**1.8 for h in range(1,5)))*e,a,.045,.5+d*110,.4)
    put(box(c[0]+12,1.2),a,.10);[put(box(m+12,.9),a+B*(i+1),.05,.35+.3*i) for i,m in enumerate(c[1:])]
    for b,m in M[k%8]:put(box(m),a+b*B+g.uniform(0,.008),.13,.4+.2*g.random())
    a+=bar;k+=1
q=np.arange(int(.35*R))/R;put(np.sin(2*np.pi*(420*q+900*q**2))*np.exp(-q*11)*np.clip(q/.004,0,1),C,.30,.35,.3)     # «чпок» капли
[put(box(m,1.6),C+.06+i*.07,.09,.3+.1*i,.8) for i,m in enumerate((84,88,91,96))]
[put(box(m,3),L+i*.09,.10,.25+.12*i,.9) for i,m in enumerate((72,76,79,84,88))]
q=t;wind=f(g.standard_normal(n),200,650)*(.6+.4*np.sin(2*np.pi*.13*q))*.012;o+=wind[:,None]
ir=g.normal(size=(int(1.7*R),2))*np.exp(-np.arange(int(1.7*R))/R*3.6)[:,None];o+=np.stack([fftconvolve(w[:,c],ir[:,c])[:n] for c in(0,1)],1)*.035
o*=(np.clip(t/.15,0,1)*np.clip((T-t)/1.2,0,1))[:,None];wavfile.write(sys.argv[1],R,(np.tanh(o/np.percentile(np.abs(o),99.8)*.9)*.66*32767).astype(np.int16))
