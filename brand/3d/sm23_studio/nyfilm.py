"""«Последние 10 секунд», чистовая сборка. python3 nyfilm.py snd OUT.wav | frames ПАПКА КАДР[,..] | make OUT.mp4
Сетка 0,6 с: склейки и смена цифр попадают в тиканье."""
import sys,os,subprocess,numpy as np,cv2
cv2.setNumThreads(2)
D=os.path.dirname(os.path.abspath(__file__)); W0=os.path.dirname(D); N_=W0+'/nyb'; X=W0+'/sfx/'; F=24
S=[('a',1.8),('cs1',3.6,.20),('b',1.8),('cs2',3.0,.35),('c',1.2),('cs3',3.0,.95),('d',2.7),('cs4',3.6,.1),('e',3.6)]
CLIP={'cs1':N_+'/cs1.mp4','cs2':N_+'/cs2b.mp4','cs3':N_+'/cs3.mp4','cs4':N_+'/cs4b.mp4'}
T0={};t=0
for q in S: T0[q[0]]=t; t+=q[1]
T=round(t,3); B=.6; BIG=None
DIG={'a':[(0,10)],'b':[(0,9),(.6,8),(1.2,7)],'c':[(0,6),(.6,5)],'d':[(0,3),(.6,2),(1.2,1),(1.8,0)],'e':[(0,0)]}
ZO={'a':(1.0,1.045),'b':(1.0,1.03),'c':(1.0,1.03),'d':(1.0,1.05),'e':(1.0,1.045)}
SWN={'a':2,'b':1,'c':4,'d':2,'e':3}
ez=lambda x:(lambda c:c*c*(3-2*c))(min(1,max(0,x)))
# ---------- звук
def sound(out):
    from scipy.io import wavfile
    from scipy.signal import butter,sosfilt,fftconvolve
    R=48000; n=int(R*T); dry=np.zeros((n,2)); mus=np.zeros((n,2)); wet=np.zeros((n,2)); g=np.random.default_rng(5); q=lambda l:np.arange(int(l*R))/R; hz=lambda k:440*2**((k-69)/12)
    def add(b,x,a,v,p=.5):
        i=int(a*R); x=x[:max(0,n-i)]
        if len(x)==0: return
        if x.ndim==1: x=x[:,None]*np.array([np.cos(p*np.pi/2),np.sin(p*np.pi/2)])*1.41
        b[i:i+len(x)]+=x*v
    def fx(name,a,v,s=0,l=None,fi=.005,fo=.08,rv=.15,lp=None,hp=None):
        r,x=wavfile.read(X+name+'.wav'); x=x.astype(float)/32768; x=x[int(s*R):][:int((l or 99)*R)].copy(); m=len(x); e=np.minimum(1,np.arange(m)/(fi*R+1))*np.minimum(1,(m-np.arange(m))/(fo*R+1)); x*=e[:,None]
        if lp: x=sosfilt(butter(2,lp,'low',fs=R,output='sos'),x,axis=0)
        if hp: x=sosfilt(butter(2,hp,'high',fs=R,output='sos'),x,axis=0)
        add(dry,x,a,v); add(wet,x,a,v*rv)
    def piano(k,a,v,l=3.2,p=.5):
        t=q(l); f=hz(k); x=sum((1/h**1.55)*np.sin(2*np.pi*f*h*np.sqrt(1+.0004*h*h)*t+h)*np.exp(-t*(1.0+.55*h)*(f/260)**.35) for h in range(1,9))*np.minimum(1,t/.004)*np.clip((l-t)/.3,0,1)
        add(mus,x,a,v,p); add(wet,x,a,v*.9,p)
    def strings(ks,a,l,v,at=.7,re=.8,br=1500):
        t=q(l); e=np.clip(t/at,0,1)**1.4*np.clip((l-t)/re,0,1)
        for i,k in enumerate(ks):
            for j,d in enumerate((-.0035,.0,.0032)):
                vb=1+.0018*np.sin(2*np.pi*(4.7+.3*i)*t+i+j)*np.clip(t/1.2,0,1); ph=2*np.pi*np.cumsum(hz(k)*(1+d)*vb)/R; x=sum(np.sin(h*ph+h*i)/h**1.25 for h in range(1,9)); x=sosfilt(butter(2,br,'low',fs=R,output='sos'),x)*e; add(mus,x,a,v*(1.2 if j==1 else .8),.5+(.33*(j-1))); add(wet,x,a,v*.5,.5-(.33*(j-1)))
    def sub(k,a,l,v): t=q(l); add(mus,np.sin(2*np.pi*hz(k)*t)*np.clip(t/.03,0,1)*np.exp(-t*.7)*np.clip((l-t)/.3,0,1),a,v)
    z=T0['d']+1.8; m=T0['cs4']
    # тиканье: настоящие часы, каждые 0,6 с до нуля
    r,ck=wavfile.read(X+'clock.wav'); ck=ck.astype(float)/32768; k0=[0.0,1.0]
    pk=[i for i in range(1,len(ck)-1)]; en=np.abs(ck).max(1); o=[];i=0
    while i<len(en) and len(o)<6:
        j=np.argmax(en[i:]>.25)+i
        if en[j]<=.25: break
        o.append(max(0,j-int(.004*R))); i=j+int(.6*R)
    for i in range(int(round(z/B))+1):
        a=i*B; c=ck[o[i%len(o)]:][:int(.22*R)].copy(); c*=np.clip((len(c)-np.arange(len(c)))/(.08*R),0,1)[:,None]; big=any(abs(a-x)<B/2 for x in BIG) if BIG else any(abs(a-(T0[s]+x[0]))<.01 for s in 'abcd' for x in DIG[s]); v=.60 if big else .30; v*=.8+.4*min(1,a/z)
        add(dry,c,a+.0,v); add(wet,c,a,v*.35)
    # музыка: ожидание в ре миноре, полночь в ре мажоре
    d_=T0['d']; g_=[(0,(50,57,62),38),(T0['cs1']+1.8,(46,53,58,62),34),(T0['cs2'],(43,50,58,62),31),(T0['c'],(45,52,57,61),33),(T0['cs3'],(50,57,62,65),38),(d_,(45,52,57,61,64,67),33)]
    for i_,(a,c,b) in enumerate(g_):
        l=(g_[i_+1][0]-a) if i_<5 else z-a+.12
        strings(c,a,l+.5 if a<d_ else l,.010+.0055*a/15,.9,.8 if a<d_ else .10,900+90*a); sub(b,a,min(l,3),.085)
    for i,k in enumerate((74,69,65,69, 74,69,65,69, 74,70,65,70, 74,70,67,70, 74,70,67,73, 74,69,65,69,77, 76,73,69,76,79)):
        a=1.8+i*.45 if False else (3+i)*B*.8
        if a<z-.25: piano(k,a,.030+.018*a/z,2.6,.35+.3*(i%2))
    fx('riser',z-4.12,.55,0,4.2,.3,.05,.2)
    for s in ('cs1','b','cs2','c','cs3','d'): fx('boom',T0[s]-.01,.10,0,1.6,.004,.8,.1,lp=160)
    fx('boom',0.25,.22,0,2.5,.02,1,.2,lp=200)
    # действие в кадре
    fx('pour',T0['cs1']+.05,1.5,.9,3.4,.25,.4,.12,hp=160);
    fx('match',T0['cs2']+.02,.20,0,1.7,.004,.5,.2)
    # полночь
    fx('boom',m-.01,.62,0,3.4,.004,1,.25); fx('clink',m+CL,.95,.0,.8,.004,.2,.5); fx('clink',m+CL+.09,.5,2.25,.7,.004,.2,.5); fx('fw',m+.05,.55,1.2,T-m-.1,.05,1.6,.25,lp=5200); fx('spark',m,.55,8,3.6,.1,.4,.1,hp=1500)
    for a,l,c,b in ((m,1.9,(50,57,62,66,69,74),38),(m+1.8,1.9,(47,54,62,66,71,74),35),(m+3.6,1.9,(43,50,59,62,67,74),31),(m+5.4,T-m-5.35,(50,57,62,66,69,78),38)):
        strings(c,a,l+.5 if a<T-3 else l,.017,.12 if a==m else .5,.8,3400); sub(b,a,2.2,.14)
    for i,(d,k) in enumerate(((0,74),(0,78),(0,81),(.45,81),(.9,86),(1.35,85),(1.8,83),(2.25,78),(2.7,81),(3.15,78),(3.6,79),(4.05,83),(4.5,86),(4.95,85),(5.4,86),(5.4,90),(5.4,93))):
        if m+d<T-.3: piano(k,m+d,.062 if d in(0,5.4) else .052,3.4,.3+.4*(i%2)); piano(k-12,m+d,.03,3.4,.5)
    ir=g.normal(size=(int(2.6*R),2))*(np.exp(-np.arange(int(2.6*R))/R*2.6))[:,None]; ir=sosfilt(butter(2,[220,6500],'band',fs=R,output='sos'),ir,axis=0); rv=np.stack([fftconvolve(wet[:,c],ir[:,c])[:n] for c in (0,1)],1)*.020
    # тишина на 00:00
    tm=np.arange(n)/R; gate=np.where((tm>z+.16)&(tm<m-.004),np.clip(1-(tm-z-.16)/.22,.0,1),1); mus*=gate[:,None]; rv*=np.where((tm>z+.16)&(tm<m-.004),np.clip(1-(tm-z-.16)/.45,.12,1),1)[:,None]
    o=dry+mus+rv; o*=np.clip((T-tm)/1.3,0,1)[:,None]**1.3; o=sosfilt(butter(2,28,'high',fs=R,output='sos'),o,axis=0); o=np.tanh(o/np.percentile(np.abs(o),99.9)*1.0)*.8; wavfile.write(out,R,(o*32767).astype(np.int16)); print('звук',T)
