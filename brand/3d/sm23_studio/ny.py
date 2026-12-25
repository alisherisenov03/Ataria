"""Новогодний ролик «Последние 10 секунд»: черновик целиком в Blender (люди = фигуры-манекены). 12 к/с.
python3 ny.py still СЦЕНА:КАДР[,..] ПРЕФИКС W SPP | python3 ny.py anim DIR W SPP [СЦЕНА ...]"""
import sys,os,math,random,numpy as np
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D)
import bpy, scene, model, room
RM=[]; _rb=room.build
def _wrap():
    b=set(bpy.data.objects); _rb(); RM.extend(o for o in bpy.data.objects if o not in b)
room.build=_wrap
import live as l
from mathutils import Vector, Matrix
from skimage.measure import marching_cubes
V=lambda *a:np.array(a,float); lerp=scene.lerp; ez=l.ez
LEN={'s0':24,'s1':36,'s2':18,'s3':36,'s4':18,'s5':36,'s6':18,'s7':42,'s8':36}; ORDER=list(LEN)
def un(v): return v/(np.linalg.norm(v)+1e-9)
# ---------- гладкие фигуры: объединение конусов со скруглением
def blob(name,parts,m,h=1.2,k=3.0,par=None):
    """part=(a,b,ra,rb[,n,сплющивание вдоль n])"""
    A=np.array([p[0] for p in parts]+[p[1] for p in parts]); r=max(max(p[2],p[3]) for p in parts)*1.25+3; lo,hi=A.min(0)-r,A.max(0)+r
    ax=[np.arange(lo[i],hi[i]+h,h,dtype=np.float32) for i in range(3)]; G=np.stack(np.meshgrid(*ax,indexing='ij'),-1); f=None
    for p in parts:
        a,b,ra,rb=[np.asarray(q,np.float32) for q in p[:4]]; q=G-a; e=b-a; c=1.0
        if len(p)>4:
            n=np.asarray(p[4],np.float32); c=p[5]; q=q+n*((q@n)*(1/c-1))[...,None]; e=e+n*((e@n)*(1/c-1))
        t=np.clip((q@e)/max(1e-6,float(e@e)),0,1); d=(np.linalg.norm(q-t[...,None]*e,axis=-1)-(ra+(rb-ra)*t))*(c**.5)
        if f is None: f=d
        else: x=np.clip(.5+.5*(f-d)/k,0,1); f=f*(1-x)+d*x-k*x*(1-x)
    v,fa,_,_=marching_cubes(f,0,spacing=(h,)*3); v=v+lo; me=bpy.data.meshes.new(name); me.from_pydata(v.tolist(),[],fa[:,::-1].tolist()); o=model.add(name,me,m); 
    if par: o.parent=par
    return o
DYN=[]; MIR=1
def dyn(o): DYN.append(o); return o
def clear():
    for o in DYN:
        me=o.data; bpy.data.objects.remove(o)
        if isinstance(me,bpy.types.Mesh): bpy.data.meshes.remove(me)
    DYN.clear()
def ik(S,W,a,b,pole):
    d=W-S; L=min(np.linalg.norm(d),(a+b)*.995); u=un(d); x=(a*a-b*b+L*L)/(2*L); h=math.sqrt(max(0,a*a-x*x)); p=un(pole-u*(pole@u)); return S+u*x+p*h, S+u*L
def hand(W,d,n,curl,m,s=1.0,point=False):
    d=un(d); n=un(n-d*(n@d)); w=np.cross(d,n)*MIR; P=[(W-d*2*s,W+d*3*s,2.7*s,2.9*s,n,.72),(W+d*3*s-w*1.8*s,W+d*7.5*s-w*2.4*s,2.4*s,1.5*s,n,.6),(W+d*3*s+w*1.8*s,W+d*7.5*s+w*2.4*s,2.4*s,1.5*s,n,.6)]
    P+=[(W+d*3*s,W+d*7.7*s,2.5*s,1.45*s,n,.6),(W+d*2.4*s-w*1.2*s,W+d*3.4*s-w*2.6*s,2.0*s,1.5*s,n,.8)]; tips=[]
    for i in range(4):
        b=W+d*(7.6-.35*abs(i-1.4))*s+w*(i-1.5)*1.75*s; c=curl if not(point and i==1) else .06; dd=d; r=.80*s
        for j,Lg in enumerate((3.4,2.5,2.0)):
            ang=c*(.8+.5*j); dd=un(dd*math.cos(ang)+un(np.cross(np.cross(dd,n),dd))*math.sin(ang)); e=b+dd*Lg*s*(.86 if i in(0,3) else 1); P.append((b,e,r,r*.9)); P.append((e,e,r*.97,r*.97)) if j<2 else tips.append((e,dd,r)); b=e; r*=.9
    b=W+d*1.5*s-w*2.5*s; e=b+un(d*.7-w*.8+n*.35)*3.6*s; P+= [(b,e,1.25*s,1.05*s),(e,e+un(d*.9-w*.1+n*(.5+curl*.5))*3.2*s,1.05*s,.85*s)]
    for e_,dd_,r_ in tips:   # ногти
        nn=un(np.cross(np.cross(dd_,n),dd_)); q_=e_-nn*r_*.62+dd_*r_*.25; dyn(blob('nail',[(q_-dd_*r_*.5,q_+dd_*r_*.55,r_*.62,r_*.60,nn,.45)],MT['nail'],.10,.2))
    return dyn(blob('hand',P,m,.26,.55*s))
