"""Сцены 2–4 «Последних 10 секунд» для замены фигур на людей: свечи (p2), ребёнок (p3), полночь (p4). Подключается из nyp.py."""
import math,random,numpy as np,bpy
import ny, nyliq as Q, live as l, nyf_look as K
from mathutils import Vector,Matrix
V,un,ez,lerp=ny.V,ny.un,ny.ez,ny.lerp
def hand3(W,d,n,curls,thumb,m,s=.8,mir=1,draw=True):
    """кисть; thumb: rest | pinch (к указательному) | wrap; возвращает кончик указательного"""
    d=un(d); n=un(n-d*(n@d)); w=np.cross(d,n)*mir; P=[(W-d*2*s,W+d*3*s,2.6*s,2.8*s,n,.72),(W+d*3*s-w*1.8*s,W+d*7.5*s-w*2.4*s,2.3*s,1.45*s,n,.6),(W+d*3*s+w*1.8*s,W+d*7.5*s+w*2.4*s,2.3*s,1.45*s,n,.6),(W+d*3*s,W+d*7.7*s,2.4*s,1.45*s,n,.6),(W+d*2.4*s-w*1.2*s,W+d*3.4*s-w*2.6*s,2.0*s,1.5*s,n,.8)]; tips=[]
    for i in range(4):
        b=W+d*(7.6-.35*abs(i-1.4))*s+w*(i-1.5)*1.7*s; dd=d; r=.80*s
        for j,Lg in enumerate((3.6,2.6,2.0)):
            a=curls[i]*(.8+.5*j); dd=un(dd*math.cos(a)+un(np.cross(np.cross(dd,n),dd))*math.sin(a)); e=b+dd*Lg*s*(.86 if i in(0,3) else 1); P+=[(b,e,r,r*.9)]; b=e; r*=.9
        tips.append((e,dd,r))
    tip=tips[0][0]; b=W+d*1.8*s-w*2.6*s
    if thumb=='pinch': g=tip-tips[0][1]*.2*s+n*1.05*s; md=(b+g)/2-w*1.3*s-d*.2*s; P+=[(b,md,1.25*s,1.0*s),(md,g,1.0*s,.8*s)]; tips.append((g,un(g-md),.8*s))
    else:
        c=.5 if thumb=='wrap' else .2; md=b+un(d*.75-w*.7+n*(.2+c*.6))*3.5*s; g=md+un(d*.9-w*.05+n*(.2+c))*3.0*s; P+=[(b,md,1.25*s,1.02*s),(md,g,1.02*s,.82*s)]; tips.append((g,un(g-md),.82*s))
    if draw:
        for e_,dd_,r_ in tips[:4]: nn=un(np.cross(np.cross(dd_,n),dd_)); q_=e_-nn*r_*.62+dd_*r_*.25; ny.dyn(ny.blob('nail',[(q_-dd_*r_*.5,q_+dd_*r_*.55,r_*.62,r_*.60,nn,.45)],ny.MT['nail'],.10*max(.8,s),.2))
        ny.dyn(ny.blob('hand',P,m,.26,.55*s))
    return tip
def arm3(S,W,pole,cloth,a,b,s,r=(5.0,4.0,3.1),name=''):
    L=np.linalg.norm(W-S)
    if L>(a+b)*.995: print('!! рука не дотягивается',name,round(L,1),a+b)
    E,_=ny.ik(S,W,a,b,pole); c=W-un(W-E)*2.6*s; ny.dyn(ny.blob('sleeve',[(S,E,r[0]*s,r[1]*s),(E,c,r[1]*s,r[2]*s)],cloth,.9*s,2.0))
