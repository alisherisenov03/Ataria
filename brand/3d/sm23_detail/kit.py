"""Детали-кирпичики: плоские контуры с отверстиями, шестерни с эвольвентным зубом, подшипники, винты, жгуты проволоки."""
import bpy, bmesh, math, random, numpy as np
from mathutils import Vector, Matrix
import model as M
from model import P, lathe, fil, tube, bez, rr2
T=2*math.pi
def link(o): bpy.context.scene.collection.objects.link(o); return o
def place(o,loc=(0,0,0),axis='Z',spin=0):
    """ось детали Z -> выбранная ось мира"""
    R={'Z':Matrix(),'X':Matrix.Rotation(math.pi/2,4,'Y'),'-X':Matrix.Rotation(-math.pi/2,4,'Y'),'-Y':Matrix.Rotation(math.pi/2,4,'X'),'Y':Matrix.Rotation(-math.pi/2,4,'X'),'-Z':Matrix.Rotation(math.pi,4,'X')}[axis]
    o.matrix_world=Matrix.Translation(loc)@R@Matrix.Rotation(spin,4,'Z'); return o
def ext(name,loops,t,m,bev=.03,res=2,z0=0):
    """вытягивание контура с отверстиями; фаска настоящая. Низ на z0"""
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=max(t/2-bev,.001); cu.bevel_depth=bev; cu.bevel_resolution=res; cu.offset=-bev
    for L in loops:
        s=cu.splines.new('POLY'); s.points.add(len(L)-1); s.use_cyclic_u=True
        for p,q in zip(s.points,L): p.co=(q[0],q[1],0,1)
    o=link(bpy.data.objects.new(name,cu)); cu.materials.append(m); dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
    me.transform(Matrix.Translation((0,0,z0+t/2))); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(32))
    if not me.materials: me.materials.append(m)
    o=link(bpy.data.objects.new(name,me)); o.modifiers.new('w','WEIGHTED_NORMAL').keep_sharp=True; return o
def circ(r,n=64,c=(0,0),a0=0): return [(c[0]+r*math.cos(a0+T*i/n),c[1]+r*math.sin(a0+T*i/n)) for i in range(n)]
def rpoly(P_,rad,seg=8):
    """замкнутый многоугольник со скруглением углов"""
    o=[]; n=len(P_); rad=rad if isinstance(rad,(list,tuple)) else [rad]*n
    for i in range(n):
        a,b,c=(np.array(P_[j%n],float) for j in (i-1,i,i+1)); u=(a-b)/np.linalg.norm(a-b); v=(c-b)/np.linalg.norm(c-b); an=math.acos(np.clip(u@v,-1,1)); r=rad[i]
        d=min(r/math.tan(an/2),np.linalg.norm(a-b)*.49,np.linalg.norm(c-b)*.49); r=d*math.tan(an/2); ce=b+(u+v)/np.linalg.norm(u+v)*r/math.sin(an/2); p,q=b+u*d,b+v*d
        a0=math.atan2(*(p-ce)[::-1]); a1=math.atan2(*(q-ce)[::-1]); da=(a1-a0+math.pi)%T-math.pi
        o+=[(ce[0]+r*math.cos(a0+da*k/seg),ce[1]+r*math.sin(a0+da*k/seg)) for k in range(seg+1)]
    return o
def lz(name,prof,m,loc=(0,0,0),axis='Z',n=96,rad=0,sharp=38):
    o=lathe(name,fil(prof,rad,5) if rad else prof,m,n=n); o.data.set_sharp_from_angle(angle=math.radians(sharp)); return place(o,loc,axis)
def bx(name,size,loc,m,bev=.05,seg=3,rot=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); 
    for v in bm.verts: v.co=Vector((v.co.x*size[0],v.co.y*size[1],v.co.z*size[2]))
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(size)*.45),segments=seg,profile=.5,affect='EDGES')
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=link(bpy.data.objects.new(name,me)); o.modifiers.new('w','WEIGHTED_NORMAL'); o.location=loc
    if rot: o.rotation_euler=rot
    return o
