import cv2,numpy as np
for i in(1,2,3):
    c=cv2.imread(f'in/A{i}.png').astype(np.float32);mn=c.min(2)
    w=(mn>(250 if i==1 else 243)).astype(np.uint8);n,l,st,_=cv2.connectedComponentsWithStats(w,connectivity=4)
    bg=np.isin(l,[k for k in range(1,n) if st[k,4]>2600]);bg=cv2.dilate(bg.astype(np.uint8),np.ones((3,3)))
    if i==1:
        p=np.array([(122,275),(147,312),(130,358),(110,420),(76,392),(82,352),(96,315)])+[100,200];bg=bg.astype(np.uint8);cv2.fillPoly(bg,[p.astype(np.int32)],0)
    a=cv2.GaussianBlur(1-bg.astype(np.float32),(0,0),1.3);a=np.clip((a-.35)/.5,0,1)
    c=255*np.clip(c/255,0,1)**1.5+26*(1-c/255)+cv2.GaussianBlur(np.clip(70-c,0,70),(0,0),1)*.2;g=c.mean(2,keepdims=True);c=g*.85+c*.15
    o=np.dstack([c,a*255]).astype(np.uint8)[::-1,::-1];ys,xs=np.where(o[...,3]>60);o=o[ys.min():ys.max()+1,xs.min():xs.max()+1]
    cv2.imwrite(f'out/acc{i}.png',o);print(o.shape)
