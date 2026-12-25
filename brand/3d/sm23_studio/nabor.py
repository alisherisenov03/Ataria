"""Настольный набор ATARIA на обычном столе магазина. COL=green|milk|terra. Стол z=0, пол z=-75, перед = -Y. Размеры в сантиметрах.
python nabor.py OUT.png вид(front|close) W SPP. Нужен bpy 5.2.3, scikit-image, scipy, pillow."""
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
mx.location=(0,3.5,4)
CC={'green':((.010,.105,.078),(.018,.15,.11)),'milk':((.74,.69,.61),(.80,.76,.69)),'terra':((.40,.085,.030),(.50,.13,.05))}[os.environ.get('COL','green')]
SH=P('shell',CC[0],0,.16,Coat_Weight=.6,Coat_Roughness=.05)[0]; FACE=P('face',CC[1],0,.38)[0]; W=P('wgl',(.86,.86,.85),0,.12,Coat_Weight=.5,Coat_Roughness=.04)[0]; G=P('graph',(.035,.037,.04),0,.4)[0]; OK=P('oak',(.50,.34,.20),0,.5)[0]
def lum(n,c,s): b=P(n,(1,1,1))[3]; b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=s; return bpy.data.materials[n]
EDGE=lum('edge',(1,.84,.62),5); HALO=lum('halo',(1,.90,.76),1.9)
def extr(name,pts,m,ax,a0,a1,bev=0):
    """контур -> тело: ax='z' план XY, ax='y' фасад XZ"""
    f=(lambda p,h:(p[0],p[1],h)) if ax=='z' else (lambda p,h:(p[0],h,p[1])); n=len(pts); v=[f(p,a0) for p in pts]+[f(p,a1) for p in pts]; fs=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    import bmesh; me=bpy.data.meshes.new(name); me.from_pydata(v,[],fs); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); o=model.add(name,me,m,True); me.set_sharp_from_angle(angle=math.radians(35))
    if bev: q=o.modifiers.new('b','BEVEL'); q.width=bev; q.segments=4; q.limit_method='ANGLE'; q.angle_limit=math.radians(40)
    return o
HW=60
def plan(hw,y0,y1,r,n=24):   # перед скруглён, зад прямой
    p=[(hw,y1),(-hw,y1)]; p+=[(-hw+r-r*math.cos(q),y0+r-r*math.sin(q)) for q in [math.pi/2*i/n for i in range(n+1)]]; p+=[(hw-r+r*math.sin(q),y0+r-r*math.cos(q)) for q in [math.pi/2*i/n for i in range(n+1)]]; return p
def rib(hw,y0,y1,r,step=3.2,d=1.0):   # рифлёный фасад: полукруглые рёбра по контуру
    base=plan(hw,y0,y1,r,60)[1:]+[(hw,y1)]; L_=[0]
    for i in range(1,len(base)): L_.append(L_[-1]+math.dist(base[i],base[i-1]))
    n=int(L_[-1]/step); out=[]; j=1
    for k in range(n*10+1):
        s=min(L_[-1]-1e-6,k/10*step*L_[-1]/(n*step)); 
        while L_[j]<s: j+=1
        t_=(s-L_[j-1])/(L_[j]-L_[j-1]); A,B_=base[j-1],base[j]; x=A[0]+(B_[0]-A[0])*t_; y=A[1]+(B_[1]-A[1])*t_; l=math.dist(A,B_); nx,ny=(B_[1]-A[1])/l,-(B_[0]-A[0])/l; h=d*abs(math.sin(math.pi*k/10)); out.append((x-nx*-h,y-ny*-h))
    return out
TB=P('table',(.80,.79,.77),0,.35)[0]; LG=P('leg',(.10,.10,.105),0,.45)[0]
box('ttop',-60,60,-35,25,-3,0,TB,.3)
for x in(-58,54):
    for y_ in(-33,19): box('leg',x,x+4,y_,y_+4,-75,-3,LG,.2)
