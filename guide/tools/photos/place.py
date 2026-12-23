"""Finished photos -> guide/img. python3 place.py <folder c/ with results of comp.py and grade.py>"""
import sys, os
from PIL import Image
S = sys.argv[1]; D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../img')
MAP = {'a-hook': 'hook', 'a-beater': 'beat', 'a-whisk': 'whisk', 'a-grinder': '0290', 'a-slicer': '0291', 'a-roller': '0292', 'a-noodle': '0319', 'a-blender': '0294',
 't-planet': 'planet', 't-timer': 'timer', 't-speed': 'speed', 't-port': 'port', 't-power': 'power', 'controls': 'controls', 'm-side': 'tile', 'dial-real': 'dialr', 'sm23-host': 'host',
 'g-02': '0286', 'g-03': '0283', 'g-05': 'g05', 'g-06': 'g06', 'g-07': 'grind', 'g-08': '0285', 'g-09': '0284', 'g-10': 'g10', 'g-11': 'g11', 'hero-m': 'tall', 'sm23-studio': 'wide'}
for n, s in MAP.items():
    im = Image.open(f'{S}/{s}.png').convert('RGB'); im.save(f'{D}/{n}.jpg', quality=84, optimize=True, progressive=True)
    if n == 'sm23-studio': im.resize((1200, 896), Image.LANCZOS).save(f'{D}/sm23-studio-1200.jpg', quality=84, optimize=True, progressive=True)
W = Image.open(f'{S}/wide.png').convert('RGB')   # the sharpest bowl is on the wide photo
for n, (x, y, w) in {'t-bowl': (430, 470, 930), 'g-04': (430, 470, 930), 'g-01': (403, 0, 1395)}.items(): W.crop((x, y, x + w, y + w * 5 // 4)).resize((960, 1200), Image.LANCZOS).save(f'{D}/{n}.jpg', quality=84, optimize=True, progressive=True)
