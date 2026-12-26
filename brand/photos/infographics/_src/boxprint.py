"""Кадр box/62.jpg: все коробки справа одного размера (две крупные спереди убраны, стопка продолжена до пола),
затем настоящая печать ATARIA (макеты brand/box/box_*.jpg) на каждой коробке. 0 кредитов."""
import cv2, numpy as np, os
D=os.path.dirname(os.path.abspath(__file__))+'/../'; rng=np.random.default_rng(1)
gr=lambda a:cv2.cvtColor(cv2.cvtColor(a,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR)
P=cv2.imread(D+'../../box/box_side_panel.jpg'); N=cv2.imread(D+'../../box/box_face_banner.jpg'); E=gr(cv2.imread(D+'../../box/box_end_logo.jpg'))
im=cv2.imread(D+'box/62.jpg').astype(np.float32); H,W=im.shape[:2]; S0=im.copy(); X,Y=1180,780
A=lambda q,ox=X,oy=Y:np.float32([[x+ox,y+oy] for x,y in q])
def fill(q,b=.8):
    z=np.zeros((H,W),np.uint8); cv2.fillPoly(z,[np.int32(A(q))],1); return cv2.GaussianBlur(z.astype(np.float32),(0,0),b)[...,None]
# 1. пол на месте больших коробок
y0,y1=Y+1140,Y+1440; bot=cv2.GaussianBlur(S0[y1:y1+30].mean(0,keepdims=True),(0,0),sigmaX=25,sigmaY=1)
t=np.linspace(0,1,y1-y0)[:,None,None]; g=bot*(.42+.58*(t*t*(3-2*t))**.6)+rng.normal(0,1.5,(y1-y0,W,1))
xx=np.arange(W)[None,:,None]-(X+96); yy=np.linspace(0,1,y1-y0)[:,None,None]
lf=cv2.GaussianBlur(S0[y0:y1,X+58:X+86].mean(1,keepdims=True),(0,0),sigmaX=1,sigmaY=9); k=np.exp(-(np.clip(xx,0,None)/170.)**1.5); g=g*(1-k)+(lf+rng.normal(0,1.5,(y1-y0,W,1)))*k
F=im.copy(); F[y0:y1]=g; m=fill([(96,1100),(640,1100),(640,1438),(96,1438)],6); im=im*(1-m)+F*m
u=fill([(72,1195),(190,1195),(190,1440),(72,1440)],7); im=im*(1-u)+(cv2.GaussianBlur(im,(0,0),sigmaX=26,sigmaY=3)+rng.normal(0,1.5,(H,W,1)))*u
# 2. стопка продолжается: ряды 3-5 повторяют чистую вторую коробку
row=[(62,272),(562,285),(640,276),(640,503),(562,516),(62,493)]
for i in (4,3,2):
    dy=219*(i-1); a,b=(477/567,567) if i>2 else (1,0)
    a=(612-(-8 if i>2 else 0))/612 if i>2 else 1
    x_src0,x_dst0=140,(46 if i>2 else 140); a=(612-x_dst0)/(612-x_src0); tx=612-612*a
    M=np.float32([[a,0,X+tx-a*X],[0,1,dy]]); w=cv2.warpAffine(S0,M,(W,H),flags=cv2.INTER_CUBIC)
    q=[(max(x*a+tx,x_dst0),y+dy) for x,y in row]; m=fill(q); im=im*(1-m)+w*(1-.07*(i-1))*m
    ln=np.zeros((H,W),np.float32); L_=A([q[5],q[4],q[3]]); cv2.polylines(ln,[np.int32(L_)],False,1.,3); im*=1-.75*cv2.GaussianBlur(ln,(0,0),1.6)[...,None]
# 3. рукав и колено поверх коробок
z=np.zeros((H,W),np.uint8); cv2.fillPoly(z,[np.int32(A([(-40,240),(20,270),(75,310),(112,420),(135,500),(143,640),(152,690),(151,716),(114,742),(114,834),(70,866),(38,890),(38,1240),(-40,1240)]))],1)
G=cv2.GaussianBlur(S0,(0,0),1.2); b=((G.max(2)>58)&(G[...,2]-G[...,0]>10)).astype(np.uint8)&z; b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,np.ones((9,9)))&z; n_,lab,st,_=cv2.connectedComponentsWithStats(b)
b=(np.isin(lab,[i for i in range(1,n_) if st[i,4]>3000])).astype(np.uint8); m=cv2.GaussianBlur(cv2.dilate(b,np.ones((3,3))).astype(np.float32),(0,0),1)[...,None]; im=im*(1-m)+S0*m
v=fill([(108,735),(151,712),(151,735),(146,765),(134,798),(116,828),(108,836)],1.2); im=im*(1-v)+np.roll(S0,42,1)*.9*v; sw=np.maximum(m,v)[...,0]
cv2.imwrite(os.environ.get('DBG',''),im) if os.environ.get('DBG') else None
# 4. печать
lum=cv2.GaussianBlur(im.mean(2),(0,0),1.2)
R=lambda q:[q[1],q[2],q[3],q[0]]; L=lambda q:[q[3],q[0],q[1],q[2]]
r1=[(68,54),(592,51),(592,277),(68,267)]; r2=[(62,275),(562,288),(562,514),(62,492)]; dn=lambda q,i:[(x-(16 if (i>1 and x<100) else 0),y+219*i) for x,y in q]
e1=[(594,51),(690,50),(690,262),(594,276)]; e2=[(566,287),(655,275),(655,500),(566,513)]
l=[[(100,84),(605,60),(605,268),(104,293)],[(95,304),(605,274),(605,482),(99,510)],[(105,517),(605,484),(605,688),(110,721)],[(110,728),(605,691),(605,896),(112,931)]]
le=[[(29,75),(98,84),(102,291),(32,272)],[(28,281),(93,303),(97,508),(31,480)],[(37,488),(102,516),(107,720),(41,684)],[(42,691),(106,727),(109,930),(46,890)]]
lo=lambda q:A(q,60,1040); ho=A([(766,58),(1033,55),(1035,689),(770,689)],0,1080)
J=[(P,ho,1.,1),(P,A(R(r1)),.95,1),(N,A(r2),1.,1),(P,A(R(dn(r2,1))),.92,1),(N,A(dn(r2,2)),.85,1),(P,A(R(dn(r2,3))),.78,1),
 (P,lo(L(l[0])),.9,1),(N,lo(l[1]),.9,1),(P,lo(L(l[2])),.85,1),(N,lo(l[3]),.75,1),*[(E,lo(q),.65,0) for q in le[:3]]]
