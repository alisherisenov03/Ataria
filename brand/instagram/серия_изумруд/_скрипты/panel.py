import cv2,numpy as np,sys
sys.path.insert(0,'_скрипты'); from find_bezel import bezel
S='/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
ref=cv2.imread('/home/user/Ataria/brand/product/sm23/refs/24_display_on_0030.jpg')
RQ=bezel(ref,220,465,160)
rg=cv2.cvtColor(ref,cv2.COLOR_BGR2GRAY).astype(np.float32)
bg=cv2.medianBlur(ref,21).astype(np.float32).mean(2)
line=np.clip((rg-bg-6)/40,0,1)
pmask=np.zeros(rg.shape,np.float32); cv2.rectangle(pmask,(120,68),(300,298),1,-1)
line*=pmask                                   # pill line-art alpha
smask=np.zeros(rg.shape,np.uint8)
scr=np.int32([[RQ[0][0]+12,RQ[0][1]+12],[RQ[1][0]-12,RQ[1][1]+12],[RQ[2][0]-14,RQ[2][1]-12],[RQ[3][0]+12,RQ[3][1]-12]])
cv2.fillPoly(smask,[scr],255); smask=cv2.GaussianBlur(smask.astype(np.float32)/255,(0,0),2)
erase=np.zeros(rg.shape,np.uint8); cv2.rectangle(erase,(60,20),(380,330),255,-1)
pos={1:(2849,2506),3:(2985,2360),4:(2620,2834),5:(2838,2690),6:(2849,2719)}
def run(k):
    im=cv2.imread(f'work/{k}.png'); H,W=im.shape[:2]; x,y=pos[k]
    TQ=bezel(im,x,y,260)
    if k==3: TQ=np.float32([[2893,2237],[3146,2300],[3046,2520],[2813,2453]])
    M=cv2.getPerspectiveTransform(RQ,TQ)
    if k==3:
        # pills follow the tilted head plane: map ref pill ends to the AI pill ends
        A=cv2.getAffineTransform(np.float32([[130,100],[290,100],[130,260]]),np.float32([[3127,1953],[3284,1987],[3020,2137]])); M=np.vstack([A,[0,0,1]])
    wl=cv2.warpPerspective(line,M,(W,H),flags=cv2.INTER_CUBIC)
    ws=cv2.warpPerspective(smask,M,(W,H))
    wr=cv2.warpPerspective(ref,M,(W,H),flags=cv2.INTER_CUBIC).astype(np.float32)
    we=cv2.warpPerspective(erase,M,(W,H))
    # erase AI pill lines in erase zone (above screen)
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)
    lb=cv2.medianBlur(im,31).astype(np.float32).mean(2)
    bright=((g-lb)>14)&(we>0)&(ws<0.05)
    # exclude bezel (silver) from erasing
    hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
    bz=np.zeros((H,W),np.uint8); cv2.fillPoly(bz,[TQ.astype(np.int32)],255); bz=cv2.dilate(bz,np.ones((25,25),np.uint8))
    bright&=(bz==0)
    em=cv2.dilate(bright.astype(np.uint8)*255,np.ones((5,5),np.uint8),iterations=2)
    out=cv2.inpaint(im,em,9,cv2.INPAINT_TELEA).astype(np.float32)
    # screen: paste ref screen
    # pills: light grey line art, tone matched to body brightness
    col=np.array([205,205,208],np.float32)
    al=np.clip(wl*0.85,0,1)[...,None]
    out=out*(1-al)+col*al
    out=np.clip(out,0,255).astype(np.uint8)
    cv2.imwrite(f'fix/{k}.png',out)
    q=TQ.mean(0).astype(int); c0=out[q[1]-700:q[1]+300,q[0]-500:q[0]+500]
    return cv2.resize(c0,(400,400))
import os; os.makedirs('fix',exist_ok=True)
cv2.imwrite(S+'panels.jpg',np.hstack([run(k) for k in map(int,sys.argv[1:])]))
