import cv2,numpy as np
SEG={'0':'abcdef','3':'abcdg'}
def digit_mask(ch,w,h,t):
    m=np.zeros((h,w),np.uint8);g=t//2+1
    P={'a':[(g,0),(w-g,0),(w-g-t,t),(g+t,t)],'d':[(g,h),(w-g,h),(w-g-t,h-t),(g+t,h-t)],
       'g':[(g,h//2),(g+t,h//2-t//2),(w-g-t,h//2-t//2),(w-g,h//2),(w-g-t,h//2+t//2),(g+t,h//2+t//2)],
       'f':[(0,g),(t,g+t),(t,h//2-g),(0,h//2-g//2)],'b':[(w,g),(w-t,g+t),(w-t,h//2-g),(w,h//2-g//2)],
       'e':[(0,h//2+g//2),(t,h//2+g),(t,h-g-t),(0,h-g)],'c':[(w,h//2+g//2),(w-t,h//2+g),(w-t,h-g-t),(w,h-g)]}
    for s in SEG[ch]: cv2.fillPoly(m,[np.array(P[s],np.int32)],255)
    return m
def screen_tex(W=400,H=200):
    """LED screen texture: backlight + '00:30' (BGR float, alpha)"""
    bg=np.zeros((H,W,3),np.float32); bg[:]=(40,22,8)  # dim blue backlight
    yy,xx=np.mgrid[0:H,0:W]; v=1-0.35*(((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2); bg*=v[...,None]
    m=np.zeros((H,W),np.uint8); dw,dh,t=60,100,13; x=40; y=(H-dh)//2-10
    for ch in '00:30':
        if ch==':':
            for cy in (y+dh*0.3,y+dh*0.7): cv2.circle(m,(x+10,int(cy)),7,255,-1)
            x+=30;continue
        m[y:y+dh,x:x+dw]=np.maximum(m[y:y+dh,x:x+dw],digit_mask(ch,dw,dh,t)); x+=dw+18
    m=cv2.GaussianBlur(m,(3,3),0).astype(np.float32)/255
    glow=cv2.GaussianBlur(m,(0,0),9)
    col=np.array([255,200,120],np.float32)  # LED blue (BGR)
    tex=bg+col*m[...,None]+col*0.55*glow[...,None]
    return np.clip(tex,0,255)
