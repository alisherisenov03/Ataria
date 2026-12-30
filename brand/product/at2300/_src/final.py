exec(open('v3.py').read().split("rb=ribs(S)")[0])
def ph_(x,y,w,h,t): return f'<div class="a pr" style="left:{x*4}px;top:{y*4}px;width:{w*4}px;height:{h*4}px;border:3px dashed #77746f;display:flex;align-items:center;justify-content:center;text-align:center;font-size:24px;line-height:1.4;color:#a9a6a1">{t}</div>'
bk=floor(76)+pl('p3L',300,62,276)+logo(28,28,150)+txt(28.5,58,15,N,500,c=W0)+txt(28.5,78,12.5,MD,300,.04,M)
for i,(a,b) in enumerate((('Миксер','Крем, бисквит, хлебное тесто'),('Мясорубка','Домашний фарш'),('Блендер','Смузи, коктейли, соусы'))):
    y=112+i*42;bk+=hl(28,y,226)+txt(28,y+10,17,a,300,c=W0)+f'<div class="t pr" style="right:{(W-254)*4}px;top:{(y+16)*4}px;font-size:{9.5*4}px;font-weight:300;color:#a9a6a1">{b}</div>'
bk+=hl(28,238,226)+ph_(28,256,108,97,'МЕСТО: данные импортёра,<br>изготовитель, страна,<br>дата, вес, гарантия')+ph_(146,256,108,58,'МЕСТО: штрихкод')+ph_(146,322,108,31,'МЕСТО: знак EAC')
L=[]
for n,x,w_,h_ in(('front',A,W,H),('sideR',table(),S,H),('sideL',kit(),S,H),('back',bk,W,H),('top',logo(W/2-90,T/2-12,180),W,T)):
    open(f'pg_z_{n}.html','w').write(f'<meta charset=utf8><style>{CSS}</style><div id=p class="p" style="--w:{w_};--h:{h_};background:{B}">{x}</div>');L.append(['z',n,w_*4,h_*4])
json.dump(L,open('list.json','w'))
