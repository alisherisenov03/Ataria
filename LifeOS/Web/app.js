// Life OS — веб-версия (PWA). Логика — в ./core (перенос ядра со Swift, покрыт тестами).
// Здесь: хранение на устройстве, экраны, связка с приложением «Команды» для «Напоминаний» и «Часов».
import * as C from './core/index.js';

const {
  LifeSession, createDatabase, createCommand, Fmt, TextNormalizer, Stemmer, Classifier, searchIndex,
} = C;

const KEY = 'lifeos.db.v1';
const BACKUP_PREFIX = 'lifeos.backup.';
const BACKUPS_TO_KEEP = 7;
const SC_REMINDER = 'Life OS Напоминание';
const SC_ALARM = 'Life OS Будильник';

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const ref = (kind, id) => ({ kind, id });

// ───────────────────────── Хранение ─────────────────────────

function todayKey(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

function listBackups() {
  const keys = [];
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i);
    if (k && k.startsWith(BACKUP_PREFIX)) keys.push(k);
  }
  return keys.sort().reverse();
}

function isValidDB(db) {
  return db && typeof db === 'object' && Array.isArray(db.tasks) && Array.isArray(db.notes) && Array.isArray(db.areas);
}

/** Дополняет недостающие поля и отбрасывает явно испорченные записи (например, из чужого файла). */
function normalizeDB(raw) {
  const base = createDatabase();
  const db = { ...base, ...raw, settings: { ...(base.settings || {}), ...(raw.settings || {}) } };
  for (const key of Object.keys(base)) {
    if (Array.isArray(base[key]) && !Array.isArray(db[key])) db[key] = [];
  }
  const okID = (x) => x && typeof x === 'object' && typeof x.id === 'string' && /^[\w-]+$/.test(x.id);
  for (const key of ['tasks', 'projects', 'notes', 'alarms', 'areas', 'tags', 'reminders']) {
    if (Array.isArray(db[key])) db[key] = db[key].filter(okID);
  }
  db.alarms = db.alarms.filter((a) => Number.isInteger(a.hour) && Number.isInteger(a.minute));
  if (!Array.isArray(db.history)) db.history = [];
  db.history = db.history.filter((h) => h && h.ref && typeof h.ref.id === 'string');
  return db;
}

function loadDB() {
  const raw = localStorage.getItem(KEY);
  if (!raw) return { db: createDatabase(), warning: null, fresh: true };
  try {
    const db = JSON.parse(raw);
    if (!isValidDB(db)) throw new Error('неизвестный формат');
    return { db: normalizeDB(db), warning: null };
  } catch (e) {
    // Ничего не перезаписываем молча: повреждённые данные откладываются в сторону.
    try { localStorage.setItem(`lifeos.damaged.${Date.now()}`, raw); } catch { /* нет места — копия остаётся в основном ключе */ }
    for (const k of listBackups()) {
      try {
        const db = JSON.parse(localStorage.getItem(k));
        if (isValidDB(db)) return { db: normalizeDB(db), warning: `Основные данные были повреждены — восстановлена копия от ${k.slice(BACKUP_PREFIX.length)}.` };
      } catch { /* следующая копия */ }
    }
    return { db: createDatabase(), warning: `Не удалось прочитать данные (${e.message}). Повреждённая версия сохранена отдельно, начата пустая база.` };
  }
}

const isQuota = (e) => e && (e.name === 'QuotaExceededError' || e.code === 22);

function saveDB(db) {
  let json;
  try {
    json = JSON.stringify(db);
  } catch (e) {
    return e?.message || String(e);
  }
  // Главное — сохранить основные данные. Если места не хватает, жертвуем старыми копиями.
  for (;;) {
    try {
      localStorage.setItem(KEY, json);
      break;
    } catch (e) {
      if (!isQuota(e)) return e?.message || String(e);
      const backups = listBackups();
      if (!backups.length) return 'закончилось место для данных сайта — сохрани резервную копию в файл и удали лишнее';
      localStorage.removeItem(backups[backups.length - 1]);
    }
  }
  try {
    const bk = BACKUP_PREFIX + todayKey();
    if (!localStorage.getItem(bk)) {
      localStorage.setItem(bk, json);
      for (const k of listBackups().slice(BACKUPS_TO_KEEP)) localStorage.removeItem(k);
    }
  } catch { /* копия на сегодня не поместилась — основные данные уже сохранены */ }
  return null;
}

// ───────────────────────── Состояние ─────────────────────────

const loaded = loadDB();
const state = {
  session: new LifeSession(loaded.db),
  savedRevision: -1,
  result: null,
  bridge: [],          // кнопки «В Напоминания» / «Поставить будильник» к последнему результату
  banner: loaded.warning,
  route: { name: 'home' },
};
const S = () => state.session;
const DB = () => state.session.db;
if (loaded.fresh || loaded.warning) persist(true);
navigator.storage?.persist?.().catch(() => {});

function persist(force = false) {
  if (!force && S().revision === state.savedRevision) return null;
  const err = saveDB(DB());
  if (!err) state.savedRevision = S().revision;
  return err;
}

// ───────────────────────── Связка с «Командами» ─────────────────────────

const pad = (n) => String(n).padStart(2, '0');
const dueKey = (t) => (t.due ? JSON.stringify([t.due, t.title]) : `none:${t.title}`);
const alarmKey = (a) => JSON.stringify([a.hour, a.minute, a.label, a.date, a.repeatWeekdays]);
const webSettings = () => DB().settings;

/** Ближайшее срабатывание будильника, если «Часы» могут его поставить (будильник в «Часах» — только время, без даты). */
function clockFireDate(alarm, now = new Date()) {
  if (!alarm.enabled) return null;
  const fire = C.alarmNextFireDate(alarm, now);
  if (!fire) return null;
  if (alarm.repeatWeekdays?.length) return fire;
  return fire - now <= 24 * 3600 * 1000 ? fire : null;
}

function bridgeFor(effects) {
  const out = [];
  for (const e of effects || []) {
    if (e.type === 'syncTask') {
      const t = C.task(DB(), e.taskID);
      if (!t || !t.status || !['notStarted', 'inProgress', 'postponed'].includes(t.status)) continue;
      if (!(t.due || t.kind === 'reminder')) continue;
      if (t.webSentKey === dueKey(t)) continue;
      out.push({ type: 'reminder', id: t.id, label: t.webSentKey ? `Обновить в «Напоминаниях»: ${t.title}` : `В «Напоминания»: ${t.title}` });
    } else if (e.type === 'scheduleAlarm') {
      const a = C.alarm(DB(), e.alarmID);
      if (!a || !a.enabled || a.webSentKey === alarmKey(a)) continue;
      if (!clockFireDate(a)) continue;
      out.push({ type: 'alarm', id: a.id, label: `Будильник в «Часах»: ${Fmt.time(a.hour, a.minute)}` });
    }
  }
  return out;
}

function reminderPayload(t) {
  const notes = [];
  if (t.details) notes.push(t.details);
  const parent = C.task(DB(), t.parentID);
  if (parent) notes.push(`Подзадача: ${parent.title}`);
  const project = C.project(DB(), t.projectID);
  if (project) notes.push(`Цель: ${project.title}`);
  if (t.recurrence) notes.push(`Повтор: ${Fmt.recurrence(t.recurrence)} (ведётся в Life OS)`);
  let alert = '';
  if (t.due) {
    if (t.due.hour != null) {
      alert = `${t.due.year}-${pad(t.due.month)}-${pad(t.due.day)} ${pad(t.due.hour)}:${pad(t.due.minute ?? 0)}`;
    } else {
      notes.push(`Срок: ${Fmt.day(t.due, new Date())}`);
    }
  }
  return { title: t.title, alert, notes: notes.join('\n') };
}

function runBridge(item) {
  const settings = webSettings();
  if (!settings.shortcutsReady) {
    location.hash = '#/setup';
    return;
  }
  let url;
  if (item.type === 'reminder') {
    const t = C.task(DB(), item.id);
    if (!t) return;
    url = shortcutURL(SC_REMINDER, reminderPayload(t));
    S().applyExternal((db) => { C.updateTask(db, t.id, Date.now(), (x) => { x.webSentKey = dueKey(x); x.webSentAt = Date.now(); }); });
  } else {
    const a = C.alarm(DB(), item.id);
    if (!a) return;
    url = shortcutURL(SC_ALARM, { time: `${pad(a.hour)}:${pad(a.minute)}`, label: a.label || 'Будильник' });
    S().applyExternal((db) => {
      const x = db.alarms.find((y) => y.id === a.id);
      if (x) { x.webSentKey = alarmKey(x); x.webSentAt = Date.now(); }
    });
  }
  state.bridge = state.bridge.filter((b) => !(b.type === item.type && b.id === item.id));
  persist();
  location.href = url;
  setTimeout(render, 300);
}

function shortcutURL(name, payload) {
  return `shortcuts://run-shortcut?name=${encodeURIComponent(name)}&input=text&text=${encodeURIComponent(JSON.stringify(payload))}`;
}

// ───────────────────────── Команды ─────────────────────────

function finish(result) {
  const err = persist();
  if (result?.assistantRequest) {
    result = {
      ...result, kind: 'info',
      message: `Подбор этапов с помощью AI на сайте недоступен (модель есть только в приложении для iOS 26). Перечисли этапы сам: «добавь этапы: первый, второй, третий» — я добавлю их в цель «${result.assistantRequest.projectTitle}».`,
    };
  }
  if (err && result) {
    result = { ...result, kind: 'error', message: `${result.message}\n⚠️ Не сохранено на устройстве: ${err}.` };
  }
  state.result = result;
  state.bridge = bridgeFor(result?.effects);
  const notes = [];
  for (const e of result?.effects || []) {
    if (e.type === 'scheduleAlarm') {
      const a = C.alarm(DB(), e.alarmID);
      if (a && a.enabled && !clockFireDate(a) && a.webSentKey !== alarmKey(a)) {
        notes.push('В «Часах» будильник ставится только на ближайшие сутки — кнопка появится в разделе «Будильники» накануне.');
      }
      if (a && a.repeatWeekdays?.length && webSettings().shortcutsReady) {
        notes.push(`Дни повтора (${Fmt.weekdays(a.repeatWeekdays)}) отметь в «Часах» у этого будильника — «Команды» не умеют передавать их.`);
      }
    }
  }
  if (notes.length && state.result) state.result = { ...state.result, message: `${state.result.message}\n${[...new Set(notes)].join('\n')}` };
  // Одно действие и включён автозапуск — сразу открываем «Команды» (нажатие кнопки — разрешённый жест).
  if (state.bridge.length === 1 && webSettings().shortcutsReady && webSettings().shortcutsAuto) {
    runBridge(state.bridge[0]);
  }
  render();
}

