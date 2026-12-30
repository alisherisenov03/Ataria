exec(open('gen.py').read().split("K={}")[0])
B='#0f0f10';W0='#e4e2de';M='#9b9894'
def ft(x,y,s,t,w=300,ls=0,al='left'): return txt(x,y,s,t,w,ls,'#fff',al).replace('class="t pr"','class="t f"')
def hl(x,y,w,h=.7): return box(x,y,w,'<div style="width:100%;height:100%;background:#fff"></div>','f',h)
c=S/2
def im(n,x,y,h,z=3): return prod(n,x,y,h)
front=glow(350,190,178,.11)+shadow(300,346,185)+prod('p5',290,27,330)+logo(38,163,205)+txt(38.5,203,15,N)+txt(38.5,226,9.6,F3,300,c=G)
V={
'a':logo(28,32,96)+ft(22,118,88,'1300',300,-.055)+txt(193,190,20,'Вт',300,c=W0)+txt(28,H-66,10.5,'Миксер<br>Мясорубка<br>Блендер',300,c=M),
'b':glow(c+30,190,170,.13)+prod('p5',-22,64,470)+logo(28,28,96)+ft(S-28-42,27.5,11.5,'1300 Вт',300),
'c':logo(28,32,96)+''.join(hl(28,y,S-56)+txt(28,y+13,23,t,300,c=W0) for y,t in((118,'Миксер'),(170,'Мясорубка'),(222,'Блендер')))+hl(28,274,S-56)+ft(28,H-66,27,'1300 Вт',300,-.02),
'd':logo(c-62,H/2-9,124)+txt(c,H-44,11,'1300 Вт',300,.04,M,'c'),
'e':glow(c+45,190,170,.08)+logo(28,28,96)+''.join(prod(n,x,y,h)+txt(28,ty,13.5,t,300,c=W0) for n,x,y,h,t,ty in(('gr',133,62,88,'Мясорубка',101),('bl',148,163,88,'Блендер',202),('bw',134,268,62,'Миксер',293)))+txt(28,H-34,11,'1300 Вт',300,c=M),
'f':glow(c,170,170,.12)+shadow(c-65,281,130)+prod('p1',c-83,62,225)+logo(c-48,28,96)+hl(28,308,S-56)+ft(28,322,24,'1300 Вт',300,-.02)+f'<div class="t pr" style="right:{28*4}px;top:{323*4}px;font-size:{9*4}px;font-weight:300;color:{M};text-align:right">Миксер, мясорубка,<br>блендер</div>'}
L=[]
for k,h in V.items():
    for n,x,w_,h_ in(('front',front,W,H),('sideR',h,S,H),('top',logo(W/2-90,T/2-12,180),W,T)):
        open(f'pg_{k}_{n}.html','w').write(f'<meta charset=utf8><style>{CSS}</style><div id=p class="p" style="--w:{w_};--h:{h_};background:{B}">{x}</div>');L.append([k,n,w_*4,h_*4])
json.dump(L,open('list.json','w'))
