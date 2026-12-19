import cv2,numpy as np
KEYS={81:[[563,698],[608,738],[583,765],[533,728]],112:[[462,713],[528,713],[528,765],[462,765]],100:[[495,697],[556,710],[547,752],[486,741]],125:[[461,712],[527,712],[527,762],[461,762]],
      140:[[593,641],[672,640],[670,706],[594,709]],190:[[479,701],[544,701],[544,752],[480,752]],
      290:[[536,582],[592,566],[588,625],[535,640]]}
SHOTS=[(80,94,[81]),(94,130,[100,112,125]),(130,150,[140]),(170,209,[190]),(286,314,[290])]
def rd(p):
    c=cv2.VideoCapture(p);fs=[]
    while True:
        ok,f=c.read()
        if not ok:break
        fs.append(f)
    return fs
sift=cv2.SIFT_create(3000);bf=cv2.BFMatcher()
def feats(g,q,pad,excl=True):
    m=np.zeros_like(g);x0,y0=np.int32(q.min(0))-pad;x1,y1=np.int32(q.max(0))+pad
    m[max(0,y0):y1,max(0,x0):x1]=255
    if excl: cv2.fillPoly(m,[np.int32(q)],0)
    return sift.detectAndCompute(g,m)
def Hmatch(a,b):
    (ka,da),(kb,db)=a,b
    if da is None or db is None or len(da)<8 or len(db)<8: return None,0
    ms=bf.knnMatch(da,db,k=2);good=[m for m,n in ms if m.distance<0.75*n.distance]
    if len(good)<10:return None,len(good)
    s=np.float32([ka[m.queryIdx].pt for m in good]);t=np.float32([kb[m.trainIdx].pt for m in good])
    H,inl=cv2.findHomography(s,t,cv2.RANSAC,2.5)
    return H,(int(inl.sum()) if inl is not None else 0)
def track_all(F):
    Q={}
    for s,e,ks in SHOTS:
        G=[cv2.cvtColor(F[i],cv2.COLOR_BGR2GRAY) for i in range(s,e)]
        for i in range(s,e):
            k=min(ks,key=lambda k:abs(k-i)); qk=np.float32(KEYS[k])
            if i==k: Q[i]=qk;continue
            # цепочка от ключевого кадра к i (кадр-за-кадром, надёжно)
            step=1 if i>k else -1;q=qk.copy();ok_all=True
            for j in range(k,i,step):
                a=feats(G[j-s],q,90);pq=q
                b=feats(G[j+step-s],q,140,excl=False)
                H,n=Hmatch(a,b)
                if H is None or n<12: ok_all=False;break
                q=cv2.perspectiveTransform(q[None],H)[0]
            Q[i]=q if ok_all else None
        # заполнить пропуски и сгладить
        idx=list(range(s,e));arr=np.array([Q[i] if Q[i] is not None else np.full((4,2),np.nan) for i in idx])
        for c in range(4):
            for d in range(2):
                v=arr[:,c,d];ok=~np.isnan(v)
                arr[:,c,d]=np.interp(np.arange(len(v)),np.where(ok)[0],v[ok])
        sm=arr.copy()
        for t in range(len(idx)):
            a,b=max(0,t-2),min(len(idx),t+3);sm[t]=arr[a:b].mean(0)
        for t,i in enumerate(idx):Q[i]=sm[t]
        print('shot',s,e,'missing',sum(1 for i in idx if Q[i] is None))
    return Q