def arm(S,W,pole,d,n,curl,cloth,skin,a=28,b=26,s=1.0,point=False,r=(5.2,4.2,3.4)):
    E,W=ik(S,W,a*s,b*s,pole); c=W-un(W-E)*3.0*s; dyn(blob('sleeve',[(S,E,r[0]*s,r[1]*s),(E,c,r[1]*s,r[2]*s)],cloth,1.0*s,2.0)); hand(W,d,n,curl,skin,s,point); return W
# ---------- материалы и предметы
MT={}
def mats():
    P=model.P; q=MT
    q['skin']=P('ny_skin',(.50,.27,.18),0,.48,Specular_IOR_Level=.35)[0]; q['hair']=P('ny_hair',(.035,.016,.008),0,.42)[0]; q['hair2']=P('ny_hair2',(.10,.05,.022),0,.45)[0]
    q['nail']=P('ny_nail',(.58,.30,.24),0,.22)[0]
    q['silk']=P('ny_silk',(.004,.058,.033),.10,.42,Specular_IOR_Level=.45)[0]; q['black']=P('ny_black',(.010,.010,.012),0,.6)[0]; q['knit']=P('ny_knit',(.030,.032,.045),0,.85)[0]; q['dark2']=P('ny_wine',(.055,.006,.012),0,.5)[0]
    q['cream']=P('ny_cream',(.80,.70,.52),0,.45)[0]; q['white']=P('ny_white',(.80,.76,.68),0,.55)[0]; q['wax']=P('ny_wax',(.72,.60,.42),0,.5)[0]; q['red']=P('ny_red',(.42,.006,.012),0,.25)[0]; q['orange']=P('ny_orange',(.80,.20,.01),0,.42)[0]
    q['gold']=P('ny_gold',(.85,.55,.22),1,.22)[0]; q['plate']=P('ny_plate',(.012,.012,.013),0,.30)[0]; q['bowl']=P('ny_bowl',(.030,.022,.016),0,.35)[0]; q['wood']=P('ny_wood',(.16,.075,.03),0,.5)[0]; q['fir']=P('ny_fir',(.010,.040,.014),0,.6)[0]; q['leafy']=q['fir']; q['cab']=P('ny_cab',(.009,.009,.010),0,.36)[0]; q['frame']=P('ny_frame',(.006,.006,.007),0,.35)[0]
    q['glass']=P('ny_glass',(1,1,1),0,.0,IOR=1.45,Transmission_Weight=1.0)[0]; q['drink']=P('ny_drink',(.62,.008,.016),0,.05,IOR=1.34,Transmission_Weight=.25,Emission_Color=(.5,.004,.01,1),Emission_Strength=.18)[0]
    q['bulb']=room.glow('ny_bulb',(1,.55,.20),34); q['flame']=room.glow('ny_flame',(1,.50,.15),30); q['spark']=room.glow('ny_spark',(1,.62,.25),60); q['snow']=room.glow('ny_snow',(.72,.82,1),.55); q['fw']=room.glow('ny_fw',(1,.55,.25),16)
    q['ntree']=room.glow('ny_ntree',(.022,.040,.050),.16); q['tsnow']=room.glow('ny_tsnow',(.42,.55,.80),.16)
    m,N,K,p=P('ny_check',(.2,.01,.01),0,.8); c=N.new('ShaderNodeNewGeometry'); s=N.new('ShaderNodeSeparateXYZ'); K.new(c.outputs['Position'],s.inputs[0]); tot=None
    for i in (0,2):
        a=N.new('ShaderNodeMath'); a.operation='PINGPONG'; a.inputs[1].default_value=2.4; K.new(s.outputs[i],a.inputs[0]); b=N.new('ShaderNodeMath'); b.operation='GREATER_THAN'; b.inputs[1].default_value=1.2; K.new(a.outputs[0],b.inputs[0])
        if tot is None: tot=b
        else: t=N.new('ShaderNodeMath'); t.operation='ADD'; K.new(tot.outputs[0],t.inputs[0]); K.new(b.outputs[0],t.inputs[1]); tot=t
    rr=N.new('ShaderNodeValToRGB'); rr.color_ramp.interpolation='CONSTANT'; rr.color_ramp.elements[0].color=(.34,.008,.012,1); rr.color_ramp.elements[1].position=.4; rr.color_ramp.elements[1].color=(.085,.004,.006,1); e=rr.color_ramp.elements.new(.8); e.color=(.008,.006,.007,1); h=N.new('ShaderNodeMath'); h.operation='MULTIPLY'; h.inputs[1].default_value=.45; K.new(tot.outputs[0],h.inputs[0]); K.new(h.outputs[0],rr.inputs[0]); K.new(rr.outputs[0],p.inputs['Base Color']); q['check']=m
SET={}; CZ=17.5; CR=10.0
def grp(name):
    class C:
        def __enter__(s): s.b=set(bpy.data.objects); return s
        def __exit__(s,*a): SET.setdefault('_'+name,[]).extend(o for o in bpy.data.objects if o not in s.b)
    return C()
