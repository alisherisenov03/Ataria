"""Бирки, где знак съехал, обрезан или с ошибкой: старая надпись закрыта тканью бирки, настоящий логотип ровно по центру. 0 кредитов.
Исходники других серий не меняются, результат в gen/fix/."""
import cv2, numpy as np, os
D=os.path.dirname(os.path.abspath(__file__))+'/../'; rng=np.random.default_rng(4)
L=cv2.imread(D+'../../ataria_logo_reference.jpg',0); y,x=np.where(L>128); L=L[y.min():y.max()+1,x.min():x.max()+1]
# исходник, результат, точка отсчёта, масштаб координат, углы (верх-лево, верх-право, низ-право, низ-лево), затемнение серой бирки
T=[('wave/gen/fix/51.jpg','wave/gen/fix/51t.jpg',(657,1633),3.3708,[(186,150),(535,276),(440,422),(72,285)],1),
('wave/gen/04b.png','wave/gen/fix/04t.jpg',(777,1710),3.3708,[(33,237),(535,186),(563,347),(45,390)],1),
('wave/gen/05b.png','wave/gen/fix/05t.jpg',(1045,1617),3.3708,[(108,328),(446,199),(525,288),(175,405)],1),
('../pillow1_silk/gen/silk_24_side_sleep_low_v2_labels.png','silk/gen/fix/24t.jpg',(1175,1651),3.4884,[(33,245),(588,245),(588,357),(33,357)],1),
('../pillow1_silk/gen/silk_16_hug_fresh_final.png','silk/gen/fix/16t.jpg',(822,1210),5.0847,[(93,241),(426,241),(426,369),(93,369)],1),
('comfort/gen/48.jpg','comfort/gen/fix/48.jpg',(313,1671),3.3708,[(283,143),(455,318),(375,396),(194,207)],.42)]
for src,dst,(ox,oy),z,q,dk in T:
    im=cv2.imread(D+src).astype(np.float32); q=(np.float32(q)/z+[ox,oy]).astype(np.float32); c=q.mean(0)
    x0,y0=np.int32(q.min(0))-14; x1,y1=np.int32(q.max(0))+14; r=im[y0:y1,x0:x1]; h,w=r.shape[:2]; p=q-[x0,y0]; pc=c-[x0,y0]
    def poly(k):
        m=np.zeros((h*8,w*8),np.uint8); cv2.fillPoly(m,[np.int32(((p-pc)*k+pc)*8)],255); return cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    m=poly(.93 if dk<1 else .985); g=r.mean(2); base=np.percentile(g[m>.9],30); ok=((m>.9)&(g<base+9)).astype(np.float32)
    f=cv2.GaussianBlur(r*ok[...,None],(0,0),7)/np.maximum(cv2.GaussianBlur(ok,(0,0),7),1e-3)[...,None]; f+=cv2.GaussianBlur(rng.normal(0,1,(h,w)).astype(np.float32),(0,0),.7)[...,None]*3
    a=cv2.GaussianBlur(m,(0,0),.7)[...,None]; r=r*(1-a)+f*a
    if dk<1:
        t=((cv2.GaussianBlur(r,(0,0),1)[...,2]-cv2.GaussianBlur(r,(0,0),1)[...,0]<10)&(r.mean(2)<135)).astype(np.uint8); t=cv2.morphologyEx(t,cv2.MORPH_OPEN,np.ones((3,3)))
        t=np.maximum(poly(1.06)*(r.mean(2)<140),t*poly(1.25)); t=cv2.GaussianBlur(t.astype(np.float32),(0,0),.7)[...,None]; r=r*(1-t*(1-dk))
    W=(np.linalg.norm(q[1]-q[0])+np.linalg.norm(q[2]-q[3]))/2; H=(np.linalg.norm(q[3]-q[0])+np.linalg.norm(q[2]-q[1]))/2
    K=24; W,H=int(W*K),int(H*K); lh=int(H*(.70 if dk<1 else .78)); lw=int(lh*L.shape[1]/L.shape[0]); F=np.zeros((H,W),np.uint8); yy,xx=(H-lh)//2,(W-lw)//2; F[yy:yy+lh,xx:xx+lw]=cv2.resize(L,(lw,lh),interpolation=cv2.INTER_AREA)
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[W,0],[W,H],[0,H]]),(p*12).astype(np.float32))
    i=cv2.resize(cv2.warpPerspective(F,M,(w*12,h*12),flags=cv2.INTER_AREA),(w,h),interpolation=cv2.INTER_AREA)/255.; i=np.clip(i*1.3,0,1)[...,None]
    im[y0:y1,x0:x1]=r*(1-i)+np.array([205,208,212])*i
    os.makedirs(os.path.dirname(D+dst),exist_ok=True); cv2.imwrite(D+dst,np.clip(im,0,255).astype(np.uint8),[1,95])
