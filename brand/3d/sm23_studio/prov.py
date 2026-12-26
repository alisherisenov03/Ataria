import cv2,numpy as np
p=None;d=[];sel=[200,212,224,234,241,250,262,275,288,300,312,325,345,365,400,450];R=[]
for i in range(200,467):
    a=cv2.imread(f'K/a/{i:04d}.png')
    if i in sel: R.append(cv2.resize(a,(360,640),interpolation=3))
    g=cv2.cvtColor(cv2.resize(a,(180,320),interpolation=3),6).astype(float)
    if p is not None:d.append(abs(g-p).mean())
    p=g
d=np.array(d);print('скачки',[j+201 for j in range(2,len(d)-2) if d[j]>1.5*max(d[j-1],d[j+1],.8)],'макс %.1f на %d'%(d.max(),d.argmax()+201));print(np.round(d[::4],1))
cv2.imwrite('q/n1.jpg',np.vstack([np.hstack(R[:5]),np.hstack(R[5:10])]));cv2.imwrite('q/n2.jpg',np.hstack(R[10:16]))