def ball(name,pts,r,m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1,segments=48 if len(pts)<40 else 10,ring_count=28 if len(pts)<40 else 6); s=bpy.context.object; v=np.array([x.co for x in s.data.vertices]); f=[tuple(p.vertices) for p in s.data.polygons]; bpy.data.objects.remove(s); vs=[];fs=[]
    for i,p in enumerate(pts): k=len(vs); vs+=(v*(r[i] if hasattr(r,'__len__') else r)+np.asarray(p)).tolist(); fs+=[tuple(k+j for j in q) for q in f]
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); return model.add(name,me,m)
def garland(path,rad,nn,lights,seed=1):
    R=random.Random(seed); P=[V(*p) for p in path]; L=[0]
    for a,b in zip(P,P[1:]): L.append(L[-1]+np.linalg.norm(b-a))
    def at(s):
        for i in range(len(P)-1):
            if s<=L[i+1] or i==len(P)-2: return P[i]+(P[i+1]-P[i])*(s-L[i])/(L[i+1]-L[i]),un(P[i+1]-P[i])
    vs=[];fs=[]
    for _ in range(int(nn*L[-1])):
        c,d=at(R.uniform(0,L[-1])); u=un(V(R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))); u=un(u-d*(u@d)*.5); a=c+u*rad*R.uniform(0,.55); e=a+un(u+d*R.uniform(-.8,.8))*rad*R.uniform(.5,1.0); w=un(np.cross(u,V(R.random(),R.random(),R.random())))*.22; k=len(vs); vs+=[(a-w).tolist(),(a+w).tolist(),e.tolist()]; fs.append((k,k+1,k+2))
    me=bpy.data.meshes.new('fir'); me.from_pydata(vs,[],fs); model.add('fir',me,MT['fir'],False); pts=[]
    for i in range(lights): c,d=at(L[-1]*(i+.5)/lights); pts.append(c+un(V(R.gauss(0,1),-abs(R.gauss(0,1.2)),R.gauss(0,1)))*rad*.8)
    ball('lights',pts,.62,MT['bulb'])
def candle(x,y,z,h,r=1.1,holder=True):
    zb=z
    if holder: model.lathe('holder',model.fil([(0,0),(4.2,0),(4.2,.6),(1,1.3),(.7,6),(1.6,7.5),(1.7,9),(0,9)],.2),MT['gold'],(x,y,z),n=48); zb=z+8.6
    model.lathe('candle',model.fil([(0,0),(r,0),(r*.96,h),(0,h-.2)],.2),MT['wax'],(x,y,zb),n=32); return V(x,y,zb+h)
def flame(p,s=1,j=0):
    q=.12*math.sin(j*2.1)+.08*math.sin(j*3.7); return dyn(model.lathe('flame',[(0,0),(.42*s,.7*s),(.5*s,1.3*s),(.28*s,2.5*s),(0,(3.7+q)*s)],MT['flame'],tuple(p+V(0,0,.3)),n=16))
def tumbler(m2='drink',h=11.5,r=4.6):
    a=model.lathe('tumbler',[(0,0),(r*.86,0),(r,h),(r-.3,h),(r*.86-.3,1.2),(0,1.2)],MT['glass'],n=48); b=model.lathe('drinkv',[(0,1.25),(r*.86-.34,1.25),(r-.42,h*.72),(0,h*.72)],MT[m2],n=48); b.parent=a; return a
def person(kind,x,y,yaw,z0,H=1.0,cloth='black',hair='hair',bun=False,dress=False,seat=False,nm='p'):
    """фигура лицом вдоль +y, поворот yaw вокруг z; возвращает пивот и точки плеч в мире"""
    e=bpy.data.objects.new('piv_'+nm,None); bpy.context.scene.collection.objects.link(e); s=H; T=lambda *p:V(p[0]*s,p[1]*s,p[2]*s)
    w=16 if kind=='f' else 19
    body=[(T(-w+4,0,137),T(w-4,0,137),5.6*s,5.6*s),(T(-w*.45,0,125),T(w*.45,0,125),11*s,11*s,V(0,1,0),.82),(T(-3,0,108),T(3,0,108),10.5*s if kind=='f' else 12.5*s,10.5*s if kind=='f' else 12.5*s,V(0,1,0),.85),(T(0,0,137),T(0,0,144),5.5*s,4.6*s)]
    if dress: body+=[(T(-6,0,93),T(6,0,93),12*s,12*s,V(0,1,0),.9),(T(0,0,92),T(0,2,6),16*s,25*s)]
    elif seat: body+=[(T(-6,0,95),T(6,0,95),13*s,13*s)]
    else: body+=[(T(-7,0,93),T(7,0,93),11.5*s,11.5*s,V(0,1,0),.9)]+[(T(q*8,0,90),T(q*9,0,8),9*s,6*s) for q in (-1,1)]
    blob('body',body,MT[cloth],1.5*s,6*s,e)
    h_=bpy.data.objects.new('head_'+nm,None); bpy.context.scene.collection.objects.link(h_); h_.parent=e; h_.location=(0,0,143*s); SET['head_'+nm]=h_
    hd_=blob('head',[(T(0,0,141),T(0,1,152),4.6*s,4.8*s),(T(0,2.5,156),T(0,0,164),7.6*s,9.2*s,V(1,0,0),.86),(T(0,10.0,158),T(0,10.8,157),1.3*s,1.2*s)],MT['skin'],.8*s,3*s,e); hd_.parent=h_; hd_.location=(0,0,-143*s)
    hr=[(T(0,-2.2,161),T(0,-.8,167),9.8*s,9.4*s,V(1,0,0),.90)]
    if bun: hr.append((T(0,-11,160),T(0,-12.5,161),5.0*s,4.6*s))
    elif kind=='f': hr+=[(T(-6,-4,158),T(-8,-5,138),6*s,4*s),(T(6,-4,158),T(8,-5,138),6*s,4*s),(T(0,-6,158),T(0,-8,136),7*s,5*s)]
    hv_=blob('hairv',hr,MT[hair],.8*s,2.5*s,e); hv_.parent=h_; hv_.location=(0,0,-143*s)
    if not dress and not seat: blob('feet',[(T(q*9,-3,3),T(q*9,11,2.5),4.4*s,3.8*s) for q in (-1,1)],MT['knit'],1.2*s,2,e)
    e.location=(x,y,z0); e.rotation_euler=(0,0,yaw); return e,[V(-w*s,0,136*s),V(w*s,0,136*s)]
