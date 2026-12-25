# distance to the real sewn edge (3d) + nearest seam point: gathers become a function of the seam point, so they run across the seam and never leave marks on the body
import numpy as np
from scipy.spatial import cKDTree
q=np.load('pillow1_mesh.npz'); v,f,s=q['v'],q['f'],q['s']
e=np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]; a,b=s[e[:,0]],s[e[:,1]]; k=(a>0)!=(b>0); a,b,e=a[k],b[k],e[k]; w=(a/(a-b))[:,None]; P=v[e[:,0]]*(1-w)+v[e[:,1]]*w
d,_=cKDTree(P).query(v); T=cKDTree(P); dd,i=T.query(v,k=24); sp=P[i].mean(1)
np.savez_compressed('silk_seams.npz',d=d.astype(np.float32),sp=sp.astype(np.float32)); print(len(P),d.max(),np.percentile(d,[5,25,50]))
