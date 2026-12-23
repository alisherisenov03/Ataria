"""Начинка и насадки AT-SM23. Внутренности — типовая схема коллекторного мотора с редуктором, не заводской чертёж."""
from kit import *
BX=M.BX; MZ=36.2; GZ=32.0; LX=-4.4; OFF=2.9         # оси: чаша, мотор, большое колесо, промежуточный вал, эксцентриситет водила
RND=random.Random(7)
def mats():
    m={}
    def noise(name,sc,lo,hi,bump=0,dist=.01,bs=60):
        mt=bpy.data.materials[name]; N,L=mt.node_tree.nodes,mt.node_tree.links; b=N['Principled BSDF']; c=N.new('ShaderNodeTexCoord'); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=5; L.new(c.outputs['Object'],n.inputs[0])
        r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=.3; r.inputs[2].default_value=.7; r.inputs[3].default_value=lo; r.inputs[4].default_value=hi; L.new(n.outputs[0],r.inputs[0]); L.new(r.outputs[0],b.inputs['Roughness'])
        if bump: q=N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=bs; q.inputs['Detail'].default_value=3; L.new(c.outputs['Object'],q.inputs[0]); u=N.new('ShaderNodeBump'); u.inputs['Strength'].default_value=bump; u.inputs['Distance'].default_value=dist; L.new(q.outputs[0],u.inputs['Height']); L.new(u.outputs[0],b.inputs['Normal'])
    def A(k,col,me,ro,**kw): m[k]=P('d_'+k,col,me,ro,**kw)[0]
    A('gear',(.56,.565,.58),1,.22); noise('d_gear',9,.19,.26,.04,.003,70)
    A('steel',(.68,.685,.70),1,.2); noise('d_steel',9,.16,.22)
    A('zinc',(.70,.71,.74),1,.28); A('cast',(.50,.505,.52),1,.42); noise('d_cast',9,.40,.47,.30,.010,30)
    A('lam',(.30,.305,.32),1,.38); A('cu',(.62,.20,.065),1,.24,Coat_Weight=.6,Coat_Roughness=.12); A('cubar',(.80,.40,.22),1,.25)
    A('brass',(.72,.50,.20),1,.28); A('carbon',(.018,.018,.020),0,.62); A('nylon',(.014,.014,.0155),0,.42); noise('d_nylon',4,.36,.5,.12,.006,45)
    A('abs',(.022,.022,.024),0,.5); A('paper',(.55,.10,.05),0,.55); A('lace',(.75,.72,.62),0,.75); A('rubber',(.012,.012,.012),0,.72)
    A('red',(.45,.012,.01),0,.38); A('blue',(.01,.05,.36),0,.38); A('white',(.72,.72,.70),0,.4); A('blk',(.012,.012,.013),0,.38)
    A('pcb',(.006,.085,.03),0,.32,Coat_Weight=.5,Coat_Roughness=.15); A('solder',(.75,.76,.78),1,.25); A('gold',(.85,.60,.22),1,.25); A('chip',(.012,.012,.014),0,.45); A('ceram',(.42,.30,.18),0,.45)
    A('mirror',(.80,.80,.81),1,.17); noise('d_mirror',7,.14,.20); A('alu',(.62,.63,.645),1,.36); noise('d_alu',9,.34,.40,.22,.005,60)
    A('oil',(.50,.36,.10),0,.08,Transmission_Weight=.0,Coat_Weight=1)
    return m
G={}      # группа -> объекты
def grp(name,*obs):
    for o in obs:
        if isinstance(o,(list,tuple)): grp(name,*o)
        elif o is not None: G.setdefault(name,[]).append(o)
