// "My kitchen": favourites, shopping list, week plan, daily suggestion, quick timer, notes, history, install prompt.
// Everything personal lives only in this phone's localStorage; nothing is sent to a server. Uses $, esc, LANG, PREFIX, pushSchedule, pushCancel from site.js.
(() => {
  const T = (ru, kk) => (LANG === "kk" ? kk : ru);
  const get = (k, d) => { try { return JSON.parse(localStorage.getItem("at_" + k)) ?? d; } catch (e) { return d; } };
  const put = (k, v) => { try { localStorage.setItem("at_" + k, JSON.stringify(v)); navigator.storage?.persist?.(); } catch (e) { /* storage may be blocked */ } };
  const page = $("#app")?.dataset.page, app = $("#app");
  let D = null;
  const data = () => (D ? Promise.resolve(D) : fetch(`/app-data${LANG === "kk" ? "-kk" : ""}.json`).then((r) => r.json()).then((d) => { D = d; D.by = Object.fromEntries(d.recipes.map((r) => [r.id, r])); return D; }));
  const url = (id) => `${PREFIX}/sm23/recipes/${id}/`;
  const day = (n = 0) => { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() + n); return d; };
  const key = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const MON = T("января февраля марта апреля мая июня июля августа сентября октября ноября декабря", "қаңтар ақпан наурыз сәуір мамыр маусым шілде тамыз қыркүйек қазан қараша желтоқсан").split(" ");
  const WD = T("Воскресенье Понедельник Вторник Среда Четверг Пятница Суббота", "Жексенбі Дүйсенбі Сейсенбі Сәрсенбі Бейсенбі Жұма Сенбі").split(" ");
  const dm = (d) => T(`${d.getDate()} ${MON[d.getMonth()]}`, `${d.getDate()} ${MON[d.getMonth()]}`);
  const dayName = (n) => (n === 0 ? T("Сегодня", "Бүгін") : n === 1 ? T("Завтра", "Ертең") : WD[day(n).getDay()]);

  // ---- small UI helpers ----
  let toastT;
  function toast(text, act, fn) {
    let el = $(".toast"); if (!el) { el = document.createElement("div"); el.className = "toast"; el.setAttribute("role", "status"); document.body.append(el); }
    el.innerHTML = `<span>${esc(text)}</span>${act ? `<button type="button">${esc(act)}</button>` : ""}`; el.classList.add("on");
    if (act) $("button", el).onclick = () => { el.classList.remove("on"); fn(); };
    clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove("on"), 4500);
  }
  function sheet(title, body) {
    const d = document.createElement("dialog"); d.className = "sheet"; d.innerHTML = `<div class="sheet-in"><div class="sheet-top"><h3>${esc(title)}</h3><button type="button" class="x" data-x>${T("Закрыть", "Жабу")}</button></div>${body}</div>`;
    document.body.append(d); d.showModal(); d.addEventListener("click", (e) => { if (e.target === d || e.target.closest("[data-x]")) d.close(); }); d.addEventListener("close", () => d.remove()); return d;
  }
  const mini = (r, extra = "") => `<a class="mini" href="${url(r.id)}"><img src="${esc(r.i)}" alt="" loading="lazy" width="720" height="478"><span class="mini-t"><b>${esc(r.t)}</b><span>${esc(r.time)}${r.k ? ` · ${r.k} ккал` : ""}</span>${extra}</span></a>`;
  const badge = () => { const n = get("list", []).filter((x) => !x.done).length, a = $('.appbar [data-tab="list"]'); if (!a) return; let b = $("i", a); if (!n) { b?.remove(); return; } if (!b) { b = document.createElement("i"); a.append(b); } b.textContent = n > 99 ? "99+" : n; };

  // ---- favourites ----
  const favs = () => get("fav", []);
  function paint() { const f = favs(); document.querySelectorAll("[data-fav]").forEach((b) => b.setAttribute("aria-pressed", String(f.includes(b.dataset.fav)))); const m = $('.mine [data-do="fav"]'); if (m) { const on = f.includes(m.parentElement.dataset.id); m.setAttribute("aria-pressed", String(on)); $("span", m).textContent = on ? T("В избранном", "Таңдаулыда") : T("В избранное", "Таңдаулыға"); } }
  function flip(id) { const f = favs(), on = !f.includes(id); put("fav", on ? [id, ...f] : f.filter((x) => x !== id)); paint(); toast(on ? T("Добавлено в избранное", "Таңдаулыға қосылды") : T("Убрано из избранного", "Таңдаулыдан алынды")); document.dispatchEvent(new Event("fav")); }
  document.addEventListener("click", (e) => { const b = e.target.closest("[data-fav]"); if (b) { e.preventDefault(); e.stopPropagation(); flip(b.dataset.fav); } }, true);

  // ---- shopping list: [{ n, q: [{ q, r }], done }] ----
  const nm = (s) => s.toLowerCase().replace(/ё/g, "е").replace(/\s*\(.*?\)/g, "").trim();
  function addItems(rows, id, no = 0) { // rows: [[name, qty]]; no: which time the dish is in the week plan
    const L = get("list", []);
    for (const [n, q] of rows) { let it = L.find((x) => nm(x.n) === nm(n) && !x.done); if (!it) L.push((it = { n, q: [], done: false })); it.q = it.q.filter((x) => !(id && x.r === id && (x.no || 0) === no)); it.q.push({ q: q || "", r: id || "", no }); }
    put("list", L); badge();
  }
  function sum(list) { // "500 г" + "600 г" -> "1,1 кг"; different units stay side by side
    const by = new Map(), other = [];
    for (const { q } of list) {
      const m = q.match(/^(\d+(?:[.,]\d+)?|½|¼|¾|\d+[½¼¾])\s*(кг|г|мл|л|шт\.?|дана|ст\. ?л\.?|ч\. ?л\.?|ас қ\.?|шай қ\.?)(?=$|[\s(,])/i);
      if (!m || /[–-]\d/.test(q)) { if (q) other.push(q); continue; }
      const fr = { "½": .5, "¼": .25, "¾": .75 }; let v = 0; const h = m[1].match(/^(\d*)([½¼¾])$/); v = h ? (+h[1] || 0) + fr[h[2]] : +m[1].replace(",", ".");
      let u = m[2].toLowerCase().replace(/\s/g, ""); if (u === "кг") { v *= 1000; u = "г"; } if (u === "л") { v *= 1000; u = "мл"; } by.set(u, (by.get(u) || 0) + v);
    }
    const f = (v) => String(Math.round(v * 100) / 100).replace(".", ",");
    const show = { "ст.л.": "ст. л.", "ст.л": "ст. л.", "ч.л.": "ч. л.", "ч.л": "ч. л.", "шт": "шт.", "шт.": "шт." };
    return [...[...by].map(([u, v]) => (u === "г" && v >= 1000 ? `${f(v / 1000)} кг` : u === "мл" && v >= 1000 ? `${f(v / 1000)} л` : `${f(v)} ${show[u] || u}`)), ...new Set(other)].join(" + ");
  }

  // ---- recipe page ----
  const mine = $(".mine");
  if (mine) {
    const id = mine.dataset.id, rows = () => [...document.querySelectorAll(".ing tr")].map((tr) => [tr.cells[0].textContent, tr.cells[1].textContent]);
    put("last", { id, t: Date.now() });
    mine.addEventListener("click", async (e) => {
      const b = e.target.closest("[data-do]"); if (!b) return;
      const act = b.dataset.do;
      if (act === "fav") flip(id);
      if (act === "list") { const before = get("list", []); addItems(rows(), id); toast(T("Продукты добавлены в покупки", "Өнімдер тізімге қосылды"), T("Открыть", "Ашу"), () => (location.href = `${PREFIX}/sm23/list/`)); void before; }
      if (act === "plan") pickDay(id);
      if (act === "share") { const d = { title: document.title, text: $("h1").textContent, url: location.origin + location.pathname }; if (navigator.share) navigator.share(d).catch(() => {}); else { try { await navigator.clipboard.writeText(d.url); toast(T("Ссылка скопирована", "Сілтеме көшірілді")); } catch (err) { /* no clipboard */ } } }
    });
    const note = $("#note"), notes = get("notes", {}); note.value = notes[id] || "";
    let t; note.addEventListener("input", () => { clearTimeout(t); t = setTimeout(() => { const n = get("notes", {}); if (note.value.trim()) n[id] = note.value; else delete n[id]; put("notes", n); }, 300); });
    const h = get("hist", []).filter((x) => x.id === id);
    if (h.length) { const m = $("#made"); m.hidden = false; m.textContent = T(`Вы готовили это блюдо: ${h.length}. В последний раз ${dm(new Date(h.at(-1).t))}.`, `Бұл тағамды дайындаған саныңыз: ${h.length}. Соңғы рет: ${dm(new Date(h.at(-1).t))}.`); }
  }
  function pickDay(id) {
    const P = get("plan", {}), d = sheet(T("На какой день?", "Қай күнге?"), `<div class="days-pick">${[0, 1, 2, 3, 4, 5, 6].map((n) => { const k = key(day(n)), on = (P[k] || []).includes(id); return `<button type="button" data-k="${k}" aria-pressed="${on}"><b>${dayName(n)}</b><span>${dm(day(n))}</span></button>`; }).join("")}</div>`);
    d.addEventListener("click", (e) => { const b = e.target.closest("[data-k]"); if (!b) return; const p = get("plan", {}), a = p[b.dataset.k] || [], on = !a.includes(id); p[b.dataset.k] = on ? [...a, id] : a.filter((x) => x !== id); put("plan", p); d.close(); toast(on ? T("Добавлено в меню", "Мәзірге қосылды") : T("Убрано из меню", "Мәзірден алынды"), T("Меню", "Мәзір"), () => (location.href = `${PREFIX}/sm23/plan/`)); });
  }

  // ---- finished cooking ----
  const done = $("[data-done]");
  if (done) { const id = done.dataset.done, h = get("hist", []), l = h.at(-1); if (!l || l.id !== id || Date.now() - l.t > 2 * 3600e3) { h.push({ id, t: Date.now() }); put("hist", h.slice(-500)); } const n = new Set(h.map((x) => x.id)).size, p = document.createElement("p"); p.className = "lead made-n"; data().then((d) => { p.textContent = T(`Вы приготовили ${n} из ${d.recipes.length} рецептов ATARIA.`, `ATARIA-ның ${d.recipes.length} рецептінің ${n} дайындадыңыз.`); done.append(p); }); }

  // ---- recipe list: fast and favourite filters on top of the category filter in site.js ----
  const filters = $("#filters");
  if (filters) {
    const cards = [...document.querySelectorAll("#rgrid .card")], none = $("#nofav");
    const apply = (b) => { none.hidden = true; if (b.dataset.fast) cards.forEach((c) => (c.hidden = +c.dataset.min > +b.dataset.fast)); if (b.dataset.favs) { const f = favs(); cards.forEach((c) => (c.hidden = !f.includes(c.dataset.id))); none.hidden = f.length > 0; } };
    filters.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) { apply(b); b.scrollIntoView({ inline: "center", block: "nearest", behavior: "smooth" }); } });
    document.addEventListener("fav", () => { const b = $(".on", filters); if (b?.dataset.favs) apply(b); });
    const q = new URLSearchParams(location.search); if (q.has("fav")) $("[data-favs]", filters).click(); if (q.has("fast")) $("[data-fast]", filters).click();
  }

  // ---- shopping list page ----
  if (page === "list") {
    const draw = async () => {
      const L = get("list", []), todo = L.filter((x) => !x.done), ok = L.filter((x) => x.done); await data().catch(() => {});
      const from = (x) => [...new Set(x.q.map((y) => D?.by[y.r]?.t).filter(Boolean))].join(", ");
      const li = (x) => { const i = L.indexOf(x); return `<li${x.done ? ' class="done-i"' : ""}><label><input type="checkbox" data-i="${i}"${x.done ? " checked" : ""}><span class="l-n"><b>${esc(x.n)}</b>${from(x) ? `<small>${esc(from(x))}</small>` : ""}</span><span class="l-q">${esc(sum(x.q))}</span></label><button type="button" class="l-x" data-del="${i}" aria-label="${T("Удалить", "Жою")}: ${esc(x.n)}">×</button></li>`; };
      app.innerHTML = `<form class="l-add"><input name="n" type="text" maxlength="80" autocomplete="off" enterkeyhint="done" placeholder="${T("Добавить своё: хлеб, салфетки", "Өзіңіздікін қосу: нан, майлық")}" aria-label="${T("Добавить в список", "Тізімге қосу")}"><button class="btn">${T("Добавить", "Қосу")}</button></form>
        ${L.length ? `<ul class="l">${todo.map(li).join("")}</ul>${ok.length ? `<p class="eyebrow l-h">${T("Уже в корзине", "Себетте")}</p><ul class="l">${ok.map(li).join("")}</ul>` : ""}
        <div class="actions"><button type="button" class="btn" data-share>${T("Отправить список", "Тізімді жіберу")}</button>${ok.length ? `<button type="button" class="btn ghost" data-clean>${T("Убрать купленное", "Алынғанын өшіру")}</button>` : ""}<button type="button" class="btn ghost" data-clear>${T("Очистить всё", "Бәрін тазалау")}</button></div>`
        : `<div class="empty-b">${$('.appbar [data-tab="list"] svg')?.outerHTML || ""}<h2>${T("Список пока пуст", "Тізім әзірге бос")}</h2><p class="lead">${T("Откройте рецепт и нажмите «В покупки»: продукты попадут сюда с граммами.", "Рецептті ашып, «Тізімге» түймесін басыңыз: өнімдер граммымен осында түседі.")}</p><a class="btn" href="${PREFIX}/sm23/recipes/">${T("Выбрать рецепт", "Рецепт таңдау")}</a></div>`}`;
      badge();
    };
    app.addEventListener("change", (e) => { const i = e.target.dataset.i; if (i == null) return; const L = get("list", []); L[i].done = e.target.checked; put("list", L); navigator.vibrate?.(10); setTimeout(draw, 180); });
    app.addEventListener("submit", (e) => { e.preventDefault(); const v = e.target.n.value.trim(); if (!v) return; const [n, q] = v.split(" — "); addItems([[n[0].toUpperCase() + n.slice(1), q || ""]]); draw().then(() => $(".l-add input").focus()); });
    app.addEventListener("click", async (e) => {
      const L = get("list", []), back = () => { put("list", L); draw(); }, b = e.target.closest("button"); if (!b) return;
      if (b.dataset.del) { put("list", L.filter((_, i) => i !== +b.dataset.del)); draw(); toast(T("Удалено", "Жойылды"), T("Вернуть", "Қайтару"), back); }
      if ("clean" in b.dataset) { put("list", L.filter((x) => !x.done)); draw(); toast(T("Купленное убрано", "Алынғаны өшірілді"), T("Вернуть", "Қайтару"), back); }
      if ("clear" in b.dataset) { put("list", []); draw(); toast(T("Список очищен", "Тізім тазаланды"), T("Вернуть", "Қайтару"), back); }
      if ("share" in b.dataset) { const text = T("Купить:", "Сатып алу керек:") + "\n" + L.filter((x) => !x.done).map((x) => `• ${x.n}${sum(x.q) ? " — " + sum(x.q) : ""}`).join("\n"); if (navigator.share) navigator.share({ text }).catch(() => {}); else open("https://wa.me/?text=" + encodeURIComponent(text), "_blank", "noopener"); }
    });
    draw();
  }

  // ---- week plan page ----
  const DINNER = (r) => /[ld]/.test(r.meal);
  const lastDone = (id) => get("hist", []).findLast?.((x) => x.id === id)?.t || 0;
  if (page === "plan") data().then(() => {
    const draw = () => {
      const P = get("plan", {}), H = get("hist", []); let total = 0;
      app.innerHTML = `<div class="week">${[0, 1, 2, 3, 4, 5, 6].map((n) => { const d = day(n), k = key(d), a = (P[k] || []).filter((id) => D.by[id]); total += a.length;
        return `<section class="wday"><div class="wday-h"><h2>${dayName(n)}</h2><span>${dm(d)}</span></div>${a.map((id) => `<div class="w-i">${mini(D.by[id], H.some((h) => h.id === id && key(new Date(h.t)) === k) ? `<em>${T("Готово", "Дайын")}</em>` : "")}<button type="button" class="l-x" data-k="${k}" data-rm="${id}" aria-label="${T("Убрать", "Алып тастау")}: ${esc(D.by[id].t)}">×</button></div>`).join("")}<button type="button" class="w-add" data-add="${k}">+ ${T("Добавить блюдо", "Тағам қосу")}</button></section>`; }).join("")}</div>
        <div class="actions plan-a"><button type="button" class="btn" data-auto>${T("Составить за меня", "Менің орныма құру")}</button>${total ? `<button type="button" class="btn ghost" data-buy>${T("Всё в покупки", "Бәрін тізімге")}</button><button type="button" class="btn ghost" data-clear>${T("Очистить", "Тазалау")}</button>` : ""}</div>`;
    };
    app.addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return; const P = get("plan", {}), old = JSON.stringify(P), back = () => { put("plan", JSON.parse(old)); draw(); };
      if (b.dataset.rm) { P[b.dataset.k] = P[b.dataset.k].filter((x) => x !== b.dataset.rm); put("plan", P); draw(); toast(T("Убрано из меню", "Мәзірден алынды"), T("Вернуть", "Қайтару"), back); }
      if (b.dataset.add) { const f = favs(), list = [...D.recipes].sort((x, y) => f.includes(y.id) - f.includes(x.id)); const d = sheet(T("Выберите блюдо", "Тағамды таңдаңыз"), `<input class="s-q" type="search" placeholder="${T("Найти блюдо", "Тағам іздеу")}" aria-label="${T("Найти блюдо", "Тағам іздеу")}"><div class="s-l">${list.map((r) => `<button type="button" data-id="${r.id}"><img src="${esc(r.i)}" alt="" loading="lazy" width="72" height="48"><span><b>${esc(r.t)}</b><small>${esc(r.time)}</small></span></button>`).join("")}</div>`);
        $(".s-q", d).addEventListener("input", (ev) => { const q = nm(ev.target.value); d.querySelectorAll("[data-id]").forEach((x) => (x.hidden = !nm(x.textContent).includes(q))); });
        d.addEventListener("click", (ev) => { const x = ev.target.closest("[data-id]"); if (!x) return; const p = get("plan", {}); p[b.dataset.add] = [...new Set([...(p[b.dataset.add] || []), x.dataset.id])]; put("plan", p); d.close(); draw(); }); }
      if ("auto" in b.dataset) { // fill the empty days: no repeats in the week, the longest not cooked first, long dishes on the weekend
        const used = new Set(Object.values(P).flat()), seed = Math.random();
        const pool = D.recipes.filter(DINNER).map((r, i) => ({ r, s: lastDone(r.id) / 1e13 + ((i * 0.618 + seed) % 1) }));
        for (let n = 0; n < 7; n++) { const k = key(day(n)); if (P[k]?.length) continue; const we = [0, 6].includes(day(n).getDay()); const c = pool.filter((x) => !used.has(x.r.id) && (we || x.r.m <= 60)).sort((x, y) => x.s - y.s)[0]; if (c) { P[k] = [c.r.id]; used.add(c.r.id); } }
        put("plan", P); draw(); toast(T("Меню на неделю готово", "Апталық мәзір дайын"), T("Вернуть", "Қайтару"), back); }
      if ("buy" in b.dataset) { const ids = [0, 1, 2, 3, 4, 5, 6].flatMap((n) => P[key(day(n))] || []); ids.forEach((id, i) => D.by[id] && addItems(D.by[id].ing, id, ids.slice(0, i).filter((x) => x === id).length)); toast(T("Продукты на неделю в списке", "Апталық өнімдер тізімде"), T("Открыть", "Ашу"), () => (location.href = `${PREFIX}/sm23/list/`)); }
      if ("clear" in b.dataset) { put("plan", {}); draw(); toast(T("Меню очищено", "Мәзір тазаланды"), T("Вернуть", "Қайтару"), back); }
    });
    draw();
  }).catch(() => {});

  // ---- quick timer (Today page): keeps counting after a reload, rings and sends a notification ----
  function timer(box) {
    let iv = null, beep = null, ctx = null; const K = "timer"; const f = (s) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
    const ring = () => { put(K, null); clearInterval(iv); box.dataset.on = "ring"; $(".qt-n", box).textContent = T("Время вышло!", "Уақыт бітті!"); const go = () => { navigator.vibrate?.([300, 150, 300]); if (!ctx) return; [0, .32].forEach((d) => { const o = ctx.createOscillator(), g = ctx.createGain(), at = ctx.currentTime + d; o.frequency.value = 880; o.connect(g); g.connect(ctx.destination); g.gain.setValueAtTime(.0001, at); g.gain.exponentialRampToValueAtTime(.4, at + .02); g.gain.exponentialRampToValueAtTime(.0001, at + .25); o.start(at); o.stop(at + .28); }); }; go(); beep = setInterval(go, 1500); setTimeout(() => clearInterval(beep), 60000); };
    const tick = () => { const e = get(K, null); if (!e) return; const s = Math.max(0, Math.ceil((e - Date.now()) / 1000)); $(".qt-n", box).textContent = f(s); if (!s) ring(); };
    const run = () => { clearInterval(iv); box.dataset.on = "1"; tick(); if (get(K, null)) iv = setInterval(tick, 500); };
    box.addEventListener("click", (e) => { const b = e.target.closest("button"); if (!b) return;
      if (b.dataset.min) { try { ctx ||= new (window.AudioContext || window.webkitAudioContext)(); ctx.resume(); } catch (err) { /* no sound */ } const s = +b.dataset.min * 60, cur = get(K, null); put(K, (cur && cur > Date.now() ? cur : Date.now()) + s * 1000); const left = Math.round((get(K) - Date.now()) / 1000); pushSchedule(left, T("Таймер ATARIA", "ATARIA таймері"), T("Время вышло — загляните на кухню", "Уақыт бітті — асүйге қараңыз")); run(); }
      if ("stop" in b.dataset) { clearInterval(iv); clearInterval(beep); put(K, null); pushCancel(); box.dataset.on = ""; } });
    const e = get(K, null); if (e && Date.now() - e < 600e3) run(); else put(K, null);
  }

  // ---- today ----
  if (page === "today") data().then(() => {
    const hr = new Date().getHours(), slot = hr < 11 ? "b" : hr < 16 ? "l" : hr < 22 ? "d" : "b", H = get("hist", []), P = get("plan", {}), plan = (P[key(day())] || []).filter((id) => D.by[id]);
    const label = { b: hr >= 22 ? T("На завтрак", "Таңғы асқа") : T("На завтрак", "Таңғы асқа"), l: T("На обед", "Түскі асқа"), d: T("На ужин", "Кешкі асқа") }[slot];
    const hello = hr < 5 ? T("Доброй ночи", "Қайырлы түн") : hr < 11 ? T("Доброе утро", "Қайырлы таң") : hr < 18 ? T("Добрый день", "Қайырлы күн") : T("Добрый вечер", "Қайырлы кеш");
    const n0 = Math.floor(day().getTime() / 864e5), recent = new Set(H.filter((h) => Date.now() - h.t < 3 * 864e5).map((h) => h.id));
    const pool = D.recipes.filter((r) => r.meal.includes(slot) && !recent.has(r.id)); let off = 0;
    const pick = () => pool[(n0 * 7 + off) % pool.length] || D.recipes[0];
    const row = (list) => `<div class="row">${list.map((r) => mini(r)).join("")}</div>`;
    const hero = () => { const r = plan.length && !off ? D.by[plan[0]] : pick(); return `<a class="day-ph" href="${url(r.id)}"><img src="${esc(r.i)}" srcset="${esc(r.i)} 720w, ${esc(r.i.replace("-s.jpg", ".jpg"))} 1500w" sizes="(max-width: 800px) 240px, 60vw" alt="${esc(r.t)}" width="1500" height="996"><span class="day-l">${plan.length && !off ? T("Сегодня по вашему меню", "Бүгін мәзіріңіз бойынша") : esc(label)}</span></a><div class="day-b"><h2>${esc(r.t)}</h2><p>${esc(r.time)} · ${esc(r.a.join(", "))}${r.k ? ` · ${r.k} ккал` : ""}</p><div class="actions"><a class="btn" href="${url(r.id)}">${T("Готовить", "Дайындау")}</a><button type="button" class="btn ghost" data-next>${T("Другое блюдо", "Басқа тағам")}</button></div></div>`; };
    const hf = get("cook", null), half = hf && hf.i > 0 && D.by[hf.id] && Date.now() - hf.t < 12 * 3600e3 ? hf : null;
    const last = get("last", null), cook = (() => { try { return JSON.parse(localStorage.getItem("ataria_timer")); } catch (e) { return null; } })();
    const fav = favs().map((id) => D.by[id]).filter(Boolean), made = new Set(H.map((h) => h.id)), wk = H.filter((h) => Date.now() - h.t < 7 * 864e5).length, fresh = D.recipes.filter((r) => !made.has(r.id));
    const tip = D.tips[n0 % D.tips.length], fast = D.recipes.filter((r) => r.m <= 30).sort((a, b) => ((D.recipes.indexOf(a) * 5 + n0) % 11) - ((D.recipes.indexOf(b) * 5 + n0) % 11));
    app.innerHTML = `<div class="hello"><p class="eyebrow">${WD[day().getDay()]}, ${dm(day())}</p><h1>${hello}</h1></div>
      ${cook && cook.endAt > Date.now() && D.by[cook.id] ? `<a class="go-on" href="${url(cook.id)}"><b>${T("Таймер идёт", "Таймер жүріп жатыр")}</b><span>${esc(D.by[cook.id].t)}</span></a>` : ""}
      ${half ? `<a class="go-on" href="${url(half.id)}"><b>${T(`Продолжить с шага ${half.i + 1}`, `${half.i + 1}-қадамнан жалғастыру`)}</b><span>${esc(D.by[half.id].t)}</span></a>` : ""}<section class="day" id="day">${hero()}</section>
      <section class="t-s"><h2>${T("Что есть дома?", "Үйде не бар?")}</h2><p class="lead">${T("Отметьте продукты, подберём блюдо.", "Өнімдерді белгілеңіз, тағам таңдап береміз.")}</p><div class="pantry">${D.pantry.map(([k, l]) => `<button type="button" data-p="${k}" aria-pressed="${get("pantry", []).includes(k)}">${esc(l)}</button>`).join("")}</div><div id="match" aria-live="polite"></div></section>
      <div id="inst"></div>
      <section class="t-s"><div class="t-h"><h2>${T("Успеете за 30 минут", "30 минутта үлгересіз")}</h2><a href="${PREFIX}/sm23/recipes/?fast=1">${T("Все", "Барлығы")}</a></div>${row(fast)}</section>
      <section class="t-s qt" id="qt" data-on=""><div><h2>${T("Таймер", "Таймер")}</h2><p class="lead">${T("Для духовки, теста и чая. Напомним звуком и уведомлением.", "Пешке, қамырға және шайға. Дыбыспен және хабарламамен еске саламыз.")}</p></div><div class="qt-r"><b class="qt-n">00:00</b><button type="button" class="btn ghost" data-stop>${T("Стоп", "Тоқтату")}</button></div><div class="qt-b">${[1, 3, 5, 10, 20, 30].map((m) => `<button type="button" data-min="${m}">+${m} ${T("мин", "мин")}</button>`).join("")}</div></section>
      ${fav.length ? `<section class="t-s"><div class="t-h"><h2>${T("Избранное", "Таңдаулы")}</h2><a href="${PREFIX}/sm23/recipes/?fav=1">${T("Все", "Барлығы")}</a></div>${row(fav.slice(0, 10))}</section>` : ""}
      ${last && D.by[last.id] && !(plan[0] === last.id) ? `<section class="t-s"><h2>${T("Вы смотрели", "Сіз көрген")}</h2>${row([D.by[last.id]])}</section>` : ""}
      <section class="t-s prog-s"><h2>${T("Ваша книга рецептов", "Сіздің рецепт кітабыңыз")}</h2><div class="bar-w" role="img" aria-label="${made.size} / ${D.recipes.length}"><i style="width:${(made.size / D.recipes.length) * 100}%"></i></div><p class="lead">${made.size ? T(`Приготовлено ${made.size} из ${D.recipes.length}${wk ? `, за эту неделю: ${wk}` : ""}.`, `${D.recipes.length} рецепттің ${made.size} дайындалды${wk ? `, осы аптада: ${wk}` : ""}.`) : T(`Готовьте по шагам, и здесь будет видно, сколько из ${D.recipes.length} рецептов вы уже попробовали.`, `Қадамдап дайындаңыз, сонда ${D.recipes.length} рецепттің қаншасын байқап көргеніңіз осында көрінеді.`)}${fresh.length && made.size ? ` ${T("Ещё не пробовали:", "Әлі байқамағаныңыз:")} <a href="${url(fresh[n0 % fresh.length].id)}">${esc(fresh[n0 % fresh.length].t)}</a>.` : ""}</p></section>
      <a class="t-s tip" href="${esc(tip.u)}"><p class="eyebrow">${T("Совет дня", "Күн кеңесі")} · ${esc(tip.k)}</p><p class="tip-t">${esc(tip.t)}</p></a>`;
    const match = () => { const s = get("pantry", []), box = $("#match"); if (!s.length) { box.innerHTML = ""; return; }
      const res = D.recipes.map((r) => ({ r, hit: r.has.filter((x) => s.includes(x)).length, miss: r.has.filter((x) => !s.includes(x)) })).filter((x) => x.hit).sort((a, b) => a.miss.length - b.miss.length || b.hit - a.hit).slice(0, 8), L = Object.fromEntries(D.pantry);
      box.innerHTML = `<div class="row">${res.map(({ r, miss }) => mini(r, `<em>${miss.length ? T("Докупить: ", "Алу керек: ") + esc(miss.map((m) => L[m].toLowerCase()).join(", ")) : T("Основное есть", "Негізгісі бар")}</em>`)).join("")}</div>`; };
    app.addEventListener("click", (e) => { const p = e.target.closest("[data-p]"); if (p) { const s = get("pantry", []), k = p.dataset.p, on = !s.includes(k); put("pantry", on ? [...s, k] : s.filter((x) => x !== k)); p.setAttribute("aria-pressed", String(on)); match(); } if (e.target.closest("[data-next]")) { off++; $("#day").innerHTML = hero(); } });
    match(); timer($("#qt")); install();
  }).catch(() => { app.innerHTML = `<p class="note">${T("Не получилось загрузить. Проверьте интернет и обновите страницу.", "Жүктелмеді. Интернетті тексеріп, бетті жаңартыңыз.")}</p>`; });

  // ---- install to the home screen ----
  let ask = null; const alone = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  if (alone) document.documentElement.classList.add("alone");
  addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); ask = e; install(); });
  addEventListener("appinstalled", () => { ask = null; $("#inst")?.replaceChildren(); });
  function install() {
    const box = $("#inst"); if (!box || alone) return; const ios = /iPhone|iPad|iPod/.test(navigator.userAgent); if (!ask && !ios) { box.replaceChildren(); return; }
    box.innerHTML = `<section class="t-s inst"><img src="/img/icon-mask-192.png" alt="" width="64" height="64"><div><h2>${T("Откройте с экрана телефона", "Телефон экранынан ашыңыз")}</h2><p class="lead">${ios ? T("Нажмите «Поделиться» внизу Safari, затем «На экран Домой».", "Safari астындағы «Бөлісу» түймесін, содан кейін «Басты экранға» дегенді басыңыз.") : T("Рецепты откроются как приложение и будут работать без интернета.", "Рецепттер қосымша сияқты ашылады және интернетсіз жұмыс істейді.")}</p>${ask ? `<button type="button" class="btn">${T("Установить", "Орнату")}</button>` : ""}</div></section>`;
    $("button", box)?.addEventListener("click", async () => { ask.prompt(); await ask.userChoice; ask = null; box.replaceChildren(); });
  }

  paint(); badge();
  // once the app is on the home screen, or the visitor keeps something here, save the recipes for offline use
  if (alone || favs().length || get("list", []).length || Object.keys(get("plan", {})).length) navigator.serviceWorker?.ready.then((r) => r.active?.postMessage({ save: LANG })).catch(() => {});
})();