def inst(o,name=None):
    q=link(bpy.data.objects.new(name or o.name,o.data)); q.matrix_world=o.matrix_world.copy()
    for md in o.modifiers: k=q.modifiers.new(md.name,md.type); 
    return q
def wires(name,paths,r,m,res=2):
    """много проводков одним объектом"""
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=res; cu.use_fill_caps=True
    for pts,cyc in paths:
        s=cu.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u=cyc; s.use_smooth=True
        for p,q in zip(s.points,pts): p.co=(*q,1)
    cu.materials.append(m); return link(bpy.data.objects.new(name,cu))
# ---------- зубья
def involute(r,z,al=20,add=1.0,ded=1.22,npt=7,back=.03):
    """контур колеса с эвольвентным профилем; r — делительный радиус"""
    m=2*r/z; rb=r*math.cos(math.radians(al)); ra=r+add*m; rf=r-ded*m; inv=lambda a: math.tan(a)-a
    half=math.pi/2/z-back/r; a0=inv(math.radians(al)); fl=[]
    for q in np.linspace(max(rb,rf+.12*m),ra,npt):
        a=math.acos(min(1,rb/q)); fl.append((q,half+a0-inv(a)))
    o=[]
    for i in range(z):
        c=T*i/z; w=fl[0][1]; gap=math.pi/z
        o+=[(rf,c-gap),(rf,c-w-.16*(gap-w)*1.0-.0),(rf+.10*m,c-w-.03*(gap-w))]+[(q,c-t) for q,t in fl]+[(q,c+t) for q,t in fl[::-1]]+[(rf+.10*m,c+w+.03*(gap-w)),(rf,c+w+.16*(gap-w))]
    return [(q*math.cos(t),q*math.sin(t)) for q,t in o]
def hgear(name,r,z,t,m,helix=0,bore=.5,web=None,holes=0,hub=None,mw=None,z0=0,ch=.05):
    """косозубое колесо: венец + диск с окнами + ступица"""
    C=np.array(involute(r,z)); mod=2*r/z; ri=bore if web is None else web[0]; k=len(C); vs=[];fs=[]
    lay=[(0,1-ch/r),(ch,1)]+[(h,1) for h in np.linspace(ch,t-ch,9)[1:-1]]+[(t-ch,1),(t,1-ch/r)]
    for h,s in lay:
        a=math.tan(math.radians(helix))*(h-t/2)/r; c,sn=math.cos(a),math.sin(a); vs+=[(s*(x*c-y*sn),s*(x*sn+y*c),h) for x,y in C]
    for j in range(len(lay)-1):
        for i in range(k): q=(i+1)%k; fs.append((j*k+i,j*k+q,(j+1)*k+q,(j+1)*k+i))
    nb=len(vs); th=[math.atan2(y,x) for x,y in C]                     # торцы: к внутренней окружности
    for h,j in ((0,0),(t,len(lay)-1)):
        a=math.tan(math.radians(helix))*(h-t/2)/r; b=len(vs); vs+=[(ri*math.cos(q+a),ri*math.sin(q+a),h) for q in th]
        for i in range(k): q=(i+1)%k; f=(j*k+i,j*k+q,b+q,b+i); fs.append(f if h else f[::-1])
    for i in range(k): q=(i+1)%k; fs.append((nb+i,nb+q,nb+k+q,nb+k+i))
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(m)
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(30)); o=link(bpy.data.objects.new(name,me)); out=[o]
    if web:
        rw,tw=web; hr=hub[0] if hub else bore+.4; loops=[circ(rw+.02,128),circ(bore,48)]
        if holes: rm=(rw+hr)/2; rh=(rw-hr)*.34; loops+=[circ(rh,40,(rm*math.cos(T*i/holes),rm*math.sin(T*i/holes))) for i in range(holes)]
        out.append(ext(name+'_web',loops,tw,mw or m,.04,z0=(t-tw)/2))
        if hub: out.append(ext(name+'_hub',[circ(hub[0],72),circ(bore,48)],hub[1],mw or m,.06,z0=(t-hub[1])/2))
    for q in out: q.data.transform(Matrix.Translation((0,0,z0)))
    return out
