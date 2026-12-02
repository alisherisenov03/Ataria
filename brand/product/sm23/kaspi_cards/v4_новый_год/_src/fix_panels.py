"""Правка панели комбайна на новых кадрах: подсказки 1-2 / 1-max. / 1-max., дисплей 00:30, кнопки TIME + −."""
import sys, os, numpy as np, cv2
from PIL import Image
sys.path.insert(0, '/home/user/Ataria/brand/marketing/black_friday/_src')
os.environ.setdefault('FONTS', '/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/fonts')
import panel_fix as P
P.FONT_DIR = os.environ['FONTS']
HINTS = ['1-2', '1-max.', '1-max.']
CFG = {  # hints: (x0,x1, [y...], cap) ; win: окно цифр ; btn: центры, r ; blur — для кадров с малой ГРИП
 1: dict(hints=(1698, 1728, [878, 919, 960], 6.2, [0, 1, 2]), hx={2: (1693, 1725)}, win=(1664, 1027, 1762, 1074), btn=([(1685, 1093), (1712, 1093), (1738, 1093)], 10, 8)),
 2: dict(hints=(1276, 1309, [1099, 1136, 1172], 5.2, [1, 2]), win=(1243, 1232, 1342, 1270), btn=([(1266, 1289), (1292, 1289), (1319, 1289)], 9.5, 7.5)),
 5: dict(hints=(1845, 1869, [1020, 1058, 1097], 4.6, [0, 1, 2]), win=(1826, 1155, 1886, 1196), btn=([(1835, 1217), (1853, 1217), (1870, 1217)], 7.5, 6), blur=(1800, 990, 1900, 1245, 1.0)),
 8: dict(hints=(1757, 1781, [837, 881, 924], 4.6, [0, 1, 2]), quad=[(1736, 1008), (1811, 998), (1811, 1043), (1736, 1052)], btn=([(1747, 1073), (1770, 1066), (1793, 1058)], 9, 7), blur=(1725, 820, 1825, 1095, .7)),
 6: dict(hints=(1810, 1832, [427, 477, 525], 4.6, [0, 1, 2]), win=(1791, 600, 1860, 650), btn=([(1802, 677), (1823, 677), (1842, 677)], 9, 7), blur=(1770, 400, 1880, 710, 1.6)),
}
for k, c in CFG.items():
    im = Image.open(f'raw/{k}.png').convert('RGB'); orig = np.array(im)
    x0, x1, ys, cap, rows = c['hints']
    for i in rows:
        y = ys[i]; h = int(cap * 1.6); xa, xb = c.get('hx', {}).get(i, (x0, x1))
        im = P.hint_text(im, (xa, y - h, xb, y + h), HINTS[i], cap, erase='rect', color=(205, 205, 208))
    if 'quad' in c: q = c['quad']
    else: X0, Y0, X1, Y1 = c['win']; q = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    im = P.display_real2(im, q, '00:30')
    cs, r, ir = c['btn']; im = P.buttons_real2(im, cs, r, ir)
    if 'blur' in c:
        bx0, by0, bx1, by1, s = c['blur']; a = np.array(im).astype(np.float32)
        reg = a[by0:by1, bx0:bx1]; a[by0:by1, bx0:bx1] = cv2.GaussianBlur(reg, (0, 0), s); im = Image.fromarray(a.astype(np.uint8))
    im.save(f'fixed/{k}.png')
    print(k, 'ok')
