# Pop-out circular badge: object breaks out of the top of a circle.
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

def gold_ring(size, cx, cy, r, w):
    """Gold ring with angular gradient."""
    yy, xx = np.mgrid[0:size[1], 0:size[0]]
    d = np.hypot(xx-cx, yy-cy); ang = np.arctan2(yy-cy, xx-cx)
    t = (np.sin(ang*2+0.6)+1)/2
    c1=np.array([150,108,48]); c2=np.array([246,226,166])
    col = c1[None,None,:]*(1-t[...,None]) + c2[None,None,:]*t[...,None]
    a = np.clip(w/2 - np.abs(d-r) + .5, 0, 1)*255
    out = np.dstack([col, a]).astype('uint8')
    return Image.fromarray(out, 'RGBA')

def disc(size, cx, cy, r, c_in, c_out):
    yy, xx = np.mgrid[0:size[1], 0:size[0]]
    d = np.hypot(xx-cx, yy-(cy-r*.35))/ (r*1.5)
    d = np.clip(d,0,1)[...,None]
    col = np.array(c_in)[None,None,:]*(1-d)+np.array(c_out)[None,None,:]*d
    a = np.clip(r - np.hypot(xx-cx,yy-cy)+.5,0,1)*255
    return Image.fromarray(np.dstack([col,a]).astype('uint8'),'RGBA')

def build(obj_path, out, R, dark, obj_w, obj_cy_off, tilt=0):
    S = 2*R + 260; W=S; H=S
    cx, cy = W//2, H - R - 60
    can = Image.new('RGBA',(W,H),(0,0,0,0))
    # disc shadow
    sh = Image.new('L',(W,H),0); ImageDraw.Draw(sh).ellipse([cx-R,cy-R+30,cx+R,cy+R+30],fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(40)); can.paste((0,0,0,255),(0,0),sh)
    if dark: dd = disc((W,H),cx,cy,R,(52,46,44),(10,9,9))
    else:    dd = disc((W,H),cx,cy,R,(255,253,249),(236,228,216))
    can = Image.alpha_composite(can, dd)
    can = Image.alpha_composite(can, gold_ring((W,H),cx,cy,R-int(R*.03),int(R*.05)))
    can = Image.alpha_composite(can, gold_ring((W,H),cx,cy,R-int(R*.13),max(2,int(R*.012))))
    # object
    o = Image.open(obj_path).convert('RGBA')
    if tilt: o = o.rotate(tilt, resample=Image.BICUBIC, expand=True)
    o = o.crop(o.getbbox()); oh = int(o.height*obj_w/o.width); o = o.resize((obj_w,oh), Image.LANCZOS)
    ox = cx - obj_w//2; oy = cy + obj_cy_off - oh//2
    lay = Image.new('RGBA',(W,H),(0,0,0,0)); lay.paste(o,(ox,oy),o)
    # pop-out mask: inside inner circle OR above the circle centre line
    m = Image.new('L',(W,H),0); ImageDraw.Draw(m).ellipse([cx-R+int(R*.06),cy-R+int(R*.06),cx+R-int(R*.06),cy+R-int(R*.06)],fill=255)
    ImageDraw.Draw(m).rectangle([0,0,W,cy-int(R*.05)],fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1.2))
    a = ImageChops.multiply(lay.split()[3], m); lay.putalpha(a)
    # object shadow on disc / ring
    osh = Image.new('RGBA',(W,H),(0,0,0,0)); sa = a.filter(ImageFilter.GaussianBlur(22)).point(lambda v:int(v*.55))
    osh.putalpha(sa); osh = ImageChops.offset(osh, 0, 22)
    can = Image.alpha_composite(can, osh); can = Image.alpha_composite(can, lay)
    can.save(out)
    print(out, can.size, "centre", cx, cy, "R", R)
