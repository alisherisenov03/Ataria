import cv2,numpy as np
f0=cv2.imread('k4_336.png'); H,W=f0.shape[:2]; Y=2750
base=np.int32([(120,Y+136),(150,Y+116),(198,Y+110),(200,Y+335),(120,Y+335)])
refl=np.int32([(124,Y+330),(200,Y+330),(204,Y+538),(124,Y+505)])   # stop at counter front edge
M=np.zeros((H,W),np.uint8); cv2.fillPoly(M,[base,refl],255); M=cv2.dilate(M,np.ones((7,7),np.uint8))
DX,DY=-100,-50                      # shift along the counter edge (slope 0.5)
Mx=np.float32([[1,0,DX],[0,1,DY]])
shifted=cv2.warpAffine(f0,np.float32([[1,0,-DX],[0,1,-DY]]),(W,H),borderMode=cv2.BORDER_REFLECT)  # dst(x,y)=src(x+DX,y+DY)
Mf=cv2.GaussianBlur(M.astype(np.float32)/255,(0,0),9)[...,None]
patch=(f0*(1-Mf)+shifted*Mf).astype(np.uint8)
cv2.imwrite('k4_patch.png',patch); np.save('k4_mask.npy',Mf[...,0])
cv2.imwrite('k4_patch_cmp.jpg',np.hstack([f0[2750:3550,0:800],patch[2750:3550,0:800]]))
