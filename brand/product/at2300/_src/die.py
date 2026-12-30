import fitz
from PIL import Image,ImageDraw,ImageFilter
q=2.0 # px/мм
d=fitz.open('in/d.pdf')[0];pm=d.get_pixmap(matrix=fitz.Matrix(q*25.4/72,q*25.4/72));R=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
from PIL import ImageOps
w,h=R.size;ov=ImageOps.invert(R.convert('L')).point(lambda v:min(255,v*3))
fl=R.convert('L').point(lambda v:255 if v>250 else 0).filter(ImageFilter.MinFilter(9)).convert('RGB');ImageDraw.floodfill(fl,(w-3,3),(255,0,0));ImageDraw.floodfill(fl,(3,3),(255,0,0));ImageDraw.floodfill(fl,(3,h-3),(255,0,0))
for x,y in((880,820),(1130,830),(1550,830),(556,825),(1200,60),(1200,200),(230,800)):
    ImageDraw.floodfill(fl,(int(x*q),int(y*q)),(255,0,0))
m=Image.new('L',(w,h),255);fp=fl.load();mp=m.load()
for y in range(h):
    for x in range(w):
        if fp[x,y]==(255,0,0): mp[x,y]=0
m=m.filter(ImageFilter.MinFilter(9));ImageDraw.Draw(m).rectangle((1075*q,60*q,w,170*q),fill=0)
P=dict(sideL=(43.8,288.8,249,381),front=(292.7,288.8,529,381),sideR=(821.7,288.8,249,381),back=(1070.5,288.8,529,381),top=(292.8,46.6,529,242))
for k,c in(('1',(15,15,16)),('2',(15,15,16)),('3',(15,15,16)),('4',(45,45,47))):
    s=Image.new('RGB',(w,h),c)
    for n,(x,y,a,b) in P.items():
        t=Image.open(f'out/t_{k}_{n}_print.png').convert('RGB')
        if k!='4': t.paste(Image.new('RGB',t.size,(200,202,207)),(0,0),Image.open(f'out/t_{k}_{n}_foil.png').convert('L'))
        s.paste(t.resize((round(a*q),round(b*q)),1),(round(x*q),round(y*q)))
    o=Image.new('RGB',(w,h),(236,234,231));o.paste(s,(0,0),m);o.paste(Image.new('RGB',(w,h),(222,38,39)),(0,0),ov);o.save(f'out/die{k}.jpg',quality=92)
C=Image.new('RGB',(w,h*2//1));H=[Image.open(f'out/die{i}.jpg').resize((w//2,h//2)) for i in range(1,5)]
C=Image.new('RGB',(w,h//2*2));[C.paste(a,((i%2)*(w//2),(i//2)*(h//2))) for i,a in enumerate(H)];C.save('out/dies.jpg',quality=90)
