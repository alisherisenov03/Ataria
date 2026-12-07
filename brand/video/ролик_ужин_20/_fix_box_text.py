import cv2,numpy as np,glob,sys
from PIL import Image,ImageDraw,ImageFont
D='/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/uzhin_mont/'
FONT='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/Manrope-ExtraBold.ttf'
files=sorted(glob.glob(D+'fr2/*.png')); ref=cv2.imread(files[-1]); H0,W0=ref.shape[:2]
g=cv2.cvtColor(ref,cv2.COLOR_BGR2GRAY)
x0,y0,x1,y1=520,1280,1000,1520
_,th=cv2.threshold(g[y0:y1,x0:x1],90,255,cv2.THRESH_BINARY_INV)
n,lab,st,cen=cv2.connectedComponentsWithStats(th)
keep=[i for i in range(1,n) if 8<st[i,3]<40 and st[i,4]>15 and st[i,0]<372 and st[i,1]>40]
old=np.zeros_like(g)
for i in keep: old[y0:y1,x0:x1][lab==i]=255
lg=(g<70); lg[:1100]=0; lg[1450:]=0
ink=np.percentile(ref[lg].reshape(-1,3),15,axis=0); ink=ink*0.45+ink.mean()*0.55
pts=np.array([[cen[i][0]+x0,cen[i][1]+y0] for i in keep])
vx,vy,cx,cy=cv2.fitLine(pts.astype(np.float32),cv2.DIST_L2,0,0.01,0.01).ravel()
ang=np.degrees(np.arctan2(vy,vx)); 
xs=[st[i,0]+x0 for i in keep]+[st[i,0]+st[i,2]+x0 for i in keep]
L=max(xs)-min(xs); L/=abs(np.cos(np.radians(ang)))
hgt=np.median([st[i,3] for i in keep])
print('ang',ang,'len',L,'h',hgt,'ink',ink)
ux,uy=np.cos(np.radians(ang)),np.sin(np.radians(ang)); px,py=-uy,ux
if py<0: px,py=-px,-py
cxm0,cym0=pts[:,0].mean(),pts[:,1].mean()
half=L/2+60; th2=hgt*1.45
poly=np.array([[cxm0-ux*half-px*th2,cym0-uy*half-py*th2],[cxm0+ux*half-px*th2,cym0+uy*half-py*th2],[cxm0+ux*half+px*th2,cym0+uy*half+py*th2],[cxm0-ux*half+px*th2,cym0-uy*half+py*th2]],np.int32)
oldm=np.zeros_like(g); cv2.fillPoly(oldm,[poly],255)
OFF=hgt*2.6
src_c=np.float32([[[cxm0,cym0]],[[cxm0+px*OFF,cym0+py*OFF]]])
shr=cv2.warpAffine(ref,np.float32([[1,0,-px*OFF],[0,1,-py*OFF]]),(W0,H0),borderMode=cv2.BORDER_REFLECT)
fm=(cv2.GaussianBlur(oldm.astype(np.float32),(0,0),3)/255.)[...,None]
clean=ref*(1-fm)+shr*fm
# render new text in ref coords
S=4; txt='6 В 1 КУХОННЫЙ КОМБАЙН'
f=ImageFont.truetype(FONT,int(hgt*S*1.38))
tw=int(ImageDraw.Draw(Image.new('L',(1,1))).textlength(txt,font=f)); bb=f.getbbox(txt)
sp=int(hgt*S*0.13); dr0=ImageDraw.Draw(Image.new('L',(1,1)))
tw=int(sum(dr0.textlength(c,font=f) for c in txt)+sp*len(txt))
im=Image.new('L',(tw+40,bb[3]+40),0); dd=ImageDraw.Draw(im); xx=20
for c in txt: dd.text((xx,20),c,font=f,fill=255,stroke_width=int(S*0.5),stroke_fill=255); xx+=dr0.textlength(c,font=f)+sp
arr=np.array(im); ys,xs_=np.nonzero(arr); arr=arr[ys.min():ys.max()+1,xs_.min():xs_.max()+1]
sc=(hgt*1.08)/arr.shape[0]; capH=arr.shape[0]*sc
arr=cv2.resize(arr,(int(arr.shape[1]*sc),int(arr.shape[0]*sc)),interpolation=cv2.INTER_AREA)
print('newcap',capH)
# place: center at line center, rotate
lx=min(st[i,0] for i in keep)+x0
Lold=(max(xs)-min(xs))
cxm=pts[:,0].mean()+ (arr.shape[1]*np.cos(np.radians(ang)) - Lold)/2
cym=pts[:,1].mean()+ (arr.shape[1]*np.sin(np.radians(ang)) - Lold*np.tan(np.radians(ang)))/2
h,w=arr.shape; M=cv2.getRotationMatrix2D((w/2,h/2),-ang,1.0)
cosr,sinr=abs(M[0,0]),abs(M[0,1]); nw,nh=int(h*sinr+w*cosr),int(h*cosr+w*sinr)
M[0,2]+=nw/2-w/2; M[1,2]+=nh/2-h/2
rot=cv2.warpAffine(arr,M,(nw,nh))
newm=np.zeros_like(g,dtype=np.float32)
ox,oy=int(cxm-nw/2),int(cym-nh/2); newm[oy:oy+nh,ox:ox+nw]=rot/255.
newm=cv2.GaussianBlur(newm,(0,0),0.45)
# features on ref box face
sift=cv2.SIFT_create(4000)
def facemask(img):
    hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV)
    red=((hsv[...,0]<8)|(hsv[...,0]>165))&(hsv[...,1]>110)&(hsv[...,2]>85)
    m=np.zeros(img.shape[:2],np.uint8); m[1000:1650,80:1080]=255; m[red]=0
    return m,red
