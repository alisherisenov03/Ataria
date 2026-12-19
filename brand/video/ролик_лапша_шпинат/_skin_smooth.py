import cv2,numpy as np,sys
def proc(img):
    ycc=cv2.cvtColor(img,cv2.COLOR_BGR2YCrCb); Y,Cr,Cb=cv2.split(ycc)
    m=((Cr>136)&(Cr<175)&(Cb>80)&(Cb<128)&(Y>95)).astype(np.uint8)*255
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    m=cv2.GaussianBlur(m,(0,0),6).astype(np.float32)/255.
    sm=cv2.bilateralFilter(img,13,38,11)
    sm=cv2.bilateralFilter(sm,9,20,7)
    # keep fine texture slightly
    a=(m*0.9)[...,None]
    out=img*(1-a)+sm*a
    # tiny warm lift on skin
    out=out+a*np.array([0,2,4])
    return np.clip(out,0,255).astype(np.uint8),m
if __name__=='__main__':
    for p in sys.argv[1:]:
        img=cv2.imread(p); o,m=proc(img)
        cv2.imwrite(p.replace('.png','_s.png'),o); cv2.imwrite(p.replace('.png','_m.png'),(m*255).astype(np.uint8))
