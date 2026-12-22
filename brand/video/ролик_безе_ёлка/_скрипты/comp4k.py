import cv2,numpy as np,subprocess
c7=cv2.VideoCapture('final7.mp4'); c8=cv2.VideoCapture('final8.mp4'); cn=cv2.VideoCapture('hand1080_v2.mp4'); c4=cv2.VideoCapture('topaz_fixed.mp4')
W4,H4=2160,3840; S=2.0
p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W4}x{H4}','-r','24','-i','-',
  '-i','topaz.mp4','-map','0:v','-map','1:a','-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-c:a','copy','topaz_fixed3.mp4'],stdin=subprocess.PIPE)
x0,x1,y0,y1=0,820,1050,1800   # 1080 region
i=0
while True:
    ok4,t=c4.read(); ok7,r=c7.read(); ok8,f8=c8.read(); okn,n=cn.read()
    if not ok4: break
    if i>=290 and okn:
        d=np.maximum(cv2.absdiff(f8,r).max(2),cv2.absdiff(n,r).max(2))[y0:y1,x0:x1]
        m=(d>8).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)); m=cv2.dilate(m,np.ones((21,21),np.uint8))
        m=cv2.GaussianBlur(m.astype(np.float32),(0,0),6)
        up=cv2.resize(n[y0:y1,x0:x1],None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        bl=cv2.GaussianBlur(up,(0,0),2.0); up=np.clip(up*1.5-bl*0.5,0,255)
        mm=cv2.resize(m,None,fx=S,fy=S)[...,None]
        Y0,Y1,X0,X1=int(y0*S),int(y1*S),int(x0*S),int(x1*S)
        reg=t[Y0:Y1,X0:X1].astype(np.float32)
        t[Y0:Y1,X0:X1]=np.clip(reg*(1-mm)+up*mm,0,255).astype(np.uint8)
    p.stdin.write(t.tobytes()); i+=1
p.stdin.close(); p.wait(); print('ok',i)
