#!/usr/bin/env python3
"""Что «выстрелило» у брендов: ролик сравнивается с соседними роликами ТОГО ЖЕ аккаунта (TikTok, открытые данные).

  python3 tools/reels/niche.py kitchenaidusa ninjakitchen kenwood_uk --n 100 --top 15

x = просмотры / медиана 30 соседних по дате роликов. Моложе 7 дней не считаются (ещё набирают).
лайки% сильно ниже обычных для аккаунта = вероятно, просмотры куплены рекламой, такой ролик не образец и в список не попадает.
Нужно: pip install yt-dlp. Instagram так не читается (требует вход). Один поток на аккаунт, без обхода защиты.
"""
import argparse, statistics as st, subprocess, time
from concurrent.futures import ThreadPoolExecutor
F = "%(id)s|%(view_count)s|%(like_count)s|%(comment_count)s|%(repost_count)s|%(save_count)s|%(duration)s|%(timestamp)s|%(title).110s"
K = "id v l c sh s d t".split()

def load(a, n):
    try:
        r = subprocess.run(["yt-dlp", "--flat-playlist", "--playlist-end", str(n), "--print", F, f"https://www.tiktok.com/@{a}"],
                           capture_output=True, text=True, timeout=100)
    except subprocess.TimeoutExpired: return a, [], "таймаут"
    V = []
    for l in r.stdout.splitlines():
        p = l.split("|", 8)
        if len(p) < 9 or not p[1].isdigit() or not p[7].isdigit() or p[1] == "0": continue
        i = {k: int(x) if x.isdigit() else 0 for k, x in zip(K, p)}; i.update(a=a, id=p[0], x=p[8]); V.append(i)
    return a, V, r.stderr.strip()[-160:]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("accounts", nargs="+"); ap.add_argument("--n", type=int, default=100); ap.add_argument("--top", type=int, default=20)
    g = ap.parse_args(); A = []
    with ThreadPoolExecutor(3) as ex: res = list(ex.map(lambda a: load(a.lstrip("@"), g.n), g.accounts))
    for a, V, e in res:
        V = sorted((i for i in V if time.time() - i["t"] > 7 * 86400), key=lambda i: i["t"])
        if len(V) < 20: print(f"{a}: мало данных ({len(V)}) {e}"); continue
        ml = st.median(i["l"] / i["v"] for i in V)
        for k, i in enumerate(V):
            i["r"] = i["v"] / st.median(j["v"] for j in V[max(0, k - 15):k] + V[k + 1:k + 16]); i["ad"] = i["l"] / i["v"] < max(.004, .4 * ml)
        A += V; print(f'{a}: {len(V)} роликов, медиана {st.median(i["v"] for i in V):.0f} просмотров, лайки {100*ml:.1f}%, длина {st.median(i["d"] for i in V):.0f} с')
    big = [i for i in A if i["r"] > 5]
    print(f'\nВыше 5x: {len(big)}, из них похожи на рекламу: {sum(i["ad"] for i in big)}. Ниже только без признаков рекламы.')
    for i in sorted((i for i in A if not i["ad"]), key=lambda i: -i["r"])[:g.top]:
        print(f'{i["r"]:6.0f}x {i["v"]:>9} лайки {100*i["l"]/i["v"]:4.1f}% пересылки {1000*i["sh"]/i["v"]:4.1f}‰ сохр {1000*i["s"]/i["v"]:4.1f}‰ {i["d"]:>3}с {i["x"][:70]}\n         https://www.tiktok.com/@{i["a"]}/video/{i["id"]}')
