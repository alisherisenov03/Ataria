"""Крупные планы комбайна в кухне из Cinema Studio: за комбайном размытый кадр снятой сцены, свет слоями, камера неподвижна.
python3 nyk.py test ПРЕФ КАДР[,..] W SPP | layer КАДР СЛОЙ OUT.exr W SPP | whip DIR W SPP [A B]"""
import sys,os,math,numpy as np
import ny, live as l, scene, bpy
from mathutils import Vector
D=os.path.dirname(os.path.abspath(__file__)); V=ny.V
# кадр: точка взгляда, камера, мм, фокус, диафрагма, цифра, доля плана фона
SH={'a':((6.5,-10,26.5),(-14,-84,33),52,(13.4,-10.6,26.5),3.4,10),
    'b':((7.5,-10,24.5),(-34,-86,36),55,(13.4,-10.6,26.5),3.2,9),
    'c':((-1.5,-8,19.5),(-44,-138,42),52,(0,-14,20),3.8,6),
    'd':((12.6,-10,26.4),(3,-60,29),66,(13.4,-10.6,26.5),3.4,3),
    'w':((-9,-3,19.5),(-36,-44,50),44,(-10,-4,19),4.5,8),
    'e':((1.0,-6,27),(-34,-172,42),50,(3,-12,20),2.8,0)}
def plate():
    if 'bgai' in bpy.data.objects: return bpy.data.objects['bgai']
    me=bpy.data.meshes.new('bgai'); me.from_pydata([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[],[(0,1,2,3)]); u=me.uv_layers.new()
    for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))): u.data[i].uv=c
    o=bpy.data.objects.new('bgai',me); bpy.context.collection.objects.link(o); m=bpy.data.materials.new('plate_ai'); m.use_nodes=True; N,k=m.node_tree.nodes,m.node_tree.links; N.clear()
    t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(D+'/tex/ny/kitchen_ai.png'); t.extension='EXTEND'; e=N.new('ShaderNodeEmission'); e.inputs[1].default_value=1.0; q=N.new('ShaderNodeOutputMaterial'); k.new(t.outputs[0],e.inputs[0]); k.new(e.outputs[0],q.inputs[0]); me.materials.append(m); o.visible_shadow=False; return o
KEEP=('top','bgai')
def room():
    for o in list(ny.RM)+[q for v in ny.ALL for q in ny.SET.get('_'+v,[])]:
        if o.name.split('.')[0]!='top': o.hide_render=True
def pose(s,dg=None):
    ny.clear(); l.show('mixer'); ny.vis(True); room(); at,cam,mm,foc,ap,d0=SH[s]; l.em('m_disp',1.5); l.em('m_glow',2.0); l.O['piv_knob'].rotation_euler[1]=math.radians(80)
    bpy.context.scene.view_settings.exposure=.45; l.cam(0,cam,at,mm,foc,ap,0); ny.show_digit(d0 if dg is None else dg)
    ny.kl({'a':.8,'b':1.0,'c':1.5,'d':.9,'e':1.7}[s],{'a':1.5,'b':1.7,'c':1.9,'d':1.6,'e':2.0}[s]); l.S('sweep',(0,-90,70),(6,-10,24),40000 if s!='e' else 90000,(1,.90,.78),12,100,100)
    if s=='b': l.L['rimR'].data.energy*=.25
    backdrop(at,cam,mm)
def backdrop(at,cam,mm):
    p=plate(); a,c=V(*at),V(*cam); f=(a-c)/np.linalg.norm(a-c); f2=V(f[0],f[1],0)/math.hypot(f[0],f[1]); dist=190; ctr=c+f2*(np.linalg.norm((a-c)[:2])+dist); w=(np.linalg.norm((a-c)[:2])+dist)*36/mm*1.25; h=w*IM[1]/IM[0]
    p.location=(ctr[0],ctr[1],2+h/2-6); p.rotation_euler=(math.radians(90),0,math.atan2(f2[1],f2[0])-math.pi/2); p.scale=(w,h,1)
    b=bpy.data.objects.get('bgrefl')
    if not b:   # та же кухня за камерой, видна только в отражениях
        b=p.copy(); b.name='bgrefl'; bpy.context.collection.objects.link(b); b.visible_camera=False; b.visible_diffuse=False
    q=c-f2*120; b.location=(q[0],q[1],70); b.rotation_euler=(math.radians(90),0,math.atan2(-f2[1],-f2[0])-math.pi/2); b.scale=(420,280,1)
