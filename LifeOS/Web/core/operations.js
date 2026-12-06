// Порт Engine/DomainOperations.swift: общие изменения, поддерживающие целостность связей.

import { ms, toDate } from './util.js';
import { addMinutes, components } from './calendar.js';
import {
  ref, isOpenStatus, statusTitle, makeAlert, makeAlarm, makeDue, dueHasTime, dueToDate, dueEquals,
  alarmIsRepeating, alarmNextFireDate, recurrenceNextDue,
} from './model.js';
import {
  task, project, note, alarm as alarmByID, record, updateTask, updateAlarm, alarmsAnchoredTo, alarmsLinkedTo,
  deleteTask, removeRelations,
} from './db.js';
import { Fmt } from './format.js';

/**
 * Устанавливает срок задачи и пересчитывает связанные напоминания и будильники.
 * Возвращает описания пересчитанных будильников.
 */
export function setDue(db, taskID, due, now, recordHistory = true) {
  now = toDate(now);
  const old = task(db, taskID);
  if (!old) return [];
  const oldTitle = old.title;
  const oldDue = old.due;
  updateTask(db, taskID, now, (t) => { t.due = due ?? null; });
  if (due && dueHasTime(due)) {
    if (!db.reminders.some((a) => a.taskID === taskID && a.offsetMinutes === 0)) {
      db.reminders.push(makeAlert({ taskID, offsetMinutes: 0, createdAt: now }));
    }
  } else {
    // Без времени сигналы «за N минут» не имеют смысла.
    db.reminders = db.reminders.filter((a) => a.taskID !== taskID);
  }
  if (recordHistory && !dueEquals(oldDue, due)) {
    const text = due ? Fmt.due(due, now) : 'без срока';
    record(db, ref('task', taskID), 'rescheduled', `Срок «${oldTitle}» → ${text}`, now);
  }
  return recalculateAlarms(db, taskID, now);
}

/** Пересчитывает будильники, привязанные к задаче «за N минут до». */
export function recalculateAlarms(db, taskID, now) {
  now = toDate(now);
  const t = task(db, taskID);
  if (!t) return [];
  const notes = [];
  for (const a of alarmsAnchoredTo(db, taskID)) {
    const anchor = a.anchor;
    if (!anchor) continue;
    const due = t.due;
    if (!due || !dueHasTime(due)) {
      updateAlarm(db, a.id, now, (x) => { x.enabled = false; });
      notes.push('Будильник отключён: у задачи больше нет времени.');
      continue;
    }
    const fire = addMinutes(dueToDate(due), -anchor.offsetMinutes);
    const c = components(fire);
    const isOpen = isOpenStatus(t.status);
    const title = t.title;
    updateAlarm(db, a.id, now, (x) => {
      x.hour = c.hour;
      x.minute = c.minute;
      x.date = makeDue(c.year, c.month, c.day);
      x.repeatWeekdays = [];
      x.enabled = isOpen && fire > now;
      x.label = title;
    });
    if (fire > now) {
      notes.push(`Будильник — ${Fmt.time(c.hour, c.minute)}.`);
    } else {
      notes.push(`Будильник не поставлен: время ${Fmt.time(c.hour, c.minute)} уже прошло.`);
    }
  }
  return notes;
}

/**
 * Отмечает задачу выполненной. Будущие связанные будильники отключаются (если не просили оставить).
 * Повторяющаяся задача переносится на следующее повторение.
 */
export function completeTask(db, taskID, now, keepAlarms = false) {
  now = toDate(now);
  const t = task(db, taskID);
  if (!t) return [];
  const title = t.title;
  let notes = [];
  const rule = t.recurrence;
  const due = t.due;
  const next = rule && due ? recurrenceNextDue(rule, due) : null;
  if (rule && due && next) {
    record(db, ref('task', taskID), 'completed', `Выполнено повторение «${title}» (${Fmt.shortDate(due, now)})`, now);
    notes = notes.concat(setDue(db, taskID, next, now, false));
    updateTask(db, taskID, now, (x) => { x.status = 'notStarted'; });
    notes.unshift(`Следующий раз — ${Fmt.due(next, now)}.`);
    return notes;
  }
  updateTask(db, taskID, now, (x) => {
    x.status = 'done';
    x.completedAt = ms(now);
  });
  record(db, ref('task', taskID), 'completed', `Выполнена задача «${title}»`, now);
  if (!keepAlarms) {
    let cancelled = 0;
    for (const a of alarmsLinkedTo(db, taskID)) {
      if (!(a.enabled && !alarmIsRepeating(a))) continue;
      const fire = alarmNextFireDate(a, now);
      if (fire && fire > now) {
        updateAlarm(db, a.id, now, (x) => { x.enabled = false; });
        cancelled += 1;
      }
    }
    if (cancelled > 0) notes.push('Связанный будильник отменён.');
  }
  return notes;
}

