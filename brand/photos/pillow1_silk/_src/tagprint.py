"""Заменить ТОЛЬКО надпись на бирке ИИ на настоящий логотип ATARIA. Форма, размер, края и тени бирки не меняются.
python3 tagprint.py in out cx,cy [cx,cy ...]   (cx,cy — примерный центр бирки)"""
import sys, cv2, numpy as np
src, dst = sys.argv[1], sys.argv[2]
im = cv2.imread(src); H, W = im.shape[:2]
logo = cv2.imread('/home/user/Ataria/brand/ataria_logo_reference.jpg', cv2.IMREAD_GRAYSCALE)
ys, xs = np.where(logo > 128); logo = logo[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
rows = np.where((logo > 128).sum(1) == 0)[0]; cut = rows[len(rows) // 2]
def trim(a):
    y, x = np.where(a > 128); return a[y.min():y.max() + 1, x.min():x.max() + 1]
wings, word = trim(logo[:cut]), trim(logo[cut:])
hw = 300; wings = cv2.resize(wings, (int(hw * wings.shape[1] / wings.shape[0]), hw), interpolation=cv2.INTER_AREA)
ht = int(hw * 0.42); word = cv2.resize(word, (int(ht * word.shape[1] / word.shape[0]), ht), interpolation=cv2.INTER_AREA)
gap = int(hw * 0.22); lock = np.zeros((hw, wings.shape[1] + gap + word.shape[1]), np.uint8)
lock[:, :wings.shape[1]] = wings; lock[(hw - ht) // 2 + int(hw * 0.12):(hw - ht) // 2 + int(hw * 0.12) + ht, wings.shape[1] + gap:] = word
for spec in sys.argv[3:]:
    cx, cy = [int(float(v)) for v in spec.split(',')[:2]]
    r = 90; x0, y0 = max(cx - r, 0), max(cy - r, 0); x1, y1 = min(cx + r, W), min(cy + r, H)
    crop = im[y0:y1, x0:x1].copy(); g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    t_otsu, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    dark = (g < min(t_otsu, 110)).astype(np.uint8)
    dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(dark)
    k = 1 + int(np.argmin([np.hypot(*(cen[i] - [cx - x0, cy - y0])) - st[i, 4] * 0.01 for i in range(1, n)]))
    cnts, _ = cv2.findContours((lab == k).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cnt = max(cnts, key=cv2.contourArea)
    tag = np.zeros_like(g); cv2.drawContours(tag, [cnt], -1, 1, -1)          # бирка целиком, с надписью внутри
    inner = cv2.erode(tag, np.ones((3, 3), np.uint8))
    # 1) стереть старую надпись: светлые пиксели внутри бирки -> цвет ткани бирки
    tm = np.percentile(g[tag > 0], 30)
    ink = ((g > tm + 14) & (inner > 0)).astype(np.uint8)
    ink = cv2.dilate(ink, np.ones((3, 3), np.uint8)) & inner
    crop = cv2.inpaint(crop, ink * 255, 3, cv2.INPAINT_TELEA)
    base = np.median(crop[inner > 0].reshape(-1, 3), axis=0).astype(np.float32)
    # 2) лицевая сторона бирки: повёрнутый прямоугольник по контуру
    (rx, ry), (rw, rh), ang = cv2.minAreaRect(cnt)
    a = np.deg2rad(ang); e1 = np.array([np.cos(a), np.sin(a)]); e2 = np.array([-np.sin(a), np.cos(a)])
    # «верх» логотипа — ось, ближайшая к направлению вверх по кадру
    # логотип целиком (крылья сверху, ATARIA снизу), повернут вдоль бирки, по центру лицевой стороны
    src_logo = logo; la = src_logo.shape[1] / src_logo.shape[0]
    side, sidel, up, upl = (e1, rw, e2, rh) if rw >= rh else (e2, rh, e1, rw)
    if abs(side[1]) > abs(up[1]) + 0.15:              # бирка стоит почти вертикально: логотип стоит вдоль неё
        side, sidel, up, upl = up, upl, side, sidel
    if side[0] < 0: side = -side
    if up[1] > 0: up = -up
    fh = upl * 0.74; fw = fh * la
    if fw > sidel * 0.8: fw = sidel * 0.8; fh = fw / la
    iy, ix = np.where(ink > 0)
    c = np.array([ix.mean(), iy.mean()]) if len(ix) > 20 else np.array([rx, ry])
    quad = np.float32([c - side * fw / 2 + up * fh / 2, c + side * fw / 2 + up * fh / 2,
                       c + side * fw / 2 - up * fh / 2, c - side * fw / 2 - up * fh / 2])
    TW = 600; TH = int(TW / la)
    L = cv2.resize(src_logo, (TW, TH), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [TW, 0], [TW, TH], [0, TH]]), quad)
    Lw = cv2.warpPerspective(L, M, (crop.shape[1], crop.shape[0]), flags=cv2.INTER_AREA)
    Lw = cv2.GaussianBlur(Lw, (0, 0), 0.35) * inner
    # 3) цвет нити: светло-серый, яркость по свету на бирке
    shade = float(np.clip(base.mean() / 30.0, 0.75, 1.25))
    thread = np.clip(np.array([175, 177, 182], np.float32) * shade, 0, 235)
    out = crop.astype(np.float32) * (1 - Lw[..., None]) + thread * Lw[..., None]
    im[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)
    print('tag', int(rx + x0), int(ry + y0), int(rw), int(rh), round(ang, 1))
cv2.imwrite(dst, im)
