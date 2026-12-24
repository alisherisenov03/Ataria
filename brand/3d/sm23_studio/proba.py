"""Проба «живой» сцены: венчик работает планетарно, мука летит в контровом свете. 72 кадра, 24 к/с.
python3 proba.py sim | python3 proba.py still OUT.png[,..] КАДР[,..] W SPP | python3 proba.py anim DIR A B STEP W SPP"""
import sys, os, math, numpy as np
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D)
N=96; WARM=60; BX=-10.7; OFF=3.6; ZT=27.3; SIM=os.environ.get('SIM','/tmp/flour.npz')
def ez(t): t=max(0,min(1,t)); return t*t*t*(t*(6*t-15)+10)
def run(f): # плавный разгон: накопленная фаза, в кадрах полного хода
    a=26.0; t=max(0.0,f-4); return t*t/(2*a) if t<a else t-a/2
def orbit(f): return math.radians(-115+4.6*run(f))
def spin(f): return math.radians(-13.0*run(f))
def speed(f): return ez((f-2)/30)
def axis(f): a=orbit(f); return BX+OFF*math.cos(a), OFF*math.sin(a)
# ---------- мука
def noise_field(rng,k=22,L=(7,26)):
    d=rng.normal(size=(k,3)); d/=np.linalg.norm(d,axis=1)[:,None]; l=np.exp(rng.uniform(np.log(L[0]),np.log(L[1]),k)); K=d*(2*np.pi/l)[:,None]; a=np.cross(rng.normal(size=(k,3)),K); a/=np.linalg.norm(a,axis=1)[:,None]; a*=(l/l.max())[:,None]**.6; ph=rng.uniform(0,6.28,k); w=rng.uniform(.4,1.5,k)
    return lambda p,t: np.cos(p@K.T+ph+w*t)@a   # поперечные волны: поле без источников
def sim():
    import types; sys.modules.setdefault('bpy',types.ModuleType('bpy')); rng=np.random.default_rng(3); u=noise_field(rng); n=int(os.environ.get('NP',1100000)); T=N+WARM; dt=1/24; sub=3
    # сеют сверху: завеса спереди и сзади комбайна, порциями
    birth=np.sort(rng.uniform(-70,T,n)); cx=rng.choice([-24,-17,-10,-4],n,p=[.3,.32,.26,.12])+rng.normal(0,4.6,n); front=rng.random(n)<.62
    y=np.where(front,rng.normal(-13.2,2.4,n),rng.normal(14,2.6,n)); left=rng.random(n)<.34; cx=np.where(left,rng.normal(-26.5,2.2,n),cx); y=np.where(left,rng.uniform(-10,10,n),y)
    g=(.55+.45*np.sin(birth*.21+cx*.30)+.25*np.sin(birth*.083)); keep=rng.random(n)<np.clip(g,.12,1); birth,cx,y=birth[keep],cx[keep],y[keep]; n=len(birth)
    p=np.stack([cx,y,np.full(n,50.0)+rng.uniform(0,3,n)],1); rad=np.exp(rng.normal(np.log(.0075),.38,n)).clip(.004,.022); big=rng.random(n)<.015; rad[big]*=2.4
    vs=np.interp(rad,[.004,.010,.025,.06],[7,13,24,36]); v=np.zeros((n,3)); v[:,2]=-vs*1.3; tau=np.interp(rad,[.004,.012,.06],[.04,.09,.25]); out=[];vel=[]
    alive=np.zeros(n,bool); rest=np.zeros(n,bool)
    for f in range(-70,T):
        fr=f-WARM
        for s in range(sub):
            tt=fr+s/sub; act=(birth<=f)&~rest; q=p[act]
            if len(q)==0: continue
            ax,ay=axis(tt); sp=speed(tt); dx=q[:,0]-ax; dy=q[:,1]-ay; r=np.hypot(dx,dy)+1e-6; zz=(q[:,2]-19)/8.5; env=np.exp(-zz**2)*sp
            ut=-62*np.exp(-((r-6)/6.5)**2)*env                    # увлекает за собой (направление вращения венчика)
            ur=np.where(r<9,18,-26*np.exp(-((r-15)/8)**2))*env          # подсос снаружи, выброс у проволоки
            U=np.stack([-dy/r*ut+dx/r*ur, dx/r*ut+dy/r*ur, 16*env*np.exp(-((r-8)/5)**2)],1)
            U+=u(q,tt/24)*(9+26*sp*np.exp(-(r/22)**2))[:,None]*.55; U[:,2]-=vs[act]
            h=dt/sub; k=1-np.exp(-h/tau[act]); v[act]+=(U-v[act])*k[:,None]; p[act]=q+v[act]*h
        low=(p[:,2]<rad)&(birth<=f); p[low,2]=rad[low]*.6; v[low]=0; rest|=low
        if fr>=0: ok=birth<=f; out.append(np.where(ok[:,None],p,1e4).astype(np.float32)); vel.append(v.astype(np.float32).copy())
    np.savez(SIM,p=np.array(out),v=np.array(vel),r=rad.astype(np.float32)); print('мука',n,np.array(out).shape)
