"""Глубина каждого кадра. python3 glubina.py CLIP.mp4 OUT.npy [ШАГ [СДВИГ [КОНЕЦ]]]"""
import cv2,sys,time,numpy as np,onnxruntime as ort
o=ort.SessionOptions(); o.intra_op_num_threads=4; s=ort.InferenceSession('/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/dep/m.onnx',o); c=cv2.VideoCapture(sys.argv[1]); st=int(sys.argv[3]) if len(sys.argv)>3 else 1; mx=int(sys.argv[4]) if len(sys.argv)>4 else 9999; R=[]; k=0; t=time.time()
while k<mx:
    ok,f=c.read()
    if not ok: break
    if k%st==0:
        x=cv2.cvtColor(cv2.resize(f,(518,924),interpolation=3),4).astype(np.float32)/255; x=((x-[.485,.456,.406])/[.229,.224,.225]).astype(np.float32).transpose(2,0,1)[None]; R.append(s.run(None,{s.get_inputs()[0].name:x})[0][0].astype(np.float32)); print(k,'%.1f c'%(time.time()-t),R[-1].shape,flush=True)
    k+=1
np.save(sys.argv[2],np.array(R).astype(np.float16))
