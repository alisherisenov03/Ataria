# Put the real graphite button into the centre dimple of a clip or still (no generation).
# button.py in out x y width ratio angle [ratio_end angle_end] [--view prefix]   x,y = button centre on frame 0
import sys,cv2,numpy as np,subprocess
a=sys.argv[1:]; view=None
HAND=None
if '--hand' in a: i=a.index('--hand'); HAND=int(a[i+1]); a=a[:i]+a[i+2:]   # frame after which the hand fully covers the button
if '--view' in a: i=a.index('--view'); view=a[i+1]; a=a[:i]
src,out=a[:2]; x,y,D,r0,g0=map(float,a[2:7]); r1,g1=(map(float,a[7:9]) if len(a)>8 else (r0,g0))
def draw(im,p,D,ratio,ang):
    h,w=im.shape[:2]; R=int(D*2.2); x0,y0=int(p[0])-R,int(p[1])-R; S=4; n=2*R*S
    yy,xx=np.mgrid[:n,:n].astype(np.float32); xx=xx/S-(p[0]-x0); yy=yy/S-(p[1]-y0); c,s=np.cos(np.radians(ang)),np.sin(np.radians(ang))
    u=(xx*c+yy*s)/(D/2); v=(-xx*s+yy*c)/(D/2*ratio); q=np.sqrt(u*u+v*v)
    m=np.clip((1-q)*D/2*S/1.5+.5,0,1); ao=np.exp(-np.maximum(q-1,0)**2/.18)*.42*(q>.8)                     # contact shadow around it
    dome=np.sqrt(np.maximum(1-q*q*.85,0)); hi=np.exp(-((u+.28)**2+(v+.38)**2)/.16); rim=np.clip((q-.72)/.12,0,1)*np.clip((.95-q)/.1,0,1)
    L=44+30*dome+34*hi-4*rim; f=lambda z:cv2.resize(cv2.GaussianBlur(z.astype(np.float32),(0,0),S*.55),(2*R,2*R),interpolation=cv2.INTER_AREA)[...,None]
    L,m,ao=f(L),f(m),f(ao); X0,Y0,X1,Y1=max(x0,0),max(y0,0),min(x0+2*R,w),min(y0+2*R,h); k=(slice(Y0-y0,Y1-y0),slice(X0-x0,X1-x0)); z=im[Y0:Y1,X0:X1].astype(np.float32)
    z=z*(1-ao[k]*(1-m[k])); z=z*(1-m[k])+L[k]*np.float32([1.04,1,1.02])*m[k]; o=im.copy(); o[Y0:Y1,X0:X1]=np.clip(z,0,255); return o
if src.endswith('png'): cv2.imwrite(out,draw(cv2.imread(src),(x,y),D,r0,g0)); sys.exit()
v=cv2.VideoCapture(src); F=[]
while 1:
    ok,f=v.read()
    if not ok: break
    F.append(f)
N=len(F); G=[cv2.createCLAHE(3,(8,8)).apply(cv2.cvtColor(f,6)) for f in F]; P=[np.float32([x,y])]
o=np.float32([[i,j] for i in(-24,-12,0,12,24) for j in(-24,-12,0,12,24)])*D/32
for i in range(1,N):                                         # robust: median motion of a small grid around the dimple
    q=(P[-1]+o)[:,None]; n,st,_=cv2.calcOpticalFlowPyrLK(G[i-1],G[i],q,None,winSize=(41,41),maxLevel=3); b,s2,_=cv2.calcOpticalFlowPyrLK(G[i],G[i-1],n,None,winSize=(41,41),maxLevel=3)
    e=np.linalg.norm(b-q,axis=2)[:,0]; k=(st[:,0]>0)&(e<1.5); P.append(P[-1]+(np.median((n-q)[k,0],0) if k.sum()>4 else 0))
P=np.array(P); K=cv2.getGaussianKernel(9,2)[:,0]; Q=np.pad(P,((4,4),(0,0)),'reflect',reflect_type='odd'); P=np.stack([np.convolve(Q[:,j],K,'valid') for j in(0,1)],1)
print(src,N,'track',P[0].round(),P[N//2].round(),P[-1].round())
def fr(i):
    f=F[i]
    if HAND is not None and i>=HAND: return f
    o=draw(f,P[i],D,r0+(r1-r0)*i/(N-1),g0+(g1-g0)*i/(N-1))
    if HAND is None: return o
    z=cv2.GaussianBlur(f,(0,0),2).astype(np.float32); k=((z[...,2]-z[...,0])>22).astype(np.uint8); k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)); k=cv2.GaussianBlur(k.astype(np.float32),(0,0),1.5)[...,None]; return (o*(1-k)+f*k).astype(np.uint8)
if view:
    S=int(D*4); t=[]
    for i in np.linspace(0,min(N-1,HAND or N),8).astype(int): x_,y_=np.clip(P[i],[S,S],[F[0].shape[1]-S,F[0].shape[0]-S]).astype(int); s_=(slice(y_-S,y_+S),slice(x_-S,x_+S)); t.append(np.vstack([cv2.resize(F[i][s_],(260,260)),cv2.resize(fr(i)[s_],(260,260))]))
    cv2.imwrite(view,np.hstack(t))
h,w=F[0].shape[:2]; p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-crf','12','-preset','fast','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
for i in range(N): p.stdin.write(fr(i).tobytes())
p.stdin.close(); p.wait()
