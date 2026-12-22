#!/usr/bin/env python3
"""Сборка Reels 1080x1920 по плану JSON. Прямые склейки, J-cut, скорость, наезд, текст в безопасной зоне.

  python3 tools/reels/montage.py план.json            собрать
  python3 tools/reels/montage.py план.json --check    только проверить план

{ "out": "ролик.mp4", "fps": 30, "music": "трек.mp3", "music_db": -18,
  "clips": [ {"file":"a.mp4","in":2.0,"out":3.2},
             {"file":"b.mp4","in":5,"out":8,"speed":2,"j":0.3,"zoom":[1.0,1.08],"focus":[0.5,0.4],"db":0,"mute":false} ],
  "texts": [ {"text":"Всё ещё месите руками?","from":0,"to":2.5,"y":320,"size":84} ] }

Пути считаются от папки плана. j = на сколько секунд звук клипа начинается раньше его картинки (0.2-0.6).
При speed != 1 звук клипа по умолчанию выключен (ускоренный звук дешёвый); включить: "mute": false.
Музыка: только разрешённая бизнесу (Meta Sound Collection). Готовое проверить: analyze.py --sheet.
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
SAFE = (120, 280, 960, 1240); LOW_Y, LOW_X = 840, 780   # ниже y=840 справа кнопки
FONT = os.path.join(os.path.dirname(__file__), "../../brand/fonts_hand/Montserrat[wght].ttf")

def run(c):
    r = subprocess.run(c, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-1500:])
    return r

def probe(p):
    j = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p]).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    return float(v.get("duration") or j["format"]["duration"]), any(s["codec_type"] == "audio" for s in j["streams"]), v["width"], v["height"]

def text_png(t, path):
    f = ImageFont.truetype(FONT, t.get("size", 84)); size = f.size
    probe_d = ImageDraw.Draw(Image.new("L", (1, 1))); y = t.get("y", 320)
    while True:
        f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([800])
        def wrap(right):
            lines = []
            for part in t["text"].split("\n"):
                cur = ""
                for w in part.split():
                    n = (cur + " " + w).strip()
                    if cur and probe_d.textlength(n, f) > right - SAFE[0]: lines.append(cur); cur = w
                    else: cur = n
                lines.append(cur)
            return lines
        lh = int(size * 1.16); lines = wrap(SAFE[2]); right = SAFE[2]
        if y + lh * len(lines) > LOW_Y: right = LOW_X; lines = wrap(right)
        if (max(probe_d.textlength(l, f) for l in lines) <= right - SAFE[0] and y >= SAFE[1]
                and y + lh * len(lines) <= SAFE[3] and len(lines) <= 4): break
        size -= 4
        if size < 44: raise ValueError(f'текст не помещается в безопасную зону: "{t["text"]}" (y={y})')
    cx = (SAFE[0] + right) // 2; im = Image.new("RGBA", (W, H)); sh = Image.new("RGBA", (W, H)); d, s = ImageDraw.Draw(im), ImageDraw.Draw(sh)
    for i, l in enumerate(lines):
        x = cx - probe_d.textlength(l, f) / 2; yy = y + i * lh
        s.text((x, yy + 4), l, font=f, fill=(0, 0, 0, 230), stroke_width=6, stroke_fill=(0, 0, 0, 200))
        d.text((x, yy), l, font=f, fill=t.get("color", "#FFFFFF"))
    Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)), im).save(path)

def check(p, base):
    err, warn, tl = [], [], 0
    for i, c in enumerate(p["clips"]):
        c["path"] = os.path.join(base, c["file"])
        if not os.path.exists(c["path"]): err.append(f"клип {i+1}: нет файла {c['file']}"); continue
        dur, c["audio"], w, h = probe(c["path"]); sp = c.setdefault("speed", 1)
        c.setdefault("in", 0); c.setdefault("out", dur)
        if not 0 <= c["in"] < c["out"] <= dur + .05: err.append(f"клип {i+1}: in/out вне файла ({dur:.2f} с)")
        c["len"] = round((c["out"] - c["in"]) / sp * p["fps"]) / p["fps"]; c["at"] = tl; j = c.setdefault("j", 0)
        if j and (j > c["in"] or j > tl or j > .8): err.append(f"клип {i+1}: j={j} больше запаса звука до in или предыдущего плана")
        if j and sp != 1: err.append(f"клип {i+1}: j вместе со speed не поддержан")
        if min(w, h) < 1080: warn.append(f"клип {i+1}: исходник {w}x{h}, будет мягче")
        if w > h: warn.append(f"клип {i+1}: горизонтальный, обрежется по бокам (focus)")
        tl += c["len"]
    if tl > 180: warn.append("длиннее 3 минут: Instagram не рекомендует неподписчикам")
    if p["clips"] and p["clips"][0].get("len", 0) > 3: warn.append("первый план дольше 3 с: уверены, что держит?")
    for t in p.get("texts", []):
        if not t["from"] < t["to"] <= tl + .05: err.append(f'текст "{t["text"]}": время вне ролика ({tl:.1f} с)')
        elif len(t["text"].split()) / (t["to"] - t["from"]) > 3.5: warn.append(f'текст "{t["text"]}": не успеют прочитать')
    if p.get("music") and not os.path.exists(os.path.join(base, p["music"])): err.append("нет файла музыки")
    return err, warn, tl

def build(p, base, total):
    fps = p["fps"]; out = os.path.join(base, p["out"])
    with tempfile.TemporaryDirectory() as T:
        def one(x):
            i, c = x; n = round(c["len"] * fps); z0, z1 = c.get("zoom", [1, 1]); fx, fy = c.get("focus", [.5, .5])
            vf = (f"setpts=(PTS-STARTPTS)/{c['speed']},fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
                  f"crop={W}:{H}:(iw-{W})*{fx}:(ih-{H})*{fy},setsar=1")
            if z0 != 1 or z1 != 1:   # x2 перед наездом, чтобы не дрожало
                vf += (f",scale={W*2}:{H*2},zoompan=z='{z0}+({z1}-{z0})*on/{max(1,n-1)}':x='(iw-iw/zoom)*{fx}':y='(ih-ih/zoom)*{fy}'"
                       f":d=1:s={W}x{H}:fps={fps}")
            vf += ",tpad=stop_mode=clone:stop_duration=1,format=yuv420p"
            run(["ffmpeg", "-v", "error", "-y", "-ss", str(c["in"]), "-t", str(c["out"] - c["in"]), "-i", c["path"], "-an", "-vf", vf,
                 "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-video_track_timescale", "90000", f"{T}/{i}.mp4"])
        with ThreadPoolExecutor(2) as ex: list(ex.map(one, enumerate(p["clips"])))
        open(f"{T}/l.txt", "w").write("".join(f"file '{T}/{i}.mp4'\n" for i in range(len(p["clips"]))))
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{T}/l.txt"]; F, n, v = [], 1, "0:v"
        for k, t in enumerate(p.get("texts", [])):
            text_png(t, f"{T}/t{k}.png"); cmd += ["-loop", "1", "-t", str(total), "-i", f"{T}/t{k}.png"]
            F.append(f"[{v}][{n}:v]overlay=enable='between(t,{t['from']},{t['to']})':shortest=0:eof_action=pass[v{k}]"); v = f"v{k}"; n += 1
        A = []
        for c in p["clips"]:
            if not c["audio"] or c.get("mute", c["speed"] != 1): continue
            j = c["j"]; L = c["len"] + j; sp = c["speed"]; te = []
            while sp > 2: te.append("atempo=2"); sp /= 2
            while sp < .5: te.append("atempo=0.5"); sp /= .5
            te.append(f"atempo={sp}")
            cmd += ["-ss", str(c["in"] - j), "-t", str(c["out"] - c["in"] + j), "-i", c["path"]]; ms = round((c["at"] - j) * 1000)
            F.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,{','.join(te)},volume={c.get('db', 0)}dB,"
                     f"afade=t=in:d={max(.02, j * .5):.3f},afade=t=out:st={max(0, L - .03):.3f}:d=0.03,adelay={ms}|{ms}[a{n}]"); A.append(f"[a{n}]"); n += 1
        if p.get("music"):
            cmd += ["-stream_loop", "-1", "-i", os.path.join(base, p["music"])]
            F.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total},volume={p.get('music_db', -18)}dB,afade=t=out:st={max(0, total - .3)}:d=0.3[a{n}]"); A.append(f"[a{n}]"); n += 1
        if A: F.append(f"{''.join(A)}amix=inputs={len(A)}:normalize=0:duration=longest,apad,atrim=0:{total}[mix]")
        raw = f"{T}/raw.mov"
        cmd += ["-filter_complex", ";".join(F)] if F else []
        cmd += ["-map", f"[{v}]" if v != "0:v" else v] + (["-map", "[mix]", "-c:a", "pcm_s16le"] if A else []) + \
               ["-t", str(total), "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-maxrate", "20M", "-bufsize", "40M", "-pix_fmt", "yuv420p",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", raw]
        run(cmd); af = []
        if A:   # громкость в два прохода: -14 LUFS, пик -1.5 дБ
            e = run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-vn", "-f", "null", "-"]).stderr
            m = json.loads(e[e.rfind("{"):e.rfind("}") + 1])
            if "inf" not in m["input_i"]:
                af = ["-af", f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"]
        run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-c:v", "copy", *af, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", out])
    return out

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"): print(__doc__); sys.exit(0)
    f = sys.argv[1]; p = json.load(open(f, encoding="utf8")); p.setdefault("fps", 30); base = os.path.dirname(os.path.abspath(f))
    err, warn, total = check(p, base)
    for w in warn: print("⚠", w)
    for e in err: print("✗", e)
    if err: sys.exit(1)
    print(f"план: {len(p['clips'])} клипов, {total:.1f} с")
    if "--check" not in sys.argv: print("готово:", build(p, base, total))
