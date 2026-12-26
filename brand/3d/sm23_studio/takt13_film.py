"""Концовка владельца (готовый клип от часов до объятий) в ролик «Последние 10 секунд».
python3 takt13_film.py КАДРЫ_РУЧКИ КЛИП РОЛИК_СО_ЗВУКОМ OUT.mp4   F=список кадров для пробы"""
import sys,os,subprocess,cv2,numpy as np
from scipy.signal import savgol_filter
sys.path.insert(0,'/home/user/Ataria/brand/3d/sm23_studio'); import montazh as m
DP,CL,SN,O=sys.argv[1:5]; N=486; K0=176; TT=N/24-3.2
ez=lambda u:(lambda u:u*u*u*(u*(6*u-15)+10))(max(0,min(1,u)))
c=cv2.VideoCapture(CL); L=[]
while 1:
    ok,f=c.read()
    if not ok: break
    L.append(f)
up=lambda f:(lambda a:cv2.addWeighted(a,1.3,cv2.GaussianBlur(a,(0,0),1.6),-.3,0))(cv2.resize(f,(1080,1920),interpolation=cv2.INTER_LANCZOS4)).astype(np.float32)
# часы: обод по кадрам 60..200, затем сглаживание
Q=[];p=None
for k in range(56,200):
    g=cv2.GaussianBlur(cv2.cvtColor(L[k],6),(5,5),0); y1=520 if k<80 else 330; h=cv2.HoughCircles(g[:y1],cv2.HOUGH_GRADIENT,1.2,300,param1=110,param2=26,minRadius=40 if p is None else int(p[2]*.93),maxRadius=300 if p is None else int(p[2]*1.05))
    if h is None: Q.append((np.nan,)*3); continue
    h=h[0]; b=h[0] if p is None else min(h,key=lambda q:np.hypot(q[0]-p[0],q[1]-p[1])+2*abs(q[2]-p[2]))
    if p is not None and np.hypot(b[0]-p[0],b[1]-p[1])>45: Q.append((np.nan,)*3); continue
    p=b; Q.append(tuple(b))
Q=np.array(Q); t=np.arange(len(Q)); ok=~np.isnan(Q[:,0]); print('часы найдены',ok.sum(),'из',len(Q),Q[ok][::14].round(1).tolist())
E_=t[ok].max(); Q=np.stack([np.interp(t,t[ok],Q[ok,j]) for j in range(3)],1); Q=np.stack([savgol_filter(Q[:,j],15,2) for j in range(3)],1)
KM=None
if 'RT' in os.environ:   # плавный проход: кадры после plavno.py
    KM=np.load(os.environ['RT']+'/km.npy'); N=int(os.environ['N']); TT=N/24-3.2; pn=np.load(os.environ['PAN'])
    a0=Q[100]; ax,ay=int(a0[0]),int(a0[1]); tp=L[156][ay-75:ay+85,ax+4:ax+145]; X=[]   # правая половина часов и стена как метка
    for k in range(156,200):
        rs=cv2.matchTemplate(L[k][:ay+110,:ax+180],tp,cv2.TM_CCOEFF_NORMED); _,v_,_,l_=cv2.minMaxLoc(rs); X.append((l_[0]-4,l_[1]+75,v_))
        if v_<.8 or l_[0]<=2: X.pop(); break
    X=np.array(X); X[:,0]=savgol_filter(X[:,0],5,2); X[:,1]=savgol_filter(X[:,1],7,1); print('метка до кадра',156+len(X),X[::4].round(1).tolist()); Q=np.vstack([Q[:100],np.c_[X[:,:2],np.full(len(X),a0[2])]]); E_=len(Q)-1