def world(e,p): return np.array(e.matrix_world@Vector(p))
def digits():
    src=open(D+'/textures.py').read(); i=src.index('# --- дисплей'); j=src.index('dial.png') if 'dial.png' in src else len(src); s=src[i:]; k=s.index("display.png"); s=s[:s.index('\n',k)] if '\n' in s[k:] else s; head=src[:i].split('svg=')[0]
    os.makedirs(D+'/tex/ny',exist_ok=True); seg="{'0':'abcdef','1':'bc','2':'abged','3':'abcdg','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcdfg'}"
    for n in range(11):
        o=D+f'/tex/ny/d{n:02d}.png'
        if os.path.exists(o): continue
        t=s.replace("'0030'",f"'00{n:02d}'").replace("{'0':'abcdef','3':'abcdg'}",seg).replace("D+'/tex/display.png'",repr(o)); assert repr(o) in t and seg in t; exec(head+t,{'__file__':'/home/user/Ataria/brand/3d/sm23_studio/textures.py','__name__':'x'})
def show_digit(n):
    m=bpy.data.materials['m_disp']; t=[q for q in m.node_tree.nodes if q.type=='TEX_IMAGE'][0]; t.image=bpy.data.images.load(D+f'/tex/ny/d{n:02d}.png',check_existing=True)