# ================= МОТОР (ось X)
def motor(m):
    x0,x1=6.4,11.6; hy,hz=4.35,4.0; g=[]; X=lambda o,x,spin=0: place(o,(x,0,MZ),'X',spin)
    # статор: 44 настоящих штампованных пластины. Локальные оси: x->-z, y->y
    al=[math.radians(a) for a in np.linspace(-62,62,40)]; bore=[]
    rb=2.42; rs=3.45
    for c in (0,math.pi):                                         # полюсы сверху и снизу, пазы под катушки по бокам
        bore+=[(rb*math.cos(c+a),rb*math.sin(c+a)) for a in al]
        for a,r in ((66,2.55),(68,3.0),(72,rs),(84,rs+.12),(96,rs+.12),(108,rs),(112,3.0),(114,2.55)): bore.append((r*math.cos(c+math.radians(a)),r*math.sin(c+math.radians(a))))
    out=rpoly([(-hz,-hy),(hz,-hy),(hz,hy),(-hz,hy)],1.35,10); holes=[circ(.24,20,(sx*3.35,sy*3.62)) for sx in (-1,1) for sy in (-1,1)]
    n=44; t=(x1-x0)/n; pl=ext('lam',[out,bore[::-1]]+holes,t*.90,m['lam'],.012,1)
    for i in range(n): o=pl if i==0 else inst(pl); X(o,x0+i*t); g.append(o)
    for sy in (-1,1):                                              # сварные швы пакета
        w=[(x0+.05+(x1-x0-.1)*k/60,sy*(hy+.015+.012*math.sin(k*1.9)),MZ+.0) for k in range(61)]; g.append(tube('weld',w,.10,m['steel'],res=3))
    # якорь: пакет с 12 пазами, вал
    def slots(z=12,r=2.34):
        o=[]
        for i in range(z):
            c=T*i/z; d=math.pi/z; o+=[(r*math.cos(c+a),r*math.sin(c+a)) for a in np.linspace(-d*.80,d*.80,9)]+[(2.12*math.cos(c+d*.80),2.12*math.sin(c+d*.80)),(1.95*math.cos(c+d*.55),1.95*math.sin(c+d*.55)),(1.25*math.cos(c+d*.75),1.25*math.sin(c+d*.75)),(1.25*math.cos(c+d*1.25),1.25*math.sin(c+d*1.25)),(1.95*math.cos(c+d*1.45),1.95*math.sin(c+d*1.45)),(2.12*math.cos(c+d*1.2),2.12*math.sin(c+d*1.2))]
        return o
    ar=ext('arm',[slots(),circ(.5,32)],t*.90,m['lam'],.012,1); rot=[]
    for i in range(n+2): o=ar if i==0 else inst(ar); X(o,x0-t+i*t); rot.append(o)
    rot.append(lz('mshaft',[(0,-1.75),(.38,-1.75),(.42,-1.7),(.42,1.6),(.50,1.62),(.50,16.9),(.42,16.95),(.42,19.4),(.3,19.5),(0,19.5)],m['steel'],(0,0,MZ),'X',64))
    # обмотка якоря: 12 секций по 9 проводов, лобовые части с перехлёстом
    ps=[]
    for side,xe,L in ((-1,x0-.12,1.25),(1,x1+.12,1.45)):
        for s in range(12):
            a0=T*(s+.5)/12; a1=a0+T*5/12
            for w in range(11):
                rr=1.42+.045*(w%6)+RND.uniform(-.02,.02); lift=L*(.42+.055*w)+.09*(s%4)+RND.uniform(-.03,.03); da=RND.uniform(-.06,.06); pts=[]
                for k in range(19):
                    u=k/18; a=a0+(a1-a0)*u+da; bl=math.sin(math.pi*u)**.55; r=rr+.42*math.sin(math.pi*u)*(1-w/16)-.10*bl; pts.append((xe+side*lift*bl*(.80+.2*math.cos(s*1.7+w)),r*math.cos(a),MZ+r*math.sin(a)))
                pts=[(xe-side*.4,pts[0][1],pts[0][2])]+pts+[(xe-side*.4,pts[-1][1],pts[-1][2])]; ps.append((pts,False))
    rot.append(wires('armw',ps,.052,m['cu']))
    for i in range(12):                                            # изоляция пазов
        a=T*(i+.5)/12
        for xe in (x0-.18,x1+.0): q=bx('slotp',(.32,.30,.46),(xe+.09,1.86*math.cos(a),MZ+1.86*math.sin(a)),m['paper'],.03,1); q.rotation_euler=(a+math.pi/2,0,0); rot.append(q)
    # коллектор: 24 ламели, петушки, выводы секций
    cx=x1+2.25; bar=ext('bar',[[(1.02,-.105),(1.34,-.150),(1.34,.150),(1.02,.105)]],1.75,m['cubar'],.012,1); hook=ext('hook',[[(1.28,-.10),(1.66,-.10),(1.66,.10),(1.28,.10)]],.20,m['cubar'],.03,2)
    for k in range(24):
        a=T*k/24; o=bar if k==0 else inst(bar); X(o,cx,a); h=hook if k==0 else inst(hook); X(h,cx,a); rot+=[o,h]
    rot.append(lz('mica',[(.5,-.12),(1.0,-.12),(1.05,0),(1.30,.0),(1.30,1.74),(1.0,1.74),(.95,1.9),(.5,1.9)],P('d_mica',(.10,.055,.03),0,.4)[0],(cx,0,MZ),'X',64))
    ps=[]
    for k in range(24):
        a=T*k/24; b=a-.5; ps.append((bez([(x1+.9,1.35*math.cos(b),MZ+1.35*math.sin(b)),(x1+1.75,1.62*math.cos(a-.18),MZ+1.62*math.sin(a-.18)),(cx+.05,1.70*math.cos(a),MZ+1.70*math.sin(a)),(cx+.22,1.68*math.cos(a),MZ+1.68*math.sin(a))],6),False))
    rot.append(wires('riser',ps,.05,m['cu']))
    rot.append(wires('lace',[([(x1+1.58+.02*math.sin(5*a),1.50*math.cos(a),MZ+1.50*math.sin(a)) for a in np.linspace(0,T,60)[:-1]],True),([(x1+1.67,1.52*math.cos(a),MZ+1.52*math.sin(a)) for a in np.linspace(0,T,60)[:-1]],True)],.045,m['lace']))
    # катушки возбуждения: жгуты по ~46 проводов вокруг верхнего и нижнего полюса
    ps=[]; lac=[]; pap=[]
    for sz in (1,-1):
        for side,xe in ((-1,x0),(1,x1)):
            for w in range(52):
                q=math.sqrt((w+.5)/52)*.50; th=w*2.39996; dr=q*math.cos(th)*1.0; dx=q*math.sin(th)*1.15; pts=[]; jit=RND.uniform(-.015,.015)
                for k in range(29):
                    u=k/28; a=math.radians(90-73+146*u)*1.0; bl=min(1,math.sin(math.pi*u)*2.4)**.7; r=3.02+dr+jit; pts.append((xe+side*(.18+(.72+dx)*bl),r*math.cos(a),MZ+sz*(r*math.sin(a)*(1.0)+.0)))
                pts=[(xe-side*.5,pts[0][1],pts[0][2])]+pts+[(xe-side*.5,pts[-1][1],pts[-1][2])]; ps.append((pts,False))
            for u in (.2,.35,.5,.65,.8):                            # бандаж шнуром
                a=math.radians(17+146*u); c=Vector((xe+side*.90,3.02*math.cos(a),MZ+sz*3.02*math.sin(a))); e1=Vector((side,0,0)); e2=Vector((0,math.cos(a),sz*math.sin(a)))
                for d in (-.05,.05): tg=Vector((0,-math.sin(a),sz*math.cos(a)))*d; lac.append(([tuple(c+tg+e1*.64*math.cos(p)+e2*.56*math.sin(p)) for p in np.linspace(0,T,25)[:-1]],True))
    g.append(wires('fieldw',ps,.060,m['cu'])); g.append(wires('lacing',lac,.038,m['lace']))
    for xe in (x0-.22,x1-.02):
        for sy in (-1,1):
            o=ext('fpaper',[[(r*math.cos(a),r*math.sin(a)) for r,a in [(3.66,b) for b in np.linspace(-.42,.42,14)]+[(3.60,b) for b in np.linspace(.42,-.42,14)]]],.24,m['paper'],.01,1); X(o,xe,sy*math.pi/2); g.append(o)
    # щёточный узел
    bxx=cx+.98
    for sy in (-1,1):                                              # щётки по бокам: видны спереди
        fr=ext('bh',[rpoly([(-.62,-.50),(.62,-.50),(.62,.50),(-.62,.50)],.10,4),rpoly([(-.45,-.33),(.45,-.33),(.45,.33),(-.45,.33)],.03,2)[::-1]],1.9,m['brass'],.025,2); place(fr,(bxx,sy*1.75,MZ),'Y' if sy>0 else '-Y'); g.append(fr)
        g.append(bx('carbon',(.86,.95,.62),(bxx,sy*1.82,MZ),m['carbon'],.03,2))
        hel=[(bxx+.25*math.cos(T*i/14),sy*(2.32+.0092*i),MZ+.25*math.sin(T*i/14)) for i in range(140)]; g.append(tube('spring',hel,.036,m['steel'],res=3))
        g.append(bx('bcap',(1.0,.10,.82),(bxx,sy*3.68,MZ),m['brass'],.03,2)); g.append(bx('tab',(.10,.75,.46),(bxx+.45,sy*3.95,MZ),m['brass'],.02,1))
        br=[]                                                      # плетёный медный поводок
        for w in range(7):
            f=w*T/7; br.append(([(p[0]+.045*math.cos(f+k*.9),p[1],p[2]+.045*math.sin(f+k*.9)) for k,p in enumerate(bez([(bxx-.1,sy*2.35,MZ+.05),(bxx-.55,sy*2.9,MZ+.75),(bxx-.45,sy*3.6,MZ+.95),(bxx+.1,sy*3.72,MZ+.3)],14))],False))
        g.append(wires('braid',br,.022,m['cubar']))
        g.append(bx('bhold',(1.75,.85,1.55),(bxx,sy*2.95,MZ),m['nylon'],.12,3)) if False else None
        for sx in (-1,1): g.append(bx('bhrib',(.30,1.7,1.25),(bxx+sx*.80,sy*2.75,MZ),m['nylon'],.06,2))
        for s2 in (-1,1): g.append(bx('bhrib',(1.9,1.7,.24),(bxx,sy*2.75,MZ+s2*.66),m['nylon'],.06,2))
        g.append(place(lz('fast',[(0,0),(.36,0),(.36,.8),(.26,.9),(.16,1.2),(0,1.2)],m['red' if sy<0 else 'blue'],rad=.05),(bxx+.45,sy*4.1,MZ),'Y' if sy>0 else '-Y'))
    # подшипниковые щиты: литой алюминий, ступица + 4 луча с проушинами
    def shield(x,face):
        o=[]; pts=[(sx*3.35,sy*3.62) for sx in (-1,1) for sy in (-1,1)]
        for px,py in pts:
            a=math.atan2(py,px); L=math.hypot(px,py); c,s=math.cos(a),math.sin(a); w0,w1=.62,.44; arm=[(.9,-w0),(L,-w1)]+[(L+w1*math.sin(q),-w1*math.cos(q)) for q in np.linspace(.2,math.pi-.2,9)]+[(L,w1),(.9,w0)]
            o.append(ext('arm_',[[(q*c-r*s,q*s+r*c) for q,r in arm],circ(.23,20,(px,py))[::-1]],.42,m['cast'],.07,3)); X(o[-1],x-.21)
            rb_=bx('rib',(.55,L-1.3,.16),(0,0,0),m['cast'],.06,2); rb_.matrix_world=Matrix.Translation((x+face*.42,0,MZ))@Matrix.Rotation(-0,4,'X')@Matrix(((1,0,0,0),(0,s,c,0),(0,-c,s,0),(0,0,0,1)))@Matrix.Translation((0,(L)/2,0)); o.append(rb_)
            o.append(lz('post',[(.24,0),(.42,0),(.42,1),(.24,1)],m['cast'],n=32)); q=o[-1]; ln=abs((x0 if x<x0 else x1)-x); q.data.transform(Matrix.Diagonal((1,1,ln,1))); place(q,(min(x,x0 if x<x0 else x1),py,MZ-px),'X')
        o.append(lz('boss',[(1.14,-.42),(1.62,-.42),(1.70,-.30),(1.70,.30),(1.62,.42),(1.14,.42)],m['cast'],(x,0,MZ),'X',rad=.06)); o+=bearing('br',.43 if face<0 else .43,1.14,.62,(m['steel'],m['brass'],m['blk']),(x,0,MZ),'X'); return o
    xl,xr=x0-2.35,x1+5.05; g+=shield(xl,-1); g+=shield(xr,1)
    for sx in (-1,1):
        for sy in (-1,1):
            y,z=sy*3.62,MZ-sx*3.35; g.append(lz('rod',[(0,0),(.17,0),(.17,xr-xl+.8),(0,xr-xl+.8)],m['zinc'],(xl-.4,y,z),'X',24)); g.append(screw('hex',.19,.9,(xl-.30,y,z),'-X',m['zinc'],sx+sy)); g.append(washer(.19,(xr+.24,y,z),'X',m['zinc'])); g.append(nut(.19,(xr+.30,y,z),'X',m['zinc']))
    # крыльчатка
    fx=xr+.75; prof=lambda k: [(1.0+2.75*i/12)*np.array([math.cos(T*k/13+.75*(i/12)**1.25),math.sin(T*k/13+.75*(i/12)**1.25)]) for i in range(13)]
    rot.append(X(ext('fandisc',[circ(3.85,128),circ(.5,32)],.16,m['alu'],.05,3),fx)); rot.append(lz('fanhub',[(.5,-.1),(1.0,-.1),(1.05,1.25),(.9,1.4),(.5,1.4)],m['alu'],(fx,0,MZ),'X',rad=.08))
    bl=[]; c=prof(0); nn=[]
    for i in range(13): d=c[min(i+1,12)]-c[max(i-1,0)]; d=d/np.linalg.norm(d); nn.append(np.array([-d[1],d[0]]))
    lp=[tuple(p+q*.055) for p,q in zip(c,nn)]+[tuple(p-q*.055) for p,q in zip(c[::-1],nn[::-1])]; b0=ext('blade',[lp],1.25,m['alu'],.035,2)
    for k in range(13): o=b0 if k==0 else inst(b0); X(o,fx+.10,T*k/13); rot.append(o)
    # тонкое кольцо-бандаж лопаток и гайка вала
    rot.append(lz('fanring',[(3.62,1.22),(3.85,1.22),(3.85,1.36),(3.62,1.36),(3.62,1.22)],m['alu'],(fx,0,MZ),'X',128,.03)); rot.append(nut(.30,(fx+1.42,0,MZ),'X',m['zinc'])); 
    # тепловая защита на катушке + проводка
    tx=x1+1.42; tc=Vector((tx,-3.42,MZ+1.62)); tu=Vector((0,.54,.84)); tv=Vector((0,-.84,.54))
    g.append(lz('thermo',[(0,-.75),(.27,-.75),(.33,-.68),(.33,.60),(.22,.72),(0,.75)],m['steel'],tc,'Y',40)); g[-1].rotation_euler.rotate_axis('X',1.0)
    slv=lz('sleeve',[(.345,-.48),(.40,-.50),(.40,.44),(.345,.46)],P('d_sleeve',(.80,.76,.60),0,.35)[0],tc,'Y',40); slv.rotation_euler.rotate_axis('X',1.0); g.append(slv)
    for d in (-.30,.26): g.append(wires('tie',[([tuple(tc+tu*(d+e)+Vector((1,0,0))*.44*math.cos(q)+tv*.44*math.sin(q)) for q in np.linspace(0,T,24)[:-1]],True) for e in (-.035,.035)],.034,m['lace']))
    def lead(col,pts,r=.115): return tube('lead',bez(pts,14),r,m[col],res=4)
    g+=[lead('white',[(tx,-3.02,MZ+2.25),(tx+.05,-2.7,MZ+2.75),(tx+.6,-1.4,MZ+3.7),(tx+2.0,-.4,MZ+4.15),(xr-.9,.6,MZ+3.6),(xr-.6,2.3,MZ+3.0)]),lead('white',[(tx,-3.82,MZ+.99),(tx+.12,-4.05,MZ+.62),(bxx-.55,-4.75,MZ+.75),(bxx+.45,-5.0,MZ+.55),(bxx+.45,-5.25,MZ+.02)])]
    for col,dy in (('red',-1),('blue',1)):
        g.append(lead(col,[(bxx+.45,dy*5.25,MZ),(bxx+.45,dy*5.9,MZ-.2),(bxx+.2,dy*5.8,MZ-1.8),(bxx-.6,dy*4.8,MZ-3.6),(bxx-1.6,dy*3.2,MZ-4.75),(bxx-3.2,dy*.55,MZ-5.0),(bxx-4.4,dy*.18,MZ-5.05)]))
    cn=(bxx-5.0,0,MZ-5.05); g.append(bx('conn',(1.35,1.15,.75),cn,m['white'],.08,3)); g.append(bx('conn2',(.55,1.3,.9),(cn[0]-.55,0,cn[2]),m['white'],.06,2))
    for z_ in (.18,): g.append(wires('ziptie',[([(bxx-2.5+d,.95*math.cos(p),MZ-4.92+.24*math.sin(p)) for p in np.linspace(0,T,30)[:-1]],True) for d in (-.08,0,.08)],.05,m['blk']))
    return g,rot
