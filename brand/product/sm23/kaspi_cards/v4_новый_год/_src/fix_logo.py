"""Логотип ATARIA на «голове» комбайна — точная форма из векторного логотипа (как на реальном корпусе).
Кадр 1: старый (с острым «заусенцем» на A) стирается и печатается заново; кадры 5 и 6: логотип добавляется."""
import numpy as np, cv2
from PIL import Image
S = '/tmp/claude-0/-home-user-Ataria/35acc8e7-3670-50d9-bc8d-f2f812161a25/scratchpad/'
LOGO = Image.open(S + 'logo_mask.png').convert('L')
def put_logo(img, cx, cy, width, k=2.5, blur=.55, erase=None):
    a = np.array(img).astype(np.float32)
    if erase:
        x0, y0, x1, y1 = erase; roi = a[y0:y1, x0:x1].mean(2)
        bg = cv2.medianBlur(roi.astype(np.uint8), 15).astype(np.float32); g = ((roi - bg) > 22).astype(np.uint8)
        m = np.zeros(a.shape[:2], np.uint8); m[y0:y1, x0:x1] = cv2.dilate(g, np.ones((5, 5), np.uint8)) * 255
        a = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2BGR), m, 5, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB).astype(np.float32)
    ss = 6; w = int(round(width)); h = int(round(width * LOGO.height / LOGO.width))
    big = LOGO.resize((w * ss, h * ss), Image.LANCZOS).resize((w, h), Image.LANCZOS)
    al = cv2.GaussianBlur(np.asarray(big).astype(np.float32) / 255, (0, 0), blur)
    pad = 4; al = np.pad(al, pad); H, W = al.shape
    x0, y0 = int(round(cx - W / 2)), int(round(cy - H / 2)); reg = a[y0:y0 + H, x0:x0 + W]
    bgl = cv2.GaussianBlur(reg.mean(2), (0, 0), 6)
    col = np.clip(bgl * k, 0, 236)[..., None] * np.array([1, 1, 1.03])
    col = col + np.random.default_rng(1).normal(0, 2.2, reg.shape)
    a[y0:y0 + H, x0:x0 + W] = reg * (1 - al[..., None] * .96) + col * al[..., None] * .96
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
put_logo(Image.open('fixed/1_panel.png').convert('RGB'), 1460.6, 895.6, 136, k=2.4, blur=.5, erase=(1384, 876, 1538, 916)).save('fixed/1.png')
put_logo(Image.open('fixed/5_panel.png').convert('RGB'), 1642, 1075, 116, blur=.75).save('fixed/5.png')
put_logo(Image.open('fixed/6_panel.png').convert('RGB'), 1590, 493, 127, blur=.6).save('fixed/6.png')
print('ok')
