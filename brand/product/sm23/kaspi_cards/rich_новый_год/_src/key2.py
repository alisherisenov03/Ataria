"""Хромакей с полным подавлением зелени (для стекла и хрома)."""
import sys, numpy as np, cv2
from PIL import Image
def key(src, crop=None):
    a = np.array(Image.open(src).convert('RGB')).astype(np.float32)
    if crop: x0, y0, x1, y1 = crop; a = a[y0:y1, x0:x1]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; mx = np.maximum(r, b)
    d = g - mx
    al = np.clip(1 - (d - 20) / 90, 0, 1)
    al = cv2.GaussianBlur(al, (0, 0), .7)
    a[..., 1] = np.minimum(g, mx * 1.0 + 4)                     # despill
    im = Image.fromarray(np.dstack([np.clip(a, 0, 255), al * 255]).astype(np.uint8), 'RGBA')
    return im.crop(im.getbbox())
if __name__ == '__main__':
    for spec in sys.argv[1:]:
        src, dst, *c = spec.split(':'); crop = tuple(map(int, c[0].split(','))) if c else None
        im = key(src, crop); im.save(dst); print(dst, im.size)
