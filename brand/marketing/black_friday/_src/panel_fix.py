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

def replace_print(img, rect, text, weight='SemiBold', thr=18, cap=None, shape='rect', sharp=0.45, color=None, dx=0, rad=None, squeeze=1.0):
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
    m = m.resize((max(1, round(m.width * squeeze / ss)), max(1, round(m.height / ss))), Image.LANCZOS)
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
    dh = min(H * .78, W / 3.45); dw = dh * .5; t = dh * thick; sk = dh * .12; gap = t * .28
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


# ---------------- Утверждено владельцем: дисплей «как на реальном фото» (refs/24_display_on_0030.jpg) ----------------
# Окно цифр целиком подсвечено сине-фиолетовым (≈86,91,236), цифры — тонкие наклонные 7-сегменты почти белого
# голубого цвета (≈194,241,253) с зазорами, занимают ~80% высоты окна; подписи кнопок светло-серо-голубые.
REAL_BG, REAL_DIG, REAL_LBL = (86, 91, 236), (194, 241, 253), (196, 210, 234)

def display_real(img, quad, text='10:00', strength=1.0, ss=4):
    a = np.array(img).astype(np.float32) / 255; q = np.array(quad, np.float32); h, w = a.shape[:2]
    Wc = int(max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3])) * ss); Hc = int(max(np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1])) * ss)
    # подсветка окна: ровный синий с лёгкой виньеткой и мягким краем
    yy, xx = np.mgrid[0:Hc, 0:Wc].astype(np.float32); vx = (xx / Wc - .5) * 2; vy = (yy / Hc - .5) * 2
    vign = 1 - .16 * (vx ** 2) - .22 * (vy ** 2)
    win = np.ones((Hc, Wc), np.float32); e = max(2, int(ss * .8)); win = cv2.GaussianBlur(win * 0 + 1, (0, 0), 1)
    win[:e, :] = win[-e:, :] = 0; win[:, :e] = win[:, -e:] = 0; win = cv2.GaussianBlur(win, (0, 0), ss * .5)
    lit, _ = _seg_canvas(Wc, Hc, text, thick=.105)
    M = cv2.getPerspectiveTransform(np.array([[0, 0], [Wc, 0], [Wc, Hc], [0, Hc]], np.float32), q)
    WN = cv2.warpPerspective(win, M, (w, h), flags=cv2.INTER_AREA); VG = cv2.warpPerspective(vign, M, (w, h), flags=cv2.INTER_AREA)
    L = cv2.warpPerspective(lit, M, (w, h), flags=cv2.INTER_AREA); L = cv2.GaussianBlur(L, (0, 0), .45)
    halo = cv2.GaussianBlur(L, (0, 0), max(1.2, Hc / ss * .05))
    bg = np.array(REAL_BG) / 255 * VG[..., None]
    out = a * (1 - WN[..., None] * .92) + bg * WN[..., None] * .92 * strength            # окно светится само
    dig = np.array(REAL_DIG) / 255
    out = out * (1 - L[..., None]) + dig * L[..., None]                                    # сегменты
    out = 1 - (1 - out) * (1 - np.clip(halo[..., None] * np.array([.25, .45, .55]), 0, 1))  # лёгкое свечение
    out += np.random.default_rng(9).normal(0, .01, out.shape) * WN[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))

def button_labels_real(img, centers, ring_r, inner_r):
    """TIME (узкий жирный), +, − — светло-серо-голубые, как на реальном фото."""
    for (cx, cy), t in zip(centers, ['TIME', '+', '−']):
        if t == 'TIME':
            img = replace_print(img, (int(cx - ring_r), int(cy - ring_r), int(cx + ring_r), int(cy + ring_r)), t, shape='circle', rad=inner_r,
                                cap=inner_r * .5, weight='Bold', sharp=.3, color=REAL_LBL, thr=7, squeeze=.78)
        else:
            img = replace_print(img, (int(cx - ring_r), int(cy - ring_r), int(cx + ring_r), int(cy + ring_r)), t, shape='circle', rad=inner_r,
                                cap=inner_r * .95, weight='Bold', sharp=.3, color=REAL_LBL, thr=7)
    return img


