"""Голосовые сообщения → текст. Офлайн, faster-whisper (large-v3-turbo, ~1.6 ГБ: казахский распознаёт заметно лучше, чем small).
Аудио декодируем через ffmpeg (не через PyAV), поэтому подходит любой формат WhatsApp/Telegram (ogg/opus, m4a, mp3).
"""
import os
import subprocess

import numpy as np

_model = None
MODEL = os.environ.get("TAMERU_WHISPER", "large-v3-turbo")


def _load():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(MODEL, device="cpu", compute_type="int8")
    return _model


def decode(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def transcribe(path, lang=None):
    """lang=None — автоопределение (русский/казахский); вернёт текст одной строкой."""
    segs, info = _load().transcribe(decode(path), language=lang, vad_filter=True,
                                    initial_prompt="Потратил 4500 на продукты. Такси 2000 тенге. Азық-түлікке 4500 теңге жұмсадым. Жалақы 350 000.")
    return " ".join(s.text.strip() for s in segs).strip()


if __name__ == "__main__":
    import sys
    print(transcribe(sys.argv[1]))
