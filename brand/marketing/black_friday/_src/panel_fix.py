"""Реалистичная правка надписей на панели комбайна AT-SM23.
Не «наклейка сверху»: стираем только пиксели старых букв (инпейнт по маске глифов), печатаем новые
в цвет и высоту исходной печати, с той же резкостью и зерном; цифры дисплея строятся в плоскости стекла
(перспектива), светятся аддитивно — блики стекла сохраняются.
"""
import os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = os.environ.get('FONTS', '')
def _font(px, w='Bold'): return ImageFont.truetype(os.path.join(FONT_DIR, f'Montserrat-{w}.ttf'), px)

def _noise_std(a, mask):
    hp = a.astype(np.float32) - cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.5)
    ring = cv2.dilate(mask, np.ones((15, 15), np.uint8)) & ~cv2.dilate(mask, np.ones((5, 5), np.uint8))
    return float(hp[ring > 0].std()) if ring.any() else 2.0

def _render(text, cap_px, weight, ss=6):
    f = _font(int(cap_px * ss / 0.72), weight)            # кегль, при котором высота прописных ≈ cap_px
    bb = ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), text, font=f)
    w, h = bb[2] - bb[0] + 4 * ss, bb[3] - bb[1] + 4 * ss
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).text((2 * ss - bb[0], 2 * ss - bb[1]), text, font=f, fill=255)
    return m, ss

