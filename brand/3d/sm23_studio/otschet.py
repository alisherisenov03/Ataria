"""«Отсчёт»: настоящие 10 секунд на экране комбайна, камера с каждым планом ближе, свет гаснет, в 00:00 всё загорается. 24 к/с.
python3 otschet.py still ПЛАН:КАДР[,..] ПРЕФ W SPP | anim DIR W SPP N K"""
import sys,os,math,numpy as np
import lenta as q, live as l, scene, bpy
from bpy_extras.object_utils import world_to_camera_view as pv
from mathutils import Vector
lerp,ez=l.lerp,l.ez; D=os.path.dirname(os.path.abspath(__file__))
SH=[('o1',96),('o2',72),('o3',72),('o4',108)]; A0={}; c_=0
for s,n in SH: A0[s]=c_; c_+=n
BASE={}
def digit(n): m=bpy.data.materials['m_disp']; t=[x for x in m.node_tree.nodes if x.type=='TEX_IMAGE'][0]; t.image=bpy.data.images.load(D+f'/tex/ny/d{n:02d}.png',check_existing=True)
def bok(k):
    for j in range(3):
        for x in bpy.data.materials:
            if x.name.startswith(f'bok{j}') and x.node_tree:
                for nd in x.node_tree.nodes:
                    for i in nd.inputs:
                        if i.name in('Strength','Emission Strength') and i.type=='VALUE': BASE.setdefault((x.name,nd.name,i.name),i.default_value); i.default_value=BASE[(x.name,nd.name,i.name)]*k
def camh(f,at,H,h,el,F,foc,lens=85):
    r=H*lens/36; h,el=math.radians(h),math.radians(el); l.cam(f,(at[0]+r*math.cos(el)*math.cos(h),at[1]+r*math.cos(el)*math.sin(h),at[2]+r*math.sin(el)),at,lens,foc,F,.35); return r
