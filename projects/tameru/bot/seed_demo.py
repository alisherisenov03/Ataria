"""Заполнить демо-пользователя (для показа приложения). python3 seed_demo.py [user]"""
import random
import sys
from datetime import datetime, timedelta

from assistant import Assistant

uid = sys.argv[1] if len(sys.argv) > 1 else "demo"
a = Assistant()
now = datetime.now()
start = now - timedelta(days=13)
a.s.user(uid, "Алия")
a.handle(uid, "зарплата 420000, 10 числа", start)
a.handle(uid, "рассрочка телефон 12400 из 12 осталось 3, 21 числа", start)
a.handle(uid, "рассрочка холодильник 9800 из 10 осталось 6, 5 числа", start)
a.handle(uid, "рассрочка куртка 6700 из 3 осталось 1, 28 числа", start)
a.handle(uid, "напомни садик 25000 24 числа", start)
a.handle(uid, "напомни коммуналка 16000 27 числа", start)
a.handle(uid, "копилка iPhone 500000 к 1 марта", start)
a.handle(uid, "копилка отпуск 300000 к 1 июня", start)
random.seed(4)
for d in range(14):
    t = start + timedelta(days=d, hours=10)
    a.handle(uid, f"продукты {random.choice([3800, 5200, 6100, 7400])}", t)
    if d % 2 == 0:
        a.handle(uid, f"такси {random.choice([1500, 2200, 2800])}", t + timedelta(hours=8))
    if d % 3 == 0:
        a.handle(uid, f"кафе {random.choice([4200, 5600, 7800])}", t + timedelta(hours=4))
    if d == 5:
        a.handle(uid, "аптека 8400", t)
    if d == 9:
        a.handle(uid, "кино 6000", t)
a.handle(uid, "отложила 340000 на iphone", start + timedelta(days=1))
a.handle(uid, "отложила 105000 на отпуск", start + timedelta(days=2))
a.handle(uid, "добавь в семью Ерлан муж доход 320000, 5 числа", start)
a.handle(uid, "добавь в семью Тимур сын", start)
a.handle(uid, "кроссовки 24000 для Тимур", start + timedelta(days=6))
a.handle(uid, "подписка Яндекс Плюс 1990 3 числа", start)
a.handle(uid, "дал в долг Айгерим 15000 до 10 января", start + timedelta(days=8))
a.handle(uid, "семейная копилка машина 3000000 к 1 сентября", start)
a.handle(uid, "Ерлан отложил 150000 на машина", start + timedelta(days=3))
a.handle(uid, "отложила 90000 на машина", start + timedelta(days=4))
a.handle(uid, "кешбэк Freedom такси 10%, кафе 5%, всё остальное 1%", now)
a.handle(uid, "кешбэк Kaspi продукты 5%", now)
a.handle(uid, "кешбэк Halyk постоянно аптека 3%", now)
print("ok", uid)
