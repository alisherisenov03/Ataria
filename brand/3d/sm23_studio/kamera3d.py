"""Настоящий отъезд камеры в снятой комнате: по глубине кадра каждая точка сдвигается по-своему (близкое быстрее дальнего), просветы за людьми закрываются дальним фоном."""
import cv2,numpy as np,numba as nb
from scipy.ndimage import gaussian_filter1d
W,H=1080,1920; F=1510.; CX,CY=540.,734.   # фокус, центр и горизонт исходной съёмки
@nb.njit(fastmath=True)
def raster(X,Y,Q,U,V,cut,zb,um,vm,fgm,z3,u3,v3,ct):
    h,w=X.shape; hh,ww=zb.shape
    for j in range(h-1):
        for i in range(w-1):
            for t in range(2):
                if t==0: a=(j,i);b=(j,i+1);c=(j+1,i)
                else: a=(j+1,i+1);b=(j+1,i);c=(j,i+1)
                qa,qb,qc=Q[a],Q[b],Q[c]
                if qa<=0 or qb<=0 or qc<=0: continue
                da,db,dc=cut[a],cut[b],cut[c]; mx=max(da,db,dc); mn=min(da,db,dc)
                far=0
                if mx-mn>ct*mx+.02:   # разрыв: за передним человеком тянем край дальнего человека
                    f_=a if da==mn else (b if db==mn else c)
                    if fgm[f_]==0: continue
                    far=1; nr=a if da==mx else (b if db==mx else c); uf=U[f_]+(U[f_]-U[nr])*2; vf=V[f_]+(V[f_]-V[nr])*2; qf=Q[f_]
                xa,ya,xb,yb,xc,yc=X[a],Y[a],X[b],Y[b],X[c],Y[c]; x0=max(0,int(np.ceil(min(xa,xb,xc)))); x1=min(ww-1,int(np.floor(max(xa,xb,xc)))); y0=max(0,int(np.ceil(min(ya,yb,yc)))); y1=min(hh-1,int(np.floor(max(ya,yb,yc))))
                if x1<x0 or y1<y0: continue
                ar=(xb-xa)*(yc-ya)-(xc-xa)*(yb-ya)
                if abs(ar)<1e-9: continue
                for y in range(y0,y1+1):
                    for x in range(x0,x1+1):
                        wb=((x-xa)*(yc-ya)-(xc-xa)*(y-ya))/ar; wc=((xb-xa)*(y-ya)-(x-xa)*(yb-ya))/ar; wa=1-wb-wc
                        if wa<-1e-4 or wb<-1e-4 or wc<-1e-4: continue
                        if far:
                            if qf>z3[y,x]: z3[y,x]=qf; u3[y,x]=uf; v3[y,x]=vf
                            continue
                        q=wa*qa+wb*qb+wc*qc
                        if q>zb[y,x]: zb[y,x]=q; um[y,x]=(wa*qa*U[a]+wb*qb*U[b]+wc*qc*U[c])/q; vm[y,x]=(wa*qa*V[a]+wb*qb*V[b]+wc*qc*V[c])/q
def rot(a,b):   # поворот, переводящий направление a в b
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); ax=np.cross(a,b); return cv2.Rodrigues(ax*(np.arccos(np.clip(a@b,-1,1))/max(1e-9,np.linalg.norm(ax))))[0]
def fill(im,ok,dq):   # просветы: пирамида, вес у дальнего фона больше
    w=ok*np.exp(-dq*5.); P=[(im*w[...,None],w)]
    while min(P[-1][1].shape)>6: a,b=P[-1]; P.append((cv2.pyrDown(a),cv2.pyrDown(b)))
    o=P[-1][0]/np.maximum(P[-1][1],1e-9)[...,None]
    for a,b in P[-2::-1]: o=cv2.pyrUp(o,dstsize=(b.shape[1],b.shape[0])); k=np.clip(b*60,0,1)[...,None]; o=o*(1-k)+a/np.maximum(b,1e-9)[...,None]*k
    return o
