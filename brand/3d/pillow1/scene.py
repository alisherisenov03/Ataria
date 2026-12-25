# Floating-pillow commercial. The PILLOW only rises and tilts upright; the CAMERA orbits it.  usage: scene.py f0 f1 step outdir [scale] [samples]
import sys,os,math; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from pillow_lib import *
from mathutils import Euler,Quaternion,Matrix
F0,F1,ST=map(int,sys.argv[1:4]); OUT=sys.argv[4]; SC=float(sys.argv[5]) if len(sys.argv)>5 else .5; SP=int(sys.argv[6]) if len(sys.argv)>6 else 20
FPS=24; TOTAL=int(21*FPS)
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; r=s.render
r.engine='CYCLES'; s.cycles.samples=SP; s.cycles.use_denoising=True; s.cycles.max_bounces=3; s.cycles.diffuse_bounces=2; s.cycles.glossy_bounces=2; s.cycles.transmission_bounces=0; s.cycles.sample_clamp_indirect=4; s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=.06; s.cycles.denoising_quality='FAST'; s.cycles.denoising_prefilter='FAST'; s.cycles.caustics_reflective=False; s.cycles.caustics_refractive=False; s.cycles.use_light_tree=True; r.use_persistent_data=True
s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - High Contrast'; s.view_settings.exposure=.2
r.resolution_x,r.resolution_y=int(1080*SC),int(1920*SC); r.use_motion_blur=False
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=srgb('#e8d6c2'); b.inputs[1].default_value=.10
def box(n,loc,dim,m,bev=0,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot); o=bpy.context.object; o.scale=dim; bpy.ops.object.transform_apply(location=False,rotation=False)
    if bev:
        q=o.modifiers.new('b','BEVEL'); q.width=bev; q.segments=5; bpy.ops.object.shade_smooth()
    o.data.materials.append(m); return o
wall=simple('wall','#8a7767',.9); ceil=simple('ceil','#a99a8b',.9); floor=simple('floor','#5e4a3b',.45); linen=simple('linen','#c9b9a6',.85); boucle=simple('boucle','#a8978a',.95); wood=simple('wood','#5a4030',.5); curt=simple('curt','#b3a28f',.9)
# room 620 x 620 x 290 cm around the origin (pillow at z=0, floor at -125)
box('floor',(0,0,-127),(640,640,4),floor); box('ceil',(0,0,167),(640,640,4),ceil)
for l,d in (((0,312,20),(640,4,290)),((0,-312,20),(640,4,290)),((312,0,20),(4,640,290)),((-312,0,20),(4,640,290))): box('w',l,d,wall)
def curtain(x0,x1,y,axis='x'):
    n=500; import numpy as np; u=np.linspace(x0,x1,n); d=6*np.sin(u*.42)+2.5*np.sin(u*.97+1); v=[]
    for z in (-124,164): v+=[(a,y+c,z) if axis=='x' else (y+c,a,z) for a,c in zip(u,d)]
    me=bpy.data.meshes.new('c'); me.from_pydata(v,[],[(i,i+1,n+i+1,n+i) for i in range(n-1)]); me.materials.append(curt); o=bpy.data.objects.new('c',me); bpy.context.collection.objects.link(o)
curtain(-110,300,301); curtain(-40,290,290,'y')
BT=-63.0                                          # duvet top; the pillow rests here at the start
def bed():
    box('base',(0,30,-111),(176,214,24),boucle,5); box('mat',(0,30,-86),(168,206,28),linen,9); box('head',(0,142,-76),(196,12,92),boucle,6)
    for dx in (-43,43): box('pl',(dx,116,-54),(66,40,15),linen,7,(-.25,0,0))
    n=220; X=np.linspace(-98,98,n); Y=np.linspace(-84,92,n); x,y=np.meshgrid(X,Y,indexing='ij'); rng=np.random.RandomState(4)
    fold=sum(a*np.sin(k*(x*math.cos(p)+y*math.sin(p))+q+1.4*np.sin(.03*x*math.sin(p*2)+.04*y)) for a,k,p,q in [(rng.uniform(.3,.75),rng.uniform(.05,.17),rng.uniform(0,3.1),rng.uniform(0,6)) for _ in range(9)])
    flat=1-np.exp(-((x/42)**4+((y+0)/30)**4))        # smoother right under the pillow
    d=np.maximum(np.abs(x)-84,0)+np.maximum(-74-y,0); drop=np.minimum(d*2.6,34)*(1+.05*np.sin(.22*(x+y)))
    z=BT-1.2+fold*(.25+.75*flat)-drop; z=np.minimum(z,BT+1.5); xx=np.sign(x)*np.minimum(np.abs(x),86+.22*np.maximum(np.abs(x)-86,0)); yy=np.maximum(y,-76-.2*np.maximum(-76-y,0))
    g=lambda i,j:i*n+j; me=bpy.data.meshes.new('duvet'); me.from_pydata(np.c_[xx.ravel(),yy.ravel(),z.ravel()].tolist(),[],[(g(i,j),g(i+1,j),g(i+1,j+1),g(i,j+1)) for i in range(n-1) for j in range(n-1)]); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(linen); o=bpy.data.objects.new('duvet',me); bpy.context.collection.objects.link(o)
import numpy as np
bed(); box('dresser',(286,-60,-92),(44,150,66),wood,2)
def lamp(x,y):
    box('t',(x,y,-98),(46,42,54),wood,2); bpy.ops.mesh.primitive_uv_sphere_add(radius=13,location=(x,y,-56),segments=48,ring_count=24); bpy.ops.object.shade_smooth(); m=bpy.data.materials.new('gl'); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Emission Color'].default_value=srgb('#ffd9a8'); p.inputs['Emission Strength'].default_value=9; bpy.context.object.data.materials.append(m)
    l=bpy.data.lights.new('p','POINT'); l.energy=60000; l.color=(1,.74,.5); l.shadow_soft_size=14; o=bpy.data.objects.new('p',l); o.location=(x,y,-38); bpy.context.collection.objects.link(o)
