"""python3 сборка.py KLING.mp4 WAV OUT.mp4: 10 с анимации + 4 с финала со снегом, ATARIA и текстом"""
import sys,subprocess,numpy as np,cv2
sys.path.insert(0,'/home/user/Ataria/brand/3d/sm23_studio');import montazh as M
W,H,F=1080,1920,24;c=cv2.VideoCapture(sys.argv[1]);S=[]
while 1:
    r,f=c.read()
    if not r:break
    S.append(f)
n0=len(S);N=n0+92;L0=n0/F-.6;r=np.random.default_rng(4);P=r.uniform(size=(46,5));G=M.logo(430);T1=M.line('Уют начинается на кухне',46,2,(232,208,166,255));A=M.line('Создано с помощью ИИ',22,1,(235,230,220,255))
p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-','-i',sys.argv[2],'-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709:out_range=tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',sys.argv[3]],stdin=subprocess.PIPE)
for i in range(N):
    f=S[min(i,n0-1)];h,w=f.shape[:2]
    e=max(0,i-n0+1)/F;z=1+.008*e   # мягкое продолжение наезда
    s=max(W/w,H/h)*z;Mx=np.float32([[s,0,W/2-s*w/2],[0,s,H/2-s*h/2]]);f=cv2.warpAffine(f,Mx,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE);b=cv2.GaussianBlur(f,(0,0),1.6);f=cv2.addWeighted(f,1.35,b,-.35,0)
    k=M.ez((i/F-L0)/1.2)
    if k>0:   # снежинки перед камерой, только верх кадра и края, не на комбайне
        o=np.zeros((H,W),np.float32);t=i/F
        for a,b_,v,d,q in P:
            y=((b_+t*(.035+.05*v))%1)*680;x=(a*W+18*np.sin(t*(.6+d)+q*6))%W;cv2.circle(o,(int(x*8),int(y*8)),int((2+4*d)*8),float(.25+.5*q)*min(1,(680-y)/160),-1,cv2.LINE_AA,3)
        o=cv2.GaussianBlur(o,(0,0),1.8)[...,None]*k;f=(f*(1-o)+255*o).clip(0,255).astype(np.uint8)
        M.over(f,G,W/2,150,k);M.over(f,T1,W/2,238,M.ez((i/F-L0-.5)/1.0))
    M.over(f,A,W/2,1850,.55)
    q=M.ez((N-1-i)/10);f=(f*q).astype(np.uint8) if q<1 else f
    p.stdin.write(f.tobytes())
p.stdin.close();p.wait();print(N/F)
