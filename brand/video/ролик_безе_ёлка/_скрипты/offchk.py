import cv2,numpy as np,sys
exec(open(sys.argv[4] if len(sys.argv)>4 else 'detail5.py').read().split("cap=cv2.VideoCapture('take6.mp4')")[0].replace('OUT=sys.argv[1]; ',''))
OUTV=sys.argv[1]; a0,a1=int(sys.argv[2]),int(sys.argv[3])
capR=cv2.VideoCapture('take6.mp4'); capO=cv2.VideoCapture(OUTV)
for i in range(361):
  okr,fr_=capR.read(); oko,fo=capO.read()
  if a0<=i<=a1:
    up=cv2.resize(fr_,(W,H),interpolation=cv2.INTER_LANCZOS4)
    Hs=cv2.getPerspectiveTransform(src,np.float32(HEAD[i]).reshape(4,2))
    row=[round(i/24,2)]
    for pt in ((1030,962),(1340,1170)):
      x,y=cv2.perspectiveTransform(np.float32([[pt]]),Hs)[0,0].astype(int)
      a=cv2.cvtColor(up[y-60:y+60,x-110:x+110],cv2.COLOR_BGR2GRAY).astype(np.float32)
      b=cv2.cvtColor(fo[y-60:y+60,x-110:x+110],cv2.COLOR_BGR2GRAY).astype(np.float32)
      (dx,dy),r=cv2.phaseCorrelate(a,b); row+=[round(dx,1),round(dy,1)]
    print(row)
