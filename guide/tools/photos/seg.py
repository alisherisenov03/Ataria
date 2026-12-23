import sys,glob,numpy as np,cv2,onnxruntime as ort,time
o=ort.SessionOptions();o.intra_op_num_threads=3;o.enable_cpu_mem_arena=False;o.log_severity_level=3
s=ort.InferenceSession('biref.onnx',o,providers=['CPUExecutionProvider']);i=s.get_inputs()[0];print(i.name,i.shape,i.type,flush=True)
for n in sys.argv[1:]:
    t=time.time();a=cv2.imread(glob.glob(f'src/{n}.*')[0])[:,:,::-1];x=cv2.resize(a,(1024,1024),interpolation=cv2.INTER_AREA)/255.;x=((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float16 if '16' in i.type else np.float32)
    y=s.run(None,{i.name:x})[-1].astype(np.float32).squeeze();y=1/(1+np.exp(-y)) if y.min()<-.01 or y.max()>1.01 else y
    m=cv2.resize(y,(a.shape[1],a.shape[0]),interpolation=cv2.INTER_CUBIC).clip(0,1);cv2.imwrite(f'm/{n}.png',(m*255).astype(np.uint8));print(n,round(time.time()-t,1),flush=True)
