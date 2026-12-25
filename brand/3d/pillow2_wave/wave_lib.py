# ATARIA pillow No.2 "Wave": 60 x 35 cm, rollers 11 and 9 cm (owner). One solid block, navy piping only on the two end contours, white zip along the flat bottom.
import sys,os,numpy as np,math; D=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,D+'../pillow1'); from pillow_lib import *
W,L,HB,HF,HD=35.0,60.0,11.0,9.0,7.0
def profile(n=420,ins=0.):                                 # closed outline (y,z), back roller at +y; ins = inset in cm
    y=np.linspace(-W/2,W/2,1200); g=lambda c,s:np.exp(-np.abs((y-c)/s)**2.3)
    base=HD+(HB-HD)*g(9.3,7.6)+(HF-HD)*g(-10.8,6.0)
    e=np.minimum(W/2-y,y+W/2); R=np.where(y>0,5.2,4.4); base=base-R*(1-np.sqrt(np.clip(1-(1-np.clip(e/R,0,1))**2.3,0,1)))      # rounded long sides
    side=np.where(y>0,1.,-1.); t=np.linspace(0,np.pi/2,40); rb=1.3
    top=np.c_[y,base]; bot=np.vstack([np.c_[W/2-rb+rb*np.cos(t),rb-rb*np.sin(t)],np.c_[-W/2+rb-rb*np.sin(t),rb-rb*np.cos(t)]])
    P=np.vstack([top,bot,top[:1]]); s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; q=np.linspace(0,s[-1],n,endpoint=False); P=np.c_[np.interp(q,s,P[:,0]),np.interp(q,s,P[:,1])]
    for _ in range(6): P=.5*P+.25*(np.roll(P,1,0)+np.roll(P,-1,0))
    if ins:
        T=np.roll(P,-1,0)-np.roll(P,1,0); N_=np.c_[T[:,1],-T[:,0]]; N_/=np.linalg.norm(N_,axis=1,keepdims=True); c=P.mean(0); N_*=np.sign((N_*(P-c)).sum(1).mean()); P=P-N_*ins
    return P,q
def solid(name,shrink=0.):
    r=.75; X=np.linspace(-L/2+r,L/2-r,240); a=np.linspace(0,np.pi/2,8)[1:]; rows=[(x,0.) for x in X]; rows=[(-L/2+r-r*np.sin(t),r*(1-np.cos(t))) for t in a[::-1]]+rows+[(L/2-r+r*np.sin(t),r*(1-np.cos(t))) for t in a]
    P0,q=profile(); n=len(q); v=[];u=[];cap=[]; k=1-shrink/L*2
    for x,i in rows: p,_=profile(ins=i+shrink); v.append(np.c_[np.full(n,x*k),p]); u.append(np.c_[np.full(n,x),q]); cap.append(np.zeros(n))
    m=len(rows); f=[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(m-1) for i in range(n)]; V=np.vstack(v); U=np.vstack(u); C=np.concatenate(cap)
    F=list(f); base=len(V); extra=[];eu=[]
    for sg,j in((-1,0),(1,m-1)):                           # flat end walls as shrinking rings
        ring0=V[j*n:(j+1)*n]; c=np.array([ring0[0,0],0,4.4]); prev=np.arange(j*n,(j+1)*n)
        for w in np.r_[.992,np.linspace(.93,.05,13),0.]:
            p=c+(ring0-c)*w; idx=np.arange(n)+base+len(extra)*n; extra.append(p); 
            for i in range(n):
                a_,b_,c_,d_=prev[i],prev[(i+1)%n],idx[(i+1)%n],idx[i]; F.append((a_,b_,c_,d_) if sg<0 else (a_,d_,c_,b_))
            prev=idx
    E=np.vstack(extra); V=np.vstack([V,E]); U=np.vstack([U,E[:,1:]]); C=np.r_[C,np.ones(len(E))]
    V[:,2]-=5; me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],F); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    for k_,d in(('ux',U[:,0]),('uy',U[:,1]),('cap',C)): me.attributes.new(k_,'FLOAT','POINT').data.foreach_set('value',d.astype(np.float32))
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); return o
def mat_knit():
    m=bpy.data.materials.new('knit'); m.use_nodes=True; t=m.node_tree; Lk=t.links.new; p=t.nodes['Principled BSDF']; p.inputs['Roughness'].default_value=.86; p.inputs['Sheen Weight'].default_value=.3; M=lambda *a:math_(t,*a)
    A=lambda k:N(t,'ShaderNodeAttribute',attribute_name=k).outputs['Fac']; x,y,cap=A('ux'),A('uy'),A('cap')
    def dots(pt): 
        q=lambda c:M('ABSOLUTE',M('SINE',M('MULTIPLY',c,math.pi/(pt*1.414)))); return M('POWER',M('MULTIPLY',q(M('ADD',x,y)),q(M('SUBTRACT',x,y))),.6)
    big,small=dots(.72),dots(.52); h=M('ADD',M('MULTIPLY',M('MULTIPLY',big,M('SUBTRACT',1.0,cap)),.075),M('MULTIPLY',M('MULTIPLY',small,cap),.028))
    # woven tone-on-tone wing emblems, scattered
    im=bpy.data.images.load(D+'../../photos/pillow2_wave/model3d/_src/motif_mask.png'); co=N(t,'ShaderNodeCombineXYZ'); per=(19.0,14.5); uo=M('ADD',M('DIVIDE',x,per[0]),.27); vo=M('ADD',M('DIVIDE',y,per[1]),.35); sh=M('MULTIPLY',M('FLOOR',vo),.43); fr=lambda a,k,s:M('ADD',M('MULTIPLY',M('SUBTRACT',M('FRACT',a),.5),s/k),.5)
    Lk(fr(M('ADD',uo,sh),3.6,per[0]),co.inputs[0]); Lk(fr(vo,3.6,per[1]),co.inputs[1]); tx=N(t,'ShaderNodeTexImage'); tx.image=im; tx.extension='CLIP'; im.colorspace_settings.name='Non-Color'; Lk(co.outputs[0],tx.inputs[0]); mk=tx.outputs['Color']; bw=N(t,'ShaderNodeRGBToBW'); Lk(mk,bw.inputs[0]); mk=bw.outputs[0]
    h=M('ADD',M('MULTIPLY',h,M('SUBTRACT',1.0,M('MULTIPLY',mk,.85))),M('MULTIPLY',mk,.05))
    ob=N(t,'ShaderNodeSeparateXYZ'); tc=N(t,'ShaderNodeTexCoord'); Lk(tc.outputs['Object'],ob.inputs[0]); down=M('LESS_THAN',ob.outputs[2],-4.75); zl=M('ABSOLUTE',ob.outputs[1]); line=M('MULTIPLY',down,M('SUBTRACT',1.0,M('MINIMUM',M('MULTIPLY',zl,3.0),1.0))); h=M('SUBTRACT',h,M('MULTIPLY',line,.12))
    b=N(t,'ShaderNodeBump',i_Strength=1.0,i_Distance=1.0); Lk(h,b.inputs['Height']); Lk(b.outputs[0],p.inputs['Normal'])
    c=N(t,'ShaderNodeMix',data_type='RGBA'); c.inputs[6].default_value=srgb('#dddbd7'); c.inputs[7].default_value=srgb('#c6c4c0'); Lk(M('MULTIPLY',mk,.7),c.inputs[0]); Lk(c.outputs[2],p.inputs['Base Color']); return m
