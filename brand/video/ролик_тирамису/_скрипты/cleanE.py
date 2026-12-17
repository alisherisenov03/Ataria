import cv2,numpy as np
im=cv2.imread('e3.png'); H,W=im.shape[:2]
g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); lb=cv2.medianBlur(im,31).astype(np.float32).mean(2)
m=np.zeros((H,W),np.uint8)
# AI pills region
zone=np.zeros((H,W),np.uint8); cv2.rectangle(zone,(1228,922),(1405,1118),255,-1)
m|=(((g-lb)>14)&(zone>0)).astype(np.uint8)*255
# arc text + arc line near knob
z2=np.zeros((H,W),np.uint8); cv2.rectangle(z2,(1290,1650),(1428,1710),255,-1); cv2.rectangle(z2,(1418,1700),(1442,1770),255,-1); cv2.rectangle(z2,(1210,1630),(1236,1662),255,-1)
m|=(((g-lb)>14)&(z2>0)).astype(np.uint8)*255
m=cv2.dilate(m,np.ones((5,5),np.uint8),iterations=2)
out=cv2.inpaint(im,m,9,cv2.INPAINT_TELEA).astype(np.float32)
# real pills line-art from ref 24
ref=cv2.imread('/home/user/Ataria/brand/product/sm23/refs/24_display_on_0030.jpg')
rg=cv2.cvtColor(ref,cv2.COLOR_BGR2GRAY).astype(np.float32); rbg=cv2.medianBlur(ref,21).astype(np.float32).mean(2)
line=np.clip((rg-rbg-6)/40,0,1); pm=np.zeros(rg.shape,np.float32); cv2.rectangle(pm,(120,68),(300,298),1,-1); line*=pm
A=cv2.getAffineTransform(np.float32([[130,100],[290,100],[130,260]]),np.float32([[1252,960],[1388,958],[1247,1092]]))
wl=cv2.warpAffine(line,A,(W,H),flags=cv2.INTER_CUBIC)[...,None]*0.9
out=out*(1-wl)+np.array([212,212,215],np.float32)*wl
# small open padlock under latch
col=(200,200,203)
o=out.astype(np.uint8)
cv2.rectangle(o,(1216,1644),(1230,1656),col,2)
cv2.ellipse(o,(1219,1643),(5,6),0,180,360,col,2)
cv2.imwrite('e3clean.png',o)
cv2.imwrite('e3clean_c.jpg',cv2.resize(o[880:1960,1100:1480],(380,1080)))
