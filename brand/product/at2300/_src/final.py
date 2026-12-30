src=open('v3.py').read().split("rb=ribs(S)")[0]
for a,b in (("logo(24,30,lw)","logo(24,37,lw)"),("W/2-132,62,294","W/2-131,68,289"),("128+i*76","134+i*76"),("139+i*76","145+i*76")):
    assert a in src;src=src.replace(a,b)
exec(src)
def ph_(x,y,w,h,t): return f'<div class="a pr" style="left:{x*4}px;top:{y*4}px;width:{w*4}px;height:{h*4}px;border:3px dashed #77746f;display:flex;align-items:center;justify-content:center;text-align:center;font-size:24px;line-height:1.4;color:#a9a6a1">{t}</div>'
R=table()
L=[]
for n,x,w_,h_ in(('front',A,W,H),('sideR',R,S,H),('sideL',kit(),S,H),('back',A,W,H),('top',logo(W/2-90,T/2-12,180),W,T)):
    open(f'pg_z_{n}.html','w').write(f'<meta charset=utf8><style>{CSS}</style><div id=p class="p" style="--w:{w_};--h:{h_};background:{B}">{x}</div>');L.append(['z',n,w_*4,h_*4])
json.dump(L,open('list.json','w'))
