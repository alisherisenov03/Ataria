"""Чистовые кадры комбайна для «Последних 10 секунд» под живую съёмку. Камера неподвижна, свет слоями (нет мерцания).
python3 nyf.py test ПРЕФИКС СЦЕНА[,..] W SPP | layer СЦЕНА СЛОЙ OUT.exr W SPP | whip DIR W SPP | mask СЦЕНА OUT.png"""
import sys,os,math,numpy as np
import ny, live as l, scene, bpy
FR={'s0':21,'s2':9,'s4':10,'s6':5,'s8':30}; SWP={'s0':(-55,-5,45),'s4':(-85,-30,30,85),'s8':(-90,-30,30,90),'s6':()}
def look():
    m=bpy.data.materials['ny_night'].node_tree; e=[n for n in m.nodes if n.type=='EMISSION'][0]; e.inputs[0].default_value=(.13,.19,.34,1); r=[n for n in m.nodes if n.type=='MAP_RANGE'][0]; r.inputs[3].default_value=.115; r.inputs[4].default_value=.022
    [n for n in bpy.data.materials['ny_bulb'].node_tree.nodes if n.type=='EMISSION'][0].inputs[1].default_value=26
def pose(s,f=None,snow=False):
    f=FR[s] if f is None else f; ny.pose(s,f); look(); ap={'s0':3.4,'s2':5.5,'s4':3.0,'s6':3.2,'s8':1.7}[s]; l.co.data.dof.aperture_fstop=ap/100
    if not snow:
        for o in ny.DYN:
            if o.name.startswith('flk'): o.hide_render=True
    if s=='s0': ny.kl(1.0,1.6); ny.show_digit(10); l.S('sweep',(0,-90,70),(13,-10,24),30000,(1,.88,.74),12,90,90)
def dark():
    for m in bpy.data.materials:
        if not m.node_tree: continue
        for n in m.node_tree.nodes:
            k=n.inputs[1] if n.type=='EMISSION' else n.inputs['Emission Strength'] if n.type=='BSDF_PRINCIPLED' else None
            if k is None: continue
            for q in list(k.links): m.node_tree.links.remove(q)
            k.default_value=0
def layer(s,k):
    """base | base1 (вторая цифра) | room (без студийного света и экрана) | key | disp | sw0.."""
    if k=='base1': FR['s6']=11
    pose(s); lights=[o for o in bpy.data.objects if o.type=='LIGHT']; sw=l.L['sweep']
    if k in('base','base1'): sw.hide_render=True
    elif k=='room':
        for q in l.L.values(): q.hide_render=True
        l.em('m_disp',0); l.em('m_glow',0)
    elif k=='key':
        dark(); [setattr(o,'hide_render',True) for o in lights if o not in l.L.values() or o==sw]
    elif k=='disp':
        a,b=[[n for n in bpy.data.materials[x].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0] for x in('m_disp','m_glow')]; lk=a.inputs['Emission Color'].links[0].from_socket; dark(); l.em('m_disp',1.6); l.em('m_glow',2.1); [setattr(o,'hide_render',True) for o in lights]
    else:
        dark(); [setattr(o,'hide_render',True) for o in lights if o!=sw]; d=SWP[s][int(k[2:])]
        if s=='s0': l.S('sweep',(d,-90,70),(13,-10,24),30000,(1,.88,.74),12,90,90)
        else: l.S('sweep',(d,-110,66),(0,-8,23),95000,(1,.91,.79),12,115,100)
def cfg(w,spp): scene.cfg(l.sc,w,spp); y=l.sc.cycles; y.max_bounces=7; y.diffuse_bounces=2; l.sc.render.use_motion_blur=False
def main():
    A=sys.argv; ny.build(); R=l.sc.render
    if A[1]=='test':
        cfg(int(A[4]),int(A[5]))
        for s in A[3].split(','): pose(s,snow=True); R.filepath=os.path.abspath(f'{A[2]}_{s}.png'); bpy.ops.render.render(write_still=True)
    elif A[1]=='layer':
        cfg(int(A[5]),int(A[6])); l.sc.cycles.adaptive_threshold=.006; layer(A[2],A[3]); l.sc.view_settings.exposure=0; R.image_settings.file_format='OPEN_EXR'; R.image_settings.color_depth='32'; R.filepath=os.path.abspath(A[4]); bpy.ops.render.render(write_still=True)
    elif A[1]=='mask':
        pose(A[2]); dark(); [setattr(o,'hide_render',True) for o in bpy.data.objects if o.type=='LIGHT']; n=[q for q in bpy.data.materials['ny_night'].node_tree.nodes if q.type=='EMISSION'][0]; n.inputs[0].default_value=(1,1,1,1); n.inputs[1].default_value=1; cfg(540,48); y=l.sc.cycles; y.max_bounces=0; l.sc.view_settings.view_transform='Raw'; l.sc.view_settings.look='None'; l.sc.view_settings.exposure=0; R.filepath=os.path.abspath(A[3]); bpy.ops.render.render(write_still=True)
    elif A[1]=='whip':
        cfg(int(A[3]),int(A[4])); l.sc.cycles.adaptive_threshold=.015; os.makedirs(A[2],exist_ok=True)
        for i in range(36):
            o=os.path.abspath(f'{A[2]}/f{i:04d}.png')
            if os.path.exists(o): continue
            pose('s2',i/2); c=l.co; l0=c.location.copy()
            R.filepath=o; bpy.ops.render.render(write_still=True)
main()
