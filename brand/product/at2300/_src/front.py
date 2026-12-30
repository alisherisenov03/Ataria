exec(open('gen.py').read().split("K={}")[0])
CSS+='.foilmode .uv{visibility:hidden}.uvmode{background:#000!important}.uvmode .pr,.uvmode .f{visibility:hidden}.uvmode .im{filter:brightness(0)}.uvmode .uv{filter:brightness(0) invert(1)}'
B='#0c0c0d';W0='#e4e2de';M='#9b9894'
def ft(x,y,s,t,w=300,ls=0,al='left'): return txt(x,y,s,t,w,ls,'#fff',al).replace('class="t pr"','class="t f"')
def pl(n,x,y,h,refl=1):
    r=';-webkit-box-reflect:below -6px linear-gradient(transparent 80%,rgba(0,0,0,.34))' if refl else ''
    return prod(n,x,y,h).replace('width:auto',f'width:auto{r}')
def lay(css,z=0): return f'<div class="a pr" style="inset:0;z-index:{z};background:{css}"></div>'
def ring(cx,cy,r,w): return f'<div class="a f" style="left:{(cx-r)*4}px;top:{(cy-r)*4}px;width:{r*8}px;height:{r*8}px;border:{w*4}px solid #fff;border-radius:50%;z-index:1"></div>'
floor=lambda x:lay(f'radial-gradient(ellipse 62% 16% at {x}% 91%,rgba(255,250,244,.13),transparent),radial-gradient(ellipse 46% 66% at {x}% 46%,rgba(255,250,244,.17),rgba(255,250,244,.05) 60%,transparent)')
def side(ex='',bg=''): return bg+ex+logo(28,32,96)+ft(22,118,88,'1300',300,-.055)+txt(193,190,20,'Вт',300,c=W0)+txt(28,H-66,10.5,'Миксер<br>Мясорубка<br>Блендер',300,c=M)
def ribs(w): 
    p=5.29 if w==W else 4.98
    return f'<div class="a pr" style="inset:0;background:repeating-linear-gradient(90deg,#050506 0,#1d1d1f {p*4*.45}px,#2b2b2e {p*4*.62}px,#0b0b0c {p*4}px)"></div><div class="a uv" style="inset:0;background:repeating-linear-gradient(90deg,transparent 0 {p*4*.35}px,rgba(255,255,255,.001) {p*4*.35}px)"></div>'
def ribuv(w):
    p=5.29 if w==W else 4.98
    return f'<div class="a uvo" style="inset:0;background:repeating-linear-gradient(90deg,transparent 0 {p*4*.4}px,#fff {p*4*.4}px {p*4*.85}px,transparent {p*4*.85}px {p*4}px)"></div>'
CSS+='.uvo{visibility:hidden}.uvmode .uvo{visibility:visible}'
lw=481;lh=lw*291/2234
ringx,ringy,rr=388,190,152
V={
'g':(floor(50)+logo(24,30,lw)+pl('p1L',W/2-110,60,296)+txt(26,H-36,12,N,300,c=W0),side()),
'h':(lay('radial-gradient(ellipse 60% 80% at 62% 40%,rgba(255,250,244,.15),transparent)')+pl('p5L',205,24,640,0)+lay('linear-gradient(90deg,transparent 60%,rgba(0,0,0,.0)),linear-gradient(0deg,rgba(8,8,9,.75),transparent 30%)',4)+logo(30,H-74,160).replace('z-index:0','z-index:6')+txt(30.5,H-38,13,N,300,c=W0).replace('style="','style="z-index:6;'),side()),
'i':(floor(74)+ring(ringx,ringy,rr,1.5)+pl('p1L',ringx-106,46,288)+logo(34,ringy-24,176)+txt(35,ringy+15,13,N,300,c=W0),side(ring(ringx-W,ringy,rr,1.5))),
'j':(ribs(W)+ribuv(W)+lay('radial-gradient(ellipse 48% 75% at 70% 48%,rgba(255,250,244,.13),transparent),linear-gradient(90deg,rgba(12,12,13,.0),rgba(12,12,13,.0))')+pl('p1L',262,38,312)+logo(34,ringy-26,196)+txt(35,ringy+17,14,N,300,c=W0),side(bg=ribs(S)+ribuv(S)))}
L=[]
for k,(f,s) in V.items():
    tp=(ribs(W)+ribuv(W) if k=='j' else '')+logo(W/2-90,T/2-12,180)
    for n,x,w_,h_ in(('front',f,W,H),('sideR',s,S,H),('top',tp,W,T)):
        open(f'pg_{k}_{n}.html','w').write(f'<meta charset=utf8><style>{CSS}</style><div id=p class="p" style="--w:{w_};--h:{h_};background:{B}">{x}</div>');L.append([k,n,w_*4,h_*4])
json.dump(L,open('list.json','w'))
