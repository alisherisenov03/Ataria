import numpy as np, cv2
from PIL import Image
mot=cv2.imread('motif_mask.png',0).astype(np.float32)/255
def gauss_dots(N, pitch, r, diag=True):
    yy,xx=np.mgrid[0:N,0:N].astype(np.float32)
    # dots on grid, odd rows offset (diagonal rows)
    row=np.floor(yy/pitch); off=(row%2)*pitch/2 if diag else 0
    dx=((xx-off)%pitch)-pitch/2; dy=(yy%pitch)-pitch/2
    return np.exp(-(dx**2+dy**2)/(2*r*r))
def place_motifs(N, cm, positions, size_cm, rot=0):
    m=np.zeros((N,N),np.float32); px=N/cm
    s=int(size_cm*px); mm=cv2.resize(mot,(s,int(s*mot.shape[0]/mot.shape[1])))
    if rot: mm=cv2.rotate(mm,rot)
    for (cx,cy) in positions:
        x0=int(cx*px-mm.shape[1]/2); y0=int(cy*px-mm.shape[0]/2)
        for ox in (-N,0,N):
            for oy in (-N,0,N):
                a,b=max(0,x0+ox),max(0,y0+oy); c,d=min(N,x0+ox+mm.shape[1]),min(N,y0+oy+mm.shape[0])
                if c>a and d>b: m[b:d,a:c]=np.maximum(m[b:d,a:c],mm[b-(y0+oy):d-(y0+oy),a-(x0+ox):c-(x0+ox)])
    return m
def build(name,N,cm,pitch_cm,dot_r,amp,motifs,msize,hatch=True,rot=0):
    px=N/cm
    dots=gauss_dots(N,pitch_cm*px,dot_r*px)
    m=place_motifs(N,cm,motifs,msize,rot) if motifs else np.zeros((N,N),np.float32)
    m=cv2.GaussianBlur(m,(0,0),1.2)
    yy,xx=np.mgrid[0:N,0:N]
    h=np.sin((xx+yy)*2*np.pi/(0.09*px))*0.5+0.5   # jacquard hatch
    knit=np.random.RandomState(1).rand(N,N).astype(np.float32); knit=cv2.GaussianBlur(knit,(0,0),1.0)
    bump=dots*(1-m)*amp + m*(0.35+0.25*h)*0.9 + knit*0.12
    bump=(bump-bump.min())/(bump.max()-bump.min())
    cv2.imwrite(name+'_bump.png',(bump*255).astype(np.uint8))
    base=np.array([243,242,238],np.float32)
    col=np.ones((N,N,3),np.float32)*base
    col+= (dots*(1-m))[...,None]*6
    col-= m[...,None]*np.array([16,16,14]) + (m*h)[...,None]*6
    col-= (knit[...,None]-0.5)*6
    Image.fromarray(np.clip(col,0,255).astype(np.uint8)).save(name+'_col.png')
# wrap (top/long sides/bottom): tile 24x24 cm, raised dots pitch 0.5cm
build('wrap',2048,24,0.50,0.085,1.0,[(6,7),(18,19)],5.0)
# end faces: finer flatter dots, one motif
build('end',2048,24,0.32,0.05,0.45,[(6,19)],4.5)
# label: black with white logo vertical
lg=cv2.imread('/home/user/Ataria/brand/photos/pillow1_silk/ataria_label_logo.jpg',0)
lg=cv2.rotate(lg,cv2.ROTATE_90_COUNTERCLOCKWISE)
H,W=880,400; lab=np.full((H,W),14,np.uint8)
lw=int(W*0.62); lh=int(lw*lg.shape[0]/lg.shape[1])
if lh>H*0.75: lh=int(H*0.75); lw=int(lh*lg.shape[1]/lg.shape[0])
l=cv2.resize(lg,(lw,lh),interpolation=cv2.INTER_AREA)
oy=(H-lh)//2; ox=(W-lw)//2
lab[oy:oy+lh,ox:ox+lw]=np.maximum(lab[oy:oy+lh,ox:ox+lw],(l.astype(np.float32)*0.82).astype(np.uint8))
n=np.random.RandomState(2).rand(H,W)*8
cv2.imwrite('label.png',np.clip(lab+n,0,255).astype(np.uint8))
