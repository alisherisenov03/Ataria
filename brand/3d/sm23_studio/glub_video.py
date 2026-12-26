"""Образец движения камеры: та же траектория, только карта глубины. F=кадры, пишет D/NNNN.png"""
import re
s=open('takt12_film.py').read(); i=s.index("def zoom(a,z)"); exec(compile(s[:i],'t','exec'))
import kamera3d as K
for i in map(int,os.environ['FR'].split(',')):
    k,C,xy=cam2(i); s=RM; d,bg,fg=s.disp(k); h,w=d.shape; V,U=np.mgrid[0:h,0:w].astype(np.float32); U=(U+.5)*1080/w-.5; V=(V+.5)*1920/h-.5
    zs=np.zeros((1920,1080),np.float32)
    for dd,ct in ((bg,9.),(d,.045)):
        Z=1/dd; P=np.stack([(U-K.CX)/K.F*Z,(V-K.CY)/K.F*Z,Z],-1).astype(np.float32); p,z=s.proj(P,C); q=np.where(z>.16,1/np.maximum(z,.16),-1).astype(np.float32); zb=np.zeros((1920,1080),np.float32); t=np.full((1920,1080),-1,np.float32); K.raster(p[...,0].astype(np.float32),p[...,1].astype(np.float32),q,U,V,dd,zb,t.copy(),t.copy(),np.zeros(dd.shape,np.uint8),zb*0,t.copy(),t.copy(),ct); zs=np.maximum(zs,zb)
    g=np.clip(40+150*(np.log(np.maximum(zs,.2))-np.log(.45))/1.9,0,255); M=cv2.getPerspectiveTransform(np.float32([[0,0],[2,0],[2,2],[0,2]]),xy.astype(np.float32)); a=np.linspace(0,6.283,90); c=cv2.perspectiveTransform(np.float32([[(1+.9*np.cos(t),1+.9*np.sin(t)) for t in a]]),M)[0]; g=g.astype(np.uint8); cv2.fillPoly(g,[c.astype(np.int32)],235); cv2.polylines(g,[c.astype(np.int32)],True,20,7,16); cv2.imwrite('../v9/DV/%04d.png'%i,cv2.resize(g,(720,1280),interpolation=3))
