import cv2,numpy as np,subprocess
def rd(p):
    c=cv2.VideoCapture(p);o=[]
    while 1:
        k,f=c.read()
        if not k:return o
        o.append(f)
G,S=rd('g2.mp4'),rd('../hf/silk3.mp4')
def mask(f,t=6):
    lab=cv2.cvtColor(f.astype(np.float32)/255,cv2.COLOR_BGR2LAB); m=(lab[...,1]-.45*lab[...,2]>t).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((25,25),np.uint8)); n,l,s,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(s[1:,4])).astype(np.uint8)
    c,_=cv2.findContours(m,0,2); q=np.zeros_like(m); cv2.drawContours(q,c,-1,1,-1); return lab,q
g=[cv2.resize(cv2.cvtColor(x,6),(540,960)) for x in G]; s=[cv2.resize(cv2.cvtColor(x,6),(540,960)) for x in S]
# drift of the generated clip against the rock-steady source: smooth = locked, jitter = shake
d=np.array([cv2.phaseCorrelate(a[80:800,60:460].astype(np.float32),b[80:800,60:460].astype(np.float32),cv2.createHanningWindow((400,720),cv2.CV_32F))[0] for a,b in zip(s,g)])*2
print('dx',d[:,0].round(1).tolist());print('dy',d[:,1].round(1).tolist());j=np.diff(d,axis=0); print('offset px range',d.min(0).round(1),d.max(0).round(1),'frame-to-frame jitter px: median',np.abs(j).max(1).__array__().mean().round(2),'max',np.abs(j).max().round(2))
A=[];p=subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 24 -i - -c:v libx264 -crf 14 -pix_fmt yuv420p -movflags +faststart graded.mp4'.split(),stdin=subprocess.PIPE)
L=[]
for i,f in enumerate(G):
    lab,m=mask(f); A.append(m.sum()); L.append(lab[...,0][m>0].mean()); w=cv2.GaussianBlur(m.astype(np.float32),(0,0),2.5)[...,None]
    q=lab.copy(); q[...,1]=q[...,1]*.70; q[...,2]=q[...,2]*.8+.8; q[...,0]=q[...,0]*.97
    o=cv2.cvtColor(q,cv2.COLOR_LAB2BGR)*255; o=f*(1-w)+o*w; p.stdin.write(np.clip(o,0,255).astype(np.uint8).tobytes())
    if i==48: cv2.imwrite('m.jpg',m*255)
p.stdin.close();p.wait(); A=np.array(A)/1e3; print('area',A[::12].round(),'max step %',(np.abs(np.diff(A))/A[1:]*100).max().round(2),'brightness',np.array(L)[::12].round(1),'max step',np.abs(np.diff(L)).max().round(2))
print('steps',[(i+1,round(x,1)) for i,x in enumerate(np.abs(np.diff(A))/A[1:]*100) if x>1.5])