function submit(text) {
  const trimmed = text.trim();
  if (!trimmed) return;
  let result;
  try {
    result = S().submit(trimmed, new Date());
  } catch (e) {
    console.error(e);
    result = { kind: 'error', message: `Внутренняя ошибка: ${e.message}. Ничего не изменено.`, items: [], options: [], effects: [] };
  }
  finish(result);
}

function choose(index) {
  const option = state.result?.options?.[index];
  if (!option) return;
  finish(S().choose(option, new Date()));
}

function perform(cmd) {
  finish(S().perform(cmd, new Date()));
}

function undo() {
  // Настройки и отметки «уже отправлено в Команды» — факты о внешнем мире, отмена их не откатывает.
  const settings = { ...DB().settings };
  const sent = new Map();
  for (const x of [...DB().tasks, ...DB().alarms]) if (x.webSentKey) sent.set(x.id, [x.webSentKey, x.webSentAt]);
  const result = S().undo(new Date());
  DB().settings = { ...DB().settings, ...settings };
  for (const x of [...DB().tasks, ...DB().alarms]) {
    const v = sent.get(x.id);
    if (v) [x.webSentKey, x.webSentAt] = v;
  }
  state.savedRevision = -1;
  finish(result);
}

/** Изменение из интерфейса (одно действие в истории отмены). */
function mutate(description, fn) {
  let effects = [];
  try {
    effects = S().mutate(description, fn);
  } catch (e) {
    console.error(e);
    toast(`Не получилось: ${e.message}`);
    return;
  }
  const err = persist();
  if (err) toast(`Не сохранено: ${err}`);
  const bridge = bridgeFor(effects);
  if (bridge.length) {
    state.bridge = bridge;
    state.result = { kind: 'info', message: `${description}. Обновить запись в системе?`, items: [], options: [], effects };
  }
  render();
}

function toast(text) {
  state.banner = text;
  renderDock();
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { state.banner = null; renderDock(); }, 5000);
}

// ───────────────────────── Вспомогательное ─────────────────────────

const isOpen = (t) => ['notStarted', 'inProgress', 'postponed'].includes(t.status);

function isOverdue(t) {
  if (!isOpen(t) || !t.due) return false;
  const now = new Date();
  if (t.due.hour != null) return C.dueToDate(t.due) < now;
  return C.dueStartOfDay(t.due) < new Date(now.getFullYear(), now.getMonth(), now.getDate());
}

function subtitle(t) {
  const parts = [];
  if (t.due) parts.push(Fmt.shortDate(t.due, new Date()));
  if (t.recurrence) parts.push(Fmt.recurrence(t.recurrence));
  const parent = C.task(DB(), t.parentID);
  const project = C.project(DB(), t.projectID);
  if (parent) parts.push(`↳ ${parent.title}`);
  else if (project) parts.push(project.title);
  const subs = C.subtasksOf(DB(), t.id);
  if (subs.length) parts.push(`${subs.filter((s) => s.status === 'done').length}/${subs.length}`);
  if (t.status === 'inProgress') parts.push('в процессе');
  if (t.status === 'postponed') parts.push('отложена');
  return parts.join(' · ');
}

function ring(fraction, size = 56, width = 6, label = '') {
  const r = (size - width) / 2;
  const c = 2 * Math.PI * r;
  const f = Math.max(0, Math.min(1, fraction || 0));
  return `<svg class="ring" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-label="Прогресс ${Math.round(f * 100)}%">
    <circle class="bg" cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke-width="${width}"/>
    <circle class="fg" cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke-width="${width}" stroke-linecap="round"
      stroke-dasharray="${c}" stroke-dashoffset="${c * (1 - f)}" transform="rotate(-90 ${size / 2} ${size / 2})"/>
    ${label ? `<text x="50%" y="50%" text-anchor="middle" dominant-baseline="central">${esc(label)}</text>` : ''}</svg>`;
}

function taskRow(t) {
  const cls = t.status === 'done' ? 'done' : t.status === 'cancelled' ? 'cancelled' : '';
  const sub = subtitle(t);
  return `<div class="row">
    <button class="check ${cls}" data-act="toggle" data-id="${t.id}" aria-label="${t.status === 'done' ? 'Вернуть в работу' : 'Выполнить'}" ${t.status === 'cancelled' ? 'disabled' : ''}></button>
    <a class="main" href="#/task/${t.id}">
      <span class="t ${isOpen(t) ? '' : 'strike'}">${t.kind === 'reminder' ? '🔔 ' : ''}${esc(t.title)}</span>
      ${sub ? `<span class="s ${isOverdue(t) ? 'red' : ''}">${esc(sub)}</span>` : ''}
    </a><span class="chev">›</span></div>`;
}

function symbolFor(r) {
  switch (r.kind) {
    case 'task': { const t = C.task(DB(), r.id); return t?.status === 'done' ? '✅' : t?.kind === 'reminder' ? '🔔' : '◻️'; }
    case 'project': return '🎯';
    case 'note': return '📝';
    case 'alarm': return '⏰';
    case 'area': return areaEmoji(C.area(DB(), r.id));
    case 'reminder': return '🔔';
    default: return '#';
  }
}

function hrefFor(r) {
  switch (r.kind) {
    case 'task': return `#/task/${r.id}`;
    case 'project': return `#/project/${r.id}`;
    case 'note': return `#/note/${r.id}`;
    case 'area': return `#/area/${r.id}`;
    case 'alarm': return '#/alarms';
    case 'reminder': { const a = DB().reminders.find((x) => x.id === r.id); return a ? `#/task/${a.taskID}` : '#/reminders'; }
    default: return '#/search';
  }
}

function detailFor(r) {
  switch (r.kind) {
    case 'task': { const t = C.task(DB(), r.id); return t ? subtitle(t) : ''; }
    case 'project': { const p = C.progressOf(DB(), r.id); return p.total ? `${p.done} из ${p.total} · ${p.percent}%` : 'этапов пока нет'; }
    case 'note': { const n = C.note(DB(), r.id); return n ? n.body.slice(0, 80) : ''; }
    case 'alarm': { const a = C.alarm(DB(), r.id); return a ? Fmt.alarm(a, new Date()) : ''; }
    default: return '';
  }
}

function entityRow(r) {
  if (!C.exists(DB(), r)) return '';
  const d = detailFor(r);
  return `<a class="row link" href="${hrefFor(r)}"><span class="ico">${symbolFor(r)}</span>
    <span class="main"><span class="t">${esc(C.titleOf(DB(), r))}</span>${d ? `<span class="s">${esc(d)}</span>` : ''}</span><span class="chev">›</span></a>`;
}

const AREA_EMOJI = {
  'Обучение и развитие': '📚', 'Работа и проекты': '💼', 'Идеи и творчество': '💡', 'Финансы': '💰', 'Здоровье и спорт': '🏃',
  'Личная жизнь': '❤️', 'Саморазвитие': '🌱', 'Дом и повседневные дела': '🏠', 'Люди и коммуникации': '👥', 'Другое': '📦',
};
const areaEmoji = (a) => (a ? AREA_EMOJI[a.name] || esc(a.emoji || '') || '🔹' : '🔹');

const empty = (title, example) => `<div class="empty">${esc(title)}<small>Например: «${esc(example)}»</small></div>`;
const group = (title, inner, extra = '') => `${title ? `<div class="group-title"><span>${esc(title)}</span>${extra}</div>` : ''}<div class="group">${inner}</div>`;
const sortedAreas = () => [...DB().areas].sort((a, b) => a.order - b.order);

function setContext(section, focused = null, listing = null) {
  const ctx = S().context;
  ctx.section = section;
  ctx.focused = focused;
  if (listing) ctx.lastListing = listing;
}

function historyGroup(r) {
  const entries = DB().history.filter((h) => h.ref.kind === r.kind && h.ref.id === r.id).slice(-8).reverse();
  if (!entries.length) return '';
  return group('История', entries.map((h) => `<div class="row plain"><span class="main"><span class="t" style="font-size:15px">${esc(h.summary)}</span>
    <span class="s">${new Date(h.date).toLocaleString('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}</span></span></div>`).join(''));
}

// ───────────────────────── Экраны ─────────────────────────

const VIEWS = {};

VIEWS.home = () => {
  const now = new Date();
  const today = C.todayTasks(DB(), now);
  const open = today.filter(isOpen);
  const done = today.filter((t) => t.status === 'done').length;
  const upcoming = C.scheduledTasks(DB()).filter((t) => t.due && t.due.hour != null && C.dueToDate(t.due) >= now).slice(0, 3);
  const goals = C.activeProjects(DB()).sort((a, b) => b.updatedAt - a.updatedAt).slice(0, 4);
  setContext('home', null, open.map((t) => ref('task', t.id)));
  const date = now.toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long' });
  const tiles = [
    ['Задачи', '☑️', C.openTasks(DB()).filter((t) => t.kind === 'task').length, '#/tasks'],
    ['Напоминания', '🔔', C.scheduledTasks(DB()).length, '#/reminders'],
    ['Заметки', '📝', DB().notes.filter((n) => !n.isArchived).length, '#/notes'],
    ['Будильники', '⏰', DB().alarms.filter((a) => a.enabled).length, '#/alarms'],
    ['Цели', '🎯', C.activeProjects(DB()).length, '#/projects'],
    ['Направления', '🧭', DB().areas.length, '#/areas'],
    ['Входящие', '📥', DB().notes.filter((n) => n.isInbox && !n.isArchived).length, '#/inbox'],
    ['Архив', '🗄️', '', '#/archive'],
  ];
  return {
    title: 'Life OS', large: true,
    right: '<a class="icon-btn" href="#/search" aria-label="Поиск">🔍</a><a class="icon-btn" href="#/settings" aria-label="Настройки">⚙️</a>',
    html: `
      <div class="hero">${ring(today.length ? done / today.length : 0, 58, 7)}
        <div><h2>${esc(date)}</h2><p>${open.length ? `Осталось на сегодня: ${esc(Fmt.count(open.length, 'задача', 'задачи', 'задач'))}` : 'На сегодня всё сделано'}</p></div></div>
      ${group('Сегодня', open.length ? open.slice(0, 6).map(taskRow).join('') + (open.length > 6 ? `<a class="row link action" href="#/today">Все задачи на сегодня (${open.length})</a>` : '')
        : empty('Задач на сегодня нет', 'сегодня позвонить маме в 19:00'), '<a href="#/today">Все</a>')}
      ${upcoming.length ? group('Ближайшие напоминания', upcoming.map(taskRow).join(''), '<a href="#/reminders">Все</a>') : ''}
      ${goals.length ? group('Цели и проекты', goals.map((p) => projectRow(p)).join(''), '<a href="#/projects">Все</a>') : ''}
      <div class="group-title"><span>Разделы</span></div>
      <div class="tiles">${tiles.map(([n, i, c, h]) => `<a class="tile" href="${h}"><span class="top"><span>${i}</span><span class="num">${c}</span></span><span class="name">${n}</span></a>`).join('')}</div>
      ${!webSettings().shortcutsReady ? `<div class="group-title"><span>Настройка</span></div><div class="group"><a class="row link" href="#/setup"><span class="ico">⚡️</span><span class="main"><span class="t">Подключить «Напоминания» и «Часы»</span><span class="s">5 минут, один раз — через приложение «Команды»</span></span><span class="chev">›</span></a></div>` : ''}
    `,
  };
};

