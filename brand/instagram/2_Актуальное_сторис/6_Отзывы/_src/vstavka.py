# Вставка реальных скриншотов переписки (от владельца) в экран телефона на фото
import cv2, numpy as np, os
H=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(H,'..')
QUADS={  # TL, TR, BR, BL экрана (по светлой области экрана)
 '08_телефон_на_подставке.png':[(400,909),(665,895),(688,1495),(411,1512)],
 '09_телефон_на_столе_чай.png':[(585,970),(796,1032),(580,1375),(355,1300)],
 '10_телефон_баурсаки.png':[(341,1178),(524,1156),(569,1577),(383,1604)]}
PLAN=[('08_телефон_на_подставке.png','18','11'),('08_телефон_на_подставке.png','20','12'),
      ('09_телефон_на_столе_чай.png','19','13'),('09_телефон_на_столе_чай.png','22','14'),
      ('10_телефон_баурсаки.png','23','15'),('10_телефон_баурсаки.png','21','16')]
def screen_mask(im):
    hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
    m=((im[:,:,2]>200)&(im[:,:,1]>185)&(im[:,:,0]>150)&(hsv[:,:,1]<60)).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats(m); i=1+np.argmax(st[1:,4])
    c=(lab==i).astype(np.uint8)*255
    c=cv2.morphologyEx(c,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))
    c=cv2.dilate(c,np.ones((5,5),np.uint8))
    return cv2.GaussianBlur(c,(5,5),0).astype(float)/255
for base,shot,num in PLAN:
    im=cv2.imread(os.path.join(OUT,base)); mk=screen_mask(im)
    src=cv2.imread(os.path.join(H,'скрины',shot+'.jpg'))[578:1790,228:842]
    q=np.array(QUADS[base],float); c=q.mean(0); q=c+(q-c)*1.03
    h,w=src.shape[:2]
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),np.float32(q))
    warp=cv2.warpPerspective(src,M,(im.shape[1],im.shape[0]),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
    warp=(warp.astype(float)*0.96)
    out=im*(1-mk[...,None])+warp*mk[...,None]
    name=f"{num}_{base.split('_',1)[1][:-4]}_отзыв{shot}.png"
    cv2.imwrite(os.path.join(OUT,name),out.astype(np.uint8)); print(name)