def bevel_gear(name,rp,z,face,cone,m,bore,back=.7,ch=1):
    """прямозубая коническая: вершина конуса в (0,0,0), ось Z вниз от вершины. cone — угол делит. конуса"""
    th=math.radians(cone); C=np.array(involute(rp/math.cos(th),max(3,int(round(z/math.cos(th))))))  # эквивалентное колесо
    A=rp/math.sin(th); mod=2*rp/z; prof=[]; npt=9; rv=rp/math.cos(th); base=[(math.hypot(x,y)-rv,math.atan2(y,x)*1.0) for x,y in C]; per=len(C)//int(round(z/math.cos(th))); tooth=[(d,(a+math.pi)%T-math.pi) for d,a in base[:per]]
    vs=[];fs=[]; N=per*z; lv=np.linspace(0,1,6); k=N
    for u in lv:
        A1=A-face*u; s=A1/A
        for i in range(z):
            c=T*i/z
            for d,a in tooth:
                an=c+a*(rv/rp); dd=d*s                                   # высота зуба убывает к вершине
                r=(A1*math.sin(th)+dd*math.cos(th)); h=-(A1*math.cos(th)-dd*math.sin(th)); vs.append((r*math.cos(an),r*math.sin(an),h))
    for j in range(len(lv)-1):
        for i in range(k): q=(i+1)%k; fs.append((j*k+i,j*k+q,(j+1)*k+q,(j+1)*k+i))
    A2=A-face; zi=-(A2*math.cos(th))-.02; zo=-(A*math.cos(th))-back
    for j,(rr,zz) in ((0,(rp-mod*1.6,zo)),(len(lv)-1,(max(bore,A2*math.sin(th)-mod*2.2),zi-mod*.8))):
        b=len(vs); vs+=[(rr*math.cos(math.atan2(vs[j*k+i][1],vs[j*k+i][0])),rr*math.sin(math.atan2(vs[j*k+i][1],vs[j*k+i][0])),zz) for i in range(k)]; b2=len(vs); vs+=[(bore*x/math.hypot(x,y),bore*y/math.hypot(x,y),zz) for x,y,_ in vs[b:b2]]
        for i in range(k): q=(i+1)%k; fs+=[(j*k+i,j*k+q,b+q,b+i),(b+i,b+q,b2+q,b2+i)]
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(m)
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(28)); return link(bpy.data.objects.new(name,me))
def ring_gear(name,r,z,ro,t,m,z0=0):
    C=involute(r,z,add=1.15,ded=.95,back=-.02); return ext(name,[circ(ro,160),C[::-1]],t,m,.03,z0=z0)
# ---------- покупные изделия
def bearing(name,ri,ro,w,mats,loc,axis='Z',balls=9,shield=False):
    """шариковый подшипник: два кольца с дорожкой, шарики, сепаратор"""
    st,br,dk=mats; g=(ro-ri); rm=(ri+ro)/2; b=g*.29; out=[]
    out.append(lathe(name+'_o',fil([(ro,-w/2),(ro,w/2),(ro-g*.24,w/2),(ro-g*.24,b*.75),(ro-g*.16,0),(ro-g*.24,-b*.75),(ro-g*.24,-w/2),(ro,-w/2)],.03,3),st,n=96))
    out.append(lathe(name+'_i',fil([(ri,-w/2),(ri+g*.24,-w/2),(ri+g*.24,-b*.75),(ri+g*.16,0),(ri+g*.24,b*.75),(ri+g*.24,w/2),(ri,w/2),(ri,-w/2)],.03,3),st,n=96))
    if shield: out.append(lz(name+'_s',[(ri+g*.27,0),(ro-g*.26,0)],dk)); out[-1].data.transform(Matrix.Translation((0,0,w*.42))); q=lz(name+'_s2',[(ri+g*.27,0),(ro-g*.26,0)],dk); q.data.transform(Matrix.Translation((0,0,-w*.42))); out.append(q)
    else:
        for i in range(balls):
            bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=b); me=bpy.data.meshes.new('ball'); bm.to_mesh(me); bm.free(); me.materials.append(st); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.transform(Matrix.Translation((rm*math.cos(T*i/balls),rm*math.sin(T*i/balls),0))); out.append(link(bpy.data.objects.new(name+'_b',me)))
        out.append(lathe(name+'_c',fil([(rm-g*.13,b*.35),(rm-g*.13,b*.62),(rm+g*.13,b*.62),(rm+g*.13,b*.35)],.01,2),br,n=64))
    for o in out:
        if o.data.polygons and not o.name.startswith(name+'_b'): o.data.set_sharp_from_angle(angle=math.radians(35))
        place(o,loc,axis)
    return out
