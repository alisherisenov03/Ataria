import cv2,numpy as np,sys
im=cv2.imread(sys.argv[1]); out_path=sys.argv[2]; K=float(sys.argv[3]); H,W=im.shape[:2]
bowl=np.int32([(210,1640),(300,1622),(450,1610),(600,1606),(750,1610),(900,1622),(994,1650),(985,1760),(980,1850),(940,2110),(880,2230),(830,2300),(812,2385),(390,2385),(372,2305),(300,2230),(250,2110),(220,1890),(210,1690)])
bm=np.zeros((H,W),np.uint8); cv2.fillPoly(bm,[bowl],255)
# reflection of the bowl on the marble just below the foot
refl=np.int32([(390,2385),(812,2385),(800,2470),(400,2470)])
cv2.fillPoly(bm,[refl],255)
handpoly=np.int32([(0,1630),(200,1650),(330,1700),(490,1760),(560,1850),(610,1960),(600,2100),(470,2120),(200,2060),(0,2040)])
hp=np.zeros((H,W),np.uint8); cv2.fillPoly(hp,[handpoly],255)
ycc=cv2.cvtColor(im,cv2.COLOR_BGR2YCrCb)
skin=((ycc[...,1]>140)&(ycc[...,1]<185)&(ycc[...,2]>85)&(ycc[...,2]<135)).astype(np.uint8)*255
hm=cv2.bitwise_and(skin,hp)
hm=cv2.morphologyEx(hm,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); hm=cv2.morphologyEx(hm,cv2.MORPH_CLOSE,np.ones((21,21),np.uint8))
n,l,st,_=cv2.connectedComponentsWithStats(hm); k=1+np.argmax(st[1:,cv2.CC_STAT_AREA]); hm=((l==k)*255).astype(np.uint8)
cx=float(sys.argv[4]) if len(sys.argv)>4 else 600.0
M=np.float32([[K,0,cx*(1-K)],[0,1,0]])
wb=cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
wm=cv2.warpAffine(bm,M,(W,H)).astype(np.float32)/255
wm=cv2.GaussianBlur(wm,(0,0),2.0)[...,None]
out=im*(1-wm)+wb*wm
hmf=cv2.GaussianBlur(hm.astype(np.float32)/255,(0,0),1.5)[...,None]
out=out*(1-hmf)+im*hmf
cv2.imwrite(out_path,np.clip(out,0,255).astype(np.uint8))
cv2.imwrite('handmask.png',hm)
