import cv2, numpy as np
RX0,RY0,RX1,RY1=490,470,800,720
def find_quad(f):
    roi=f[RY0:RY1,RX0:RX1]
    v=cv2.cvtColor(roi,cv2.COLOR_BGR2HSV)[...,2]
    dark=(v<55).astype(np.uint8)*255
    dark=cv2.morphologyEx(dark,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    n,lab,st,cen=cv2.connectedComponentsWithStats(dark)
    if n<2: return None
    i=1+np.argmax(st[1:,4])
    if st[i,4]<8000: return None
    m=(lab==i).astype(np.uint8)*255
    cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    hull=cv2.convexHull(max(cs,key=cv2.contourArea))
    ap=None
    for eps in np.linspace(0.01,0.08,15):
        a=cv2.approxPolyDP(hull,eps*cv2.arcLength(hull,True),True)
        if len(a)==4: ap=a; break
    if ap is None: return None
    q=ap.reshape(4,2).astype(np.float32)+np.array([RX0,RY0],np.float32)
    s=q.sum(1); d=(q[:,1]-q[:,0])
    return np.array([q[np.argmin(s)],q[np.argmin(d)],q[np.argmax(s)],q[np.argmax(d)]],np.float32)
