exec(open('dtrack2.py').read().split('def track_all')[0])
def feats2(g,q,f_out,f_in=0.0):
    c=q.mean(0);m=np.zeros_like(g)
    cv2.fillPoly(m,[np.int32(c+(q-c)*f_out)],255)
    if f_in>0: cv2.fillPoly(m,[np.int32(c+(q-c)*f_in)],0)
    return sift.detectAndCompute(g,m)
def Amatch(a,b):
    (ka,da),(kb,db)=a,b
    if da is None or db is None or len(da)<6 or len(db)<6: return None,0
    ms=bf.knnMatch(da,db,k=2);good=[m for m,n in ms if m.distance<0.8*n.distance]
    if len(good)<6:return None,len(good)
    s=np.float32([ka[m.queryIdx].pt for m in good]);t=np.float32([kb[m.trainIdx].pt for m in good])
    A,inl=cv2.estimateAffinePartial2D(s,t,method=cv2.RANSAC,ransacReprojThreshold=2.0)
    if A is None:return None,0
    return np.vstack([A,[0,0,1]]),int(inl.sum())
def chain(G,s,k,i,qk):
    step=1 if i>k else -1;q=qk.copy()
    for j in range(k,i,step):
        H,n=Amatch(feats2(G[j-s],q,2.2,0.9),feats2(G[j+step-s],q,2.8))
        if H is None or n<6: return None
        q=cv2.perspectiveTransform(q[None],H)[0]
    return q
def track_all(F):
    Q={}
    for s,e,ks in SHOTS:
        G=[cv2.cvtColor(F[i],cv2.COLOR_BGR2GRAY) for i in range(s,e)]
        for i in range(s,e):
            if i in ks: Q[i]=np.float32(KEYS[i]);continue
            prev=[k for k in ks if k<i];nxt=[k for k in ks if k>i]
            cands=[]
            if prev:
                k=max(prev);q=chain(G,s,k,i,np.float32(KEYS[k]))
                if q is not None: cands.append((q,abs(i-k)))
            if nxt:
                k=min(nxt);q=chain(G,s,k,i,np.float32(KEYS[k]))
                if q is not None: cands.append((q,abs(i-k)))
            if not cands: Q[i]=None
            elif len(cands)==1 or not (prev and nxt): Q[i]=cands[0][0]
            else:
                (q1,d1),(q2,d2)=cands;w=d1/(d1+d2);Q[i]=(1-w)*q1+w*q2
        idx=list(range(s,e));arr=np.array([Q[i] if Q[i] is not None else np.full((4,2),np.nan) for i in idx])
        for c in range(4):
            for d in range(2):
                v=arr[:,c,d];ok=~np.isnan(v);arr[:,c,d]=np.interp(np.arange(len(v)),np.where(ok)[0],v[ok])
        sm=arr.copy()
        for t in range(len(idx)):
            a,b=max(0,t-1),min(len(idx),t+2);sm[t]=arr[a:b].mean(0)
        for t,i in enumerate(idx):Q[i]=sm[t]
    return Q