# ---------- сцена
def main():
    import bpy, scene, model; from mathutils import Vector
    import room; rb=room.build; RM=[]
    def wrap(): b=set(bpy.data.objects); rb(); RM.extend(o for o in bpy.data.objects if o not in b)
    room.build=wrap; sc,co,L=scene.setup(); O=bpy.data.objects
    for o in RM:
        if o.name!='top': o.hide_render=True
    scene.backdrop(); BN=bpy.data.materials['m_back'].node_tree.nodes
    KEEP_AT={'hubw','w'}
    names=lambda *a:[o for o in O if o.name.split('.')[0] in a]
    for o in names('bowl','bowl_in','rim','foot','handle','bracket','lid','lid_edge','lid_ring','chute','chute_floor','chute_edge','hubw','w','lamp','wire'): o.hide_render=True
    for o in O:   # заклёпки, защёлки экрана, насадки на столе
        if o.name.startswith(('Sphere','Cube')) or o.name.startswith('bulb'): o.hide_render=True
    # всё, что лежит на столе как насадки: корневые пустышки put()
    for o in O:
        if o.type=='EMPTY' and o.name not in('piv_knob','piv_whisk'):
            for c in o.children_recursive: c.hide_render=True
    import nasadki; nasadki.mats() if not nasadki.M else None
    # венчик той же формы, что утверждён, перевёрнут вниз проволокой
    b4=set(O); nasadki.whisk(); new=[o for o in O if o not in b4]; W=O.new('whisk',None); sc.collection.objects.link(W)
    for o in new: o.parent=W
    P=O.new('planet',None); sc.collection.objects.link(P); P.location=(BX,0,0); W.parent=P; W.location=(OFF,0,ZT); W.scale=(1,1,-1)
    dk=bpy.data.materials['dark']; d1=model.lathe('pl_disc',model.fil([(0,27.55),(5.6,27.55),(5.95,27.8),(5.95,28.7)],.18),dk,(0,0,0),n=128); d2=model.lathe('pl_boss',model.fil([(0,26.6),(1.75,26.6),(1.95,26.9),(2.1,27.6)],.15),dk,(OFF,0,0),n=64); d3=model.lathe('pl_ax',[(0,23.8),(.62,23.8),(.62,27)],bpy.data.materials['chrome'],(OFF,0,0),n=48)
    for o in (d1,d2,d3): o.parent=P
    # мука
    m=bpy.data.materials.new('flour'); m.use_nodes=True; T,K=m.node_tree.nodes,m.node_tree.links; T.clear(); a=T.new('ShaderNodeBsdfDiffuse'); a.inputs[0].default_value=(.90,.88,.84,1); b=T.new('ShaderNodeBsdfTranslucent'); b.inputs[0].default_value=(.95,.92,.86,1); x=T.new('ShaderNodeMixShader'); x.inputs[0].default_value=.62; o=T.new('ShaderNodeOutputMaterial'); K.new(a.outputs[0],x.inputs[1]); K.new(b.outputs[0],x.inputs[2]); K.new(x.outputs[0],o.inputs[0])
    z=np.load(SIM); PP,VV,RR=z['p'],z['v'],z['r']
    def cloud(name,p,r,v=None):
        old=O.get(name)
        if old: q=old.data; O.remove(old); bpy.data.pointclouds.remove(q)
        pc=bpy.data.pointclouds.new(name); pc.resize(len(p)); at=pc.attributes
        g=lambda n,t:at.get(n) or at.new(n,t,'POINT')
        g('position','FLOAT_VECTOR').data.foreach_set('vector',p.ravel()); g('radius','FLOAT').data.foreach_set('value',r)
        if v is not None: g('velocity','FLOAT_VECTOR').data.foreach_set('vector',v.ravel())
        pc.materials.append(m); o=bpy.data.objects.new(name,pc); sc.collection.objects.link(o); return o
    # припорошённый стол и основание
    rng=np.random.default_rng(8); n=90000; q=np.stack([rng.normal(-13,15,n),rng.normal(-14,10,n),np.zeros(n)],1); s=model.sdf; keep=s(q[:,0],q[:,1],np.full(n,1.5))>.2; q=q[keep]; cl=np.sin(q[:,0]*.5+2*np.sin(q[:,1]*.3))+np.sin(q[:,1]*.7+1.3*np.sin(q[:,0]*.23)); q=q[rng.random(len(q))<np.clip(.35+.4*cl,.04,1)]; r=np.exp(rng.normal(np.log(.013),.4,len(q))).clip(.006,.045); q[:,2]=r*.6; cloud('dust',q.astype(np.float32),r.astype(np.float32))
    def pose(f):
        t=f/(N-1); e=.55*t+.45*ez(t); c=co.data; h=math.radians(scene.lerp(-112,-79,e)); r=scene.lerp(60,92,e); tx,tz=scene.lerp(-11.5,-3.0,e),scene.lerp(18.0,21.5,e)
        co.location=(tx+r*math.cos(h),r*math.sin(h),scene.lerp(12.5,23,e)); c.lens=70; scene.look(co,(tx,-2,tz)); c.dof.focus_distance=(Vector((BX,-4.5,18))-co.location).length; c.dof.aperture_fstop=1.8
        g=.0009; w=lambda k,p:math.sin(f*k+p)+.6*math.sin(f*k*2.3+p*1.7); co.location+=Vector((w(.061,1),w(.047,2.3),w(.071,.4)))*.07; co.rotation_euler.x+=g*w(.083,.2); co.rotation_euler.z+=g*w(.067,1.4)
        BN['cam'].outputs[0].default_value=math.atan2(-co.location.y,-co.location.x)+math.radians(5); BN['gain'].outputs[0].default_value=1.1
        P.rotation_euler[2]=orbit(f); W.rotation_euler[2]=spin(f)
        O['piv_knob'].rotation_euler[1]=math.radians(80*ez((f+6)/16))
    def lights():
        for l in L.values(): l.hide_render=True
        def S(n,loc,at,pw,col,sx=None,sy=None,sp=None):
            l=L[n]; l.hide_render=False; l.location=loc; scene.look(l,at); l.data.energy=pw; l.data.color=col
            if sx: l.data.size=sx; l.data.size_y=sy
            if sp: l.data.spread=math.radians(sp)
        S('rimL',(-80,62,70),(-12,-4,18),170000,(1,.80,.56),16,60,60); S('rimR',(62,80,62),(-8,-4,18),110000,(1,.68,.36),14,70,60)
        S('key',(-75,-62,48),(-6,-4,20),26000,(1,.95,.88)); S('wall',(40,-200,60),(0,0,20),26000,(.95,.97,1)); S('top',(-10,6,125),(-10,0,20),42000,(1,.84,.62)); S('fill',(80,-70,30),(5,0,18),14000,(.85,.92,1))
        st=lambda mm,v:[n for n in bpy.data.materials[mm].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Emission Strength'].__setattr__('default_value',v); st('m_disp',1.5); st('m_glow',2.0)
        [n for n in bpy.data.materials['m_disp'].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Specular IOR Level'].default_value=.03
    lights(); A=sys.argv; W_,spp=int(A[-2]),int(A[-1]); scene.cfg(sc,W_,spp); R=sc.render; R.use_persistent_data=False
    if A[1]=='still': J=list(zip(map(int,A[3].split(',')),A[2].split(',')))
    else: os.makedirs(A[2],exist_ok=True); J=[(f,f'{A[2]}/f{f:04d}.png') for f in range(int(A[3]),int(A[4]),int(A[5]))]
    R.use_motion_blur=True; R.motion_blur_shutter=.5; R.motion_blur_position='CENTER'
    for f,out in J:
        out=os.path.abspath(out)
        if A[1]=='anim' and os.path.exists(out): continue
        for o in (co,P,W): o.animation_data_clear()
        for k in (f+1,f-1,f):
            pose(k)
            for o,ch in ((co,'location'),(co,'rotation_euler'),(P,'rotation_euler'),(W,'rotation_euler')): o.keyframe_insert(ch,frame=k)
        p=PP[f]; ok=(p[:,0]<500)&(p[:,2]>.05); ok&=model.sdf(*np.where(ok[:,None],p,0).T.astype(np.float64))>.03; cloud('flour',p[ok],RR[ok],VV[f][ok]*.45)
        sc.frame_set(f); R.filepath=out; bpy.ops.render.render(write_still=True)
if __name__=="__main__": sim() if sys.argv[1]=="sim" else main()
