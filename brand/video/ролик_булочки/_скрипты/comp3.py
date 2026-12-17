import cv2,sys
sys.argv=['x'];exec(open('title.py').read())
m=cv2.flip(m,1)  # title mask in mirrored frame
def rd(p,flip=False):
    c=cv2.VideoCapture(p);fs=[]
    while True:
        ok,f=c.read()
        if not ok:break
        fs.append(cv2.flip(f,1) if flip else f)
    return fs
O=rd('in.mp4',True);G=rd('gen2_disp.mp4');print(len(O),len(G))
s=199;out=O[:s]+G+O[s+len(G):]
print(len(out))
W=cv2.VideoWriter('comp3_v.mp4',cv2.VideoWriter_fourcc(*'mp4v'),30,(720,1280))
for f in out:W.write(proc(f))
W.release()
