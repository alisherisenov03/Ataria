# Genjutsu Lite repeats every 4th frame: rebuild the repeats as optical-flow midpoints.  usage: dedup.py in.mp4 out.mp4
import cv2,numpy as np,subprocess,sys
c=cv2.VideoCapture(sys.argv[1]);G=[]
while 1:
    k,f=c.read()
    if not k:break
    G.append(f)
H,W=G[0].shape[:2]; s=[cv2.resize(cv2.cvtColor(x,6),(540,960)).astype(np.float32) for x in G]; d=np.array([0]+[np.abs(a-b).mean() for a,b in zip(s,s[1:])])
rep=[i for i in range(1,len(G)-1) if d[i]<.4*d[i+1] and d[i+1]>1.0]; print("repeats",rep)
yy,xx=np.mgrid[:H,:W].astype(np.float32); fl=cv2.DISOpticalFlow_create(2)
fl=cv2.DISOpticalFlow_create(2)
for i in rep:
    a,b=G[i-1],G[i+1]; g=[cv2.cvtColor(z,6) for z in(a,b)]; F=fl.calc(*g,None); B=fl.calc(*g[::-1],None); m=lambda z,q:cv2.remap(z,xx-.5*q[...,0],yy-.5*q[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); G[i]=np.clip((m(a,F)+m(b,B))/2,0,255).astype(np.uint8)
p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+bicubic -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:v libx264 -crf 10 -pix_fmt yuv420p {sys.argv[2]}'.split(),stdin=subprocess.PIPE)
for f in G:p.stdin.write(f.tobytes())
p.stdin.close();p.wait()