# ================= РЕДУКТОР
def gearbox(m):
    g=[]; pin=[]; lay=[]; big=[]; ax=(LX,0,MZ)
    # коническая пара 13/39
    p=bevel_gear('bpin',1.2,13,1.25,math.degrees(math.atan(13/39)),m['gear'],.42,.55); place(p,ax,'-X',math.pi/13); pin.append(p)
    pin.append(lz('pinhub',[(.42,0),(.80,0),(.84,.06),(.84,.85),(.78,.92),(.42,.92)],m['gear'],(LX+4.1,0,MZ),'X',48)); pin.append(screw('soc',.11,.3,(LX+4.6,0,MZ+.80),'Z',m['zinc']))
    b=bevel_gear('bwheel',3.6,39,1.25,math.degrees(math.atan(39/13)),m['gear'],.55,.55); place(b,ax,'Z'); lay.append(b)
    lay.append(ext('bw_web',[circ(2.5,96),circ(.5,32)]+[circ(.38,28,(1.55*math.cos(T*i/6),1.55*math.sin(T*i/6)))[::-1] for i in range(6)],.42,m['gear'],.04,z0=0)); place(lay[-1],(LX,0,MZ-1.86))
    lay.append(lz('bw_hub',[(.5,0),(.95,0),(1.0,.05),(1.0,1.35),(.94,1.42),(.5,1.42)],m['gear'],(LX,0,MZ-2.35),'Z',56)); lay.append(lz('layshaft',[(0,-1.4),(.44,-1.4),(.5,-1.34),(.5,4.0),(.44,4.06),(.0,4.06)],m['steel'],(LX,0,GZ-.0),'Z',48)); lay.append(nut(.32,(LX,0,GZ+3.2),'Z',m['zinc'],.36))
    lay+=[place(o,(LX,0,GZ),'Z',.0) for o in hgear('lpin',1.32,14,1.55,m['gear'],-15,.5)]
    big+=[place(o,(BX,0,GZ+.08),'Z',math.pi/53) for o in hgear('big',4.98,53,1.35,m['gear'],15,.62,web=(4.25,.55),holes=6,hub=(1.35,1.75))]
    big.append(lz('outshaft',[(0,-3.6),(.54,-3.6),(.62,-3.5),(.62,2.0),(.54,2.08),(.2,2.08),(.14,1.9),(0,1.9)],m['steel'],(BX,0,GZ),'Z',56)); big.append(bx('key',(.22,.30,1.5),(BX+.62,0,GZ+.78),m['steel'],.03,2))
    big.append(wires('circlip',[([(BX+.70*math.cos(a),.70*math.sin(a),GZ+1.66) for a in np.linspace(.4,T-.4,40)],False)],.06,m['carbon']))
    # литой поддон редуктора с рёбрами, бобышками, гнёздами подшипников
    A=[]; R1,R2=5.75,2.6
    for a in np.linspace(math.radians(62),T-math.radians(62),50): A.append((BX+R1*math.cos(a),R1*math.sin(a)))
    A+= [(LX+.4,-3.7),(1.9,-3.5),(1.9,3.5),(LX+.4,3.7)]; A=rpoly(A,[.5]*50+[1.2,.6,.6,1.2],4)
    tr=ext('tray',[A,circ(1.35,56,(BX,0))[::-1],circ(1.05,48,(LX,0))[::-1]]+[rpoly([(BX+4.3*math.cos(a)+dx,4.3*math.sin(a)+dy) for dx,dy in ((-.7,-.35),(.7,-.35),(.7,.35),(-.7,.35))],.3,5)[::-1] for a in (2.3,3.98)],.42,m['cast'],.10,3,z0=GZ-.98); g.append(tr)
    wall=[(x*1,y*1) for x,y in A]; ce=np.array([-6.5,0]); inn=[]
    for x,y in A: d=np.array([x,y])-ce; L=np.linalg.norm(d); inn.append(tuple(ce+d*(L-.28)/L))
    g.append(ext('traywall',[A,inn[::-1]],.75,m['cast'],.07,3,z0=GZ-.98))
    g+=[lz('seat',[(1.35,-.55),(1.85,-.55),(1.9,-.45),(1.9,.5),(1.8,.6),(1.35,.6)],m['cast'],(BX,0,GZ-.75),'Z',rad=.05)]; g+=bearing('bb',.62,1.35,.7,(m['steel'],m['brass'],m['blk']),(BX,0,GZ-.62)); g+=[lz('seat2',[(1.05,-.35),(1.45,-.35),(1.5,-.3),(1.5,.35),(1.4,.42),(1.05,.42)],m['cast'],(LX,0,GZ-.75),'Z',rad=.05)]; g+=bearing('bl',.5,1.05,.5,(m['steel'],m['brass'],m['blk']),(LX,0,GZ-.55))
    for a in (1.45,2.05,2.6,3.14,3.68,4.23,4.83):                    # радиальные рёбра
        r=bx('ribt',(3.5,.20,.42),(0,0,0),m['cast'],.07,2); r.matrix_world=Matrix.Translation((BX,0,GZ-.48))@Matrix.Rotation(a,4,'Z')@Matrix.Translation((3.6,0,0)); g.append(r)
    # стойка подшипника вала мотора
    st=ext('stand',[rpoly([(-1.0,-2.1),(5.0,-2.9),(5.0,2.9),(-1.0,2.1),(-1.75,0)],[.9,.3,.3,.9,1.6],8),circ(1.12,48)[::-1],rpoly([(1.9,-.9),(4.1,-1.35),(4.1,1.35),(1.9,.9)],.35,5)[::-1]],.55,m['cast'],.09,3,z0=-.27); place(st,(1.25,0,MZ),'X'); g.append(st); g+=bearing('bs',.5,1.12,.6,(m['steel'],m['brass'],m['blk']),(1.25,0,MZ),'X')
    for sy in (-1,1): g.append(bx('foot',(1.5,.24,2.2),(.55,sy*2.45,GZ+.4),m['cast'],.08,2,(0,.5,0)))
    for x,y in [(BX+5.25*math.cos(a),5.25*math.sin(a)) for a in (1.75,2.85,3.43,4.53)]+[(1.35,3.0),(1.35,-3.0),(LX+.5,3.2),(LX+.5,-3.2)]:
        g.append(lz('boss_',[(.2,0),(.50,0),(.50,.52),(.44,.58),(.2,.58)],m['cast'],(x,y,GZ-.56),'Z',36)); g.append(screw('hex',.17,1.1,(x,y,GZ+.03),'Z',m['zinc'],x*3))
    # консоль под мотор
    for sy in (-1,1):
        g.append(ext('beam',[rpoly([(0,-.45),(9.0,-.45),(9.0,.45),(0,.45)],.3,5),rpoly([(1.2,-.16),(7.6,-.16),(7.6,.16),(1.2,.16)],.15,4)[::-1]],.5,m['cast'],.08,3)); place(g[-1],(1.6,sy*3.0,GZ-.92)); g.append(bx('pad',(.8,1.0,.9),(4.05,sy*3.3,GZ-.22),m['cast'],.1,2)); g.append(bx('pad',(.8,1.0,.55),(9.9,sy*3.1,GZ-.22),m['rubber'],.1,2))
    return g,pin,lay,big
