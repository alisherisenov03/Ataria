# ATARIA pillow No.1 "Butterfly": implicit solid from the catalogue top/front views (cm) -> mesh npz
import numpy as np,cv2
from scipy.interpolate import splprep,splev
from scipy.ndimage import map_coordinates,gaussian_filter
from skimage.measure import marching_cubes
P=20                                      # raster px per cm for outlines
def outline(left):                        # left half, back centre -> front centre; mirrored
    L=np.array(left,float); R=L[::-1]*[-1,1]; pts=np.vstack([L,R[1:-1] if L[0,0]==0 else R])
    pts=np.vstack([pts,pts[:1]]); t,_=splprep(pts.T,s=1.2,per=True,k=3); x,y=splev(np.linspace(0,1,1500),t); return np.c_[x,y]
def sdf2(poly,ext=(40,30)):
    W,H=ext[0]*2*P,ext[1]*2*P; m=np.zeros((H,W),np.uint8)
    cv2.fillPoly(m,[np.round((poly+[ext[0],ext[1]])*P).astype(np.int32)],1)
    d=cv2.distanceTransform(1-m,cv2.DIST_L2,5)-cv2.distanceTransform(m,cv2.DIST_L2,5); d=cv2.GaussianBlur(d/P,(0,0),5)
    return lambda x,y:map_coordinates(d,[(y+ext[1])*P,(x+ext[0])*P],order=1,mode='nearest')
# upper body = grey panel outline (+0.5 cm of white rim); wide wings at the back (+Y)
U=outline([(0,19.0),(-7,19.9),(-16,20.4),(-26.5,20.6),(-29.2,18.2),(-29.3,14.2),(-25.6,10.2),(-20.8,6.6),(-18.7,2.6),(-19.2,-1.2),(-20.9,-5),(-20.9,-9.4),(-19,-13.4),(-15.5,-15.3),(-11,-15.9),(-7.6,-17.6),(-5,-20.2),(0,-20.5)])
B=outline([(0,20.5),(-5,20.2),(-7.6,17.8),(-11.5,16.2),(-18,16.0),(-25,16.2),(-28.8,13.8),(-30,8),(-30.8,-2),(-31,-10),(-30,-14.8),(-26,-16.9),(-18,-16.4),(-11.5,-16.2),(-7.6,-18),(-5,-20.2),(0,-20.5)])
dU,dB=sdf2(U),sdf2(B)
g=.25; X=np.arange(-34,34.01,g); Y=np.arange(-24,24.01,g); Z=np.arange(-3,17.01,g)
x,y=np.meshgrid(X,Y,indexing='ij'); ax=np.abs(x)
sm=lambda e0,e1,v:(lambda t:t*t*(3-2*t))(np.clip((v-e0)/(e1-e0),0,1))
G=lambda v,c,s:np.exp(-((v-c)/s)**2)
def height(x,y):
    ax=np.abs(x)
    side=sm(2,17,ax)                                   # centre channel -> lobes
    A=lambda c,out,inn,sg:np.exp(-np.where((y-c)*sg>0,np.abs(y-c)/out,np.abs(y-c)/inn)**2.2)     # flat slab towards the outer edge, soft slope towards the button (owner's photos)
    roll=(8.5+2.8*side)*A(13.0,17,12.0,1)+(6.2+3.2*side)*A(-10.5,15,11.5,-1)
    h=np.maximum(roll,0); base=6.6+2.4*side
    h=(h**2.2+(base*.74)**2.2)**(1/2.2)
    for sx in(-1,1):                                   # soft oval pads on the four lobes
        pad=lambda cx,cy,rx,ry,e:np.exp(-(((x-sx*cx)/rx)**2+((y-cy)/ry)**2)**e)                # separate foam pads: flat dome, clear step towards the middle (owner marked the two front ones)
        h=h+1.1*pad(21.5,13.4,9.0,6.6,2.7)+1.5*pad(16.8,-9.0,7.0,6.8,2.9)-.3*pad(14.6,-7.0,10.0,9.0,2.0)
    r=np.hypot(x,y-.4); h=h-1.3*np.exp(-(r/13)**2)-1.8*np.exp(-(r/2.6)**2)-.8*np.exp(-(r/.95)**4)
    return h-.7*sm(26,31,ax)
h=height(x,y); du,db=dU(x,y),dB(x,y)
ledge=4.2-.03*y+4.4*sm(25.5,18,ax)**1.25                    # arm scoop (catalogue / Figma): climbs in one curve from the low outer rim into the tall body
wing=sm(4,8.5,y)*sm(18.5,23,ax)                    # where the wing overhangs with a gap
under=(9.4-3.2*sm(28,19,ax))*wing-40*(1-wing)
shelf=ledge-.3*wing*sm(19,25,ax)
smax=lambda a,b,k:np.logaddexp(a/k,b/k)*k; smin=lambda a,b,k:-smax(-a,-b,k)
# underside (real photo): zip flap along the whole length + tufted button in the centre
rb=np.hypot(x,y-.4); zbot=.95*np.exp(-(rb/1.5)**2)+.07*np.cos(9*np.arctan2(y-.4,x))*np.exp(-((rb-2.2)/1.3)**2)+.4*np.exp(-(rb/7)**2)   # zip itself is a crease in the material; a modelled flap showed as a ragged second line
V=np.empty((len(X),len(Y),len(Z)),np.float32)
for i,z in enumerate(Z):
    tp=np.clip((8.5-z)/8.5,0,1)
    up=smax(smax(du+.25*tp+.38*np.clip(z-1.2,0,9)*sm(17,3,ax)*sm(-4,-17,y)+4.2*tp**1.2*sm(6,13,ax)*sm(4,12,y),z-h,.42),under-z,.6)
    lo=smax(smax(db+1.0*sm(16,9,ax)*sm(1.5,5,z)+.38*np.clip(z-1.2,0,9)*sm(17,3,ax)*sm(-4,-17,y)+.35*np.clip((1.2-z)/1.2,0,1),z-smin(shelf,h-2.6*np.maximum(sm(1,-2.5,du),sm(16,9,ax)),.5),.95),-z,.45)
    V[...,i]=smin(up,smax(lo,-z,.3),1.0)
    V[...,i]=smax(V[...,i],zbot-z,.4)