def build():
    digits(); l.build(); mats(); R=random.Random(4)
    for o in RM:
        if o.type=='LIGHT': o.data.energy*=.10
    with grp('kitchen'):
        # задняя стена с окном: y=150
        Y=150; w0,w1,z0,z1=-34,170,10,178
        room.boxes('nwall',[(-340,w0-6,Y,Y+4,-90,185),(w1+6,340,Y,Y+4,-90,185),(w0-6,w1+6,Y,Y+4,-90,z0),(w0-6,w1+6,Y,Y+4,z1,185)],bpy.data.materials['marble'])
        fr=[(w0-6,w0,Y-4,Y+4,z0-6,z1+5),(w1,w1+6,Y-4,Y+4,z0-6,z1+5),(w0,w1,Y-4,Y+4,z0-6,z0),(w0,w1,Y-4,Y+4,z1,z1+5),(66,71,Y-3,Y+3,z0,z1)]+[(x,x+1.8,Y-1,Y+1,z0,z1) for x in (15,117)]+[(w0,w1,Y-1,Y+1,z,z+1.8) for z in (64,120)]; room.boxes('nframe',fr,MT['frame'])
        for x in range(-338,-44,49): room.box('nup',x+.4,x+48.6,Y-38,Y,84,184,MT['cab'],.5); room.box('nlow',x+.4,x+48.6,Y-60,Y,-86,-5,MT['cab'],.5); room.box('npull',x+43,x+44,Y-40.5,Y-39.4,90,112,MT['gold'],.2)
        for x in range(-44,338,49): room.box('nlow',x+.4,x+48.6,Y-60,Y,-86,-5,MT['cab'],.5)
        room.box('ntopn',-340,340,Y-63,Y,-5,-1,bpy.data.materials['marble'],.4); room.box('nled',-336,-46,Y-6,Y-5,82.5,83.6,room.glow('ny_led',(1,.55,.22),5))
        g=.0; garland([(w0-3,Y-8,z0),(w0-3,Y-8,z1+2),(66,Y-8,z1-4),(w1+3,Y-8,z1+2),(w1+3,Y-8,z0)],8.5,38,84,2); garland([(w0,Y-12,4),(60,Y-14,3),(w1,Y-12,4)],7.5,40,36,3)
        for x,h in ((-60,16),(-72,11)): p=candle(x,Y-30,-1,h,3.0,False); model.lathe('flame',[(0,0),(.5,.8),(.6,1.6),(.3,3),(0,4.4)],MT['flame'],tuple(p),n=16)
        # ночь за окном
        me=bpy.data.meshes.new('night'); me.from_pydata([(-260,260,-60),(420,260,-60),(420,260,260),(-260,260,260)],[],[(0,1,2,3)]); m=bpy.data.materials.new('ny_night'); m.use_nodes=True; N,K=m.node_tree.nodes,m.node_tree.links; N.clear(); ge=N.new('ShaderNodeNewGeometry'); se=N.new('ShaderNodeSeparateXYZ'); K.new(ge.outputs['Position'],se.inputs[0]); mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=0; mr.inputs[2].default_value=190; mr.inputs[3].default_value=.32; mr.inputs[4].default_value=.05; K.new(se.outputs[2],mr.inputs[0]); em=N.new('ShaderNodeEmission'); em.inputs[0].default_value=(.10,.20,.48,1); K.new(mr.outputs[0],em.inputs[1]); ou=N.new('ShaderNodeOutputMaterial'); K.new(em.outputs[0],ou.inputs[0]); model.add('night',me,m,False)
        for i in range(8):   # ели: ветви с хвоей и снегом
            x=-120+i*56+R.uniform(-14,14); y=224+R.uniform(-10,22); h=R.uniform(120,190); vs=[];fs=[];vn=[];fn=[]
            model.lathe('treecore',[(h*.13,-30),(h*.07,-30+h*.5),(0,-30+h*.96)],MT['ntree'],(x,y,0),n=12)
            for b in range(300):
                q=(b/300)**.85; zc=-30+h*(.04+.95*q); L0=(h*.24*max(0,1-q)**.9+2)*R.uniform(.75,1.08); a=R.uniform(0,6.283); dr=.30*L0
                for k in range(12):
                    u=(k+1)/12; p=V(x+math.cos(a)*L0*u,y+math.sin(a)*L0*u,zc-dr*u**1.5+.10*L0*u**4)
                    for sd in (-1,1):
                        ln=(1.05-u*.6)*L0*.22+1.0; n=V(math.cos(a+sd*1.0),math.sin(a+sd*1.0),R.uniform(-.45,-.05)); e=p+n*ln; w=V(0,0,.75); m=len(vs); vs+=[(p-w).tolist(),(p+w).tolist(),e.tolist()]; fs.append((m,m+1,m+2))
                        if R.random()<.5: m=len(vn); o=V(0,0,.55); g=p+n*ln*.75; c=np.cross(un(n),V(0,0,1))*.9; vn+=[(p+o-c).tolist(),(p+o+c).tolist(),(g+o*.8).tolist()]; fn.append((m,m+1,m+2))
            for nm,vv,ff,mt in (('tree',vs,fs,MT['ntree']),('treesnow',vn,fn,MT['tsnow'])): me=bpy.data.meshes.new(nm); me.from_pydata(vv,[],ff); model.add(nm,me,mt,False)
    with grp('table'):
        for x,y in ((-40,-36),(2,-40),(44,-36),(-40,30),(6,32),(50,30)): model.lathe('plate',model.fil([(0,0),(8,0),(13.5,1.4),(13.5,1.8),(8,.8),(0,.8)],.2),MT['plate'],(x,y,0),n=64); model.lathe('plate2',model.fil([(0,.9),(6,.9),(9.5,2.2),(9.5,2.5),(6,1.6),(0,1.6)],.2),MT['plate'],(x,y,0),n=64)
        for x in (-57,-15,27): room.box('fork',x,x+.8,-46,-27,0,.35,MT['gold'],.15); room.box('knife',x+33.4,x+34.2,-46,-27,0,.35,MT['gold'],.15)
        for x,y in ((-22,-14),(24,-16),(62,-14),(-24,16),(28,14)): q=tumbler(h=10,r=3.7); q.location=(x,y,0)
        garland([(-80,2,2),(-20,0,2.5),(30,2,2),(80,0,2)],7,46,34,7); ball('mand',[(-34,-7,3.4),(-28,-10,3.4),(16,-9,3.4),(38,-6,3.4),(44,-11,3.4),(-58,-5,3.4)],3.5,MT['orange'])
        SET['wicks']=[candle(x,y,0,h) for x,y,h in ((2,-6,17),(-46,6,19),(46,6,18))]
    with grp('guests'):
        for x,yaw,k,c,h in ((-52,3.0,'f','dark2','hair2'),(2,3.2,'m','black','hair'),(58,3.45,'f','silk','hair')):
            e,s=person(k,x,86,yaw,-108,1.0,c,h,seat=True,nm='g%d'%x); SET.setdefault('gpiv',[]).append(e)
    with grp('woman'): SET['wpiv'],SET['wsh']=person('f',-50,-92,-.42,-90,1.0,'silk','hair',bun=True,dress=True,nm='w'); a=model.lathe('ear',[(0,0),(.3,0),(.3,.1),(0,.1)],MT['gold'],n=8)
    with grp('jug'): SET['jug']=model.lathe('jug',[(0,0),(4.6,0),(5.6,3),(5.2,8),(3.9,12),(4.6,14.5),(4.3,14.5),(3.6,12),(4.9,8),(5.3,3),(4.4,.4),(0,.4)],MT['glass'],n=64); j=model.lathe('milk',[(0,.5),(4.3,.5),(5.2,3),(4.8,7.6),(0,7.6)],MT['cream'],n=48); j.parent=SET['jug']
    with grp('child'): SET['cpiv'],SET['csh']=person('m',-47,-90,-.25,-54,.655,'check','hair2',nm='c'); room.box('stool',-68,-26,-108,-74,-58,-54.5,MT['wood'],.6); [room.box('leg',x,x+4,y,y+4,-90,-58,MT['wood'],.3) for x in (-66,-32) for y in (-106,-80)]; room.box('bar',-64,-30,-104,-102,-76,-73,MT['wood'],.3)
    with grp('cbowl'):
        model.lathe('cb',model.fil([(0,0),(6,0),(11,5),(12.5,11),(11.9,11),(10.4,5.4),(0,1)],.3),MT['bowl'],(-38,-38,0),n=96); rings=[]
        blob('cbc',[(V(-38,-38,7),V(-38,-38,8),9.5,8.5),(V(-41,-40,12),V(-37,-37,13.5),4.2,3.6),(V(-34,-40,11.5),V(-37,-35,12.5),4,3),(V(-38,-37,14),V(-37,-37.5,18),2.6,.5)],MT['white'],.7,2.2)
    with grp('cake'):
        c=(-47,-2,0); model.lathe('stand',model.fil([(0,0),(8,0),(8,.8),(2,2),(1.8,8),(15.5,10),(15.5,10.6),(0,10.6)],.3),MT['glass'],c,n=96)
        blob('cakeb',[(V(c[0]+11*math.cos(a),c[1]+11*math.sin(a),12),V(c[0]+11*math.cos(a),c[1]+11*math.sin(a),20.5),2.2,2.2) for a in np.linspace(0,6.283,26)[:-1]]+[(V(c[0],c[1],15),V(c[0],c[1],18),9.5,9.5)]+[(V(c[0]+9*math.cos(a),c[1]+9*math.sin(a),24),V(c[0]+8.4*math.cos(a),c[1]+8.4*math.sin(a),26),2.3,.6) for a in np.linspace(0,6.283,15)[:-1]],MT['white'],.7,1.6)
        ball('berry',[(c[0]+R.gauss(0,3.4),c[1]+R.gauss(0,3.4),26.5+R.uniform(-.6,1.2)) for _ in range(34)],[R.uniform(.9,1.5) for _ in range(34)],MT['red'])
        SET['sp']=[]
        for dx,dy in ((-4,1),(4.5,-1)): room.box('stick',c[0]+dx-.12,c[0]+dx+.12,c[1]+dy-.12,c[1]+dy+.12,26,42,MT['frame']); SET['sp'].append(V(c[0]+dx,c[1]+dy,42))
    with grp('glasses'): SET['tum']=[tumbler() for _ in range(4)]
    rs=random.Random(9); SET['flk']=[(rs.uniform(-60,210),rs.uniform(162,212),rs.uniform(0,200),rs.uniform(.35,.95),rs.uniform(3.0,6.5),rs.uniform(0,6.28)) for _ in range(420)]
    for k in ('kf','spk'):   # тёплые точечные
        q=bpy.data.lights.new(k,'POINT'); q.color=(1,.55,.22); q.shadow_soft_size=2; o=bpy.data.objects.new(k,q); bpy.context.scene.collection.objects.link(o); SET[k]=o
