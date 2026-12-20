"""Сборка видео: биты (озвучка + анимация) → кадры cairo → ffmpeg (H.264, 1080x1920, 30 fps)."""
import os
import subprocess
import wave
import hashlib
import cairo
from gfx import W, H

FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
VOICES = os.environ.get("PIPER_VOICES", "/tmp/claude-0/s/263695780513/scratchpad/tts")
CACHE = os.path.join(HERE, ".tts_cache")
os.makedirs(CACHE, exist_ok=True)


# Эмоции/тембры: голос (CC0: dmitri — ведущий-инструктор, denis — «ученик»), темп, «живость» интонации
# (noise/noise_w у Piper: выше — меньше монотонности), высота тона (pitch через asetrate без изменения темпа).
PRESETS = {
    "hook":    dict(voice="ru_RU-dmitri-medium", speed=1.12, noise=0.78, noise_w=0.95, pitch=1.05),
    "student": dict(voice="ru_RU-denis-medium",  speed=1.18, noise=0.85, noise_w=1.0,  pitch=1.07),
    "drama":   dict(voice="ru_RU-dmitri-medium", speed=0.97, noise=0.66, noise_w=0.85, pitch=0.95),
    "warm":    dict(voice="ru_RU-dmitri-medium", speed=1.06, noise=0.72, noise_w=0.9,  pitch=1.01),
    "calm":    dict(voice="ru_RU-dmitri-medium", speed=1.02, noise=0.62, noise_w=0.8,  pitch=0.98),
    "fun":     dict(voice="ru_RU-dmitri-medium", speed=1.12, noise=0.8,  noise_w=1.0,  pitch=1.06),
    "plain":   dict(voice="ru_RU-dmitri-medium", speed=1.05, noise=0.667, noise_w=0.8, pitch=1.0),
}


def tts(text, voice="ru_RU-dmitri-medium", speed=1.0, noise=0.667, noise_w=0.8, pitch=1.0):
    """Озвучка через Piper (офлайн) + сдвиг высоты тона. Возвращает путь к wav и длительность."""
    key = hashlib.md5(f"{voice}|{speed}|{noise}|{noise_w}|{pitch}|{text}".encode()).hexdigest()[:16]
    out = os.path.join(CACHE, key + ".wav")
    if not os.path.exists(out):
        model = os.path.join(VOICES, voice + ".onnx")
        raw = out + ".raw.wav"
        subprocess.run(["python3", "-m", "piper", "-m", model, "-f", raw,
                        "--length-scale", str(round(1.0 / speed, 3)),
                        "--noise-scale", str(noise), "--noise-w-scale", str(noise_w),
                        "--sentence-silence", "0.22"],
                       input=text.encode(), check=True, capture_output=True)
        af = (f"asetrate=22050*{pitch},aresample=22050,atempo={1 / pitch:.4f}," if pitch != 1.0 else "")
        # лёгкая «радийность»: компрессия + чуть ярче верх
        af += "acompressor=threshold=-20dB:ratio=3:attack=5:release=80,treble=g=2:f=4000"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", af, "-ar", "22050", "-ac", "1", out], check=True)
        os.remove(raw)
    with wave.open(out) as w:
        dur = w.getnframes() / w.getframerate()
    return out, dur


def tts_lines(lines):
    """lines: [(текст, пресет), ...] → один wav (склейка с паузой 0.15 с)."""
    parts = [tts(t, **PRESETS[p]) for t, p in lines]
    if len(parts) == 1:
        return parts[0]
    key = hashlib.md5("|".join(w for w, _ in parts).encode()).hexdigest()[:16]
    out = os.path.join(CACHE, "cat_" + key + ".wav")
    if not os.path.exists(out):
        import struct
        frames = b""
        gap = b"\x00\x00" * int(22050 * 0.15)
        for i, (w, _) in enumerate(parts):
            with wave.open(w) as r:
                frames += r.readframes(r.getnframes())
            if i < len(parts) - 1:
                frames += gap
        with wave.open(out, "wb") as o:
            o.setnchannels(1); o.setsampwidth(2); o.setframerate(22050)
            o.writeframes(frames)
    with wave.open(out) as w:
        dur = w.getnframes() / w.getframerate()
    return out, dur


class Beat:
    """Фрагмент ролика. draw(cr, t, sec, beat) — t: 0..1 по длительности бита.
    say — текст одним голосом (preset), или lines=[(текст, пресет), ...] — несколько тембров подряд.
    sfx — (вид, секунда) или список таких пар."""

    def __init__(self, draw, say=None, sub=None, min_dur=1.5, pad=0.5, sfx=None, voice=None, preset="plain", lines=None):
        self.draw, self.min_dur, self.pad = draw, min_dur, pad
        self.sfx = [sfx] if isinstance(sfx, tuple) else (sfx or [])
        self.auto = lines is None and preset == "plain"
        self.lines = lines or ([(say, preset)] if say else [])
        self.say = " ".join(t for t, _ in self.lines) or None
        self.sub = sub if sub is not None else self.say
        self.voice = voice
        self.wav, self.audio_dur = None, 0.0

    def prepare(self, voice=None, speed=None):
        if self.lines:
            self.wav, self.audio_dur = tts_lines(self.lines)
        self.dur = max(self.min_dur, self.audio_dur + self.pad)


