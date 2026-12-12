"""Хромакей: зелёный фон → альфа, с подавлением зелёной каймы."""
import sys, numpy as np, cv2
from PIL import Image
for src, dst in zip(sys.argv[1::2], sys.argv[2::2]):
    a = np.array(Image.open(src).convert('RGB')).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    d = g - np.maximum(r, b)
    al = np.clip(1 - (d - 25) / 60, 0, 1)
    al = cv2.GaussianBlur(al, (0, 0), .7)
    g2 = np.minimum(g, np.maximum(r, b) * 1.02); a[..., 1] = np.where(d > 0, g2, g)
    out = np.dstack([np.clip(a, 0, 255), al * 255]).astype(np.uint8)
    im = Image.fromarray(out, 'RGBA'); im = im.crop(im.getbbox()); im.save(dst); print(dst, im.size)