ALL=('kitchen','table','guests','woman','jug','child','cbowl','cake','glasses')
def vis(kitchen,*names):
    for k in ALL:
        for o in SET.get('_'+k,[]): o.hide_render=k not in names and not(k=='kitchen' and kitchen)
    for o in RM:
        if o.name!='top' and not o.name.startswith('top.'): o.hide_render=(not kitchen) or o.location.y>1e9 or o.name.split('.')[0] in('nicheback','niche_fr','ntop','shelf','ledS','vase','book','slatsY','wY','lamp','wire','bulb-58','bulb54','Sphere')
    l.O['glowwall'].hide_render=kitchen
    for k in ('kf','spk'): SET[k].hide_render=True
def snow(f):
    t=f/12; dyn(ball('flk',[(x+5*math.sin(t*.7+p),y,(z-v*t*4.5)%200) for x,y,z,r,v,p in SET['flk']],[q[3] for q in SET['flk']],MT['snow']))
def kl(key=1,rim=1,at=(0,-10,20)):
    S=l.S; S('rimL',(-105,85,70),at,90000*rim,(1,.70,.40),18,90); S('rimR',(110,88,74),at,55000*rim,(.75,.82,1),30,90); S('top',(0,-10,150),at,60000*key,(1,.80,.56),90,60,130); S('key',(-150,-190,95),at,95000*key,(1,.80,.58),60,90); S('fill',(150,-190,50),at,42000*key,(1,.86,.70),60,90); S('sweep',(0,0,-500),at,0); S('wall',(0,0,-500),at,0)
