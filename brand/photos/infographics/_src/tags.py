"""Бирка ИИ остаётся как есть (форма, края, тень), меняется только надпись: настоящий логотип ATARIA. 0 кредитов."""
import cv2, numpy as np, os
D=os.path.dirname(os.path.abspath(__file__))+'/../'
L=cv2.imread(D+'../../ataria_logo_reference.jpg',0); y,x=np.where(L>128); L=L[y.min():y.max()+1,x.min():x.max()+1]
# углы лицевой стороны в крупном плане 170×130 (×3.765) от точки (ox,oy): верх-лево, верх-право, низ-право, низ-лево
T={'comfort/21':(1335,1625,[(135,300),(345,165),(512,280),(310,430)]),'comfort/23':(485,1775,[(110,235),(500,180),(545,335),(155,400)]),
'comfort/24':(1210,1795,[(100,290),(390,120),(553,270),(262,465)]),'comfort/25':(1335,1130,[(140,325),(330,185),(462,250),(262,410)]),
'comfort/26':(1210,1810,[(110,282),(375,128),(515,275),(238,445)]),'silk/31':(300,1735,[(210,85),(435,310),(330,405),(95,180)]),
# студийные кадры: крупный план 260×200 (×2)
'comfort/41':(640,1640,[(178,66),(342,150),(270,285),(102,190)],2),'comfort/42':(440,1650,[(96,82),(392,84),(392,170),(94,172)],2),
'comfort/43':(540,1990,[(117,97),(334,80),(340,203),(124,212)],2),'wave/51':(640,1640,[(140,80),(362,158),(296,243),(72,157)],2),
'wave/52':(1000,1630,[(94,66),(415,72),(420,178),(98,176)],2),'wave/53':(650,2030,[(120,148),(375,122),(376,212),(124,221)],2)}
import sys
if sys.argv[1:]: T={k:v for k,v in T.items() if k in sys.argv[1:]}
for n,(ox,oy,q,*z) in T.items():
    im=cv2.imread(f'{D}{n.replace("/","/gen/")}.jpg'); q=np.float32(q)/(z[0] if z else 3.765)+[ox,oy]; q=q.astype(np.float32)
    c=q.mean(0); m=np.zeros(im.shape[:2],np.uint8); cv2.fillConvexPoly(m,np.int32((q-c)*(.95 if n=='comfort/25' else .86)+c),1)
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); base=np.percentile(g[m>0],35)
    ink=cv2.dilate(((g>base+10)&(m>0)).astype(np.uint8),np.ones((3,3)))&m
    im=cv2.inpaint(im,ink,3,cv2.INPAINT_TELEA)
    w=(np.linalg.norm(q[1]-q[0])+np.linalg.norm(q[2]-q[3]))/2; h=(np.linalg.norm(q[3]-q[0])+np.linalg.norm(q[2]-q[1]))/2
    K=16; W,H=int(w*K),int(h*K); lh=int(H*.68); lw=int(lh*L.shape[1]/L.shape[0])
    if lw>W*.8: lw=int(W*.8); lh=int(lw*L.shape[0]/L.shape[1])
    f=np.zeros((H,W),np.uint8); yy,xx=(H-lh)//2,(W-lw)//2; f[yy:yy+lh,xx:xx+lw]=cv2.resize(L,(lw,lh),interpolation=cv2.INTER_AREA)
    s=8; x0,y0=np.int32(q.min(0))-6; x1,y1=np.int32(q.max(0))+6
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[W,0],[W,H],[0,H]]),((q-[x0,y0])*s).astype(np.float32))
    a=cv2.resize(cv2.warpPerspective(f,M,(int(x1-x0)*s,int(y1-y0)*s)),(int(x1-x0),int(y1-y0)),interpolation=cv2.INTER_AREA)/255.
    a=np.clip(a*1.25,0,1)[...,None]; r=im[y0:y1,x0:x1]; im[y0:y1,x0:x1]=(r*(1-a)+np.array([196,198,202])*a).astype(np.uint8)
    cv2.imwrite(f'{D}{n.replace("/","/gen/fix/")}.jpg',im,[1,94])
