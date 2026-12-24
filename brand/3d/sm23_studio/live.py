"""«Живые» планы AT-SM23: настоящая макрооптика, мягкое золотое свечение вместо комнаты, движение деталей, скользящий свет.
python3 live.py still ПЛАН КАДР[,..] OUT.png[,..] W SPP | python3 live.py anim DIR W SPP ПЛАН:A:B [ПЛАН:A:B ...]  (готовые кадры пропускаются)
Мука (план whisk) считается отдельно: flour.py. Для неё рядом с кадром пишется карта глубины f####_z.png"""
import sys, os, math, numpy as np
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D)
import bpy, scene, model, room
from mathutils import Vector
import proba as pr
lerp=scene.lerp; ez=pr.ez
TENT=float(os.environ.get('TENT','.10'))
ZA,ZB=map(float,os.environ.get('ZZ','-260,60').split(','))
LEN={'gnezdo':2,'whisk':96,'dial':72,'beater':42,'drums':42,'roller':42,'grinder':42,'jar':42,'hero':96,'pan':108,'logo':54,'lever':48,'rise':132,'orbit':216,'slicer':42,'pan2':192,'zay':2,'n1':64,'n2':64,'n3':64}
def build():
    global sc,co,L,W,PL,BN,G,TOP,O
    rb=room.build; RM=[]
    def wrap(): o_=bpy.data.objects; b=set(o_); rb(); RM.extend(o for o in o_ if o not in b)
    room.build=wrap; sc,co,L=scene.setup(); O=bpy.data.objects; co.data.sensor_height=36
    for o in RM:
        if o.name!='top': o.hide_render=True
    TOP=O['top']; base={o.name:o.hide_render for o in O}
    # задник: свечение вокруг точки
    bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=430,depth=1600,location=(0,0,0),end_fill_type='NOTHING'); b=bpy.context.object; b.name='glowwall'
    m=bpy.data.materials.new('glowwall'); m.use_nodes=True; N,K=m.node_tree.nodes,m.node_tree.links; N.clear(); b.data.materials.append(m)
    g=N.new('ShaderNodeNewGeometry'); s=N.new('ShaderNodeVectorMath'); s.operation='DISTANCE'; K.new(g.outputs['Position'],s.inputs[0]); s.name='c'
    def M(op,a,c):
        q=N.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,c)):
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: K.new(v,q.inputs[i])
        return q
    sg=M('DIVIDE',s.outputs['Value'],100.0); sg.name='s'; e=M('EXPONENT',M('MULTIPLY',M('POWER',sg.outputs[0],1.7).outputs[0],-1.0).outputs[0],0); mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.name='col'; mx.inputs[6].default_value=(1,.40,.12,1); mx.inputs[7].default_value=(1,.66,.35,1); K.new(e.outputs[0],mx.inputs[0]); em=N.new('ShaderNodeEmission'); K.new(mx.outputs[2],em.inputs[0]); gn=M('MULTIPLY',e.outputs[0],.2); gn.name='g'; 
    # студийная «палатка»: только в отражениях, чтобы сталь чаши читалась сталью, а не чёрным стеклом
    lp=N.new('ShaderNodeLightPath'); ge=N.new('ShaderNodeNewGeometry'); sx=N.new('ShaderNodeSeparateXYZ'); K.new(ge.outputs['Position'],sx.inputs[0]); rz=N.new('ShaderNodeMapRange'); rz.interpolation_type='SMOOTHERSTEP'; rz.inputs[1].default_value=ZA; rz.inputs[2].default_value=ZB; K.new(sx.outputs[2],rz.inputs[0]); rx=N.new('ShaderNodeMapRange'); rx.interpolation_type='SMOOTHERSTEP'; rx.inputs[1].default_value=230; rx.inputs[2].default_value=-420; rx.inputs[3].default_value=.04; rx.name='rx'; K.new(sx.outputs[0],rx.inputs[0])
    tn=M('MULTIPLY',M('MULTIPLY',lp.outputs['Is Glossy Ray'],M('MULTIPLY',rz.outputs[0],rx.outputs[0]).outputs[0]).outputs[0],TENT); tn.name='tent'; K.new(gn.outputs[0],em.inputs[1]); e2=N.new('ShaderNodeEmission'); e2.inputs[0].default_value=(1,.86,.70,1); K.new(tn.outputs[0],e2.inputs[1]); ad=N.new('ShaderNodeAddShader'); K.new(em.outputs[0],ad.inputs[0]); K.new(e2.outputs[0],ad.inputs[1]); ou=N.new('ShaderNodeOutputMaterial'); K.new(ad.outputs[0],ou.inputs[0]); m.cycles.emission_sampling='NONE'; BN=N
    # группы предметов
    G={}
    for o in O:
        if o.type=='EMPTY' and o.name not in('piv_knob','piv_whisk'): G[o.name]=list(o.children_recursive)
    ins=set(sum(G.values(),[]))|{O[k] for k in G}; G['mixer']=[o for o in O if o not in ins and o not in RM and o.type in('MESH','CURVE') and o.name!='glowwall']
    bw=('bowl','bowl_in','rim','foot','handle','bracket','lid','lid_edge','lid_ring','chute','chute_floor','chute_edge','hubw','w','Sphere','Cube'); G['bowlset']=[o for o in G['mixer'] if o.name.split('.')[0] in bw]
    # планетарный венчик (как в proba.py)
    import nasadki; nasadki.mats() if not nasadki.M else None
    b4=set(O); nasadki.whisk(); new=[o for o in O if o not in b4]; W=O.new('spinner',None); PL=O.new('planet',None)
    for o in (W,PL): sc.collection.objects.link(o)
    for o in new: o.parent=W
    PL.location=(pr.BX,0,0); W.parent=PL; W.location=(pr.OFF,0,pr.ZT); W.scale=(1,1,-1); dk=bpy.data.materials['dark']
    d=[model.lathe('pl_disc',model.fil([(0,27.55),(5.6,27.55),(5.95,27.8),(5.95,28.7)],.18),dk,(0,0,0),n=128),model.lathe('pl_boss',model.fil([(0,26.6),(1.75,26.6),(1.95,26.9),(2.1,27.6)],.15),dk,(pr.OFF,0,0),n=64),model.lathe('pl_ax',[(0,23.8),(.62,23.8),(.62,27)],bpy.data.materials['chrome'],(pr.OFF,0,0),n=48)]
    for o in d: o.parent=PL
    G['spin']=new+d