CL=float(os.environ.get('CLINK','1.30'))   # момент касания бокалов в сцене
# ---------- картинка
_E={}
def rd(s,k):
    if (s,k) not in _E:
        import bpy
        i=bpy.data.images.load(f'{N_}/L/{s}/{k}.exr'); w,h=i.size; a=np.empty(w*h*4,np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); _E[s,k]=np.minimum(a.reshape(h,w,4)[::-1,:,2::-1],30).copy()
    return _E[s,k]
def zoom(a,z):
    h,w=a.shape[:2]; q=1080/w*z; M=np.float64([[q,0,540-q*w/2],[0,q,960-q*h/2]])*2; M[:,2]+=.5
    return np.maximum(cv2.resize(cv2.warpAffine(a,M,(2160,3840),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT),(1080,1920),interpolation=cv2.INTER_AREA),0)
_o=[]
def tone(b,ex=.45):   # AgX, как в тестовых кадрах
    if not _o:
        import bpy; c=PyOCIO(); _o.append(c)
    return _o[0](b*2**ex)
def PyOCIO():
    import bpy,tempfile
    sc=bpy.context.scene; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=0; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; im=bpy.data.images.new('o',1080,1920,float_buffer=True); im.colorspace_settings.name='Linear Rec.709'; p=tempfile.mktemp(suffix='.png')
    def f(b):
        im.pixels.foreach_set(np.dstack([b[::-1,:,::-1],np.ones((1920,1080),np.float32)]).astype(np.float32).ravel()); im.update(); im.save_render(p,scene=sc); return cv2.imread(p)
    return f
