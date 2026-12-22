#!/usr/bin/env python3
"""Технический разбор вертикального ролика: склейки, темп, хук, свет, звук, петля.

  python3 tools/reels/analyze.py ролик.mp4 [ещё.mp4 ...] [--sheet ПАПКА] [--json]

Что НЕ умеет: понимать смысл, вкус и текст. Для этого смотреть лист кадров (--sheet) глазами.
Склейки: резкие ловятся надёжно; плавные наплывы и спрятанные (whip/match) могут не найтись,
а вспышка или резкая смена света может дать ложную.
Нужно: ffmpeg, pip install opencv-python-headless numpy
"""
import argparse, json, os, re, statistics as st, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np
cv2.setNumThreads(1)

W, H = 90, 160

def probe(p):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p],
                                  capture_output=True, text=True, check=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    n, d = v["avg_frame_rate"].split("/")
    return dict(w=v["width"], h=v["height"], fps=float(n) / float(d or 1) if float(d or 1) else 0,
                dur=float(j["format"]["duration"]), audio=any(s["codec_type"] == "audio" for s in j["streams"]))

def frames(p, fps):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", f"fps={fps},scale={W}:{H}", "-pix_fmt", "bgr24",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)

def cuts(F, fps):
    """Склейка = скачок и по цвету, и по картинке, заметно выше соседних кадров."""
    hs = []
    for f in F:
        h = cv2.calcHist([cv2.cvtColor(f, cv2.COLOR_BGR2HSV)], [0, 1, 2], None, [12, 6, 6], [0, 180, 0, 256, 0, 256])
        hs.append(cv2.normalize(h, None, 1, 0, cv2.NORM_L1).flatten())
    G = [cv2.GaussianBlur(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (5, 5), 0).astype(np.float32) for f in F]
    hd = np.array([np.abs(a - b).sum() / 2 for a, b in zip(hs, hs[1:])])
    pd = np.array([np.abs(a - b).mean() for a, b in zip(G, G[1:])])
    out, last = [], -99
    for i in range(len(pd)):
        nb = np.r_[pd[max(0, i - 6):i], pd[i + 1:i + 7]]
        base = np.median(nb) if len(nb) else 0
        if pd[i] > 12 and pd[i] > 2.5 * base + 4 and hd[i] > .22 and i - last > .2 * fps:
            out.append((i + 1) / fps); last = i
    return out, pd

def sound(p):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-af", "ebur128=peak=true,silencedetect=n=-40dB:d=0.4", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = e[e.rfind("Summary:"):]
    I, P = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", tail), re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", tail)
    return dict(lufs=float(I[1]) if I else None, peak=float(P[1]) if P else None,
                silence=round(sum(map(float, re.findall(r"silence_duration: ([\d.]+)", e))), 1))

def analyze(p):
    m = probe(p); fps = min(15, m["fps"] or 15); F = frames(p, fps)
    c, pd = cuts(F, fps); d = m["dur"]; e = [0] + c + [d]; shots = [b - a for a, b in zip(e, e[1:])]
    hsv = np.stack([cv2.cvtColor(f, cv2.COLOR_BGR2HSV) for f in F[::5]]).astype(float)
    a, z = F[0].astype(float), F[-1].astype(float)
    r = dict(file=os.path.basename(p), size=f'{m["w"]}x{m["h"]}', fps=round(m["fps"], 1), dur=round(d, 1),
             cuts=len(c), shot_med=round(st.median(shots), 2), shot_max=round(max(shots), 1), cuts_per_10s=round(len(c) / d * 10, 1),
             first_cut=round(c[0], 2) if c else None, cuts_3s=sum(x < 3 for x in c),
             motion_3s=round(float(pd[:int(3 * fps)].mean()), 1), motion=round(float(pd.mean()), 1),
             bright=round(hsv[..., 2].mean() / 255, 2), sat=round(hsv[..., 1].mean() / 255, 2),
             black_start=round(next((i for i, f in enumerate(F) if f.mean() > 16), len(F)) / fps, 2),
             loop_diff=round(float(np.abs(a - z).mean()), 1), cut_times=[round(x, 2) for x in c])
    r.update(sound(p) if m["audio"] else dict(lufs=None, peak=None, silence=None))
    return r, m

