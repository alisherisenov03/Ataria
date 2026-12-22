import cv2,numpy as np,subprocess,sys
SRC='take5.mp4'; OUT=sys.argv[1] if len(sys.argv)>1 else 'take5_detail.mp4'
W,H=1080,1920
R=cv2.imread('E1_final.png')                      # 1536x2752 reference (BGR)
Rh,Rw=R.shape[:2]
# regions in reference coords
panel=np.int32([(1270,1080),(1405,1170),(1305,1505),(1095,1475),(1085,1300)])
logo=np.int32(cv2.boxPoints(((1030,962),(230,80),35)))
knob_c,knob_r=(1130,1930),122
regmask=np.zeros((Rh,Rw),np.uint8)
cv2.fillPoly(regmask,[panel,logo],255); cv2.circle(regmask,knob_c,knob_r,255,-1)
regmask=cv2.GaussianBlur(regmask.astype(np.float32)/255,(0,0),5)
# feature mask on reference: mixer head/column/base right part (no bowl/hand)
fm=np.zeros((Rh,Rw),np.uint8); fm[500:2250,900:1536]=255
sift=cv2.SIFT_create(4000)
kr,dr=sift.detectAndCompute(cv2.cvtColor(R,cv2.COLOR_BGR2GRAY),fm)
bf=cv2.BFMatcher()
cap=cv2.VideoCapture(SRC); fps=cap.get(cv2.CAP_PROP_FPS)
p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(fps),'-i','-',
  '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p',OUT],stdin=subprocess.PIPE)
T0,T1=8.0,9.0
prevC=None; i=0; log=[]
corners=np.float32([[0,0],[Rw,0],[Rw,Rh],[0,Rh]]).reshape(-1,1,2)
while True:
    ok,f=cap.read()
    if not ok: break
    t=i/fps
    up=cv2.resize(f,(W,H),interpolation=cv2.INTER_LANCZOS4)
    bl=cv2.GaussianBlur(up,(0,0),1.2); up=cv2.addWeighted(up,1.6,bl,-0.6,0)   # mild sharpen
    if t>=T0-0.3:
        g=cv2.cvtColor(up,cv2.COLOR_BGR2GRAY)
        ff=np.zeros_like(g); ff[int(H*0.15):int(H*0.85),int(W*0.45):]=255
        kf,df=sift.detectAndCompute(g,ff)
        Hm=None
        if df is not None and len(kf)>20:
            m=bf.knnMatch(dr,df,k=2)
            gd=[a for a,b in (x for x in m if len(x)==2) if a.distance<0.72*b.distance]
            if len(gd)>=25:
                pa=np.float32([kr[a.queryIdx].pt for a in gd]); pb=np.float32([kf[a.trainIdx].pt for a in gd])
                Hm,inl=cv2.findHomography(pa,pb,cv2.RANSAC,3.0)
                if Hm is None or inl.sum()<20: Hm=None
        if Hm is not None:
            C=cv2.perspectiveTransform(corners,Hm)
            C=C if prevC is None else 0.6*prevC+0.4*C          # temporal smoothing
            prevC=C
            Hs=cv2.getPerspectiveTransform(corners,C)
            wr=cv2.warpPerspective(R,Hs,(W,H),flags=cv2.INTER_AREA)
            wm=cv2.warpPerspective(regmask,Hs,(W,H))[...,None]
            # colour match warped ref to frame inside region
            sel=wm[...,0]>0.5
            if sel.sum()>500:
                mu_f=up[sel].mean(0); mu_r=wr[sel].mean(0)
                wr=np.clip(wr.astype(np.float32)+(mu_f-mu_r)*0.8,0,255)
            a=np.clip((t-T0)/(T1-T0),0,1)
            up=(up*(1-wm*a)+wr*(wm*a)).astype(np.uint8)
            log.append((round(t,2),len(gd)))
        else: log.append((round(t,2),0))
    p.stdin.write(up.tobytes()); i+=1
p.stdin.close(); p.wait()
print('frames',i); print('matches sample',log[::12])