def show(*names,drop=()):
    for k,v in G.items():
        for o in v: o.hide_render=True
    for k in names:
        for o in G[k]: o.hide_render=False
    for k in drop:
        for o in G[k]: o.hide_render=True
def glow(at,cam,off,size,gain):
    """центр свечения: точка задника позади цели, off = сдвиг (вправо, вверх) в долях высоты кадра, size = размер в долях высоты кадра"""
    d=(Vector(at)-Vector(cam)).normalized(); c=Vector(cam); b=c.x*d.x+c.y*d.y; q=d.x**2+d.y**2; t=(-b+math.sqrt(b*b-q*(c.x**2+c.y**2-430**2)))/q; H=t*36/co.data.lens; r=d.cross(Vector((0,0,1))).normalized(); u=r.cross(d); p=c+d*t+r*off[0]*H+u*off[1]*H
    BN['c'].inputs[1].default_value=p; BN['s'].inputs[1].default_value=max(1,size*H); BN['g'].inputs[1].default_value=gain
def S(n,loc,at,pw,col=(1,.96,.92),sx=None,sy=None,sp=110):
    l=L[n]; l.hide_render=pw<=0; l.location=loc; scene.look(l,at); l.data.energy=pw; l.data.color=col; l.data.spread=math.radians(sp)
    if sx: l.data.size=sx; l.data.size_y=sy
