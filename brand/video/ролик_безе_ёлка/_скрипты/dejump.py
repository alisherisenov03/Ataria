import cv2,numpy as np,subprocess,sys
SRC,OUT=sys.argv[1],sys.argv[2]
JUMPS=[24,48,72,96,120,144,168,192,216,240,264,288,312]
cap=cv2.VideoCapture(SRC); W=int(cap.get(3)); H=int(cap.get(4))
REPL={}
for k in JUMPS: REPL[k-1]=(k-2,k+1,1/3); REPL[k]=(k-2,k+1,2/3)
SC=0.25 if W>2000 else 0.5
gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
def flow(a,b):
    ga=cv2.cvtColor(cv2.resize(a,None,fx=SC,fy=SC),cv2.COLOR_BGR2GRAY); gb=cv2.cvtColor(cv2.resize(b,None,fx=SC,fy=SC),cv2.COLOR_BGR2GRAY)
    return cv2.resize(cv2.calcOpticalFlowFarneback(ga,gb,None,0.5,5,25,5,7,1.5,0),(W,H))/SC
def interp(A,B,t):
    F=flow(A,B)
    wa=cv2.remap(A,gx-t*F[...,0],gy-t*F[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    wb=cv2.remap(B,gx+(1-t)*F[...,0],gy+(1-t)*F[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(wa,1-t,wb,t,0)
p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-',
  '-i',SRC,'-map','0:v','-map','1:a','-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-c:a','copy',OUT],stdin=subprocess.PIPE)
frames={}; i=0; nxt=0
def emit(j):
    out=interp(frames[REPL[j][0]],frames[REPL[j][1]],REPL[j][2]) if j in REPL else frames[j]
    p.stdin.write(out.tobytes())
while True:
    ok,f=cap.read()
    if not ok: break
    frames[i]=f; i+=1
    while nxt<=i-3: emit(nxt); nxt+=1
    for j in [j for j in frames if j<nxt-4]: del frames[j]
while nxt<i: 
    if nxt in REPL and REPL[nxt][1]>=i: p.stdin.write(frames[nxt].tobytes())
    else: emit(nxt)
    nxt+=1
p.stdin.close(); p.wait(); print('done',i)
