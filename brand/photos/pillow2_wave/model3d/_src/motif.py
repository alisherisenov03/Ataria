from PIL import Image, ImageDraw
import math
S=4; W=440*S
im=Image.new('L',(W,400*S),0); d=ImageDraw.Draw(im)
def bez(p,n=60):
    out=[]
    for i in range(n+1):
        t=i/n; x=y=0
        k=len(p)-1
        for j,(px,py) in enumerate(p):
            c=math.comb(k,j)*(1-t)**(k-j)*t**j; x+=c*px; y+=c*py
        out.append((x*S,y*S))
    return out
def leaf(a,b,c,dd):  # closed shape from two beziers
    d.polygon(bez(a)+bez(b),fill=255)
# central petal (upright, slightly leaning right)
d.polygon(bez([(205,215),(150,170),(165,80),(215,30)])+bez([(215,30),(255,90),(260,170),(205,215)]),fill=255)
# left leaf: crescent, tip upper-left
d.polygon(bez([(150,215),(90,215),(20,200),(30,160)])+bez([(30,160),(60,120),(100,110),(110,100)])+bez([(110,100),(85,150),(110,190),(150,215)]),fill=255)
# right leaf
d.polygon(bez([(280,215),(340,225),(415,215),(405,170)])+bez([(405,170),(380,130),(345,115),(330,100)])+bez([(330,100),(350,150),(320,195),(280,215)]),fill=255)
# stems crossing
for pts in ([(130,205),(180,230),(215,240),(250,300)],[(300,205),(255,235),(215,250),(185,300)],[(205,210),(207,240),(206,270),(205,330)]):
    d.line(bez(pts),fill=255,width=14*S,joint='curve')
im=im.resize((440,400),Image.LANCZOS); im.save('motif_mask.png')