def pose(s,f):
    for o in q.DYN: me=o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    q.DYN.clear(); n=dict(SH)[s]; t=f/(n-1); e=.7*t+.3*ez(t); G=A0[s]+f; T=G/24; k=min(10,G//24); p=(G%24)/24; pulse=math.exp(-p*5) if G<240 else 0; S=l.S
    l.show('mixer'); digit(10-k); [setattr(o,'hide_render',False) for o in q.R['bk']]; DS=(13.45,-11.2,27.1)
    l.BN['tent'].inputs[1].default_value=1.6*l.TENT; l.BN['rx'].inputs[1].default_value=700; l.BN['rx'].inputs[2].default_value=-420; l.O['piv_whisk'].rotation_euler[2]=0
    for x in l.O:
        if x.name.split('.')[0]=='w': x.rotation_euler[2]=0
    if s=='o1':
        C1=lambda e:camh(f,(lerp(6.2,6.0,e),-9,lerp(34.6,34.2,e)),lerp(52,47.5,e),lerp(-101,-96,e),6,4.5,(6,-9.6,31))
        if 'y' not in BASE:   # за надписью огней нет
            BASE['y']=set()
            for v in (0,.33,.66,1):
                C1(v); bpy.context.view_layer.update()
                for o in q.R['bk']:
                    w=pv(l.sc,l.co,o.location)
                    if .08<w.x<.92 and .125<1-w.y<.225: BASE['y'].add(o.name)
        for o in q.R['bk']: o.hide_render=o.name in BASE['y']
        at=(lerp(6.2,6.0,e),-9,lerp(34.6,34.2,e)); r=C1(e); l.glow(at,(at[0]-.25*r,-r,40),(-.05,.22),.36,.30); d=1
        S('rimL',(-95,50,66),(0,0,36),120000,(1,.80,.56),16,100); S('rimR',(90,60,62),(4,0,34),110000,l.WARM,16,100); S('top',(0,8,125),(0,0,38),70000,(1,.92,.80),95,40,120); S('key',(-70,-105,62),(4,-8,32),60000,(1,.96,.92),40,120); S('fill',(95,-90,46),(8,0,30),26000,(.90,.95,1),30,110); S('sweep',(lerp(-80,70,t),-90,74),(4,-9,34),60000,(1,.94,.86),10,90,95); S('wall',(0,0,-500),at,0); bok(.55+.45*pulse)
    elif s=='o2':
        d=lerp(1,.55,e); at=(lerp(11.6,12.4,e),-11,lerp(25.2,25.8,e)); H=lerp(30,24,e); r=camh(f,at,H,lerp(-84,-79,e),5,4.5,DS); l.glow(at,(at[0]+.1*r,-r,30),(.30,.25),.35,.22*d)
        S('rimL',(-90,40,60),(6,0,28),70000*d,l.GOLD,16,110); S('rimR',(95,50,45),(8,0,24),110000*d,l.GOLD,16,120); S('top',(4,8,120),(6,0,28),52000*d,(1,.92,.80),95,40,120); S('key',(-60,-100,58),(10,-10,25),42000*d,(1,.96,.92),46,120); S('fill',(0,0,-500),at,0); S('sweep',(lerp(-40,80,t),-85,54),(12,-11,25),56000*d,(1,.94,.86),9,90,100); S('wall',(60,-200,50),(10,0,20),22000*d,(.95,.97,1),200,120,180); bok(.4*d)
    elif s=='o3':
        d=lerp(.55,.12,ez(t*1.1)); at=(lerp(13.2,13.45,e),-11.4,lerp(27.0,27.3,e)); H=lerp(17.5,13.2,e); r=camh(f,at,H,lerp(-80,-86,e),3,6,DS); l.glow(at,(at[0],-r,30),(.3,.25),.35,.16*d)
        S('rimL',(-90,40,60),(6,0,28),60000*d,l.GOLD,16,110); S('rimR',(95,50,45),(12,0,26),120000*d,l.GOLD,16,120); S('top',(4,8,120),(10,0,28),52000*d,(1,.92,.80),95,40,120); S('key',(-60,-100,58),(12,-10,27),40000*d,(1,.96,.92),46,120); S('fill',(0,0,-500),at,0); S('sweep',(0,0,-500),at,0); S('wall',(60,-200,50),(10,0,20),16000*d,(.95,.97,1),200,120,180); bok(.2)
    else:
        a,b=ez(f/9),ez((f-5)/20); u=ez(t*1.05); C=lambda u:(math.radians(lerp(-108,-97,u)),lerp(208,240,u),(lerp(1.2,-.3,u),-1,lerp(33.5,35.5,u)),lerp(47,41,u))
        if 'z' not in BASE:
            BASE['z']=set()
            for v in (0,.25,.5,.75,1):
                h,r,at,cz=C(v); l.cam(f,(r*math.cos(h),r*math.sin(h),cz),at,85,(5,-10,30),2.7,.5); bpy.context.view_layer.update()
                for o in q.R['bk']:
                    w=pv(l.sc,l.co,o.location)
                    if .08<w.x<.92 and .12<1-w.y<.29: BASE['z'].add(o.name)
        h,r,at,cz=C(u); l.cam(f,(r*math.cos(h),r*math.sin(h),cz),at,85,(5,-10,30),2.7,.5); l.glow(at,(at[0]+r*math.cos(h),r*math.sin(h),44),(0,-.03),.33,.03+.27*b); q.snow(T,ez((f-4)/20)); l.BN['tent'].inputs[1].default_value=l.TENT*(.3+2.9*b); l.BN['rx'].inputs[1].default_value=900
        S('rimL',(-95,60,62),(0,0,24),190000*a,(1,.80,.56),18,100); S('rimR',(98,62,60),(0,0,24),190000*a,l.WARM,18,100); S('top',(0,6,125),(0,0,24),85000*b,(1,.93,.84),100,40,120); S('key',(-95,-100,62),(0,-6,20),95000*b,(1,.96,.92),40,120); S('fill',(105,-90,40),(6,0,20),52000*b,(.90,.95,1),30,120); S('sweep',(lerp(-95,95,ez((f-8)/70)),-105,64),(0,-8,24),90000*b,(1,.95,.88),9,120,100); S('wall',(0,0,-500),at,0); bok(1+.8*math.exp(-f/10))
        for o in q.R['bk']:   # огни бегут от комбайна в стороны; за надписью огней нет
            o.hide_render=o.name in BASE['z'] or abs(o.location.x+30)>12+f*9
    l.O['piv_knob'].rotation_euler[1]=math.radians(80); l.em('m_disp',1.5+.35*pulse); l.em('m_glow',2.0+.6*pulse+(1.2*math.exp(-f/8) if s=='o4' else 0))
def main():
    M=sys.argv; st=M[1]=='still'; q.build(); w,spp=int(M[4 if st else 3]),int(M[5 if st else 4]); scene.cfg(l.sc,w,spp); Y=l.sc.cycles; Y.max_bounces=6; Y.diffuse_bounces=1; RR=l.sc.render; RR.use_motion_blur=False; RR.use_persistent_data=False
    if st: J=[(s,int(f),os.path.abspath(f'{M[3]}_{s}_{f}.png')) for s,f in (z.split(':') for z in M[2].split(','))]
    else: os.makedirs(M[2],exist_ok=True); N,k=int(M[5]),int(M[6]); J=[(s,f,os.path.abspath(f'{M[2]}/{s}_{f:04d}.png')) for s,n in SH for f in range(0,n,int(os.environ.get('STEP','1')))][k::N]
    for s,f,o in J:
        if not st and os.path.exists(o): continue
        pose(s,f); RR.filepath=o; bpy.ops.render.render(write_still=True)
if __name__=='__main__': main()
