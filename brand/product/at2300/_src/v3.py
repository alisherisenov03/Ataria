exec(open('front.py').read().split("lw=481")[0])
MD='AT-2300';CSS+='.uvmode .f{visibility:visible!important;filter:brightness(0)}'
def vl(x,y,h): return box(x,y,.7,'<div style="width:100%;height:100%;background:#fff"></div>','f',h)
def hl(x,y,w,h=.6): return box(x,y,w,'<div style="width:100%;height:100%;background:#fff"></div>','f',h)
def spec(x,y,n,u,t,s=31,ts=8.6):
    return f'<div class="t f" style="left:{x*4}px;top:{y*4}px;font-size:{s*4}px;font-weight:300;letter-spacing:-.03em;color:#fff;line-height:1">{n}<span style="font-size:.52em;letter-spacing:0;margin-left:.2em">{u}</span></div>'+txt(x+.5,y+s*1.13,ts,t,300,.01,'#b5b2ad')
def dot(x,y): return box(x-1.6,y-1.6,3.2,'<div style="width:100%;height:100%;background:#fff;border-radius:50%"></div>','f',3.2,5)
def cl(x0,y,x1): return hl(min(x0,x1),y-.3,abs(x1-x0)).replace('z-index:0','z-index:5')+dot(x1,y)
S5=('5','л','Чаша из нержавеющей<br>стали');S1=('1,5','л','Стеклянный<br>блендер');S6=('6','','Скоростей и импульсный<br>режим')
lw=481
A=floor(47)+logo(24,30,lw)+pl('p1L',W/2-132,62,294)+txt(26,H-52,13.5,N,500,c=W0)+txt(26,H-34,12.5,MD,300,.04,M)
for i,q in enumerate((S5,S1,S6)): A+=hl(398,128+i*76,107)+spec(398,139+i*76,*q)
B2=ribs(W)+ribuv(W)+lay('radial-gradient(ellipse 48% 75% at 74% 48%,rgba(255,250,244,.13),transparent),linear-gradient(90deg,rgba(9,9,10,.72) 30%,transparent 62%)')+pl('p1L',276,34,316)+logo(32,40,206)+txt(33,79,15.5,N,500,c=W0)+txt(33,99,12.5,MD,300,.04,M)
B2+=''.join(hl(32,190+i*50,206)+f'<div class="t f" style="left:{32*4}px;top:{(199+i*50)*4}px;font-size:{31*4}px;font-weight:300;letter-spacing:-.03em;color:#fff;line-height:1">{q[0]}<span style="font-size:.52em;margin-left:.2em;letter-spacing:0">{q[1]}</span></div>'+txt(118,204.5+i*50,9,q[2],300,.01,'#c2bfba') for i,q in enumerate((S5,S1,S6)))
px,py,ph=W/2-118,40,316;k=ph/1747;P=lambda x,y:(px+x*k,py+y*k)
C3=floor(50)+pl('p1L',px,py,ph)+logo(28,28,128)+txt(28.5,53,11,N,300,c=W0)+txt(W-28-56,29,14,MD,300,.04,W0)
gx,gy=P(210,560);bx,by=P(152,1290);jx,jy=P(1000,420);kx,ky=P(1106,1458)
C3+=cl(28,gy,gx)+txt(28.5,gy+5,13,'Мясорубка',500,c=W0)+txt(28.5,gy+22,8.6,'Насадка<br>в комплекте',300,c='#b5b2ad')
C3+=cl(28,by,bx)+spec(28,by+7,*S5)+cl(W-28,jy,jx)+spec(W-28-100,jy+7,*S1)+cl(W-28,ky,kx)+spec(W-28-100,ky+7,*S6)
def table(bg=''):
    s=bg+logo(28,28,96)+ft(22,66,74,'1300',300,-.055)+txt(167,126,18,'Вт',300,c=W0)
    R=(('Чаша','5 л, нержавеющая сталь'),('Блендер','1,5 л, стекло'),('Скорости','6 и импульс'),('Движение насадки','планетарное'),('Защита','от перегрева'),('Ножки','нескользящие'))
    for i,(a,b) in enumerate(R):
        y=184+i*24;s+=hl(28,y,S-56,.45)+txt(28,y+7,8.6,a,300,c='#a9a6a1')+f'<div class="t pr" style="right:{28*4}px;top:{(y+7)*4}px;font-size:{8.6*4}px;font-weight:500;color:{W0}">{b}</div>'
    return s+hl(28,184+144,S-56,.45)+txt(28,H-37,8.6,f'{N} {MD}',300,.02,M)
def kit(bg=''):
    s=bg+glow(S/2,150,150,.13)+logo(28,28,96)+txt(27.5,62,21,'В комплекте',300,c=W0)
    for i,(n,t,u) in enumerate(((2,'Венчик','Крем, белки'),(1,'Лопатка','Блины, бисквит'),(3,'Крюк','Хлебное тесто'))):
        cx=54+i*70.5;s+=f'<div class="a im" style="left:{(cx-35)*4}px;top:{106*4}px;width:{70*4}px;text-align:center;z-index:3"><img src="out/acc{n}.png" style="height:{82*4}px;width:auto;display:inline-block"></div>'+txt(cx,198,11,t,500,0,W0,'c')+txt(cx,214,8,u,300,0,'#a9a6a1','c')
    for i,(a,b) in enumerate((('Чаша','5 л'),('Блендер','1,5 л'),('Мясорубка',''))):
        y=248+i*24;s+=hl(28,y,S-56,.45)+txt(28,y+6.5,10,a,300,c=W0)+f'<div class="t pr" style="right:{28*4}px;top:{(y+6.5)*4}px;font-size:{10*4}px;color:{M}">{b}</div>'
    return s+hl(28,320,S-56,.45)
rb=ribs(S)+ribuv(S)+lay('rgba(9,9,10,.45)')
V={'k':(A,''),'l':(B2,rb),'m':(C3,'')};L=[]
for q,(f,b) in V.items():
    tp=(ribs(W)+ribuv(W) if q=='l' else '')+logo(W/2-90,T/2-12,180)
    for n,x,w_,h_ in(('front',f,W,H),('sideR',table(b),S,H),('sideL',kit(b),S,H),('top',tp,W,T)):
        open(f'pg_{q}_{n}.html','w').write(f'<meta charset=utf8><style>{CSS}</style><div id=p class="p" style="--w:{w_};--h:{h_};background:{B}">{x}</div>');L.append([q,n,w_*4,h_*4])
json.dump(L,open('list.json','w'))
