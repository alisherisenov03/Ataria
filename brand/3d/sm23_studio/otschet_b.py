"""Плавный подъезд 3.0-4.9 с вместо склейки: кадры фильма 72-117. python3 otschet_b.py still F,.. ПРЕФ W SPP | anim DIR W SPP N K"""
import sys,os,numpy as np
import otschet_p as p, otschet as o
from otschet import l,lerp,ez,q,scene,bpy
from mathutils import Vector
def state():
    c=l.co; return dict(L={x.name:(np.array(x.location),x.rotation_euler.to_quaternion(),x.data.energy,np.array(x.data.color),x.data.size,getattr(x.data,'size_y',0)) for x in bpy.data.objects if x.type=='LIGHT' and x.data.type=='AREA'},c=(np.array(c.location),c.rotation_euler.to_quaternion(),c.data.lens,c.data.dof.focus_distance,c.data.dof.aperture_fstop),b={k:0 for k in ()})
def pose(F):
    w=ez((F-72)/46); p.pose(max(0,F-96)); B=state(); o.pose('o1',min(95,F)); A=state(); hid={x.name:x.hide_render for x in q.R['bk']}
    for n,a in A['L'].items():
        b=B['L'].get(n); x=bpy.data.objects[n]
        if b is None: continue
        far=lambda z:z[0][2]<-300
        s,e=(b if far(a) else a),(a if far(b) else b)   # выключенный свет: место соседа, сила 0
        x.location=lerp(s[0],e[0],w); x.rotation_euler=s[1].slerp(e[1],w).to_euler(); x.data.energy=lerp(0 if far(a) else a[2],0 if far(b) else b[2],w); x.data.color=lerp(s[3],e[3],w); x.data.size=lerp(s[4],e[4],w)
        if s[5]: x.data.size_y=lerp(s[5],e[5],w)
    a,b=A['c'],B['c']; c=l.co; c.location=lerp(a[0],b[0],w); c.rotation_euler=a[1].slerp(b[1],w).to_euler(); c.data.lens=lerp(a[2],b[2],w); c.data.dof.focus_distance=lerp(a[3],b[3],w); c.data.dof.aperture_fstop=lerp(a[4],b[4],w)
    o.digit(10-int(F/24+1e-6)); o.bok(lerp(.55,.4,w))
def main():
    M=sys.argv; st=M[1]=='still'; q.build(); W,spp=int(M[4 if st else 3]),int(M[5 if st else 4]); scene.cfg(l.sc,W,spp); Y=l.sc.cycles; Y.max_bounces=6; Y.diffuse_bounces=1; R=l.sc.render; R.use_motion_blur=False; R.use_persistent_data=False
    J=[(int(f),os.path.abspath(f'{M[3]}_{int(f):04d}.png')) for f in M[2].split(',')] if st else [(f,os.path.abspath(f'{M[2]}/b_{f:04d}.png')) for f in range(72,118)][int(M[6])::int(M[5])]
    st or os.makedirs(M[2],exist_ok=True)
    for f,g in J:
        if st or not os.path.exists(g): pose(f); R.filepath=g; bpy.ops.render.render(write_still=True)
if __name__=='__main__': main()