V=gaussian_filter(V,.9)
v,f,n,_=marching_cubes(V,0,spacing=(g,)*3); v=v+[X[0],Y[0],Z[0]]; f=f[:,::-1]
vx,vy,vz=v.T; H=height(vx,vy)
zb=np.interp(np.abs(vx),[0,4.7,5.4,6.4,7.7,9.8,13.3,18,22,31],[-3,-3,.5,2.6,5.4,7.7,9.2,9.9,10.0,9.6])
edge=dU(vx,vy)
s=vz-np.minimum(zb,H-.8)                              # >0 grey panel, <0 white quilt
inside=edge<-1.6
s=np.where(inside&(vz>H-1.4),np.maximum(s,.6),s)
axv=np.abs(vx); lim=-(edge+.55); q=np.minimum(np.clip((vz-(H-3.2))*2,-3,3),lim); k=sm(6.5,14,axv)*sm(3,4.2,vz); s=np.clip(s,-3,3)*(1-k)+np.clip(q,-3,3)*k      # on top the seam follows the panel outline itself, one clean curve
from scipy.spatial import cKDTree
seg=np.r_[0,np.cumsum(np.hypot(*np.diff(np.roll(B,0,0),axis=0).T))]; u=seg[cKDTree(B).query(v[:,:2])[1]]      # arc length round the pillow, jump hidden under the back grey tongue
fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); vn=np.zeros_like(v)
for k in range(3): np.add.at(vn,f[:,k],fn)
vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-9
if vn[vz>8][:,2].mean()<0: vn=-vn                       # outward
from scipy.sparse import coo_matrix
i0=np.r_[f[:,0],f[:,1],f[:,2]]; i1=np.r_[f[:,1],f[:,2],f[:,0]]; A=coo_matrix((np.ones(len(i0)),(i0,i1)),shape=(len(v),)*2).tocsr(); A=A+A.T; dg=np.asarray(A.sum(1)).ravel()
nzs=np.abs(vn[:,2])
for _ in range(25): nzs=.5*nzs+.5*(A@nzs)/dg
for _ in range(220): s=.5*s+.5*(A@s)/dg                 # one smooth sewn line, no steps
near=np.where(np.abs(s)<1.6)[0]; dn,nn=cKDTree(v).query(v[near],k=48)                    # local plane fit: even mesh spacing no longer shows as a ragged seam
Q=np.concatenate([v[nn]-v[near][:,None],np.ones(nn.shape+(1,))],2); w=np.exp(-(dn/.55)**2)[...,None]; M=np.einsum('nki,nkj->nij',Q*w,Q)+1e-3*np.eye(4); c=np.linalg.solve(M,np.einsum('nki,nk->ni',Q*w,s[nn])[...,None])[...,0]
s[near]=c[:,3]/np.maximum(np.linalg.norm(c[:,:3],axis=1),.25)                               # in cm from the seam: one even groove
nzs=np.maximum(nzs,sm(2.6,4.6,-dB(vx,vy))*(vz>2))              # deep inside the scoop use the flat quilt, the arc-length one breaks there
down=((vn[:,2]<-.3)&(vz<3.2))|((np.hypot(vx,vy-.4)<3)&(vn[:,2]<.1))                             # underside: all white, zip flap along the middle
s=np.minimum(s,(vz-.55)*1.5); s=np.where(down,-.8,s)
from scipy.sparse.csgraph import connected_components
for sg in (1,-1):                                       # drop stray specks of the wrong colour
    m=np.where(s*sg>0)[0]; n_,lab=connected_components(A[m][:,m]); cnt=np.bincount(lab); bad=m[cnt[lab]<400]; s[bad]=-sg*.8; print('specks',len(bad))
cavg=np.clip(gaussian_filter(h,1.5/g)-h,0,1.2)/1.2; cav=map_coordinates(gaussian_filter(cavg,1.2),[(vx-X[0])/g,(vy-Y[0])/g],order=1)*sm(3.5,5.5,vz)      # soft contact shade in the hollows round the pads
np.savez_compressed('pillow1_mesh.npz',cav=cav.astype(np.float32),eb=(-dB(vx,vy)).astype(np.float32),u=u.astype(np.float32),nz=nzs.astype(np.float32),zp=np.where(down&(np.hypot(vx,vy-.4)>1),vy,9).astype(np.float32),v=v.astype(np.float32),f=f.astype(np.int32),s=s.astype(np.float32))
print(len(v),len(f),'size',np.ptp(v,0).round(1),'front roll',round(float(H[(vy<-6)].max()),1),'back roll',round(float(H[(vy>6)].max()),1))
