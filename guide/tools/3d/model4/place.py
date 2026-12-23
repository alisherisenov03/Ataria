"""OLD: the site now uses photos, see tools/photos/place.py. Running this puts the renders back.
Puts the studio renders into guide/img: python place.py <folder with png>. Same names as before, so pages need no edits."""
import sys, os
from PIL import Image, ImageEnhance
S = sys.argv[1]; D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../img')
MAP = dict(hook='a-hook', beater='a-beater', whisk='a-whisk', grinder='a-grinder', slicer='a-slicer', roller='a-roller', noodle='a-noodle', blender='a-blender', planet='t-planet', bowl='t-bowl g-04', timer='t-timer g-05', dial='t-speed g-06 controls', port='t-port g-07', front='m-side g-01', top='g-02', raised='g-03', back='g-08')
for k, v in MAP.items():
    im = ImageEnhance.Color(Image.open(f'{S}/{k}.png').convert('RGB')).enhance(.84); im = ImageEnhance.Contrast(im).enhance(1.05)
    for n in v.split(): im.save(f'{D}/{n}.jpg', quality=86, optimize=True, progressive=True)
