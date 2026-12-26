"""Выравнивание рывков: кадры пересчитываются так, чтобы движение шло с ровной скоростью. python3 rovno.py IN.mp4 OUT.mp4"""
import cv2,sys,subprocess,numpy as np
from scipy.ndimage import gaussian_filter1d
c=cv2.VideoCapture(sys.argv[1]); L=[]
while 1:
    k,a=c.read()
    if not k: break
    L.append(a)
D=cv2.DISOpticalFlow_create(1); G=[cv2.cvtColor(a,6) for a in L]; s=[cv2.resize(g,(360,640),interpolation=3) for g in G]
m=np.array([np.abs(D.calc(a,b,None)).mean() for a,b in zip(s,s[1:])])+.02; C=np.r_[0,np.cumsum(m)]; e=gaussian_filter1d(m,5,mode='nearest'); T=np.r_[0,np.cumsum(e)]; T*=C[-1]/T[-1]; ix=np.interp(T,C,np.arange(len(L)))
h,w=G[0].shape; Y,X=np.mgrid[0:h,0:w].astype(np.float32); P=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r','24','-i','-','-c:v','libx264','-crf','12','-pix_fmt','yuv420p',sys.argv[2]],stdin=subprocess.PIPE)
for q in ix:
    i=min(int(q),len(L)-2); t=float(q-i)
    if t<.04: o=L[i]
    elif t>.96: o=L[i+1]
    else:
        f=D.calc(G[i],G[i+1],None); b=D.calc(G[i+1],G[i],None); wp=lambda a,F,k:cv2.remap(a,X-F[...,0]*k,Y-F[...,1]*k,1,borderMode=1); o=cv2.addWeighted(wp(L[i],f,t),1-t,wp(L[i+1],b,1-t),t,0)
    P.stdin.write(o.tobytes())
P.stdin.close(); P.wait(); print('сдвиг кадров макс %.2f'%np.abs(ix-np.arange(len(ix))).max())
