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
    roll=(8.6+3.2*side)*G(y,14.5,8.2)+(6.6+2.9*side)*G(y,-11.5,8.0)
    h=np.maximum(roll,0); base=5.6+2.0*side
    h=(h**5+base**5)**.2
    for sx in(-1,1):                                   # soft oval pads on the four lobes
        h=h+1.25*np.exp(-(((x-sx*20.3)/6.6)**2+((y-13.9)/4.9)**2)**2.2)+1.15*np.exp(-(((x-sx*13.6)/5.4)**2+((y+9.8)/4.6)**2)**2.2)
    r=np.hypot(x,y-.4); h=h-1.0*np.exp(-(r/7.5)**2)-1.6*np.exp(-(r/2.3)**2)-.8*np.exp(-(r/.95)**4)
    return h-1.6*sm(27,30.5,ax)
h=height(x,y); du,db=dU(x,y),dB(x,y)
ledge=3.9+3.3*sm(31,17,ax)                    # arm scoop (catalogue / Figma): climbs in one curve from the low outer rim into the tall body
wing=sm(3,9,y)*sm(20,25.5,ax)                    # where the wing overhangs with a gap
under=(8.4-3.6*sm(30,20,ax))*wing-40*(1-wing)
shelf=ledge-.3*wing*sm(19,25,ax)
smax=lambda a,b,k:np.logaddexp(a/k,b/k)*k; smin=lambda a,b,k:-smax(-a,-b,k)
# underside (real photo): zip flap along the whole length + tufted button in the centre
rb=np.hypot(x,y-.4); zbot=.95*np.exp(-(rb/1.5)**2)+.07*np.cos(9*np.arctan2(y-.4,x))*np.exp(-((rb-2.2)/1.3)**2)+.4*np.exp(-(rb/7)**2)-.6*sm(-1.5,-.9,y)*sm(1.9,.9,y)*sm(0,3,rb)
V=np.empty((len(X),len(Y),len(Z)),np.float32)
for i,z in enumerate(Z):
    tp=np.clip((8.5-z)/8.5,0,1)
    up=smax(smax(du+.25*tp+4.2*tp**1.2*sm(6,13,ax)*sm(4,12,y),z-h,.75),under-z,.9)
    lo=smax(smax(db+.35*np.clip((1.2-z)/1.2,0,1),z-np.minimum(shelf,h),.95),-z,.45)
    V[...,i]=smin(up,smax(lo,-z,.3),1.15)
    V[...,i]=smax(V[...,i],zbot-z,.4)
V=gaussian_filter(V,1.2)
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
e1,e2=v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]; s1,s2=s[f[:,1]]-s[f[:,0]],s[f[:,2]]-s[f[:,0]]; aa,bb,cc=(e1*e1).sum(1),(e1*e2).sum(1),(e2*e2).sum(1); D=np.maximum(aa*cc-bb*bb,1e-7)
gr=np.sqrt(np.maximum((cc*s1*s1-2*bb*s1*s2+aa*s2*s2)/D,0)); gv=np.bincount(f.ravel(),np.repeat(np.minimum(gr,6),3),len(v))/np.maximum(np.bincount(f.ravel(),minlength=len(v)),1)
for _ in range(40): gv=.5*gv+.5*(A@gv)/dg
s=s/np.maximum(gv,.12)                                  # now in cm from the seam, so the sewn groove has one even width
nzs=np.maximum(nzs,sm(2.6,4.6,-dB(vx,vy))*(vz>2))              # deep inside the scoop use the flat quilt, the arc-length one breaks there
down=((vn[:,2]<-.3)&(vz<3.2))|((np.hypot(vx,vy-.4)<3)&(vn[:,2]<.1))                             # underside: all white, zip flap along the middle
s=np.minimum(s,(vz-.55)*1.5); s=np.where(down,-.8,s)
np.savez_compressed('pillow1_mesh.npz',u=u.astype(np.float32),nz=nzs.astype(np.float32),zp=np.where(down&(np.hypot(vx,vy-.4)>1),vy,9).astype(np.float32),v=v.astype(np.float32),f=f.astype(np.int32),s=s.astype(np.float32))
print(len(v),len(f),'size',np.ptp(v,0).round(1),'front roll',round(float(H[(vy<-6)].max()),1),'back roll',round(float(H[(vy>6)].max()),1))
