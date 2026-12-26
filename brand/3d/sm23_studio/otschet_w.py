"""Комбайн ЦЕЛИКОМ, 10-6 на экране, на 5 плавный подъезд к ручке. Кадры фильма 0-149. python3 otschet_w.py still F,.. ПРЕФ W SPP | anim DIR W SPP N K"""
import sys,os,math,numpy as np
import otschet_p as p, otschet as o, otschet_b as b
from otschet import l,lerp,ez,q,scene,bpy
from mathutils import Vector
C={}
def ax(c): d=c[1]@Vector((0,0,-1)); return np.array(d)
def pose(F):
    t=F/24; w=ez((t-4.15)/1.95)
    if 'B' not in C: p.pose(53); C['B']=b.state()
    B=C['B']; o.pose('o4',90)
    for x in list(q.DYN): me=x.data; bpy.data.objects.remove(x); bpy.data.meshes.remove(me)   # без снега
    q.DYN.clear(); A=b.state()
    for n,a in A['L'].items():
        e=B['L'].get(n); x=bpy.data.objects[n]
        if e is None: continue
        far=lambda z:z[0][2]<-300; s0,e0=(e if far(a) else a),(a if far(e) else e)
        x.location=lerp(s0[0],e0[0],w); x.rotation_euler=s0[1].slerp(e0[1],w).to_euler(); x.data.energy=lerp(0 if far(a) else a[2],0 if far(e) else e[2],w); x.data.color=lerp(s0[3],e0[3],w); x.data.size=lerp(s0[4],e0[4],w)
        if s0[5]: x.data.size_y=lerp(s0[5],e0[5],w)
    # камера: весь комбайн, очень медленный наезд, затем подъезд к ручке по одной кривой
    e=min(1,t/6); h=math.radians(lerp(-99,-96,e)); at0=np.array([-2.2,-1,33.0]); r0=lerp(246,234,e); P0=at0+np.array([r0*math.cos(h),r0*math.sin(h),7.0])
    c=B['c']; P1=c[0]; K=np.array(p.KN); d1=ax(c); at1=P1+d1*float(np.dot(K-P1,d1)); r1=np.linalg.norm(at1-P1)
    at=lerp(at0,at1,w); v0=(P0-at0)/r0; v1=(P1-at1)/r1; v=lerp(v0,v1,w); v/=np.linalg.norm(v); r=r0**(1-w)*r1**w; l.cam(F,tuple(at+v*r),tuple(at),85,tuple(lerp(np.array([5,-10,30]),np.array([K[0],-14,K[2]]),w)),lerp(3.2,3.2,w),.3)
    o.digit(10-int(t+1e-6)); pu=math.exp(-(t%1)*5); l.em('m_disp',1.5+.35*pu); l.em('m_glow',2.0+.6*pu); o.bok(1-.6*w)
def main():
    M=sys.argv; st=M[1]=='still'; q.build(); W,spp=int(M[4 if st else 3]),int(M[5 if st else 4]); scene.cfg(l.sc,W,spp); Y=l.sc.cycles; Y.max_bounces=6; Y.diffuse_bounces=1; R=l.sc.render; R.use_motion_blur=False; R.use_persistent_data=False
    J=[(int(f),os.path.abspath(f'{M[3]}_{int(f):04d}.png')) for f in M[2].split(',')] if st else [(f,os.path.abspath(f'{M[2]}/w_{f:04d}.png')) for f in range(150)][int(M[6])::int(M[5])]
    st or os.makedirs(M[2],exist_ok=True)
    for f,g in J:
        if st or not os.path.exists(g): pose(f); R.filepath=g; bpy.ops.render.render(write_still=True)
if __name__=='__main__': main()
