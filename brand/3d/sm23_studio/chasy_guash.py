"""Гуашевые часы: кистевые мазки, бумага, неровный край. python3 chasy_guash.py OUT.png"""
import cv2,numpy as np,sys,math
N=1000; g=np.random.default_rng(5); Y,X=np.mgrid[0:N,0:N].astype(np.float32); x=(X-500)/460; y=(Y-500)/460; a=np.arctan2(x,-y)
def ns(sx,sy,amp=1): n=cv2.GaussianBlur(g.normal(size=(N,N)).astype(np.float32),(0,0),sigmaX=sx,sigmaY=sy); return n/n.std()*amp
wob=.008*np.sin(3*a+1)+.006*np.sin(7*a+2)+ns(9,9,.0035); r=np.hypot(x,y)+wob; st=lambda e,w=.006:np.clip(.5-e/w,0,1)
# мазки вдоль окружности
P0=np.vstack([ns(2.2,45)]*1); f_=np.linspace(0,1,N,dtype=np.float32)[:,None]; P0=P0*np.sqrt(f_)+np.roll(P0,N//2,0)*np.sqrt(1-f_) if 0 else np.where(f_<.85,P0,P0*(1-(f_-.85)/.15)+(f_-.85)/.15*P0[::-1]*0+np.vstack([P0[:0],P0])[:N]*0+((f_-.85)/.15)*P0[0]); P=cv2.warpPolar(P0.astype(np.float32),(N,N),(500,500),650,cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR); br=ns(40,2.0); pap=ns(1.1,1.1)
def col(h,k,s): c=np.array([int(h[i:i+2],16) for i in(4,2,0)],np.float32); return np.clip(c[None,None]*(1+s*k[...,None]),0,255)
im=col('b5522f',P*.6+pap*.35,.13); al=st(r-1)
lay=lambda im,c,m:im*(1-m[...,None])+c*m[...,None]
im=lay(im,col('d98a4a',P*.7+pap*.3,.12),st(np.abs(r-.955)-.018,.02)*np.clip(.6+.5*P,0,1)*np.clip(.6-(x*.6+y*.7),0,1))
im=lay(im,col('6e2f22',P+pap*.3,.10),st(np.abs(r-.845)-.012)); face=st(r-.838); im=lay(im,col('f3e6c4',br*.6+pap*.35,.035),face)
im=lay(im,col('dcc394',br+pap*.3,.05),face*np.clip((r-.60)/.3,0,1)*np.clip(.25+.4*(x+y),0,1))
def stroke(pts,w0,w1,c,s=0):
    global im
    d=np.full((N,N),9,np.float32)
    for k in range(60):
        u=k/59; px=pts[0][0]*(1-u)+pts[1][0]*u; py=pts[0][1]*(1-u)+pts[1][1]*u; d=np.minimum(d,np.hypot(x-px+.004*math.sin(9*u+s),y-py)-(w0*(1-u)+w1*u))
    m=st(d+ns(5,5,.0025),.008)*np.clip(1.05+.22*ns(1.5,14),.72,1); im=lay(im,col(c,ns(2,16)*.6+pap*.3,.10),m)
for i in range(12):
    t=2*math.pi*i/12; b=i%3==0; p=lambda q:(q*math.sin(t),-q*math.cos(t))
    if b and i==0: continue
    stroke((p(.66 if b else .70),p(.76)),.020 if b else .013,.015 if b else .011,'8a2a22' if b else '3a3340',i)
# «12» кистью
stroke(((-.105,-.735),(-.06,-.775)),.012,.014,'8a2a22'); stroke(((-.06,-.775),(-.06,-.60)),.017,.015,'8a2a22',1)
q=[(.012,-.735),(.03,-.768),(.066,-.775),(.095,-.752),(.095,-.718),(.07,-.68),(.035,-.64),(.01,-.605),(.055,-.603),(.108,-.605)]
for k in range(len(q)-1): stroke((q[k],q[k+1]),.0155,.0155,'8a2a22',0)
stroke(((0,.09),(0,-.36)),.030,.019,'2b2a3a',2); stroke(((0,.12),(0,-.53)),.021,.010,'2b2a3a',4); im=lay(im,col('d9a441',pap,.05),st(np.hypot(x,y)-.05,.012))
cv2.imwrite(sys.argv[1],np.dstack([np.clip(im,0,255),al*255]).astype(np.uint8))
