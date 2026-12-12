import cv2,numpy as np,subprocess
REF=336
patch=cv2.imread('k4_patch.png').astype(np.float32); ref=cv2.imread('k4_336.png'); M=np.load('k4_mask.npy')
H,W=ref.shape[:2]
# delta = what the patch changes; move it with the camera
ROI=(slice(3150,3500),slice(0,700))
rg=cv2.cvtColor(ref,cv2.COLOR_BGR2GRAY)[ROI].astype(np.float32)
cap=cv2.VideoCapture('topaz_fixed3.mp4')
p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-',
  '-i','topaz.mp4','-map','0:v','-map','1:a','-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-c:a','copy','topaz_fixed4.mp4'],stdin=subprocess.PIPE)
I0=int(11.9*24); log=[]
for i in range(361):
    ok,f=cap.read()
    if not ok: break
    if i>=I0:
        g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)[ROI].astype(np.float32)
        (dx,dy),r=cv2.phaseCorrelate(rg,g)
        if i>=300 or abs(dx)>4 or abs(dy)>4: dx,dy=0.0,0.0
        A=np.float32([[1,0,dx],[0,1,dy]])
        pw=cv2.warpAffine(patch,A,(W,H),borderMode=cv2.BORDER_REPLICATE); mw=cv2.warpAffine(M,A,(W,H))[...,None]
        # brightness match patch to current frame around the mask
        a=min(1.0,(i-I0+1)/4)
        if i<int(12.45*24):
            hsv=cv2.cvtColor(f,cv2.COLOR_BGR2HSV)
            bowl=((hsv[...,1]<70)&(hsv[...,2]>60)).astype(np.uint8)
            bowl=cv2.morphologyEx(bowl,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); bowl=cv2.dilate(bowl,np.ones((9,9),np.uint8))
            mw=mw*(1-cv2.GaussianBlur(bowl.astype(np.float32),(0,0),3)[...,None])
        f=np.clip(f*(1-mw*a)+pw*mw*a,0,255).astype(np.uint8)
        if i%12==0: log.append((round(i/24,2),round(dx,1),round(dy,1)))
    p.stdin.write(f.tobytes())
p.stdin.close(); p.wait(); print(log)
