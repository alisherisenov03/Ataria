import cv2,numpy as np
im=cv2.imread('fix/1.png').astype(np.float32)
H,W=im.shape[:2]
# screen digits area of frame 1 (rotated display), polygon around digits only
poly=np.int32([[2815,2405],[3000,2550],[2930,2700],[2745,2570]])
m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[poly],255)
hsv=cv2.cvtColor(im.astype(np.uint8),cv2.COLOR_BGR2HSV)
l=im.mean(2)
dig=(m>0)&(l>110)&(hsv[...,1]<70)
a=np.clip((l-70)/120,0,1)*dig
a=cv2.GaussianBlur(a.astype(np.float32),(0,0),1.0)
blue=np.stack([l*1.05,l*0.62,l*0.42],-1)  # BGR blue LED
out=im*(1-a[...,None])+blue*a[...,None]
# soft glow
glow=cv2.GaussianBlur((a[...,None]*np.array([255,110,60],np.float32)),(0,0),6)*0.35
out=np.clip(out+glow*(m[...,None]>0),0,255).astype(np.uint8)
cv2.imwrite('fix/1.png',out)
