"""Плитки «наволочка» на главных фото: блестящая ткань с эталона. 0 кредитов.
«Комфорт»: та же ткань, цвет по реальному фото мокко-наволочки real/09_pillowcase_crop.jpg."""
import cv2, numpy as np, os
D=os.path.dirname(os.path.abspath(__file__))+'/../'
e=cv2.imread(D+'../../ETALON/silk_butterfly_ETALON.png')
lab=lambda x:cv2.cvtColor(x.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
cv2.imwrite(D+'silk/gen/fix/etalon_tile.jpg',e[810:1792,540:1440],[1,95])
c=e[850:1816,640:1440]; o=lab(c); r=cv2.imread(D+'../pillow3_comfort_40x60/real/09_pillowcase_crop.jpg'); h,w=r.shape[:2]; r=lab(r[int(h*.3):int(h*.8),int(w*.3):int(w*.75)])
p=[2,25,50,75,99.5]; L=np.interp(o[...,0],[0,*np.percentile(o[:690,:,0],p),100],[0,24,36,45,57,84,94])
k=np.clip((o[...,0]-88)/8,0,1)*(np.abs(o[...,1])<5)   # белая пуговица остаётся белой
b=np.zeros(k.shape); cv2.ellipse(b,(329,250),(27,15),0,0,360,1,-1); k=k*b
k=cv2.GaussianBlur(k.astype(np.float32),(0,0),1); f=np.clip(1-(L-45)/90,.45,1)
o=np.dstack([L*(1-k)+o[...,0]*k]+[np.median(r[...,i])*1.25*f*(1-k)+o[...,i]*k for i in(1,2)]).astype(np.float32)
cv2.imwrite(D+'comfort/gen/fix/mocha_tile.jpg',np.clip(cv2.cvtColor(o,cv2.COLOR_LAB2BGR)*255,0,255).astype(np.uint8),[1,95])
