# Free "real camera" finish for AI frames.
# usage: python3 camera_look.py in.png out.jpg
# Adds back fine texture, soft highlight roll-off, lens vignette and corner softness,
# tiny edge chromatic aberration and sensor grain. No colour filter / grading.
import sys
import cv2
import numpy as np

inp, out = sys.argv[1], sys.argv[2]
im = cv2.imread(inp).astype(np.float32) / 255.0
H, W = im.shape[:2]
rng = np.random.default_rng(7)

# 1) micro-texture / clarity: bring back fine detail the AI smoothed
blur = cv2.GaussianBlur(im, (0, 0), 1.2)
im = im + (im - blur) * 0.55
mid = cv2.GaussianBlur(im, (0, 0), 12)
im = im + (im - mid) * 0.18

# 2) gentle highlight roll-off
im = np.where(im > 0.8, 0.8 + (im - 0.8) * 0.75, im)

# 3) slightly lifted, warm-neutral shadows like a real raw conversion
im = im * 0.97 + 0.015
im[..., 2] *= 1.008
im[..., 0] *= 0.992

# 4) subtle lens vignette + corner softness
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 1.414
im = im * (1 - 0.13 * r ** 2.2)[..., None]
soft = cv2.GaussianBlur(im, (0, 0), 1.6)
w = np.clip((r - 0.6) / 0.4, 0, 1)[..., None] * 0.6
im = im * (1 - w) + soft * w

# 5) tiny lateral chromatic aberration at the edges
def scale(ch, s):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
    return cv2.warpAffine(ch, M, (W, H), borderMode=cv2.BORDER_REFLECT)

im[..., 2] = scale(im[..., 2], 1.0006)
im[..., 0] = scale(im[..., 0], 0.9994)

# 6) sensor grain: luminance, stronger in shadows, slightly clumped
lum = cv2.cvtColor(np.clip(im, 0, 1), cv2.COLOR_BGR2GRAY)
g = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.6)
im = im + g[..., None] * (0.009 + 0.013 * (1 - lum))[..., None]
im = im + cv2.GaussianBlur(rng.normal(0, 1, (H, W, 3)).astype(np.float32), (0, 0), 1.5) * 0.002

cv2.imwrite(out, (np.clip(im, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
