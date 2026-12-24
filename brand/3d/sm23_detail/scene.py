"""Облёт и разбор AT-SM23 «до винтика», 9:16.
python scene.py still OUTDIR КАДРЫ(через запятую) [W] [SPP]
python scene.py anim OUTDIR A B ШАГ [W] [SPP]   (готовые кадры пропускаются)"""
import bpy, math, sys, os
from mathutils import Vector
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D); import timeline as TL, model as M
from timeline import seg, ease
BL=D+'/_model.blend'
def look(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def setup():
    if not os.path.exists(BL) or os.path.getmtime(BL)<max(os.path.getmtime(D+'/'+n) for n in ('model.py','parts.py','kit.py','panel.py')):
        import parts; bpy.ops.wm.read_factory_settings(use_empty=True); parts.build(); bpy.ops.wm.save_as_mainfile(filepath=BL)
    bpy.ops.wm.open_mainfile(filepath=BL); sc=bpy.context.scene
    # окружение для отражений: студия с мягким верхом и тёмным низом; камера видит только задник
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; N,L=w.node_tree.nodes,w.node_tree.links; bg=N['Background']; tc=N.new('ShaderNodeTexCoord'); sp=N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'],sp.inputs[0]); r=N.new('ShaderNodeValToRGB'); mp=N.new('ShaderNodeMapRange'); mp.inputs[1].default_value=-1; L.new(sp.outputs[2],mp.inputs[0]); L.new(mp.outputs[0],r.inputs[0])
    # тёмные и светлые вертикальные щиты вокруг стола: без них хром и сталь отражают пустоту и выглядят «зализанно»
    at=N.new('ShaderNodeMath'); at.operation='ARCTAN2'; L.new(sp.outputs[1],at.inputs[0]); L.new(sp.outputs[0],at.inputs[1]); nz=N.new('ShaderNodeTexNoise'); nz.noise_dimensions='2D'; nz.inputs['Scale'].default_value=1.55; nz.inputs['Detail'].default_value=.6; cb=N.new('ShaderNodeCombineXYZ')
    for i,fn in enumerate(('COSINE','SINE')): q=N.new('ShaderNodeMath'); q.operation=fn; L.new(at.outputs[0],q.inputs[0]); L.new(q.outputs[0],cb.inputs[i])
    L.new(cb.outputs[0],nz.inputs['Vector']); pr=N.new('ShaderNodeMapRange'); pr.interpolation_type='SMOOTHSTEP'; pr.inputs[1].default_value=.43; pr.inputs[2].default_value=.57; pr.inputs[3].default_value=.16; pr.inputs[4].default_value=1.55; L.new(nz.outputs[0],pr.inputs[0]); L.new(r.outputs[0],bg.inputs[0]); L.new(pr.outputs[0],bg.inputs[1])
    e=r.color_ramp.elements; e[0].position=.0; e[0].color=(.006,.020,.015,1); e[1].position=1; e[1].color=(.30,.32,.31,1)
    for p,c in ((.31,(.055,.080,.072,1)),(.46,(.17,.21,.195,1)),(.60,(.27,.33,.31,1)),(.80,(.22,.27,.25,1))): q=e.new(p); q.color=c
    # задник: изумрудный градиент за товаром, видит только камера
    bpy.ops.mesh.primitive_cylinder_add(vertices=256,radius=460,depth=1500,location=(0,0,0),end_fill_type='NOTHING'); o=bpy.context.object; o.name='backdrop'; bpy.ops.object.shade_smooth(); o.visible_glossy=o.visible_diffuse=o.visible_shadow=o.visible_transmission=False
    m=bpy.data.materials.new('m_back'); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; N.clear(); o.data.materials.append(m); wi=N.new('ShaderNodeTexCoord'); s=N.new('ShaderNodeSeparateXYZ'); L.new(wi.outputs['Window'],s.inputs[0])
    def Mx(op,*a):
        q=N.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate(a):
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: L.new(v,q.inputs[i])
        return q.outputs[0]
    dx=Mx('DIVIDE',Mx('SUBTRACT',s.outputs[0],.5),.62); dy=Mx('DIVIDE',Mx('SUBTRACT',s.outputs[1],.56),.42); g=Mx('EXPONENT',Mx('MULTIPLY',-1.,Mx('ADD',Mx('MULTIPLY',dx,dx),Mx('MULTIPLY',dy,dy))))
    x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(g,x.inputs[0]); x.inputs[6].default_value=(.0012,.0100,.0070,1); x.inputs[7].default_value=(.008,.075,.050,1); em=N.new('ShaderNodeEmission'); L.new(x.outputs[2],em.inputs[0]); ou=N.new('ShaderNodeOutputMaterial'); L.new(em.outputs[0],ou.inputs[0])
    # подиум: полированный тёмно-изумрудный камень с прожилками
    pm,N,L,b=M.P('podium',(.004,.030,.021),0,.26,Specular_IOR_Level=.32); ge=N.new('ShaderNodeNewGeometry')
    n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=.035; n1.inputs['Detail'].default_value=9; n1.inputs['Distortion'].default_value=1.4; L.new(ge.outputs['Position'],n1.inputs[0])
    v=N.new('ShaderNodeMath'); v.operation='ABSOLUTE'; vs=N.new('ShaderNodeMath'); vs.operation='SUBTRACT'; vs.inputs[1].default_value=.5; L.new(n1.outputs[0],vs.inputs[0]); L.new(vs.outputs[0],v.inputs[0]); mr=N.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; mr.inputs[1].default_value=.0; mr.inputs[2].default_value=.016; mr.inputs[3].default_value=.55; mr.inputs[4].default_value=0; L.new(v.outputs[0],mr.inputs[0])
    mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; L.new(mr.outputs[0],mx.inputs[0]); mx.inputs[6].default_value=(.004,.030,.021,1); mx.inputs[7].default_value=(.045,.13,.10,1); L.new(mx.outputs[2],b.inputs['Base Color'])
    q0=q=M.lathe('podium',M.fil([(0,0),(41,0),(41,-3.2),(40.2,-3.6),(40.2,-300)],.5,8),pm,n=320); q.data.set_sharp_from_angle(angle=math.radians(40))
    Lg={}
    def area(name,sx,sy,col,spread,soft=.25):
        l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.color=col; l.spread=math.radians(spread); o=bpy.data.objects.new(name,l); o.visible_camera=False; sc.collection.objects.link(o); Lg[name]=o
        l.use_nodes=True; T=l.node_tree; em=[q for q in T.nodes if q.type=='EMISSION'][0]; uv=T.nodes.new('ShaderNodeTexCoord'); xy=T.nodes.new('ShaderNodeSeparateXYZ'); T.links.new(uv.outputs['UV'],xy.inputs[0]); m=None
        for i in (0,1):
            a=T.nodes.new('ShaderNodeMath'); a.operation='SUBTRACT'; a.inputs[1].default_value=.5; T.links.new(xy.outputs[i],a.inputs[0]); b=T.nodes.new('ShaderNodeMath'); b.operation='ABSOLUTE'; T.links.new(a.outputs[0],b.inputs[0])
            r=T.nodes.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=.5; r.inputs[2].default_value=soft; T.links.new(b.outputs[0],r.inputs[0])
            if m: q=T.nodes.new('ShaderNodeMath'); q.operation='MULTIPLY'; T.links.new(m.outputs[0],q.inputs[0]); T.links.new(r.outputs[0],q.inputs[1]); T.links.new(q.outputs[0],em.inputs['Strength'])
            m=r
    area('key',66,120,(1,.965,.92),120); area('fill',36,120,(.88,.95,1),120); area('rimL',20,130,(1,.90,.78),120); area('rimR',20,130,(.86,1,.95),120); area('top',110,60,(1,.98,.95),130); area('front',150,70,(.95,.98,1),180,.1); area('low',90,20,(.8,1,.93),150)
    cl=bpy.data.collections.new('no_podium'); cl.objects.link(q0)
    for n in ('rimL','rimR'): Lg[n].light_linking.receiver_collection=cl
    for it in cl.collection_objects: it.light_linking.link_state='EXCLUDE'
    c=bpy.data.cameras.new('cam'); c.sensor_fit='VERTICAL'; c.sensor_height=36; c.clip_end=9000; c.dof.use_dof=True; c.dof.aperture_blades=9; co=bpy.data.objects.new('cam',c); sc.collection.objects.link(co); sc.camera=co
    return sc,co,Lg
ENERGY=dict(key=150000,fill=62000,rimL=120000,rimR=110000,top=120000,front=52000,low=14000)
OFFX=M.BX+2.9
def pose(n,co,L):
    C=TL.F_(n); F=TL.old(C); f=F-TL.SH      # n — кадр ролика, C — путь камеры, F/f — разборка
    loc,tg,lens,A,az,d=TL.cam(C); co.location=loc; look(co,tg); c=co.data; c.lens=lens; c.dof.aperture_fstop=.001*lens/A
    near=1-ease((d-60)/60); foc=d-(1-near)*(2+6*(1-ease((F-270)/30)+ease((F-545)/40))); c.dof.focus_distance=foc
    a=math.radians(az)-math.pi/2; T=Vector((tg[0]*.6,tg[1]*.6,max(20,tg[2])))
    for n,da,rr,z in (('key',-52,120,38),('fill',46,120,16),('rimL',-146,112,26),('rimR',146,112,26),('front',-8,200,22),('low',0,110,-19)):
        q=a+math.radians(da); L[n].location=T+Vector((rr*math.cos(q),rr*math.sin(q),z)); L[n].location.z=max(L[n].location.z,8 if n=='low' else 30); look(L[n],T)
    L['top'].location=T+Vector((8*math.cos(a),8*math.sin(a),95 if tg[2]<45 else 80)); look(L['top'],T); L['top'].location.z=max(L['top'].location.z,125)
    sw=ease(F/46) # в начале свет скользит по логотипу
    for n,e in ENERGY.items(): L[n].data.energy=e*(1 if n!='front' else 1)*( .25+.75*sw if n in('key','front','top') else 1)
    if F<60: q=a+math.radians(-52-46*(1-sw)); L['key'].location=T+Vector((120*math.cos(q),120*math.sin(q),38)); look(L['key'],T)
    O=bpy.data.objects
    for g,(v,*_) in TL.E.items():
        e=O['G_'+g]; b=e.get('b') or list(e.location); e['b']=list(b); k=TL.amount(g,f); e.location=Vector(b)+Vector(v)*k
    on=ease((F-100)/26); lit=ease((F-34)/14); ringl=ease((F-102)/20)
    O['G_knob'].rotation_euler[1]=math.radians(40*on); O['G_lever'].rotation_euler[1]=math.radians(26*(ease((F-268)/20)-ease((F-572)/14)))      # замок головы открывается перед разбором
    # кинематика: 13/39, 14/53, водило/сателлит
    r=max(0,C-108)*9; R=math.radians(r*3); O['G_rotor'].rotation_euler[0]=R; lay=R*13/39; O['G_lay'].rotation_euler[2]=lay; big=-lay*14/53; O['G_big'].rotation_euler[2]=big; O['G_carrier'].rotation_euler[2]=big if False else 0
    # насадки
    kb=TL.amount('bowl',f); bo=Vector((-2,-20,0))*kb; up=seg(f,244,268)-seg(f,454,476)
    w0=Vector((OFFX,0,27.7))+bo; ws=Vector((OFFX-2,-20,48.5)); wt=Vector((0,-46,50)); s=seg(f,400,428)-seg(f,438+14,470)
    p=w0.lerp(ws,up); p=p.lerp(wt,s) if f>390 else p; O['G_whisk'].location=p
    for g,x in (('hook',-13.2),('beater',14.0)):
        o=O['G_'+g]; k=seg(f,398,430) if f<444 else 1-seg(f,450,476); o.location=(x*(1+4.5*(1-k)),-46,50+8*(1-k)); o.rotation_euler[2]=math.radians((1-k)*140*(1 if x>0 else -1)+ (f-430)*.45)
        for q in o.children: q.hide_render=k<=.002
    O['G_whisk'].rotation_euler[2]=math.radians((f-430)*.45)
    def st(m,v): [n for n in bpy.data.materials[m].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Emission Strength'].default_value=v
    bpy.data.materials['m_disp'].node_tree.nodes['lit'].outputs[0].default_value=.78*lit; st('m_glow',1.5*ringl)
    bpy.data.materials['glassblk'].node_tree.nodes['near'].inputs[1].default_value=.17*near+.07     # на общих планах софтбокс не должен засвечивать стекло
    hid=TL.amount('cap',f)<=0                                      # закрытый корпус: начинку не считаем
    for g in ('motor','rotor','lay','big','pcb','pot'):
        for q in O['G_'+g].children: q.hide_render=hid
def shut(F): return (.22+.10*TL.ease((F-140)/30))*(1-.75*(TL.ease((F-414)/14)-TL.ease((F-500)/14)))      # выдержка в долях пути камеры
def cfg(sc,W,spp):
    r=sc.render; r.engine='CYCLES'; r.resolution_x=W; r.resolution_y=W*16//9; r.resolution_percentage=100; r.fps=TL.FPS; r.use_persistent_data=True; y=sc.cycles; y.device='CPU'
    y.samples=spp; y.use_adaptive_sampling=True; y.adaptive_threshold=float(os.environ.get('TH','.04')); y.adaptive_min_samples=int(os.environ.get('MN','0')); y.use_denoising=True; y.denoiser='OPENIMAGEDENOISE'; y.max_bounces=int(os.environ.get('MB','7')); y.glossy_bounces=min(5,int(os.environ.get('MB','7'))); y.transmission_bounces=4; y.transparent_max_bounces=10; y.diffuse_bounces=int(os.environ.get('DB','2')); y.caustics_reflective=False; y.caustics_refractive=False; y.sample_clamp_indirect=6; y.blur_glossy=.4; r.use_motion_blur=True; r.motion_blur_shutter=.38
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=0
if __name__=='__main__':
    A=sys.argv; sc,co,L=setup(); os.makedirs(A[2],exist_ok=True)
    if A[1]=='still': fr=[int(x) for x in A[3].split(',')]; k=4
    else: fr=range(int(A[3]),int(A[4]),int(A[5])); k=6
    cfg(sc,int(A[k]) if len(A)>k else 1080,int(A[k+1]) if len(A)>k+1 else 40)
    # ключи на камеру и группы деталей: Cycles смазывает движение по-настоящему
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'; an=[co]+[o for o in bpy.data.objects if o.name.startswith('G_')]
    for o in bpy.data.objects:
        if o.type in('MESH','CURVE'): o.cycles.use_deform_motion=False
    pe=None
    for f in sorted({g for f in fr for g in (f-1,f,f+1)}):
        pose(max(0,min(TL.TOTAL,f)),co,L)
        pe=co.rotation_euler.to_quaternion().to_euler('XYZ',pe) if pe else co.rotation_euler.copy(); co.rotation_euler=pe      # без скачка на 360°: иначе смазка размазывает целый оборот
        if f>-9:
            for o in an: o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
    T0=__import__('time').time()
    for f in fr:
        p=os.path.abspath(f'{A[2]}/f{f:04d}.png')
        if A[1]!='still' and os.path.exists(p): continue
        pose(f,co,L); sc.frame_set(f); sc.render.motion_blur_shutter=shut(TL.F_(f))/TL.speed(f); sc.render.filepath=p; bpy.ops.render.render(write_still=True); print('FRAME',f,round(__import__('time').time()-T0,1),flush=True); T0=__import__('time').time()
