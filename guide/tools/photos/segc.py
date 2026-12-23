import sys,glob,numpy as np,cv2,onnxruntime as ort
o=ort.SessionOptions();o.intra_op_num_threads=4;o.enable_cpu_mem_arena=False;o.log_severity_level=3
n,k,*b=sys.argv[1:];b=list(map(float,b));a=cv2.imread(glob.glob(f'src/{n}.*')[0]);H,W=a.shape[:2];x0,y0,x1,y1=int(b[0]*W),int(b[1]*H),int(b[2]*W),int(b[3]*H);c=a[y0:y1,x0:x1,::-1]
s=ort.InferenceSession('biref.onnx',o,providers=['CPUExecutionProvider']);x=cv2.resize(c,(1024,1024),interpolation=cv2.INTER_AREA)/255.;x=((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float32)
y=s.run(None,{s.get_inputs()[0].name:x})[-1].astype(np.float32).squeeze();y=1/(1+np.exp(-y)) if y.min()<-.01 or y.max()>1.01 else y
m=np.zeros((H,W),np.uint8);m[y0:y1,x0:x1]=(cv2.resize(y,(x1-x0,y1-y0)).clip(0,1)*255).astype(np.uint8);cv2.imwrite(f'm/{n}_{k}.png',m);print(n,k)
