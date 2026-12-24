"""Стенд ATARIA в магазине. Столешница z=0, пол z=-87, перед = -Y. Размеры в сантиметрах.
python stend.py OUT.png вид(front|close) W SPP. Нужен bpy 5.2.3, scikit-image, scipy, pillow."""
import sys,os,math,random,tempfile
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D); ROOT=os.path.abspath(D+'/../../..'); T=tempfile.mkdtemp()
import bpy; from mathutils import Vector
from PIL import Image,ImageDraw,ImageFont
bpy.ops.wm.read_factory_settings(use_empty=True)
import model,nasadki as N,room
P=model.P; box=room.box; FT=ROOT+'/brand/fonts_hand/Montserrat[wght].ttf'
def font(s,w=600):
    f=ImageFont.truetype(FT,s); f.set_variation_by_axes([w]); return f
def tenge(d,x,y,s,col):   # знака тенге в шрифте может не быть: рисуем
    w=int(s*.62);t=max(3,int(s*.11)); d.rectangle((x,y,x+w,y+t),fill=col); d.rectangle((x,y+int(t*2),x+w,y+int(t*3)),fill=col); d.rectangle((x+w//2-t//2,y+int(t*2),x+w//2+t//2+1,y+int(s*.72)),fill=col)
def card(name,w,h,lines,bg,k=40):
    im=Image.new('RGB',(int(w*k),int(h*k)),bg); d=ImageDraw.Draw(im)
    for x,y,s,t,col,wt,a in lines: d.text((x*k,y*k),t,font=font(int(s*k),wt),fill=col,anchor=a)
    return im,d
def sign(name,im,x,y,z,w,h,rx=90,emit=0,rough=.5,rz=0):
    p=f'{T}/{name}.png'; im.save(p); m,NN,L,b=P(name,(1,1,1),0,rough); t=NN.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(p); t.extension='EXTEND'; L.new(t.outputs[0],b.inputs['Base Color'])
    if emit: L.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    if im.mode=='RGBA': L.new(t.outputs[1],b.inputs['Alpha'])
    bpy.ops.mesh.primitive_plane_add(size=1,location=(x,y,z),rotation=(math.radians(rx),0,math.radians(rz))); o=bpy.context.object; o.scale=(w,h,1); o.data.materials.append(m); return o
# ---- комбайн
model.build()
for o in list(bpy.data.objects):
    if o.name.split('.')[0] in('w','cord'): bpy.data.objects.remove(o)
mx=bpy.data.objects.new('mixer',None); bpy.context.scene.collection.objects.link(mx); bpy.context.view_layer.update()
for o in list(bpy.data.objects):
    if o.parent is None and o is not mx: o.parent=mx
mx.location=(-23.5,9,0); N.mats()
# ---- стенд
W=P('white_l',(.80,.80,.79),0,.42)[0]; G=P('graph',(.035,.037,.04),0,.5)[0]; OK=P('oak',(.50,.34,.20),0,.5)[0]
hd=95; top=117
box('back',-50,50,23.4,25,0,top,W); box('fon',-48.4,48.4,23.1,23.5,0,hd,P('taupe',(.27,.245,.22),0,.6)[0]); box('header',-50,50,-4,23.4,hd,top,G,.15)
box('desk',-50,50,-25,25,-3.2,0,OK,.2); box('shelf',-48.4,48.4,-4,23.4,60.4,62,W,.1)
for x in(-50,48.4): box('side',x,x+1.6,-25,25,-87,-3.2,W,.08)
box('b2',-48.4,48.4,23.4,25,-87,-3.2,W); box('mid',-48.4,48.4,-24,23.4,-45,-43.4,W,.08); box('bot',-48.4,48.4,-24,23.4,-87,-82,W,.08)
for x in(-50,48.4): box('sd',x,x+1.6,-4,23.4,0,hd,W,.08)
led=P('led',(1,1,1))[3]; led.inputs['Emission Color'].default_value=(1,.93,.84,1); led.inputs['Emission Strength'].default_value=7; LM=bpy.data.materials['led']
box('led1',-47,47,-2.6,-1.4,59.9,60.4,LM); box('led2',-47,47,-2.6,-1.4,hd-.5,hd,LM)
lg=Image.open(ROOT+'/brand/logo/ataria_logo_full_white.png').convert('RGBA'); a=lg.getchannel('A').crop((0,int(lg.height*.80),lg.width,lg.height)); a=a.crop(a.getbbox()); wm=Image.new('RGBA',a.size,(255,255,255,255)); wm.putalpha(a)
sign('logo',wm,0,-4.1,top-9,46,46*a.height/a.width,emit=1.3)
im,d=card('s',60,5,[(30,2.5,3.2,'ОДИН ВМЕСТО ШЕСТИ','#fff',500,'mm')],'#000'); al=im.convert('L'); im=Image.new('RGBA',im.size,(255,255,255,255)); im.putalpha(al); sign('slog',im,0,-4.1,top-17,60,5,emit=1.0)
# ---- подписи
def label(n,t,x,y,z,w=30,h=4.4):
    im,d=card('l',w,h,[(4.7,h/2,1.95,t,'#000',700,'lm')],'#fff',50); r=1.5*50; c=(2.4*50,h/2*50); d.ellipse((c[0]-r,c[1]-r,c[0]+r,c[1]+r),fill='#2b2d30'); d.text(c,str(n),font=font(95,700),fill='#fff',anchor='mm'); box('lb',x-w/2,x+w/2,y+.05,y+.35,z-h/2,z+h/2,W); sign('lab'+str(n),im,x,y,z,w,h)
label(1,'Комбайн, чаша 7 л',-25,-25.5,-1.6,32); label(6,'Раскатка и лапшерезка',27,-25.5,-1.6,36)
label(2,'Мясорубка, 3 решётки',-28,-4.6,61.2,35); label(3,'Овощерезка, 3 барабана',22,-4.6,61.2,38)
label(4,'Крюк, лопатка, венчик',27,22.7,33.3,36,4); label(5,'Блендер 1,5 л',12,22.7,20,21,4)
# ---- насадки: каждая на своём месте
sh=62
N.put(N.grinder,-35,7,sh,rz=-50)
box('ris',-19,-4,-2,7,sh,sh+3,OK,.2)
for x,h,n in((-16,.225,4),(-9,.115,7)): e=N.put(N.disc,x,2.5,sh+3,h=h,n=n)
N.put(N.slicer,5,8,sh,rz=14)
for x,k in((18.5,0),(30.8,1),(43,2)): N.put(N.drum,x,5,sh,kind=k)
rail=P('rail',(.55,.55,.56),1,.25)[0]
model.tube('rail',[(10,20.5,57),(46,20.5,57)],.55,rail)
for x in(12,44): model.tube('rl',[(x,20.5,57),(x,23.6,57)],.45,rail)
for f,x,s in((N.hook,14.5,.95),(N.beater,28,.95),(N.whisk,41.5,1)):
    e=N.put(f,x,17.5,56.2,sc=s); e.scale=(s,s,-s); model.tube('hk',[(x,20.5,57.4),(x,17.5,57.4),(x,17.5,55.4)],.3,rail)
N.put(N.jar,35,9,0,rz=-20)
box('step',16,48,-11.5,-2,0,4.5,OK,.2)
N.put(N.roller,32,-6.8,4.5,rz=4); e=N.put(N.roller,31,-18,5.4,rz=4,cut=True); e.rotation_euler[0]=math.pi/2
# ---- ценник
im,d=card('p',16,21,[(8,2.6,1.9,'ATARIA 6 в 1','#222',700,'mm'),(6.9,6.0,2.45,'129 990','#111',800,'mm'),(8,8.6,1.15,'0-0-12  /  0-0-24','#444',500,'mm'),(8,19.4,1.05,'Видео и отзывы','#444',500,'mm')],'#fff',50); tenge(d,int(12.6*50),int(5.1*50),122,'#111')
R=random.Random(4); q=int(7.6*50/21)
def finder(i,j): return any(a<=i<a+7 and b<=j<b+7 for a,b in((0,0),(14,0),(0,14)))
x0,y0=int(8*50-q*10.5),int(10.6*50)
for i in range(21):
    for j in range(21):
        if not finder(i,j) and R.random()<.48: d.rectangle((x0+i*q,y0+j*q,x0+i*q+q,y0+j*q+q),fill='#111')
for a_,b_ in((0,0),(14,0),(0,14)):
    for r,c in((0,'#111'),(1,'#fff'),(2,'#111')): d.rectangle((x0+(a_+r)*q,y0+(b_+r)*q,x0+(a_+7-r)*q,y0+(b_+7-r)*q),fill=c)
o=sign('price',im,6.5,-18,8.3,12.6,16.5,80); box('pf',.2,12.8,-20,-14,0,.5,W,.1)
# ---- коробки
K,NN,L,b=P('kraft',(.42,.27,.15),0,.8)
for z in(-82,-43.4):
    x=0; box('bx',x-37.75,x+37.75,-23,22.5,z,z+36.5,K,.5); box('tape',x-37.76,x+37.76,-23.08,-23,z+16.6,z+20,P('tp',(.36,.23,.13),0,.35)[0])
    im,d=card('bk',52,26,[(26,7,6.4,'ATARIA','#17181a',700,'mm'),(26,13,2.6,'КУХОННЫЙ КОМБАЙН 6 В 1','#17181a',600,'mm'),(26,19.5,2.2,'2000 Вт   ·   чаша 7 л   ·   блендер 1,5 л','#444',500,'mm')],'#fbfbfa',30); sign('st',im,x,-23.2,z+18.25,52,26)
# ---- магазин
def tiles():
    m,NN,L,b=P('tile',(.62,.61,.59),0,.16); g=NN.new('ShaderNodeNewGeometry'); br=NN.new('ShaderNodeTexBrick'); br.offset=0; br.inputs['Scale'].default_value=1; br.inputs['Brick Width'].default_value=60; br.inputs['Row Height'].default_value=60; br.inputs['Mortar Size'].default_value=.25; br.inputs['Color1'].default_value=(.60,.59,.57,1); br.inputs['Color2'].default_value=(.57,.56,.54,1); br.inputs['Mortar'].default_value=(.33,.32,.31,1); L.new(g.outputs['Position'],br.inputs['Vector']); L.new(br.outputs[0],b.inputs['Base Color']); return m
wall=P('wall',(.50,.48,.45),0,.8)[0]
box('floor',-700,700,-700,28,-88,-87,tiles()); box('wall',-700,700,26,28,-87,215,wall); box('ceil',-700,700,-700,28,215,216,P('ceil',(.75,.75,.74),0,.9)[0]); box('wl',-420,-418,-700,28,-87,215,wall); box('wr',420,422,-700,28,-87,215,wall); box('wf',-700,700,-702,-700,-87,215,wall)
box('plinth',-420,420,25.2,26,-87,-79,G)
gs=P('gsh',(.46,.45,.43),0,.5)[0]
cols=[P('c%d'%i,c,0,r)[0] for i,(c,r) in enumerate((((.62,.60,.56),.3),((.12,.16,.17),.3),((.45,.37,.28),.4),((.20,.27,.22),.35),((.72,.70,.66),.25)))]+[rail]
def pot(x,y,z,s,m):
    model.lathe('pot',model.fil([(0,0),(8*s,0),(9*s,1.5*s),(9*s,10*s),(9.3*s,10.3*s),(8*s,11*s),(3*s,12.3*s),(0,12.6*s)],.4),m,(x,y,z),n=48); model.lathe('kn',model.fil([(0,12.4*s),(.8*s,12.4*s),(1.5*s,14*s),(0,14.3*s)],.2),cols[1],(x,y,z),n=24)
    for q in(-1,1): model.tube('h',model.bez([(x+q*8.9*s,y-2.5*s,z+8*s),(x+q*11.5*s,y-2.5*s,z+8.2*s),(x+q*11.5*s,y+2.5*s,z+8.2*s),(x+q*8.9*s,y+2.5*s,z+8*s)],10),.5*s,cols[1])
def bowls(x,y,z,s,m):
    for i in range(4): model.lathe('bw',[(0,0),(4*s,0),(8.5*s,5*s),(8.1*s,5*s),(3.8*s,.5*s),(0,.5*s)],m,(x,y,z+i*1.6*s),n=48)
def jarx(x,y,z,s,m): model.lathe('jx',model.fil([(0,0),(4.5*s,0),(5*s,1),(5*s,17*s),(4*s,19*s),(4*s,22*s),(0,22*s)],.4),m,(x,y,z),n=48)
R=random.Random(7)
for x0 in(-262,-158,62,166):
    box('gb',x0,x0+96,24,25.4,-87,95,gs); 
    for x in(x0,x0+94): box('gp',x,x+2,-14,24,-87,95,gs)
    for z in(-80,-42,-6,30,64): 
        box('gs',x0+2,x0+94,-13,24,z-2,z,gs,.1); x=x0+13; k=R.choice((0,0,1,2)); m=R.choice(cols)
        while x<x0+88:
            s=R.uniform(1.0,1.25)
            (pot if k==0 else bowls if k==1 else jarx)(x,3,z,s,m); x+={0:26,1:23,2:14}[k]
# ---- свет: потолочные панели
sc=bpy.context.scene; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,.98,.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=.25
pn=P('panel',(1,1,1))[3]; pn.inputs['Emission Color'].default_value=(1,.97,.93,1); pn.inputs['Emission Strength'].default_value=9
for x in(-240,-80,80,240):
    for y in(-560,-400,-240,-90): box('pan',x-30,x+30,y-30,y+30,214,214.8,bpy.data.materials['panel'])
def area(loc,at,sx,sy,pw,col=(1,.97,.93)):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=pw; l.color=col; o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; sc.collection.objects.link(o)
area((-60,-190,190),(0,0,20),90,60,190000); area((120,-160,120),(20,0,30),50,90,60000)
out,view,WW,spp=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
c=bpy.data.cameras.new('cam'); co=bpy.data.objects.new('cam',c); sc.collection.objects.link(co); sc.camera=co; c.clip_end=5000; c.sensor_width=36; c.sensor_fit='HORIZONTAL'
V={'front':((105,-375,62),(2,0,14),56,(1200,1500)),'close':((62,-190,72),(4,0,44),40,(1200,1200))}[view]
co.location=V[0]; co.rotation_euler=(Vector(V[1])-co.location).to_track_quat('-Z','Y').to_euler(); c.lens=V[2]; c.dof.use_dof=True; c.dof.focus_distance=(Vector(V[0])-Vector((0,-10,20))).length; c.dof.aperture_fstop=.12
r=sc.render; r.engine='CYCLES'; r.resolution_x=WW; r.resolution_y=WW*V[3][1]//V[3][0]; y=sc.cycles; y.samples=spp; y.use_adaptive_sampling=True; y.adaptive_threshold=.03; y.use_denoising=True; y.denoiser='OPENIMAGEDENOISE'; y.max_bounces=8; y.transparent_max_bounces=16; y.caustics_reflective=False; y.caustics_refractive=False; y.sample_clamp_indirect=6; y.blur_glossy=.4
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=float(os.environ.get('EXP','.2')); r.filepath=os.path.abspath(out); bpy.ops.render.render(write_still=True)
