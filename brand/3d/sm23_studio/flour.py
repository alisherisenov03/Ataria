"""Мука для плана whisk: частицы из proba.py проецируются камерой кадра и копятся как свет (смаз движения и нерезкость объектива настоящие, шума нет).
python3 flour.py ДИР_КАДРОВ ДИР_ВЫХОДА A B ПОТОКОВ"""
import os; pass
import sys, json, math, numpy as np, cv2
from multiprocessing import Pool
SIM=os.environ.get('SIM','/tmp/flour.npz'); Z=None
def load():
    global Z
    if Z is None: z=np.load(SIM); Z=(z['p'],z['v'],z['r'])
    return Z
def go(a):
    src,dst,f=a
    if os.path.exists(dst): return
    cv2.setNumThreads(1); P,V,R=load(); im=cv2.imread(src); H,W=im.shape[:2]; J=json.load(open(src[:-4]+'.json')); dz=cv2.imread(src[:-4]+'_z.png',cv2.IMREAD_UNCHANGED); dz=(dz[...,0] if dz.ndim==3 else dz)/65535*300; dz=np.where(dz>=299.9,1e6,dz)
    M=np.array(J['M'],np.float32); C=M[:3,3]; Rt=M[:3,:3]; p=P[f]; ok=(p[:,0]<500)&(p[:,2]>.05); p=p[ok]; v=V[f][ok]*.5; r=R[ok]
    fpx=J['lens']/36*H; ap=J['lens']/10/J['F']/2          # радиус зрачка, см
    lay={}; lev=[.55,.9,1.5,2.5,4.2,7,12,20]
    q0=(p-C)@Rt; z0=-q0[:,2]; vis=z0>8; u=W/2+q0[:,0]/z0*fpx; w=H/2-q0[:,1]/z0*fpx
    vis&=(u>-60)&(u<W+60)&(w>-60)&(w<H+60); hh,ww=dz.shape; d=dz[np.clip((w*hh/H).astype(int),0,hh-1),np.clip((u*ww/W).astype(int),0,ww-1)]; vis&=(z0<d-.05)|(d<=0)
    p,v,r,z0=p[vis],v[vis],r[vis],z0[vis]
    coc=np.abs(1/z0-1/J['foc'])*ap*fpx; rp=r/z0*fpx; blur=np.sqrt(coc**2*.45+.55**2+(rp*.5)**2)
    # свет: контровой луч сверху-сзади слева, полутень снаружи
    n=np.array([.62,-.55,-.56]); n/=np.linalg.norm(n); a0=p-np.array([-12,0,20]); dist=np.linalg.norm(a0-(a0@n)[:,None]*n,axis=1); lit=.16+1.0*np.exp(-(dist/11)**2)
    e=(rp**2)*lit*np.clip(np.random.default_rng(1).lognormal(0,.45,len(R))[ok][vis],.3,3)
    k=np.searchsorted(np.array(lev[:-1])*1.29,blur); T=7; S_=1/48   # выдержка 180 градусов
    acc=np.zeros((H,W),np.float32); pad=64
    for i,s in enumerate(lev):
        m=k==i
        if not m.any(): continue
        sc=1 if s<3 else 2 if s<8 else 4; A=np.zeros(((H+2*pad)//sc+2,(W+2*pad)//sc+2),np.float32)
        for j in range(T):
            x=p[m]+v[m]*((j/(T-1)-.5)*S_); q=(x-C)@Rt; zz=-q[:,2]; uu=(W/2+q[:,0]/zz*fpx+pad)/sc; vv=(H/2-q[:,1]/zz*fpx+pad)/sc; x0=np.floor(uu).astype(int); y0=np.floor(vv).astype(int); fx=uu-x0; fy=vv-y0; g=(x0>=0)&(y0>=0)&(x0<A.shape[1]-1)&(y0<A.shape[0]-1); en=e[m]/T
            for ox,oy,wt in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)): np.add.at(A,(y0[g]+oy,x0[g]+ox),(en*wt)[g])
        A=cv2.GaussianBlur(A,(0,0),s/sc)/sc**2
        if sc>1: A=cv2.resize(A,None,fx=sc,fy=sc,interpolation=cv2.INTER_LINEAR)
        acc+=A[pad:pad+H,pad:pad+W]
    acc*=GAIN*(W/1080)**0; haze=cv2.GaussianBlur(acc,(0,0),W/40)*.55; L=np.clip(acc,0,None)+haze
    L=1-np.exp(-L); x=(im.astype(np.float32)/255)**2.2; c=np.array([.56,.78,1.0],np.float32); y=x*(1-.55*L[...,None])+c*L[...,None]*.95
    cv2.imwrite(dst+'.tmp.png',(np.clip(y,0,1)**(1/2.2)*255+np.random.default_rng(f).random((H,W,1),np.float32)).clip(0,255).astype(np.uint8)); os.rename(dst+'.tmp.png',dst)
GAIN=float(os.environ.get('FG','2.2'))
if __name__=='__main__':
    a,b=sys.argv[1:3]; A,B,n=map(int,sys.argv[3:6]); os.makedirs(b,exist_ok=True); J=[(f'{a}/f{f:04d}.png',f'{b}/f{f:04d}.png',f) for f in range(A,B) if os.path.exists(f'{a}/f{f:04d}.png')]
    if n<2: [go(j) for j in J]
    else:
        with Pool(n) as P_: P_.map(go,J,1)