def pt(k,p,w): o=SET[k]; o.hide_render=False; o.location=tuple(p); o.data.energy=w
def tick(f,n0): show_digit(max(0,n0-f//12))
def pose(s,f):
    clear(); n=LEN[s]; t=f/(n-1); e=.6*t+.4*ez(t); mt=False; bpy.context.scene.view_settings.exposure=0
    if s in('s0','s2','s4','s6','s8'):   # крупные планы на той же кухне, что и люди
        l.show('mixer'); vis(True); k0=1.0; S=l.S; l.em('m_disp',1.5); l.em('m_glow',2.0); l.O['piv_knob'].rotation_euler[1]=math.radians(80); snow(f+ORDER.index(s)*50); bpy.context.scene.view_settings.exposure=.45
        if s=='s0':   # вечер, свет приглушён: загорается экран
            on=ez((f-5)/4); q=ez((f-4)/16); at=(lerp(10.5,11.2,e),-10,lerp(24.0,24.6,e)); cam=(lerp(-13,-6,e),lerp(-74,-64,e),lerp(33,31,e)); l.cam(f,cam,at,58,(13.4,-10.6,26.5),5,.3); kl(.25+.75*q,.9+.7*q); S('sweep',(lerp(-70,40,t),-90,70),at,30000*q,(1,.88,.74),12,90,90); l.em('m_disp',1.7*on); l.em('m_glow',2.2*on); l.O['piv_knob'].rotation_euler[1]=math.radians(80*on); show_digit(10)
        elif s=='s2':   # венчик взбивает сливки в чаше
            for o in l.G['spin']: o.hide_render=False
            for o in l.G['mixer']:
                if o.name.split('.')[0] in('w','hubw') or o.name.startswith('lid') or o.name.startswith('chute'): o.hide_render=True
            show_digit(7); at=(lerp(-9,-8.5,e),-2,lerp(20,21,e)); cam=(lerp(-34,-28,e),lerp(-42,-47,e),lerp(57,56,e)); l.cam(f,cam,at,44,(-10,-4,18),7,.4); kl(1.5,1.9); S('sweep',(-40,-70,90),(-10,0,16),60000,(1,.92,.80),40,40,120)
            k=f/12*2*math.pi*1.15; l.PL.rotation_euler[2]=k; l.W.rotation_euler[2]=-k*2.6; wx,wy=l.pr.BX+l.pr.OFF*math.cos(k),l.pr.OFF*math.sin(k)
            vs=[];fs=[]; nr,na=34,120; RB=CR
            for i in range(nr+1):
                r=RB*i/nr
                for a_ in range(na):
                    a=2*math.pi*a_/na; x,y=l.pr.BX+r*math.cos(a),r*math.sin(a); dw=math.hypot(x-wx,y-wy); sp=.28*math.sin(3.1*r-2*a+k*1.0)*min(1,r/3)*(1-.6*r/RB); z=CZ+sp-1.3*math.exp(-(dw/4.4)**2)+.55*math.exp(-((dw-6)/1.5)**2)+.9*(r/RB)**4; vs.append((x,y,z))
            for i in range(nr):
                for a_ in range(na): b=(a_+1)%na; fs.append((i*na+a_,(i+1)*na+a_,(i+1)*na+b,i*na+b))
            me=bpy.data.meshes.new('cr'); me.from_pydata(vs,[],fs); dyn(model.add('cr',me,MT['white']))
        elif s=='s4':
            at=(2.5,-8,21); cam=(lerp(-44,-30,e),lerp(-104,-110,e),lerp(43,39,e)); l.cam(f,cam,at,58,(3,-12,20),6,.3); kl(1.5,1.9); S('sweep',(lerp(-90,90,t),-110,64),(0,-8,22),95000,(1,.90,.78),12,110,100); tick(f,4)
        elif s=='s6':
            at=(13.0,-10,lerp(25.4,25.8,e)); cam=(lerp(-4,1,e),lerp(-62,-50,e),lerp(31,30,e)); l.cam(f,cam,at,70,(13.4,-10.6,26.5),5,.2); kl(1.0,1.6); show_digit(1 if f<9 else 0)
        elif s=='s8':
            at=(1.5,-6,lerp(31,32,e)); cam=(lerp(-46,-22,e),lerp(-172,-164,e),lerp(46,44,e)); l.cam(f,cam,at,50,(3,-12,20),3.0,.6); kl(1.7,2.0); S('sweep',(lerp(-95,95,ez(t*1.1-.03)),-110,70),(0,-8,24),90000,(1,.92,.80),12,120,100); show_digit(0)
    else:
        l.show('mixer'); kl(1.9,2.0); sc_=bpy.context.scene; sc_.view_settings.exposure=.55; l.em('m_disp',1.5); l.em('m_glow',2.0); l.O['piv_knob'].rotation_euler[1]=math.radians(80); snow(f+ORDER.index(s)*50)
        if s=='s1':
            vis(True,'woman','jug'); at=(-33,-20,lerp(24,23,e)); cam=(lerp(-4,-12,e),lerp(-280,-262,e),lerp(74,67,e)); l.cam(f,cam,at,38,(0,-16,24),3.2,.8); tick(f,10)
            p=SET['wpiv']; p.rotation_euler=(math.radians(3+.5*math.sin(f*.25)),0,-.42+.015*math.sin(f*.2)); bpy.context.view_layer.update(); k=ez((f-3)/9); J=SET['jug']; jc=V(-31,-24,40+1.2*math.sin(f*.2)); tilt=math.radians(lerp(18,72,k)); ax=un(V(.35,1,0)); mtx=Matrix.Translation(Vector(jc))@Matrix.Rotation(tilt,4,Vector(ax))@Matrix.Translation(Vector((0,0,-7))); J.matrix_world=mtx; bpy.context.view_layer.update(); lip=np.array(mtx@Vector((4.6,0,14.5)))
            if k>.55: g=ez((f-9)/4); end=lerp(lip,V(-17.5,-7,31.5),1); q=[lip+(end-lip)*u*V(1,1,0)+V(0,0,1)*((end-lip)[2]*u**2) for u in np.linspace(0,g,12)]; dyn(model.tube('stream',[tuple(x) for x in q],.55,MT['cream']))
            sh=[world(p,q) for q in SET['wsh']]; c=np.array(J.matrix_world@Vector((0,0,6))); arm(sh[1],c+V(1,-10,-3),V(.6,-.3,-1),V(-.1,1,.25),V(-.3,0,1),.75,MT['silk'],MT['skin']); arm(sh[0],c+V(-10,-5,5),V(-1,-.2,-.8),V(1,.5,.1),V(0,.3,-1),.75,MT['silk'],MT['skin'])
        elif s=='s3':
            vis(True,'table','guests'); [setattr(o,'hide_render',True) for o in l.G['mixer']]; at=(lerp(-6,0,e),-4,lerp(24,25,e)); cam=(lerp(34,26,e),lerp(-128,-118,e),lerp(48,44,e)); l.cam(f,cam,at,42,(2,-8,24),2.2,.8); kl(1.3,2.0,(0,10,24))
            w=SET['wicks']; lit=f>=17
            for i,c in enumerate(w):
                if i or lit: flame(c,1.15*(ez((f-16)/6) if not i else 1)+.01,f+i*9)
            k=ez(f/15); b=ez((f-22)/12); tip=lerp(V(-24,-34,34),w[0]+V(-.6,-.5,1.6),k)+b*V(-22,-18,10); W=tip+V(-13,-13,1); d=un(tip-W); dyn(model.tube('match',[tuple(W+d*7),tuple(tip)],.17,MT['wood'])); 
            if b<.5: flame(tip-V(0,0,.4),.75,f)
            pt('kf',(tip if not lit else w[0])+V(0,-3,4),2600+300*math.sin(f*2.3)); arm(V(-62,-86,58),W,V(-.5,-.6,-1),d,V(.4,-.3,-1),.62,MT['black'],MT['skin'],34,30,1.08); arm(V(-52,-104,50),V(-19,-22,8.5),V(-.6,-.2,-1),V(1,.75,-.12),V(.3,.2,-1),.55,MT['black'],MT['skin'],46,42,1.08)
            for i,o in enumerate(SET['gpiv']): o.rotation_euler[0]=math.radians(-3+2.0*math.sin(f*.17+i*2)); o.rotation_euler[2]=(3.0,3.2,3.45)[i]+.10*math.sin(f*.12+i*1.7)
        elif s=='s5':
            vis(True,'child','cbowl'); at=(-27,-22,lerp(5,8,e)); cam=(lerp(-6,-14,e),lerp(-290,-262,e),lerp(58,52,e)); l.cam(f,cam,at,43,(-20,-30,14),4,.8); show_digit(max(1,4-f//12)); p=SET['cpiv']; a,b=ez(f/11),ez((f-17)/9); p.rotation_euler=(math.radians(-1+8*a-7*b),math.radians(2*math.sin(f*.3)),-.25-.12*a); bpy.context.view_layer.update(); sh=[world(p,q) for q in SET['csh']]
            hd=world(p,V(0,14*.655,151*.655)); rest=sh[1]+V(9,10,-26); dip=V(-41,-46,19.5); W=lerp(lerp(rest,dip,a),hd+V(9,-1,-7),b); d=lerp(lerp(V(.1,.8,-.5),V(.35,.8,-.45),a),V(-.75,.35,.55),b); arm(sh[1],W,V(.8,-.4,-.8),d,lerp(V(0,-.4,-1),V(-.4,.8,0),b),1.0,MT['check'],MT['skin'],28,26,.66,True)
            if a>.95: u=un(d); dyn(ball('dab',[W+u*(15.4*.66)],1.0,MT['white']))
            arm(sh[0],V(-68,-62,1.8),V(-1,-.3,.1),V(.2,1,-.05),V(0,0,-1),.12,MT['check'],MT['skin'],28,26,.66)
        elif s=='s7':
            vis(True,'cake','glasses'); show_digit(0); at=(-13,-26,lerp(17,20,e)); cam=(lerp(-2,2,e),lerp(-190,-204,e),lerp(66,64,e)); l.cam(f,cam,at,46,(-6,-30,16),4,.8); a=ez(f/11); bo=math.exp(-max(0,f-11)*.35)*math.sin(max(0,f-11)*.9)*1.6; r=lerp(19,6.7,a)+max(0,bo)+1.2*ez((f-18)/16); C=V(-6,-76,lerp(6,12,a)+1.5*math.sin(f*.15))
            for i,(ang,S0,cl) in enumerate(((150,(-78,-104,16),'silk'),(222,(-60,-136,20),'black'),(318,(46,-136,18),'knit'),(30,(62,-104,18),'black'))):
                q=math.radians(ang); g=C+V(math.cos(q)*r,math.sin(q)*r,0); T=SET['tum'][i]; T.location=tuple(g); T.rotation_euler=(0,math.radians(-7*math.cos(q)*a),0); S0=V(*S0); u=un((g-S0)*V(1,1,0)); sd=np.cross(u,V(0,0,1))*(1 if i<2 else -1); W=g-u*9.6+sd*3.4+V(0,0,2.6); E=S0; c=W-un(W-E)*3; dyn(blob('sleeve',[(E,c,5.6,3.6)],MT[cl],1.0,2)); hand(W,un(u+sd*.12),-sd,.62,MT['skin'],1.0)
            rr=random.Random(f*7+1); pts=[]; tb=[]
            for p in SET['sp']:
                p=p-V(0,0,8*t); pts.append(p)
                for _ in range(26): v=un(V(rr.gauss(0,1),rr.gauss(0,1),rr.gauss(0,1))); L0=rr.uniform(1,8); a0=p+v*L0; dyn(model.tube('sk',[tuple(a0),tuple(a0+v*rr.uniform(.6,2.4)-V(0,0,.2))],.05,MT['spark']))
            dyn(ball('spc',pts,.7,MT['spark'])); pt('spk',pts[0]+V(4,-6,3),3800+1300*rr.random())
            for i,(x,z,f0) in enumerate(((47,86,0),(38,68,8),(56,97,16),(45,74,24),(52,92,32))):   # салют
                u=(f-f0)/14
                if 0<u<1.25:
                    rq=random.Random(i); R0=17*(1-math.exp(-3*u)); fade=max(.02,1-u/1.25)
                    for j in range(30): v=un(V(rq.gauss(0,1),.15*rq.gauss(0,1),rq.gauss(0,1))); a0=V(x,176,z)+v*R0*rq.uniform(.8,1)-V(0,0,9*u*u); dyn(model.tube('fw',[tuple(a0-v*R0*.35*fade),tuple(a0)],.42*fade,MT['fw']))
    return mt
def main():
    A=sys.argv; build(); sc=l.sc
    if A[1]=='still': J=[(q.split(':')[0],int(q.split(':')[1]),os.path.abspath(f'{A[3]}_{q.replace(":","_")}.png')) for q in A[2].split(',')]; w,spp=int(A[4]),int(A[5])
    else:
        J=[]; w,spp=int(A[3]),int(A[4])
        for s in (A[5:] or ORDER): os.makedirs(f'{A[2]}/{s}',exist_ok=True); J+=[(s,f,os.path.abspath(f'{A[2]}/{s}/f{f:04d}.png')) for f in range(LEN[s])]
    scene.cfg(sc,w,spp); y=sc.cycles; y.max_bounces=6; y.diffuse_bounces=2; y.transmission_bounces=5; sc.render.use_motion_blur=False; sc.render.use_persistent_data=False
    for s,f,o in J:
        if A[1]=='anim' and os.path.exists(o): continue
        pose(s,f); sc.render.filepath=o; bpy.ops.render.render(write_still=True)
if __name__=='__main__': main()
