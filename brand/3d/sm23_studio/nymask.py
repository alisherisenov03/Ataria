"""Маска корпуса комбайна для сцены: python3 nymask.py p1 DIR  (белое = графитовый корпус, видимая часть)"""
import sys,os; A=sys.argv; sys.argv=['x','none']
import bpy
src=open(os.path.dirname(os.path.abspath(__file__))+'/nyp.py').read().replace('\nmain()\n','\n'); exec(src)
ny.build(); shallow(); Q.build(); flow(); G=set(bpy.data.materials[k] for k in ('graphite','m_icons','m_lock','m_logo')); done=set()
def flat():
    for m in bpy.data.materials:
        if m in done or not m.node_tree: continue
        N,K=m.node_tree.nodes,m.node_tree.links; o=[n for n in N if n.type=='OUTPUT_MATERIAL']
        if not o: continue
        e=N.new('ShaderNodeEmission'); v=1.0 if m in G else 0.0; e.inputs[0].default_value=(v,v,v,1); K.new(e.outputs[0],o[0].inputs[0]); done.add(m)
os.makedirs(A[2],exist_ok=True); scene.cfg(l.sc,540,6); y=l.sc.cycles; y.max_bounces=0; y.use_denoising=False; y.use_adaptive_sampling=False; R=l.sc.render; R.use_motion_blur=False; V_=l.sc.view_settings
for f in range(int(A[3]),int(A[4])):
    globals()[A[1]](f); flat(); V_.view_transform='Raw'; V_.look='None'; V_.exposure=0
    for q in bpy.data.objects:
        if q.type=='LIGHT': q.hide_render=True
    R.filepath=os.path.abspath(f'{A[2]}/f{f:04d}.png'); bpy.ops.render.render(write_still=True)
