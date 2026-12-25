"""Возвращает корпусу исходный тон: python3 grade.py AI.mp4 BLENDER.mp4 МАСКИ OUT_DIR [кадры]. Меняется только яркость и цвет корпуса, детали остаются."""
import cv2,numpy as np,sys,os
from multiprocessing import Pool
cv2.setNumThreads(1)
def rd(p):
    c=cv2.VideoCapture(p); F=[]
    while 1:
        ok,f=c.read()
        if not ok:return F
        F.append(f)
lin=lambda x:(x/255.)**2.2
def one(a):
    i,b,m,s,o=a; h,w=b.shape[:2]; M=cv2.resize(cv2.GaussianBlur(cv2.imread(m,0),(0,0),.7),(w,h),interpolation=cv2.INTER_CUBIC).astype(np.float32)/255; M=np.clip((M-.12)/.76,0,1)
    B,S=lin(b.astype(np.float32)),lin(s.astype(np.float32)); core=(cv2.erode(M,np.ones((9,9)))>.95).astype(np.float32); k=lambda x:cv2.GaussianBlur(x,(0,0),26)
    d=k(core)+1e-4; r=np.stack([(k(S[...,c]*core)/d+4e-4)/(k(B[...,c]*core)/d+4e-4) for c in range(3)],-1); r=np.clip(r,.15,1.15); lum=B.mean(2); hi=np.clip((lum-.20)/.35,0,1)   # надписи и блики не трогаем
    g=1+(r-1)*(M*(1-hi))[...,None]; cv2.imwrite(o,(np.clip(B*g,0,1)**(1/2.2)*255+.5).astype(np.uint8))
if __name__=='__main__':
    A,S,MD,O=sys.argv[1:5]; B=rd(A); S=rd(S); os.makedirs(O,exist_ok=True); n=len(B); ix=[int(x) for x in sys.argv[5].split(',')] if len(sys.argv)>5 else range(n); J=[]
    for i in ix: j=round(i*(len(S)-1)/(n-1)); J.append((i,B[i],f'{MD}/f{j:04d}.png',S[j],f'{O}/f{i:04d}.png'))
    with Pool(4) as p: p.map(one,J)
