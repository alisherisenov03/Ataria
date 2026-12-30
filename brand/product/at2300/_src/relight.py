import cv2,numpy as np
for n in('p1','p5','p3'):
    im=cv2.imread(f'out/{n}.png',-1).astype(np.float32);H,W=im.shape[:2];c,a=im[...,:3],im[...,3]/255
    L=c.mean(2);sat=c.max(2)-c.min(2)
    sm=cv2.GaussianBlur(L,(0,0),6);body=np.clip((112-sm)/30,0,1)*(a>.9)          # матовый корпус
    x=np.linspace(0,1,W)[None];y=np.linspace(0,1,H)[:,None]
    key=np.interp(x,[0,.3,.62,.85,1],[1.05,1.12,.78,.5,.42])*np.interp(y,[0,.4,.55,1],[1.05,1.05,.92,.7])
    d=(L/80)**1.35*62*key
    c=c*(1-body[...,None])+d[...,None]*np.array([.98,.99,1.02])*body[...,None]
    met=(1-body)*(a>.9);m=255*np.clip(c/255,0,1)**1.28*np.interp(x,[0,.5,1],[1.06,1,.86])[...,None];c=c*(1-met[...,None])+m*met[...,None]
    # контровой свет по краю корпуса
    op=(a>.9).astype(np.uint8);op=cv2.morphologyEx(op,cv2.MORPH_CLOSE,np.ones((9,9)));dt=cv2.distanceTransform(op,cv2.DIST_L2,5)
    b=cv2.GaussianBlur(op.astype(np.float32),(0,0),9);gx=cv2.Sobel(b,cv2.CV_32F,1,0);gy=cv2.Sobel(b,cv2.CV_32F,0,1);g=np.hypot(gx,gy)+1e-5
    s=np.clip(-gx/g,0,1)*1.0+np.clip(gy/g,0,1)*.75
    rim=np.exp(-((dt-5)/6)**2)*s*np.clip(b*4,0,1)*body;rim=cv2.GaussianBlur(rim,(0,0),2)
    c=c+rim[...,None]*np.array([125,130,134])
    cv2.imwrite(f'out/{n}L.png',np.dstack([np.clip(c,0,255),im[...,3]]).astype(np.uint8))