box('rl',-54,54,20,22,-9,-3,LG)
R0=50; ZC=35; arc=lambda r:[(-r,0)]+[(-r*math.cos(math.pi*i/96),ZC+r*math.sin(math.pi*i/96)) for i in range(97)]+[(r,0)]
extr('arch',arc(R0),FACE,'y',17,18)
a_=arc(R0-1.2); model.tube('neon',[(x,16.7,z) for x,z in a_],.45,EDGE,res=6)
bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=23,depth=.1,location=(0,16.9,27),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(W)
extr('pod',plan(24,-13,15,12),W,'z',0,4,.3)
RZ=10
for x0,x1 in((-57,-26),(26,57)): extr('ris',[(x+(x0+x1)/2,y) for x,y in plan((x1-x0)/2,-4,17,4)],W,'z',0,RZ,.3)
AC,NN,L,b=P('acr',(.96,.98,.98),0,.04,IOR=1.45,Transmission_Weight=1.0); 
def acr(name,x0,x1,y0,y1,z0,z1): return box(name,x0,x1,y0,y1,z0,z1,AC,.15)
lg=Image.open(ROOT+'/brand/logo/ataria_logo_full_white.png').convert('RGBA'); a=lg.getchannel('A'); a=a.crop((0,int(lg.height*.80),lg.width,lg.height)); a=a.crop(a.getbbox()); 
dark=os.environ.get('COL')=='milk'; wm=Image.new('RGBA',a.size,(30,32,34,255) if dark else (255,255,255,255)); wm.putalpha(a); E_=0 if dark else 2.2
sign('logo',wm,0,16.85,75,32,32*a.height/a.width,emit=E_)
def txt(name,t,x,y,z,s,w,wt=600,a='mm',col=None,emit=None,rx=90):
    k=60; f=font(int(s*k),wt); H=s*1.7; im=Image.new('L',(int(w*k),int(H*k)),0); d=ImageDraw.Draw(im); d.text((im.width//2 if a=='mm' else 6,im.height//2),t,font=f,fill=255,anchor=a); c=col or ((30,32,34) if dark else (255,255,255)); o=Image.new('RGBA',im.size,(*c,255)); o.putalpha(im); return sign(name,o,x,y,z,w,H,rx,emit=E_*.5 if emit is None else emit)
txt('slog','ОДИН ВМЕСТО ШЕСТИ',0,16.85,67.6,2.5,40)
# ---- насадки
N.put(N.grinder,-45,5,RZ,rz=-15)
for x,h,n in((-36,.225,4),(-30,.115,7)): N.put(N.disc,x,0,RZ,h=h,n=n)
N.put(N.slicer,31.5,5,RZ,rz=14); N.put(N.jar,47,5,RZ,rz=-25)
for x,y_,k in((30.5,-24,0),(42.5,-24,1),(54,-24,2)): N.put(N.drum,x,y_,0,kind=k)
rail=P('rail',(.70,.70,.71),1,.18)[0]
for f,x,z,s in((N.hook,-39,57,.72),(N.beater,-28,61,.70),(N.whisk,31,60,.85)):
    e=N.put(f,x,11.5,z-1,sc=s); e.scale=(s,s,-s); model.tube('hk',[(x,16.8,z+.4),(x,11.5,z+.4),(x,11.5,z-1.6)],.3,rail)
N.put(N.roller,-39,-10,0,rz=4,sc=.92); e=N.put(N.roller,-43,-25,4.97,rz=4,cut=True,sc=.92); e.rotation_euler[0]=math.pi/2
ink=(40,42,44)
for t_,x,y,z,s,w in(('МЯСОРУБКА',-41.5,-4.1,8.3,1.7,24),('ОВОЩЕРЕЗКА И БЛЕНДЕР',41.5,-4.1,8.3,1.5,30),('РАСКАТКА И ЛАПШЕРЕЗКА',-41,-35.1,-1.5,1.5,30),('3 БАРАБАНА ОВОЩЕРЕЗКИ',42.5,-35.1,-1.5,1.5,30)): txt('u'+t_[:3],t_,x,y,z,s,w,700,col=ink,emit=0)
# ---- коробка под столом: картон, как сейчас
KR=P('kraft',(.42,.28,.16),0,.75)[0]; box('bx',-38,37.5,-26,19.5,-75,-38.5,KR,.4); k_=Image.new('RGBA',a.size,(35,30,26,255)); k_.putalpha(a); sign('blogo',k_,0,-26.1,-54,40,40*a.height/a.width); txt('bs','КУХОННЫЙ КОМБАЙН 6 В 1',0,-26.1,-62,2.2,44,600,col=(35,30,26),emit=0)
# ---- ценник в акриле
im,d=card('p',13,17,[(6.5,2.0,1.3,'ATARIA 6 в 1','#222',700,'mm'),(5.6,5.0,2.2,'129 990','#111',800,'mm'),(6.5,7.2,1.05,'0-0-12 / 0-0-24','#444',600,'mm'),(6.5,15.9,.85,'Видео и отзывы','#444',600,'mm')],'#fff',60); tenge(d,int(10.6*60),int(4.25*60),125,'#111')
R=random.Random(4); q=16; x0,y0=int(6.5*60-q*10.5),int(8.7*60)
def finder(i,j): return any(a<=i<a+7 and b<=j<b+7 for a,b in((0,0),(14,0),(0,14)))
for i in range(21):
    for j in range(21):
        if not finder(i,j) and R.random()<.48: d.rectangle((x0+i*q,y0+j*q,x0+i*q+q,y0+j*q+q),fill='#111')
for a_,b_ in((0,0),(14,0),(0,14)):
    for r,c in((0,'#111'),(1,'#fff'),(2,'#111')): d.rectangle((x0+(a_+r)*q,y0+(b_+r)*q,x0+(a_+7-r)*q,y0+(b_+7-r)*q),fill=c)
sign('price',im,14,-26,7.2,10.5,13.7,80); box('pf',8.7,19.3,-27.5,-22,0,.4,W,.1)
# ---- магазин
def tiles():
    m,NN,L,b=P('tile',(.62,.61,.59),0,.16); g=NN.new('ShaderNodeNewGeometry'); br=NN.new('ShaderNodeTexBrick'); br.offset=0; br.inputs['Scale'].default_value=1; br.inputs['Brick Width'].default_value=60; br.inputs['Row Height'].default_value=60; br.inputs['Mortar Size'].default_value=.25; br.inputs['Color1'].default_value=(.40,.375,.34,1); br.inputs['Color2'].default_value=(.38,.355,.32,1); br.inputs['Mortar'].default_value=(.24,.225,.20,1); L.new(g.outputs['Position'],br.inputs['Vector']); L.new(br.outputs[0],b.inputs['Base Color']); return m
wall=P('wall',(.33,.30,.265),0,.8)[0]
box('floor',-700,700,-700,28,-76,-75,tiles()); box('wall',-700,700,26,28,-75,215,wall); box('ceil',-700,700,-700,28,215,216,P('ceil',(.75,.75,.74),0,.9)[0]); box('wl',-420,-418,-700,28,-75,215,wall); box('wr',420,422,-700,28,-75,215,wall); box('wf',-700,700,-702,-700,-75,215,wall)
box('plinth',-420,420,25.2,26,-75,-67,G)
gs=P('gsh',(.24,.21,.18),0,.5)[0]
cols=[P('c%d'%i,c,0,r)[0] for i,(c,r) in enumerate((((.62,.60,.56),.3),((.12,.16,.17),.3),((.45,.37,.28),.4),((.20,.27,.22),.35),((.72,.70,.66),.25)))]+[rail]
def pot(x,y,z,s,m):
    model.lathe('pot',model.fil([(0,0),(8*s,0),(9*s,1.5*s),(9*s,10*s),(9.3*s,10.3*s),(8*s,11*s),(3*s,12.3*s),(0,12.6*s)],.4),m,(x,y,z),n=48); model.lathe('kn',model.fil([(0,12.4*s),(.8*s,12.4*s),(1.5*s,14*s),(0,14.3*s)],.2),cols[1],(x,y,z),n=24)
    for q in(-1,1): model.tube('h',model.bez([(x+q*8.9*s,y-2.5*s,z+8*s),(x+q*11.5*s,y-2.5*s,z+8.2*s),(x+q*11.5*s,y+2.5*s,z+8.2*s),(x+q*8.9*s,y+2.5*s,z+8*s)],10),.5*s,cols[1])
def bowls(x,y,z,s,m):
    for i in range(4): model.lathe('bw',[(0,0),(4*s,0),(8.5*s,5*s),(8.1*s,5*s),(3.8*s,.5*s),(0,.5*s)],m,(x,y,z+i*1.6*s),n=48)
def jarx(x,y,z,s,m): model.lathe('jx',model.fil([(0,0),(4.5*s,0),(5*s,1),(5*s,17*s),(4*s,19*s),(4*s,22*s),(0,22*s)],.4),m,(x,y,z),n=48)
R=random.Random(7)
for x0 in(-300,-192,96,204):
    box('gb',x0,x0+96,24,25.4,-75,95,gs); 
    for x in(x0,x0+94): box('gp',x,x+2,-14,24,-75,95,gs)
    for z in(-68,-32,2,36,68): 
        box('gs',x0+2,x0+94,-13,24,z-2,z,gs,.1); x=x0+13; k=R.choice((0,0,1,2)); m=R.choice(cols)
        while x<x0+88:
            s=R.uniform(1.0,1.25)
            (pot if k==0 else bowls if k==1 else jarx)(x,3,z,s,m); x+={0:26,1:23,2:14}[k]
# ---- свет: потолочные панели
sc=bpy.context.scene; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,.98,.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=.16
pn=P('panel',(1,1,1))[3]; pn.inputs['Emission Color'].default_value=(1,.97,.93,1); pn.inputs['Emission Strength'].default_value=9
for x in(-240,-80,80,240):
    for y in(-560,-400,-240,-90): box('pan',x-30,x+30,y-30,y+30,214,214.8,bpy.data.materials['panel'])
def area(loc,at,sx,sy,pw,col=(1,.97,.93)):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=pw; l.color=col; o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; sc.collection.objects.link(o)
area((-70,-190,190),(0,0,20),90,60,150000); area((130,-150,110),(20,0,30),40,110,60000)
out,view,WW,spp=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
c=bpy.data.cameras.new('cam'); co=bpy.data.objects.new('cam',c); sc.collection.objects.link(co); sc.camera=co; c.clip_end=5000; c.sensor_width=36; c.sensor_fit='HORIZONTAL'
V={'front':((70,-330,45),(0,0,5),66,(1200,1500)),'close':((42,-205,52),(0,0,37),53,(1200,1200))}[view]
co.location=V[0]; co.rotation_euler=(Vector(V[1])-co.location).to_track_quat('-Z','Y').to_euler(); c.lens=V[2]; c.dof.use_dof=True; c.dof.focus_distance=(Vector(V[0])-Vector((0,-10,20))).length; c.dof.aperture_fstop=.12
r=sc.render; r.engine='CYCLES'; r.resolution_x=WW; r.resolution_y=WW*V[3][1]//V[3][0]; y=sc.cycles; y.samples=spp; y.use_adaptive_sampling=True; y.adaptive_threshold=.03; y.use_denoising=True; y.denoiser='OPENIMAGEDENOISE'; y.max_bounces=8; y.transparent_max_bounces=16; y.caustics_reflective=False; y.caustics_refractive=False; y.sample_clamp_indirect=6; y.blur_glossy=.4
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=float(os.environ.get('EXP','.1')); r.filepath=os.path.abspath(out); bpy.ops.render.render(write_still=True)