function projectRow(p) {
  const pr = C.progressOf(DB(), p.id);
  return `<a class="row link" href="#/project/${p.id}">${ring(pr.fraction, 32, 4)}<span class="main"><span class="t">${esc(p.title)}</span>
    <span class="s">${pr.total ? `${pr.done} из ${Fmt.count(pr.total, 'этапа', 'этапов', 'этапов')} · ${pr.percent}%` : 'Этапов пока нет'}</span></span><span class="chev">›</span></a>`;
}

const TASK_FILTERS = [['today', 'Сегодня'], ['open', 'Открытые'], ['overdue', 'Просрочено'], ['done', 'Выполнено']];

function tasksView(filter) {
  const now = new Date();
  let tasks;
  if (filter === 'today') tasks = C.todayTasks(DB(), now);
  else if (filter === 'overdue') tasks = C.overdueTasks(DB(), now);
  else if (filter === 'done') tasks = DB().tasks.filter((t) => t.status === 'done').sort((a, b) => (b.completedAt || b.updatedAt) - (a.completedAt || a.updatedAt)).slice(0, 300);
  else tasks = C.openTasks(DB()).filter((t) => !t.parentID).sort(C.taskOrder);
  setContext(filter === 'today' ? 'today' : 'tasks', null, tasks.map((t) => ref('task', t.id)));
  const seg = `<div class="segments">${TASK_FILTERS.map(([k, n]) => `<button data-act="filter" data-to="${k}" class="${k === filter ? 'on' : ''}">${n}</button>`).join('')}</div>`;
  let body;
  if (!tasks.length) {
    body = `<div class="group">${empty({ today: 'На сегодня задач нет', open: 'Открытых задач нет', overdue: 'Просроченных задач нет', done: 'Выполненных задач пока нет' }[filter], 'купить продукты завтра в 18:00')}</div>`;
  } else if (filter === 'open') {
    const byProject = new Map();
    for (const t of tasks) {
      const k = t.projectID || '';
      if (!byProject.has(k)) byProject.set(k, []);
      byProject.get(k).push(t);
    }
    const keys = [...byProject.keys()].sort((a, b) => (a === '' ? -1 : b === '' ? 1 : (C.project(DB(), a)?.title || '').localeCompare(C.project(DB(), b)?.title || '', 'ru')));
    body = keys.map((k) => group(k ? C.project(DB(), k)?.title || 'Цель' : 'Без цели', byProject.get(k).map(taskRow).join(''))).join('');
  } else {
    body = group('', tasks.map(taskRow).join(''));
  }
  return { title: filter === 'today' ? 'Сегодня' : 'Задачи', html: seg + body };
}

VIEWS.today = () => tasksView(state.taskFilter || 'today');
VIEWS.tasks = () => tasksView(state.taskFilter || 'open');

VIEWS.reminders = () => {
  const items = C.scheduledTasks(DB());
  setContext('reminders', null, items.map((t) => ref('task', t.id)));
  const ready = webSettings().shortcutsReady;
  const pending = items.filter((t) => t.webSentKey !== dueKey(t));
  return {
    title: 'Напоминания',
    html: `
      <div class="note-foot" style="margin-top:12px">${ready
        ? 'Системные напоминания создаются в Apple «Напоминания» через «Команды» — кнопкой после каждой команды.'
        : 'Сейчас напоминания хранятся только здесь — сигнал не придёт. <a href="#/setup">Подключить Apple «Напоминания»</a>.'}</div>
      ${group('', items.length ? items.map(taskRow).join('') : empty('Напоминаний нет', 'напомни завтра в 9 оплатить интернет'))}
      ${ready && pending.length ? group('Ещё не отправлены в «Напоминания»', pending.map((t) => `<button class="row action" data-act="bridge" data-type="reminder" data-id="${t.id}"><span class="ico">➕</span><span class="main"><span class="t">${esc(t.title)}</span><span class="s">${esc(t.due ? Fmt.shortDate(t.due, new Date()) : 'без срока')}</span></span></button>`).join('')) : ''}`,
  };
};

