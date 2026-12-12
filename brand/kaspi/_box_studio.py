# Студийный кадр коробки: чёрный фон, мягкий луч сверху, пятно света на полу, отражение. Без дыма/облаков.
import numpy as np, cv2
from PIL import Image, ImageFilter, ImageDraw
src=cv2.imread('kaspi_main_v3_rebox.png').astype(np.float32)/255
poly=np.array([[1148,1229],[1983,1394],[1983,1812],[1795,1894],[965,1653],[959,1306]],np.float32)
m=np.zeros(src.shape[:2],np.float32); cv2.fillPoly(m,[poly.astype(np.int32)],1.0)
m=cv2.erode(m,np.ones((3,3),np.uint8)); m=cv2.GaussianBlur(m,(0,0),0.9)
x0,y0,x1,y1=950,1220,1990,1900
box=src[y0:y1,x0:x1].copy(); a=m[y0:y1,x0:x1]
# свет сверху: верхняя грань ярче, низ передней грани темнее
H,W=box.shape[:2]; yy=np.linspace(1.55,0.95,H)[:,None,None]; box=np.clip(box*yy,0,1)
# холст 1800x2400
CW,CH=1800,2400; can=np.zeros((CH,CW,3),np.float32)+np.array([0.012,0.012,0.014])
Y,X=np.mgrid[0:CH,0:CW].astype(np.float32)
cx=CW/2
# очень лёгкий конус света (без дыма): узкий градиент от верха к полу
cone_w=(180+ (Y/CH)*520)
cone=np.clip(1-np.abs(X-cx)/cone_w,0,1)**2*np.clip(Y/1500,0,1)*0.085
# пятно света на глянцевом полу
floor_y=1640
pool=np.exp(-(((X-cx)/760)**2+((Y-floor_y-30)/170)**2))*0.42
can+= (cone+pool)[...,None]*np.array([1.0,0.97,0.93])
# коробка
s=1320/W; bw,bh=int(W*s),int(H*s)
boxr=cv2.resize(box,(bw,bh),interpolation=cv2.INTER_AREA); ar=cv2.resize(a,(bw,bh),interpolation=cv2.INTER_AREA)
bx=int(cx-bw/2)+20; by=floor_y-int(0.83*bh)
# тень контакта
sh=np.zeros((CH,CW),np.float32); cv2.ellipse(sh,(int(cx+40),int(floor_y+10)),(int(bw*0.5),40),0,0,360,1,-1)
sh=cv2.GaussianBlur(sh,(0,0),28); can*= (1-0.85*sh)[...,None]
# отражение
ref=boxr[::-1]; arf=ar[::-1]*np.linspace(0.22,0,bh)[:,None]
ry=by+bh-int(0.10*bh)
for img,al,yy0 in [(ref,arf,ry)]:
    h=min(bh,CH-yy0); reg=can[yy0:yy0+h,bx:bx+bw]; reg[:]=reg*(1-al[:h,:,None])+img[:h]*al[:h,:,None]
reg=can[by:by+bh,bx:bx+bw]; reg[:]=reg*(1-ar[...,None])+boxr*ar[...,None]
# лёгкий блик-кромка сверху от луча
noise=np.random.default_rng(3).normal(0,0.004,can.shape)
out=np.clip(can+noise,0,1)
cv2.imwrite('kaspi_box_studio_v4.jpg',(out*255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,95])
print(bx,by,bw,bh)