def work(x):
    p, out = x
    try:
        r, m = analyze(p); r["notes"] = notes(r)
        if out: r["sheet"] = sheet(p, m, out)
        return r
    except Exception as e: return dict(file=p, error=str(e))

def notes(r):
    n = []; w, h = map(int, r["size"].split("x"))
    if abs(w / h - 9 / 16) > .01: n.append("не 9:16")
    if w < 1080: n.append(f"ширина {w}, нужно 1080")
    if r["lufs"] is None: n.append("нет звука")
    elif r["lufs"] == float("-inf") or r["lufs"] < -24: n.append(f'очень тихо ({r["lufs"]} LUFS)')
    if r["peak"] is not None and r["peak"] > -0.5: n.append(f'пик {r["peak"]} dBFS, возможен хрип')
    if r["black_start"]: n.append(f'ЧЁРНОЕ НАЧАЛО {r["black_start"]} с: обрезать')
    if r["motion_3s"] < 1.5 and not r["cuts_3s"]: n.append("первые 3 с почти неподвижны")
    if r["bright"] < .3: n.append("тёмная картинка")
    if r["shot_max"] > 6: n.append(f'есть кадр {r["shot_max"]} с без найденной склейки: проверить, держит ли его действие')
    return n

def sheet(p, m, out):
    """Сверху первые 3 с через 0,5 с, ниже весь ролик равномерно."""
    d = m["dur"]; t = [min(x * .5, d - .1) for x in range(6)] + [d * (i + .5) / 12 for i in range(12)]
    cap = cv2.VideoCapture(p); im = []
    for x in t:
        cap.set(cv2.CAP_PROP_POS_MSEC, max(0, x) * 1000); ok, f = cap.read()
        f = cv2.resize(f, (216, 384)) if ok else np.zeros((384, 216, 3), np.uint8)
        cv2.rectangle(f, (0, 0), (70, 24), (0, 0, 0), -1)
        cv2.putText(f, f"{x:.1f}s", (4, 18), 0, .55, (255, 255, 255), 1, cv2.LINE_AA); im.append(f)
    o = os.path.join(out, os.path.splitext(os.path.basename(p))[0] + "_кадры.jpg")
    ok, b = cv2.imencode(".jpg", np.vstack([np.hstack(im[i:i + 6]) for i in (0, 6, 12)]), [1, 82]); b.tofile(o); return o

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="+"); ap.add_argument("--sheet"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args(); bad = 0
    if a.sheet: os.makedirs(a.sheet, exist_ok=True)
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex: res = list(ex.map(work, [(p, a.sheet) for p in a.files]))
    for r in res:
        if "error" in r: print(f'{r["file"]}: ошибка {r["error"]}', file=sys.stderr); bad = 1; continue
        if a.json: print(json.dumps(r, ensure_ascii=False)); continue
        print(f'\n{r["file"]}  {r["size"]} {r["fps"]}к/с {r["dur"]}с')
        print(f'  склеек {r["cuts"]} ({r["cuts_per_10s"]} на 10с), кадр медиана {r["shot_med"]}с, самый длинный {r["shot_max"]}с, первая склейка {r["first_cut"]}')
        print(f'  движение: первые 3с {r["motion_3s"]}, всего {r["motion"]} | свет {r["bright"]}, цвет {r["sat"]} | звук {r["lufs"]} LUFS, пик {r["peak"]}, тишина {r["silence"]}с | петля {r["loop_diff"]}')
        print("  замечания:", "; ".join(r["notes"]) or "технически чисто")
    sys.exit(bad)
