import cv2,numpy as np,sys
from PIL import Image,ImageDraw,ImageFont
F='/home/user/Ataria/brand/product/sm23/kaspi_cards/v4_новый_год/_src/fonts/'
mn=cv2.imread('mn.png',0)
m=np.zeros_like(mn); r=mn[340:400,240:480]; m[340:400,240:480]=(r>95).astype(np.uint8)*255
m=cv2.dilate(m,np.ones((3,3),np.uint8),iterations=3)
cv2.imwrite('tmask.png',m)
fi=ImageFont.truetype(F+'CormorantG-MediumItalic.ttf',21)
fr=ImageFont.truetype(F+'CormorantG-SemiBold.ttf',22)
def overlay():
    L=Image.new('RGBA',(720,1280),(0,0,0,0));d=ImageDraw.Draw(L)
    for txt,f,y in [('нежные, как облако',fi,352),('мраморные булочки с корицей',fr,371)]:
        w=d.textlength(txt,font=f); d.text((360-w/2,y),txt,font=f,fill=(255,255,255,235))
    return np.array(L)
OV=overlay(); a=OV[...,3:4]/255.0; col=OV[...,2::-1].astype(float)
def proc(f):
    f=cv2.inpaint(f,m,4,cv2.INPAINT_TELEA)
    return (f*(1-a)+col*a).astype(np.uint8)
if __name__=='__main__' and len(sys.argv)>2:
    src,dst=sys.argv[1],sys.argv[2]
    cap=cv2.VideoCapture(src);W=cv2.VideoWriter(dst,cv2.VideoWriter_fourcc(*'mp4v'),30,(720,1280))
    while True:
        ok,f=cap.read()
        if not ok:break
        W.write(proc(f))
    W.release()
