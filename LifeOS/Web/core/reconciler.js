// Порт Engine/ReminderReconciler.swift: сверка с Apple «Напоминания» (чистая функция над базой).

import { toDate } from './util.js';
import { TextNormalizer, trimSpaces } from './text.js';
import { ref, isOpenStatus, dueEquals, dueHasTime, makeTask, makeAlert } from './model.js';
import { task as taskByID, record, updateTask } from './db.js';
import { setDue, completeTask, setStatus } from './operations.js';
import { Classifier } from './classifier.js';
import { SyncFingerprint } from './effects.js';

/** Запись EventKit: `{identifier, externalIdentifier, title, isCompleted, due}`. */
export function remoteFingerprint(r) {
  return SyncFingerprint.remote(r.title, r.isCompleted, r.due ?? null);
}

export function emptyReport() {
  return { updated: [], completed: [], reopened: [], imported: [], detached: [], relinked: [] };
}

export function reportIsEmpty(r) {
  return Object.values(r).every((list) => list.length === 0);
}

export const ReminderReconciler = {
  /** Меняет `db` на месте и возвращает отчёт. */
  reconcile(db, remote, nowArg, importUnknown = true) {
    const now = toDate(nowArg);
    const report = emptyReport();
    const byID = new Map();
    const byExternal = new Map();
    for (const r of remote) {
      byID.set(r.identifier, r);
      if (r.externalIdentifier) byExternal.set(r.externalIdentifier, r);
    }
    const claimed = new Set();

    for (const original of [...db.tasks]) {
      const t = structuredClone(original);
      const linkInfo = t.sync;
      if (!linkInfo) continue;
      const r = byID.get(linkInfo.calendarItemIdentifier)
        ?? (linkInfo.externalIdentifier ? byExternal.get(linkInfo.externalIdentifier) : undefined);
      if (!r) {
        updateTask(db, t.id, now, (x) => {
          x.sync = null;
          x.syncDetached = true;
        });
        record(db, ref('task', t.id), 'unlinked', `Запись «${t.title}» удалена в Apple «Напоминания»`, now);
        report.detached.push(t.id);
        continue;
      }
      claimed.add(r.identifier);
      if (r.identifier !== linkInfo.calendarItemIdentifier) {
        updateTask(db, t.id, now, (x) => { if (x.sync) x.sync.calendarItemIdentifier = r.identifier; });
        report.relinked.push(t.id);
      }
      if (remoteFingerprint(r) === linkInfo.remoteFingerprint) continue;

      const wasOpen = isOpenStatus(t.status);
      if (trimSpaces(r.title) !== t.title && r.title !== '') {
        updateTask(db, t.id, now, (x) => { x.title = r.title; });
        record(db, ref('task', t.id), 'updated', `Название изменено в «Напоминаниях»: «${r.title}»`, now);
      }
      if (!dueEquals(r.due, t.due)) setDue(db, t.id, r.due ?? null, now);
      if (r.isCompleted && wasOpen) {
        completeTask(db, t.id, now);
        report.completed.push(t.id);
      } else if (!r.isCompleted && t.status === 'done') {
        setStatus(db, t.id, 'notStarted', now);
        report.reopened.push(t.id);
      } else {
        report.updated.push(t.id);
      }
      const current = taskByID(db, t.id);
      if (current) {
        const rfp = current.recurrence && r.isCompleted ? SyncFingerprint.remoteOf(current) : remoteFingerprint(r);
        const pfp = SyncFingerprint.push(current, db);
        const recurringDone = !!current.recurrence && r.isCompleted;
        updateTask(db, t.id, now, (x) => {
          if (x.sync) {
            x.sync.remoteFingerprint = rfp;
            x.sync.pushFingerprint = recurringDone ? '' : pfp;
          }
        });
      }
    }

    if (!importUnknown) return report;
    for (const r of remote) {
      if (claimed.has(r.identifier)) continue;
      if (db.tasks.some((t) => t.sync?.calendarItemIdentifier === r.identifier)) continue;
      const key = TextNormalizer.normalize(r.title);
      const orphan = db.tasks.find((t) => !t.sync && !t.syncDetached && TextNormalizer.normalize(t.title) === key && dueEquals(t.due, r.due));
      if (orphan) {
        updateTask(db, orphan.id, now, (x) => {
          x.sync = {
            calendarItemIdentifier: r.identifier, externalIdentifier: r.externalIdentifier ?? null,
            remoteFingerprint: remoteFingerprint(r), pushFingerprint: '',
          };
        });
        report.relinked.push(orphan.id);
        continue;
      }
      if (r.isCompleted || trimSpaces(r.title) === '') continue;
      const t = makeTask({ title: r.title, kind: 'task', areaID: Classifier.primaryArea(r.title, db), due: r.due ?? null, createdAt: now });
      db.tasks.push(t);
      if (dueHasTime(r.due)) db.reminders.push(makeAlert({ taskID: t.id, offsetMinutes: 0, createdAt: now }));
      const pfp = SyncFingerprint.push(taskByID(db, t.id), db);
      updateTask(db, t.id, now, (x) => {
        x.sync = {
          calendarItemIdentifier: r.identifier, externalIdentifier: r.externalIdentifier ?? null,
          remoteFingerprint: remoteFingerprint(r), pushFingerprint: pfp,
        };
      });
      record(db, ref('task', t.id), 'imported', `Импортировано из Apple «Напоминания»: «${r.title}»`, now);
      report.imported.push(t.id);
    }
    return report;
  },
};
