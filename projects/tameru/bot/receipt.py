"""Чеки и выписки: фото чека (OCR Tesseract, рус+каз+англ), PDF-чек, PDF-выписка Kaspi.

Нужно в системе: tesseract-ocr с языками rus, kaz (apt: tesseract-ocr tesseract-ocr-rus tesseract-ocr-kaz)
и pdftotext (poppler-utils). Без них функции возвращают пустой результат, бот просит написать сумму.
"""
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime

NUM = r"\d{1,3}(?:[ \u00a0]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?"
TOTAL_KEYS = [r"итого\s*к\s*оплате", r"к\s*оплате", r"итого", r"итог", r"барлығы", r"жиыны", r"всего", r"сумма"]
ORG = re.compile(r"(?:ТОО|ИП|АО|TOO|LLP|ЖШС)\s*[«\"']?\s*([^\n«»\"']{2,40})", re.I)


def to_num(s):
    s = s.replace("\u00a0", " ").strip()
    if re.search(r"[.,]\d{1,2}$", s):
        head, dec = re.split(r"[.,](?=\d{1,2}$)", s)
        return float(head.replace(" ", "") + "." + dec)
    return float(s.replace(" ", "").replace(",", "").replace(".", ""))


def ocr_image(path):
    """Текст с фото чека. Пусто, если tesseract не установлен."""
    if not shutil.which("tesseract"):
        return ""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(path)).convert("L")
    if im.width < 1400:  # мелкие фото увеличиваем — tesseract лучше читает
        k = 1400 / im.width
        im = im.resize((1400, int(im.height * k)))
    im = ImageOps.autocontrast(im)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        im.save(f.name)
    try:
        r = subprocess.run(["tesseract", f.name, "stdout", "-l", "rus+kaz+eng", "--psm", "6"],
                           capture_output=True, text=True, timeout=60)
        return r.stdout
    finally:
        os.unlink(f.name)


def pdf_text(path):
    if not shutil.which("pdftotext"):
        return ""
    r = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, timeout=60)
    return r.stdout


def parse_receipt(text, today=None):
    """{'total', 'merchant', 'date'} из текста чека; total=None — сумму не нашли."""
    today = today or datetime.now()
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    total = None
    for key in TOTAL_KEYS:  # приоритет: «итого к оплате» > «к оплате» > «итого» ...
        found = [m for l in lines for m in [re.search(key + r"\W{0,6}(" + NUM + r")", l, re.I)] if m]
        if found:
            total = to_num(found[-1].group(1))
            break
    merchant = ""
    m = ORG.search(text)
    if m:
        merchant = re.sub(r"\s+", " ", m.group(1)).strip(" .,:")
    else:
        for l in lines[:4]:
            if len(re.findall(r"[A-Za-zА-Яа-яӘәҒғҚқҢңӨөҰұҮүІі]", l)) >= 3 and not re.search(r"чек|кассов|бин|иин|рнм|знм", l, re.I):
                merchant = l[:40]
                break
    when = None
    d = re.search(r"(\d{2})[./-](\d{2})[./-](\d{2,4})", text)
    if d:
        y = int(d.group(3))
        y = y + 2000 if y < 100 else y
        try:
            dt = datetime(y, int(d.group(2)), int(d.group(1)), 12)
            if 0 <= (today - dt).days <= 60:
                when = dt
        except ValueError:
            pass
    if total is not None and not 0 < total < 50_000_000:
        total = None
    return {"total": total, "merchant": merchant, "date": when}


# Выписка Kaspi Gold (pdf): «01.12.24   - 2 500,00 ₸   Покупка   MAGNUM»
KASPI_ROW = re.compile(r"^\s*(\d{2}\.\d{2}\.\d{2,4})\s+([+-])\s*(" + NUM + r")\s*₸\s+(\S+(?: \S+)?)\s{2,}(.+?)\s*$")
SPEND_OPS = ("покупк", "сатып", "перевод", "аудар", "снятие", "шешу", "разное")


def parse_statement(text):
    """Строки выписки → [{'date', 'amount', 'op', 'details'}] (только списания). Пусто — не выписка."""
    rows = []
    for l in text.splitlines():
        m = KASPI_ROW.match(l)
        if not m or m.group(2) != "-":
            continue
        op = m.group(4).lower()
        if not any(op.startswith(k) for k in SPEND_OPS):
            continue
        dd, mm, yy = m.group(1).split(".")
        y = int(yy) + 2000 if len(yy) == 2 else int(yy)
        try:
            dt = datetime(y, int(mm), int(dd), 12)
        except ValueError:
            continue
        rows.append({"date": dt, "amount": to_num(m.group(3)), "op": m.group(4), "details": m.group(5).strip()})
    return rows
