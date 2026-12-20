"""CLI: python3 make.py video <scene> [--no-cta]  |  python3 make.py stills <scene>
Рендер видео-разбора в ../media/video/ или контрольных кадров в ../media/preview/.
"""
import os
import sys
import cairo
from gfx import W, H
from scenes import SCENES
from scenes2 import SCENES2
SCENES.update(SCENES2)
from timeline import render

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA = os.path.join(HERE, "..", "media")


def stills(name, cta=True):
    beats = SCENES[name](cta)
    out = os.path.join(MEDIA, "preview")
    os.makedirs(out, exist_ok=True)
    for i, b in enumerate(beats):
        b.prepare("ru_RU-dmitri-medium", 1.05)
        for t in (0.3, 0.9):
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            b.draw(cairo.Context(surf), t, t * b.dur, b)
            surf.write_to_png(os.path.join(out, f"{name}_{i}_{int(t*100)}.png"))
    print("stills ok", out)


def video(name, cta=True):
    beats = SCENES[name](cta)
    out = os.path.join(MEDIA, "video")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f"razbor_{name}{'' if cta else '_product'}.mp4")
    dur = render(beats, path, music=os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "bed.wav"))
    print(f"video ok {path} {dur:.1f}s")


if __name__ == "__main__":
    mode, name = sys.argv[1], sys.argv[2]
    cta = "--no-cta" not in sys.argv
    (stills if mode == "stills" else video)(name, cta)
