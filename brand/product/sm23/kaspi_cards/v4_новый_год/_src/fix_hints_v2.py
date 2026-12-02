"""Кадры v2 (дисплей и логотип — родные из генерации): поправить только текст подсказок 1-2 / 1-max. / 1-max."""
import sys, os
sys.path.insert(0, '/home/user/Ataria/brand/marketing/black_friday/_src')
os.environ.setdefault('FONTS', '/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/fonts')
import panel_fix as P; P.FONT_DIR = os.environ['FONTS']
from PIL import Image
T = ['1-2', '1-max.', '1-max.']
CFG = {1: (7.2, .45, [(1701, 869, 1724, 888, 0), (1693, 911, 1728, 929, 1), (1691, 952, 1727, 970, 2)]),
       5: (4.8, .8, [(1845, 1013, 1864, 1028, 0), (1843, 1052, 1867, 1067, 1), (1843, 1089, 1864, 1104, 2)]),
       2: (5.6, .5, [(1283, 1093, 1301, 1106, 0), (1276, 1130, 1310, 1143, 1), (1276, 1166, 1308, 1179, 2)]),
       6: (5.6, .55, [(1815, 420, 1834, 437, 0), (1812, 469, 1834, 485, 1), (1810, 516, 1834, 534, 2)]),
       8: (5.4, .6, [(1762, 830, 1779, 846, 0), (1754, 874, 1782, 889, 1), (1753, 918, 1782, 933, 2)])}
EXTRA = {6: dict(erase='rect', color=(190, 190, 192)), 2: dict(erase='rect', color=(188, 188, 190)), 5: dict(erase='rect', color=(172, 172, 175)), 8: dict(color=(185, 185, 188))}
for k, (cap, sh, rows) in CFG.items():
    im = Image.open(f'v2/{k}.png').convert('RGB')
    for x0, y0, x1, y1, i in rows:
        im = P.hint_text(im, (x0, y0, x1, y1), T[i], cap, thr=12, sharp=sh, **EXTRA.get(k, {}))
    im.save(f'fixed/{k}.png'); print(k)
