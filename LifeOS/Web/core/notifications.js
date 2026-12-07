// Порт Engine/NotificationPlan.swift (резервные локальные уведомления). На вебе необязателен.

import { toDate } from './util.js';
import { addMinutes, components } from './calendar.js';
import { isOpenStatus, dueHasTime, dueToDate, alarmIsRepeating, alarmNextFireDate } from './model.js';
import { project as projectByID, task as taskByID, alertsFor } from './db.js';
import { Fmt } from './format.js';

const taskPrefix = (id) => `task.${id}`;
const alarmPrefix = (id) => `alarm.${id}`;

/**
 * Запросы: `{identifier, title, body, trigger, isAlarm}`; trigger — `{type:'once', components}`,
 * `{type:'daily', hour, minute}` или `{type:'weekly', weekday, hour, minute}`.
 */
export const NotificationPlan = {
  taskPrefix,
  alarmPrefix,

  requestsForTask(t, db, nowArg) {
    const now = toDate(nowArg);
    if (!isOpenStatus(t.status) || !dueHasTime(t.due)) return [];
    const due = t.due;
    const proj = projectByID(db, t.projectID)?.title ?? null;
    const result = [];
    for (const alert of alertsFor(db, t.id)) {
      const fire = addMinutes(dueToDate(due), -alert.offsetMinutes);
      const c = components(fire);
      const parts = [];
      if (alert.offsetMinutes > 0) parts.push(`Через ${Fmt.offset(alert.offsetMinutes)}`);
      if (proj !== null) parts.push(`Цель: ${proj}`);
      const body = parts.length === 0 ? 'Напоминание Life OS' : parts.join(' · ');
      const base = `${taskPrefix(t.id)}.${alert.id}`;
      const rule = t.recurrence;
      if (rule && alert.offsetMinutes < 24 * 60) {
        if (rule.frequency === 'daily' && rule.interval === 1) {
          result.push({ identifier: base + '.daily', title: t.title, body, trigger: { type: 'daily', hour: c.hour, minute: c.minute }, isAlarm: false });
          continue;
        }
        if (rule.frequency === 'weekly' && rule.weekdays.length > 0) {
          for (const wd of rule.weekdays) {
            const dayShift = c.day !== due.day ? -1 : 0;
            const weekday = ((wd - 1 + dayShift + 7) % 7) + 1;
            result.push({ identifier: base + `.w${wd}`, title: t.title, body, trigger: { type: 'weekly', weekday, hour: c.hour, minute: c.minute }, isAlarm: false });
          }
          continue;
        }
      }
      if (!(fire > now)) continue;
      result.push({ identifier: base, title: t.title, body, trigger: { type: 'once', components: c }, isAlarm: false });
    }
    return result;
  },

  requestsForAlarm(a, db, nowArg) {
    const now = toDate(nowArg);
    if (!a.enabled) return [];
    const title = '⏰ ' + (a.label === '' ? 'Будильник' : a.label);
    const anchored = a.anchor ? taskByID(db, a.anchor.taskID) : null;
    const body = anchored ? `Через ${Fmt.offset(a.anchor.offsetMinutes)}: ${anchored.title}` : 'Будильник Life OS';
    if (alarmIsRepeating(a)) {
      if (a.repeatWeekdays.length === 7) {
        return [{ identifier: `${alarmPrefix(a.id)}.daily`, title, body, trigger: { type: 'daily', hour: a.hour, minute: a.minute }, isAlarm: true }];
      }
      return a.repeatWeekdays.map((wd) => ({
        identifier: `${alarmPrefix(a.id)}.w${wd}`, title, body,
        trigger: { type: 'weekly', weekday: wd, hour: a.hour, minute: a.minute }, isAlarm: true,
      }));
    }
    const fire = alarmNextFireDate(a, now);
    if (!fire) return [];
    return [{ identifier: `${alarmPrefix(a.id)}.once`, title, body, trigger: { type: 'once', components: components(fire) }, isAlarm: true }];
  },
};