_sc={}
def screw(kind,r,L,loc,axis,m,spin=0):
    """винт: pan — крест PH, hex — шестигранник с фланцем, soc — внутренний шестигранник. axis — куда смотрит головка"""
    key=(kind,r,L,m.name)
    if key not in _sc:
        rh=r*(1.95 if kind!='soc' else 1.65); hh=r*(1.25 if kind!='soc' else 1.8); parts=[]
        if kind=='pan':
            cr=[]                                                         # крестовой шлиц — настоящее отверстие
            w,l=r*.24,r*1.12
            cr=[(w,w),(w,l),(-w,l),(-w,w),(-l,w),(-l,-w),(-w,-w),(-w,-l),(w,-l),(w,-w),(l,-w),(l,w)][::-1]
            a=ext('scr',[circ(rh,40),cr],hh*.75,m,r*.18,3); b=lathe('scr',fil([(0,0),(rh,0),(rh,hh*.3),(rh*.9,hh*.32),(0,hh*.12)],r*.05,3),m,n=40); parts=[a,b]
            bm=bmesh.new(); bm.from_mesh(a.data)
            for v in bm.verts:                                            # сферическая шляпка
                q=min(1,math.hypot(v.co.x,v.co.y)/rh); 
                if v.co.z>hh*.3: v.co.z=hh*(.30+.70*math.sqrt(max(0,1-(q*.93)**2)))
            bm.to_mesh(a.data); bm.free()
        elif kind=='hex':
            a=ext('scr',[rpoly([(rh*.95*math.cos(T*i/6),rh*.95*math.sin(T*i/6)) for i in range(6)],r*.12,3)],hh*1.1,m,r*.13,2,z0=r*.22); b=lathe('scr',fil([(0,0),(rh*1.22,0),(rh*1.18,r*.24),(0,r*.26)],r*.06,3),m,n=48); parts=[a,b]
        else:
            hx=[(r*.95*math.cos(T*i/6),r*.95*math.sin(T*i/6)) for i in range(6)][::-1]; a=ext('scr',[circ(rh,48),hx],hh,m,r*.14,3); b=lathe('scr',[(0,hh*.35),(r*1.0,hh*.35)],m,n=24); parts=[a,b]
        pr=[(0,-L)]; p=r*.42; n=int((L-r*.6)/p); pr.append((r*.7,-L))
        for i in range(n): z=-L+p*i; pr+=[(r*.84,z+.02),(r*1.0,z+p*.42),(r*1.0,z+p*.55),(r*.84,z+p*.95)]
        pr+=[(r*.9,0)]; parts.append(lathe('scr',pr,m,n=24)); parts[-1].data.set_sharp_from_angle(angle=math.radians(25))
        bm=bmesh.new(); 
        for q in parts: bm.from_mesh(q.data); bpy.data.objects.remove(q)
        me=bpy.data.meshes.new('scr'); bm.to_mesh(me); bm.free(); me.materials.append(m)
        for pg in me.polygons: pg.material_index=0
        _sc[key]=me
    return place(link(bpy.data.objects.new('screw',_sc[key])),loc,axis,spin)
def nut(r,loc,axis,m,t=None):
    o=ext('nut',[rpoly([(r*1.95*math.cos(T*i/6),r*1.95*math.sin(T*i/6)) for i in range(6)],r*.1,2),circ(r*.98,24)],t or r*1.6,m,r*.14,2); return place(o,loc,axis)
def washer(r,loc,axis,m,k=2.2): return place(ext('washer',[circ(r*k,48),circ(r*1.08,24)],r*.3,m,.015,1),loc,axis)
