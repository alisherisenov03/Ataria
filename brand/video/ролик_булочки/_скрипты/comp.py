import cv2,sys
sys.argv=['x'];exec(open('title.py').read())
def rd(p):
    c=cv2.VideoCapture(p);fs=[]
    while True:
        ok,f=c.read()
        if not ok:break
        fs.append(f)
    return fs
O=rd('in.mp4');G=rd('gen30.mp4');print(len(O),len(G))
s=279;e=s+len(G)
out=O[:s]+G+O[e:]
print(len(out))
W=cv2.VideoWriter('comp_v.mp4',cv2.VideoWriter_fourcc(*'mp4v'),30,(720,1280))
for f in out:W.write(proc(f))
W.release()
