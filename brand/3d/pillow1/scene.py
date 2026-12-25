# Floating-pillow commercial. The PILLOW only rises and tilts upright; the CAMERA orbits it.  usage: scene.py f0 f1 step outdir [scale] [samples]
import sys,os,math; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from pillow_lib import *
from mathutils import Euler,Quaternion,Matrix
F0,F1,ST=map(int,sys.argv[1:4]); FAST=((0,3.4),(7,8),(9.8,14.4),(15.7,17.4)); OUT=sys.argv[4]; SC=float(sys.argv[5]) if len(sys.argv)>5 else .5; SP=int(sys.argv[6]) if len(sys.argv)>6 else 20
FPS=24; TOTAL=int(19.5*FPS)
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; r=s.render
r.engine='CYCLES'; s.cycles.samples=SP; s.cycles.use_denoising=True; s.cycles.max_bounces=1; s.cycles.use_fast_gi=True; s.cycles.fast_gi_method='REPLACE'; s.cycles.ao_bounces_render=1; s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=.06; s.cycles.denoising_quality='FAST'; s.cycles.denoising_prefilter='FAST'; s.cycles.caustics_reflective=False; s.cycles.caustics_refractive=False; s.cycles.use_light_tree=True; r.use_persistent_data=True
s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=.35
r.resolution_x,r.resolution_y=int(1080*SC),int(1920*SC); r.use_motion_blur=False
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=srgb('#e8d6c2'); b.inputs[1].default_value=.38
def box(n,loc,dim,m,bev=0,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot); o=bpy.context.object; o.scale=dim; bpy.ops.object.transform_apply(location=False,rotation=False)
    if bev:
        q=o.modifiers.new('b','BEVEL'); q.width=bev; q.segments=5; bpy.ops.object.shade_smooth()
    o.data.materials.append(m); return o
wall=simple('wall','#a39a90',.9); ceil=simple('ceil','#c9c2ba',.9); floor=simple('floor','#84766a',.45); linen=simple('linen','#c4b19d',.85); boucle=simple('boucle','#a8978a',.95); wood=simple('wood','#5a4030',.5); curt=simple('curt','#cbc0b3',.9)
# room 620 x 620 x 290 cm around the origin (pillow at z=0, floor at -125)
box('floor',(0,0,-127),(640,640,4),floor); box('ceil',(0,0,167),(640,640,4),ceil)
for l,d in (((0,312,20),(640,4,290)),((0,-312,20),(640,4,290)),((312,0,20),(4,640,290)),((-312,0,20),(4,640,290))): box('w',l,d,wall)
def curtain(x0,x1,y,axis='x'):
    n=500; import numpy as np; u=np.linspace(x0,x1,n); d=6*np.sin(u*.42)+2.5*np.sin(u*.97+1); v=[]
    for z in (-124,164): v+=[(a,y+c,z) if axis=='x' else (y+c,a,z) for a,c in zip(u,d)]
    me=bpy.data.meshes.new('c'); me.from_pydata(v,[],[(i,i+1,n+i+1,n+i) for i in range(n-1)]); me.materials.append(curt); o=bpy.data.objects.new('c',me); bpy.context.collection.objects.link(o)
curtain(-110,300,301); curtain(-40,290,290,'y')
def bed(cx,cy,a):
    R=lambda x,y:(cx+x*math.cos(a)-y*math.sin(a),cy+x*math.sin(a)+y*math.cos(a)); e=(0,0,a)
    for dx,dy,z,dim,m,bv in ((0,0,-108,(172,208,30),boucle,5),(0,0,-82,(164,200,26),linen,9),(0,-28,-69,(184,160,12),linen,6),(0,108,-60,(180,14,120),boucle,6),(-40,76,-62,(66,42,17),linen,8),(40,76,-62,(66,42,17),linen,8)): x,y=R(dx,dy); box('bed',(x,y,z),dim,m,bv,e)
bed(-40,185,0); bed(215,-60,-math.pi/2)
def lamp(x,y):
    box('t',(x,y,-98),(46,42,54),wood,2); bpy.ops.mesh.primitive_uv_sphere_add(radius=13,location=(x,y,-56),segments=48,ring_count=24); bpy.ops.object.shade_smooth(); m=bpy.data.materials.new('gl'); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Emission Color'].default_value=srgb('#ffd9a8'); p.inputs['Emission Strength'].default_value=9; bpy.context.object.data.materials.append(m)
    l=bpy.data.lights.new('p','POINT'); l.energy=60000; l.color=(1,.74,.5); l.shadow_soft_size=14; o=bpy.data.objects.new('p',l); o.location=(x,y,-38); bpy.context.collection.objects.link(o)
