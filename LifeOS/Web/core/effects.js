// Порт Engine/Effects.swift: результат команды, контекст диалога, отпечатки синхронизации, вычисление эффектов.

import { trimWS } from './text.js';
import { toDate, ms } from './util.js';
import { alertsFor, project, task } from './db.js';

/** Результат команды. */
export function makeResult(kind, message, { items = [], options = [], effects = [], command = null } = {}) {
  return { kind, message, items, options, effects, command, assistantRequest: null };
}

export const CommandResult = {
  make: makeResult,
  info: (message, items = []) => makeResult('info', message, { items }),
  error: (message) => makeResult('error', message),
};

/** Сколько живут неявные ссылки («это», «туда»), мс. */
export const referenceLifetime = 2 * 3600 * 1000;

/** Контекст диалога: что пользователь создавал/открывал последним. */
export function createContext() {
  return {
    lastTaskID: null,
    lastProjectID: null,
    lastNoteID: null,
    lastAlarmID: null,
    lastListing: [],
    lastActionAt: null,
    /** `null`, `{type: 'choice', question, options}` или `{type: 'awaitingTitle', question, command}`. */
    pending: null,
    focused: null,
    section: 'home',
  };
}

export function contextIsFresh(ctx, now) {
  if (ctx.lastActionAt === null || ctx.lastActionAt === undefined) return false;
  return ms(toDate(now)) - ms(ctx.lastActionAt) < referenceLifetime;
}

// MARK: - Отпечатки для синхронизации

function optStr(v) {
  return v === null || v === undefined ? '-' : String(v);
}

export const SyncFingerprint = {
  /** Поля, которые читаются обратно из EventKit. */
  remote(title, isCompleted, due) {
    const d = due ? `${due.year}-${due.month}-${due.day} ${optStr(due.hour)}:${optStr(due.minute)}` : 'none';
    return `${trimWS(title)}|${isCompleted}|${d}`;
  },

  remoteOf(t) {
    return SyncFingerprint.remote(t.title, t.status === 'done', t.due);
  },

  /** Всё, что отправляется в EventKit. */
  push(t, db) {
    const alerts = alertsFor(db, t.id).map((a) => String(a.offsetMinutes)).join(',');
    const proj = project(db, t.projectID)?.title ?? '';
    const parent = task(db, t.parentID)?.title ?? '';
    const rec = t.recurrence ? `${t.recurrence.frequency}/${t.recurrence.interval}/[${t.recurrence.weekdays.join(', ')}]` : '';
    return [SyncFingerprint.remoteOf(t), t.details, t.status, alerts, proj, parent, rec, t.kind].join('§');
  },

  alarm(a) {
    const date = a.date ? `${a.date.year}-${a.date.month}-${a.date.day}` : 'nil';
    return `${a.label}|${a.hour}:${a.minute}|${date}|[${a.repeatWeekdays.join(', ')}]|${a.enabled}|${a.snoozeMinutes}`;
  },
};

// MARK: - Вычисление эффектов

export const EffectPlanner = {
  /** Эффекты: `syncTask`, `removeTaskSync`, `scheduleAlarm`, `cancelAlarm`. */
  effects(old, next) {
    const result = [];
    const oldTasks = new Map();
    for (const t of old.tasks) if (!oldTasks.has(t.id)) oldTasks.set(t.id, t);
    for (const t of next.tasks) {
      const before = oldTasks.get(t.id);
      if (!before || SyncFingerprint.push(before, old) !== SyncFingerprint.push(t, next)
        || !!before.syncDetached !== !!t.syncDetached) {
        result.push({ type: 'syncTask', taskID: t.id });
      }
    }
    const newTaskIDs = new Set(next.tasks.map((t) => t.id));
    for (const t of old.tasks) {
      if (!newTaskIDs.has(t.id)) result.push({ type: 'removeTaskSync', taskID: t.id, link: t.sync ?? null });
    }
    const oldAlarms = new Map();
    for (const a of old.alarms) if (!oldAlarms.has(a.id)) oldAlarms.set(a.id, a);
    for (const a of next.alarms) {
      const before = oldAlarms.get(a.id);
      if (before && SyncFingerprint.alarm(before) === SyncFingerprint.alarm(a)) continue;
      result.push({ type: 'scheduleAlarm', alarmID: a.id });
    }
    const newAlarmIDs = new Set(next.alarms.map((a) => a.id));
    for (const a of old.alarms) {
      if (!newAlarmIDs.has(a.id)) {
        result.push({ type: 'cancelAlarm', alarmID: a.id, systemID: a.systemID ?? null, mechanism: a.mechanism });
      }
    }
    return result;
  },
};
