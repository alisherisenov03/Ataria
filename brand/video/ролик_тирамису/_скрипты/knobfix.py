import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
c=cv2.VideoCapture('genA2.mp4');F=[]
while True:
    ok,f=c.read()
    if not ok: break
    F.append(f)
N=len(F); L=N-1
cx,cy,R=622,846,58
# layer in last-frame coords: inpaint mask for gibberish + numbers overlay
er=np.zeros((1280,720),np.uint8)
cv2.ellipse(er,(cx,cy),(R+22,R+22),0,-80,10,255,16)   # arc of fake text (top-right)
cv2.rectangle(er,(604,768),(668,792),255,-1)
FONT='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/Manrope-Bold.ttf'
lay=Image.new('RGBA',(720,1280),(0,0,0,0)); d=ImageDraw.Draw(lay); fnt=ImageFont.truetype(FONT,11)
import math
for lab,ang in [('P',-45),('0',0),('1',38),('2',76),('3',112),('4',146),('5',182),('6',218)]:
    a=math.radians(ang); r=R+14
    x=cx+r*math.sin(a); y=cy-r*math.cos(a)
    d.ellipse((x-7,y-7,x+7,y+7),outline=(205,208,212,230),width=1)
    w=d.textlength(lab,font=fnt); d.text((x-w/2,y-7.5),lab,font=fnt,fill=(215,218,222,240))
lay=np.array(lay).astype(np.float32)
sift=cv2.SIFT_create(3000); bf=cv2.BFMatcher()
Hs={L:np.eye(3)}
box=np.float32([[cx-160,cy-200],[cx+100,cy-200],[cx+100,cy+130],[cx-160,cy+130]]).reshape(-1,1,2)
for i in range(L,0,-1):
    q=cv2.perspectiveTransform(box,Hs[i]).reshape(4,2)
    m=np.zeros((1280,720),np.uint8); cv2.fillPoly(m,[q.astype(np.int32)],255)
    kc=cv2.perspectiveTransform(np.float32([[[cx,cy]]]),Hs[i])[0,0]
    cv2.circle(m,(int(kc[0]),int(kc[1])),int(R*1.1),0,-1)
    ga=cv2.cvtColor(F[i],cv2.COLOR_BGR2GRAY); gb=cv2.cvtColor(F[i-1],cv2.COLOR_BGR2GRAY)
    ka,da=sift.detectAndCompute(ga,m); kb,db=sift.detectAndCompute(gb,None)
    if da is None or len(ka)<12: break
    mm=bf.knnMatch(da,db,k=2); gd=[a for a,b in mm if a.distance<0.75*b.distance]
    if len(gd)<12: break
    pa=np.float32([ka[a.queryIdx].pt for a in gd]); pb=np.float32([kb[a.trainIdx].pt for a in gd])
    h,inl=cv2.findHomography(pa,pb,cv2.RANSAC,2.0)
    if h is None or inl.sum()<10: break
    Hs[i-1]=h@Hs[i]
    if q[:,0].min()>700: break
print('tracked',len(Hs),'first',min(Hs))
# smooth H by corner trajectories
pts=np.float32([[cx-100,cy-100],[cx+100,cy-100],[cx+100,cy+100],[cx-100,cy+100]]).reshape(-1,1,2)
idx=sorted(Hs); C=np.array([cv2.perspectiveTransform(pts,Hs[i]).reshape(8) for i in idx])
from numpy.polynomial import polynomial as P
t=np.array(idx,float); Cs=np.zeros_like(C)
for j in range(8):
    k=np.ones(5)/5; y=np.pad(C[:,j],2,mode='edge'); Cs[:,j]=np.convolve(y,k,'valid')
out=[f.copy() for f in F]
for n,i in enumerate(idx):
    H=cv2.getPerspectiveTransform(pts.reshape(4,2),Cs[n].reshape(4,2).astype(np.float32))
    e=cv2.warpPerspective(er,H,(720,1280)); f=cv2.inpaint(F[i],e,5,cv2.INPAINT_TELEA).astype(np.float32)
    w=cv2.warpPerspective(lay,H,(720,1280),flags=cv2.INTER_CUBIC); a=w[...,3:4]/255
    f=f*(1-a)+w[...,:3][...,::-1]*a
    out[i]=np.clip(f,0,255).astype(np.uint8)
W=cv2.VideoWriter('genA2k.mp4',cv2.VideoWriter_fourcc(*'mp4v'),30,(720,1280))
for f in out: W.write(f)
W.release()
cv2.imwrite('knobchk.jpg',np.hstack([cv2.resize(out[i][700:960,500:720],(220,260)) for i in [40,60,80,100,119]]))
