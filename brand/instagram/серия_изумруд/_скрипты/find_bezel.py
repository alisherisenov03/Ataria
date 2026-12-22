import cv2,numpy as np,sys
S='/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
def bezel(im,cx,cy,r):
    x0,y0=max(cx-r,0),max(cy-r,0); c=im[y0:cy+r,x0:cx+r]
    hsv=cv2.cvtColor(c,cv2.COLOR_BGR2HSV); g=cv2.cvtColor(c,cv2.COLOR_BGR2GRAY)
    m=((g>120)&(hsv[...,1]<45)).astype(np.uint8)*255
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
    cnts,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    cnt=max(cnts,key=cv2.contourArea)
    hull=cv2.convexHull(cnt)
    for eps in np.linspace(0.01,0.1,40):
        ap=cv2.approxPolyDP(hull,eps*cv2.arcLength(hull,True),True)
        if len(ap)==4: break
    p=ap.reshape(-1,2).astype(np.float32)+[x0,y0]
    # order tl,tr,br,bl
    s=p.sum(1); d=p[:,0]-p[:,1]
    return np.float32([p[np.argmin(s)],p[np.argmax(d)],p[np.argmax(s)],p[np.argmin(d)]])
if __name__=='__main__':
    ref=cv2.imread('/home/user/Ataria/brand/product/sm23/refs/24_display_on_0030.jpg')
    print('ref',bezel(ref,220,465,160).tolist())
    pos={1:(2849,2506),3:(2672,2431),4:(2620,2834),5:(2838,2690),6:(2849,2719)}
    tiles=[]
    for k,(x,y) in pos.items():
        im=cv2.imread(f'raw/{k}.png'); q=bezel(im,x,y,260); print(k,q.round().tolist())
        o=im.copy(); cv2.polylines(o,[q.astype(np.int32)],True,(0,0,255),3)
        tiles.append(cv2.resize(o[y-350:y+350,x-350:x+350],(350,350)))
    cv2.imwrite(S+'bez.jpg',np.hstack(tiles))