mr,_=facemask(ref); kr,dr=sift.detectAndCompute(cv2.cvtColor(ref,cv2.COLOR_BGR2GRAY),mr)
bf=cv2.BFMatcher()
for fp in files:
    fr=cv2.imread(fp); m,red=facemask(fr)
    k,d=sift.detectAndCompute(cv2.cvtColor(fr,cv2.COLOR_BGR2GRAY),m)
    mt=[a for a,b in bf.knnMatch(dr,d,k=2) if a.distance<0.7*b.distance]
    H,inl=cv2.findHomography(np.float32([kr[a.queryIdx].pt for a in mt]),np.float32([k[a.trainIdx].pt for a in mt]),cv2.RANSAC,3.0)
    om=cv2.warpPerspective(oldm,H,(W0,H0))
    r8=red.astype(np.uint8)
    nn,ll,ss,_=cv2.connectedComponentsWithStats(r8)
    near=cv2.dilate(om,np.ones((81,81),np.uint8))>0
    ids=[i for i in range(1,nn) if ss[i,4]>200 and near[ll==i].any()]
    r8=np.isin(ll,ids).astype(np.uint8)
    r8=cv2.morphologyEx(r8,cv2.MORPH_CLOSE,np.ones((3,15),np.uint8))
    redd=cv2.dilate(r8,np.ones((11,11),np.uint8))>0
    sh=cv2.warpPerspective(clean.astype(np.float32),H,(W0,H0))
    # match brightness of clone to local
    mm=(cv2.GaussianBlur(om.astype(np.float32),(0,0),3)/255.)
    soft=1-cv2.GaussianBlur(redd.astype(np.float32),(0,0),2.5); soft[redd]=0
    mm=mm*soft; mm=mm[...,None]
    ring=cv2.dilate(om,np.ones((25,25),np.uint8))>0; ring&=~(om>0); ring&=~redd
    ok=(~(om>0))&(~redd); okf=ok.astype(np.float32)
    def nb(x):
        return cv2.GaussianBlur(x*okf[...,None],(0,0),18)/np.maximum(cv2.GaussianBlur(okf,(0,0),18),1e-3)[...,None]
    shade=nb(fr.astype(np.float32))/np.maximum(nb(sh),1)
    sh=sh*np.clip(shade,0.5,1.5)
    out=fr*(1-mm)+sh*mm
    a=cv2.warpPerspective(newm,H,(W0,H0)); a=a*soft; a=a[...,None]*0.98
    out=out*(1-a)+ink[None,None,:]*a
    cv2.imwrite(D+'fix/'+fp.split('/')[-1],np.clip(out,0,255).astype(np.uint8))
print('done',int(inl.sum()))