# ================= ПЛАНЕТАРНЫЙ УЗЕЛ
def planetary(m):
    ring=[]; car=[]; Rr=4.4; Rp=Rr-OFF; z0=28.55; dark=P('d_carrier',(.010,.010,.011),0,.30)[0]
    ring.append(lz('collar',[(5.05,-.05),(6.55,-.05),(6.85,.25),(6.95,2.35),(6.95,2.9),(6.2,2.9),(6.2,2.45),(5.05,2.45),(5.05,-.05)],bpy.data.materials['graphite'],(BX,0,z0),'Z',192,.08)); ring.append(place(ring_gear('ringg',Rr,44,5.04,1.5,m['gear']),(BX,0,z0+.72)))
    for i in range(6): a=T*i/6+.3; ring.append(lz('rb',[(.2,0),(.46,0),(.46,.4),(.4,.46),(.2,.46)],bpy.data.materials['graphite'],(BX+5.75*math.cos(a),5.75*math.sin(a),z0+2.42),'Z',32)); ring.append(screw('pan',.17,1.3,(BX+5.75*math.cos(a),5.75*math.sin(a),z0+2.9),'Z',m['zinc'],i))
    for i in range(3): a=T*i/3; ring.append(bx('bayo',(.34,1.8,.35),(BX+7.0*math.cos(a),7.0*math.sin(a),z0+1.2),bpy.data.materials['graphite'],.1,2,(0,0,a)))
    # водило: чёрный диск, овальная бобышка (фото 21), выходной вал с байонетным штифтом
    car.append(lz('cdisc',[(.6,.62),(1.5,.62),(1.5,.42),(4.75,.42),(4.95,.25),(4.95,-.05),(4.7,-.38),(4.1,-.55),(.6,-.62)],dark,(BX,0,z0),'Z',192,.07)); px=BX+OFF
    ov=[(OFF+1.15*math.cos(a),1.15*math.sin(a)) for a in np.linspace(-math.pi/2,math.pi/2,24)]+[(-.7+1.15*math.cos(a),1.15*math.sin(a)) for a in np.linspace(math.pi/2,1.5*math.pi,24)]
    car.append(place(ext('oval',[ov],.75,dark,.18,5),(BX,0,z0-1.32))); car.append(screw('pan',.24,.3,(BX-.35,0,z0-1.30),'-Z',m['zinc'],.5))
    car.append(lz('oshaft',[(0,-3.15),(.52,-3.15),(.62,-3.02),(.62,-.92),(.56,-.90),(.56,-.80),(.62,-.78),(.62,2.35),(.5,2.4),(0,2.4)],m['steel'],(px,0,z0-.6),'Z',64)); car.append(lz('opin',[(0,-1.02),(.17,-1.02),(.20,-.98),(.20,.98),(.17,1.02),(0,1.02)],m['steel'],(px,0,z0-2.95),'Y',32)); car.append(place(ext('ow',[circ(.98,56),circ(.63,40)],.14,m['steel'],.03,2),(px,0,z0-1.47)))
    car.append(lz('seal',[(.63,0),(.82,0),(.90,.05),(.90,.12),(.63,.12)],m['rubber'],(px,0,z0-1.60),'Z',56))
    pl=hgear('planet',Rp,15,1.25,m['gear'],0,.62); [place(o,(px,0,z0+.84)) for o in pl]; car+=pl; car.append(nut(.40,(px,0,z0+2.0),'Z',m['zinc'],.4)); car.append(washer(.42,(px,0,z0+1.92),'Z',m['zinc']))
    car.append(place(ext('drivehub',[circ(1.02,64),rpoly([(-.62,-.38),(-.30,-.62),(.30,-.62),(.62,-.38),(.62,.38),(.30,.62),(-.30,.62),(-.62,.38)],.08,3)[::-1]],.5,m['gear'],.06,2),(BX,0,z0+.60)))
    return ring,car
