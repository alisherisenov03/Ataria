import numpy as np, sys
from PIL import Image, ImageFilter
def film(src,dst,seed=1):
    im=Image.open(src).convert('RGB')
    w,h=im.size
    a=np.asarray(im).astype(np.float32)/255
    # desaturate 15%, tame orange
    g=a.mean(2,keepdims=True); a=g+(a-g)*0.82
    # lift blacks, roll highlights (low-contrast film curve)
    a=0.04+a*0.9; a=a-0.06*(a-0.5)**3*4
    # split tone: cooler shadows, slightly warm mids
    lum=a.mean(2,keepdims=True)
    a[...,2:3]+= (0.5-lum).clip(0)*0.06; a[...,0:1]-=(0.5-lum).clip(0)*0.02
    # halation on highlights
    hi=Image.fromarray((np.clip(lum-0.75,0,1)*4*255).astype('uint8')[...,0]).filter(ImageFilter.GaussianBlur(w/120))
    hal=np.asarray(hi).astype(np.float32)[...,None]/255
    a+=hal*np.array([0.10,0.03,0.0])
    # chromatic aberration (shift R/B 1px)
    a[...,0]=np.roll(a[...,0],1,1); a[...,2]=np.roll(a[...,2],-1,1)
    # vignette
    yy,xx=np.mgrid[0:h,0:w]; r=((xx-w/2)/(w/2))**2+((yy-h/2)/(h/2))**2
    a*= (1-0.18*r.clip(0,1.6)/1.6)[...,None]
    # grain (luminance, size ~1.5px)
    rng=np.random.default_rng(seed)
    n=rng.normal(0,1,(h//2+1,w//2+1)).astype(np.float32)
    n=np.asarray(Image.fromarray(((n*0.5+0.5)*255).clip(0,255).astype('uint8')).resize((w,h),Image.BILINEAR)).astype(np.float32)/255-0.5
    a+=n[...,None]*0.07
    out=Image.fromarray((a.clip(0,1)*255).astype('uint8'))
    # slight softness + jpeg like phone
    out=out.filter(ImageFilter.GaussianBlur(0.6))
    out.save(dst,quality=82)
film(sys.argv[1],sys.argv[2])
