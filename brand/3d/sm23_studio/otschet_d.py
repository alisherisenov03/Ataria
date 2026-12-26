"""LED-экран крупно, 10 -> 4, один медленный наезд, 0-7,2 с (кадры 0-172). python3 otschet_d.py still F,.. ПРЕФ W SPP | anim DIR W SPP N K"""
import sys,os,math,numpy as np
import otschet as o
from otschet import l,lerp,ez,q,scene,bpy
def pose(F):
    t=F/24; e=t/7.2; o.pose('o3',30); S=l.S; d=lerp(.62,.40,ez(e)); DS=(13.45,-11.2,27.1); k=lambda x,a=1.0:x*d*a
    at=(lerp(13.82,13.7,e),-11.4,lerp(26.95,27.15,e)); H=lerp(15.0,12.9,e); r=o.camh(F,at,H,lerp(-81,-86,e),3,6,DS); l.glow(at,(at[0],-r,30),(.3,.25),.35,.18*d)
    S('rimL',(-90,40,60),(6,0,28),k(60000),l.GOLD,16,110); S('rimR',(95,50,45),(12,0,26),k(120000),l.GOLD,16,120); S('top',(4,8,120),(10,0,28),k(52000),(1,.92,.80),95,40,120); S('key',(-60,-100,58),(12,-10,27),k(40000),(1,.96,.92),46,120); S('fill',(0,0,-500),at,0); S('sweep',(0,0,-500),at,0); S('wall',(60,-200,50),(10,0,20),k(16000),(.95,.97,1),200,120,180); o.bok(.2)
    p=math.exp(-(t%1)*5); o.digit(max(4,10-int(t+1e-6))); l.em('m_disp',1.5+.35*p); l.em('m_glow',2.0+.6*p)
def main():
    M=sys.argv; st=M[1]=='still'; q.build(); W,spp=int(M[4 if st else 3]),int(M[5 if st else 4]); scene.cfg(l.sc,W,spp); Y=l.sc.cycles; Y.max_bounces=6; Y.diffuse_bounces=1; R=l.sc.render; R.use_motion_blur=False; R.use_persistent_data=False
    J=[(int(f),os.path.abspath(f'{M[3]}_{int(f):04d}.png')) for f in M[2].split(',')] if st else [(f,os.path.abspath(f'{M[2]}/d_{f:04d}.png')) for f in range(173)][int(M[6])::int(M[5])]
    st or os.makedirs(M[2],exist_ok=True)
    for f,g in J:
        if st or not os.path.exists(g): pose(f); R.filepath=g; bpy.ops.render.render(write_still=True)
if __name__=='__main__': main()