def mat_foam(col):
    m=simple('foam',col,.8); t=m.node_tree; p=t.nodes['Principled BSDF']; n=N(t,'ShaderNodeTexNoise',i_Scale=14.0,i_Detail=6.0); t.links.new(N(t,'ShaderNodeTexCoord').outputs['Object'],n.inputs['Vector']); b=N(t,'ShaderNodeBump',i_Strength=.6,i_Distance=.05); t.links.new(n.outputs['Fac'],b.inputs['Height']); t.links.new(b.outputs[0],p.inputs['Normal']); p.inputs['Subsurface Weight'].default_value=.12; return m
def foam_butterfly():
    q=np.load(D+'../pillow1/foam/pillow1_mesh.npz'); v=q['v'].copy(); v[:,2]-=6; v=v*[.982,.978,.975]; me=bpy.data.meshes.new('foamb'); me.from_pydata(v.tolist(),[],q['f'].tolist()); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(mat_foam('#f3f1ea')); o=bpy.data.objects.new('foamb',me); bpy.context.collection.objects.link(o); return o
def wave():
    o=solid('wave'); o.data.materials.append(mat_knit()); navy=simple('navy','#151d33',.6); w=simple('zip','#f4f4f4',.45); met=simple('slider','#b9bcc2',.25); met.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1
    P,_=profile(); P=P-[0,5]
    keep=P[:,1]>-4.3; i0=np.where(~keep&np.roll(keep,-1))[0][0]+1; Q=np.roll(P,-i0,0)[:keep.sum()]       # piping: over the wave and down both vertical corners, none along the bottom
    for sg in(-1,1):
        cu=bpy.data.curves.new('pip','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.24; cu.bevel_resolution=4; cu.use_fill_caps=True; sp=cu.splines.new('POLY'); sp.points.add(len(Q)-1)
        for k,(y,z) in enumerate(Q): sp.points[k].co=(sg*(L/2-.08),y*.985,z*.975+.02,1)
        c=bpy.data.objects.new('pip',cu); bpy.context.collection.objects.link(c); cu.materials.append(navy); c.parent=o
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,-4.98)); z=bpy.context.object; z.scale=(55,.38,.16); z.data.materials.append(w); z.parent=o
    bpy.ops.mesh.primitive_cube_add(size=1,location=(-27.2,0,-5.08)); z=bpy.context.object; z.scale=(1.1,.42,.2); z.data.materials.append(met); z.parent=o
    return o
def foam_wave():
    o=solid('foamw',.45); o.data.materials.append(mat_foam('#ecd9a4')); return o
