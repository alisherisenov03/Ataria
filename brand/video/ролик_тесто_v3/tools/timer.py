import sys, numpy as np, subprocess
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
src, dst, tswitch = sys.argv[1], sys.argv[2], float(sys.argv[3])
T1=sys.argv[4] if len(sys.argv)>4 else '00:30'; T2=sys.argv[5] if len(sys.argv)>5 else '01:00'; ONLY=len(sys.argv)>6
W,H,FPS=720,1280,24
raw=subprocess.run(['ffmpeg','-v','error','-i',src,'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
fr=np.frombuffer(raw,np.uint8).reshape(-1,H,W,3)
# 7-seg: segments a b c d e f g
SEG={'0':'abcdef','1':'bc','3':'abcdg','2':'abdeg'}
def hexseg(x1,y1,x2,y2,t):
    if y1==y2:  # horizontal
        return [(x1,y1),(x1+t/2,y1-t/2),(x2-t/2,y1-t/2),(x2,y1),(x2-t/2,y1+t/2),(x1+t/2,y1+t/2)]
    return [(x1,y1),(x1+t/2,y1+t/2),(x1+t/2,y2-t/2),(x1,y2),(x1-t/2,y2-t/2),(x1-t/2,y1+t/2)]
def digit(d,x,y,w,h,t):
    g=t*0.35; m=y+h/2
    P={'a':hexseg(x+g,y,x+w-g,y,t),'g':hexseg(x+g,m,x+w-g,m,t),'d':hexseg(x+g,y+h,x+w-g,y+h,t),
       'f':hexseg(x,y+g,x,m-g,t),'b':hexseg(x+w,y+g,x+w,m-g,t),'e':hexseg(x,m+g,x,y+h-g,t),'c':hexseg(x+w,m+g,x+w,y+h-g,t)}
    sl=0.07
    return [[(px+(y+h-py)*sl,py) for px,py in P[s]] for s in SEG[d]]
boxes=[]
for f in fr:
    r,g,b=[f[...,i].astype(int) for i in range(3)]
    m=(b>140)&(b-r>70)&(b-g>20)
    lab,n=ndimage.label(m)
    if n==0: boxes.append(None); continue
    sizes=ndimage.sum(m,lab,range(1,n+1)); k=np.argmax(sizes)+1
    ys,xs=np.where(lab==k); boxes.append([xs.min(),ys.min(),xs.max(),ys.max()])
B=np.array([b if b else [np.nan]*4 for b in boxes],float)
# fill + smooth
for i in range(4):
    c=B[:,i]; idx=np.arange(len(c)); ok=~np.isnan(c); B[:,i]=np.interp(idx,idx[ok],c[ok])
    B[:,i]=ndimage.uniform_filter1d(B[:,i],7)
out=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',dst],stdin=subprocess.PIPE)
for i,f in enumerate(fr):
    x0,y0,x1,y1=B[i]; w=x1-x0; h=y1-y0
    txt=T1 if i/FPS<tswitch else T2
    if ONLY and boxes[i] is None: out.stdin.write(f.tobytes()); continue
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    # screen base: deep LCD blue
    d.rounded_rectangle([x0+1,y0+1,x1-1,y1-1],radius=2,fill=(88,94,232,255))
    dw=w*0.86/5.6; dh=min(h*0.72,dw*1.85); t=max(2.0,dh*0.09); cw=dw*0.3; gap=dw*0.35
    total=4*dw+3*gap+cw+gap*0.5; xs=x0+(w-total)/2; yy=y0+(h-dh)/2
    k=0
    for ch in txt:
        if ch==':':
            cx=xs+cw*0.5+dh*0.04; r_=t*0.6
            for cy in (yy+dh*0.33,yy+dh*0.67): d.ellipse([cx-r_,cy-r_,cx+r_,cy+r_],fill=(185,235,255,255))
            xs+=cw+gap*0.5; continue
        for poly in digit(ch,xs,yy,dw,dh,t): d.polygon(poly,fill=(185,235,255,255))
        xs+=dw+gap
    dig=Image.new('RGBA',(W,H),(0,0,0,0)); dig.paste(lay,(0,0),lay); 
    glow=lay.filter(ImageFilter.GaussianBlur(4))
    base=Image.fromarray(f).convert('RGBA')
    base.alpha_composite(glow); base.alpha_composite(lay)
    # keep finger on top: restore skin pixels inside the screen
    arr=np.array(base.convert('RGB')); orig=f
    skin=(orig[...,0].astype(int)-orig[...,2]>25)&(orig[...,0]>90)
    arr[skin]=orig[skin]
    out.stdin.write(arr.tobytes())
out.stdin.close(); out.wait(); print('done',len(fr))