def shot(s,f,n):
    t=f/F; u=f/max(1,n-1)
    if s=='w': return cv2.resize(cv2.imread(f'{N_}/Q/w/f{f:04d}.png'),(1080,1920),interpolation=cv2.INTER_LANCZOS4)
    b,on,ro=1.0,1.0,1.0
    if s=='a': b=.10+.90*ez((t-.35)/1.2); on=(.75+.25*ez(t/.15))*(1-.45*(.12<t<.17)); ro=ez((t-.3)/.5)
    a=rd(s,'base')*b+rd(s,'ring')*ro
    dg=[d for a_,d in DIG[s] if t>=a_-1e-6][-1]; a=a+rd(s,f'd{dg}')*on
    m=SWN[s]; p=-.7+u*(m-1+1.4) if s!='a' else -.9+u*(m+.3)
    for k in range(m):
        d=abs(p-k); g=np.cos(min(d,1.5)/1.5*np.pi/2)**2*(.22 if s=='b' else .8)
        if g>0: a=a+rd(s,f'sw{k}')*g*b
    if s=='b':   # отражение лампы на столе справа, комбайна не касается
        h,w=a.shape[:2]; Y,X=np.mgrid[0:h,0:w].astype(np.float32); g=np.clip((X/w-.80)/.07,0,1)*np.clip((Y/h-.58)/.07,0,1); l=a.max(2); a=a*(1-g*(1-np.minimum(1,.055/np.maximum(l,1e-4))))[...,None]
    z0,z1=ZO[s]; return tone(zoom(a.astype(np.float32),z0+(z1-z0)*u),EX.get(s,.45))