def em(m,v): [n for n in bpy.data.materials[m].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Emission Strength'].default_value=v
def cam(f,loc,at,lens,foc,F,sway=1):
    c=co.data; c.lens=lens; co.location=loc; scene.look(co,at); c.dof.focus_distance=(Vector(foc)-co.location).length*1.0; c.dof.aperture_fstop=F/100   # 1 единица = 1 см
    w=lambda k,p:math.sin(f*k+p)+.6*math.sin(f*k*2.3+p*1.7); co.location+=Vector((w(.061,1),w(.047,2.3),w(.071,.4)))*.05*sway; g=.0007*sway; co.rotation_euler.x+=g*w(.083,.2); co.rotation_euler.z+=g*w(.067,1.4)
WARM=(1,.74,.44); GOLD=(1,.62,.30)
def ring(c,a,r,z): a=math.radians(a); return (c[0]+r*math.cos(a),c[1]+r*math.sin(a),z)
def product(f,n,c,h,a0,a1,H0,H1,zc0,zc1,F,foc,lens=85,off=(.05,.05),glo=.29,gain=.27,key=1,swp=1,rim=1):
    """предметный план: медленный наезд по дуге, блик проходит по металлу слева направо"""
    t=f/(n-1); e=.6*t+.4*ez(t); a=lerp(a0,a1,e); H=lerp(H0,H1,e); r=H*lens/36; at=(c[0],c[1],h); cam(f,(*ring(c,a,r,0)[:2],h+r*math.sin(math.radians(lerp(zc0,zc1,e)))),at,lens,foc,F,.6)
    am=(a0+a1)/2; mid=(*ring(c,am,r,0)[:2],co.location.z); glow(at,mid,off,glo,gain)
    S('rimL',ring(c,am-140,95,58),at,120000*rim,(1,.80,.56),18,70); S('rimR',ring(c,am+138,95,58),at,120000*rim,WARM,18,70)
    S('top',(c[0],c[1]+6,115),at,48000,(1,.93,.84),70,40,120); S('key',ring(c,am-62,120,55),at,60000*key,(1,.96,.92),34,110); S('fill',ring(c,am+66,120,32),at,26000*key,(.90,.95,1),26,90)
    s=lerp(-75,75,ez(t*1.15-.05)); S('sweep',ring(c,am+s,110,48),at,70000*swp,(1,.95,.88),9,90,100); S('wall',(0,0,-500),at,0)
def pose(s,f):
    BN['rx'].inputs[1].default_value=230; BN['rx'].inputs[2].default_value=-420; BN['tent'].inputs[1].default_value=TENT
    n=LEN[s]; t=f/(n-1); lit=1.0; kn=80.0; bpy.data.materials['graphite']; mt=False
    if s=='gnezdo':   # проверка гнезда с ракурса refs/11
        show('mixer',drop=('bowlset',)); cam(0,(-34,-95,52),(-3,0,9),70,(-10,-6,8),16,0); glow((-3,0,9),(-34,-95,52),(0,.2),.5,.2); S('top',(-10,30,110),(-8,0,5),260000,(1,1,1),90,90,150); S('key',(-80,-80,60),(-8,0,8),260000,(1,1,1),60,60); [S(q,(0,0,-500),(0,0,0),0) for q in ('rimL','rimR','fill','wall','sweep')]
    elif s=='whisk':
        show('mixer','spin',drop=('bowlset',)); e=.35*t+.65*ez(t); h=math.radians(lerp(-114,-80,e)); r=lerp(66,190,e); at=(lerp(-11.0,-1.0,e),-2,lerp(18.2,22.5,e)); loc=(at[0]+r*math.cos(h),r*math.sin(h),lerp(13,27,e)); cam(f,loc,at,80,(pr.BX,lerp(-3.5,-6.5,e),18),lerp(5.6,13,e)); glow(at,(at[0]-.16*r,-r,18),(lerp(.05,-.02,e),.03),lerp(.30,.25,e),.24)
        S('rimL',(-85,62,66),(-12,-4,18),150000,(1,.82,.60),16,70); S('rimR',(66,80,58),(0,-4,20),150000,WARM,16,80); S('key',(-85,-80,52),(-4,-6,20),lerp(26000,60000,e),(1,.95,.90),36,110); S('top',(-6,4,120),(-6,0,20),52000,(1,.90,.76),80,40,120); S('fill',(90,-85,34),(8,0,18),26000,(.88,.94,1),30,110); S('sweep',(lerp(-60,70,ez(t*1.1)),-95,60),(4,-8,24),70000*ez(t*1.6-.4),(1,.93,.84),9,100,100); S('wall',(0,0,-500),at,0)
        PL.rotation_euler[2]=pr.orbit(f); W.rotation_euler[2]=pr.spin(f); mt=True
    elif s=='dial':
        show('mixer'); e=.5*t+.5*ez(t); at=(lerp(12.6,12.3,e),-12,lerp(12.2,16.5,e)); h=math.radians(lerp(-58,-68,e)); r=lerp(38,64,e); cam(f,(at[0]+r*math.cos(h),at[1]+r*math.sin(h),at[2]+lerp(4,7,e)),at,85,(lerp(13.6,13.0,e),-13.4,lerp(10.8,13.5,e)),lerp(4.0,6.3,e)); glow(at,(at[0]+r*.45,at[1]-r*.9,20),(.2,.1),.4,.16)
        S('sweep',(lerp(-10,88,ez(t*1.05)),-80,48),(12,-10,14),74000,(1,.93,.84),9,90,100); S('top',(4,8,120),(4,0,20),46000,(1,.92,.80),95,40,120); S('rimR',(95,50,45),(5,0,20),90000,GOLD,16,120); S('rimL',(-95,45,42),(0,0,22),50000,GOLD,16,120); S('key',(-60,-95,60),(6,0,16),46000,(1,.96,.92),50,120); S('wall',(60,-200,50),(10,0,15),42000,(.95,.97,1),200,120,180); S('fill',(0,0,-500),at,0)
        on=ez((f-22)/15); kn=80*on; lit=ez((f-30)/8)
    elif s=='beater': show('beater','whisk','hook'); product(f,n,(-9.5,-38),9.6,-104,-80,31,27.5,10,7,4.5,(-9.5,-39.2,8),off=(.08,.06))
    elif s=='drums': show('drum','drum.001','drum.002'); product(f,n,(25.8,-41),4.9,-112,-78,27,23.5,17,13,5.6,(25.6,-49.5,6),off=(-.04,.12))
    elif s=='roller': show('roller'); product(f,n,(48.6,-31),3.4,-74,-50,38,34,24,17,8,(46.5,-36,4),off=(-.04,.14),key=1.9,rim=1.2)
    elif s=='grinder':
        show('grinder'); g_=O['grinder']; bpy.context.view_layer.update(); g_.location.z-=min((c.matrix_world@Vector(b)).z for c in G['grinder'] for b in c.bound_box); product(f,n,(-38,10),14.6,-128,-98,50,46,9,6,7,(-39,5.5,9),off=(.05,.05))
    elif s=='slicer': show('slicer'); product(f,n,(27.5,-14),15.0,-118,-90,50,46,9,6,7,(27,-22,13),off=(.05,.05),glo=.33,key=1.1)
    elif s=='jar': show('jar'); product(f,n,(41.5,-9),17.2,-112,-84,54,49,7,5,7,(41.5,-15.5,14),off=(.0,.0),glo=.42,gain=.30,key=.8)
    elif s=='pan':   # проезд вдоль всех насадок, комбайн мягко за ними
        show(*[k for k in G if k!='spin']); e=.8*t+.2*ez(t); x=lerp(-31,45,e); H=lerp(33,37,e); r_=H*70/36; h=math.radians(lerp(-101,-82,e)); at=(x,-30,lerp(10.5,9.5,e)); loc=(x+r_*math.cos(h),-30+r_*math.sin(h),lerp(17,22,e)); cam(f,loc,at,70,(x,lerp(-36.5,-37,e),7),6.3); glow(at,(at[0],-140,22),(lerp(-.25,.25,1-e),.10),.34,.26)
        S('rimL',(x-85,55,60),(x,-20,8),130000,(1,.80,.56),18,90); S('rimR',(x+85,55,60),(x,-20,8),130000,WARM,18,90); S('top',(x,-20,115),(x,-25,0),62000,(1,.93,.84),90,40,120); S('key',(x-75,-125,58),(x,-28,8),72000,(1,.96,.92),40,110); S('fill',(x+80,-120,34),(x,-28,8),34000,(.90,.95,1),28,100); S('sweep',(x+lerp(-70,70,ez(t*2%1)),-125,50),(x,-30,8),52000,(1,.95,.88),9,90,100); S('wall',(0,0,-500),at,0)
    elif s=='zay':   # эталон комбайна для мультика «Зайчонок»: каждая деталь крупно, ракурс как в кадре
        show('mixer'); at=(0,-1,21.5); h=math.radians(-76); r=150; cam(0,(at[0]+r*math.cos(h),at[1]+r*math.sin(h),36),at,85,(4,-11,22),16,0); glow(at,(at[0],-150,40),(0,.1),.6,.3)
        S('rimL',(-95,60,62),(0,0,24),150000,(1,.80,.56),18,100); S('rimR',(98,62,60),(0,0,24),150000,(.6,.75,1),18,100); S('top',(0,6,125),(0,0,24),110000,(1,.93,.84),100,40,120); S('key',(-95,-100,62),(0,-6,20),150000,(1,.92,.82),50,120); S('fill',(105,-90,40),(6,0,20),90000,(1,.95,.9),50,120); S('sweep',(0,0,-500),at,0); S('wall',(0,0,-500),at,0)
    elif s=='pan2':  # медленный проезд: выше, дальше, насадки целиком и в резкости
        show(*[k for k in G if k!='spin']); e=.85*t+.15*ez(t); x=lerp(-32,41,e); H=60; r_=H*70/36; h=math.radians(lerp(-97,-84,e)); el=math.radians(21); at=(x,-26,13); loc=(x+r_*math.cos(el)*math.cos(h),-26+r_*math.cos(el)*math.sin(h),13+r_*math.sin(el)); cam(f,loc,at,70,(x,-31,8),22,.6); glow(at,(at[0],-140,30),(lerp(-.2,.2,1-e),.16),.36,.26)
        S('rimL',(x-85,55,60),(x,-20,8),130000,(1,.80,.56),18,90); S('rimR',(x+85,55,60),(x,-20,8),130000,WARM,18,90); S('top',(x,-20,115),(x,-25,0),78000,(1,.93,.84),90,40,120); S('key',(x-75,-125,58),(x,-28,8),100000,(1,.96,.92),40,110); S('fill',(x+80,-120,34),(x,-28,8),48000,(.90,.95,1),28,100); S('sweep',(x+lerp(-70,70,ez(t*2%1)),-125,50),(x,-30,8),52000*math.sin(math.pi*(t*2%1)),(1,.95,.88),9,90,100); S('wall',(0,0,-500),at,0)
    elif s in('n1','n2','n3'):  # три почти неподвижных плана насадок: камера плывёт ~3 px/кадр, без качания и смаза, чтобы тонкий металл не дрожал
        show(*[k for k in G if k!='spin']); x0,x1,H,h0,h1={'n1':(-31,-25,62,-97,-95),'n2':(-4.5,.5,65,-92,-90),'n3':(28,34,63,-87,-85)}[s]; x=lerp(x0,x1,t); xm=(x0+x1)/2; r_=H*70/36; h=math.radians(lerp(h0,h1,t)); el=math.radians(21); at=(x,-26,13); loc=(x+r_*math.cos(el)*math.cos(h),-26+r_*math.cos(el)*math.sin(h),13+r_*math.sin(el)); cam(f,loc,at,70,(x,-31,8),22,0); glow((xm,-26,13),(xm,-140,30),({'n1':-.2,'n2':0,'n3':.2}[s],.16),.36,.26)
        x=xm; S('rimL',(x-85,55,60),(x,-20,8),130000,(1,.80,.56),18,90); S('rimR',(x+85,55,60),(x,-20,8),130000,WARM,18,90); S('top',(x,-20,115),(x,-25,0),78000,(1,.93,.84),90,40,120); S('key',(x-75,-125,58),(x,-28,8),100000,(1,.96,.92),40,110); S('fill',(x+80,-120,34),(x,-28,8),48000,(.90,.95,1),28,100); S('sweep',(x+lerp(-40,40,t),-125,50),(x,-30,8),40000,(1,.95,.88),14,90,100); S('wall',(0,0,-500),at,0)
    elif s=='hero':
        show('mixer'); e=.5*t+.5*ez(t); h=math.radians(lerp(-112,-84,e)); r=lerp(268,226,e); at=(-1.2,-1,lerp(23,24.5,e)); cam(f,(r*math.cos(h),r*math.sin(h),lerp(32,48,e)),at,85,(0,-10,20),8); glow(at,(-.14*r,-r,34),(.0,.04),.27,.34)
        S('rimL',(-95,60,62),(0,0,24),170000,(1,.80,.56),18,100); S('rimR',(98,62,60),(0,0,24),170000,WARM,18,100); S('top',(0,6,125),(0,0,24),80000,(1,.93,.84),100,40,120); S('key',(-95,-100,62),(0,-6,20),90000,(1,.96,.92),40,120); S('fill',(105,-90,40),(6,0,20),52000,(.90,.95,1),30,120); S('sweep',(lerp(-95,95,ez(t*1.1-.03)),-105,64),(0,-8,24),90000,(1,.95,.88),9,120,100); S('wall',(0,0,-500),at,0)
        O['piv_whisk'].rotation_euler[2]=f*math.radians(11); 
        for q in O:
            if q.name.split('.')[0]=='w': q.rotation_euler[2]=f*math.radians(11) if q.parent is None else 0
        mt=True
    elif s=='logo':   # из темноты: полоса света открывает имя на корпусе
        show('mixer'); e=.6*t+.4*ez(t); at=(lerp(-.9,-.45,e),-8.8,lerp(35.7,36.0,e)); h=math.radians(lerp(-122,-104,e)); r=lerp(38,42,e); cam(f,(at[0]+r*math.cos(h),at[1]+r*math.sin(h),at[2]+lerp(2.5,4.5,e)),at,85,(-.6,-8.8,36.25),4.5,.6); glow(at,(at[0]-.35*r,-r,40),(-.18,.24),.24,.20*ez(t*1.6))
        k=ez(t*1.5); S('sweep',(lerp(-75,60,ez(t*1.05)),-70,70),(-.6,-8.8,36),80000,(1,.94,.86),8,90,90); S('top',(-6,12,120),(-2,0,38),60000*k,(1,.92,.80),90,40,120); S('rimL',(-95,40,60),(-6,0,36),90000*k,GOLD,16,110); S('key',(-60,-95,52),(-1,-8,36),22000*k,(1,.96,.92),40,110); S('rimR',(80,60,60),(0,0,38),60000*k,WARM,16,90); [S(q,(0,0,-500),at,0) for q in ('fill','wall')]; lit=0
    elif s=='lever':  # серебристый рычаг и край ручки
        show('mixer'); e=.6*t+.4*ez(t); at=(lerp(11.2,11.9,e),-10.4,lerp(17.3,15.9,e)); h=math.radians(lerp(-120,-100,e)); r=lerp(34,38,e); cam(f,(at[0]+r*math.cos(h),at[1]+r*math.sin(h),at[2]+lerp(6,4,e)),at,85,(11.3,-11.0,17.2),4.5,.6); glow(at,(at[0]-.3*r,-r,20),(.2,.15),.34,.22)
        S('sweep',(lerp(-60,80,ez(t*1.1)),-85,52),(11,-11,17),64000,(1,.94,.86),9,90,100); S('top',(6,4,120),(6,0,20),50000,(1,.92,.80),95,40,120); S('rimR',(95,45,45),(8,0,20),90000,GOLD,16,120); S('rimL',(-95,30,40),(4,0,20),50000,GOLD,16,120); S('key',(-55,-95,56),(8,-8,16),40000,(1,.96,.92),46,120); S('wall',(60,-200,50),(10,0,15),30000,(.95,.97,1),200,120,180); S('fill',(0,0,-500),at,0); BN['rx'].inputs[1].default_value=-800; BN['rx'].inputs[2].default_value=420; BN['tent'].inputs[1].default_value=2*TENT; lit=0; kn=0
    elif s=='rise':   # силуэт в темноте, потом загораются дисплей и кольцо, потом весь свет
        show('mixer'); e=.55*t+.45*ez(t); h=math.radians(lerp(-60,-77,e)); r=lerp(236,250,e); at=(0,-1,lerp(22.5,24,e)); cam(f,(r*math.cos(h),r*math.sin(h),lerp(18,52,e)),at,85,(4,-10,20),8,.8); a,b,c=ez(f/26),ez((f-40)/8),ez((f-52)/34)
        glow(at,(.24*r,-.95*r,30),(.0,.04),lerp(.20,.28,c),.05*a+.30*c)
        S('rimL',(-95,60,62),(0,0,24),170000*a,(1,.80,.56),18,100); S('rimR',(98,62,60),(0,0,24),170000*a,WARM,18,100); S('top',(0,6,125),(0,0,24),80000*c,(1,.93,.84),100,40,120); S('key',(-95,-100,62),(0,-6,20),80000*c,(1,.96,.92),40,120); S('fill',(105,-90,40),(6,0,20),60000*c,(.90,.95,1),30,120); S('sweep',(lerp(95,-80,ez((f-52)/50)),-105,64),(0,-8,24),90000*c,(1,.95,.88),9,120,100); S('wall',(0,0,-500),at,0); lit=b; kn=80*ez((f-34)/12); BN['tent'].inputs[1].default_value=2*TENT*(.06*a+.94*c); BN['rx'].inputs[1].default_value=-800; BN['rx'].inputs[2].default_value=420
    elif s=='orbit':  # одним куском: от чаши с венчиком вокруг комбайна к общему плану
        show('mixer'); e=.7*t+.3*ez(t); h=math.radians(lerp(-150,-52,e)); k=ez(t*1.25-.1); r=lerp(120,262,k); at=(lerp(-9,-.5,k),-1,lerp(20.5,24,k)); cam(f,(at[0]+r*math.cos(h),at[1]+r*math.sin(h),lerp(38,50,k)),at,85,(lerp(-14,2,k),lerp(-6,-9,k),20),lerp(6,8,k)); glow(at,(at[0]+r*math.cos(h),at[1]+r*math.sin(h),38),(.0,.05),lerp(.34,.28,k),.30)
        a=math.degrees(h); S('rimL',ring((0,0),a-142,112,62),(0,0,24),160000,(1,.80,.56),18,100); S('rimR',ring((0,0),a+140,112,62),(0,0,24),160000,WARM,18,100); S('top',(0,6,125),(0,0,24),76000,(1,.93,.84),100,40,120); S('key',ring((0,0),a-48,138,62),(0,-4,20),82000,(1,.96,.92),40,120); S('fill',ring((0,0),a+52,138,40),(4,0,20),50000,(.90,.95,1),30,120); S('sweep',ring((0,0),a+lerp(-70,70,ez((t*2.2)%1)),128,64),(0,-6,24),70000*math.sin(math.pi*((t*2.2)%1)),(1,.95,.88),9,120,100); S('wall',(0,0,-500),at,0)
        BN['rx'].inputs[1].default_value=-900; BN['rx'].inputs[2].default_value=-800; BN['tent'].inputs[1].default_value=1.3*TENT; mt=True
        O['piv_whisk'].rotation_euler[2]=f*math.radians(11)
        for q in O:
            if q.name.split('.')[0]=='w': q.rotation_euler[2]=f*math.radians(11) if q.parent is None else 0
    O['piv_knob'].rotation_euler[1]=math.radians(kn); em('m_disp',1.5*lit); em('m_glow',2.0*lit); return mt
DEPTH=None
def depth(out):
    """карта глубины той же камеры, 540 px, без размытия"""
    global DEPTH
    R=sc.render; vl=bpy.context.view_layer
    if DEPTH is None:
        m=bpy.data.materials.new('zz'); m.use_nodes=True; N,K=m.node_tree.nodes,m.node_tree.links; N.clear(); c=N.new('ShaderNodeCameraData'); e=N.new('ShaderNodeEmission'); k=N.new('ShaderNodeMath'); k.operation='DIVIDE'; k.inputs[1].default_value=300; K.new(c.outputs['View Z Depth'],k.inputs[0]); K.new(k.outputs[0],e.inputs[1]); o=N.new('ShaderNodeOutputMaterial'); K.new(e.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'; DEPTH=m
    sv=(R.resolution_x,R.resolution_y,sc.cycles.samples,sc.cycles.use_denoising,co.data.dof.use_dof,R.use_motion_blur,sc.cycles.max_bounces); vt=sc.view_settings.view_transform; lk=sc.view_settings.look; ex=sc.view_settings.exposure
    R.resolution_x,R.resolution_y=540,960; sc.cycles.samples=1; sc.cycles.use_denoising=False; co.data.dof.use_dof=False; R.use_motion_blur=False; sc.cycles.max_bounces=0; sc.view_settings.look='None'; sc.view_settings.view_transform='Raw'; sc.view_settings.exposure=0; vl.material_override=DEPTH; R.image_settings.color_depth='16'; R.dither_intensity=0; R.filepath=out; bpy.ops.render.render(write_still=True)
    vl.material_override=None; R.image_settings.color_depth='8'; R.dither_intensity=1; R.resolution_x,R.resolution_y,sc.cycles.samples,sc.cycles.use_denoising,co.data.dof.use_dof,R.use_motion_blur,sc.cycles.max_bounces=sv; sc.view_settings.view_transform=vt; sc.view_settings.look=lk; sc.view_settings.exposure=ex
def main():
    import json; build(); A=sys.argv
    if A[1]=='still': J=[(A[2],int(f),os.path.abspath(o)) for f,o in zip(A[3].split(','),A[4].split(','))]; w,spp=int(A[5]),int(A[6])
    else:
        J=[]; w,spp=int(A[3]),int(A[4])
        for q in A[5:]: s,a,b=q.split(':'); os.makedirs(f'{A[2]}/{s}',exist_ok=True); J+=[(s,f,os.path.abspath(f'{A[2]}/{s}/f{f:04d}.png')) for f in range(int(a),min(int(b),LEN[s]))]
    scene.cfg(sc,w,spp); R=sc.render; R.motion_blur_shutter=.5; R.motion_blur_position='CENTER'; sc.cycles.max_bounces=7; sc.cycles.diffuse_bounces=1
    K=((co,'location'),(co,'rotation_euler'),(PL,'rotation_euler'),(W,'rotation_euler'),(O['piv_knob'],'rotation_euler'))
    for s,f,out in J:
        if A[1]=='anim' and os.path.exists(out): continue
        for o,_ in K: o.animation_data_clear()
        for k in (f+1,f-1,f):
            pose(s,k)
            for o,ch in K: o.keyframe_insert(ch,frame=k)
        sc.frame_set(f); R.use_motion_blur=s not in('n1','n2','n3'); sc.cycles.adaptive_threshold=.04 if R.use_motion_blur else .015
        if s=='whisk':
            M=(co.matrix_world.normalized()); c=co.data
            json.dump(dict(M=[list(r) for r in M],lens=c.lens,foc=c.dof.focus_distance,F=c.dof.aperture_fstop*100),open(out[:-4]+'.json','w')); depth(out[:-4]+'_z.png')
        R.filepath=out; bpy.ops.render.render(write_still=True)
if __name__=='__main__': main()
