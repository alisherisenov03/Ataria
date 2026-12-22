"""Вечерняя кухня-студия вокруг комбайна. Столешница острова: z=0, пол: -90, потолок: 185. Комната 680 x 680 см."""
import bpy, bmesh, math, random
from mathutils import Vector
import model
R=340; F=-90; C=185
def box(name,x0,x1,y0,y1,z0,z1,m,bev=0):
    v=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]; f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); o=model.add(name,me,m,False)
    if bev: q=o.modifiers.new('b','BEVEL'); q.width=bev; q.segments=4; q.harden_normals=True; me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def boxes(name,L,m):
    vs=[];fs=[]
    for x0,x1,y0,y1,z0,z1 in L:
        k=len(vs); vs+=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]; fs+=[tuple(k+i for i in q) for q in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); return model.add(name,me,m,False)
def noise_mat(name,a,b,scale,stretch,rough,detail=6,lo=.35,hi=.7,spec=.4):
    m,N,L,p=model.P(name,a,0,rough,Specular_IOR_Level=spec); g=N.new('ShaderNodeNewGeometry'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch; n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail
    L.new(g.outputs['Position'],mp.inputs[0]); L.new(mp.outputs[0],n.inputs[0]); r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=lo; r.inputs[2].default_value=hi; L.new(n.outputs[0],r.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.inputs[6].default_value=(*a,1); x.inputs[7].default_value=(*b,1); L.new(r.outputs[0],x.inputs[0]); L.new(x.outputs[2],p.inputs['Base Color']); return m
def marble():
    m,N,L,p=model.P('marble',(.008,.008,.009),0,.16,Specular_IOR_Level=.5); g=N.new('ShaderNodeNewGeometry'); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=.018; n.inputs['Detail'].default_value=9; n.inputs['Roughness'].default_value=.62; n.inputs['Distortion'].default_value=1.2; L.new(g.outputs['Position'],n.inputs[0])
    s=N.new('ShaderNodeMath'); s.operation='SUBTRACT'; s.inputs[1].default_value=.5; L.new(n.outputs[0],s.inputs[0]); a=N.new('ShaderNodeMath'); a.operation='ABSOLUTE'; L.new(s.outputs[0],a.inputs[0]); r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=.0045; r.inputs[2].default_value=0; L.new(a.outputs[0],r.inputs[0])
    x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.inputs[6].default_value=(.008,.008,.009,1); x.inputs[7].default_value=(.17,.11,.055,1); L.new(r.outputs[0],x.inputs[0]); L.new(x.outputs[2],p.inputs['Base Color']); return m
def glow(name,col,s):
    m=bpy.data.materials.new(name); m.use_nodes=True; N=m.node_tree.nodes; N.clear(); e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=s; o=N.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def city():
    m=bpy.data.materials.new('city'); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; N.clear()
    def M(op,*a):
        q=N.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate(a):
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: L.new(v,q.inputs[i])
        return q.outputs[0]
    g=N.new('ShaderNodeNewGeometry'); s=N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'],s.inputs[0]); x,y,z=s.outputs; tot=None
    for sc,sd,rr,b in ((1/15,0,.30,1.3),(1/24,40,.27,1.0)):
        c=N.new('ShaderNodeCombineXYZ'); L.new(M('MULTIPLY',M('ADD',x,sd),sc),c.inputs[0]); L.new(M('MULTIPLY',z,sc),c.inputs[1]); v=N.new('ShaderNodeTexVoronoi'); v.voronoi_dimensions='2D'; v.inputs['Scale'].default_value=1; L.new(c.outputs[0],v.inputs['Vector']); q=N.new('ShaderNodeSeparateColor'); L.new(v.outputs['Color'],q.inputs[0])
        r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; L.new(v.outputs['Distance'],r.inputs[0]); r.inputs[1].default_value=rr; r.inputs[2].default_value=rr*.55; d=M('MULTIPLY',M('MULTIPLY',r.outputs[0],M('GREATER_THAN',q.outputs[0],.5)),M('MULTIPLY',b,M('ADD',.15,q.outputs[2]))); tot=d if tot is None else M('ADD',tot,d)
    h=N.new('ShaderNodeMapRange'); h.interpolation_type='SMOOTHSTEP'; L.new(z,h.inputs[0]); h.inputs[1].default_value=95; h.inputs[2].default_value=30; tot=M('MULTIPLY',tot,h.outputs[0])
    e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,.62,.28,1); L.new(tot,e.inputs[1]); e2=N.new('ShaderNodeEmission'); e2.inputs[0].default_value=(.10,.16,.34,1); e2.inputs[1].default_value=.07; a=N.new('ShaderNodeAddShader'); L.new(e.outputs[0],a.inputs[0]); L.new(e2.outputs[0],a.inputs[1]); o=N.new('ShaderNodeOutputMaterial'); L.new(a.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def build():
    rnd=random.Random(5); sc=bpy.context.scene
    wood=noise_mat('walnut',(.030,.014,.007),(.085,.042,.020),.12,(1,1,.05),.42); plaster=noise_mat('plaster',(.045,.038,.032),(.075,.064,.054),.02,(1,1,1),.85); oak=noise_mat('oak',(.030,.018,.010),(.060,.036,.020),.07,(1,.06,1),.38)
    cab=model.P('cabinet',(.034,.033,.031),0,.36)[0]; brass=model.P('brass',(.78,.50,.22),1,.22)[0]; black=model.P('frame',(.006,.006,.006),0,.4)[0]; led=glow('led',(1,.60,.26),7); cer=model.P('ceramic',(.42,.36,.29),0,.5)[0]; cer2=model.P('ceramic2',(.05,.045,.04),0,.35)[0]; glass=model.P('smoke',(.20,.12,.06),0,.08,Alpha=.55)[0]; green=model.P('leaf',(.018,.045,.015),0,.5)[0]; books=[model.P('bk%d'%i,c,0,.7)[0] for i,c in enumerate(((.25,.19,.13),(.10,.05,.03),(.32,.28,.22),(.03,.05,.045)))]
    def light(loc,at,sx,sy,pw,col=(1,.62,.30),sp=150):
        l=bpy.data.lights.new('room','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=pw; l.color=col; l.spread=math.radians(sp); o=bpy.data.objects.new('room',l); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_glossy=False; sc.collection.objects.link(o)
    box('floor',-R,R,-R,R,F-2,F,oak); box('ceil',-R,R,-R,R,C,C+2,plaster)
    light((0,0,C-3),(0,0,0),520,520,90000,(1,.74,.50),175)
    # остров
    box('top',-84,84,-64,52,-4,0,marble(),.5); box('island',-78,78,-58,46,F,-4,wood)
    # --- стена +Y (финал): рейка и ниша с полками
    box('wY',-R,R,R,R+4,F,C,plaster); boxes('slatsY',[(x,x+3.6,R-3.5,R,F,C) for x in range(-R,R,6) if not -160<x<74],wood)
    box('nicheback',-160,74,R-1,R,F,C,plaster); boxes('niche_fr',[(-164,-158,R-38,R,F,C),(72,78,R-38,R,F,C),(-164,78,R-38,R,150,C),(-160,74,R-38,R,F,-8)],cab)
    box('ntop',-160,74,R-39,R,-8,-5,marble())
    for z in (45,98): box('shelf',-160,74,R-30,R-1,z,z+3,wood); box('ledS',-158,72,R-4,R-2.6,z-1.4,z-.2,led); light((-43,R-5,z-2),(-43,R-12,z-60),228,3,26000)
    box('ledS',-158,72,R-4,R-2.6,148,149.4,led); light((-43,R-5,147),(-43,R-12,60),228,3,26000)
    def vase(x,y,z,s,m,k):
        P={0:[(0,0),(5,0),(8,6),(8.5,13),(5,20),(2.6,24),(3.2,27)],1:[(0,0),(4,0),(5,3),(5,22),(4.6,23)],2:[(0,0),(4,0),(9,5),(11,9),(10.6,9)],3:[(0,0),(6,0),(9,7),(7,15),(3,18),(3,24),(4,25)]}[k]; model.lathe('vase',[(r*s,h*s) for r,h in model.fil(P,1.5)],m,(x,y,z),n=48)
    for x,z,s,m,k in ((-140,48,1.1,cer,0),(-112,48,1.0,cer2,2),(-60,48,1.2,glass,1),(-48,48,1.0,glass,1),(-20,48,1.15,cer,3),(20,48,1.1,cer2,0),(48,48,1.1,cer,2),(-150,101,1.0,cer2,3),(-88,101,1.2,cer,2),(-30,101,1.05,cer2,1),(-16,101,.85,cer,1),(56,101,1.1,cer,0),(-128,-5,1.3,cer2,0),(-70,-5,1.2,cer,2),(-6,-5,1.1,glass,3),(42,-5,1.2,cer,1)): vase(x,R-17,z,s,m,k)
    x=-125
    for i in range(7): w=rnd.uniform(2.2,4); box('book',x,x+w,R-26,R-8,101,101+rnd.uniform(17,24),books[i%4]); x+=w+.2
    x=14
    for i in range(8): w=rnd.uniform(2.2,4); box('book',x,x+w,R-26,R-8,101,101+rnd.uniform(16,23),books[(i+1)%4]); x+=w+.2
    # --- стена +X: высокие тёмные фасады, латунные ручки, вертикальная подсветка
    box('wX',R,R+4,-R,R,F,C,plaster)
    woodL=noise_mat('walnut2',(.055,.026,.012),(.150,.075,.036),.12,(1,1,.05),.40)
    ys=list(range(-R,R,68)); NY=(-68,136)   # ниша во всю ширину трёх фасадов
    for y in ys:
        if NY[0]<=y<NY[1]: box('doorlow',R-60,R,y+.5,y+67.5,F+8,-9,woodL,.4); box('doorup',R-60,R,y+.5,y+67.5,102,C-14,woodL,.4); box('pull',R-62.2,R-60.4,y+20,y+48,-15,-13.6,brass,.3)
        else: box('door',R-60,R,y+.5,y+67.5,F+8,C-14,woodL,.4); box('pull',R-62.5,R-60.5,y+62,y+63.4,-20,60,brass,.3)
    box('ntopX',R-62,R,*NY,-9,-5,marble()); box('nbackX',R-6,R,*NY,-5,102,noise_mat('stoneX',(.10,.075,.055),(.19,.15,.11),.03,(1,1,1),.5)); box('shelfX',R-34,R-6,*NY,46,48.5,wood)
    box('ledX',R-8,R-6.5,NY[0]+2,NY[1]-2,44.6,45.8,led); box('ledX',R-8,R-6.5,NY[0]+2,NY[1]-2,100.4,101.6,led)
    light((R-12,34,43),(R-14,34,-5),3,198,24000); light((R-12,34,99),(R-14,34,48),3,198,24000)
    for y,z,q,m,k in ((-46,-5,1.15,glass,3),(-22,-5,1.2,cer,1),(6,-5,1.3,cer2,0),(48,-5,1.2,cer,2),(82,-5,1.2,glass,3),(112,-5,1.3,cer,0),(-40,48.5,1.1,cer,2),(4,48.5,1.2,cer2,3),(40,48.5,1.1,cer,0),(74,48.5,1.0,glass,1),(88,48.5,1.0,glass,1),(114,48.5,1.1,cer2,2)): vase(R-24,y,z,q,m,k)
    for y in (-70,137): box('ledV',R-61,R-59.6,y-.6,y+.6,F+8,C-14,led)
    light((R-80,0,C-6),(R-58,0,0),3,600,130000)
    # --- стена -Y: окно на ночной город и шторы
    boxes('wmy',[(-R,-190,-R-4,-R,F,C),(190,R,-R-4,-R,F,C),(-190,190,-R-4,-R,150,C)],plaster); boxes('mull',[(x-1.6,x+1.6,-R-3,-R+2,F,150) for x in (-190,-63,63,190)]+[(-190,190,-R-3,-R+2,148,151)],black)
    me=bpy.data.meshes.new('city'); me.from_pydata([(-700,-560,-260),(700,-560,-260),(700,-560,300),(-700,-560,300)],[],[(0,1,2,3)]); model.add('city',me,city(),False)
    cur=model.P('curtain',(.11,.085,.06),0,.85)[0]
    for a,b in ((-245,-150),(150,245)):
        n=160; vs=[];fs=[]
        for i in range(n+1):
            x=a+(b-a)*i/n; y=-R+12+4*math.sin(i*.62)+1.2*math.sin(i*.23); vs+=[(x,y,F),(x,y,C-6)]
        for i in range(n): fs.append((2*i,2*i+2,2*i+3,2*i+1))
        me=bpy.data.meshes.new('cur'); me.from_pydata(vs,[],fs); model.add('cur',me,cur)
    light((0,-R+26,C-5),(0,-R+8,20),480,4,50000)
    # --- стена -X: рейка с нижней и верхней подсветкой
    box('wmx',-R-4,-R,-R,R,F,C,plaster); boxes('slatsX',[(-R,-R+3.5,y,y+3.6,F,C) for y in range(-R,R,6)],wood); light((-R+14,0,C-5),(-R+3,0,20),4,600,75000)
    # подвесные лампы над островом
    for x in (-58,54):
        model.lathe('lamp',model.fil([(1.2,98),(4.5,97),(5.2,94),(5.2,76),(4.9,76),(4.9,94)],.5),brass,(x,0,0),n=64); model.tube('wire',[(x,0,98),(x,0,C)],.25,black); bpy.ops.mesh.primitive_uv_sphere_add(radius=3.4,location=(x,0,80),segments=32,ring_count=16); o=bpy.context.object; o.data.materials.append(glow('bulb%d'%x,(1,.68,.36),9)); bpy.ops.object.shade_smooth()
    # растение у окна
    model.lathe('pot',model.fil([(0,F),(17,F),(21,F+38),(19,F+38),(18,F+34),(0,F+34)],1),cer2,(120,-R+50,0),n=48); vs=[];fs=[]
    for i in range(70):
        a=rnd.uniform(0,6.28); L_=rnd.uniform(60,120); lean=rnd.uniform(.15,.6); w=rnd.uniform(2.5,4.5); k=len(vs)
        for j in range(9):
            t=j/8; r=L_*lean*t**1.5; zz=F+34+L_*(t-.25*t*t*lean*1.5); hw=w*math.sin(math.pi*min(1,t*.92+.08)); cx,cy=120+r*math.cos(a),-R+50+r*math.sin(a); vs+=[(cx-hw*math.sin(a),cy+hw*math.cos(a),zz),(cx+hw*math.sin(a),cy-hw*math.cos(a),zz)]
        for j in range(8): fs.append((k+2*j,k+2*j+1,k+2*j+3,k+2*j+2))
    me=bpy.data.meshes.new('plant'); me.from_pydata(vs,[],fs); model.add('plant',me,green)
