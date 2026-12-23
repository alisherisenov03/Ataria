"""Kitchen panorama (Poly Haven studio_country_hall, CC0) -> soft background + light map for the viewer.
python bake.py pano_4k.hdr out_folder"""
import sys, numpy as np
from PIL import Image
from scipy.signal import fftconvolve
def rd(p):
    f = open(p, 'rb')
    while f.readline().strip(): pass
    _, h, _, w = f.readline().split(); h, w = int(h), int(w); b = np.frombuffer(f.read(), np.uint8); o = np.empty((h, w, 4), np.uint8); i = 0
    b = b.tobytes()
    for y in range(h):
        i += 4
        for c in range(4):
            x = 0; row = bytearray()
            while x < w:
                n = b[i]; i += 1
                if n > 128: row += b[i:i + 1] * (n - 128); i += 1; x += n - 128
                else: row += b[i:i + n]; i += n; x += n
            o[y, :, c] = np.frombuffer(bytes(row), np.uint8)
    e = np.ldexp(1.0, o[..., 3].astype(int) - 136); return (o[..., :3] * e[..., None]).astype(np.float32)
a = rd(sys.argv[1]); H, W = a.shape[:2]; print(a.shape, a.mean((0, 1)), a.max())
b = a.reshape(H // 2, 2, W // 2, 2, 3).mean((1, 3)); h, w = b.shape[:2]
lum = b.mean(2); y, x = np.unravel_index(np.argsort(-lum.ravel())[:3000], lum.shape); print('bright u,v', np.histogram(x / w, 20, (0, 1))[0], np.histogram(y / h, 10, (0, 1))[0])
# light map: 1024 x 512, stored as (v / 40)^(1/4)
e = b.reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3)); k = .32 / e.mean(); e = e * k; print('gain', k, 'max', e.max())
Image.fromarray((np.clip(e / 40, 0, 1) ** .25 * 255 + .5).astype(np.uint8)).save(sys.argv[2] + '/kitchen-light.jpg', quality=92, subsampling=0, optimize=True)
# background: lens blur (round disc), wider towards the poles, then a soft photographic curve
R = 11; yy, xx = np.mgrid[-R:R + 1, -R:R + 1]; d = np.clip(R + .5 - np.hypot(xx, yy), 0, 1); d /= d.sum()
c = np.minimum(a[int(H * .2) - 40:int(H * .8) + 40] * k, 9); pad = np.concatenate([c[:, -40:], c, c[:, :40]], 1)   # rows 20-80 % of the height, see makeKitchen
s = np.stack([fftconvolve(pad[..., i], d, 'same') for i in range(3)], 2)[40:-40, 40:-40]
s = np.clip(s, 0, None) * float(sys.argv[3] if len(sys.argv) > 3 else 1.25)
g = np.array([1.03, 1.0, .95]); s = s * g; t = (s * (2.51 * s + .03)) / (s * (2.43 * s + .59) + .14); t = np.clip(t, 0, 1); t = np.where(t < .0031308, t * 12.92, 1.055 * t ** (1 / 2.4) - .055)
Image.fromarray((t * 255 + .5).astype(np.uint8)).save(sys.argv[2] + '/kitchen-back.jpg', quality=80, optimize=True, progressive=True)
