// Порт Model/LifeDatabase.swift: база данных, запросы и изменения с записью истории.
// Все функции принимают базу первым аргументом; изменяющие функции меняют её на месте.

import { ms, toDate } from './util.js';
import { startOfDay } from './calendar.js';
import { TextNormalizer } from './text.js';
import {
  DefaultAreas, ref, refEquals, isOpenStatus, makeHistoryEntry, makeRelation, makeTag, makeSettings,
  dueFromDate, dueHasTime, dueToDate, dueStartOfDay, isSameDay, alarmIsRepeating, alarmNextFireDate,
} from './model.js';

export const currentSchemaVersion = 1;
/** Максимум записей истории (старые удаляются). */
export const historyLimit = 3000;

export function createDatabase(areas = DefaultAreas.make()) {
  return {
    schemaVersion: currentSchemaVersion,
    areas,
    projects: [],
    tasks: [],
    reminders: [],
    alarms: [],
    notes: [],
    tags: [],
    relations: [],
    history: [],
    settings: makeSettings(),
  };
}

// MARK: - Поиск по ID

function byID(list, id) {
  if (id === null || id === undefined) return null;
  return list.find((x) => x.id === id) ?? null;
}

export const task = (db, id) => byID(db.tasks, id);
export const project = (db, id) => byID(db.projects, id);
export const note = (db, id) => byID(db.notes, id);
export const alarm = (db, id) => byID(db.alarms, id);
export const area = (db, id) => byID(db.areas, id);
export const tag = (db, id) => byID(db.tags, id);

export function titleOf(db, r) {
  switch (r.kind) {
    case 'task': return task(db, r.id)?.title ?? '—';
    case 'project': return project(db, r.id)?.title ?? '—';
    case 'note': return note(db, r.id)?.title ?? '—';
    case 'alarm': return alarm(db, r.id)?.label ?? '—';
    case 'area': return area(db, r.id)?.name ?? '—';
    case 'tag': return tag(db, r.id)?.name ?? '—';
    case 'reminder': {
      const alert = db.reminders.find((a) => a.id === r.id);
      if (!alert) return '—';
      return task(db, alert.taskID)?.title ?? '—';
    }
    default: return '—';
  }
}

export function exists(db, r) {
  switch (r.kind) {
    case 'task': return task(db, r.id) !== null;
    case 'project': return project(db, r.id) !== null;
    case 'note': return note(db, r.id) !== null;
    case 'alarm': return alarm(db, r.id) !== null;
    case 'area': return area(db, r.id) !== null;
    case 'tag': return tag(db, r.id) !== null;
    case 'reminder': return db.reminders.some((a) => a.id === r.id);
    default: return false;
  }
}

export function fallbackArea(db) {
  return db.areas.find((a) => a.isFallback) ?? db.areas[db.areas.length - 1] ?? null;
}

// MARK: - Запросы

function lexLess(x, y) {
  for (let i = 0; i < Math.min(x.length, y.length); i++) {
    if (x[i] < y[i]) return true;
    if (x[i] > y[i]) return false;
  }
  return x.length < y.length;
}

function taskLess(a, b) {
  const x = a.due;
  const y = b.due;
  if (x && y) {
    const lx = [x.year, x.month, x.day, x.hour ?? 99, x.minute ?? 0];
    const ly = [y.year, y.month, y.day, y.hour ?? 99, y.minute ?? 0];
    if (lx.some((v, i) => v !== ly[i])) return lexLess(lx, ly);
    return a.createdAt < b.createdAt;
  }
  if (x && !y) return true;
  if (!x && y) return false;
  return a.createdAt < b.createdAt;
}

/** Порядок задач (компаратор для `Array.prototype.sort`). */
export function taskOrder(a, b) {
  if (taskLess(a, b)) return -1;
  if (taskLess(b, a)) return 1;
  return 0;
}

export const openTasks = (db) => db.tasks.filter((t) => isOpenStatus(t.status));
export const activeProjects = (db) => db.projects.filter((p) => p.status === 'active');

export function tasksIn(db, projectID) {
  return db.tasks.filter((t) => t.projectID === projectID).sort(taskOrder);
}

export function subtasksOf(db, taskID) {
  return db.tasks.filter((t) => t.parentID === taskID).sort(taskOrder);
}

export function alertsFor(db, taskID) {
  return db.reminders.filter((a) => a.taskID === taskID).sort((a, b) => b.offsetMinutes - a.offsetMinutes);
}

export function alarmsAnchoredTo(db, taskID) {
  return db.alarms.filter((a) => a.anchor?.taskID === taskID);
}

/** Будильники, связанные с задачей (якорные и явно привязанные). */
export function alarmsLinkedTo(db, taskID) {
  const target = ref('task', taskID);
  const extra = new Set(db.relations.filter((r) => r.kind === 'alarmTask' && refEquals(r.to, target)).map((r) => r.from.id));
  return db.alarms.filter((a) => a.anchor?.taskID === taskID || extra.has(a.id));
}

export function relationsOf(db, r) {
  return db.relations.filter((x) => refEquals(x.from, r) || refEquals(x.to, r));
}

export function related(db, r, kind) {
  const out = [];
  for (const x of relationsOf(db, r)) {
    const other = refEquals(x.from, r) ? x.to : x.from;
    if (other.kind === kind) out.push(other);
  }
  return out;
}