EX={'a':.35,'b':.30,'c':.30,'d':.30,'e':.40}
_C={}
def clip(s,f,off):
    if s not in _C: _C[s]=(cv2.VideoCapture(CLIP[s]),[])
    c,L=_C[s]; i=min(int(round(off*F))+f,96)
    while len(L)<=i:
        ok,im=c.read()
        if not ok: break
        L.append(im)
    im=cv2.resize(L[min(i,len(L)-1)],(1080,1920),interpolation=cv2.INTER_LANCZOS4); return cv2.addWeighted(im,1.35,cv2.GaussianBlur(im,(0,0),1.6),-.35,0)
def text(im,s,t):
    sys.path.insert(0,'/home/user/Ataria/brand/3d/sm23_studio'); import montazh as m
    IV,GO=(246,240,230,255),(236,208,160,255)
    if s=='a': a=ez((t-.45)/.4); m.over(im,m.line('До Нового года',74,3,IV),540,140,a); m.over(im,m.line('10 секунд',74,3,GO),540,235,a)
    if s=='e':
        m.over(im,m.logo(500),540,300,ez((t-.45)/.7)); m.over(im,m.line('С Новым годом!',70,3,GO),540,430,ez((t-.95)/.7)); m.over(im,m.line('Создано с помощью ИИ',28,1,(214,210,204,255)),540,1560,.8*ez((t-.95)/.7))
    return im
def frame(i):
    t=i/F
    for q in S:
        a=T0[q[0]]; i0=int(round(a*F)); n=int(round((a+q[1])*F))-i0
        if i0<=i<i0+n: break
    s=q[0]; f=i-i0; im=clip(s,f,q[2]) if s in CLIP else shot(s,f,n); im=text(im,s,f/F)
    e=1-ez((t-(T-.55))/.5); g=np.random.default_rng(i).normal(0,1.5,(1920,1080,1)).astype(np.float32); return np.clip((im.astype(np.float32)+g)*e,0,255).astype(np.uint8)
def main():
    A=sys.argv
    if A[1]=='snd': sound(A[2])
    elif A[1]=='frames':
        os.makedirs(A[2],exist_ok=True)
        for i in map(int,A[3].split(',')): cv2.imwrite(f'{A[2]}/{i:04d}.png',frame(i))
    elif A[1]=='part':
        os.makedirs(A[2],exist_ok=True)
        for i in range(int(A[3]),min(int(A[4]),int(round(T*F)))): cv2.imwrite(f'{A[2]}/{i:04d}.jpg',frame(i),[1,98])
    elif A[1]=='join': subprocess.run(['ffmpeg','-y','-v','error','-framerate','24','-i',A[2]+'/%04d.jpg','-i',A[3],'-c:v','libx264','-preset','slow','-crf','17','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv','-af',A[5],'-ar','48000','-c:a','aac','-b:a','256k','-shortest','-movflags','+faststart',A[4]],check=True)
if __name__=='__main__': main()
