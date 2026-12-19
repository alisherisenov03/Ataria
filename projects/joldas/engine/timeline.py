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


def tts(text, voice="ru_RU-dmitri-medium", speed=1.0):
    """Озвучка через Piper (офлайн). Возвращает путь к wav и длительность."""
    key = hashlib.md5(f"{voice}|{speed}|{text}".encode()).hexdigest()[:16]
    out = os.path.join(CACHE, key + ".wav")
    if not os.path.exists(out):
        model = os.path.join(VOICES, voice + ".onnx")
        subprocess.run(["python3", "-m", "piper", "-m", model, "-f", out,
                        "--length-scale", str(round(1.0 / speed, 3)),
                        "--sentence-silence", "0.25"],
                       input=text.encode(), check=True, capture_output=True)
    with wave.open(out) as w:
        dur = w.getnframes() / w.getframerate()
    return out, dur


class Beat:
    """Фрагмент ролика. draw(cr, t, sec, beat) — t: 0..1 по длительности бита."""

    def __init__(self, draw, say=None, sub=None, min_dur=1.5, pad=0.5, sfx=None, voice=None):
        self.draw, self.say, self.min_dur, self.pad, self.sfx = draw, say, min_dur, pad, sfx
        self.sub = sub if sub is not None else say
        self.voice = voice
        self.wav, self.audio_dur = None, 0.0

    def prepare(self, voice, speed):
        if self.say:
            self.wav, self.audio_dur = tts(self.say, self.voice or voice, speed)
        self.dur = max(self.min_dur, self.audio_dur + self.pad)


def subtitle_chunks(text, n_words=7):
    """Делит фразу на куски по ~n слов (для субтитров-«титров»)."""
    if not text:
        return []
    words = text.split()
    return [" ".join(words[i:i + n_words]) for i in range(0, len(words), n_words)]


def render(beats, out_path, voice="ru_RU-dmitri-medium", speed=1.05, music=None):
    for b in beats:
        b.prepare(voice, speed)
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
        if b.sfx:
            kind, at = b.sfx
            ms = int((st + at) * 1000)
            if kind == "ok":
                src = "sine=frequency=880:duration=0.12,afade=t=out:st=0.05:d=0.07"
                inputs += ["-f", "lavfi", "-i", src]
                filters.append(f"[{idx}:a]aresample=44100,volume=0.35,adelay={ms}|{ms},apad[a{idx}]")
            elif kind == "bad":
                src = "sine=frequency=180:duration=0.35,afade=t=out:st=0.1:d=0.25"
                inputs += ["-f", "lavfi", "-i", src]
                filters.append(f"[{idx}:a]aresample=44100,volume=0.5,adelay={ms}|{ms},apad[a{idx}]")
            elif kind == "crash":
                src = "anoisesrc=d=0.6:c=brown:a=0.9,afade=t=out:st=0.05:d=0.55"
                inputs += ["-f", "lavfi", "-i", src]
                filters.append(f"[{idx}:a]aresample=44100,volume=0.8,adelay={ms}|{ms},apad[a{idx}]")
            labels.append(f"[a{idx}]")
            idx += 1
    if music:
        inputs += ["-stream_loop", "-1", "-i", music]
        filters.append(f"[{idx}:a]aresample=44100,volume=0.10,apad[a{idx}]")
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
