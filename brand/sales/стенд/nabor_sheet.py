import base64,re,sys
L=open('/home/user/Ataria/brand/logo/ataria_logo_full_white.png','rb').read()
from PIL import Image
import io
im=Image.open(io.BytesIO(L)).convert('RGBA');a=im.getchannel('A');a=a.crop((0,int(im.height*.80),im.width,im.height));a=a.crop(a.getbbox())
def logo(c):
    o=Image.new('RGBA',a.size,c);o.putalpha(a);b=io.BytesIO();o.save(b,'PNG');return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
R=a.height/a.width; print(a.size,R)
VEC=open(sys.argv[1]+'/vec.txt').read()
FONT="@font-face{font-family:M;src:url(file:///home/user/Ataria/brand/fonts_hand/Montserrat[wght].ttf);font-weight:100 900}"
GR='#246C5E'
# --- печать арки 1:1, поле под обрез 1 см
def arch(ox,top,k): return f'M{ox+0*k},{top+85*k} L{ox},{top+50*k} A{50*k},{50*k} 0 0 1 {ox+100*k},{top+50*k} L{ox+100*k},{top+85*k} Z'
def art(ox,top,k):
    lw=32;return f'''<circle cx="{ox+50*k}" cy="{top+58*k}" r="{23*k}" fill="#fff"/><g transform="translate({ox+(50-lw/2)*k},{top+(10-lw*R/2)*k}) scale({lw*k/a.width})"><path d="{VEC}" fill="#fff" fill-rule="evenodd"/></g><text x="{ox+50*k}" y="{top+18.3*k}" font-family="M" font-weight="600" font-size="{2.5*k}" fill="#fff" text-anchor="middle">ОДИН ВМЕСТО ШЕСТИ</text>'''