VIEWS.task = (id) => {
  const t = C.task(DB(), id);
  if (!t) return { title: 'Задача', html: '<div class="empty">Задача удалена</div>' };
  setContext('tasks', ref('task', t.id));
  const subs = C.subtasksOf(DB(), t.id);
  const alerts = C.alertsFor(DB(), t.id);
  const alarms = C.alarmsLinkedTo(DB(), t.id);
  const statuses = ['notStarted', 'inProgress', 'done', 'postponed', 'cancelled'];
  const notes = C.notesForTask(DB(), t.id);
  const tags = (t.tagIDs || []).map((x) => C.tag(DB(), x)?.name).filter(Boolean);
  const hasTime = t.due && t.due.hour != null;
  const ready = webSettings().shortcutsReady;
  return {
    title: t.kind === 'reminder' ? 'Напоминание' : 'Задача',
    html: `
      ${group('', `<div class="row plain"><input class="field title" data-change="task-title" data-id="${t.id}" value="${esc(t.title)}" aria-label="Название"></div>
        <label class="row plain"><span class="main">Статус</span><select class="inline" data-change="task-status" data-id="${t.id}">
          ${statuses.map((s) => `<option value="${s}" ${s === t.status ? 'selected' : ''}>${esc(C.statusTitle(s))}</option>`).join('')}</select></label>`)}
      ${group('Срок', `<button class="row link" data-act="due-editor" data-id="${t.id}"><span class="ico">📅</span><span class="main"><span class="t">${esc(t.due ? Fmt.due(t.due, new Date()) : 'Без срока')}</span>
          ${t.recurrence ? `<span class="s">${esc(Fmt.recurrence(t.recurrence))}</span>` : ''}</span><span class="chev">›</span></button>
        ${hasTime ? alerts.map((a) => `<div class="row"><span class="ico">🔔</span><span class="main">${a.offsetMinutes === 0 ? 'В момент срока' : `За ${esc(Fmt.offset(a.offsetMinutes))}`}</span>
          <button class="btn" data-act="remove-alert" data-id="${a.id}">Убрать</button></div>`).join('') + `<label class="row action"><span class="ico">➕</span><span class="main">Добавить напоминание</span>
          <select class="inline" data-change="add-alert" data-id="${t.id}"><option value="">выбрать</option>${[0, 5, 15, 30, 60, 120, 1440].map((o) => `<option value="${o}">${o === 0 ? 'в момент срока' : `за ${esc(Fmt.offset(o))}`}</option>`).join('')}</select></label>` : ''}
        ${(t.due || t.kind === 'reminder') && isOpen(t) ? `<button class="row action" data-act="bridge" data-type="reminder" data-id="${t.id}"><span class="ico">📲</span><span class="main"><span class="t">${t.webSentKey === dueKey(t) ? 'Отправлено в «Напоминания»' : t.webSentKey ? 'Обновить в «Напоминаниях»' : 'Добавить в Apple «Напоминания»'}</span>
          <span class="s">${ready ? (t.webSentKey && t.webSentKey !== dueKey(t) ? 'Старую запись в «Напоминаниях» удали вручную' : 'через «Команды»') : 'сначала настрой «Команды»'}</span></span></button>` : ''}`)}
      ${group('Будильники', alarms.map((a) => alarmRow(a)).join('') + (hasTime
        ? `<label class="row action"><span class="ico">⏰</span><span class="main">Будильник до задачи</span><select class="inline" data-change="add-alarm" data-id="${t.id}"><option value="">выбрать</option>${[5, 10, 15, 30, 60].map((o) => `<option value="${o}">за ${esc(Fmt.offset(o))}</option>`).join('')}</select></label>`
        : (alarms.length ? '' : '<div class="row plain"><span class="main s">Будильник «за N минут» можно поставить, когда у задачи есть время.</span></div>')))}
      ${group('Подзадачи', subs.map(taskRow).join('') + `<div class="row"><span class="ico">➕</span><input class="field" data-enter="add-subtask" data-id="${t.id}" placeholder="Новая подзадача" enterkeyhint="done"></div>`)}
      ${group('Связи', `<label class="row plain"><span class="main">Цель</span><select class="inline" data-change="task-project" data-id="${t.id}">
          <option value="">—</option>${C.activeProjects(DB()).map((p) => `<option value="${p.id}" ${p.id === t.projectID ? 'selected' : ''}>${esc(p.title)}</option>`).join('')}</select></label>
        <label class="row plain"><span class="main">Направление</span><select class="inline" data-change="task-area" data-id="${t.id}">
          <option value="">—</option>${sortedAreas().map((a) => `<option value="${a.id}" ${a.id === t.areaID ? 'selected' : ''}>${esc(a.name)}</option>`).join('')}</select></label>
        ${t.parentID && C.task(DB(), t.parentID) ? `<a class="row link" href="#/task/${t.parentID}"><span class="main">Входит в</span><span class="value">${esc(C.task(DB(), t.parentID).title)}</span><span class="chev">›</span></a>` : ''}
        ${notes.map((n) => entityRow(ref('note', n.id))).join('')}
        ${tags.length ? `<div class="row plain"><span class="main s">${esc(tags.map((x) => `#${x}`).join(' '))}</span></div>` : ''}`)}
      ${group('Описание', `<div class="row plain"><textarea class="field" style="min-height:70px" data-change="task-details" data-id="${t.id}" placeholder="Подробности">${esc(t.details || '')}</textarea></div>`)}
      ${historyGroup(ref('task', t.id))}
      ${group('', `<button class="row destructive" data-act="delete-task" data-id="${t.id}">Удалить ${subs.length ? 'задачу с подзадачами' : 'задачу'}</button>`)}`,
  };
};

function alarmRow(a, withSwitch = true) {
  const parts = [];
  if (a.label) parts.push(a.label);
  if (a.repeatWeekdays?.length) parts.push(Fmt.weekdays(a.repeatWeekdays));
  else if (a.date) parts.push(Fmt.day(a.date, new Date()));
  if (a.anchor) parts.push(`за ${Fmt.offset(a.anchor.offsetMinutes)} до задачи`);
  const canClock = clockFireDate(a);
  const sent = a.webSentKey === alarmKey(a);
  return `<div class="row">
    <span class="main"><span class="t alarm-time ${a.enabled ? '' : 'alarm-off'}">${Fmt.time(a.hour, a.minute)}</span>
      <span class="s">${esc(parts.join(' · '))}</span>
      ${a.enabled ? `<span class="s">${sent ? '✓ Поставлен в «Часах»' : canClock ? `<button class="btn" style="margin-top:4px" data-act="bridge" data-type="alarm" data-id="${a.id}">Поставить в «Часах»</button>` : 'В «Часы» — за сутки до срабатывания'}</span>` : ''}
    </span>
    ${withSwitch ? `<input type="checkbox" class="switch" data-change="alarm-enabled" data-id="${a.id}" ${a.enabled ? 'checked' : ''} aria-label="Включён">` : ''}
  </div>`;
}

VIEWS.alarms = () => {
  const alarms = [...DB().alarms].sort((a, b) => a.hour - b.hour || a.minute - b.minute);
  setContext('alarms', null, alarms.map((a) => ref('alarm', a.id)));
  return {
    title: 'Будильники',
    right: '<button class="icon-btn" data-act="alarm-editor" aria-label="Новый будильник">＋</button>',
    html: `
      <div class="note-foot" style="margin-top:12px">${webSettings().shortcutsReady
        ? 'Будильник ставится в приложение «Часы» через «Команды». Выключение или удаление здесь не трогает «Часы» — выключи там.'
        : 'Сайт сам звонить не умеет. <a href="#/setup">Подключи «Часы» через «Команды»</a> — тогда будильники будут настоящими.'}</div>
      ${group('', alarms.length ? alarms.map((a) => `<div class="row-wrap">${alarmRow(a)}</div>`).join('') : empty('Будильников нет', 'будильник на 7:30 по будням'))}
      ${alarms.length ? group('', alarms.map((a) => `<button class="row destructive" style="justify-content:flex-start" data-act="delete-alarm" data-id="${a.id}">Удалить ${Fmt.time(a.hour, a.minute)}${a.label ? ` · ${esc(a.label)}` : ''}</button>`).join('')) : ''}`,
  };
};

VIEWS.notes = () => {
  const f = state.noteArea || null;
  const notes = DB().notes.filter((n) => !n.isArchived && (!f || n.areaIDs.includes(f))).sort((a, b) => b.updatedAt - a.updatedAt);
  setContext('notes', null, notes.map((n) => ref('note', n.id)));
  const used = sortedAreas().filter((a) => DB().notes.some((n) => n.areaIDs.includes(a.id)));
  return {
    title: 'Заметки',
    html: `<div class="chips"><button class="chip ${f ? '' : 'on'}" data-act="note-area" data-id="">Все</button>${used.map((a) => `<button class="chip ${f === a.id ? 'on' : ''}" data-act="note-area" data-id="${a.id}">${esc(a.name)}</button>`).join('')}</div>
      ${group('', notes.length ? notes.map(noteRow).join('') : empty('Заметок нет', 'заметка: идея для ролика про утренние привычки'))}`,
  };
};

function noteRow(n) {
  const areas = n.areaIDs.map((x) => C.area(DB(), x)?.name).filter(Boolean).join(' · ');
  return `<a class="row link" href="#/note/${n.id}"><span class="ico">${n.isInbox ? '📥' : '📝'}</span><span class="main"><span class="t">${esc(n.title)}</span>
    ${n.body && n.body !== n.title ? `<span class="s">${esc(n.body.slice(0, 120))}</span>` : ''}${areas ? `<span class="s" style="color:var(--faint)">${esc(areas)}</span>` : ''}</span><span class="chev">›</span></a>`;
}

VIEWS.note = (id) => {
  const n = C.note(DB(), id);
  if (!n) return { title: 'Заметка', html: '<div class="empty">Заметка удалена</div>' };
  setContext('notes', ref('note', n.id));
  const projects = C.projectsForNote(DB(), n.id);
  const tasks = C.related(DB(), ref('note', n.id), 'task');
  const tags = (n.tagIDs || []).map((x) => C.tag(DB(), x)?.name).filter(Boolean);
  return {
    title: 'Заметка',
    html: `
      ${group('', `<div class="row plain"><input class="field title" data-change="note-title" data-id="${n.id}" value="${esc(n.title)}" aria-label="Заголовок"></div>
        <div class="row plain"><textarea class="field" data-change="note-body" data-id="${n.id}" aria-label="Текст">${esc(n.body)}</textarea></div>`)}
      ${group('Действия', `<button class="row action" data-act="extract" data-id="${n.id}"><span class="ico">☑️</span><span class="main">Создать задачи из заметки</span></button>
        <button class="row action" data-act="share-note" data-id="${n.id}"><span class="ico">📤</span><span class="main">Поделиться (например, в Apple «Заметки»)</span></button>
        <button class="row action" data-act="archive-note" data-id="${n.id}"><span class="ico">🗄️</span><span class="main">${n.isArchived ? 'Вернуть из архива' : 'В архив'}</span></button>
        ${n.isInbox ? `<button class="row action" data-act="unbox-note" data-id="${n.id}"><span class="ico">📤</span><span class="main">Убрать из «Входящих»</span></button>` : ''}`)}
      ${group('Связи', `${sortedAreas().map((a) => `<label class="row plain"><span class="main">${areaEmoji(a)} ${esc(a.name)}</span><input type="checkbox" class="switch" data-change="note-area-toggle" data-id="${n.id}" data-area="${a.id}" ${n.areaIDs.includes(a.id) ? 'checked' : ''}></label>`).join('')}
        ${projects.map((p) => entityRow(ref('project', p.id))).join('')}
        ${C.activeProjects(DB()).length ? `<label class="row action"><span class="ico">🔗</span><span class="main">Связать с целью</span><select class="inline" data-change="note-link-project" data-id="${n.id}"><option value="">выбрать</option>${C.activeProjects(DB()).map((p) => `<option value="${p.id}">${esc(p.title)}</option>`).join('')}</select></label>` : ''}
        ${tasks.map(entityRow).join('')}
        ${tags.length ? `<div class="row plain"><span class="main s">${esc(tags.map((x) => `#${x}`).join(' '))}</span></div>` : ''}`)}
      ${historyGroup(ref('note', n.id))}
      ${group('', `<button class="row destructive" data-act="delete-note" data-id="${n.id}">Удалить заметку</button>`)}`,
  };
};

VIEWS.inbox = () => {
  const items = DB().notes.filter((n) => n.isInbox && !n.isArchived).sort((a, b) => b.createdAt - a.createdAt);
  setContext('inbox', null, items.map((n) => ref('note', n.id)));
  return {
    title: 'Входящие',
    html: group('', items.length ? items.map((n) => {
      const sug = Classifier.areas(`${n.title} ${n.body}`, DB(), { limit: 1 })[0];
      const area = C.area(DB(), sug);
      return `<div class="row-wrap">${noteRow(n)}<div class="row plain" style="padding-top:0;gap:8px">
        ${area ? `<button class="btn" data-act="inbox-area" data-id="${n.id}" data-area="${area.id}">${areaEmoji(area)} ${esc(area.name)}</button>` : ''}
        <button class="btn" data-act="inbox-task" data-id="${n.id}" data-area="${area?.id || ''}">☑️ В задачи</button></div></div>`;
    }).join('') : empty('Входящие пусты', 'во входящие: посмотреть курсы по фотографии')),
  };
};

VIEWS.projects = () => {
  const active = C.activeProjects(DB()).sort((a, b) => b.updatedAt - a.updatedAt);
  const finished = DB().projects.filter((p) => p.status !== 'active').sort((a, b) => b.updatedAt - a.updatedAt);
  setContext('projects', null, active.map((p) => ref('project', p.id)));
  return {
    title: 'Цели и проекты',
    html: `${group('Активные', active.length ? active.map(projectRow).join('') : empty('Целей пока нет', 'цель: запустить YouTube-канал, этапы: придумать название, снять первый ролик'))}
      ${finished.length ? group('Завершённые и архив', finished.map((p) => `<a class="row link" href="#/project/${p.id}"><span class="main"><span class="t" style="color:var(--muted)">${esc(p.title)}</span></span><span class="value">${esc(C.projectStatusTitle(p.status))}</span><span class="chev">›</span></a>`).join('')) : ''}`,
  };
};

VIEWS.project = (id) => {
  const p = C.project(DB(), id);
  if (!p) return { title: 'Цель', html: '<div class="empty">Цель удалена</div>' };
  const pr = C.progressOf(DB(), p.id);
  const showDone = state.showDone !== false;
  const stages = C.tasksIn(DB(), p.id).filter((t) => !t.parentID && (showDone || isOpen(t)));
  const notes = C.notesForProject(DB(), p.id);
  setContext('projectDetail', ref('project', p.id), stages.map((t) => ref('task', t.id)));
  const area = C.area(DB(), p.areaID);
  return {
    title: p.kind === 'goal' ? 'Цель' : 'Проект',
    html: `
      <div class="hero">${ring(pr.fraction, 72, 8, `${pr.percent}%`)}
        <div style="flex:1;min-width:0"><input class="field title" data-change="project-title" data-id="${p.id}" value="${esc(p.title)}" aria-label="Название">
          <p>${pr.total ? `Выполнено ${pr.done} из ${esc(Fmt.count(pr.total, 'этапа', 'этапов', 'этапов'))}` : 'Этапов пока нет'}</p>
          ${area ? `<p>${areaEmoji(area)} ${esc(area.name)}</p>` : ''}${p.status !== 'active' ? `<p style="color:var(--orange)">${esc(C.projectStatusTitle(p.status))}</p>` : ''}</div></div>
      ${group('Этапы', stages.map((t) => taskRow(t) + C.subtasksOf(DB(), t.id).map((s) => `<div style="padding-left:28px">${taskRow(s)}</div>`).join('')).join('')
        + `<div class="row"><span class="ico">➕</span><input class="field" data-enter="add-stage" data-id="${p.id}" placeholder="Новый этап" enterkeyhint="done"></div>`,
        `<button data-act="toggle-done">${showDone ? 'Скрыть выполненные' : 'Показать все'}</button>`)}
      <div class="note-foot">Текст в нижнем поле тоже станет этапом этой цели: «снять первый ролик до пятницы».</div>
      ${notes.length ? group('Заметки', notes.map(noteRow).join('')) : ''}
      ${group('Действия', `${p.status === 'active'
        ? `<button class="row action" data-act="complete-project" data-id="${p.id}"><span class="ico">🏁</span><span class="main">Завершить цель</span></button>
           <button class="row action" data-act="project-status" data-status="archived" data-id="${p.id}"><span class="ico">🗄️</span><span class="main">В архив</span></button>`
        : `<button class="row action" data-act="project-status" data-status="active" data-id="${p.id}"><span class="ico">↩️</span><span class="main">Вернуть в активные</span></button>`}
        <label class="row plain"><span class="main">Направление</span><select class="inline" data-change="project-area" data-id="${p.id}"><option value="">—</option>${sortedAreas().map((a) => `<option value="${a.id}" ${a.id === p.areaID ? 'selected' : ''}>${esc(a.name)}</option>`).join('')}</select></label>`)}
      ${historyGroup(ref('project', p.id))}
      ${group('', `<button class="row destructive" data-act="delete-project" data-id="${p.id}">Удалить цель</button>`)}`,
  };
};

VIEWS.areas = () => {
  setContext('areas');
  const count = (id) => C.openTasks(DB()).filter((t) => t.areaID === id).length + DB().notes.filter((n) => !n.isArchived && n.areaIDs.includes(id)).length;
  return {
    title: 'Направления жизни',
    right: '<button class="icon-btn" data-act="new-area" aria-label="Новое направление">＋</button>',
    html: group('', sortedAreas().map((a) => `<a class="row link" href="#/area/${a.id}"><span class="ico">${areaEmoji(a)}</span><span class="main">${esc(a.name)}</span><span class="value">${count(a.id) || ''}</span><span class="chev">›</span></a>`).join('')),
  };
};

VIEWS.area = (id) => {
  const a = C.area(DB(), id);
  if (!a) return { title: 'Направление', html: '<div class="empty">Направление удалено</div>' };
  const tasks = C.openTasks(DB()).filter((t) => t.areaID === id).sort(C.taskOrder);
  const projects = DB().projects.filter((p) => p.areaID === id && p.status === 'active');
  const notes = DB().notes.filter((n) => !n.isArchived && n.areaIDs.includes(id)).sort((x, y) => y.updatedAt - x.updatedAt);
  setContext('areas', ref('area', id), tasks.map((t) => ref('task', t.id)));
  return {
    title: a.name,
    right: '<button class="icon-btn" data-act="edit-area" data-id="' + a.id + '">Изм.</button>',
    html: `${!tasks.length && !projects.length && !notes.length ? `<div class="group">${empty('Здесь пока пусто', `идея: ${a.name.toLowerCase()} — …`)}</div>` : ''}
      ${projects.length ? group('Цели', projects.map(projectRow).join('')) : ''}
      ${tasks.length ? group('Задачи', tasks.map(taskRow).join('')) : ''}
      ${notes.length ? group('Заметки', notes.map(noteRow).join('')) : ''}
      ${group('Ключевые слова', `<div class="row plain"><span class="main s" style="white-space:normal">${esc((a.keywords || []).slice(0, 12).join(', ') || '—')}</span></div>`)}
      <div class="note-foot">По ключевым словам новые задачи и заметки сами попадают в это направление.</div>
      ${a.isFallback ? '' : group('', `<button class="row destructive" data-act="delete-area" data-id="${a.id}">Удалить направление</button>`)}`,
  };
};

const ARCHIVE_TABS = [['done', 'Выполнено'], ['goals', 'Цели'], ['notes', 'Заметки'], ['history', 'История']];

VIEWS.archive = () => {
  setContext('archive');
  const tab = state.archiveTab || 'done';
  let body = '';
  if (tab === 'done') {
    const tasks = DB().tasks.filter((t) => !isOpen(t)).sort((a, b) => (b.completedAt || b.updatedAt) - (a.completedAt || a.updatedAt)).slice(0, 300);
    body = group('', tasks.length ? tasks.map(taskRow).join('') : empty('Пока ничего не завершено', 'сделал отчёт'));
  } else if (tab === 'goals') {
    const ps = DB().projects.filter((p) => p.status !== 'active');
    body = group('', ps.length ? ps.map((p) => `<a class="row link" href="#/project/${p.id}"><span class="main"><span class="t">${esc(p.title)}</span><span class="s">${esc(C.projectStatusTitle(p.status))}${p.completedAt ? ` · ${new Date(p.completedAt).toLocaleDateString('ru-RU')}` : ''}</span></span><span class="chev">›</span></a>`).join('') : empty('Завершённых целей нет', 'заверши цель …'));
  } else if (tab === 'notes') {
    const ns = DB().notes.filter((n) => n.isArchived).sort((a, b) => b.updatedAt - a.updatedAt);
    body = group('', ns.length ? ns.map(noteRow).join('') : empty('Архив заметок пуст', 'кнопка «В архив» в заметке'));
  } else {
    const hs = DB().history.slice(-300).reverse();
    body = group('', hs.length ? hs.map((h) => `<a class="row link" href="${C.exists(DB(), h.ref) ? hrefFor(h.ref) : '#/archive'}"><span class="main"><span class="t" style="font-size:15px">${esc(h.summary)}</span>
      <span class="s">${new Date(h.date).toLocaleString('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}</span></span></a>`).join('') : '<div class="empty">История пуста</div>');
  }
  return {
    title: 'Архив и история',
    html: `<div class="segments">${ARCHIVE_TABS.map(([k, n]) => `<button data-act="archive-tab" data-to="${k}" class="${k === tab ? 'on' : ''}">${n}</button>`).join('')}</div>${body}`,
  };
};

VIEWS.search = () => {
  const q = state.query || '';
  const results = q.trim().length < 2 ? [] : searchIndex(q, DB());
  setContext('search', null, results);
  return {
    title: 'Поиск',
    html: `<div class="group" style="margin-top:10px"><div class="row plain"><span class="ico">🔍</span><input class="field" id="search" type="search" placeholder="Задачи, заметки, цели…" value="${esc(q)}" autocomplete="off"></div></div>
      <div id="search-results">${searchResults(q, results)}</div>`,
    after: () => { const el = $('#search'); if (el && !state.searchBlurred) { el.focus(); el.setSelectionRange(el.value.length, el.value.length); } },
  };
};

function searchResults(q, results) {
  if (q.trim().length < 2) return '';
  return group(`Найдено: ${results.length}`, results.length ? results.map(entityRow).join('') : '<div class="empty">Ничего не найдено</div>');
}

VIEWS.settings = () => {
  setContext('settings');
  const s = webSettings();
  const db = DB();
  return {
    title: 'Настройки',
    html: `
      ${group('Apple «Напоминания» и «Часы»', `<a class="row link" href="#/setup"><span class="ico">⚡️</span><span class="main"><span class="t">Настройка «Команд»</span><span class="s">${s.shortcutsReady ? 'Готово' : 'Не настроено'}</span></span><span class="chev">›</span></a>
        <label class="row plain"><span class="main"><span class="t">«Команды» настроены</span><span class="s">Показывать кнопки отправки</span></span><input type="checkbox" class="switch" data-change="setting" data-key="shortcutsReady" ${s.shortcutsReady ? 'checked' : ''}></label>
        <label class="row plain"><span class="main"><span class="t">Отправлять сразу</span><span class="s">Без кнопки, если действие одно</span></span><input type="checkbox" class="switch" data-change="setting" data-key="shortcutsAuto" ${s.shortcutsAuto ? 'checked' : ''}></label>`)}
      ${group('Данные', `<button class="row action" data-act="export"><span class="ico">💾</span><span class="main"><span class="t">Сохранить резервную копию</span><span class="s">Файл в «Файлы» или iCloud Drive</span></span></button>
        <label class="row action"><span class="ico">♻️</span><span class="main">Восстановить из файла…</span><input type="file" accept="application/json,.json" data-change="import" hidden></label>
        <div class="row plain"><span class="main">Записей</span><span class="value">${db.tasks.length} задач · ${db.notes.length} заметок · ${db.projects.length} целей</span></div>
        <div class="row plain"><span class="main">Автокопии</span><span class="value">${listBackups().length} (по дням)</span></div>`)}
      <div class="note-foot">Все данные хранятся только в этом браузере на этом iPhone — без сервера и регистрации. Открывай Life OS иконкой с экрана «Домой»: так iOS не удаляет данные сайта. Раз в неделю сохраняй резервную копию.</div>
      ${group('Как пользоваться', `<div class="row plain"><span class="main" style="font-size:15px;line-height:1.6">${[
        'Завтра в 18:00 купить продукты', 'Напомни в пятницу в 10 позвонить в банк', 'Цель: выучить английский. Этапы: выбрать курс, заниматься 3 раза в неделю',
        'Добавь туда подзадачу пройти тест на уровень', 'Заметка: идеи для подарка маме — книга, плед', 'Будильник на 7:30 по будням',
        'Перенеси созвон на понедельник', 'Что у меня на сегодня?', 'Отмени последнее'].map((x) => `«${esc(x)}»`).join('<br>')}</span></div>`)}
      <div class="note-foot">Life OS · веб-версия · работает без интернета</div>`,
  };
};

VIEWS.setup = () => {
  setContext('settings');
  return {
    title: 'Подключение «Команд»',
    html: `<div class="prose" style="margin-top:10px">
      <p>Сайт не может сам писать в «Напоминания» и ставить будильники — это умеет встроенное приложение iPhone <b>«Команды»</b>.
      Нужно один раз создать в нём две быстрые команды. Займёт 5–10 минут.</p>

      <h3>Команда 1 — «${SC_REMINDER}»</h3>
      <ol>
        <li>Открой приложение <b>«Команды»</b> → вкладка «Быстрые команды» → <span class="kbd">＋</span> вверху справа.</li>
        <li>Нажми на название вверху → «Переименовать» → впиши точно: <code>${SC_REMINDER}</code></li>
        <li>Нажми «Добавить действие», в поиске введи <b>словарь</b> → выбери <b>«Получить словарь из»</b>. В синем поле должно стоять <b>«Входные данные Быстрой команды»</b> (если пусто — нажми на поле и выбери его). Сверху сам появится блок «Получить входные данные от Ниоткуда» — это нормально, ничего в нём не меняй.</li>
        <li>Добавь действие <b>«Получить значение словаря»</b> (поиск: <b>значение</b>). Нажми «Ключ» → впиши <code>title</code>.</li>
        <li>Ещё раз <b>«Получить значение словаря»</b>, ключ <code>alert</code>. Затем ещё раз — ключ <code>notes</code>.</li>
        <li>Добавь действие <b>«Если»</b>. Нажми «Входные данные» → выбери второе <b>«Значение словаря»</b> (alert). Условие — <b>«имеет любое значение»</b>.</li>
        <li>Внутрь «Если» (перед «Иначе») добавь <b>«Получить даты из»</b> (поиск: <b>даты</b>) → в поле выбери второе «Значение словаря» (alert). Так текст «2026-12-08 18:00» станет настоящей датой.</li>
        <li>Сразу под ним (всё ещё перед «Иначе») добавь <b>«Добавить новое напоминание»</b>: в поле текста выбери первое «Значение словаря» (title), нажми «Показать больше»: <b>Список</b> — любой (лучше создай в «Напоминаниях» список «Life OS»), <b>Оповещение</b> → «Даты», <b>Заметки</b> → «Значение словаря» (notes).</li>
        <li>После «Иначе» добавь ещё одно <b>«Добавить новое напоминание»</b> — так же, но без оповещения.</li>
        <li>Нажми «Готово».</li>
      </ol>

      <h3>Команда 2 — «${SC_ALARM}»</h3>
      <ol>
        <li>Новая команда, название точно: <code>${SC_ALARM}</code></li>
        <li><b>«Получить словарь из»</b> → «Входные данные Быстрой команды».</li>
        <li><b>«Получить значение словаря»</b> с ключом <code>time</code>, затем ещё одно с ключом <code>label</code>.</li>
        <li>Добавь действие <b>«Создать будильник»</b> (поиск: <b>будильник</b>, приложение «Часы»). <b>Время</b> → «Значение словаря» (time). Нажми «Показать больше» → <b>Подпись</b> → «Значение словаря» (label).</li>
        <li>«Готово».</li>
      </ol>

      <h3>Проверка</h3>
      <ol>
        <li>Включи переключатель ниже.</li>
        <li>Напиши внизу: <code>напомни через 5 минут проверить Life OS</code> → нажми кнопку <b>«В „Напоминания“»</b>.</li>
        <li>Safari спросит «Открыть в „Быстрых командах“?» — нажми «Открыть». При первом запуске «Команды» попросят доступ к «Напоминаниям» — «Разрешить». Вернись в Life OS кнопкой «◀» в левом верхнем углу или с иконки на экране «Домой».</li>
        <li>Через 5 минут придёт напоминание от Apple «Напоминаний».</li>
      </ol>
      <p class="tip">Если будильник не создаётся (ошибка про время) — в команде 2 перед «Создать будильник» добавь «Получить даты из» → «Значение словаря» (time), а в поле «Время» выбери «Даты». Названия команд должны совпадать буква в букву, иначе сайт их не найдёт.</p>
      <p class="tip">Будильник в «Часах» привязан ко времени, а не к дате, поэтому Life OS отправляет его только когда до звонка меньше суток. Дни повтора (по будням и т.п.) отметь в «Часах» вручную. Отметка «выполнено» в «Напоминаниях» обратно на сайт не приходит — отмечай в Life OS.</p>
    </div>
    ${group('', `<label class="row plain"><span class="main"><span class="t">Обе команды созданы</span></span><input type="checkbox" class="switch" data-change="setting" data-key="shortcutsReady" ${webSettings().shortcutsReady ? 'checked' : ''}></label>`)}`,
  };
};

// ───────────────────────── Листы ─────────────────────────

function openSheet(title, html, onSave) {
  const root = $('#sheet-root');
  root.innerHTML = `<div class="sheet-backdrop"><div class="sheet" role="dialog" aria-label="${esc(title)}">
    <div class="bar"><button data-sheet="cancel">Отмена</button><b>${esc(title)}</b><button data-sheet="save"><b>Сохранить</b></button></div>${html}</div></div>`;
  const close = () => { root.innerHTML = ''; };
  root.querySelector('[data-sheet="cancel"]').onclick = close;
  root.querySelector('.sheet-backdrop').onclick = (e) => { if (e.target.classList.contains('sheet-backdrop')) close(); };
  root.querySelector('[data-sheet="save"]').onclick = () => { if (onSave(root) !== false) close(); };
  root.querySelectorAll('.weekdays button').forEach((b) => { b.onclick = () => b.classList.toggle('on'); });
}

const weekdayPicker = (selected = []) => `<div class="weekdays">${Fmt.weekdaysShortMondayFirst.map(([d, n]) => `<button type="button" data-day="${d}" class="${selected.includes(d) ? 'on' : ''}">${n}</button>`).join('')}</div>`;
const pickedDays = (root) => [...root.querySelectorAll('.weekdays button.on')].map((b) => Number(b.dataset.day)).sort((a, b) => a - b);
const dateInputValue = (due) => (due ? `${due.year}-${pad(due.month)}-${pad(due.day)}` : todayKey());

function dueEditor(id) {
  const t = C.task(DB(), id);
  if (!t) return;
  const r = t.recurrence;
  const mode = !r ? 'none' : r.frequency === 'weekly' ? 'weekly' : r.frequency;
  openSheet('Срок', `
    ${group('', `<label class="row plain"><span class="main">Срок</span><input type="checkbox" class="switch" id="has-due" ${t.due ? 'checked' : ''}></label>
      <label class="row plain"><span class="main">Дата</span><input type="date" class="inline" id="due-date" value="${dateInputValue(t.due)}"></label>
      <label class="row plain"><span class="main">Время</span><input type="time" class="inline" id="due-time" value="${t.due && t.due.hour != null ? `${pad(t.due.hour)}:${pad(t.due.minute ?? 0)}` : ''}"></label>
      <label class="row plain"><span class="main">Повтор</span><select class="inline" id="due-repeat">
        ${[['none', 'Нет'], ['daily', 'Каждый день'], ['weekly', 'По дням недели'], ['monthly', 'Каждый месяц'], ['yearly', 'Каждый год']].map(([k, n]) => `<option value="${k}" ${k === mode ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
      <div class="row plain">${weekdayPicker(r?.weekdays || [])}</div>`)}
    <div class="note-foot">Пустое время — срок на весь день. Дни недели — для повтора «По дням недели».</div>`, (root) => {
    const has = root.querySelector('#has-due').checked;
    const d = root.querySelector('#due-date').value;
    const tm = root.querySelector('#due-time').value;
    let due = null;
    if (has) {
      if (!d) { alert('Выбери дату'); return false; }
      const [y, m, day] = d.split('-').map(Number);
      const [h, mi] = tm ? tm.split(':').map(Number) : [null, null];
      due = C.makeDue(y, m, day, h, mi);
    }
    const rep = root.querySelector('#due-repeat').value;
    let recurrence = null;
    if (has && rep !== 'none') {
      if (rep === 'weekly') {
        const days = pickedDays(root);
        if (!days.length) { alert('Отметь дни недели для повтора'); return false; }
        recurrence = { frequency: 'weekly', interval: 1, weekdays: days };
      } else recurrence = { frequency: rep, interval: 1, weekdays: [] };
    }
    mutate(`Срок «${t.title}»`, (db) => {
      C.setDue(db, id, due, Date.now());
      C.updateTask(db, id, Date.now(), (x) => { x.recurrence = recurrence; });
    });
    return true;
  });
}

function alarmEditor() {
  const next = new Date(Date.now() + 3600 * 1000);
  openSheet('Новый будильник', `
    ${group('', `<label class="row plain"><span class="main">Время</span><input type="time" class="inline" id="al-time" value="${pad(next.getHours())}:00"></label>
      <div class="row plain"><input class="field" id="al-label" placeholder="Название"></div>`)}
    ${group('Повтор', `<div class="row plain">${weekdayPicker([])}</div>`)}
    <div class="note-foot">Без дней — однократно, в ближайшее наступление этого времени.</div>`, (root) => {
    const tm = root.querySelector('#al-time').value;
    if (!tm) { alert('Укажи время'); return false; }
    const [hour, minute] = tm.split(':').map(Number);
    const days = pickedDays(root);
    const label = TextNormalizer.cleanTitle(root.querySelector('#al-label').value || '');
    const now = new Date();
    let date = null;
    if (!days.length) {
      const d = new Date(now);
      d.setHours(hour, minute, 0, 0);
      if (d <= now) d.setDate(d.getDate() + 1);
      date = C.makeDue(d.getFullYear(), d.getMonth() + 1, d.getDate());
    }
    mutate(`Будильник ${Fmt.time(hour, minute)}`, (db) => {
      const id = crypto.randomUUID();
      db.alarms.push({
        id, label, hour, minute, date, repeatWeekdays: days, anchor: null, enabled: true, snoozeMinutes: 9,
        mechanism: 'notScheduled', systemID: null, lastError: null, createdAt: Date.now(), updatedAt: Date.now(),
      });
      C.record(db, ref('alarm', id), 'created', `Будильник ${Fmt.time(hour, minute)}`, Date.now());
    });
    return true;
  });
}

// ───────────────────────── Действия ─────────────────────────

const ACTIONS = {
  toggle(el) {
    const id = el.dataset.id;
    const t = C.task(DB(), id);
    if (!t) return;
    if (t.status === 'done') mutate(`Вернуть «${t.title}»`, (db) => C.setStatus(db, id, 'notStarted', Date.now()));
    else {
      mutate(`Выполнить «${t.title}»`, (db) => C.completeTask(db, id, Date.now()));
      const done = C.task(DB(), id);
      if (done?.webSentKey && done.status === 'done') toast('Отметь выполнение и в «Напоминаниях» — туда отметка не передаётся.');
    }
  },
  filter(el) { state.taskFilter = el.dataset.to; render(); },
  'archive-tab'(el) { state.archiveTab = el.dataset.to; render(); },
  'note-area'(el) { state.noteArea = el.dataset.id || null; render(); },
  'toggle-done'() { state.showDone = state.showDone === false; render(); },
  choose(el) { choose(Number(el.dataset.index)); },
  undo() { undo(); },
  'close-result'() { state.result = null; state.bridge = []; renderDock(); },
  bridge(el) {
    const item = state.bridge.find((b) => b.type === el.dataset.type && b.id === el.dataset.id) || { type: el.dataset.type, id: el.dataset.id };
    runBridge(item);
  },
  'due-editor'(el) { dueEditor(el.dataset.id); },
  'alarm-editor'() { alarmEditor(); },
  'remove-alert'(el) { mutate('Убрать напоминание', (db) => { db.reminders = db.reminders.filter((a) => a.id !== el.dataset.id); }); },
  'delete-task'(el) {
    const t = C.task(DB(), el.dataset.id);
    if (!t || !confirm(`Удалить «${t.title}»${C.subtasksOf(DB(), t.id).length ? ' вместе с подзадачами' : ''}?`)) return;
    mutate(`Удалить «${t.title}»`, (db) => C.deleteTask(db, t.id, Date.now()));
    history_back();
  },
  'delete-alarm'(el) {
    const a = C.alarm(DB(), el.dataset.id);
    if (!a || !confirm(`Удалить будильник ${Fmt.time(a.hour, a.minute)}?${a.webSentKey ? ' В «Часах» его нужно удалить вручную.' : ''}`)) return;
    mutate(`Удалить будильник ${Fmt.time(a.hour, a.minute)}`, (db) => C.deleteAlarm(db, a.id, Date.now()));
  },
  extract(el) {
    const cmd = createCommand('extractTasks', 'создай задачи из заметки');
    cmd.targetRef = ref('note', el.dataset.id);
    perform(cmd);
  },
  async 'share-note'(el) {
    const n = C.note(DB(), el.dataset.id);
    if (!n) return;
    const text = n.body.startsWith(n.title) ? n.body : `${n.title}\n\n${n.body}`;
    if (navigator.share) {
      try { await navigator.share({ title: n.title, text }); } catch { /* отменено */ }
    } else {
      await navigator.clipboard?.writeText(text);
      toast('Текст заметки скопирован');
    }
  },
  'archive-note'(el) {
    const n = C.note(DB(), el.dataset.id);
    mutate(n.isArchived ? 'Вернуть из архива' : `В архив «${n.title}»`, (db) => C.updateNote(db, n.id, Date.now(), (x) => { x.isArchived = !x.isArchived; x.isInbox = false; }));
  },
  'unbox-note'(el) { mutate('Разобрано', (db) => C.updateNote(db, el.dataset.id, Date.now(), (x) => { x.isInbox = false; })); },
  'delete-note'(el) {
    const n = C.note(DB(), el.dataset.id);
    if (!n || !confirm(`Удалить заметку «${n.title}»?`)) return;
    mutate(`Удалить заметку «${n.title}»`, (db) => C.deleteNote(db, n.id, Date.now()));
    history_back();
  },
  'inbox-area'(el) {
    const { id, area } = el.dataset;
    mutate('Разобрать заметку', (db) => C.updateNote(db, id, Date.now(), (x) => { if (!x.areaIDs.includes(area)) x.areaIDs.push(area); x.isInbox = false; }));
  },
  'inbox-task'(el) {
    const n = C.note(DB(), el.dataset.id);
    const area = el.dataset.area || null;
    mutate(`Задача из «${n.title}»`, (db) => {
      const now = Date.now();
      const id = crypto.randomUUID();
      db.tasks.push({
        id, title: n.title, details: n.body === n.title ? '' : n.body, kind: 'task', status: 'notStarted', projectID: null, parentID: null,
        areaID: area, tagIDs: [], due: null, recurrence: null, createdAt: now, updatedAt: now, completedAt: null, sync: null, syncDetached: false,
      });
      C.link(db, ref('task', id), ref('note', n.id), 'taskFromNote', now);
      C.updateNote(db, n.id, now, (x) => { x.isInbox = false; x.isArchived = true; });
      C.record(db, ref('task', id), 'created', `Задача «${n.title}» из входящих`, now);
    });
  },
  'complete-project'(el) {
    const cmd = createCommand('completeProject', 'заверши цель');
    cmd.targetRef = ref('project', el.dataset.id);
    perform(cmd);
  },
  'project-status'(el) {
    const p = C.project(DB(), el.dataset.id);
    const status = el.dataset.status;
    mutate(`Цель «${p.title}»: ${C.projectStatusTitle(status)}`, (db) => {
      C.updateProject(db, p.id, Date.now(), (x) => { x.status = status; x.completedAt = status === 'completed' ? Date.now() : null; });
      C.record(db, ref('project', p.id), 'statusChanged', `Цель «${p.title}»: ${C.projectStatusTitle(status)}`, Date.now());
    });
  },
  'delete-project'(el) {
    const p = C.project(DB(), el.dataset.id);
    if (!p || !confirm(`Удалить цель «${p.title}» и все её этапы (${C.tasksIn(DB(), p.id).length})?`)) return;
    mutate(`Удалить цель «${p.title}»`, (db) => C.deleteProject(db, p.id, Date.now()));
    history_back();
  },
  'new-area'() {
    const name = TextNormalizer.cleanTitle(prompt('Название нового направления') || '');
    if (!name) return;
    if (DB().areas.some((a) => TextNormalizer.normalize(a.name) === TextNormalizer.normalize(name))) { toast('Такое направление уже есть'); return; }
    mutate(`Направление «${name}»`, (db) => {
      const id = crypto.randomUUID();
      db.areas.push({ id, name, symbol: 'circle.grid.2x2', keywords: Stemmer.significantStems(name), order: Math.max(0, ...db.areas.map((a) => a.order)) + 1, isFallback: false });
      C.record(db, ref('area', id), 'created', `Новое направление «${name}»`, Date.now());
    });
  },
  'edit-area'(el) {
    const a = C.area(DB(), el.dataset.id);
    const name = prompt('Название направления', a.name);
    if (name === null) return;
    const kw = prompt('Ключевые слова через запятую', (a.keywords || []).join(', '));
    if (kw === null) return;
    mutate(`Изменить направление «${a.name}»`, (db) => {
      const x = db.areas.find((y) => y.id === a.id);
      if (!x) return;
      const clean = TextNormalizer.cleanTitle(name);
      if (clean) x.name = clean;
      x.keywords = kw.split(',').map((w) => Stemmer.stem(w.trim())).filter(Boolean);
      C.record(db, ref('area', a.id), 'updated', `Направление «${x.name}» изменено`, Date.now());
    });
  },
  'delete-area'(el) {
    const a = C.area(DB(), el.dataset.id);
    const fb = C.fallbackArea(DB());
    if (!a || !confirm(`Удалить «${a.name}»? Задачи и заметки останутся и перейдут в «${fb?.name || 'Другое'}».`)) return;
    mutate(`Удалить направление «${a.name}»`, (db) => {
      for (const t of db.tasks) if (t.areaID === a.id) t.areaID = fb?.id || null;
      for (const p of db.projects) if (p.areaID === a.id) p.areaID = fb?.id || null;
      for (const n of db.notes) {
        if (n.areaIDs.includes(a.id)) {
          n.areaIDs = n.areaIDs.filter((x) => x !== a.id);
          if (!n.areaIDs.length && fb) n.areaIDs = [fb.id];
        }
      }
      db.areas = db.areas.filter((x) => x.id !== a.id);
      C.record(db, ref('area', a.id), 'deleted', `Удалено направление «${a.name}»`, Date.now());
    });
    history_back();
  },
  async export() {
    const json = JSON.stringify(DB(), null, 1);
    const name = `LifeOS-${todayKey()}.json`;
    const file = new File([json], name, { type: 'application/json' });
    if (navigator.canShare?.({ files: [file] })) {
      try { await navigator.share({ files: [file], title: name }); toast('Копия передана'); } catch { /* отменено */ }
      return;
    }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(file);
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    toast(`Сохранено: ${name}`);
  },
};

function history_back() {
  if (history.length > 1) history.back();
  else location.hash = '#/';
}

const CHANGES = {
  'task-title'(el) {
    const t = C.task(DB(), el.dataset.id);
    const title = TextNormalizer.cleanTitle(el.value);
    if (!t || !title || title === t.title) { if (t) el.value = t.title; return; }
    mutate(`Переименовать «${t.title}»`, (db) => {
      C.updateTask(db, t.id, Date.now(), (x) => { x.title = title; });
      C.record(db, ref('task', t.id), 'updated', `«${t.title}» → «${title}»`, Date.now());
    });
  },
  'task-status'(el) {
    const t = C.task(DB(), el.dataset.id);
    mutate(`Статус «${t.title}»`, (db) => C.setStatus(db, t.id, el.value, Date.now()));
  },
  'task-details'(el) {
    const t = C.task(DB(), el.dataset.id);
    if (!t || el.value === (t.details || '')) return;
    mutate(`Описание «${t.title}»`, (db) => C.updateTask(db, t.id, Date.now(), (x) => { x.details = el.value; }));
  },
  'task-project'(el) {
    const t = C.task(DB(), el.dataset.id);
    const pid = el.value || null;
    mutate(`Цель для «${t.title}»`, (db) => {
      C.updateTask(db, t.id, Date.now(), (x) => { x.projectID = pid; const area = C.project(db, pid)?.areaID; if (area) x.areaID = area; });
      for (const s of C.subtasksOf(db, t.id)) C.updateTask(db, s.id, Date.now(), (x) => { x.projectID = pid; });
      C.record(db, ref('task', t.id), 'linked', `«${t.title}» → ${C.project(db, pid)?.title || 'без цели'}`, Date.now());
    });
  },
  'task-area'(el) {
    const t = C.task(DB(), el.dataset.id);
    mutate(`Направление «${t.title}»`, (db) => C.updateTask(db, t.id, Date.now(), (x) => { x.areaID = el.value || null; }));
  },
  'add-alert'(el) {
    if (el.value === '') return;
    const offset = Number(el.value);
    const id = el.dataset.id;
    if (C.alertsFor(DB(), id).some((a) => a.offsetMinutes === offset)) { render(); return; }
    mutate('Добавить напоминание', (db) => { db.reminders.push({ id: crypto.randomUUID(), taskID: id, offsetMinutes: offset, createdAt: Date.now() }); });
  },
  'add-alarm'(el) {
    if (el.value === '') return;
    const offset = Number(el.value);
    const id = el.dataset.id;
    const probe = JSON.parse(JSON.stringify(DB()));
    const res = C.addAnchoredAlarm(probe, id, offset, new Date());
    if (!res.ok) { toast(res.message); render(); return; }
    mutate('Будильник до задачи', (db) => C.addAnchoredAlarm(db, id, offset, new Date()));
  },
  'alarm-enabled'(el) {
    const a = C.alarm(DB(), el.dataset.id);
    const on = el.checked;
    mutate(on ? 'Включить будильник' : 'Выключить будильник', (db) => {
      C.updateAlarm(db, a.id, Date.now(), (x) => { x.enabled = on; });
      C.record(db, ref('alarm', a.id), 'updated', `Будильник ${Fmt.time(a.hour, a.minute)} ${on ? 'включён' : 'выключен'}`, Date.now());
    });
    if (!on && a.webSentKey) toast('В «Часах» этот будильник выключи вручную.');
  },
  'note-title'(el) {
    const n = C.note(DB(), el.dataset.id);
    const title = TextNormalizer.cleanTitle(el.value);
    if (!n || !title || title === n.title) return;
    mutate(`Изменить заметку «${n.title}»`, (db) => C.updateNote(db, n.id, Date.now(), (x) => { x.title = title; }));
  },
  'note-body'(el) {
    const n = C.note(DB(), el.dataset.id);
    if (!n || el.value === n.body) return;
    mutate(`Изменить заметку «${n.title}»`, (db) => {
      C.updateNote(db, n.id, Date.now(), (x) => { x.body = el.value; });
      C.record(db, ref('note', n.id), 'updated', `Изменена заметка «${n.title}»`, Date.now());
    });
  },
  'note-area-toggle'(el) {
    const { id, area } = el.dataset;
    mutate('Направление заметки', (db) => C.updateNote(db, id, Date.now(), (x) => {
      x.areaIDs = el.checked ? [...new Set([...x.areaIDs, area])] : x.areaIDs.filter((a) => a !== area);
    }));
  },
  'note-link-project'(el) {
    if (!el.value) return;
    const p = C.project(DB(), el.value);
    mutate(`Связать заметку с «${p.title}»`, (db) => { C.link(db, ref('note', el.dataset.id), ref('project', p.id), 'noteProject', Date.now()); });
  },
  'project-title'(el) {
    const p = C.project(DB(), el.dataset.id);
    const title = TextNormalizer.cleanTitle(el.value);
    if (!p || !title || title === p.title) return;
    mutate('Переименовать цель', (db) => {
      C.updateProject(db, p.id, Date.now(), (x) => { x.title = title; });
      C.record(db, ref('project', p.id), 'updated', `«${p.title}» → «${title}»`, Date.now());
    });
  },
  'project-area'(el) {
    mutate('Направление цели', (db) => C.updateProject(db, el.dataset.id, Date.now(), (x) => { x.areaID = el.value || null; }));
  },
  setting(el) {
    const key = el.dataset.key;
    const on = el.checked;
    S().applyExternal((db) => { db.settings = { ...db.settings, [key]: on }; });
    persist(true);
    if (key === 'shortcutsReady' && on) toast('Готово: после команд появятся кнопки «В „Напоминания“» и «Будильник в „Часах“».');
    render();
  },
  async import(el) {
    const file = el.files?.[0];
    if (!file) return;
    try {
      const parsed = JSON.parse(await file.text());
      if (!isValidDB(parsed)) throw new Error('это не резервная копия Life OS');
      const db = normalizeDB(parsed);
      if (!confirm(`Заменить текущие данные копией «${file.name}» (${db.tasks.length} задач, ${db.notes.length} заметок)? Можно будет отменить командой «отмени».`)) return;
      S().replaceDatabase(db, 'Восстановление из копии');
      const err = persist();
      state.result = { kind: err ? 'error' : 'success', message: err ? `Не сохранено: ${err}` : `Данные восстановлены из «${file.name}».`, items: [], options: [], effects: [] };
      render();
    } catch (e) {
      toast(`Не удалось восстановить: ${e.message}`);
    } finally {
      el.value = '';
    }
  },
};

const ENTERS = {
  'add-subtask'(el) {
    const parent = C.task(DB(), el.dataset.id);
    const title = TextNormalizer.cleanTitle(el.value);
    if (!parent || !title) return;
    mutate(`Подзадача «${title}»`, (db) => {
      const now = Date.now();
      const id = crypto.randomUUID();
      db.tasks.push({
        id, title, details: '', kind: 'task', status: 'notStarted', projectID: parent.projectID || null, parentID: parent.id,
        areaID: parent.areaID || null, tagIDs: [], due: null, recurrence: null, createdAt: now, updatedAt: now, completedAt: null, sync: null, syncDetached: false,
      });
      C.record(db, ref('task', id), 'created', `Подзадача «${title}» в «${parent.title}»`, now);
    });
    setTimeout(() => $(`[data-enter="add-subtask"]`)?.focus(), 50);
  },
  'add-stage'(el) {
    const title = TextNormalizer.cleanTitle(el.value);
    if (!title) return;
    const cmd = createCommand('addSubtasks', `добавь этап ${title}`);
    cmd.items = [title];
    cmd.projectRef = el.dataset.id;
    perform(cmd);
    setTimeout(() => $(`[data-enter="add-stage"]`)?.focus(), 50);
  },
};

document.addEventListener('click', (e) => {
  const el = e.target.closest('[data-act]');
  if (!el) return;
  const fn = ACTIONS[el.dataset.act];
  if (fn) { e.preventDefault(); fn(el, e); }
});
document.addEventListener('change', (e) => {
  const el = e.target.closest('[data-change]');
  if (el && CHANGES[el.dataset.change]) CHANGES[el.dataset.change](el, e);
});
document.addEventListener('keydown', (e) => {
  const el = e.target.closest?.('[data-enter]');
  if (el && e.key === 'Enter') { e.preventDefault(); ENTERS[el.dataset.enter]?.(el); }
});
document.addEventListener('input', (e) => {
  if (e.target.id === 'search') {
    state.query = e.target.value;
    const results = state.query.trim().length < 2 ? [] : searchIndex(state.query, DB());
    setContext('search', null, results);
    $('#search-results').innerHTML = searchResults(state.query, results);
  }
});

// ───────────────────────── Отрисовка ─────────────────────────

function parseRoute() {
  const h = location.hash.replace(/^#\/?/, '');
  const [name, id] = h.split('/');
  return { name: name || 'home', id };
}

function render() {
  const r = parseRoute();
  state.route = r;
  const view = (VIEWS[r.name] || VIEWS.home)(r.id);
  const isHome = r.name === 'home' || !VIEWS[r.name];
  $('#topbar').innerHTML = isHome
    ? `<span class="title large">${esc(view.title)}</span>${view.right || ''}`
    : `<button class="back" data-act="back" aria-label="Назад">‹ Назад</button><span class="title">${esc(view.title)}</span>${view.right || '<span class="spacer"></span>'}`;
  $('#view').innerHTML = view.html;
  view.after?.();
  renderDock();
}
ACTIONS.back = () => history_back();

function renderDock() {
  $('#banner').innerHTML = state.banner ? `<div class="toast" data-act="close-banner">${esc(state.banner)}</div>` : '';
  const r = state.result;
  if (!r) { $('#result').innerHTML = ''; updatePlaceholder(); return; }
  const icon = { success: '✅', info: 'ℹ️', clarification: '❓', error: '⚠️' }[r.kind] || 'ℹ️';
  const items = (r.items || []).filter((x) => C.exists(DB(), x)).slice(0, 30);
  const bridge = state.bridge || [];
  $('#result').innerHTML = `<div class="card ${r.kind}">
    <div class="head"><span class="kind">${icon}</span><div class="msg">${esc(r.message)}</div><button class="close" data-act="close-result" aria-label="Скрыть">✕</button></div>
    ${items.length ? `<div class="items">${items.map(entityRow).join('')}</div>` : ''}
    ${r.options?.length ? `<div class="options">${r.options.map((o, i) => `<button class="${o.command ? '' : 'neutral'}" data-act="choose" data-index="${i}"><b>${i + 1}</b>${esc(o.label)}</button>`).join('')}</div>` : ''}
    ${bridge.length || (r.kind === 'success' && S().canUndo) ? `<div class="actions">
      ${bridge.map((b) => `<button class="btn primary" data-act="bridge" data-type="${b.type}" data-id="${b.id}">${b.type === 'alarm' ? '⏰' : '📲'} ${esc(b.label)}</button>`).join('')}
      ${r.kind === 'success' && S().canUndo ? '<button class="btn" data-act="undo">↩︎ Отменить</button>' : ''}</div>` : ''}
    ${bridge.length && !webSettings().shortcutsReady ? '<div class="msg" style="font-size:13px;color:var(--muted);margin-top:6px">Чтобы запись появилась в Apple «Напоминаниях»/«Часах», один раз настрой «Команды».</div>' : ''}
  </div>`;
  updatePlaceholder();
}
ACTIONS['close-banner'] = () => { state.banner = null; renderDock(); };

function updatePlaceholder() {
  input.placeholder = state.result?.kind === 'clarification' ? 'Ответ…' : 'Задача, заметка, напоминание, будильник…';
}

// ───────────────────────── Поле ввода ─────────────────────────

const input = $('#input');
const sendBtn = $('#send');
const autosize = () => { input.style.height = 'auto'; input.style.height = `${Math.min(input.scrollHeight, 140)}px`; sendBtn.disabled = !input.value.trim(); };
input.addEventListener('input', autosize);
input.addEventListener('keydown', (e) => {
  // Enter — отправить; Shift+Enter — новая строка (для заметок можно вставлять многострочный текст).
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    $('#command').requestSubmit();
  }
});
$('#command').addEventListener('submit', (e) => {
  e.preventDefault();
  const text = input.value;
  input.value = '';
  autosize();
  submit(text);
});

// Высота нижней панели — чтобы контент не прятался под ней.
// Клавиатура iPhone: Safari не сжимает страницу, поэтому поднимаем панель ввода над клавиатурой сами.
if (window.visualViewport) {
  const vv = window.visualViewport;
  const place = () => {
    const kb = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
    const root = document.documentElement.style;
    root.setProperty('--kb', `${kb}px`);
    root.setProperty('--dock-safe', kb > 40 ? '0px' : 'env(safe-area-inset-bottom)');
  };
  vv.addEventListener('resize', place);
  vv.addEventListener('scroll', place);
  place();
}

new ResizeObserver(() => {
  document.documentElement.style.setProperty('--dock-h', `${$('#dock').offsetHeight}px`);
}).observe($('#dock'));

window.addEventListener('hashchange', () => {
  state.searchBlurred = false;
  // Карточка результата не должна закрывать новый экран; открытый уточняющий вопрос остаётся.
  if (state.result && state.result.kind !== 'clarification') { state.result = null; state.bridge = []; }
  render();
  window.scrollTo(0, 0);
});

// Раз в минуту обновляем экран (просрочка, «сегодня») и снимаем прошедшие будильники.
setInterval(() => {
  const active = document.activeElement;
  if (active && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA' || active.tagName === 'SELECT')) return;
  if ($('#sheet-root').innerHTML) return;
  S().applyExternal((db) => C.expirePastAlarms(db, new Date()));
  persist();
  render();
}, 60 * 1000);

document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') {
    S().applyExternal((db) => C.expirePastAlarms(db, new Date()));
    persist();
    render();
  }
});

// Быстрый ввод по ссылке: #/?q=текст (например, из «Команд» или закладки).
(function handleQuery() {
  const m = location.hash.match(/[?&]q=([^&]+)/);
  if (m) {
    const text = decodeURIComponent(m[1].replace(/\+/g, ' '));
    history.replaceState(null, '', '#/');
    submit(text);
  }
}());

if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('sw.js').catch(() => {});
}

S().applyExternal((db) => C.expirePastAlarms(db, new Date()));
persist();
render();