def replace_print(img, rect, text, weight='SemiBold', thr=18, cap=None, shape='rect', sharp=0.45, color=None, dx=0, rad=None):
    """rect=(x0,y0,x1,y1) — область старой надписи (без контура плашки/иконок). shape='circle' — для кнопок."""
    a = np.array(img); x0, y0, x1, y1 = rect
    roi = a[y0:y1, x0:x1].astype(np.int16); lum = roi.mean(axis=2)
    bg = cv2.medianBlur(lum.astype(np.uint8), 9).astype(np.int16)
    g = ((lum - bg) > thr).astype(np.uint8)
    if shape == "circle": g = cv2.dilate(g, np.ones((2, 2), np.uint8))
    if shape == 'circle':
        cm = np.zeros_like(g); h, w = g.shape; cv2.circle(cm, (w // 2, h // 2), int(rad) if rad else min(w, h) // 2 - 1, 1, -1); g &= cm
    ys, xs = np.nonzero(g)
    col = roi[g > 0].reshape(-1, 3)
    if color is None: color = np.percentile(col, 92, axis=0) if len(col) > 5 else np.array([215, 215, 215])
    color = np.array(color, np.float32)
    capm = cap or ((ys.max() - ys.min() + 1) if len(ys) else (y1 - y0) * .6)
    cy = (ys.min() + ys.max()) / 2 + y0 if len(ys) else (y0 + y1) / 2
    cx = (x0 + x1) / 2 + dx
    mask = np.zeros(a.shape[:2], np.uint8); mask[y0:y1, x0:x1] = cv2.dilate(g, np.ones((3, 3), np.uint8)) * 255
    bgr = cv2.inpaint(cv2.cvtColor(a, cv2.COLOR_RGB2BGR), mask, 3, cv2.INPAINT_TELEA)
    base = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
    sd = _noise_std(a.mean(axis=2), mask)
    # текст
    m, ss = _render(text, capm, weight)
    m = m.resize((max(1, round(m.width / ss)), max(1, round(m.height / ss))), Image.LANCZOS)
    al = np.asarray(m).astype(np.float32) / 255
    al = cv2.GaussianBlur(al, (0, 0), sharp)
    H, W = al.shape; px, py = int(round(cx - W / 2)), int(round(cy - H / 2))
    reg = base[py:py + H, px:px + W]
    c = color.astype(np.float32) + np.random.default_rng(3).normal(0, sd * .8, reg.shape)
    base[py:py + H, px:px + W] = reg * (1 - al[..., None]) + c * al[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))

def _seg_canvas(W, H, text='10:00', thick=.12):
    """7-сегментный «10:00» на чёрном холсте W×H (горит) + маска «призраков» 88:88."""
    lit = np.zeros((H, W), np.float32); ghost = np.zeros((H, W), np.float32)
    SEG = {'1': 'bc', '0': 'abcdef', '8': 'abcdefg'}
    dh = min(H * .78, W / 3.45); dw = dh * .5; t = dh * thick; sk = dh * .08; gap = t * .2
    slots = [0, 1, None, 2, 3]; total = 4 * dw + 3 * t * 1.4 + t * 1.6; x = (W - total) / 2; y = (H - dh) / 2
    def poly(seg, ox):
        X, Y = ox, y
        P = {'a': [(X + gap + t / 2, Y), (X + dw - gap - t / 2, Y), (X + dw - gap - t, Y + t), (X + gap + t, Y + t)],
             'd': [(X + gap + t, Y + dh - t), (X + dw - gap - t, Y + dh - t), (X + dw - gap - t / 2, Y + dh), (X + gap + t / 2, Y + dh)],
             'g': [(X + gap + t, Y + dh / 2 - t / 2), (X + dw - gap - t, Y + dh / 2 - t / 2), (X + dw - gap - t / 2, Y + dh / 2), (X + dw - gap - t, Y + dh / 2 + t / 2), (X + gap + t, Y + dh / 2 + t / 2), (X + gap + t / 2, Y + dh / 2)],
             'b': [(X + dw - t, Y + gap + t), (X + dw, Y + gap + t / 2), (X + dw, Y + dh / 2 - gap), (X + dw - t, Y + dh / 2 - gap - t / 2)],
             'c': [(X + dw - t, Y + dh / 2 + gap + t / 2), (X + dw, Y + dh / 2 + gap), (X + dw, Y + dh - gap - t / 2), (X + dw - t, Y + dh - gap - t)],
             'f': [(X, Y + gap + t / 2), (X + t, Y + gap + t), (X + t, Y + dh / 2 - gap - t / 2), (X, Y + dh / 2 - gap)],
             'e': [(X, Y + dh / 2 + gap), (X + t, Y + dh / 2 + gap + t / 2), (X + t, Y + dh - gap - t), (X, Y + dh - gap - t / 2)]}[seg]
        return np.array([(px + sk * (1 - (py - y) / dh), py) for px, py in P], np.float32)   # лёгкий наклон
    chars = list(text.replace(':', '')); ox = x
    for i, sl in enumerate(slots):
        if sl is None:
            for cy in (y + dh * .32, y + dh * .68):
                for cnv in (lit, ghost): cv2.circle(cnv, (int(ox + t * .8 + sk / 2), int(cy)), max(1, int(t * .55)), 1, -1, cv2.LINE_AA)
            ox += t * 1.6 + t * 1.4; continue
        for s in 'abcdefg':
            p = (poly(s, ox) * 16).astype(np.int32)
            cv2.fillPoly(ghost, [p], 1, cv2.LINE_AA, shift=4)
            if s in SEG[chars[sl]]: cv2.fillPoly(lit, [p], 1, cv2.LINE_AA, shift=4)
        ox += dw + t * 1.4
    return lit, ghost

def display_digits(img, quad, color=(185, 215, 255), glow=(60, 130, 255), strength=.88, ss=4, thick=.12, glow_k=.55, ghost=1.0):
    """quad — 4 угла области цифр на стекле (TL, TR, BR, BL) в координатах кадра. Яркость — аддитивно (screen)."""
    a = np.array(img).astype(np.float32) / 255; q = np.array(quad, np.float32)
    W = int(max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3])) * ss); H = int(max(np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1])) * ss)
    lit, gh = _seg_canvas(W, H, thick=thick)
    M = cv2.getPerspectiveTransform(np.array([[0, 0], [W, 0], [W, H], [0, H]], np.float32), q)
    h, w = a.shape[:2]
    L = cv2.warpPerspective(lit, M, (w, h), flags=cv2.INTER_AREA); G = cv2.warpPerspective(gh, M, (w, h), flags=cv2.INTER_AREA) * ghost
    L = cv2.GaussianBlur(L, (0, 0), .55); halo = cv2.GaussianBlur(L, (0, 0), max(1.5, H / ss * .09))
    col = np.array(color) / 255; gl = np.array(glow) / 255
    add = (L[..., None] * col * .95 + halo[..., None] * gl * glow_k + G[..., None] * np.array([.012, .016, .022])) * strength
    out = 1 - (1 - a) * (1 - np.clip(add, 0, 1))                                                    # screen
    sd = .012; out += np.random.default_rng(5).normal(0, sd, out.shape) * (L[..., None] > .05)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))
