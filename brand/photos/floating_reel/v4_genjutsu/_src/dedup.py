# Genjutsu Lite repeats every 4th frame: rebuild the repeats as optical-flow midpoints.  usage: dedup.py in.mp4 out.mp4
import cv2,numpy as np,subprocess,sys
c=cv2.VideoCapture(sys.argv[1]);G=[]
while 1:
    k,f=c.read()
    if not k:break
    G.append(f)
H,W=G[0].shape[:2]; s=[cv2.resize(cv2.cvtColor(x,6),(540,960)).astype(np.float32) for x in G]; d=np.array([0]+[np.abs(a-b).mean() for a,b in zip(s,s[1:])])
rep=[i for i in range(1,len(G)-1) if d[i]<.45*d[i+1] and d[i]<.6*np.median(d[max(1,i-6):i+7])]; print('repeats',rep)
yy,xx=np.mgrid[:H,:W].astype(np.float32); fl=cv2.DISOpticalFlow_create(2)
def mask(f):
    lab=cv2.cvtColor(f.astype(np.float32)/255,cv2.COLOR_BGR2LAB); m=(lab[...,1]-.45*lab[...,2]>6).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); n,l,s_,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(s_[1:,4])).astype(np.uint8); c,_=cv2.findContours(m,0,2); q=np.zeros_like(m); cv2.drawContours(q,c,-1,1,-1); return (cv2.GaussianBlur(q.astype(np.float32),(0,0),6)>.5).astype(np.uint8)
def fill(F,keep):                                  # flow known only where keep=1, spread smoothly into the rest
    k=cv2.resize(keep.astype(np.float32),(135,240),interpolation=cv2.INTER_AREA); f=cv2.resize(F*keep[...,None],(135,240),interpolation=cv2.INTER_AREA); o=np.zeros_like(f); w=np.zeros_like(k)
    for sg,q in((3,1),(10,1e-2),(40,1e-4)): o+=q*cv2.GaussianBlur(f,(0,0),sg); w+=q*cv2.GaussianBlur(k,(0,0),sg)
    return cv2.resize(o/(w[...,None]+1e-9),(W,H),interpolation=cv2.INTER_CUBIC)
K=np.ones((41,41),np.uint8); N=np.ones((21,21),np.uint8)
def mid(i):
    a,b=G[i-1],G[i+1]; g=[cv2.cvtColor(z,6) for z in(a,b)]; fl=cv2.DISOpticalFlow_create(2); F=fl.calc(*g,None); B=fl.calc(*g[::-1],None); ma,mb=mask(a),mask(b)
    warp=lambda z,q,md=cv2.BORDER_REPLICATE:cv2.remap(z,xx-.5*q[...,0],yy-.5*q[...,1],cv2.INTER_CUBIC,borderMode=md).astype(np.float32)
    R=lambda z,m,Q,keep:warp(z,fill(Q,keep))
    ka,kb=1-cv2.dilate(ma,K),1-cv2.dilate(mb,K); fa,fb=fill(F,ka),fill(B,kb); A,Bb=warp(a,fa),warp(b,fb)            # background, pillow area hidden
    ha,hb=[np.clip(cv2.GaussianBlur(warp(cv2.dilate(m,N).astype(np.float32),q),(0,0),2),0,1)[...,None] for m,q in((ma,fa),(mb,fb))]; wa,wb=1-ha+1e-3,1-hb+1e-3; bg=(A*wa+Bb*wb)/(wa+wb)
    pa,pb=fill(F,cv2.erode(ma,N)),fill(B,cv2.erode(mb,N)); fg=(warp(a,pa)+warp(b,pb))/2; al=np.clip(cv2.GaussianBlur((warp(ma.astype(np.float32),pa)+warp(mb.astype(np.float32),pb))/2,(0,0),1.0),0,1)[...,None]
    return np.clip(bg*(1-al)+fg*al,0,255).astype(np.uint8)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(3) as ex: new=list(ex.map(mid,rep))
for i,z in zip(rep,new): G[i]=z
p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 24 -i - -c:v libx264 -crf 10 -pix_fmt yuv420p {sys.argv[2]}'.split(),stdin=subprocess.PIPE)
for f in G:p.stdin.write(f.tobytes())
p.stdin.close();p.wait(); s=[cv2.resize(cv2.cvtColor(x,6),(540,960)).astype(np.float32) for x in G]
print('steps',[round(cv2.phaseCorrelate(x[0:150],y[0:150])[0][0]*2,1) for x,y in zip(s[36:80],s[37:81])]); cv2.imwrite('mid_interp.jpg',np.hstack([G[rep[len(rep)//2]+k] for k in(-1,0,1)]))