class Room:
    def __init__(s,dep,TR,pc,vpx,crop=1.24,cpt=(655,1010)):
        s.D=np.load(dep).astype(np.float32); s.TR=TR; s.pc=np.float32(pc); s.crop=crop; s.cpt=np.float32(cpt); n=len(s.D); g=np.float32([(x,y) for y in range(330,760,14) for x in range(165,460,14)]); PR=[]
        for k in range(n):   # стена за часами: из неё масштаб глубины каждого кадра
            p=cv2.perspectiveTransform(g[None],TR[min(k,len(TR)-1)])[0]; v=cv2.perspectiveTransform(np.float32([[[vpx,CY]]]),TR[min(k,len(TR)-1)])[0,0]; d=s.D[k]; h,w=d.shape; z=d[np.clip(p[:,1]*h/H,0,h-1).astype(int),np.clip(p[:,0]*w/W,0,w-1).astype(int)]; A=np.c_[p,np.ones(len(p))]
            for _ in range(4): c,*_=np.linalg.lstsq(A,z,rcond=None); e=np.abs(A@c-z); m=e<max(1e-4,2*np.median(e)); A,z=A[m],z[m]
            q=cv2.perspectiveTransform(np.float32([[pc]]),TR[min(k,len(TR)-1)])[0,0]; b=c[0]*v[0]+c[1]*q[1]+c[2]; PR.append((b,c[0]*q[0]+c[1]*q[1]+c[2]-b))
        P_=np.array(PR); print('по кадрам',P_[:12].round(1).tolist()); s.PR=P_; print('глубина: ноль, стена',s.PR[[0,n//2,-1]].round(2).tolist())
    def planes(s,k,d):   # комната без людей: левая стена, задняя стена, потолок, пол -> чистая глубина фона
        T=s.TR[min(k,len(s.TR)-1)]; h,w=d.shape; Y,X=np.mgrid[0:h,0:w].astype(np.float32); X=(X+.5)*W/w; Y=(Y+.5)*H/h; o=None
        for x0,y0,x1,y1 in ((165,330,470,760),(515,430,570,780),(250,60,900,190),(150,1700,470,1880)):
            g=np.float32([(x,y) for y in np.linspace(y0,y1,16) for x in np.linspace(x0,x1,12)]); p=cv2.perspectiveTransform(g[None],T)[0]; p=p[(p[:,0]>4)&(p[:,0]<W-4)&(p[:,1]>4)&(p[:,1]<H-4)]
            if len(p)<30: continue
            z=d[(p[:,1]*h/H).astype(int),(p[:,0]*w/W).astype(int)]; A=np.c_[p,np.ones(len(p))]
            for _ in range(4): c,*_=np.linalg.lstsq(A,z,rcond=None); e=np.abs(A@c-z); m=e<max(1e-3,2*np.median(e)); A,z=A[m],z[m]
            v=c[0]*X+c[1]*Y+c[2]
            if x0==165: s.left=v
            o=v if o is None else np.maximum(o,v)
        return np.maximum(o,.12).astype(np.float32)
    def disp(s,k):
        b,a=s.PR[k]; d=np.maximum((s.D[k]-b)/a,.12); d=cv2.resize(d,(540,960),interpolation=1); T=s.TR[min(k,len(s.TR)-1)]; bg=s.planes(k,d)
        (cx_,y0),(_,y1),(_,yl)=cv2.perspectiveTransform(np.float32([[[616,150],[616,552],[616,600]]]),T)[0]/2; L_=float(np.median(d[int(yl)-4:int(yl)+8,int(cx_)-14:int(cx_)+14])); y0=max(0,int(y0))   # шнур лампы висит на глубине самой лампы
        bx=cv2.perspectiveTransform(np.float32([[[485-k*.25,470-k*.1],[745+k*.25,672+k*.45]]]),T)[0]/2; qy,qx=slice(max(0,int(bx[0,1])),int(bx[1,1])),slice(max(0,int(bx[0,0])),int(bx[1,0])); lz=d[qy,qx]; ml=lz>bg[qy,qx]*1.13+.04; L_=float(np.percentile(lz[ml],75)) if ml.sum()>200 else L_; lz[cv2.morphologyEx(ml.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))>0]=L_   # лампа целиком на одной глубине
        d[y0:int(y1),max(0,int(cx_)-3):int(cx_)+4]=L_; s.cord=(int(cx_),int(y1))
        fg=d>bg*1.10+.05; s.lw=s.left
        d=np.where(fg,d,np.minimum(d,bg*1.02) if False else d); d=cv2.dilate(d,np.ones((3,3),np.uint8)); d=cv2.dilate(d,np.ones((3,3),np.uint8)); return d,bg,fg
    def cam(s,k,m,pan,tgt,i,phi=14.):   # m: приближение к часам, pan: 1 часы в точке tgt, 0 обычный кадр; phi: в начале камера стоит прямее к стене
        q=cv2.perspectiveTransform(s.pc[None,None],s.TR[min(k,len(s.TR)-1)])[0,0]; e=np.array([(q[0]-CX)/F,(q[1]-CY)/F,1.]); t=(1-1/m)*e; u=i/24.; h=min(1,max(0,(i-262)/60)); v=t-e; a=np.radians(phi)*max(0,pan)**1.3; v=np.array([v[0]*np.cos(a)-v[2]*np.sin(a),v[1],v[2]*np.cos(a)+v[0]*np.sin(a)]); t=e+v
        t=t+h*np.array([.007*np.sin(u*1.3)+.004*np.sin(u*2.9+1),.005*np.sin(u*1.7+2),0]); x_=min(1,max(0,(i-345)/85)); cr=s.crop-.17*x_*x_*(3-2*x_); f=F*cr; ox=s.cpt[0]-(s.cpt[0]-CX)*cr; oy=s.cpt[1]-(s.cpt[1]-CY)*cr; nat=np.array([ox+f*e[0],oy+f*e[1]]); c=nat*(1-pan)+np.float32(tgt)*pan
        g=e+(t*0)-t if False else -v; ya=np.arctan2((c[0]-ox)/f,1)-np.arctan2(g[0],g[2]); R=np.array([[np.cos(ya),0,np.sin(ya)],[0,1,0],[-np.sin(ya),0,np.cos(ya)]]); g=R@g; oy=c[1]-f*g[1]/g[2]; return R,t,f,ox,oy,e   # по вертикали сдвиг объектива: стены остаются вертикальными
    def proj(s,P,C): R,t,f,ox,oy,_=C; X=(P-t)@R.T; return np.stack([ox+f*X[...,0]/X[...,2],oy+f*X[...,1]/X[...,2]],-1),X[...,2]
    def draw(s,img,k,C):
        d,bg,fg=s.disp(k); h,w=d.shape; V,U=np.mgrid[0:h,0:w].astype(np.float32); U=(U+.5)*W/w-.5; V=(V+.5)*H/h-.5; Z=1/d; P=np.stack([(U-CX)/F*Z,(V-CY)/F*Z,Z],-1).astype(np.float32); xy,z=s.proj(P,C); q=np.where(z>.16,1/np.maximum(z,.16),-1).astype(np.float32)
        zb=np.zeros((H,W),np.float32); um=np.full((H,W),-1,np.float32); vm=um.copy(); fd=d>bg*1.10+.05; mg=1/max(1e-6,1-C[1][2]); rg=int(round(34*np.clip((mg-1.075)/.13,0,1))); fr=fd.copy(); fr[:s.cord[1],s.cord[0]-9:s.cord[0]+10]=False
        if rg:
            D_=lambda n:cv2.dilate(fr.astype(np.uint8),cv2.getStructuringElement(2,(n+1,n+1)))>0
            lf=s.left>=bg*.995; near_=cv2.dilate((d>bg*1.035+.015).astype(np.uint8),np.ones((3,3),np.uint8))>0; rm=((D_(rg)&lf)|(D_(max(1,rg//4))&~lf&~near_))&~fd; q=np.where(rm,-1,q).astype(np.float32)   # кайма волос и рукавов не остаётся на стене
        z3=np.zeros((H,W),np.float32); u3=np.full((H,W),-1,np.float32); v3=u3.copy(); raster(xy[...,0].astype(np.float32),xy[...,1].astype(np.float32),q,U,V,d,zb,um,vm,cv2.morphologyEx(fd.astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(2,(31,31))),z3,u3,v3,.045+3*max(0,1-max(0,(mg-1.05)/.05))); ok=(zb>0).astype(np.uint8); zf=zb.copy(); ok=cv2.erode(ok,np.ones((3,3),np.uint8)); sx,sy=img.shape[1]/W,img.shape[0]/H
        o=cv2.remap(img,(um+.5)*sx-.5,(vm+.5)*sy-.5,cv2.INTER_CUBIC,borderMode=1)
        lo=cv2.resize(img,(w,h),interpolation=3); m=cv2.dilate(fg.astype(np.uint8),cv2.getStructuringElement(2,(35,35))); m=1-m.astype(np.float32); pl=fill(lo*m[...,None],m,np.zeros_like(m)); mm=cv2.GaussianBlur(m,(0,0),2)[...,None]*m[...,None]; pl=lo*mm+pl*(1-mm)   # стена, закрытая людьми
        Z=1/bg; P=np.stack([(U-CX)/F*Z,(V-CY)/F*Z,Z],-1).astype(np.float32); xy,z=s.proj(P,C); q=np.where(z>.05,1/np.maximum(z,.05),-1).astype(np.float32); z2=np.zeros((H,W),np.float32); u2=np.full((H,W),-1,np.float32); v2=u2.copy(); raster(xy[...,0].astype(np.float32),xy[...,1].astype(np.float32),q,U,V,np.ones_like(bg),z2,u2,v2,np.zeros(bg.shape,np.uint8),z3*0,u3*0,v3*0,.045)
        b_=cv2.remap(pl.astype(np.float32),(u2+.5)*w/W-.5,(v2+.5)*h/H-.5,1,borderMode=1); g=(z2>0).astype(np.float32); b_=b_ if g.min()>0 else fill(b_*g[...,None],g,z2*0)
        h3=((z3>0)&(z3>z2)&(ok==0)).astype(np.float32)
        if h3.max()>0:
            lb=lo.astype(np.float32).copy(); bx=(cv2.perspectiveTransform(np.float32([[[565,930],[705,1140]]]),s.TR[min(k,len(s.TR)-1)])[0]/2).astype(int); g_=lb[bx[0,1]:bx[1,1],bx[0,0]:bx[1,0]]; gm=(g_[...,1]>g_[...,2]*1.25)&(g_[...,1]>g_[...,0]*1.03)&(g_[...,1]>28)
            if gm.sum()>60: g_[~gm]=g_[gm].mean(0)   # за головой девочки открывается платье мамы, а не шея
            lb=cv2.GaussianBlur(lb,(0,0),1.5); c3=cv2.remap(lb,(u3+.5)*w/W-.5,(v3+.5)*h/H-.5,1,borderMode=1); g3=cv2.GaussianBlur(h3,(0,0),6); c3=cv2.GaussianBlur(c3*h3[...,None],(0,0),6)/np.maximum(g3,1e-4)[...,None]; w3=np.clip(g3*2.2,0,1)[...,None]; b_=b_*(1-w3)+c3*w3
        a=cv2.GaussianBlur(cv2.erode(ok,np.ones((3,3),np.uint8)).astype(np.float32),(0,0),1.2)[...,None]*ok[...,None]; o=o*a+b_*(1-a)
        near=np.clip((cv2.GaussianBlur(zb,(0,0),4)-2.3)/2.2,0,1)[...,None]   # то, мимо чего проходит камера, вне фокуса
        if near.max()>.02: o=o*(1-near)+cv2.GaussianBlur(o,(0,0),7)*near
        return o,ok
