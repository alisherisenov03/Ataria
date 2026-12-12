import cv2,numpy as np,sys
src=sys.argv[1]; dst=sys.argv[2]
im=cv2.imread(src); x0,y0,x1,y1=920,870,1140,1060
roi=im[y0:y1,x0:x1]; g=cv2.cvtColor(roi,cv2.COLOR_BGR2GRAY)
bg=cv2.medianBlur(g,31); ink=((g.astype(int)-bg)>25).astype(np.uint8)
n,l,st,cen=cv2.connectedComponentsWithStats(ink)
letters=[(cen[k][0]+x0,cen[k][1]+y0,k) for k in range(1,n) if st[k,cv2.CC_STAT_AREA]>150 and st[k,cv2.CC_STAT_TOP]>10]
letters.sort(); print('image letters',len(letters))
old=np.zeros(g.shape,np.uint8)
for _,_,k in letters: old[l==k]=255
L=cv2.imread('logo_mask.png',0)
n2,l2,st2,c2=cv2.connectedComponentsWithStats((L>128).astype(np.uint8))
sv=sorted([(c2[k][0],c2[k][1]) for k in range(1,n2) if st2[k,cv2.CC_STAT_AREA]>500])
print('svg letters',len(sv))
P=np.float32(sv); Q=np.float32([(a,b) for a,b,_ in letters])
M,inl=cv2.estimateAffine2D(P,Q,method=cv2.LMEDS); print(M)
res=cv2.transform(P.reshape(-1,1,2),M).reshape(-1,2)-Q; print('residual px',np.abs(res).max().round(2))
H,W=im.shape[:2]
# supersampled warp for clean edges
S=4; M4=M.copy(); M4[:,:]*=S
big=cv2.warpAffine(L,M4,(W*S,H*S),flags=cv2.INTER_AREA)
new=cv2.resize(big,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
# remove old letters
om=np.zeros((H,W),np.uint8); om[y0:y1,x0:x1]=cv2.dilate(old,np.ones((5,5),np.uint8))
clean=cv2.inpaint(im,om,6,cv2.INPAINT_TELEA)
# ink colour = old letters' typical colour
col=np.median(roi[old>0],0)
new=cv2.GaussianBlur(new,(0,0),0.6)[...,None]
out=(clean*(1-new)+col*new).astype(np.uint8)
cv2.imwrite(dst,out)
c=out[860:1070,910:1150]; cv2.imwrite('logo_after.jpg',cv2.resize(c,None,fx=3.5,fy=3.5,interpolation=cv2.INTER_LANCZOS4))