# ================= НАСАДКИ (0,0,0 — верх втулки, ось Z вниз)
def socket(m,mt,r=1.12,L=2.6,name='sock'):
    """втулка с отверстием и байонетной прорезью под штифт"""
    n=96; vs=[]; zs=[0,-.08]+list(np.linspace(-.12,-L+.1,48))+[-L]; W=.70
    o=lz(name,[(.64,-L+.3),(.64,-.10),(.70,-.02),(r-.10,0),(r,-.09),(r,-L)],mt,n=n); bm=bmesh.new(); bm.from_mesh(o.data)
    bm.free()
    sol=lathe(name+'c',[(0,-L),(r,-L),(r,-.09),(r-.09,0),(0,0)],mt,n=n); bpy.data.objects.remove(o)
    cut=[]
    c=lathe('c',[(0,-1.9),(.64,-1.9),(.64,-.05),(.70,.02),(.70,.3),(0,.3)],mt,n=64); cut.append(c)
    for s in (0,math.pi):
        q=ext('c',[rpoly([(-.23,.6),(-.23,-1.15),(.95,-1.15),(1.02,-.62),(.70,-.70),(.23,-.68),(.23,.6)],[.01,.2,.12,.12,.1,.12,.01],5)],2,mt,.001,0,z0=.3); q.matrix_world=Matrix.Rotation(s,4,'Z')@Matrix.Rotation(-math.pi/2,4,'X')@Matrix.Scale(1,4); q.data.transform(Matrix.Diagonal((1,-1,1,1))); q.data.flip_normals(); cut.append(q)
    for c in cut: md=sol.modifiers.new('b','BOOLEAN'); md.operation='DIFFERENCE'; md.object=c; md.solver='EXACT'
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(sol.evaluated_get(dg)); [bpy.data.objects.remove(c) for c in cut]; bpy.data.objects.remove(sol); me.set_sharp_from_angle(angle=math.radians(35)); return link(bpy.data.objects.new(name,me))
def sweep(name,path,sec,m,cyc=False):
    """протяжка: sec(u)->(полуширина в плоскости, полутолщина, степень) — литой профиль, а не круглая труба"""
    p=np.array(path,float); n=len(p); K=28; vs=[]; fs=[]
    for i in range(n):
        a,b=(p[(i-1)%n],p[(i+1)%n]) if cyc else (p[max(i-1,0)],p[min(i+1,n-1)]); t=(b-a)/np.linalg.norm(b-a); y=np.array([0,1.,0]); y=y-t*(y@t); y/=np.linalg.norm(y); s=np.cross(t,y); w,h,e=sec(i/(n-1))
        for k in range(K): q=T*k/K; c_,s_=math.cos(q),math.sin(q); vs.append(tuple(p[i]+s*w*np.sign(c_)*abs(c_)**(2/e)+y*h*np.sign(s_)*abs(s_)**(2/e)))
    for i in range(n if cyc else n-1):
        j=(i+1)%n
        for k in range(K): l=(k+1)%K; fs.append((i*K+k,i*K+l,j*K+l,j*K+k))
    if not cyc: fs+=[tuple(range(K))[::-1],tuple((n-1)*K+k for k in range(K))]
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); o=M.add(name,me,m); me.set_sharp_from_angle(angle=math.radians(50)); return o
def flange(m,r,z): return lz('disc',[(1.0,z-.03),(1.3,z-.10),(1.7,z-.13),(r-.12,z-.02),(r,z+.02),(r,z+.08),(r-.12,z+.09),(1.7,z-.03),(1.3,z),(1.0,z+.05)],m,n=160,sharp=60)
def hook(m):
    mt=m['mirror']; s=.0415; ax=74.5*1.0; P_=lambda u,v:(( u-240)*s*.63,0,-(848-v)*s*.63)     # пиксели фото 15 (масштаб листа 3.16)
    o=[socket(m,mt,1.18,2.4),flange(mt,4.6,-1.55)]
    o.append(lz('bullet',[(1.18,-2.3),(1.42,-2.45),(1.42,-4.9),(1.36,-5.5),(1.12,-6.1),(.72,-6.45),(0,-6.6)],mt,n=96,rad=.12,sharp=70)); o.append(lz('plug',[(0,.0),(.42,.0),(.46,.03),(.46,.2),(0,.2)],m['steel'],(-.35,-1.52,-3.85),'Y',40))
    arm=bez([P_(262,655),P_(330,640),P_(400,628),P_(448,612),P_(462,580),P_(450,530),P_(420,460),P_(375,400),P_(342,335),P_(318,250),P_(303,170),P_(297,95),P_(292,45),P_(270,22),P_(235,24)],9)
    def sec(u):
        k=M.step(.0,.30,np.array(u)); return (float(1.12-.52*k)+.0,float(.72-.10*k),2.6-.5*float(k))
    o.append(sweep('hookarm',arm,sec,mt))
    bl=[P_(285,8),P_(240,12),P_(180,26),P_(116,40),P_(114,102),P_(160,88),P_(225,64),P_(272,40)]; q=ext('blade',[rpoly([(a[0],a[2]) for a in bl],[.25,.3,.3,.08,.08,.3,.3,.2],5)],.34,mt,.12,4,z0=-.17); place(q,(0,0,0),'-Y'); o.append(q); return o
