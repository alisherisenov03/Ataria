"""Единый «ATARIA look» для обложек Reels из настоящих кадров: обстановка не меняется,
только свет и цвет: мягкий контраст, тёплые света, изумрудные тени, локальная чёткость, виньетка."""
import cv2,numpy as np,sys
def look(img, strength=1.0):
    f=img.astype(np.float32)/255
    # локальная чёткость (clarity)
    blur=cv2.GaussianBlur(f,(0,0),18); f=np.clip(f+0.35*strength*(f-blur),0,1)
    # мягкая S-кривая
    f=f+0.18*strength*(f-0.5)*(1-np.abs(2*f-1))*2*0.5
    # сплит-тон: тени к изумруду, света к тёплому
    L=cv2.cvtColor((np.clip(f,0,1)*255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    sh=(1-L)**2; hi=L**2
    f[...,0]+= 0.025*strength*sh - 0.03*strength*hi   # B
    f[...,1]+= 0.030*strength*sh - 0.005*strength*hi  # G
    f[...,2]+= -0.020*strength*sh + 0.035*strength*hi # R
    # приглушить кислотную насыщенность, оставить естественной
    hsv=cv2.cvtColor((np.clip(f,0,1)*255).astype(np.uint8),cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[...,1]=np.clip(hsv[...,1]*(1-0.12*strength),0,255)
    f=cv2.cvtColor(hsv.astype(np.uint8),cv2.COLOR_HSV2BGR).astype(np.float32)/255
    # виньетка
    h,w=f.shape[:2];yy,xx=np.mgrid[0:h,0:w];r=np.sqrt(((xx-w/2)/(w/2))**2+((yy-h/2)/(h/2))**2)
    f*= (1-0.32*strength*np.clip(r-0.55,0,1)**1.6)[...,None]
    # лёгкая резкость
    b2=cv2.GaussianBlur(f,(0,0),1.2); f=np.clip(f+0.5*(f-b2),0,1)
    return (f*255).astype(np.uint8)
if __name__=='__main__':
    im=cv2.imread(sys.argv[1]); cv2.imwrite(sys.argv[2],look(im),[cv2.IMWRITE_JPEG_QUALITY,95])
