import re
from PIL import Image,ImageDraw,ImageFilter,ImageChops
im=Image.open('out/p1.png').convert('RGBA');print(im.size)
ox,oy=44,41
def cut(n,polys):
    m=Image.new('L',im.size,0);d=ImageDraw.Draw(m)
    for p in polys:d.polygon([(x-ox,y-oy) for x,y in p],fill=255)
    m=m.filter(ImageFilter.GaussianBlur(1));a=im.copy();a.putalpha(ImageChops.multiply(im.getchannel('A'),m));a=a.crop(a.getbbox());a.save(f'out/{n}.png');print(n,a.size)
cut('gr',[[(30,150),(660,150),(660,440),(322,440),(322,1000),(30,1000)]])
cut('bl',[[(780,30),(1370,30),(1370,640),(1172,725),(1182,884),(906,884),(860,800),(860,715),(780,200)]])
cut('bw',[[(196,1118),(830,1118),(790,1150),(775,1300),(745,1400),(690,1500),(560,1586),(318,1588),(285,1562),(250,1512),(200,1400),(184,1300),(184,1200)]])
from PIL import ImageOps
# чаша: тело вращения, левая половина отражена
a=Image.open('out/p1.png').convert('RGBA');cx=478-ox
m=Image.new('L',a.size,0);ImageDraw.Draw(m).polygon([(x-ox,y-oy) for x,y in [(204,1134),(500,1150),(500,1586),(318,1586),(290,1560),(255,1510),(225,1450),(205,1395),(193,1330),(190,1240),(196,1180)]],fill=255)
m=m.filter(ImageFilter.GaussianBlur(1.5));a.putalpha(m);l=a.crop((140,1085,cx,1550));w,h=l.size
o=Image.new('RGBA',(2*w,h));o.paste(l,(0,0));o.paste(ImageOps.mirror(l),(w,0));o=o.crop(o.getbbox());o.save('out/bw.png');print(o.size)
