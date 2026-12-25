"""Ровная скорость камеры: python3 retime.py ВХОД ВЫХОД ЦЕЛЬ_px"""
import cv2,numpy as np,sys,subprocess,os
cv2.setNumThreads(0)
from multiprocessing import Pool
from scipy.ndimage import gaussian_filter1d as gf
def rd(p):
    c=cv2.VideoCapture(p); F=[]
    while 1:
        ok,f=c.read()
        if not ok:return F
        F.append(f)
F=rd(sys.argv[1]); cap=float(sys.argv[3]); G=[cv2.cvtColor(cv2.resize(f,(540,960)),cv2.COLOR_BGR2GRAY) for f in F]
def sp(a,b):
    p=cv2.goodFeaturesToTrack(a[:380],200,.01,8); q,st,_=cv2.calcOpticalFlowPyrLK(a,b,p,None); d=(q-p)[st.ravel()==1].reshape(-1,2); return np.percentile(np.hypot(*d.T),80)*2
v=gf(np.array([sp(a,b) for a,b in zip(G,G[1:])]),3)
r=gf(np.clip(cap/np.maximum(v,.1),.42,1.35),4); T=[0.]
while T[-1]<len(F)-1: T.append(T[-1]+r[min(int(T[-1]),len(r)-1)])
T=[t for t in T if t<=len(F)-1]
def one(a):
    k,t=a; cv2.setNumThreads(1); i=int(t); u=t-i
    if u<.03 or i>=len(F)-1: o=F[min(i,len(F)-1)]
    elif u>.97: o=F[i+1]
    else:
        A,B=F[i],F[i+1]; d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); ga,gb=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in(A,B)]; f=d.calc(ga,gb,None); b=d.calc(gb,ga,None); h,w=ga.shape; X,Y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32)); wa=cv2.remap(A,X-u*f[...,0],Y-u*f[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); wb=cv2.remap(B,X-(1-u)*b[...,0],Y-(1-u)*b[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); o=(wa*(1-u)+wb*u).clip(0,255).astype(np.uint8)
    cv2.imwrite(f'RT/f{k:04d}.png',o)
if __name__=='__main__':
    os.system('rm -rf RT; mkdir RT')
    [one(q) for q in enumerate(T)]
    subprocess.run(['ffmpeg','-y','-v','error','-framerate','24','-i','RT/f%04d.png','-c:v','libx264','-crf','15','-pix_fmt','yuv420p',sys.argv[2]],check=True); H=rd(sys.argv[2]); G=[cv2.cvtColor(cv2.resize(f,(540,960)),cv2.COLOR_BGR2GRAY) for f in H]; w=[sp(a,b) for a,b in zip(G,G[1:])]; print(len(H)/24,'с; скорость:',[round(float(np.mean(w[i:i+8])),1) for i in range(0,len(w),8)])
