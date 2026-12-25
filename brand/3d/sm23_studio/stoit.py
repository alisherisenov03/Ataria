"""Неподвижные планы без дрожания. Камера стоит, чистый кадр считается по слоям света (общий свет + полоса в 5 положениях),
движение даёт перелив света и сверхплавный наезд 2D.
python3 stoit.py test OUT ПЛАН[,..] | layer ПЛАН K DIR W SPP (K=0..5) | anim ПЛАН DIR OUT [КАДРОВ]"""
import sys,os,math,numpy as np
import live as l, scene, bpy
# вид: (x, высота кадра, центр по высоте, угол) для стола с насадками; иначе (план live.py, кадр); свет: сила; zoom: от, до
P={'n1':dict(tab=(-29.6,65,14.2,-96),xm=-28,z=(1.0,1.035)),'n2':dict(tab=(-2.2,68,14.8,-91),xm=-2,z=(1.04,1.0)),'n4':dict(tab=(31.8,68,14.6,-86),xm=31,z=(1.0,1.035)),
   'grinder':dict(live=('grinder',24),c=(-38,10),z=(1.0,1.045)),'slicer':dict(live=('slicer',22),c=(27.5,-14),z=(1.045,1.0)),'hero':dict(live=('hero',84),z=(1.0,1.05))}
def pose(s,k=None):
    p=P[s]
    if 'tab' in p:
        x,H,zc,h=p['tab']; l.pose({'n1':'n1','n2':'n2','n4':'n3'}[s],32); r_=H*70/36; h=math.radians(h); el=math.radians(21); at=(x,-26,zc); loc=(x+r_*math.cos(el)*math.cos(h),-26+r_*math.cos(el)*math.sin(h),zc+r_*math.sin(el)); l.cam(0,loc,at,70,(x,-31,8),22,0); xm=p['xm']
        swp=lambda d:l.S('sweep',(xm+d*50,-125,50),(xm,-30,8),52000,(1,.95,.88),14,90,100)
    else:
        l.pose(*p['live'])
        if s=='hero': swp=lambda d:l.S('sweep',(95*d,-105,64),(0,-8,24),90000,(1,.95,.88),12,120,100)
        else:
            c=p['c']; am={'grinder':-113,'slicer':-104}[s]; h={'grinder':14.6,'slicer':15.0}[s]; swp=lambda d:l.S('sweep',l.ring(c,am+75*d,110,48),(*c,h),70000,(1,.95,.88),12,90,100)
    if k is None: swp(.25)
    elif k==0: l.L['sweep'].hide_render=True
    else:
        swp((k-3)/2)
        for q in l.L:
            if q!='sweep': l.L[q].hide_render=True
        l.BN['g'].inputs[1].default_value=0; l.BN['tent'].inputs[1].default_value=0; l.em('m_disp',0); l.em('m_glow',0)
def cfg(w,spp): scene.cfg(l.sc,w,spp); l.sc.cycles.max_bounces=7; l.sc.cycles.diffuse_bounces=1; l.sc.render.use_motion_blur=False
def main():
    A=sys.argv; m=A[1]; l.build(); R=l.sc.render
    if m=='test':
        cfg(324,20)
        for s in A[3].split(','): pose(s); R.filepath=f'{A[2]}_{s}.png'; bpy.ops.render.render(write_still=True)
    elif m=='layer':
        s,k=A[2],int(A[3]); cfg(int(A[5]),int(A[6])); l.sc.cycles.adaptive_threshold=.005; pose(s,k)
        R.image_settings.file_format='OPEN_EXR'; R.image_settings.color_depth='32'; R.filepath=os.path.abspath(f'{A[4]}/k{k}.exr'); bpy.ops.render.render(write_still=True)
    elif m=='anim':
        import cv2
        s=A[2]; N=int(A[5]) if len(A)>5 else 64; cfg(1080,1); R.image_settings.file_format='PNG'; R.image_settings.color_mode='RGB'
        def rd(k):
            i=bpy.data.images.load(os.path.abspath(f'{A[3]}/k{k}.exr')); w,h=i.size; a=np.empty(w*h*4,np.float32); i.pixels.foreach_get(a); return a.reshape(h,w,4)[...,:3].copy()
        E=[rd(k) for k in range(6)]; h,w=E[0].shape[:2]; os.makedirs(A[4],exist_ok=True); im=bpy.data.images.new('o',1080,1920,float_buffer=True); im.colorspace_settings.name='Linear Rec.709'; z0,z1=P[s]['z']
        print('уровни',[round(float(e.mean()),4) for e in E])
        for f in range(N):
            t=f/(N-1); p=(-.6+t*5.2); a=E[0].copy()
            for k in range(5):
                d=abs(p-k); g=math.cos(min(d,1.6)/1.6*math.pi/2)**2*.85
                if g>0: a+=E[k+1]*g
            q=1080/w*l.lerp(z0,z1,t); M2=np.float64([[q,0,540-q*w/2],[0,q,960-q*h/2]])*2; M2[:,2]+=.5   # сетка 2x и усреднение: тонкие линии не мерцают
            b=cv2.warpAffine(np.minimum(a,30),M2,(2160,3840),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT); b=np.maximum(cv2.resize(b,(1080,1920),interpolation=cv2.INTER_AREA),0)
            im.pixels.foreach_set(np.dstack([b,np.ones((1920,1080),np.float32)]).astype(np.float32).ravel()); im.update(); im.save_render(os.path.abspath(f'{A[4]}/f{f:04d}.png'),scene=l.sc)
main()
