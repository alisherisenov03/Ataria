"""Переход: экран 00:06 -> 00:05 -> камера опускается к круглой ручке (54 кадра, 4.0-6.25 с). python3 otschet_p.py still F,.. ПРЕФ W SPP | anim DIR W SPP N K"""
import sys,os,math
import otschet as o
from otschet import l,lerp,ez,q,scene,bpy
KN=None
def pose(f):
    global KN
    if KN is None: KN=tuple(l.O['piv_knob'].matrix_world.translation); print('РУЧКА',[round(x,1) for x in KN])
    o.SH[1]=('o2',72); o.pose('o2',min(f,71)); T=4+f/24; o.digit(10-int(T+1e-6)); u=ez((T-4.75)/1.3); e=min(1,f/54); S=l.S; d=lerp(1,.72,e)
    at=(lerp(11.6,KN[0],u),-11,lerp(lerp(25.2,25.5,e),KN[2],u)); H=lerp(lerp(30,28.6,e),20.5,u); r=o.camh(f,at,H,lerp(-84,-88,u),lerp(5,1,u),lerp(4.5,3.2,u),(13.45,-11.2,27.1) if u<.4 else (KN[0],-14,KN[2])); l.glow(at,(at[0]+.1*r,-r,30),(.30,.25),.35,.2)
    S('rimL',(-90,40,60),(6,0,22),70000*d,l.GOLD,16,110); S('rimR',(95,50,45),(8,0,20),110000*d,l.GOLD,16,120); S('top',(4,8,120),(6,0,24),52000*d,(1,.92,.80),95,40,120); S('key',(-60,-100,58),(10,-10,18),42000*d,(1,.96,.92),46,120); S('fill',(0,0,-500),at,0); S('sweep',(0,0,-500),at,0); S('wall',(60,-200,50),(10,0,16),26000*d,(.95,.97,1),200,120,180); o.bok(.4*d)
def main():
    M=sys.argv; st=M[1]=='still'; q.build(); w,spp=int(M[4 if st else 3]),int(M[5 if st else 4]); scene.cfg(l.sc,w,spp); Y=l.sc.cycles; Y.max_bounces=6; Y.diffuse_bounces=1; R=l.sc.render; R.use_motion_blur=False; R.use_persistent_data=False
    J=[(int(f),os.path.abspath(f'{M[3]}_{int(f):04d}.png')) for f in M[2].split(',')] if st else [(f,os.path.abspath(f'{M[2]}/p_{f:04d}.png')) for f in range(54)][int(M[6])::int(M[5])]
    st or os.makedirs(M[2],exist_ok=True)
    for f,p in J:
        if st or not os.path.exists(p): pose(f); R.filepath=p; bpy.ops.render.render(write_still=True)
if __name__=='__main__': main()
