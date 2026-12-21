"""Тона кожи для 3D-аватарок — локально, без генерации: маска кожи по цвету + сдвиг яркости.
Запуск: python3 tools/avatar_tones.py  → brand/avatars/a{1..6}-t{0..3}.webp (384 px).
"""
import os
import sys, numpy as np
from PIL import Image, ImageFilter
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "brand")
# тон: (множитель яркости, множитель насыщенности, сдвиг оттенка °)
TONES = {1: (1.10, 0.80, 2), 2: (0.80, 1.05, -2), 3: (0.60, 1.12, -4)}

def skin_mask(rgb):
    hsv = np.asarray(Image.fromarray(rgb).convert("HSV")).astype(float)
    h, s, v = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    m = ((h < 30) | (h > 345)) & (s > 0.12) & (s < 0.75) & (v > 0.30)
    im = Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
    return np.asarray(im).astype(float) / 255

def recolor(path, tone):
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im)
    rgb = a[..., :3]
    m = skin_mask(rgb)[..., None]
    hsv = np.asarray(Image.fromarray(rgb).convert("HSV")).astype(float)
    k, sat, dh = TONES[tone]
    hsv[..., 0] = (hsv[..., 0] + dh * 255 / 360) % 255
    hsv[..., 1] = np.clip(hsv[..., 1] * sat, 0, 255)
    hsv[..., 2] = np.clip(hsv[..., 2] * k + (12 if k > 1 else 0), 0, 255)
    new = np.asarray(Image.fromarray(hsv.astype("uint8"), "HSV").convert("RGB")).astype(float)
    out = rgb * (1 - m) + new * m
    return Image.fromarray(np.dstack([out.astype("uint8"), a[..., 3]]), "RGBA")

if __name__ == "__main__":
    os.makedirs(f"{SRC}/avatars", exist_ok=True)
    for i in range(1, 7):
        p = f"{SRC}/avatar-{i}.png"
        for t in range(4):
            im = Image.open(p).convert("RGBA") if t == 0 else recolor(p, t)
            im.resize((384, 384), Image.LANCZOS).save(f"{SRC}/avatars/a{i}-t{t}.webp", "WEBP", quality=86, method=6)
    print("готово: brand/avatars/")