def beater(m):
    mt=m['mirror']; s=.0263; P_=lambda u,v:((u-750)*s,0,-(573-v)*s)
    o=[socket(m,mt,1.14,2.3),flange(mt,3.25,-1.65)]
    o.append(lz('bcol',[(1.14,-2.2),(1.30,-2.32),(1.30,-3.75),(1.22,-4.25),(.95,-4.65),(.5,-4.85),(0,-4.9)],mt,n=96,rad=.12,sharp=70)); o.append(screw('pan',.24,.2,(0,-1.27,-2.95),'-Y',m['steel'],.7))
    L=[(700,428),(640,428),(580,420),(538,398),(516,362),(510,310),(518,250),(540,185),(574,120),(620,62),(680,24)]; loop=[P_(*q) for q in L]+[P_(750,12)]+[P_(1500-u,v) for u,v in L[::-1]]+[P_(750,430)]; k=len(loop); B=bez(loop+loop[:2],10)[:-10][:k*10]
    o.append(sweep('frame',B,lambda u:(.50,.34,3.2),mt,True))
    for w,q in ((.40,[(750,440),(752,390),(750,330),(738,260),(712,195),(672,145),(630,114),(600,104)]),(.34,[(708,192),(740,155),(790,105),(848,62)]),(.34,[(756,322),(800,282),(860,243),(945,208)])): o.append(sweep('rib',bez([P_(*a) for a in q],9),lambda u,w=w:(w,.27,3.0),mt))
    for sx in (-1,1): o.append(sweep('fork',bez([(sx*.62,0,-3.9),(sx*1.0,0,-4.35),P_(750+sx*62,430)],8),lambda u:(.52,.42,2.4),mt))
    return o
def whisk(m,k=.0735):
    o=[socket(m,m['alu'],1.12,2.55),lz('wcap',[(1.12,-2.45),(1.24,-2.62),(1.62,-2.95),(1.70,-3.10),(1.70,-3.32),(1.62,-3.42),(.72,-3.42),(.66,-3.52),(0,-3.55)],m['alu'],n=96,rad=.06)]
    prof=[(0,43.5),(7,51),(14,57.5),(24,67),(36,78),(46,87),(54,92.5),(62,95),(72,95),(84,92.5),(96,88.5),(108,83),(120,76.5),(132,69),(144,60),(156,50),(166,39.5),(174,28.5),(180,17),(183,8)]; ps=[]; w=[]
    for j in range(6):
        sr,sh=(1,1) if j%2==0 else (.86,.885); a=math.pi*j/6+.12; half=[(.95,-3.30),(1.45,-3.36),(2.3,-3.40)]+[(r*k*sr,-3.42-h*k*sh) for h,r in prof]; tip=-3.42-185*k*sh-.065*j; full=half+[(0,tip)]+[(-r,h) for r,h in half[::-1]]
        ps.append((bez([(r*math.cos(a),r*math.sin(a),h) for r,h in full],6),False))
    o.append(wires('wire',ps,.095,m['mirror'],4)); 
    for z_,r_ in ((-3.42-185*k-.12,.20),(-3.42-185*k*.885-.12,.19)): o.append(wires('knot',[([(r_*math.cos(a),r_*math.sin(a),z_) for a in np.linspace(0,T,25)[:-1]],True)],.07,m['mirror'],3))
    return o
