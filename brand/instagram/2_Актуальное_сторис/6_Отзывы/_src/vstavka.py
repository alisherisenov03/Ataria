# Вставка реальных переписок (скриншоты владельца) в экран телефона, в полном разрешении
import cv2, numpy as np, os
H=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(H,'..')
BASE={'08_телефон_на_подставке.png':('t1.png',0),'09_телефон_на_столе_чай.png':('t2.png',1),'10_телефон_баурсаки.png':('t3.png',2)}
PLAN=[('08_телефон_на_подставке.png','18','11'),('08_телефон_на_подставке.png','20','12'),
      ('09_телефон_на_столе_чай.png','19','13'),('09_телефон_на_столе_чай.png','22','14'),
      ('10_телефон_баурсаки.png','23','15'),('10_телефон_баурсаки.png','21','16')]
def screen(raw):
    hsv=cv2.cvtColor(raw,cv2.COLOR_BGR2HSV)
    m=((raw[:,:,2]>195)&(raw[:,:,1]>180)&(raw[:,:,0]>145)&(hsv[:,:,1]<70)).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats(m); i=1+np.argmax(st[1:,4])
    c=(lab==i).astype(np.uint8)*255
    c=cv2.morphologyEx(c,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
    cs,_=cv2.findContours(c,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); pts=cs[0].reshape(-1,2).astype(float)
    hull=cv2.convexHull(cs[0]); ap=cv2.approxPolyDP(hull,0.02*cv2.arcLength(hull,True),True).reshape(-1,2).astype(float)
    assert len(ap)==4, ap
    # уточняем каждую сторону прямой по точкам контура (без скруглённых углов)
    lines=[]
    for k in range(4):
        a,b=ap[k],ap[(k+1)%4]; d=b-a; L=np.linalg.norm(d); u=d/L; nrm=np.array([-u[1],u[0]])
        t=(pts-a)@u; s=(pts-a)@nrm
        sel=(t>0.18*L)&(t<0.82*L)&(np.abs(s)<12)
        vx,vy,x0,y0=cv2.fitLine(pts[sel].astype(np.float32),cv2.DIST_L2,0,0.01,0.01).ravel()
        lines.append((np.array([x0,y0]),np.array([vx,vy])))
    q=[]
    for k in range(4):
        (p1,d1),(p2,d2)=lines[k-1],lines[k]
        A=np.array([d1,-d2]).T; t=np.linalg.solve(A,p2-p1); q.append(p1+t[0]*d1)
    return np.array(q),c
def order(q,idx):
    # упорядочить TL,TR,BR,BL: верх экрана = короткая сторона, «дальняя» по кадру
    c=q.mean(0); ang=np.arctan2(q[:,1]-c[1],q[:,0]-c[0]); q=q[np.argsort(ang)]  # по часовой от левого
    e=[np.linalg.norm(q[(k+1)%4]-q[k]) for k in range(4)]
    best=None
    for k in range(4):
        if e[k]<e[(k+1)%4]:   # короткая сторона k -> верх
            cand=np.array([q[k],q[(k+1)%4],q[(k+2)%4],q[(k+3)%4]])
            ytop=(cand[0][1]+cand[1][1])/2
            if best is None or ytop<best[0]: best=(ytop,cand)
    return best[1]
for base,shot,num in PLAN:
    raw=cv2.imread(os.path.join(H,'телефон',BASE[base][0])); im=cv2.imread(os.path.join(OUT,base))
    q,c=screen(raw); q=order(q,0)
    if BASE[base][0]=='t3.png': q=np.array([[482.,1659.],[775.,1648.],[813.,2281.],[522.,2302.]])  # вырез экрана мешает авто-поиску верхнего края
    cen=q.mean(0); q=cen+(q-cen)*1.025
    w=int(np.linalg.norm(q[1]-q[0])+np.linalg.norm(q[2]-q[3]))//2*3
    h=int(np.linalg.norm(q[3]-q[0])+np.linalg.norm(q[2]-q[1]))//2*3
    # экран переписки: шапка + чат из скриншота, без чужой рамки; подгон по пропорции экрана без растяжения
    src=cv2.imread(os.path.join(H,'скрины',shot+'.jpg'))
    head=src[578:662,232:838]; chat=src[662:1788,232:838]
    sw=606; th=int(sw*h/w)
    need=th-head.shape[0]
    if chat.shape[0]>=need: chat=chat[chat.shape[0]-need:]          # обрезаем верх старых сообщений
    else: chat=cv2.resize(chat,(sw,need),interpolation=cv2.INTER_CUBIC)   # лёгкое вытягивание вместо пустой полосы
    scr=np.vstack([head,chat])
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[sw,0],[sw,th],[0,th]]),np.float32(q))
    warp=cv2.warpPerspective(scr,M,(im.shape[1],im.shape[0]),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=tuple(int(v) for v in np.median(scr[:,0:12].reshape(-1,3),0))).astype(float)
    # освещение: повторяем перепад яркости исходного экрана
    lum=cv2.cvtColor(raw,cv2.COLOR_BGR2GRAY).astype(float); lum=cv2.GaussianBlur(lum,(0,0),25)
    ref=np.percentile(lum[c>0],95); shade=np.clip(lum/ref,0.75,1.05)
    warp*= (0.80+0.18*shade)[...,None]
    mk=cv2.dilate(c,np.ones((5,5),np.uint8)); mk=cv2.GaussianBlur(mk,(3,3),0).astype(float)/255
    out=im*(1-mk[...,None])+warp*mk[...,None]
    name=f"{num}_{base.split('_',1)[1][:-4]}_отзыв{shot}.png"
    cv2.imwrite(os.path.join(OUT,name),np.clip(out,0,255).astype(np.uint8)); print(name, q.round().tolist())