lamp(-165,280); lamp(282,95); lamp(150,-270)
for i in range(26): box('slat',(-150+i*9,-307,20),(5,5,288),wood,.8)                      # slatted panel + framed prints on the bare wall
for k in (0,1): box('fr',(130+k*75,-308,40),(58,3,80),wood,1); box('art',(130+k*75,-305.5,40),(48,1,70),linen)
a=area((0,0,162),420,390000,'#fffaf4',(0,0,-100)); a.visible_camera=False; a.visible_glossy=False
spot=bpy.data.materials.new('sp'); spot.use_nodes=True; p=spot.node_tree.nodes['Principled BSDF']; p.inputs['Emission Color'].default_value=srgb('#fff0dc'); p.inputs['Emission Strength'].default_value=16
for x in (-200,-70,70,200):
    for y in (-200,-60,90,220): bpy.ops.mesh.primitive_cylinder_add(radius=5,depth=1,location=(x,y,164.4)); bpy.context.object.data.materials.append(spot)
for l,t in (((95,284,160),(95,300,-120)),((284,120,160),(300,120,-120))): a=area(l,30,60000,'#ffd9a8',t); a.data.shape='RECTANGLE'; a.data.size=300 if l[0]<200 else 20; a.data.size_y=20 if l[0]<200 else 300
# key lights ride with the camera so the product is always modelled the same way
import numpy as np
basic,silk=pillow('basic'),pillow('silk'); rig=bpy.data.objects.new('rig',None); bpy.context.collection.objects.link(rig)
cam=camera((0,-200,0),(0,0,0),50); cam.data.dof.use_dof=True; cam.data.dof.aperture_fstop=.013
for loc,sz,e,c in (((-120,-70,120),40,235000,'#fff8f0'),((150,-60,0),70,6000,'#e9ecff'),((105,110,70),38,190000,'#ffeeda')): a=area(loc,sz,e,c); a.parent=rig; a.visible_camera=False
a=area((-25,-20,158),30,170000,'#fff1e0',(0,0,-60)); a.visible_camera=False
from build_hands_scene import make_hands
hands=make_hands()
E3=lambda u:(lambda t:t*t*t*(t*(6*t-15)+10))(min(max(u,0),1))
def key(t,K):                                   # smooth keyframes [(time,value)]
    for (a,va),(b,vb) in zip(K,K[1:]):
        if t<=b: return va+(vb-va)*E3((t-a)/(b-a)) if t>a else va
    return K[-1][1]
ORB=[(0,16),(1.7,10),(4.7,-46),(8.5,-24),(9.2,-40),(9.9,-42),(12.9,-118),(14.5,-136),(15.9,-248),(17.2,-262),(18.7,-406),(21,-424)]   # camera azimuth, deg (grey face -90, white zip side -270)
TILT=[(0,0),(1.7,0),(4.7,90)]; ELEV=[(0,24),(1.7,20),(4.7,2),(21,1)]; RISE=[(0,-57.2),(.35,-57.2),(1.7,-32),(4.7,0)]
DIST=[(0,222),(1.7,212),(4.7,148),(8.5,142),(9.1,60),(10.9,66),(12.9,168),(14.5,164),(15.9,172),(17.2,168),(18.7,160),(21,150)]
SHX=[(0,0),(3.5,0),(4.9,12.5),(8.4,12.5),(9.1,6),(10.9,5),(11.9,5),(13.1,10.5),(14.5,10.5),(15.7,0),(21,0)]     # frame shift for text
AIMZ=[(0,-2),(1.7,-2),(4.5,0),(8.5,0),(9.1,14),(10.9,14),(12.7,0),(14.5,0),(15.9,5),(21,5)]
def setup(f):
    t=f/FPS; az=math.radians(key(t,ORB)-90); el=math.radians(key(t,ELEV)); d=key(t,DIST); z=key(t,RISE)+1.2*math.sin(t*1.5)*min(max((t-1.6)/1.5,0),1)
    # upright: long side vertical. first roll about the depth axis, then settle
    k=key(t,TILT); q=Quaternion((0,1,0),math.radians(-k)); q=Quaternion((0,0,1),math.radians(2.0*math.sin(t*.9)*min(t/3,1)))@q
    for o in (basic,silk): o.rotation_mode='QUATERNION'; o.rotation_quaternion=q; o.location=(0,0,z)
    on=key(t,ORB)<=-359
    for o,v in ((basic,not on),(silk,on)):
        for x in [o]+list(o.children): x.hide_render=not v
    tgt=Vector((0,0,z+key(t,AIMZ))); pos=tgt+Vector((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)))*d
    right=Vector((-math.sin(az),math.cos(az),0)); sh=right*key(t,SHX); cam.location=pos+sh; cam.rotation_euler=(tgt-pos).to_track_quat('-Z','Y').to_euler()
    cam.data.dof.aperture_fstop=.013+.03*min(max((120-d)/60,0),1); cam.data.dof.focus_distance=max(d-9,20); rig.rotation_euler=(0,0,az+math.pi/2); rig.location=(0,0,z); hands(t,key,z)
os.makedirs(OUT,exist_ok=True); r.image_settings.file_format='JPEG'; r.image_settings.quality=95
for f in range(F0,min(F1,TOTAL),ST):
    p=f'{OUT}/{f:04d}.jpg'
    if os.path.exists(p): continue
    setup(f); r.filepath=p; bpy.ops.render.render(write_still=True)
