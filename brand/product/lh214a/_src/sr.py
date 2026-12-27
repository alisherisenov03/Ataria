import sys,cv2,numpy as np,onnxruntime as ort
so=ort.SessionOptions();so.intra_op_num_threads=4
S=ort.InferenceSession(sys.argv[1],so);n=S.get_inputs()[0];print(n.name,n.shape,flush=True)
def up(im,T=128,p=12):   # im BGR uint8 -> x4
    h,w=im.shape[:2];st=T-2*p;I=cv2.copyMakeBorder(im,p,T,p,T,cv2.BORDER_REFLECT_101).astype(np.float32)[...,::-1]/255;O=np.zeros((h*4+T*4,w*4+T*4,3),np.float32)
    for y in range(0,h,st):
        for x in range(0,w,st):
            r=S.run(None,{n.name:I[y:y+T,x:x+T].transpose(2,0,1)[None].copy()})[0][0].transpose(1,2,0);k=r.shape[0]//T
            O[y*4:(y+st)*4,x*4:(x+st)*4]=r[p*k:(T-p)*k,p*k:(T-p)*k] if k==4 else 0
    return np.clip(O[:h*4,:w*4]*255,0,255).astype(np.uint8)[...,::-1]
for a in sys.argv[2:]:
    f,o=a.split(':');im=cv2.imread(f,-1)
    if im.ndim==3 and im.shape[2]==4:
        al=im[...,3];c=im[...,:3].astype(np.float32);k=(al>200).astype(np.uint8);c8=cv2.inpaint(im[...,:3],((al<200)&(cv2.dilate(k,np.ones((9,9)))>0)).astype(np.uint8),3,cv2.INPAINT_TELEA)
        r=up(c8);A=cv2.resize(al,(r.shape[1],r.shape[0]),interpolation=cv2.INTER_CUBIC);A=cv2.GaussianBlur(A,(0,0),2.2).astype(np.float32);A=np.clip((A-110)/60,0,1)*255
        r=np.dstack([r,A.astype(np.uint8)])
    else: r=up(im[...,:3])
    cv2.imwrite(o,r);print(o,r.shape,flush=True)