IM=(720,480)
def whisk(f):
    ny.pose('s2',f/2); room(); at,cam,mm,foc,ap,_=SH['w']; u=f/28; cam=(cam[0]+2*u,cam[1]+2*u,cam[2]-1.2*u); l.cam(0,cam,at,mm,foc,ap,0); backdrop(at,cam,mm); bpy.context.scene.view_settings.exposure=.25
    for o in ny.DYN:
        if o.name.startswith('flk'): o.hide_render=True
DG={'a':(10,),'b':(9,8,7),'c':(6,5),'d':(3,2,1,0),'e':(0,)}; SW={'a':(-30,40),'b':(-20,),'c':(-90,-35,25,85),'d':(-40,20),'e':(-80,0,80)}
def dark():
    for m in bpy.data.materials:
        if not m.node_tree: continue
        for n in m.node_tree.nodes:
            k=n.inputs[1] if n.type=='EMISSION' else n.inputs['Emission Strength'] if n.type=='BSDF_PRINCIPLED' else None
            if k is None: continue
            for q in list(k.links): m.node_tree.links.remove(q)
            k.default_value=0
def cfg(w,spp): scene.cfg(l.sc,w,spp); y=l.sc.cycles; y.max_bounces=5; y.diffuse_bounces=1; y.glossy_bounces=4; l.sc.render.use_motion_blur=False
def main():
    global IM
    A=sys.argv; ny.build(); R=l.sc.render; plate(); im=[n for n in bpy.data.materials['plate_ai'].node_tree.nodes if n.type=='TEX_IMAGE'][0].image; IM=tuple(im.size); cfg(int(A[4]),int(A[5]))
    if A[1]=='layers':   # общий свет, полосы света, экран с каждой цифрой: отдельными слоями
        s,d=A[2],os.path.abspath(A[3]); os.makedirs(d,exist_ok=True); l.sc.cycles.adaptive_threshold=.02; pose(s); l.sc.view_settings.exposure=0; R.image_settings.file_format='OPEN_EXR'; R.image_settings.color_depth='32'; sw=l.L['sweep']; lights=[o for o in bpy.data.objects if o.type=='LIGHT']
        def go(n):
            R.filepath=f'{d}/{n}.exr'
            if not os.path.exists(R.filepath): bpy.ops.render.render(write_still=True)
        sw.hide_render=True; l.em('m_disp',0); l.em('m_glow',0); go('base')
        dark(); [setattr(o,'hide_render',True) for o in lights]; l.em('m_glow',2.0); go('ring'); l.em('m_glow',0)
        y=l.sc.cycles; n0=y.samples; y.samples=16
        for g in DG[s]: ny.show_digit(g); l.em('m_disp',1.5); go(f'd{g}')
        y.samples=max(24,n0*2//3); l.em('m_disp',0)
        for i,x in enumerate(SW[s]): l.S('sweep',(x,-90 if s in 'abd' else -110,70 if s in 'abd' else 66),(6,-10,24) if s in 'abd' else (0,-8,23),{'c':95000,'e':90000}.get(s,34000),(1,.90,.78),12,100,100); sw.hide_render=False; go(f'sw{i}')
    elif A[1]=='whisk':   # венчик взбивает сливки, 24 к/с
        os.makedirs(A[2],exist_ok=True); l.sc.cycles.adaptive_threshold=.03; R.use_motion_blur=False
        for f in range(int(A[6]),int(A[7])):
            R.filepath=os.path.abspath(f'{A[2]}/f{f:04d}.png')
            if not os.path.exists(R.filepath): whisk(f); bpy.ops.render.render(write_still=True)
    elif A[1]=='test':
        for s in A[3].split(','): pose(s); R.filepath=os.path.abspath(f'{A[2]}_{s}.png'); bpy.ops.render.render(write_still=True)


if __name__=='__main__': main()
