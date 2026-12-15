import cv2,numpy as np,sys
S='/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
# target button centers (x,y,r) left->right, measured on AI image
T={1:[(2787,2555,21),(2835,2592,21),(2880,2630,21)],
   3:[(2611,2512,25),(2679,2507,25),(2747,2502,26)],
   4:[(2566,2891,21),(2622,2891,21),(2680,2889,20)],
   5:[(2796,2749,17),(2842,2744,17),(2889,2737,17)],
   6:[(2821,2780,18),(2866,2774,17),(2911,2767,17)]}
R=[(160,514,22),(212,518,20),(260,518,21)]   # ref 24: TIME, +, -
ref=cv2.imread('/home/user/Ataria/brand/product/sm23/refs/24_display_on_0030.jpg').astype(np.float32)
rg=ref.mean(2); glass=np.median(rg[500:535,105:135])
ang_r=np.degrees(np.arctan2(R[2][1]-R[0][1],R[2][0]-R[0][0]))
for k in map(int,sys.argv[1:]):
    im=cv2.imread(f'fix/{k}.png'); H,W=im.shape[:2]; t=T[k]
    g=im.astype(np.float32).mean(2)
    em=np.zeros((H,W),np.uint8)
    for x,y,r in t:
        c=np.zeros((H,W),np.uint8); cv2.circle(c,(x,y),int(r*1.35),255,-1)
        med=np.median(g[c>0]); em|=(((g>med+18)&(c>0))*255).astype(np.uint8)
    em=cv2.dilate(em,np.ones((5,5),np.uint8),iterations=2)
    out=cv2.inpaint(im,em,9,cv2.INPAINT_TELEA).astype(np.float32)
    ang_t=np.degrees(np.arctan2(t[2][1]-t[0][1],t[2][0]-t[0][0]))
    sc=np.mean([q[2] for q in t])/np.mean([q[2] for q in R])
    for (x,y,r),(rx,ry,rr) in zip(t,R):
        M=cv2.getRotationMatrix2D((rx,ry),-(ang_t-ang_r),sc); M[0,2]+=x-rx; M[1,2]+=y-ry
        wr=cv2.warpAffine(ref,M,(W,H),flags=cv2.INTER_CUBIC)
        rm=np.zeros(rg.shape,np.float32); cv2.circle(rm,(rx,ry),int(rr*1.18),1,-1)
        wm=cv2.warpAffine(rm,M,(W,H))
        a=np.clip((wr.mean(2)-glass-12)/90,0,1)*wm
        out=out*(1-a[...,None])+np.clip(wr*1.08,0,255)*a[...,None]
    out=np.clip(out,0,255).astype(np.uint8); cv2.imwrite(f'fix/{k}.png',out)
