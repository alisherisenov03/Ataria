import cv2,numpy as np
exec(open('seg7.py').read())
COL=np.array([255,160,55],np.float32)  # BGR: синий LED
def digits_tex(W=400,H=150):
    m=np.zeros((H,W),np.uint8); dw,dh,t=62,118,12; x=14; y=(H-dh)//2
    for ch in '00:30':
        if ch==':':
            for cy in (y+dh*0.32,y+dh*0.68): cv2.circle(m,(x+9,int(cy)),7,255,-1)
            x+=30;continue
        # наклон сегментов как у LED (italic 6°)
        d=digit_mask(ch,dw,dh,t); S=np.float32([[1,-0.1,0.1*dh],[0,1,0]]); d=cv2.warpAffine(d,S,(dw+12,dh))
        m[y:y+dh,x:x+dw+12]=np.maximum(m[y:y+dh,x:x+dw+12],d); x+=dw+16
    return m.astype(np.float32)/255
D=digits_tex()
def render(f,glass,text,amt=1.0):
    """glass: quad всего стекла (подсветка); text: quad области цифр. Аддитивно, отражения стекла сохраняются."""
    h,w=D.shape; src=np.float32([[0,0],[w,0],[w,h],[0,h]])
    Mt=cv2.getPerspectiveTransform(src,np.float32(text))
    dm=cv2.warpPerspective(D,Mt,(f.shape[1],f.shape[0]),flags=cv2.INTER_AREA)
    dm=cv2.GaussianBlur(dm,(0,0),0.7)
    glow=cv2.GaussianBlur(dm,(0,0),3.0)
    gm=np.zeros(f.shape[:2],np.float32); cv2.fillPoly(gm,[np.int32(glass)],1.0); gm=cv2.GaussianBlur(gm,(0,0),1.2)
    out=f.astype(np.float32)
    out+=amt*(gm[...,None]*np.array([38,16,4],np.float32))      # слабая синяя подсветка экрана
    out+=amt*(dm[...,None]*COL*0.85+glow[...,None]*COL*0.35)
    return np.clip(out,0,255).astype(np.uint8)