def _seg_real(W, H, text='10:00'):
    """Цифры как на реальном дисплее: 4 знакоместа на всю ширину окна, наклон, тонкие сегменты со скосами."""
    lit = np.zeros((H, W), np.float32)
    SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '5': 'afgcd', '8': 'abcdefg'}
    k = 4 * .6 + 3 * .17 + .18
    dh = min(H * .84, W * .93 / k); t = dh * .08; sk = dh * .12; gap = t * .18
    dw, sp, colon_w = dh * .6, dh * .17, dh * .18
    padx = (W - (4 * dw + 3 * sp + colon_w)) / 2; pady = (H - dh) / 2
    def poly(seg, X):
        Y = pady; tt = t
        P = {'a': [(X + gap + tt * .6, Y), (X + dw - gap - tt * .6, Y), (X + dw - gap - tt * 1.2, Y + tt), (X + gap + tt * 1.2, Y + tt)],
             'd': [(X + gap + tt * 1.2, Y + dh - tt), (X + dw - gap - tt * 1.2, Y + dh - tt), (X + dw - gap - tt * .6, Y + dh), (X + gap + tt * .6, Y + dh)],
             'g': [(X + gap + tt, Y + dh / 2 - tt / 2), (X + dw - gap - tt, Y + dh / 2 - tt / 2), (X + dw - gap - tt * .4, Y + dh / 2), (X + dw - gap - tt, Y + dh / 2 + tt / 2), (X + gap + tt, Y + dh / 2 + tt / 2), (X + gap + tt * .4, Y + dh / 2)],
             'b': [(X + dw, Y + gap + tt * .6), (X + dw, Y + dh / 2 - gap), (X + dw - tt, Y + dh / 2 - gap - tt * .5), (X + dw - tt, Y + gap + tt * 1.2)],
             'c': [(X + dw, Y + dh / 2 + gap), (X + dw, Y + dh - gap - tt * .6), (X + dw - tt, Y + dh - gap - tt * 1.2), (X + dw - tt, Y + dh / 2 + gap + tt * .5)],
             'f': [(X, Y + gap + tt * .6), (X + tt, Y + gap + tt * 1.2), (X + tt, Y + dh / 2 - gap - tt * .5), (X, Y + dh / 2 - gap)],
             'e': [(X, Y + dh / 2 + gap), (X + tt, Y + dh / 2 + gap + tt * .5), (X + tt, Y + dh - gap - tt * 1.2), (X, Y + dh - gap - tt * .6)]}[seg]
        return np.array([(px + sk * (1 - (py - pady) / dh) - sk / 2, py) for px, py in P], np.float32)
    digs = text.replace(':', ''); x = padx
    for i, ch in enumerate(digs):
        for s in SEG[ch]: cv2.fillPoly(lit, [(poly(s, x) * 16).astype(np.int32)], 1, cv2.LINE_AA, shift=4)
        x += dw + sp
        if i == 1:
            cx = x - sp / 2 + colon_w / 2; r = max(1.5, t * .62)
            for cy in (pady + dh * .33, pady + dh * .67): cv2.circle(lit, (int(cx + sk * (.5 - (cy - pady) / dh) * 1), int(cy)), int(r), 1, -1, cv2.LINE_AA)
            x += colon_w
    return lit

