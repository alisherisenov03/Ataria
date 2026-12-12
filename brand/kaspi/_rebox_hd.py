# Чёткая чёрная коробка: HD-макеты из реальных фото (brand/box/real_v2/art_*_hd.png) + акцент: приглушённый фон и мягкое свечение.
import sys, json, cv2, numpy as np
src,out,Q=sys.argv[1],sys.argv[2],json.loads(sys.argv[3])
D='/home/user/Ataria/brand/box/real_v2/'
art={'panel':cv2.imread(D+'art_panel_hd.png'),'banner':cv2.imread(D+'art_banner_hd.png'),'end':cv2.imread(D+'art_end_hd.png')}
art['panel']=art['panel'][30:-30,8:-8]; art['end']=art['end'][10:-60,10:-10]; art['banner']=art['banner'][6:-6,6:-6]
im=cv2.imread(src).astype(np.float32); H,W=im.shape[:2]
lum=cv2.cvtColor(im.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)
res=im.copy(); boxm=np.zeros((H,W),np.float32)
gain={'banner':1.0,'panel':0.82,'end':0.62}
for name,q in Q.items():
    a=art[name].astype(np.float32); h,w=a.shape[:2]
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),np.float32(q))
    wa=cv2.warpPerspective(a,M,(W,H),flags=cv2.INTER_AREA)
    m=cv2.warpPerspective(np.ones((h,w),np.float32),M,(W,H),flags=cv2.INTER_AREA)
    # мягкий свет сцены по грани (без выдуманной печати): сильно размытая яркость
    L=cv2.GaussianBlur(lum*m,(0,0),80)/(cv2.GaussianBlur(m,(0,0),80)+1e-4); Lm=L[m>0.5].mean()
    shade=np.clip(0.8+0.35*(L/Lm-1),0.6,1.2)*gain[name]
    warm=np.array([0.96,1.0,1.05],np.float32)   # чуть тёплый отсвет от гирлянд (BGR)
    face=np.clip(wa*shade[...,None]*warm,0,255)
    me=cv2.GaussianBlur(cv2.erode(m,np.ones((3,3),np.uint8)),(0,0),0.7)[...,None]
    res=res*(1-me)+face*me; boxm=np.maximum(boxm,m)
# акцент: приглушить фон, мягкое свечение вокруг коробки
bm=cv2.GaussianBlur(cv2.dilate(boxm,np.ones((5,5),np.uint8)),(0,0),2)[...,None]
gray=cv2.cvtColor(res.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)[...,None]
bg=res*0.72+gray*0.28; bg*=0.72
bg=cv2.GaussianBlur(bg,(0,0),1.6)
ys,xs=np.nonzero(boxm>0.5); cx,cy=xs.mean(),ys.mean(); rx=(xs.max()-xs.min())*0.85; ry=(ys.max()-ys.min())*0.95
yy,xx=np.mgrid[0:H,0:W]; d=((xx-cx)/rx)**2+((yy-cy-ry*0.15)/ry)**2
glow=np.exp(-d*1.6)[...,None]*np.array([90,150,235],np.float32)*0.55   # тёплое свечение (BGR)
lift=np.exp(-d*1.2)[...,None]
bgf=bg*(0.72+0.5*lift)/(1+0.0)+glow
out_=bgf*(1-bm)+res*bm
# лёгкий контурный блик по краю коробки
edge=cv2.GaussianBlur(boxm,(0,0),3)-cv2.GaussianBlur(boxm,(0,0),1); edge=np.clip(edge*4,0,1)[...,None]
out_=out_+edge*np.array([120,170,230],np.float32)*0.10
cv2.imwrite(out,np.clip(out_,0,255).astype(np.uint8))