k=10
p=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1020 870" width="1020mm" height="870mm"><rect width="1020" height="870" fill="{GR}"/>{art(10,10,k)}<path d="{arch(10,10,k)}" fill="none" stroke="#ff00ff" stroke-width=".5"/></svg>'''
open('/tmp/x','w') if 0 else None
S=sys.argv[1]
open(S+'/arch.html','w').write(f'<!DOCTYPE html><meta charset=utf-8><style>{FONT}@page{{size:1020mm 870mm;margin:0}}body{{margin:0}}svg{{display:block}}</style>{p}')
# --- лист размеров
o=[];A=o.append
def T(x,y,t,s=19,an='start',w=500,c='#222'): A(f'<text x="{x}" y="{y}" font-size="{s}" text-anchor="{an}" font-weight="{w}" fill="{c}">{t}</text>')
def D(x1,y1,x2,y2,t,dx=0,dy=0): A(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#888" stroke-width="1.5" marker-start="url(#a)" marker-end="url(#a)"/>'); T((x1+x2)/2+dx,(y1+y2)/2+dy,t,21,'middle',600)
def N(n,x,y): A(f'<circle cx="{x}" cy="{y}" r="17" fill="#222"/>');T(x,y+6,n,18,'middle',700,'#fff')
T(60,62,'Настольный набор ATARIA: что изготовить',34,w=700); T(60,95,'Размеры в сантиметрах. Нужен один комплект, затем ещё 2–3 таких же.',20)
k=6.4;ox,top=130,150;X=lambda x:ox+(x+50)*k;Z=lambda z:top+(85-z)*k
A(f'<path d="{arch(ox,top,k)}" fill="{GR}"/>');A(art(ox,top,k))
T(X(0),Z(29),'белый круг,',19,'middle',600,'#555');T(X(0),Z(25),'печать, диаметр 46',19,'middle',600,'#555');A(f'<path d="M{X(-48.8)},{Z(0)} L{X(-48.8)},{Z(35)} A{48.8*k},{48.8*k} 0 0 1 {X(48.8)},{Z(35)} L{X(48.8)},{Z(0)}" fill="none" stroke="#ffe3ad" stroke-width="6"/>')
for x,z in((-39,57.4),(-28,61.4),(31,60.4)): A(f'<circle cx="{X(x)}" cy="{Z(z)}" r="6" fill="#fff" stroke="#222" stroke-width="2"/>')
N(1,X(-20),Z(50));N(2,X(48.8),Z(32));N(3,X(-33.5),Z(64.5));N(3,X(36),Z(64))
D(X(-50),Z(0)+38,X(50),Z(0)+38,'100',0,28);D(ox-42,Z(85),ox-42,Z(0),'85',-26);D(X(50)+38,Z(35),X(50)+38,Z(0),'35',24)
T(X(0),Z(0)+100,'Центр отверстий под крючки, от середины арки и от стола:',18,'middle');T(X(0),Z(0)+127,'39 влево, 57,5 вверх  •  28 влево, 61,5 вверх  •  31 вправо, 60,5 вверх',18,'middle',600)
# вид сверху
k=5.2;cx,ty=395,960;U=lambda x:cx+x*k;Y=lambda y:ty+(25-y)*k
A(f'<rect x="{U(-60)}" y="{Y(25)}" width="{120*k}" height="{60*k}" fill="#f4f4f2" stroke="#999" stroke-width="2" stroke-dasharray="8 6"/>');T(U(0),Y(25)-14,'Вид сверху на столе магазина (от 120 × 60)',20,'middle',700)
A(f'<rect x="{U(-50)}" y="{Y(18)}" width="{100*k}" height="{1.4*k}" fill="{GR}"/>')
def rr(x0,x1,y0,y1,q,n,t):
    A(f'<path d="M{U(x0)},{Y(y1)} L{U(x1)},{Y(y1)} L{U(x1)},{Y(y0+q)} Q{U(x1)},{Y(y0)} {U(x1-q)},{Y(y0)} L{U(x0+q)},{Y(y0)} Q{U(x0)},{Y(y0)} {U(x0)},{Y(y0+q)} Z" fill="#fff" stroke="#222" stroke-width="2"/>');N(n,U((x0+x1)/2),Y((y0+y1)/2)-14);T(U((x0+x1)/2),Y((y0+y1)/2)+28,t,17,'middle',600)
rr(-24,24,-13,17,12,4,'48 × 30, высота 4');rr(-57,-26,-4,17,4,5,'31 × 21, высота 10');rr(26,57,-4,17,4,5,'31 × 21, высота 10')
A(f'<rect x="{U(8.7)}" y="{Y(-22)}" width="{10.6*k}" height="{5.5*k}" fill="#fff" stroke="#222" stroke-width="2"/>');N(6,U(4),Y(-25))
T(U(0),Y(-35)+30,'Спереди остаётся место для раскатки, лапшерезки и трёх барабанов',17,'middle')
y=170
for n,h,ls in((1,'Арка, 1 шт.',('Вспененный ПВХ 10 мм, фигурная резка.','Полноцветная печать или плёнка, матовая.','Файл 1:1 приложен: Арка_для_печати.pdf.')),(2,'LED-лента по краю арки',('Тёплый белый 3000 K, 12 В, в силиконе, около 2,3 м.','Блок питания с вилкой и выключателем. Провод сзади.')),(3,'Крючки, 3 шт.',('Металл, вылет 5–6 см, сквозной крепёж с шайбой.','Каждый держит до 1 кг.')),(4,'Подиум под комбайн, 1 шт.',('Белый глянец, влагостойкий, держит 25 кг.','Снизу резиновые ножки, не скользит.')),(5,'Подставки-коробочки, 2 шт.',('ПВХ 8–10 мм, белые, держат по 10 кг.','Арка крепится к ним сзади: 4 барашковых винта.','Отдельные ножки арке не нужны.')),(6,'Ценник А6 в прозрачной подставке, 1 шт.',('Акрил, лист меняется. Макет дадим отдельно.',)),(7,'Подписи, белая матовая плёнка, чёрный текст',('Высота букв 1,5 см:','МЯСОРУБКА  •  ОВОЩЕРЕЗКА И БЛЕНДЕР','РАСКАТКА И ЛАПШЕРЕЗКА  •  3 БАРАБАНА ОВОЩЕРЕЗКИ'))):
    N(n,905,y-7);T(938,y,h,22,w=700);y+=30
    for l in ls: T(938,y,l,18.5);y+=27
    y+=20
T(905,y+4,'Посчитайте, пожалуйста, отдельно',22,w=700);y+=36
for l in('весь набор: 1 комплект и 4 комплекта','арку без подсветки и с подсветкой','срок изготовления, упаковку'): T(905,y,'•  '+l,18.5);y+=28
T(905,y+18,'Набор разбирается без инструмента. Стол и комбайн свои.',18.5,w=600,c='#246C5E')
T(905,y+48,'Перед резкой проверить размеры с живым комбайном.',18.5,w=600,c='#a33')
print('низ',y+48)
open('nabor.html','w').write(f'<!DOCTYPE html><meta charset="utf-8"><style>{FONT}body{{margin:0;background:#fff;font-family:M}}</style><svg width="1560" height="1360" font-family="M"><defs><marker id="a" markerWidth="9" markerHeight="9" refX="8" refY="4" orient="auto-start-reverse"><path d="M0,0 L8,4 L0,8z" fill="#888"/></marker></defs>'+'\n'.join(o)+'</svg>')