export function setStatus(db, taskID, status, now) {
  now = toDate(now);
  const t = task(db, taskID);
  if (!t || t.status === status) return;
  const oldStatus = t.status;
  const title = t.title;
  if (status === 'done') {
    completeTask(db, taskID, now);
    return;
  }
  updateTask(db, taskID, now, (x) => {
    x.status = status;
    if (status !== 'done') x.completedAt = null;
  });
  if (status === 'cancelled') {
    for (const a of alarmsLinkedTo(db, taskID)) {
      if (a.enabled && !alarmIsRepeating(a)) updateAlarm(db, a.id, now, (x) => { x.enabled = false; });
    }
  }
  if ((oldStatus === 'done' || oldStatus === 'cancelled') && isOpenStatus(status)) {
    recalculateAlarms(db, taskID, now);
    record(db, ref('task', taskID), 'reopened', `Задача «${title}» снова открыта`, now);
  } else {
    record(db, ref('task', taskID), 'statusChanged', `«${title}»: ${statusTitle(status)}`, now);
  }
}

/** Удаляет проект вместе с его задачами. Возвращает число удалённых задач. */
export function deleteProject(db, projectID, now) {
  now = toDate(now);
  const p = project(db, projectID);
  if (!p) return 0;
  const taskIDs = db.tasks.filter((t) => t.projectID === projectID).map((t) => t.id);
  let count = 0;
  for (const id of taskIDs) {
    if (task(db, id)) count += deleteTask(db, id, now).length;
  }
  db.projects = db.projects.filter((x) => x.id !== projectID);
  removeRelations(db, ref('project', projectID));
  record(db, ref('project', projectID), 'deleted', `Удалена цель «${p.title}»`, now);
  return count;
}

export function deleteNote(db, noteID, now) {
  now = toDate(now);
  const n = note(db, noteID);
  if (!n) return;
  db.notes = db.notes.filter((x) => x.id !== noteID);
  removeRelations(db, ref('note', noteID));
  record(db, ref('note', noteID), 'deleted', `Удалена заметка «${n.title}»`, now);
}

export function deleteAlarm(db, alarmID, now) {
  now = toDate(now);
  const a = alarmByID(db, alarmID);
  if (!a) return;
  db.alarms = db.alarms.filter((x) => x.id !== alarmID);
  removeRelations(db, ref('alarm', alarmID));
  record(db, ref('alarm', alarmID), 'deleted', `Удалён будильник ${Fmt.time(a.hour, a.minute)}`, now);
}

/** Сообщение об ошибке `addAnchoredAlarm`. */
export function anchoredAlarmErrorMessage(e) {
  switch (e.error) {
    case 'noTask': return 'Не нашёл задачу для будильника.';
    case 'noTime': return `У задачи «${e.title}» нет времени — не от чего отсчитывать будильник. Укажи время задачи или время будильника.`;
    case 'inPast': return `Будильник на ${e.time} уже в прошлом — не поставлен.`;
    case 'duplicate': return `Такой будильник уже есть — ${Fmt.time(e.alarm.hour, e.alarm.minute)}.`;
    default: return '';
  }
}

function failure(e) {
  return { ok: false, ...e, message: anchoredAlarmErrorMessage(e) };
}

/**
 * Создаёт будильник «за N минут до задачи».
 * Возвращает `{ok: true, alarm}` или `{ok: false, error: 'noTask'|'noTime'|'inPast'|'duplicate', message, …}`.
 */
export function addAnchoredAlarm(db, taskID, offset, now) {
  now = toDate(now);
  const t = task(db, taskID);
  if (!t) return failure({ error: 'noTask' });
  const due = t.due;
  if (!due || !dueHasTime(due)) return failure({ error: 'noTime', title: t.title });
  const fire = addMinutes(dueToDate(due), -offset);
  if (!(fire > now)) return failure({ error: 'inPast', time: Fmt.time(fire) });
  const existing = alarmsAnchoredTo(db, taskID).find((a) => a.anchor?.offsetMinutes === offset);
  if (existing) return failure({ error: 'duplicate', alarm: existing });
  const c = components(fire);
  const a = makeAlarm({
    label: t.title, hour: c.hour, minute: c.minute,
    date: makeDue(c.year, c.month, c.day),
    anchor: { taskID, offsetMinutes: offset }, createdAt: now,
  });
  db.alarms.push(a);
  record(db, ref('alarm', a.id), 'created', `Будильник ${Fmt.time(a.hour, a.minute)} за ${Fmt.offset(offset)} до «${t.title}»`, now);
  return { ok: true, alarm: a };
}