def subtitle_chunks(text, n_words=7):
    """Делит фразу на куски по ~n слов (для субтитров-«титров»)."""
    if not text:
        return []
    words = text.split()
    return [" ".join(words[i:i + n_words]) for i in range(0, len(words), n_words)]


ROLE_BY_DRAW = {"b_hook": "hook", "b_setup": "warm", "b_question": "q", "b_q": "q", "b_wrong": "drama",
                "b_right": "warm", "b_rule": "calm", "b_trick": "fun", "draw": "warm"}


def _lively(text, role):
    """Лёгкая правка текста под живую интонацию."""
    import re
    if role == "warm":
        text = re.sub(r"^Правильно\s+—\s+(\w)", lambda m: "Правильно! " + m.group(1).upper(), text)
    if role == "drama":
        text = text.replace("Это ошибка.", "Это ошибка!")
    if role == "fun":
        text = text.replace("Как запомнить:", "Как запомнить?").replace("Как запомнить?", "Как запомнить? Легко!")
    return text


def auto_liven(b):
    """Если пресеты не заданы явно — раздать роли по типу бита: ведущий + «ученик» на вопросе."""
    if not b.auto or not b.lines:
        return
    role = ROLE_BY_DRAW.get(b.draw.__name__, "warm")
    text = b.lines[0][0]
    if role == "q":
        b.lines = [("Твой вариант?", "hook"), ("Хм… Кажется, я знаю!", "student")]
        b.sfx += [("tick", 1.6 + 0.5 * k) for k in range(4)]
    else:
        b.lines = [(_lively(text, role), role)]
        if b.sub == text:
            b.sub = b.lines[0][0]
    b.say = " ".join(t for t, _ in b.lines)


def render(beats, out_path, voice="ru_RU-dmitri-medium", speed=1.05, music=None, whoosh=True):
    for i, b in enumerate(beats):
        auto_liven(b)
        b.prepare(voice, speed)
        if whoosh and i > 0 and not any(k == "whoosh" for k, _ in b.sfx):
            b.sfx.insert(0, ("whoosh", -0.12))
    total = sum(b.dur for b in beats)
    nframes = int(total * FPS)
    tmp_video = out_path + ".noaudio.mp4"
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", tmp_video],
        stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    starts, acc = [], 0.0
    for b in beats:
        starts.append(acc)
        acc += b.dur
    bi = 0
    for f in range(nframes):
        sec = f / FPS
        while bi < len(beats) - 1 and sec >= starts[bi + 1]:
            bi += 1
        b = beats[bi]
        local = sec - starts[bi]
        cr = cairo.Context(surf)
        b.draw(cr, local / b.dur, local, b)
        proc.stdin.write(surf.get_data())
    proc.stdin.close()
    proc.wait()

    # аудио-дорожка: озвучка битов + звуковые эффекты
    inputs, filters, labels = [], [], []
    idx = 0
    for b, st in zip(beats, starts):
        if b.wav:
            inputs += ["-i", b.wav]
            ms = int((st + 0.12) * 1000)
            filters.append(f"[{idx}:a]aresample=44100,adelay={ms}|{ms},apad[a{idx}]")
            labels.append(f"[a{idx}]")
            idx += 1
        for kind, at in b.sfx:
            ms = int((st + at) * 1000)
            vol = {"ok": 0.35, "bad": 0.5, "crash": 0.8, "whoosh": 0.22, "tick": 0.18, "pop": 0.3}[kind]
            src = {
                "ok": "sine=frequency=880:duration=0.12,afade=t=out:st=0.05:d=0.07",
                "bad": "sine=frequency=180:duration=0.35,afade=t=out:st=0.1:d=0.25",
                "crash": "anoisesrc=d=0.6:c=brown:a=0.9,afade=t=out:st=0.05:d=0.55",
                "whoosh": "anoisesrc=d=0.4:c=pink:a=0.8,highpass=f=600,lowpass=f=6000,afade=t=in:d=0.18,afade=t=out:st=0.18:d=0.22",
                "tick": "sine=frequency=1500:duration=0.035,afade=t=out:st=0.01:d=0.025",
                "pop": "sine=frequency=620:duration=0.08,afade=t=out:st=0.02:d=0.06",
            }[kind]
            inputs += ["-f", "lavfi", "-i", src]
            filters.append(f"[{idx}:a]aresample=44100,volume={vol},adelay={ms}|{ms},apad[a{idx}]")
            labels.append(f"[a{idx}]")
            idx += 1
    if music:
        inputs += ["-stream_loop", "-1", "-i", music]
        filters.append(f"[{idx}:a]aresample=44100,volume=0.07,apad[a{idx}]")
        labels.append(f"[a{idx}]")
        idx += 1
    if labels:
        filters.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,"
                       f"atrim=0:{total:.3f},loudnorm=I=-15:TP=-1.5[aout]")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", tmp_video] + inputs + [
            "-filter_complex", ";".join(filters).replace("[0:a]", "[0:a]"),
            "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            "-shortest", out_path]
        # индексы входов сдвинуты на 1 из-за видео — пересоберём фильтр
        fixed = []
        for fl in filters:
            for k in range(idx, -1, -1):
                fl = fl.replace(f"[{k}:a]", f"[{k + 1}:a]")
            fixed.append(fl)
        cmd[cmd.index("-filter_complex") + 1] = ";".join(fixed)
        subprocess.run(cmd, check=True)
        os.remove(tmp_video)
    else:
        os.replace(tmp_video, out_path)
    return total
