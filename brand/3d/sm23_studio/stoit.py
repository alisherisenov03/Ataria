"""Неподвижный план без единого дрожания. Камера стоит, один чистый кадр считается по слоям света (общий свет + полоса в 5 положениях),
движение даёт перелив света и сверхплавный наезд 2D. python3 stoit.py test OUT X H [X H..] | layer K DIR W SPP (K=0..5) | anim DIR OUT"""
import sys,os,math,numpy as np
import live as l, scene, bpy
ZC=14.6; X0,H0=float(os.environ.get('X0','31.8')),float(os.environ.get('H0','68')); N=64; SW=(-50,-25,0,25,50)
def pose(x,H,k=None):
    l.pose('n3',32); r_=H*70/36; h=math.radians(-86); el=math.radians(21); at=(x,-26,ZC); loc=(x+r_*math.cos(el)*math.cos(h),-26+r_*math.cos(el)*math.sin(h),ZC+r_*math.sin(el)); l.cam(0,loc,at,70,(x,-31,8),22,0)
    xm=31; swp=lambda d:l.S('sweep',(xm+d,-125,50),(xm,-30,8),52000,(1,.95,.88),14,90,100)
    if k is None: swp(0)
    elif k==0: l.L['sweep'].hide_render=True
    else:
        swp(SW[k-1])
        for q in l.L:
            if q!='sweep': l.L[q].hide_render=True
        l.BN['g'].inputs[1].default_value=0; l.BN['tent'].inputs[1].default_value=0; l.em('m_disp',0); l.em('m_glow',0)
        w=l.sc.world
        if w and w.use_nodes:
            for n in w.node_tree.nodes:
                if n.type=='BACKGROUND': n.inputs[1].default_value=0
def main():
    A=sys.argv; m=A[1]
    if m=='test':
        l.build(); scene.cfg(l.sc,324,24); l.sc.cycles.max_bounces=7; l.sc.cycles.diffuse_bounces=1; l.sc.render.use_motion_blur=False
        for i in range(3,len(A),2): pose(float(A[i]),float(A[i+1])); l.sc.render.filepath=f'{A[2]}_{A[i]}_{A[i+1]}.png'; bpy.ops.render.render(write_still=True)
    elif m=='layer':
        l.build(); k=int(A[2]); scene.cfg(l.sc,int(A[4]),int(A[5])); R=l.sc.render; l.sc.cycles.max_bounces=7; l.sc.cycles.diffuse_bounces=1; l.sc.cycles.adaptive_threshold=.005; R.use_motion_blur=False; pose(X0,H0,k)
        R.image_settings.file_format='OPEN_EXR'; R.image_settings.color_depth='32'; R.filepath=os.path.abspath(f'{A[3]}/k{k}.exr'); bpy.ops.render.render(write_still=True)
    elif m=='anim':
        import cv2
        l.build(); scene.cfg(l.sc,1080,1); R=l.sc.render; R.image_settings.file_format='PNG'; R.image_settings.color_mode='RGB'
        def rd(k):
            i=bpy.data.images.load(os.path.abspath(f'{A[2]}/k{k}.exr')); w,h=i.size; a=np.empty(w*h*4,np.float32); i.pixels.foreach_get(a); return a.reshape(h,w,4)[...,:3].copy()
        E=[rd(k) for k in range(6)]; h,w=E[0].shape[:2]; os.makedirs(A[3],exist_ok=True); im=bpy.data.images.new('o',1080,1920,float_buffer=True); im.colorspace_settings.name='Linear Rec.709'
        print('уровни',[round(float(e.mean()),4) for e in E])
        for f in range(N):
            t=f/(N-1); p=(-.6+t*5.2); a=E[0].copy()
            for k in range(5):
                d=abs(p-k); g=math.cos(min(d,1.6)/1.6*math.pi/2)**2*.85
                if g>0: a+=E[k+1]*g
            z=1+.035*t; s=1080/w*z; M=np.float64([[s,0,540-s*w/2],[0,s,960-s*h/2]])
            # площадной пересчёт: 2x сетка, затем усреднение -> без мерцания тонких линий
            M2=M*2; M2[:,2]+=.5; b=cv2.warpAffine(np.minimum(a,30),M2,(2160,3840),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT); b=np.maximum(cv2.resize(b,(1080,1920),interpolation=cv2.INTER_AREA),0)
            im.pixels.foreach_set(np.dstack([b,np.ones((1920,1080),np.float32)]).astype(np.float32).ravel()); im.update(); im.save_render(os.path.abspath(f'{A[3]}/f{f:04d}.png'),scene=l.sc)
main()
