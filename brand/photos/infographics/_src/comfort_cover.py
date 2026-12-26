"""comfort/gen/49.jpg -> fix/49.jpg: убран софтбокс в углу и лишний верхний бегунок, ткань без желтизны, сверху поле под заголовок. 0 кредитов."""
import cv2, numpy as np, os
D=os.path.dirname(os.path.abspath(__file__))+'/../'; rng=np.random.default_rng(2)
im=cv2.imread(D+'comfort/gen/49.jpg').astype(np.float32); H,W=im.shape[:2]
# софтбокс: фон продолжен из тёмного места справа от него
z=np.zeros((H,W),np.uint8); cv2.fillPoly(z,[np.int32([(0,0),(470,0),(300,520),(270,560),(0,622)])],1); m=cv2.GaussianBlur(z.astype(np.float32),(0,0),14)[...,None]
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); c=im[60:400,520:640].mean((0,1)); d=im[600:640,10:120].mean((0,1)); t=np.clip(yy/620,0,1)[...,None]
im=im*(1-m)+(c*(1-t)+d*t+rng.normal(0,1.6,(H,W,1)))*m
# верхний бегунок
s=np.zeros((H,W),np.uint8); cv2.fillPoly(s,[np.int32([(738,664),(772,664),(778,728),(742,732)])],1); a=cv2.inpaint(np.clip(im,0,255).astype(np.uint8),s,5,cv2.INPAINT_TELEA).astype(np.float32); im=a+rng.normal(0,1.2,(H,W,1))*s[...,None]
# белая ткань: убрать жёлтые пятна, кожу не трогать
g=cv2.GaussianBlur(im,(0,0),7); mx,mn=g.max(2),g.min(2); sat=(mx-mn)/np.maximum(mx,1)
w=cv2.GaussianBlur((np.clip((mx-120)/45,0,1)*np.clip((.34-sat)/.08,0,1)),(0,0),4)[...,None]; w*=(xx[...,None]>205)|(yy[...,None]>1000)
zz=np.zeros((H,W),np.uint8); cv2.fillPoly(zz,[np.int32([(222,800),(540,800),(545,1010),(470,1110),(222,1170)])],1); q=im[...,2]-im[...,0]; hz=np.zeros((H,W),np.uint8)
for h_ in ([(0,388),(175,393),(318,340),(345,345),(425,410),(442,478),(442,502),(412,503),(405,528),(372,536),(345,522),(332,484),(180,488),(0,516)],[(0,755),(150,757),(300,680),(330,680),(462,700),(492,722),(520,742),(520,768),(512,792),(478,828),(445,832),(340,838),(260,866),(160,873),(0,905)]): cv2.fillPoly(hz,[np.int32(np.float32(h_)*1.629)],1)
hand=hz; w*=1-cv2.GaussianBlur(hz.astype(np.float32),(0,0),2)[...,None]
w=np.maximum(w,cv2.GaussianBlur((zz*(1-hand)).astype(np.float32),(0,0),5)[...,None])
Y=im.mean(2,keepdims=True); im=im*(1-.85*w)+Y*np.array([.965,1.,1.03],np.float32)*.85*w
# поле сверху
T=110; o=np.vstack([np.repeat(cv2.GaussianBlur(im[:1],(0,0),sigmaX=20,sigmaY=1),T,0)+rng.normal(0,1.6,(T,W,1)),im])[:H]
cv2.imwrite(D+'comfort/gen/fix/49.jpg',np.clip(o,0,255).astype(np.uint8),[1,95])