def mats():
    P=ny.model.P; m=bpy.data.materials.new('flame2'); m.use_nodes=True; N,k=m.node_tree.nodes,m.node_tree.links; N.clear(); c=N.new('ShaderNodeTexCoord'); x=N.new('ShaderNodeSeparateXYZ'); k.new(c.outputs['Generated'],x.inputs[0]); r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].color=(.05,.09,.35,1); e[1].color=(1,.42,.10,1); q=e.new(.16); q.color=(.45,.16,.05,1); q=e.new(.42); q.color=(1,.72,.32,1); k.new(x.outputs[2],r.inputs[0]); em=N.new('ShaderNodeEmission'); em.inputs[1].default_value=9; k.new(r.outputs[0],em.inputs[0]); o=N.new('ShaderNodeOutputMaterial'); k.new(em.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'; ny.MT['flame2']=m
    ny.MT['mors']=P('mors',(.30,.004,.012),0,.04,Specular_IOR_Level=.5,Subsurface_Weight=.5,Subsurface_Scale=1.2,Emission_Color=(.5,.006,.014,1),Emission_Strength=.03)[0]; ny.MT['ice']=P('ice',(.85,.45,.45),0,.08,Alpha=.45)[0]; ny.MT['cream2']=P('cream2',(.86,.81,.72),0,.34,Subsurface_Weight=.4,Subsurface_Scale=.8)[0]
def fire(p,s,f,j=0):
    """язык пламени: каплевидный, дышит и наклоняется"""
    if s<.03: return
    h=3.3*s*(1+.07*math.sin(f*1.9+j)+.05*math.sin(f*3.1+j*2)); w=.50*s; Z=np.linspace(0,1,18); na=20; vs=[];fs=[]; bx,by=.16*math.sin(f*.9+j)*s,.10*math.sin(f*1.3+j*3)*s
    for z in Z:
        r=w*(math.sin(math.pi*min(1,z**.62)))**.9*(1-.35*z)+.012
        for i in range(na): a=6.2832*i/na; vs.append((p[0]+r*math.cos(a)+bx*z*z,p[1]+r*math.sin(a)+by*z*z,p[2]+z*h))
    for u in range(17):
        for i in range(na): b=(i+1)%na; fs.append((u*na+i,u*na+b,(u+1)*na+b,(u+1)*na+i))
    me=bpy.data.meshes.new('fire'); me.from_pydata(vs,[],fs); ny.dyn(ny.model.add('fire',me,ny.MT['flame2']))
def goblet(x,y):
    R=[(3.4,0),(3.4,.25),(.7,.6),(.38,1.4),(.38,7.2),(1.1,8.0),(2.9,9.4),(3.6,11.6),(3.55,14.6),(3.4,16.6)]; I=[(3.25,16.6),(3.4,14.6),(3.45,11.7),(2.75,9.6),(.6,8.3),(0,8.2)]
    return ny.model.lathe('goblet',ny.model.fil(R+I,.12),ny.MT['tglass'],(x,y,0),n=72)
def prep(s):
    mats(); O=bpy.data.objects
    if s=='p2':   # пустые хрустальные бокалы вместо стаканов, основная свеча ещё не горит
        for o in ny.SET['_table']: 
            if o.name.startswith(('tumbler','drinkv')): o.location.z=-500
        n0=set(O); [goblet(x,y) for x,y in ((-21,-15),(24,-17),(60,-14),(-24,17),(27,16),(-62,-12))]; [ny.model.tube('wick',[tuple(c),tuple(c+V(.05,0,.55)),tuple(c+V(.18,0,.9))],.075,ny.MT['frame']) for c in ny.SET['wicks']]; ny.SET['_table']+=[o for o in O if o not in n0]
        for o,x in zip(ny.SET['gpiv'],(-29,20,70)): o.location.x=x
        m,N,K,b=ny.model.P('mandarin',(.80,.19,.012),0,.38,Subsurface_Weight=.15,Subsurface_Scale=.4); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=3.2; u=N.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.28; u.inputs['Distance'].default_value=.12; c=N.new('ShaderNodeTexCoord'); K.new(c.outputs['Object'],n.inputs['Vector']); K.new(n.outputs[0],u.inputs['Height']); K.new(u.outputs[0],b.inputs['Normal'])
        for o in ny.SET['_table']:
            if o.name.startswith('mand'): o.data.materials[0]=m
        o=ny.model.tube('stem',[(38,-6,6.7),(38.1,-6,7.2)],.22,ny.MT['fir']); ny.SET['_table'].append(o)
    if s=='p3':
        ny.SET['head_c'].scale=(1.24,)*3; ny.SET['head_c'].location.z-=4.6
        for o in ny.SET['_child']:
            if o.parent is None and o.type=='MESH': o.location.y+=36
        for o in ny.SET['_cbowl']:
            if o.name.startswith('cbc'): o.location.z=-500
            else: o.location.y+=17
    if s=='p4':
        for o in ny.SET['_glasses']: o.location.z=-500; ny.SET['_glasses']=[]; 
        ny.SET['tum']=[]
        for i in range(4):
            r,h=4.15,9.6; a=ny.model.lathe('tum',ny.model.fil([(0,0),(r*.90,0),(r,h),(r-.24,h),(r*.90-.24,1.5),(0,1.5)],.10),ny.MT['tglass'],n=88); ny.SET['tum'].append(a); ny.SET['_glasses'].append(a)
def base(f,ex=.5,snow=0):
    ny.clear(); bpy.context.scene.view_settings.exposure=ex; l.show('mixer'); l.em('m_disp',1.5); l.em('m_glow',2.0); l.O['piv_knob'].rotation_euler[1]=math.radians(80); ny.snow(snow+f/2); K.look()
def cin(t,T=97/24):
    """операторский ход: ровная скорость, камера уже едет в момент склейки, без разгонов и рывков"""
    return t/T
def camarc(c,at0,at1,a0,a1,r0,r1,z0,z1,len0,len1,foc,F):
    at=lerp(at0,at1,c); a=math.radians(lerp(a0,a1,c)); r=lerp(r0,r1,c); cam=at+V(r*math.cos(a),r*math.sin(a),lerp(z0,z1,c)); l.cam(0,tuple(cam),tuple(at),lerp(len0,len1,c),tuple(foc),F,0)
def p2(f):
    t=f/24; base(f,.55,70); [setattr(o,'hide_render',True) for o in l.G['mixer']]; ny.kl(1.2,1.9,(0,10,24)); ny.vis(True,'table','guests'); w=ny.SET['wicks']; c=cin(t); w0=w[0]+V(.18,0,.75)
    camarc(c,V(1,-6,24.5),V(1,-6,25.0),-83,-87,112,99,13,11,50,50,w0,1.9)
    lit=ez((t-1.25)/.5); [fire(q+V(.18,0,.45),1.0*(lit if i==0 else 1),f*.9,i*7) for i,q in enumerate(w)]
    k=ez(t/1.05); b=ez((t-1.85)/.85); tip=lerp(w0+V(-20,-15,-3),w0+V(-.15,-.1,.25),k)+b*V(-26,-20,6)+V(.05*math.sin(t*17),0,.05*math.sin(t*13)); shk=ez((t-2.35)/.1)*(1-ez((t-2.8)/.15)); dr=un(V(.86,.40,.22+.35*shk*math.sin(t*38))); pin=tip-dr*7.0; mt=1-ez((t-2.45)/.2)
    ny.dyn(ny.model.tube('match',[tuple(pin-dr*1.0),tuple(tip)],.15,ny.MT['wood'])); ny.dyn(ny.blob('mhead',[(tip-dr*.25,tip,.24,.20)],ny.MT['frame'],.08,.1)); fire(tip-V(0,0,.25),.72*mt,f*1.3,3)
    d,n=un(V(.80,.42,.10)),V(.25,.35,-1); kw=dict(curls=(.62,.78,.86,.92),thumb='pinch',m=ny.MT['skin'],s=.98,mir=-1); off=hand3(V(0,0,0),d,n,draw=False,**kw); W=pin-off-un(n)*.4; hand3(W,d,n,**kw); arm3(V(-50,-56,42)+b*V(-22,-16,3),W,V(-.3,-.7,-1),ny.MT['black'],34,33,1.1)
    p=lerp(tip,w0,ez((t-1.3)/.4)); ny.pt('kf',p+V(0,-2,3),(1500+1500*lit)*(1+.08*math.sin(f*2.3)+.05*math.sin(f*3.7)))
    for i,(o,h) in enumerate(zip(ny.SET['gpiv'],(ny.SET.get('head_g-52'),ny.SET.get('head_g2'),ny.SET.get('head_g58')))): o.rotation_euler=(math.radians(-3+2.2*math.sin(t*1.7+i*2)),math.radians(1.5*math.sin(t*1.3+i)),(3.0,3.2,3.45)[i]+.10*math.sin(t*1.1+i*1.7)); h.rotation_euler=(math.radians(5*math.sin(t*2.1+i*1.4)),math.radians(5*math.sin(t*1.6+i)),.30*math.sin(t*1.25+i*2.4))
CB=V(-38,-21,0)
def cream(g,dp):
    """взбитый крем: спираль с мягкими пиками; g = глубина борозды от пальца"""
    nr,na=46,150; vs=[];fs=[]
    for i in range(nr+1):
        r=11.2*i/nr
        for j in range(na): a=6.2832*j/na; u=r/11.2; sp=.75*(.5+.5*math.cos(3*a+r*1.55))**1.6*math.sin(math.pi*min(1,u*1.05))**.7; z=10.2+4.6*(1-u**2.1)+sp+2.0*math.exp(-(r/1.5)**2)+.12*math.sin(5*a+r*3); x,y=r*math.cos(a)+.5*math.exp(-(r/2)**2),r*math.sin(a); q=np.hypot((x-dp[0])/1.9,(y-dp[1])/1.35); z+=g*(-2.3*math.exp(-q*q*1.4)+.55*math.exp(-((q-1.45)/.38)**2)); vs.append((CB[0]+x,CB[1]+y,z))
    for i in range(nr):
        for j in range(na): b=(j+1)%na; fs.append((i*na+j,(i+1)*na+j,(i+1)*na+b,i*na+b))
    me=bpy.data.meshes.new('cream'); me.from_pydata(vs,[],fs); ny.dyn(ny.model.add('cream',me,ny.MT['cream2']))
def p3(f):
    t=f/24; base(f,.55,140); ny.show_digit(4); ny.kl(1.9,1.9); l.S('rimL',(-120,95,100),(0,-10,20),70000,(1,.72,.45),60,90,120); ny.vis(True,'child','cbowl'); c=cin(t)
    camarc(c,V(-26,-20,20),V(-26,-20,20.5),-88,-90.5,262,238,24,22,50,50,V(-30,-34,22),2.8)
    a,b=ez(t/.95),ez((t-1.55)/.85); joy=ez((t-2.5)/.3); p,h=ny.SET['cpiv'],ny.SET['head_c']; p.location=(-51,-53,-54); p.rotation_euler=(math.radians(7+4*a-8*b),math.radians(2.2*math.sin(t*2.3)*joy),-.42-.06*a+.10*b); h.rotation_euler=(math.radians(-13*a+8*b+4*math.sin(t*5)*joy),math.radians(8*b+5*math.sin(t*3.1)*joy),-.10*a+.22*b); bpy.context.view_layer.update(); sh=[ny.world(p,q) for q in ny.SET['csh']]; mouth=np.array(h.matrix_world@Vector((0,14.5*.655,11.0*.655)))
    dp=(1.0,-4.2); hit=CB+V(dp[0],dp[1],13.0); swp=ez((t-.95)/.4)*(1-ez((t-1.45)/.2)); g=ez((t-.85)/.35); cream(g,(dp[0]+.6,dp[1]+.4))
    d=un(lerp(V(.42,.62,-.62),V(-.35,.50,.62),b)); n=lerp(V(.1,-.45,-1),V(-.55,-.75,.2),b); s=.60; kw=dict(curls=(.10,.80,.90,.95),thumb='wrap',m=ny.MT['skin'],s=s,mir=-1); tip=lerp(lerp(hit+V(-4,-8,8),hit+V(.8*swp,.5*swp,-.9),.3+.7*a),mouth+V(1.2,.8,-.6),b)+V(0,0,3.0*math.sin(math.pi*b)); W=tip-hand3(V(0,0,0),d,n,draw=False,**kw); hand3(W,d,n,**kw); arm3(sh[1],W,V(.9,-.3,-.8),ny.MT['check'],20.5,20,.66,name='прав')
    if t>1.0 and b<.97: ny.dyn(ny.blob('dab',[(tip-d*.5,tip+d*.25,.62,.50),(tip+d*.1+V(0,0,.25),tip+V(.1,.1,.75),.36,.12)],ny.MT['cream2'],.09,.35))
    W2=V(-61,-38,1.6); d2=V(.25,1,-.04); hand3(W2,d2,V(0,0,-1),(.12,.10,.12,.16),'rest',ny.MT['skin'],s,1); arm3(sh[0],W2,V(-1,-.3,.1),ny.MT['check'],20.5,20,.66,name='лев')
def fw(t):
    for i,(x,z,t0) in enumerate(((52,96,.05),(80,78,.7),(40,84,1.35),(70,106,1.9),(50,90,2.6),(84,96,3.2))):
        u=(t-t0)/1.15
        if 0<u<1.25:
            rq=random.Random(i); R0=20*(1-math.exp(-3*u)); fade=max(.02,1-u/1.25)
            for j in range(80): v=un(V(rq.gauss(0,1),.15*rq.gauss(0,1),rq.gauss(0,1))); a0=V(x,176,z)+v*R0*rq.uniform(.30,1)-V(0,0,9*u*u); ny.dyn(ny.model.tube('fw',[tuple(a0-v*R0*.32*fade),tuple(a0)],.26*fade,ny.MT['fw']))
def p4(f):
    t=f/24; base(f,.55,220); ny.show_digit(0); ny.kl(1.9,1.9); l.S('rimL',(-120,95,100),(0,-10,20),70000,(1,.72,.45),60,90,120); ny.vis(True,'cake','glasses'); c=cin(t)
    camarc(c,V(-22,-24,17),V(-22,-24,17.5),-90,-87.5,232,208,62,58,50,50,V(-10,-44,18),3.6); a=ez((t-.35)/1.15); im=1.5; x=max(0,t-im); bo=math.exp(-x*7)*math.sin(x*22)*1.0 if t>im else 0; r=lerp(25,6.02,a)+abs(bo)*1.1+1.6*ez((t-2.5)/1.2); C=V(-7,-60,lerp(0,7.5,a)+.7*math.sin(t*1.7)+2.2*ez((t-2.5)/1.2))
    for i,(ang,S0,cl,sg) in enumerate(((148,(-74,-80,25),'silk',1),(226,(-54,-118,31),'black',-1),(314,(40,-118,31),'knit',1),(32,(58,-80,25),'black',-1))):
        q=math.radians(ang); g=C+V(math.cos(q)*r,math.sin(q)*r,(0,-.5,.4,.2)[i]); T=ny.SET['tum'][i]; ti=math.radians(9*a+4*bo); tl=(math.sin(q)*ti,-math.cos(q)*ti,0); T.location=tuple(g); T.rotation_euler=tl; R=np.array(T.rotation_euler.to_matrix()); up=R[:,2]
        lv=6.9; sl=.10*math.sin(t*19+i)*math.exp(-x*3) if t>im else .03*math.sin(t*6+i); wv=un(V(math.cos(q)*sl,math.sin(q)*sl,1)); rr=3.62; na=64; rings=[(0,1.58),(3.35,1.58),(3.48,3.2),(3.6,5.0)]; vs=[];fs=[]   # морс: поверхность горизонтальна
        for rad,z in rings[1:]: vs+=[tuple(g+R@V(rad*math.cos(6.2832*k/na),rad*math.sin(6.2832*k/na),z)) for k in range(na)]
        cc=g+up*lv
        for fr in (1.0,.6,.0):
            for k in range(na): e=g+R@V(rr*1.02*fr*math.cos(6.2832*k/na),rr*1.02*fr*math.sin(6.2832*k/na),lv); h=((cc-e)@wv)/(up@wv); vs.append(tuple(e+up*(h+.05*math.sin(9*fr+t*14+k*.3)*math.exp(-x*2)*(t>im))))
        nr=len(vs)//na
        for u in range(nr-1):
            for k in range(na): b=(k+1)%na; fs.append((u*na+k,u*na+b,(u+1)*na+b,(u+1)*na+k))
        fs.append(tuple(range(na))[::-1]); me=bpy.data.meshes.new('mors'); me.from_pydata(vs,[],fs); ny.dyn(ny.model.add('mors',me,ny.MT['mors']))
        rq=random.Random(i+5)
        for k in range(3): bpy.ops.mesh.primitive_cube_add(size=1.75); o=bpy.context.object; o.rotation_euler=(rq.random()*3+.3*sl*k,rq.random()*3,rq.random()*3+t*.3); o.location=tuple(cc+V(1.55*math.cos(2.1*k+i),1.55*math.sin(2.1*k+i),.12+.15*math.sin(t*3+k)+1.5*sl)); m=o.modifiers.new('b','BEVEL'); m.width=.28; m.segments=3; o.data.materials.append(ny.MT['ice']); ny.dyn(o)
        S0=V(*S0)+(1-a)*V(math.cos(q)*17,math.sin(q)*17,-4); u=un((g-S0)*V(1,1,0)); sd=np.cross(u,V(0,0,1))*sg; out=un(-u*.60+sd*.80); d=un(u*.80+sd*.55+up*.10); d=un(d-out*(d@out)); s=.80 if cl in('silk',) or i==3 else .92; W=g+up*3.6+out*(4.0+1.35*s/.8)-d*4.6*s
        hand3(W,d,-out,(.36,.38,.40,.44),'wrap',ny.MT['skin'],s,mir=1 if sg>0 else -1); arm3(S0,W,V(0,-.6,-.35),ny.MT[cl],35,33,1.0,name=str(i))
    rr=random.Random(f*7+1); pts=[]
    for p in ny.SET['sp']:
        p=p-V(0,0,2.0*t); pts.append(p)
        for _ in range(44): v=un(V(rr.gauss(0,1),rr.gauss(0,1),rr.gauss(0,1))); L0=rr.uniform(.5,7.5); a0=p+v*L0-V(0,0,.03*L0*L0); ny.dyn(ny.model.tube('sk',[tuple(a0),tuple(a0+v*rr.uniform(.4,2.2)-V(0,0,.15))],.035,ny.MT['spark']))
    ny.dyn(ny.ball('spc',pts,.5,ny.MT['spark'])); ny.pt('spk',pts[0]+V(4,-6,3),3000+1000*rr.random()); fw(t)