def display_real2(img, quad, text='10:00', ss=6):
    a = np.array(img).astype(np.float32) / 255; q = np.array(quad, np.float32); h, w = a.shape[:2]
    Wf = int(round(max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3])))); Hf = int(round(max(np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1]))))
    Wc, Hc = Wf * ss, Hf * ss
    lit = cv2.resize(_seg_real(Wc, Hc, text), (Wf, Hf), interpolation=cv2.INTER_AREA)        # сначала сглаженное уменьшение
    yy, xx = np.mgrid[0:Hf, 0:Wf].astype(np.float32); vx = (xx / Wf - .5) * 2; vy = (yy / Hf - .5) * 2
    vign = 1.04 - .14 * vx ** 2 - .2 * vy ** 2
    win = np.zeros((Hf * 4, Wf * 4), np.float32); win[2:-2, 2:-2] = 1; win = cv2.resize(cv2.GaussianBlur(win, (0, 0), 1.6), (Wf, Hf), interpolation=cv2.INTER_AREA)
    M = cv2.getPerspectiveTransform(np.array([[0, 0], [Wf, 0], [Wf, Hf], [0, Hf]], np.float32), q)
    warp = lambda z: cv2.warpPerspective(z, M, (w, h), flags=cv2.INTER_LINEAR)
    WN, VG, L = warp(win), warp(vign), warp(lit)
    bleed = cv2.GaussianBlur(WN, (0, 0), max(1.5, Hf * .12)); halo = cv2.GaussianBlur(L, (0, 0), max(1.0, Hf * .04))
    bg = np.array(REAL_BG) / 255 * VG[..., None]
    out = a * (1 - WN[..., None] * .95) + bg * WN[..., None] * .95
    out = 1 - (1 - out) * (1 - (bleed - WN).clip(0, 1)[..., None] * np.array([.10, .10, .32]))
    out = out * (1 - L[..., None] * .95) + np.array(REAL_DIG) / 255 * L[..., None] * .95
    out = 1 - (1 - out) * (1 - np.clip(halo[..., None] * np.array([.25, .5, .6]), 0, 1))
    out += np.random.default_rng(9).normal(0, .008, out.shape) * WN[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))

def buttons_real2(img, centers, ring_r, inner_r):
    """Кнопки как на реальном фото: внутренность — тёмное стекло, тонкое светлое голубоватое кольцо, чёткие TIME / + / −."""
    a = np.array(img).astype(np.float32); h, w = a.shape[:2]; ss = 8
    for (cx, cy), t in zip(centers, ['TIME', '+', '−']):
        R = int(ring_r + 6); x0, y0 = int(cx - R), int(cy - R); reg = a[y0:y0 + 2 * R, x0:x0 + 2 * R]
        yy, xx = np.mgrid[0:2 * R, 0:2 * R].astype(np.float32); d = np.hypot(xx - (cx - x0), yy - (cy - y0))
        glass = np.median(reg[(d > ring_r + 3.2) & (d < ring_r + 5)], axis=0)
        inner = np.clip((ring_r + 2.8 - d) / 1.2, 0, 1)[..., None]                                   # стереть старое кольцо и подпись
        reg = reg * (1 - inner) + glass * inner
        ring = np.clip(1 - np.abs(d - ring_r) / .75, 0, 1)[..., None] * .85                           # новое кольцо
        reg = reg * (1 - ring) + np.array([178, 196, 232]) * ring
        # подпись
        f = _font(int((inner_r * (.62 if t == 'TIME' else 1.15)) * ss / .72), 'Bold'); m = Image.new('L', (2 * R * ss, 2 * R * ss), 0); dd = ImageDraw.Draw(m)
        bb = dd.textbbox((0, 0), t, font=f); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tmp = Image.new('L', (tw + 4, th + 4), 0); ImageDraw.Draw(tmp).text((2 - bb[0], 2 - bb[1]), t, font=f, fill=255)
        if t == 'TIME': tmp = tmp.resize((int(tmp.width * .8), tmp.height), Image.LANCZOS)
        dy = ss * .9 if t == '−' else 0   # минус визуально по центру кольца
        m.paste(tmp, (int((cx - x0) * ss - tmp.width / 2), int((cy - y0) * ss - tmp.height / 2 + dy)))
        al = np.asarray(m.resize((2 * R, 2 * R), Image.LANCZOS)).astype(np.float32)[..., None] / 255
        reg = reg * (1 - al) + np.array(REAL_LBL) * al
        a[y0:y0 + 2 * R, x0:x0 + 2 * R] = reg
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------------- Подсказки над дисплеем «как на реальном фото» ----------------
def hint_text(img, rect, text, cap, weight='Medium', track=.10, color=None, thr=14, sharp=.4, erase='glyph'):
    """Как replace_print, но с разрядкой букв (на реальной панели текст разрежен) и средним начертанием."""
    a = np.array(img); x0, y0, x1, y1 = rect
    roi = a[y0:y1, x0:x1].astype(np.int16); lum = roi.mean(axis=2)
    bg = cv2.medianBlur(lum.astype(np.uint8), 9).astype(np.int16); g = ((lum - bg) > thr).astype(np.uint8)
    ys, xs = np.nonzero(g); col = roi[g > 0].reshape(-1, 3)
    color = np.array(color if color is not None else (np.percentile(col, 92, axis=0) if len(col) > 5 else (215, 215, 215)), np.float32)
    cy = (ys.min() + ys.max()) / 2 + y0 if (len(ys) and erase != 'rect') else (y0 + y1) / 2; cx = (x0 + x1) / 2
    mask = np.zeros(a.shape[:2], np.uint8); mask[y0:y1, x0:x1] = 255 if erase == 'rect' else cv2.dilate(g, np.ones((3, 3), np.uint8)) * 255
    base = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(a, cv2.COLOR_RGB2BGR), mask, 3, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(np.float32)
    ss = 8; f = _font(int(cap * ss / .72), weight); tr = f.size * track
    ws = [ImageDraw.Draw(Image.new('L', (1, 1))).textlength(c, font=f) for c in text]; Wt = int(sum(ws) + tr * (len(text) - 1) + 4 * ss)
    asc, desc = f.getmetrics(); m = Image.new('L', (Wt, asc + desc + 4 * ss), 0); d = ImageDraw.Draw(m); x = 2 * ss
    for c, w in zip(text, ws): d.text((x, 2 * ss), c, font=f, fill=255); x += w + tr
    bb = m.getbbox(); m = m.crop(bb)
    m = m.resize((max(1, round(m.width / ss)), max(1, round(m.height / ss))), Image.LANCZOS)
    al = cv2.GaussianBlur(np.asarray(m).astype(np.float32) / 255, (0, 0), sharp); H, W = al.shape
    px, py = int(round(cx - W / 2)), int(round(cy - H / 2)); reg = base[py:py + H, px:px + W]
    sd = _noise_std(a.mean(axis=2), mask); c = color + np.random.default_rng(3).normal(0, sd * .8, reg.shape)
    base[py:py + H, px:px + W] = reg * (1 - al[..., None]) + c * al[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))

