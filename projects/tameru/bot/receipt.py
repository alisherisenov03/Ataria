"""Чеки и выписки: фото чека (OCR Tesseract, рус+каз+англ), PDF-чек, PDF/CSV-выписки банков
(Kaspi, Halyk, Freedom, Jusan, Forte, ЦентрКредит, Home Credit, Bereke, Евразийский и др.).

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


BANKS = [("Kaspi", r"kaspi"), ("Halyk", r"halyk|народн\w* банк|homebank"), ("Freedom", r"freedom"),
         ("Jusan", r"jusan|жусан"), ("Forte", r"forte"), ("ЦентрКредит", r"центркредит|bcc|bank\s*center\s*credit"),
         ("Home Credit", r"home\s*credit|хоум кредит"), ("Bereke", r"bereke|береке"), ("Евразийский", r"евразийск|eurasian"),
         ("RBK", r"\brbk\b|bank rbk"), ("Altyn", r"altyn|алтын банк"), ("Отбасы", r"отбасы банк|otbasy")]
INCOME_OPS = r"пополнен|зачислен|поступлен|возврат|кешб[эе]к|cashback|refund|салым|толықтыр|түсім|қайтар|заработн|зарплат"
SKIP_OPS = r"между своими|своих счет|на свой|own account|өз шот|депозит.{0,12}(пополн|перевод)"
DATE = r"(\d{2})[./-](\d{2})[./-](\d{2,4})"
AMT = re.compile(r"([+\-−–]?)\s*(" + NUM + r")\s*(?:₸|kzt|тг|тенге)?(?=\s|$)", re.I)


def bank_of(text):
    head = text[:3000].lower()
    return next((name for name, pat in BANKS if re.search(pat, head)), "")


def _row(l):
    """Одна строка выписки любого банка: дата в начале, сумма, описание. None — не строка операции."""
    l = l.replace("\u00a0", " ").replace("\t", "  ")
    m = re.match(r"^\s*" + DATE + r"(?:[ ,]+\d{1,2}:\d{2}(?::\d{2})?)?[\s;,]+(.*)$", l)
    if not m:
        return None
    dd, mm, yy, rest = m.groups()
    y = int(yy) + 2000 if len(yy) == 2 else int(yy)
    try:
        dt = datetime(y, int(mm), int(dd), 12)
    except ValueError:
        return None
    rest = re.sub(r"^" + DATE + r"\s+", "", rest)  # вторая дата (дата обработки) — пропустить
    rest = rest.replace(";", "  ")
    amts = [a for a in AMT.finditer(rest) if re.search(r"[.,]\d{2}\b|\s\d{3}\b|₸|kzt|тг", a.group(0), re.I) or a.group(1)]
    if not amts:
        return None
    a = next((x for x in amts if x.group(1)), amts[0])  # сумма со знаком важнее (баланс и комиссия — без знака)
    amount = to_num(a.group(2))
    sign = a.group(1)
    text = (rest[:a.start()] + "  " + rest[a.end():])
    text = AMT.sub(" ", text)
    text = re.sub(r"\b(kzt|тг|тенге|₸)\b", " ", text, flags=re.I)
    words = re.sub(r"\s{2,}", "  ", text).strip(" -|;,")
    parts = [p.strip() for p in re.split(r"\s{2,}", words) if p.strip()]
    op = parts[0] if parts else ""
    details = " ".join(parts[1:]) if len(parts) > 1 else op
    low = (op + " " + details).lower()
    income = sign == "+" or (not sign and re.search(INCOME_OPS, low))
    return {"date": dt, "amount": amount, "op": op, "details": details or op, "income": bool(income),
            "skip": bool(re.search(SKIP_OPS, low))}


def parse_statement(text):
    """Строки выписки → [{'date', 'amount', 'op', 'details', 'bank'}] — только списания.
    Пусто — это не выписка (а, например, чек). Понимает формат «дата · сумма · операция · детали»
    в любом порядке колонок, суммы со знаком или без, «₸»/«KZT», CSV через «;»."""
    bank = bank_of(text)
    rows = [r for r in (_row(l) for l in text.splitlines()) if r]
    if len(rows) < 2 and not bank:  # один «датированный» ряд — скорее чек, а не выписка
        return []
    out = []
    for r in rows:
        if r["income"] or r["skip"] or not 0 < r["amount"] < 50_000_000:
            continue
        out.append({"date": r["date"], "amount": r["amount"], "op": r["op"], "details": r["details"], "bank": bank})
    return out
