import json,numpy as np
from PIL import Image
CSS='''@page{margin:0}@font-face{font-family:M;src:url(fonts/Manrope-ExtraBold.ttf);font-weight:800}@font-face{font-family:M;src:url(fonts/Manrope-Bold.ttf);font-weight:700}
*{margin:0;box-sizing:border-box}body{font-family:M;color:#000}.pn{position:absolute;overflow:hidden}.a{position:absolute;white-space:nowrap;line-height:1}svg{position:absolute;fill:none;stroke:#000;stroke-width:2.6;stroke-linejoin:round;stroke-linecap:round}'''
def big():
    lw=300;lh=lw*291/2234;x=(534-lw)/2
    return f'<img class="a" src="out/ataria_logo_black.svg" style="left:{x}mm;top:163mm;width:{lw}mm"><div class="a" style="left:0;width:534mm;text-align:center;top:{163+lh+13}mm;font-size:22.5mm;font-weight:800;letter-spacing:.01em">3 В 1 КУХОННЫЙ КОМБАЙН</div>'
IC=('<path d="M10 34V8M4 14l6-7 6 7M26 34V8M20 14l6-7 6 7M3 39h30"/>',
 '<path d="M9 4h18l-1 10c-.6 5-4 8-8 8s-7.4-3-8-8zM18 22v14M10 38h16M20 4l-3 5 4 3-3 5"/>',
 '<path d="M3 21c1-9 7.500-14 15-14s14 5 15 14c-3-3-7-3-9.500 0-2.500-3-8-3-11 0-2.500-3-6.500-3-9.500 0zM18 7V4M18 20v14c0 5-7 5-7 0"/>')
def side():
    lw=150;R=(('Модель','AT-2300'),('Количество','1 шт.'),('Вес нетто','6,5 кг'),('Вес брутто','7,8 кг'),('Размер','534 × 254 × 391 мм'))
    s=f'<img class="a" src="out/ataria_logo_black.svg" style="left:{(254-lw)/2}mm;top:48mm;width:{lw}mm"><div class="a" style="left:0;width:254mm;text-align:center;top:79mm;font-size:11.2mm;font-weight:800">3 В 1 КУХОННЫЙ КОМБАЙН</div>'
    for i,(a,b) in enumerate(R):
        y=128+i*25;s+=f'<div class="a" style="left:27mm;top:{y}mm;font-size:12mm;font-weight:700">{a}</div><div class="a" style="right:27mm;top:{y}mm;font-size:12mm;font-weight:800">{b}</div><div class="a" style="left:27mm;top:{y+17}mm;width:200mm;height:.9mm;background:#000"></div>'
    for i,p in enumerate(IC): s+=f'<svg viewBox="0 0 36 42" style="left:{47+i*62}mm;top:290mm;width:36mm;height:42mm">{p}</svg>'
    return s
P=((.2,189.6,534,391,big()),(534.2,189.6,254,391,side()),(788.2,189.6,534,391,big()),(1322.2,189.6,254,391,side()))
open('ow.html','w').write(f'<meta charset=utf8><style>{CSS}</style><div style="position:relative;width:1576.3mm;height:707.7mm;overflow:hidden">'+''.join(f'<div class="pn" style="left:{x}mm;top:{y}mm;width:{w}mm;height:{h}mm">{s}</div>' for x,y,w,h,s in P)+'</div>')
