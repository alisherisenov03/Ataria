# relight.py gen.mp4 src.mp4 out.mp4 f0  : from frame f0 on the white back is shown; take the soft lighting from the clean source render, keep the fabric detail of the generated clip
import cv2,numpy as np,subprocess,sys
def rd(p):
    c=cv2.VideoCapture(p);o=[]
    while 1:
        k,f=c.read()
        if not k:return o
        o.append(f)
G,S=rd(sys.argv[1]),rd(sys.argv[2]); f0=int(sys.argv[4]); H,W=G[0].shape[:2]
def wm(f):
    h=cv2.cvtColor(f,cv2.COLOR_BGR2HSV); m=((h[...,2]>118)&(h[...,1]<62)).astype(np.uint8); m[int(.76*H):]=0; m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((31,31),np.uint8)); n,l,s,_=cv2.connectedComponentsWithStats(m)
    if n<2: return m*0
    m=(l==1+np.argmax(s[1:,4])).astype(np.uint8); c,_=cv2.findContours(m,0,2); q=np.zeros_like(m); cv2.drawContours(q,c,-1,1,-1); return q
def lp(f,m,sg):
    s=4; a=cv2.resize(f.astype(np.float32)*m[...,None],(W//s,H//s),interpolation=cv2.INTER_AREA); k=cv2.resize(m.astype(np.float32),(W//s,H//s),interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(a,(0,0),sg/s)/(cv2.GaussianBlur(k,(0,0),sg/s)[...,None]+1e-3),(W,H))
p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+bicubic -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:v libx264 -crf 12 -pix_fmt yuv420p {sys.argv[3]}'.split(),stdin=subprocess.PIPE)
for i,(g,s) in enumerate(zip(G,S)):
    if i>=f0:
        a,b=wm(g),wm(s); A,B=lp(g,a,34),lp(s,b,60); t=.6*B+.4*B[b>0].mean(0) if b.any() else A; r=np.clip(t*1.02/np.maximum(A,20),.75,1.6); w=cv2.GaussianBlur(cv2.erode(a,np.ones((5,5),np.uint8)).astype(np.float32),(0,0),3)[...,None]*min(1,(i-f0+1)/6); g=np.clip(g*(1-w)+g*r*w,0,255).astype(np.uint8)
    p.stdin.write(g.tobytes())
p.stdin.close();p.wait()
