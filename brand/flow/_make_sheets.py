"""Собирает реальные фото SM23 в «карты товара» для Flow (без ИИ, только раскладка)."""
from PIL import Image, ImageOps
R = 'brand/product/sm23/refs/'
OUT = 'brand/flow/refs/'
BG = (236, 233, 228)

def load(n):
    return ImageOps.exif_transpose(Image.open(R + n + '.jpg')).convert('RGB')

def fit(im, w, h):
    # вписать целиком (без обрезки), фон вокруг
    im = ImageOps.contain(im, (w, h), Image.LANCZOS)
    c = Image.new('RGB', (w, h), BG); c.paste(im, ((w - im.width) // 2, (h - im.height) // 2)); return c

def cover(im, w, h):
    return ImageOps.fit(im, (w, h), Image.LANCZOS)

def grid(names, cols, cw, ch, gap=16, mode=fit):
    rows = (len(names) + cols - 1) // cols
    W = cols * cw + (cols + 1) * gap; H = rows * ch + (rows + 1) * gap
    s = Image.new('RGB', (W, H), BG)
    for i, n in enumerate(names):
        r, c = divmod(i, cols)
        s.paste(mode(load(n), cw, ch), (gap + c * (cw + gap), gap + r * (ch + gap)))
    return s

# 1. Корпус со всех сторон
grid(['01_front', '04_side', '03_head_tilted_whisk', '23_back', '06_back_top', '19_sheet_roller_mounted_top'],
     3, 780, 1040, mode=cover).save(OUT + 'sm23_sheet_1_body.jpg', quality=93)

# 2. Детали: панель, дисплей, ручка, логотип, рычаг/голова, верх
gap = 16; W = 2*gap + 2*1170 + gap
s = Image.new('RGB', (W, 0), BG)
top = fit(load('25_panel_display_on'), W - 2*gap, 600)
row2 = [fit(load(n), 1170, 1170) for n in ('07_speed_knob', '24_display_on_0030')]
row3 = [cover(load(n), 1170, 1170) for n in ('09_logo', '21_head_tilted_whisk_close')]
H = gap + 600 + gap + 1170 + gap + 1170 + gap
s = Image.new('RGB', (W, H), BG)
s.paste(top, (gap, gap))
for i, im in enumerate(row2): s.paste(im, (gap + i*(1170+gap), 2*gap + 600))
for i, im in enumerate(row3): s.paste(im, (gap + i*(1170+gap), 3*gap + 600 + 1170))
s.save(OUT + 'sm23_sheet_2_details.jpg', quality=93)

# 3. Насадки
grid(['10_blender_jar', '11_meat_grinder', '12_vegetable_slicer', '19_sheet_roller_mounted_top',
      '20_sheet_roller_dough', '14_pasta_roller', '15_dough_hook', '16_flat_beater', '17_whisk'],
     3, 760, 760).save(OUT + 'sm23_sheet_3_attachments.jpg', quality=93)
