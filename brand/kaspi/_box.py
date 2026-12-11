# Коробка ATARIA в перспективе из макетов граней владельца (0 кредитов)
import cv2, numpy as np
from PIL import Image
B='/home/user/Ataria/brand/box/'
def load(p): return cv2.cvtColor(np.array(Image.open(p).convert('RGB')),cv2.COLOR_RGB2BGR)
banner=load(B+'box_face_banner.jpg')                 # 1520x640
panel=cv2.rotate(load(B+'box_side_panel.jpg'),cv2.ROTATE_90_CLOCKWISE)  # -> 1520x640, логотип справа
def end_face():
    import fitz
    d=fitz.open(B+'box_end_logo.pdf'); pg=d[0]; pix=pg.get_pixmap(dpi=150)
    im=np.frombuffer(pix.samples,np.uint8).reshape(pix.h,pix.w,pix.n)[...,:3]
    return cv2.cvtColor(im,cv2.COLOR_RGB2BGR)
try: endf=end_face()
except Exception:
    endf=np.zeros((640,640,3),np.uint8)
endf=cv2.resize(endf,(640,640))
def warp(src,dst_quad,size,bright):
    h,w=src.shape[:2]
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),np.float32(dst_quad))
    out=cv2.warpPerspective((src.astype(np.float32)*bright),M,size,flags=cv2.INTER_LANCZOS4)
    m=cv2.warpPerspective(np.ones((h,w),np.float32),M,size,flags=cv2.INTER_LINEAR)
    return out,m
def render_box(L, a, depth_dx, depth_dy, end_dx, size, lift=(14,14,16)):
    """Лежащая коробка: передняя длинная грань (панель), верх (баннер), правый торец (логотип).
    L,a — длина и высота передней грани в px; depth_dx/dy — смещение задней кромки верха; end_dx — видимая ширина торца."""
    W,H=size; x0,y0=0,depth_dy
    F=[(x0,y0),(x0+L,y0),(x0+L,y0+a),(x0,y0+a)]                        # front
    T=[(x0+depth_dx,0),(x0+L+depth_dx,0),(x0+L,y0),(x0,y0)]              # top (дальняя кромка вверху)
    E=[(x0+L,y0),(x0+L+depth_dx,0),(x0+L+depth_dx,a),(x0+L,y0+a)]        # right end
    canvas=np.zeros((H,W,3),np.float32); alpha=np.zeros((H,W),np.float32)
    lifted=lambda img,k: np.clip(img.astype(np.float32)*k+np.array(lift,np.float32)*k,0,255)
    for src,q,k in [(banner,T,1.0),(panel,F,0.78),(endf,E,0.55)]:
        o,m=warp(lifted(src,1.0),q,(W,H),k)
        canvas=canvas*(1-m[...,None])+o*m[...,None]; alpha=np.maximum(alpha,m)
    # блики по рёбрам
    edge=np.zeros((H,W),np.float32)
    cv2.line(edge,(int(x0),int(y0)),(int(x0+L),int(y0)),1.0,2,cv2.LINE_AA)
    cv2.line(edge,(int(x0+L),int(y0)),(int(x0+L+depth_dx),0),0.7,2,cv2.LINE_AA)
    cv2.line(edge,(int(x0+L),int(y0)),(int(x0+L),int(y0+a)),0.6,2,cv2.LINE_AA)
    edge=cv2.GaussianBlur(edge,(0,0),1.2)
    canvas=canvas+edge[...,None]*np.array([70,80,90],np.float32)
    # мягкий градиент света слева-сверху
    gx=np.linspace(1.08,0.85,W)[None,:,None]; canvas=canvas*gx
    return np.clip(canvas,0,255).astype(np.uint8),alpha