# ================= ЭЛЕКТРОНИКА, РЫЧАГ, ОСНОВАНИЕ
def electronics(m):
    pcb=[]; cx,cz=13.45,27.1; y=-7.0
    b=ext('pcb',[rpoly([(-2.95,-2.2),(2.95,-2.2),(2.95,2.2),(-2.95,2.2)],.25,4)]+[circ(.17,20,(sx*2.7,sz*1.95))[::-1] for sx in (-1,1) for sz in (-1,1)],.16,m['pcb'],.01,1); place(b,(cx,y,cz),'-Y'); pcb.append(b)
    def comp(u,v,w,h,d,mt,bev=.02): pcb.append(bx('comp',(w,d,h),(cx+u,y+d/2+.0,cz+v),m[mt],bev,2))
    def pins(u,v,n,p,side,mt='solder'):
        for i in range(n): comp(u+(i-(n-1)/2)*p,v+side,.05,.16,.05,mt,.005)
    comp(-.2,.2,1.3,1.3,.20,'chip',.03); [pins(-.2,.2,12,.1,s*.72) for s in (-1,1)]
    comp(1.7,.9,.9,.62,.18,'chip'); [pins(1.7,.9,7,.12,s*.38) for s in (-1,1)]
    comp(-2.1,1.25,.55,.22,.28,'solder',.08)
    for u,v,r,h in ((2.2,-1.2,.36,.95),(1.35,-1.3,.27,.75),(-2.3,-.2,.27,.7)): pcb.append(lz('elco',[(0,0),(r,0),(r,h*.12),(r*.93,h*.16),(r,h*.2),(r,h*.94),(r*.9,h),(0,h)],m['blk'],(cx+u,y,cz+v),'Y',32)); pcb.append(lz('elcot',[(0,h+.003),(r*.82,h+.003)],m['solder'],(cx+u,y,cz+v),'Y',32))
    for i in range(26): u,v=RND.uniform(-2.7,2.7),RND.uniform(-2.0,2.0); (abs(u+.2)>.95 or abs(v-.2)>.95) and comp(u,v,.20,.11,.09,RND.choice(['ceram','chip','ceram']),.01)
    comp(-.6,-1.85,1.6,.55,.62,'white',.05); rb=[]
    for i in range(6): d=(i-2.5)*.17; pcb.append(tube('ribbon',bez([(cx-.6+d,y+.6,cz-1.85),(cx-.6+d,y+1.6,cz-2.0),(cx-.9+d,y+2.3,cz-3.2),(cx-1.0+d,y+2.0,cz-4.4)],10),.075,m[('red','blk','blk','white','blk','blue')[i]],res=3))
    for sx in (-1,1):
        for sz in (-1,1): pcb.append(screw('pan',.13,.5,(cx+sx*2.7,y+.0,cz+sz*1.95),'Y',m['zinc'],sx))
    # спираль-подсветка: сетка дорожек спереди платы — светодиоды
    for i in range(4): pcb.append(bx('led',(.95,.35,1.35),(cx-1.6+i*1.07,y-.30,cz+.55),m['blk'],.05,2))
    pot=[]; kx,kz=13.0,10.6; y0=-7.6                               # переменный резистор ручки
    pot.append(lz('potb',[(0,0),(1.15,0),(1.2,.05),(1.2,.95),(1.1,1.05),(0,1.05)],m['zinc'],(kx,y0,kz),'Y',72,.05)); pot.append(lz('potn',[(0,0),(.48,0),(.48,1.1),(.42,1.15),(0,1.15)],m['brass'],(kx,y0,kz),'-Y',48)); pot.append(nut(.50,(kx,y0-.55,kz),'-Y',m['zinc'],.28)); pot.append(washer(.50,(kx,y0-.45,kz),'-Y',m['zinc'],1.9))
    pot.append(lz('pots',[(0,0),(.30,0),(.30,3.4),(.25,3.48),(0,3.48)],m['steel'],(kx,y0-1.0,kz),'-Y',40)); pot.append(ext('potp',[rpoly([(-1.0,-.9),(1.0,-.9),(1.0,.3),(-1.0,.3)],.1,3)],.14,m['pcb'],.01,1)); place(pot[-1],(kx,y0+.35,kz-1.4),'-Y')
    for i,c in enumerate(('red','blue','blk')): pot.append(tube('potw',bez([(kx-.6+.6*i,y0+.45,kz-2.0),(kx-.6+.6*i,y0+1.4,kz-2.8),(kx-1+.4*i,y0+3.0,kz-1.5),(kx-1+.3*i,y0+3.6,kz+2)],10),.09,m[c],res=3))
    return pcb,pot