export function notesForProject(db, projectID) {
  const ids = new Set(related(db, ref('project', projectID), 'note').map((x) => x.id));
  return db.notes.filter((n) => ids.has(n.id)).sort((a, b) => b.updatedAt - a.updatedAt);
}

export function notesForTask(db, taskID) {
  const ids = new Set(related(db, ref('task', taskID), 'note').map((x) => x.id));
  return db.notes.filter((n) => ids.has(n.id));
}

export function projectsForNote(db, noteID) {
  const ids = new Set(related(db, ref('note', noteID), 'project').map((x) => x.id));
  return db.projects.filter((p) => ids.has(p.id));
}

/** Прогресс цели: отменённые этапы не учитываются. */
export function progressOf(db, projectID) {
  const relevant = db.tasks.filter((t) => t.projectID === projectID && t.status !== 'cancelled');
  const done = relevant.filter((t) => t.status === 'done').length;
  const total = relevant.length;
  const fraction = total === 0 ? 0 : done / total;
  return { done, total, fraction, percent: Math.round(fraction * 100) };
}

export function tasksDueOn(db, day) {
  return db.tasks.filter((t) => (t.due ? isSameDay(t.due, day) : false)).sort(taskOrder);
}

export function overdueTasks(db, now) {
  now = toDate(now);
  const today = startOfDay(now);
  return openTasks(db).filter((t) => {
    const due = t.due;
    if (!due) return false;
    return dueHasTime(due)
      ? dueToDate(due) < now && dueStartOfDay(due) < today
      : dueStartOfDay(due) < today;
  }).sort(taskOrder);
}

/** Задачи на сегодня (включая выполненные сегодня) + просроченные открытые. */
export function todayTasks(db, now) {
  now = toDate(now);
  const today = dueFromDate(now, false);
  const todays = tasksDueOn(db, today).filter((t) => t.status !== 'cancelled');
  const overdue = overdueTasks(db, now);
  return [...overdue, ...todays];
}

/** Задачи с датой/временем — раздел «Напоминания». */
export function scheduledTasks(db) {
  return db.tasks.filter((t) => isOpenStatus(t.status) && (t.due !== null && t.due !== undefined || t.kind === 'reminder')).sort(taskOrder);
}

// MARK: - Изменения с записью истории

export function record(db, r, action, summary, now) {
  db.history.push(makeHistoryEntry({ date: ms(now), ref: r, action, summary }));
  if (db.history.length > historyLimit) {
    db.history.splice(0, db.history.length - historyLimit);
  }
}

function update(list, id, now, fn) {
  const item = list.find((x) => x.id === id);
  if (!item) return;
  fn(item);
  item.updatedAt = ms(now);
}

export const updateTask = (db, id, now, fn) => update(db.tasks, id, now, fn);
export const updateProject = (db, id, now, fn) => update(db.projects, id, now, fn);
export const updateNote = (db, id, now, fn) => update(db.notes, id, now, fn);
export const updateAlarm = (db, id, now, fn) => update(db.alarms, id, now, fn);

/** Добавляет связь, если такой ещё нет. Возвращает `true`, если связь добавлена. */
export function link(db, from, to, kind, now) {
  if (db.relations.some((r) => r.kind === kind
    && ((refEquals(r.from, from) && refEquals(r.to, to)) || (refEquals(r.from, to) && refEquals(r.to, from))))) {
    return false;
  }
  db.relations.push(makeRelation({ from, to, kind, createdAt: ms(now) }));
  return true;
}

export function removeRelations(db, r) {
  db.relations = db.relations.filter((x) => !(refEquals(x.from, r) || refEquals(x.to, r)));
}

/** Тег по имени (создаётся при необходимости). */
export function tagID(db, name) {
  const key = TextNormalizer.normalize(name);
  const existing = db.tags.find((t) => TextNormalizer.normalize(t.name) === key);
  if (existing) return existing.id;
  const t = makeTag({ name });
  db.tags.push(t);
  return t.id;
}

/** Удаляет задачу вместе с подзадачами, сигналами и связями. Возвращает удалённые задачи. */
export function deleteTask(db, id, now) {
  const removed = [];
  const queue = [id];
  while (queue.length > 0) {
    const current = queue.pop();
    const t = task(db, current);
    if (!t) continue;
    removed.push(t);
    queue.push(...db.tasks.filter((x) => x.parentID === current).map((x) => x.id));
  }
  const ids = new Set(removed.map((t) => t.id));
  db.tasks = db.tasks.filter((t) => !ids.has(t.id));
  db.reminders = db.reminders.filter((a) => !ids.has(a.taskID));
  for (const a of db.alarms) {
    if (a.anchor && ids.has(a.anchor.taskID)) a.anchor = null;
  }
  for (const tid of ids) removeRelations(db, ref('task', tid));
  for (const t of removed) record(db, ref('task', t.id), 'deleted', `Удалена задача «${t.title}»`, now);
  return removed;
}

/** Однократные будильники, время которых прошло, выключаются. */
export function expirePastAlarms(db, now) {
  now = toDate(now);
  for (const a of db.alarms) {
    if (a.enabled && !alarmIsRepeating(a)) {
      if (alarmNextFireDate(a, now) === null) {
        a.enabled = false;
        a.updatedAt = ms(now);
      }
    }
  }
}