def icon_from_ref(ref_img, box):
    """Маска иконки с реального фото (светлая печать на тёмном корпусе) → 0..1."""
    r = np.array(ref_img.crop(box).convert('L')).astype(np.float32)
    bg = cv2.medianBlur(r.astype(np.uint8), 21).astype(np.float32)
    m = cv2.GaussianBlur(r - bg, (0, 0), 1.2); m = np.clip((m - 14) / 22, 0, 1); return m

def transplant_icon(img, mask_src, box, color=None, thr=9, sharp=.4):
    """Стереть ИИ-иконку в box (по маске печати) и поставить реальную иконку, вписанную по высоте в box."""
    a = np.array(img); x0, y0, x1, y1 = box
    roi = a[y0:y1, x0:x1].astype(np.int16); lum = roi.mean(axis=2)
    bg = cv2.medianBlur(lum.astype(np.uint8), 9).astype(np.int16); g = ((lum - bg) > thr).astype(np.uint8)
    col = roi[g > 0].reshape(-1, 3)
    color = np.array(color if color is not None else (np.percentile(col, 92, axis=0) if len(col) > 5 else (215, 215, 215)), np.float32)
    mask = np.zeros(a.shape[:2], np.uint8); mask[y0:y1, x0:x1] = 255   # стираем всю область иконки целиком
    base = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(a, cv2.COLOR_RGB2BGR), mask, 5, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(np.float32)
    ys, xs = np.nonzero(mask_src > .3); ms = mask_src[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    bw, bh = x1 - x0, y1 - y0; k = min(bw / ms.shape[1], bh / ms.shape[0]) * .82
    al = cv2.resize(ms, (max(1, int(ms.shape[1] * k)), max(1, int(ms.shape[0] * k))), interpolation=cv2.INTER_AREA)
    al = cv2.GaussianBlur(al, (0, 0), sharp); H, W = al.shape; px, py = x0 + (bw - W) // 2, y0 + (bh - H) // 2
    reg = base[py:py + H, px:px + W]; sd = _noise_std(a.mean(axis=2), mask)
    c = color + np.random.default_rng(4).normal(0, sd * .5, reg.shape[:2])[..., None]   # монохромное зерно
    base[py:py + H, px:px + W] = reg * (1 - al[..., None]) + c * al[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