def lowbits(m):
    o=[]; zz=18.86
    hx=17.2                                                        # петля откидной головы: ось, проушины, пружина
    o.append(lz('hpin',[(0,-5.6),(.34,-5.6),(.40,-5.5),(.40,5.5),(.34,5.6),(0,5.6)],m['steel'],(hx,0,19.75),'Y',48))
    for y in (-4.6,-1.5,1.5,4.6): q=ext('ear',[[(-1.1,-.95),(1.1,-.95)]+[(.75*math.cos(a),.75*math.sin(a)) for a in np.linspace(-.2,math.pi+.2,20)],circ(.42,28)[::-1]],.5,m['cast'],.07,3,z0=-.25); place(q,(hx,y,19.75),'-Y'); o.append(q)
    for s in (-1,1):
        hel=[]; 
        for i in range(330): a=T*i/30; hel.append((hx+.62*math.cos(a),s*(1.85+.0072*i),19.75+.62*math.sin(a)))
        o.append(tube('tors',[(hx+.62,s*1.85,18.9)]+hel+[(hx-1.6,s*4.23,19.3)],.10,m['steel'],res=4))
    for sy in (-1,1): o.append(wires('cable',[(bez([(6.5+dx,sy*4.5+dy,16.5),(6.5+dx,sy*4.5+dy,18.9),(7.0+dx,sy*4.3+dy,20.6+dz),(8.4+dx,sy*3.6+dy,21.0+dz)],10),False) for dx,dy,dz in ((-.14,.1,0),(.14,.1,.1),(0,-.14,-.1))],.12,m['red' if sy<0 else 'blk'],3)); o.append(lz('grom',[(.30,-.2),(.62,-.2),(.62,-.06),(.5,0),(.62,.1),(.62,.24),(.30,.24)],m['rubber'],(6.5,sy*4.5,zz),'Z',40))
    lt=ext('latch',[rpoly([(-1.5,-.8),(1.5,-.8),(1.5,.8),(-1.5,.8)],.3,5),rpoly([(-.75,-.35),(.75,-.35),(.75,.35),(-.75,.35)],.15,4)[::-1]],.45,m['zinc'],.07,3); place(lt,(11.4,-3.2,zz)); o.append(lt); o.append(lz('latchp',[(0,0),(.42,0),(.42,.85),(.30,1.0),(0,1.0)],m['steel'],(11.4,-3.2,zz),'Z',40))
    for x,y in ((7.4,6.0),(7.4,-6.2),(15.0,6.0),(15.2,-6.0),(9.3,0),(13.8,3.4)): o.append(screw('pan',.22,.8,(x,y,zz),'Z',m['zinc'],x))
    for sy in (-1,1): o.append(bx('guide',(5.2,.25,.5),(11.6,sy*5.1,zz+.2),m['abs'],.08,2))
    for x,y in ((-15.5,6),(-15.5,-6),(16.5,7),(16.5,-7)): o.append(lz('rfoot',[(0,-.05),(1.15,-.05),(1.35,.12),(1.35,.62),(0,.62)],m['rubber'],(x,y,0),'Z',56))
    # чёрная прокладка в стыке головы и колонны
    from skimage.measure import find_contours
    xs=np.arange(0,21.5,.1); ys=np.arange(-9.5,9.5,.1); X,Y=np.meshgrid(xs,ys,indexing='ij'); f=M.sdf(X,Y,np.full_like(X,20.0)); B=[]
    for dep in (.11,.30): c=max(find_contours(f,-dep),key=len)[:-1]; c=c[::2]*.1+np.array([xs[0],ys[0]]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[c,c[:1]],axis=0),axis=1))]; i0=int(np.argmin(np.arctan2(c[:,1],c[:,0]-11)**2)); q=np.linspace(0,L[-1],401)[:-1]; cc=np.r_[c,c[:1]]; r=np.c_[np.interp((q+L[i0])%L[-1],L,cc[:,0]),np.interp((q+L[i0])%L[-1],L,cc[:,1])]; B.append(r)
    k=400; zz_=[M.zseam(B[0][:,0],B[0][:,1])]; vs=[]; 
    for r,dz in ((B[0],-.30),(B[0],.34),(B[1],.34),(B[1],-.30)): vs+=[(x,y,z+dz) for (x,y),z in zip(r,zz_[0])]
    me=bpy.data.meshes.new('gasket'); me.from_pydata(vs,[],[(a*k+i,a*k+(i+1)%k,((a+1)%4)*k+(i+1)%k,((a+1)%4)*k+i) for a in range(4) for i in range(k)]); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); o.append(M.add('gasket',me,P('d_gasket',(.004,.004,.004),0,.9,Specular_IOR_Level=.1)[0])); me.set_sharp_from_angle(angle=math.radians(40))
    # посадочное место чаши
    o.append(lz('bseat',[(5.4,7.36),(5.6,7.55),(7.1,7.55),(7.3,7.36)],m['rubber'],(BX,0,0),'Z',128,.08))
    # шнур питания сзади справа
    o.append(lz('relief',[(.28,0),(.62,0),(.62,.3),(.52,.34),(.52,.6),(.46,.64),(.46,.95),(.40,1.0),(.40,1.35),(.34,1.4),(.33,2.0),(.28,2.0)],m['blk'],(20.6,3.0,3.0),'X',32)); o.append(tube('cord',bez([(21.0,3.0,3.0),(23.0,3.1,2.9),(25.2,4.0,1.5),(27.0,7.0,.36),(28.0,12.5,.34),(26.0,18.5,.34),(24.0,25,.34),(24.6,30.5,.34),(24.8,32.6,.10),(24.95,33.9,-1.2),(25,34.3,-4),(25,34.4,-14),(25,34.4,-34),(25,34.4,-60)],16),.30,m['blk'],res=6))
    return o
def build():
    M.build(); import panel; panel.apply(); m=mats(); mg=motor(m); gb=gearbox(m); rg,cr=planetary(m); pcb,pot=electronics(m); lo=lowbits(m)
    N=lambda *a:[o for o in bpy.data.objects if o.name.split('.')[0] in a]
    grp('cap',N('cap')); grp('head',N('head','logo','icons','g')); grp('low',N('low','lock'),lo)
    grp('frame',N('disp_back')); grp('glass',N('disp_glass','disp')); grp('pcb',pcb); grp('lever',N('lever','lever_ring','lever_hole')); grp('dial',N('dial','scale')); grp('glow',N('glow')); grp('knob',N('knob','knob_cap','mark')); grp('pot',pot)
    grp('bowl',N('bowl','bowl_in','rim','foot','handle','bracket','Sphere')); grp('lid',N('lid','lid_edge','lid_ring','chute','chute_floor','chute_edge','Cube'))
    grp('motor',mg[0],gb[0]); grp('rotor',mg[1],gb[1]); grp('lay',gb[2]); grp('big',gb[3]); grp('ring',rg); grp('carrier',cr)
    grp('whisk',whisk(m)); grp('hook',hook(m)); grp('beater',beater(m))
    for i,(x,y) in enumerate(M.BOSS): grp(f's{i}',screw('pan',.24,2.6,(x,y,40.45),'Z',m['zinc'],i*.7))
    # лепестки-дисплей: припарковать пустышки в осях деталей
    piv=dict(rotor=(0,0,MZ),lay=(LX,0,GZ),big=(BX,0,GZ),carrier=(BX,0,28.5),knob=(13.0,-8.8,10.6),lever=(9.9,-8.8,17.45)); bpy.context.view_layer.update()
    for k,L in G.items():
        e=link(bpy.data.objects.new('G_'+k,None)); e.location=piv.get(k,(0,0,0)); e.rotation_mode='XYZ'; bpy.context.view_layer.update()
        for o in L: w=o.matrix_world.copy(); o.parent=e; o.matrix_parent_inverse=e.matrix_world.inverted(); o.matrix_world=w
    q=bpy.data.objects.get('piv_knob'); q and bpy.data.objects.remove(q)
    left=[o.name for o in bpy.data.objects if o.type!='EMPTY' and not o.parent]; print('без группы:',left)