for a,Q,g,occ in J:
    a=a.astype(np.float32); h,w=a.shape[:2]; Q=np.float32(Q)
    v=a.max(2); al=np.clip((v-72)/60,0,1); al=al*al*(3-2*al)
    if h>1500:
        b=cv2.morphologyEx((v>110).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((9,9)))
        b=cv2.morphologyEx(b,cv2.MORPH_OPEN,np.ones((70,70))); al=np.maximum(al,cv2.GaussianBlur(b.astype(np.float32),(0,0),1.5))
    al[:12]=0; al[-12:]=0; al[:,:12]=0; al[:,-12:]=0
    s=max(1,w/np.hypot(*(Q[1]-Q[0]))*.5); a=cv2.GaussianBlur(a,(0,0),s*.8); al=cv2.GaussianBlur(al,(0,0),s*.8)
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),Q)
    wa=cv2.warpPerspective(a,M,(W,H)); m=cv2.warpPerspective(al,M,(W,H))
    if occ: m*=1-np.clip(cv2.GaussianBlur(cv2.dilate((cv2.GaussianBlur(im.mean(2) if occ==2 else lum,(0,0),1)>80).astype(np.uint8),np.ones((3,3))).astype(np.float32),(0,0),1),0,1)
    m*=1-np.clip(sw*1.5,0,1); m=m[...,None]; im=im*(1-m)+np.clip(wa*g*1.08,0,238)*m
cv2.imwrite(D+'box/box_gift.jpg',np.clip(im,0,255).astype(np.uint8),[1,95])