src=lambda k:float(k) if KM is None else float(KM[min(k,len(KM)-1)])
pos=lambda k:np.array([np.interp(src(k)-56,np.arange(len(Q)),Q[:,j]) for j in range(3)])
def hand(im,k):
    s=(k-64)/24.; n=int(s)
    if k<88 or src(k)-56>min(E_,len(Q)-1): return im
    f=(s-n)*24; st=n if f>=6 else n-1+[0,.45,1.05,1.14,1.05,.98][int(f)]; x,y,r=pos(k)*1.5; a=2*np.pi*st/60; ux,uy=np.sin(a),-np.cos(a)
    R=int(r*1.05); x0,y0=int(x)-R,int(y)-R; yy,xx=np.mgrid[y0:y0+2*R,x0:x0+2*R].astype(np.float32); al=(xx-x)*ux+(yy-y)*uy; pe=np.abs(-(xx-x)*uy+(yy-y)*ux)
    M=np.clip(max(1.5,.0105*r)-pe+.5,0,1)*np.clip(.76*r-al,0,1)*np.clip(al+.2*r,0,1); M=np.maximum(M,np.clip(.045*r-np.hypot(xx-x,yy-y),0,1)); M=cv2.GaussianBlur(M.astype(np.float32),(0,0),1.3); S=cv2.GaussianBlur(np.roll(M,(3,3),(0,1)),(0,0),3)*.45
    X0,Y0=max(0,x0),max(0,y0); X1,Y1=min(1080,x0+2*R),min(1920,y0+2*R)
    if X1<=X0 or Y1<=Y0: return im
    M,S=[q[Y0-y0:Y1-y0,X0-x0:X1-x0,None] for q in (M,S)]; z=im[Y0:Y1,X0:X1]; im[Y0:Y1,X0:X1]=z*(1-S)*(1-M)+np.float32([176,196,206])*M; return im
Yg,Xg=np.mgrid[0:1920,0:1080].astype(np.float32); SHD=np.exp(-(((Xg-540)/300)**2+((Yg-1665)/210)**2))[...,None]; IV,GO=(246,240,230,255),(236,208,160,255)
Fs=[int(q) for q in os.environ['F'].split(',')] if 'F' in os.environ else range(int(os.environ.get('A',0)),int(os.environ.get('B',N)))
P=None if 'F' in os.environ else subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','24','-i','-','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',O],stdin=subprocess.PIPE)
for i in Fs:
    u=i/24; x=ez((u-6.3)/1.05)
    if x<1: im=np.clip(cv2.resize(cv2.imread(f'{DP}/d_{min(172,i):04d}.png'),(1080,1920),interpolation=cv2.INTER_CUBIC),0,255).astype(np.float32)
    if x>0: k=min(max(0,i-K0),(len(L) if KM is None else len(KM))-1); fr=L[k] if KM is None else cv2.imread(os.environ['RT']+f'/{k:04d}.png'); e=hand(np.clip(up(fr),0,255),k)*(.5+.5*ez((u-6.3)/1.6)); im=e if x>=1 else im*(1-x)+e*x
    im=im*(1-np.float32([.78,.70,.62])*SHD*ez((u-6.9)/.5)*ez((9.95-u)/.55)); im=np.clip(im,0,255).astype(np.uint8)
    for q in (3,2,1):
        v=u-(10-q)
        if 0<=v<1: m.over(im,m.line(str(q),150,0,(250,236,212,255)),540,1560,ez((v-(.25 if q==3 else 0))/.28)*ez(((1 if q>1 else .60)-v)/.22))
    v=u-TT
    if v>0:
        yy=np.arange(1920,dtype=np.float32)[:,None,None]; g1=np.clip((yy-1300)/160,0,1); g1=g1*g1*(3-2*g1); g2=np.clip((420-yy)/330,0,1); im=(im*(1-(.70*g1+.34*g2)*ez(v/1.4))).astype(np.uint8)
        m.over(im,m.logo(560),540,190,ez(v/1.0)); m.over(im,m.line('Поздравляем вас',58,2,GO),540,1452,ez((v-.7)/1.0)); m.over(im,m.line('с наступающим Новым годом!',58,2,GO),540,1534,ez((v-.9)/1.0))
    im=(im*(.75+.25*ez(u/.35))*(1-ez((u-(N/24-.4))/.4))).astype(np.uint8)
    if P: P.stdin.write(im.tobytes())
    else: cv2.imwrite(O[:-4]+'_%04d.png'%i,im)
if P: P.stdin.close(); P.wait()
