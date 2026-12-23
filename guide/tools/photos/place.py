"""Existing photos of the machine -> guide/img (4:5). No generation: crop, light warm grade, resize.
python3 place.py <folder with sources>. Sources are listed in sources.tsv (number, branch, path)."""
import sys, os, glob
from PIL import Image, ImageEnhance
S = sys.argv[1]; D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../img')
# name: (source, (x, y, width) or None = whole frame, warmth)
MAP = {
 'a-hook': ('0443', (0, 560, 1536), 0), 'a-beater': ('0289', (575, 720, 665), 0), 'a-whisk': ('0025', None, 0),
 'a-grinder': ('0290', None, .3), 'a-slicer': ('0291', None, .5), 'a-roller': ('0292', None, .4),
 'a-noodle': ('0319', (150, 0, 1638), .3), 'a-blender': ('0294', None, .3),
 't-planet': ('0351', (960, 420, 1088), .4), 't-bowl': ('0282', (200, 900, 980), .8), 't-timer': ('0198', (48, 930, 1440), 0),
 't-speed': ('0017', (80, 505, 700), .4), 't-port': ('0374', (130, 30, 800), .3), 'controls': ('0205', (0, 832, 1536), 0),
 'm-side': ('0021', None, 0), 'g-01': ('0282', None, .8), 'g-02': ('0286', None, .4), 'g-03': ('0283', None, 0),
 'g-04': ('0282', (200, 900, 980), .8), 'g-05': ('0288', None, .4), 'g-06': ('0041', None, .3), 'g-07': ('0318', (150, 0, 1638), .4),
 'g-08': ('0285', None, 1.2), 'g-09': ('0284', None, 0), 'g-10': ('0024', None, 0), 'g-11': ('0400', None, 0),
}
def warm(im, k):
    r, g, b = im.split(); f = lambda c, m: c.point([min(255, round(i * m)) for i in range(256)])
    return Image.merge('RGB', (f(r, 1 + .035 * k), g, f(b, 1 - .06 * k)))
for n, (src, box, k) in MAP.items():
    im = Image.open(glob.glob(f'{S}/{src}.*')[0]).convert('RGB'); W, H = im.size
    if box: x, y, w = box
    else: w = min(W, int(H / 1.25)); x, y = (W - w) // 2, (H - int(w * 1.25)) // 2
    h = min(H - y, int(w * 1.25)); im = im.crop((x, y, x + w, y + h)).resize((960, 1200), Image.LANCZOS)
    warm(im, k).save(f'{D}/{n}.jpg', quality=84, optimize=True, progressive=True)
