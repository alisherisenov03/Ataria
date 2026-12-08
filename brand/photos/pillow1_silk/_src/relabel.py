"""Естественные бирки: убрать бирку ИИ и нарисовать вертикальную тканую бирку ATARIA,
подогнанную под свет и резкость места (по замечанию владельца 08.12.2026: бирка вертикальная, не «светится»).
python3 relabel.py in.png out.png  cx,cy,w,h,blur [cx,cy,w,h,blur ...]
  cx,cy — центр старой бирки ИИ; w,h — размер новой (вертикальной) бирки в px; blur — размытие под глубину резкости."""
import sys, cv2, numpy as np
src, dst = sys.argv[1], sys.argv[2]
im = cv2.imread(src); H, W = im.shape[:2]
logo = cv2.imread('/home/user/Ataria/brand/photos/pillow1_silk/ataria_label_logo.jpg', cv2.IMREAD_GRAYSCALE)
logo = cv2.rotate(logo, cv2.ROTATE_90_COUNTERCLOCKWISE)          # надпись вдоль бирки, читается снизу вверх
V = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)[..., 2]
rng = np.random.default_rng(5)
for spec in sys.argv[3:]:
    vals = [float(v) for v in spec.split(',')]; cx, cy, w, h, bl = vals[:5]; dx = int(vals[5]) if len(vals) > 5 else 0; dy = int(vals[6]) if len(vals) > 6 else 0
    cx, cy, w, h = int(cx), int(cy), int(w), int(h)
    # 1) найти и убрать старую бирку ИИ
    r = 170; x0, y0 = max(0, cx - r), max(0, cy - r)
    win = (V[y0:cy + r, x0:cx + r] < 75).astype(np.uint8)
    win = cv2.morphologyEx(win, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(win)
    if n > 1:
        k = 1 + int(np.argmin([np.hypot(*(cen[i] - [cx - x0, cy - y0])) for i in range(1, n)]))
        m = np.zeros((H, W), np.uint8); m[y0:y0 + win.shape[0], x0:x0 + win.shape[1]] = (lab == k) * 255
        m = cv2.dilate(m, np.ones((15, 15), np.uint8))
        if dx:   # перенос соседнего участка ткани (сохраняет шов и фактуру)
            f = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 6)[..., None]
            shifted = np.roll(np.roll(im, -dx, 1), -dy, 0)
            im = (im * (1 - f) + shifted * f).astype(np.uint8)
        else:
            im = cv2.inpaint(im, m, 9, cv2.INPAINT_TELEA)
    if w <= 0 or h <= 0:   # только убрать бирку, новую не рисовать
        continue
    # 2) локальный свет: яркость ткани вокруг относительно средней
    pad = im[max(0, cy - 3 * h):cy + 3 * h, max(0, cx - 3 * w):cx + 3 * w].astype(np.float32)
    shade = float(np.clip(cv2.cvtColor(pad.astype(np.uint8), cv2.COLOR_BGR2GRAY).mean() / 185.0, 0.55, 1.15))
    # 3) бирка: тёмно-синяя ткань, логотип приглушённый
    s = 6; L = np.full((h * s, w * s), 1.0, np.float32)
    lw = int(w * s * 0.70); lh = int(lw * logo.shape[0] / logo.shape[1])
    if lh > h * s * 0.80: lh = int(h * s * 0.80); lw = int(lh * logo.shape[1] / logo.shape[0])
    lg = cv2.resize(logo, (lw, lh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    oy, ox = (h * s - lh) // 2, (w * s - lw) // 2
    logo_m = np.zeros_like(L); logo_m[oy:oy + lh, ox:ox + lw] = lg
    L = cv2.resize(logo_m, (w, h), interpolation=cv2.INTER_AREA)
    base = np.array([38, 30, 30], np.float32)            # BGR: тёмный сине-чёрный текстиль
    ink = np.array([168, 170, 176], np.float32)          # логотип светло-серый, не белый
    tex = rng.normal(0, 4, (h, w, 1)).astype(np.float32)
    lab_img = (base * (1 - L[..., None]) + ink * L[..., None] + tex) * shade
    # мягкий градиент: низ бирки чуть темнее (лежит у основания), лёгкий блик сверху
    g = np.linspace(1.06, 0.9, h)[:, None, None]; lab_img = lab_img * g
    mask = np.ones((h, w), np.float32)
    mask = cv2.copyMakeBorder(mask, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=0)
    lab_img = cv2.copyMakeBorder(lab_img, 4, 4, 4, 4, cv2.BORDER_REPLICATE)
    k = max(0.6, bl)
    mask = cv2.GaussianBlur(mask, (0, 0), k); lab_img = cv2.GaussianBlur(lab_img, (0, 0), k)
    hh, ww = mask.shape; X0, Y0 = cx - ww // 2, cy - hh // 2
    roi = im[Y0:Y0 + hh, X0:X0 + ww].astype(np.float32)
    # тень под биркой на ткани
    sh = cv2.GaussianBlur(np.pad(mask, 6)[6:-6, 6:-6], (0, 0), 3) * 0.12
    roi = roi * (1 - sh[..., None])
    im[Y0:Y0 + hh, X0:X0 + ww] = np.clip(roi * (1 - mask[..., None]) + lab_img * mask[..., None], 0, 255).astype(np.uint8)
cv2.imwrite(dst, im)
