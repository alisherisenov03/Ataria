"""Уменьшает кадр и дорисовывает пустой фон слева/сверху/снизу (без ИИ): место под заголовок."""
import cv2, numpy as np, os
D=os.path.dirname(os.path.abspath(__file__))+'/../'
for n,k,top in (('comfort/43',.84,92),('wave/53',.735,218)):
    im=cv2.imread(D+n.replace('/','/gen/fix/')+'.jpg').astype(np.float32); W,H=1800,2400
    im=cv2.resize(im,(int(W*k),int(H*k)),interpolation=cv2.INTER_AREA); h,w=im.shape[:2]; l,t=W-w,top*2; b=max(0,H-h-t)
    o=cv2.copyMakeBorder(im,t,b,l,0,cv2.BORDER_REPLICATE)[:H]
    s=cv2.GaussianBlur(o,(0,0),30); s+=np.random.default_rng(1).normal(0,1.6,s.shape[:2])[...,None]
    m=np.ones((H,W),np.float32); m[t+30:(t+h-30 if b else H),l+30:]=0; m=cv2.GaussianBlur(m,(0,0),14)[...,None]
    cv2.imwrite(D+n.replace('/','/gen/fix/')+'w.jpg',np.clip(o*(1-m)+s*m,0,255).astype(np.uint8),[1,94])
