// Порт Engine/Formatting.swift: русские формулировки дат, времени и чисел.

import { toDate } from './util.js';
import { startOfDay, daysBetween, weekdayOf } from './calendar.js';
import { dueStartOfDay, alarmIsRepeating } from './model.js';

const monthsGenitive = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа',
  'сентября', 'октября', 'ноября', 'декабря'];
/** Индекс — день недели (1 — вс) минус 1. */
const weekdaysAccusative = ['воскресенье', 'понедельник', 'вторник', 'среду', 'четверг', 'пятницу', 'субботу'];
const weekdaysShort = ['вс', 'пн', 'вт', 'ср', 'чт', 'пт', 'сб'];

function pad2(n) {
  const s = String(Math.abs(n)).padStart(2, '0');
  return n < 0 ? '-' + s : s;
}

function setEquals(set, arr) {
  return set.size === arr.length && arr.every((x) => set.has(x));
}

export const Fmt = {
  monthsGenitive,
  weekdaysAccusative,
  weekdaysShort,
  weekdaysShortMondayFirst: [[2, 'Пн'], [3, 'Вт'], [4, 'Ср'], [5, 'Чт'], [6, 'Пт'], [7, 'Сб'], [1, 'Вс']],

  /** `time(hour, minute)` или `time(date)`. */
  time(a, b) {
    if (b === undefined) a = toDate(a);
    if (a instanceof Date) return `${pad2(a.getHours())}:${pad2(a.getMinutes())}`;
    return `${pad2(a)}:${pad2(b)}`;
  },

  /** «сегодня», «завтра», «в пятницу, 11 декабря», «1 января 2027». */
  day(due, now) {
    now = toDate(now);
    const today = startOfDay(now);
    const day = dueStartOfDay(due);
    const diff = daysBetween(today, day);
    switch (diff) {
      case 0: return 'сегодня';
      case 1: return 'завтра';
      case 2: return 'послезавтра';
      case -1: return 'вчера';
      default: {
        const weekday = weekdayOf(day);
        const base = `${due.day} ${monthsGenitive[due.month - 1]}`;
        const withYear = due.year !== today.getFullYear() ? base + ` ${due.year}` : base;
        if (diff > 0 && diff < 7) return `в ${weekdaysAccusative[weekday - 1]}, ${withYear}`;
        return withYear;
      }
    }
  },

  /** «сегодня в 21:00», «завтра», «в пятницу, 11 декабря в 10:00». */
  due(due, now) {
    const d = Fmt.day(due, now);
    if (due.hour === null || due.hour === undefined) return d;
    return `${d} в ${Fmt.time(due.hour, due.minute ?? 0)}`;
  },

  /** После предлога «на»: «на завтра в 18:00», «на субботу, 12 декабря в 21:00». */
  dueAfterNa(due, now) {
    const text = Fmt.due(due, now);
    return text.startsWith('в ') ? text.slice(2) : text;
  },

  shortDate(due, now) {
    const d = Fmt.day(due, now);
    const cleaned = d.startsWith('в ') ? d.slice(2) : d;
    if (due.hour === null || due.hour === undefined) return cleaned;
    return `${cleaned}, ${Fmt.time(due.hour, due.minute ?? 0)}`;
  },

  recurrence(r) {
    switch (r.frequency) {
      case 'daily': return r.interval > 1 ? `каждые ${r.interval} ${Fmt.plural(r.interval, 'день', 'дня', 'дней')}` : 'каждый день';
      case 'weekly': return Fmt.weekdays(r.weekdays) ?? 'каждую неделю';
      case 'monthly': return 'каждый месяц';
      case 'yearly': return 'каждый год';
      default: return '';
    }
  },

  weekdays(days) {
    const set = new Set(days);
    if (set.size === 0) return null;
    if (set.size === 7) return 'каждый день';
    if (setEquals(set, [2, 3, 4, 5, 6])) return 'по будням';
    if (setEquals(set, [1, 7])) return 'по выходным';
    if (set.size === 1) {
      const d = [...set][0];
      const every = { 1: 'каждое', 2: 'каждый', 3: 'каждый', 4: 'каждую', 5: 'каждый', 6: 'каждую', 7: 'каждую' }[d];
      return `${every} ${weekdaysAccusative[d - 1]}`;
    }
    const ordered = Fmt.weekdaysShortMondayFirst.filter(([n]) => set.has(n)).map(([, s]) => s.toLowerCase());
    return 'по дням: ' + ordered.join(', ');
  },

  alarm(alarm, now) {
    const t = Fmt.time(alarm.hour, alarm.minute);
    if (alarmIsRepeating(alarm)) return `${Fmt.weekdays(alarm.repeatWeekdays) ?? ''} в ${t}`;
    if (alarm.date) return `${Fmt.day(alarm.date, now)} в ${t}`;
    return t;
  },

  plural(n, one, few, many) {
    const n10 = n % 10;
    const n100 = n % 100;
    if (n10 === 1 && n100 !== 11) return one;
    if (n10 >= 2 && n10 <= 4 && !(n100 >= 12 && n100 <= 14)) return few;
    return many;
  },

  count(n, one, few, many) {
    return `${n} ${Fmt.plural(n, one, few, many)}`;
  },

  offset(minutes) {
    if (minutes % 60 === 0 && minutes >= 60) {
      const h = minutes / 60;
      return h === 1 ? 'час' : Fmt.count(h, 'час', 'часа', 'часов');
    }
    return Fmt.count(minutes, 'минуту', 'минуты', 'минут');
  },

  quoted(s) {
    return `«${s}»`;
  },
};
