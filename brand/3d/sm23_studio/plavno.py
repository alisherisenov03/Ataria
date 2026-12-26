"""Плавный проход камеры: растягиваем время там, где камера едет быстро. python3 plavno.py КЛИП pan.npy ПАПКА [V=11]"""
import sys,os,cv2,numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.ndimage import gaussian_filter1d as G
CL,PN,OUT=sys.argv[1:4]; V=float(os.environ.get('V',11)); cv2.setNumThreads(1)
def rd():
    c=cv2.VideoCapture(CL);L=[]
    while 1:
        k,a=c.read()
        if not k:return L
        L.append(a)
v=np.load(PN)[:,0].copy(); K=np.arange(1,len(v)+1); s=np.where((K>=160)&(K<=224),np.abs(v),0); s=G(s,3.5); inv=np.sqrt(1+(s/V)**2)   # сколько новых кадров на один старый
cum=np.concatenate([[0],np.cumsum(inv)]); M=int(cum[-1]); KM=np.interp(np.arange(M+1),cum,np.arange(len(cum)))
L=rd()
SES=None
def mid(a,b,t,d):
    """камера двигалась ровным сдвигом d: кладём оба кадра на общее полотно, модель RIFE дорисовывает только движение людей"""
    global SES
    if SES is None:
        import onnxruntime as ort; so=ort.SessionOptions(); so.intra_op_num_threads=2; SES=ort.InferenceSession(os.environ['RIFE'],so,providers=['CPUExecutionProvider'])
    h,w=a.shape[:2]; W=int(np.ceil((w+2*(abs(d)+2))/64)*64); P=(W-w)//2; one_=np.ones((h,w),np.float32); F=lambda o:np.float32([[1,0,P+o],[0,1,0]])
    put=lambda q,o:cv2.warpAffine(q,F(o),(W,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    msk=lambda o:cv2.GaussianBlur(cv2.erode(cv2.warpAffine(one_,F(o),(W,h)),np.ones((1,7))),(5,1),0)[...,None]
    A,B=put(a,0),put(b,-d); ma,mb=msk(0),msk(-d); A,B=A*ma+B*(1-ma),B*mb+A*(1-mb)
    T=lambda q:np.clip(q[...,::-1]/255,0,1).transpose(2,0,1)[None].astype(np.float32); n=[i.name for i in SES.get_inputs()]
    M=SES.run(None,{n[0]:T(A),n[1]:T(B),n[2]:np.array([t],np.float32)})[0][0].transpose(1,2,0)[...,::-1]*255
    return np.clip(cv2.warpAffine(M.astype(np.float32),np.float32([[1,0,-P+t*d],[0,1,0]]),(w,h),flags=cv2.INTER_CUBIC,borderMode=1),0,255).astype(np.uint8)
def one(j):
    k=KM[j]; i=int(k); t=k-i
    if t<.03 or i+1>=len(L): o=L[min(i,len(L)-1)]
    elif t>.97: o=L[i+1]
    else: o=mid(L[i],L[i+1],t,np.load(PN)[i,0])
    cv2.imwrite(f'{OUT}/{j:04d}.png',o,[16,1]); return j
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); np.save(OUT+'/km.npy',KM); sp=np.gradient(KM)*np.interp(KM,K,np.abs(G(v,1.5))); print('кадров',len(L),'->',M+1,'пик скорости',sp[150:].max().round(1),'проход с',np.argmax(sp>4),'медленнее всего',np.gradient(KM).min().round(2))
    J=[int(q) for q in os.environ['F'].split(',')] if 'F' in os.environ else range(M+1)
    with ProcessPoolExecutor(2) as p: list(p.map(one,J,chunksize=2))
