# Заменяет выдуманную нейросетью печать на коробке настоящими макетами граней (с сохранением света генерации)
import sys, json, cv2, numpy as np
from PIL import Image
B='/home/user/Ataria/brand/box/'
src,out,quads=sys.argv[1],sys.argv[2],json.loads(sys.argv[3])
im=cv2.imread(src).astype(np.float32)/255; H,W=im.shape[:2]
ld=lambda p: cv2.imread(p).astype(np.float32)/255
art={'banner':ld(B+'box_face_banner.jpg'),'panel':cv2.rotate(ld(B+'box_side_panel.jpg'),cv2.ROTATE_90_CLOCKWISE),'end':ld(B+'box_end_logo.jpg')}
res=im.copy()
for name,(q,factor) in quads.items():
    a=art[name]; h,w=a.shape[:2]
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),np.float32(q))
    wa=cv2.warpPerspective(a,M,(W,H),flags=cv2.INTER_AREA if w>400 else cv2.INTER_CUBIC)
    m=cv2.warpPerspective(np.ones((h,w),np.float32),M,(W,H))
    m=cv2.erode(m,np.ones((3,3),np.uint8)); m=cv2.GaussianBlur(m,(0,0),0.8)
    # свет генерации: сильно размытая яркость грани (без выдуманной печати)
    lum=cv2.cvtColor((im*255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    big=cv2.GaussianBlur(lum*m,(0,0),60)/(cv2.GaussianBlur(m,(0,0),60)+1e-4)
    g=cv2.GaussianBlur(im*m[...,None],(0,0),25)/(cv2.GaussianBlur(m,(0,0),25)[...,None]+1e-4)   # цвет картона
    g=np.minimum(g, np.percentile(im[m>0.5],35,axis=0)[None,None,:]*1.15)   # без пятен выдуманной печати
    shade=np.ones_like(big)*np.linspace(1.05,0.85,W)[None,:]   # ровный свет слева направо
    a2=np.clip(wa*factor*shade[...,None],0,1)
    if name in ('panel','end'):
        grad=np.linspace(0.85,1.08,W)[None,:,None]; a2=np.clip(a2*np.array([1.04,1.0,0.96])*grad,0,1)
    face=1-(1-a2)*(1-g)                                   # screen: печать светится на матовом чёрном
    noise=np.random.default_rng(1).normal(0,0.006,face.shape).astype(np.float32)
    res=res*(1-m[...,None])+(face+noise)*m[...,None]
cv2.imwrite(out,np.clip(res*255,0,255).astype(np.uint8))