lamp(-165,280); lamp(278,70); lamp(150,-270)
for i in range(26): box('slat',(-150+i*9,-307,20),(5,5,288),wood,.8)                      # slatted panel + framed prints on the bare wall
for k in (0,1): box('fr',(130+k*75,-308,40),(58,3,80),wood,1); box('art',(130+k*75,-305.5,40),(48,1,70),linen)
a=area((0,0,162),420,560000,'#fffaf4',(0,0,-100)); a.visible_camera=False; a.visible_glossy=False
spot=bpy.data.materials.new('sp'); spot.use_nodes=True; p=spot.node_tree.nodes['Principled BSDF']; p.inputs['Emission Color'].default_value=srgb('#fff0dc'); p.inputs['Emission Strength'].default_value=16
for x in (-200,-70,70,200):
    for y in (-200,-60,90,220): bpy.ops.mesh.primitive_cylinder_add(radius=5,depth=1,location=(x,y,164.4)); bpy.context.object.data.materials.append(spot)
for l,t in (((95,284,160),(95,300,-120)),((284,120,160),(300,120,-120))): a=area(l,30,60000,'#ffd9a8',t); a.data.shape='RECTANGLE'; a.data.size=300 if l[0]<200 else 20; a.data.size_y=20 if l[0]<200 else 300
# key lights ride with the camera so the product is always modelled the same way
import numpy as np
basic,silk=pillow('basic'),pillow('silk'); rig=bpy.data.objects.new('rig',None); bpy.context.collection.objects.link(rig)
cam=camera((0,-200,0),(0,0,0),50); cam.data.dof.use_dof=True; cam.data.dof.aperture_fstop=.013
for loc,sz,e,c in (((-120,-90,95),75,150000,'#fffdf9'),((130,-20,30),50,42000,'#fff0de'),((30,120,90),60,70000,'#fff4e8')): a=area(loc,sz,e,c); a.parent=rig; a.visible_camera=False
E3=lambda u:(lambda t:t*t*t*(t*(6*t-15)+10))(min(max(u,0),1))
def key(t,K):                                   # smooth keyframes [(time,value)]
    for (a,va),(b,vb) in zip(K,K[1:]):
        if t<=b: return va+(vb-va)*E3((t-a)/(b-a)) if t>a else va
    return K[-1][1]
ORB=[(0,24),(3.2,-46),(7.0,-24),(7.7,-40),(8.4,-42),(11.4,-118),(13.0,-136),(14.4,-248),(15.7,-262),(17.2,-406),(19.5,-424)]   # camera azimuth, deg (grey face -90, white zip side -270)
TILT=[(0,0),(.5,4),(3.2,90)]; ELEV=[(0,20),(3.2,-3),(20,-3)]; RISE=[(0,-16),(3.0,0)]
DIST=[(0,205),(3.2,148),(7.0,142),(7.6,60),(9.4,66),(11.4,168),(13.0,164),(14.4,172),(15.7,168),(17.2,160),(19.5,150)]
SHX=[(0,0),(2.0,0),(3.4,12.5),(6.9,12.5),(7.6,6),(9.4,5),(10.4,5),(11.6,10.5),(13.0,10.5),(14.2,0),(19.5,0)]     # frame shift for text
AIMZ=[(0,2),(3,0),(7.0,0),(7.6,14),(9.4,14),(11.2,0),(13.0,0),(14.4,5),(19.5,5)]
def setup(f):
    t=f/FPS; az=math.radians(key(t,ORB)-90); el=math.radians(key(t,ELEV)); d=key(t,DIST); z=key(t,RISE)+1.2*math.sin(t*1.5)
    # upright: long side vertical. first roll about the depth axis, then settle
    k=key(t,TILT); q=Quaternion((0,1,0),math.radians(-k)); q=Quaternion((0,0,1),math.radians(2.0*math.sin(t*.9)))@q
    for o in (basic,silk): o.rotation_mode='QUATERNION'; o.rotation_quaternion=q; o.location=(0,0,z)
    on=key(t,ORB)<=-359
    for o,v in ((basic,not on),(silk,on)):
        for x in [o]+list(o.children): x.hide_render=not v
    tgt=Vector((0,0,z+key(t,AIMZ))); pos=tgt+Vector((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)))*d
    right=Vector((-math.sin(az),math.cos(az),0)); sh=right*key(t,SHX); cam.location=pos+sh; cam.rotation_euler=(tgt-pos).to_track_quat('-Z','Y').to_euler()
    cam.data.dof.aperture_fstop=.013+.03*min(max((120-d)/60,0),1); cam.data.dof.focus_distance=max(d-9,20); rig.rotation_euler=(0,0,az+math.pi/2); rig.location=(0,0,z)
os.makedirs(OUT,exist_ok=True); r.image_settings.file_format='JPEG'; r.image_settings.quality=95
for f in range(F0,min(F1,TOTAL),ST):
    if ST<3 and f%2 and not any(a<=f/24<=b for a,b in FAST): continue
    p=f'{OUT}/{f:04d}.jpg'
    if os.path.exists(p): continue
    setup(f); r.filepath=p; bpy.ops.render.render(write_still=True)
