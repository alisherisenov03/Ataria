"""Настоящая печать ATARIA (brand/box/real_v2/art_*_hd.png) на чистых чёрных коробках кадра box/61.jpg. 0 кредитов."""
import cv2, numpy as np, os
D=os.path.dirname(os.path.abspath(__file__))+'/../'; B=D+'../../box/real_v2/art_'
P=cv2.imread(B+'panel_hd.png')[30:-30,8:-70]; N=cv2.imread(B+'banner_hd.png')[10:-10,10:-10]; E=cv2.imread(B+'end_hd.png')[10:-60,10:-10]
gr=lambda a:cv2.cvtColor(cv2.cvtColor(a,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR)
E=gr(E); P[:400]=gr(P[:400]); P=cv2.copyMakeBorder(P,0,0,0,50,cv2.BORDER_CONSTANT)  # логотип — серебро
LG=E[270:690,330:870]
im=cv2.imread(D+'box/61.jpg').astype(np.float32); H,W=im.shape[:2]; lum=cv2.GaussianBlur(im.mean(2),(0,0),1.2)
k=1792/1500; pt=lambda q:np.float32([[x*k,y*k+850] for x,y in q])
rot=lambda q:[q[1],q[2],q[3],q[0]]   # панель лежит на боку, логотип справа — как на реальной коробке
hold=[(772,345),(942,488),(537,944),(382,800)]; r4=[(900,640),(1010,609),(1463,637),(1463,900),(900,900)]
# (рисунок, углы грани, усиление, что закрывает, учитывать руки/ленты)
J=[(cv2.copyMakeBorder(P,0,int(P.shape[1]*2.88)-P.shape[0],0,0,cv2.BORDER_CONSTANT),[(772,352),(925,487),(537,936),(389,800)],1,None,1),
(P,[(297,400),(468,274),(781,681),(585,824)],.95,hold,1),
(N,[(872,250),(1311,262),(1314,443),(874,430)],1,None,1),
(P,rot([(874,435),(1316,455),(1318,626),(874,611)]),.8,r4,1),
(LG,[(1135,110),(1290,110),(1290,222),(1135,220)],.8,None,1),(LG,[(1215,728),(1385,738),(1383,872),(1214,858)],.95,None,1),
(LG,[(1300,962),(1420,941),(1419,1052),(1300,1073)],.75,None,1),
(E,[(893,924),(1036,967),(1036,1184),(896,1135)],.85,None,1),
*[(E,q,.7,None,0) for q in ([(68,291),(127,298),(129,466),(70,456)],[(69,460),(126,474),(128,643),(69,626)],[(69,630),(127,650),(130,820),(72,794)])],
*[(E,q,.7,None,0) for q in ([(1326,67),(1397,66),(1396,245),(1327,251)],[(1316,260),(1398,252),(1398,430),(1318,444)],[(1322,450),(1400,437),(1398,614),(1323,628)])]]
for a,q,g,hid,occ in J:
    a=a.astype(np.float32); h,w=a.shape[:2]; Q=pt(q)
    l=a.max(2); al=np.clip((l-72)/60,0,1); al=al*al*(3-2*al)
    if a.shape[0]>1500: # фото на панели — целиком, без просветов в тёмных местах
        b=cv2.morphologyEx((l>110).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((25,25)))
        b=cv2.morphologyEx(b,cv2.MORPH_OPEN,np.ones((120,120))); al=np.maximum(al,cv2.GaussianBlur(b.astype(np.float32),(0,0),1.5))
    al[:12]=0; al[-12:]=0; al[:,:12]=0; al[:,-12:]=0
    r=np.hypot(*(Q[1]-Q[0]))/w; s=max(1,1/r*.5)  # сглаживание при уменьшении
    a=cv2.GaussianBlur(a,(0,0),s*.8); al=cv2.GaussianBlur(al,(0,0),s*.8)
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),Q)
    wa=cv2.warpPerspective(a,M,(W,H)); m=cv2.warpPerspective(al,M,(W,H))
    if occ: m*=np.clip((78-lum)/20,0,1)
    if hid: z=np.zeros((H,W),np.uint8); cv2.fillConvexPoly(z,np.int32(pt(hid)),1); m*=1-z
    m=m[...,None]; im=im*(1-m)+np.clip(wa*g*1.08,0,238)*m
cv2.imwrite(D+'box/box_gift.jpg',np.clip(im,0,255).astype(np.uint8),[1,95])
