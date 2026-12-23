"""Плёночная обработка кадра: мягкое свечение светов, лёгкая хроматика по краям, виньетка, зерно. python3 post.py вход выход номер"""
import sys, numpy as np, cv2
def film(im,f):
    x=(im.astype(np.float32)/255)**2.2; h,w=x.shape[:2]; k=w/1080
    hi=np.clip(x-.55,0,None); g=cv2.GaussianBlur(hi,(0,0),7*k)*.35+cv2.GaussianBlur(hi,(0,0),32*k)*.30; x=x+g*np.array([.55,.80,1.25],np.float32)   # BGR: ореол теплее
    for c,s in ((0,1.0009),(2,.9991)): M=np.float32([[s,0,(1-s)*w/2],[0,s,(1-s)*h/2]]); x[...,c]=cv2.warpAffine(x[...,c],M,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32); d=((xx/w-.5)**2*1.0+(yy/h-.5)**2*1.3); x*=(1-.55*d)[...,None]
    y=np.clip(x,0,1)**(1/2.2); y=y+.012*(1-y)**6   # чёрный чуть приподнят, как у матрицы
    r=np.random.default_rng(f); n=cv2.GaussianBlur(r.normal(0,1,(h,w)).astype(np.float32),(0,0),.75*k); n/=n.std(); m=cv2.GaussianBlur(r.normal(0,1,(h,w,3)).astype(np.float32),(0,0),1.0*k); m/=m.std()
    l=y.mean(2,keepdims=True); a=.0100*(.55+1.2*np.sqrt(np.clip(l,0,1))*(1-l*.8)); y=y+n[...,None]*a+m*a*.35
    return (np.clip(y,0,1)*255+r.random((h,w,1),np.float32)).astype(np.uint8).clip(0,255)
if __name__=='__main__': cv2.imwrite(sys.argv[2],film(cv2.imread(sys.argv[1]),int(sys.argv[3])))
