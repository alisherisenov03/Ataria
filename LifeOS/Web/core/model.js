// Порт Model/Entities.swift и Model/DefaultAreas.swift. Все сущности — простые JSON-совместимые объекты.

import { uuid, ms, toDate } from './util.js';
import { mkDate, startOfDay, addDays, settingTime, weekdayOf, daysBetween, components } from './calendar.js';

// MARK: - Перечисления (значения = имена case в Swift)

export const EntityKind = Object.freeze(['area', 'project', 'task', 'note', 'alarm', 'reminder', 'tag']);
export const TaskStatuses = Object.freeze(['notStarted', 'inProgress', 'done', 'postponed', 'cancelled']);
export const ProjectStatuses = Object.freeze(['active', 'completed', 'cancelled', 'archived']);
export const RelationKinds = Object.freeze(['noteProject', 'noteTask', 'taskFromNote', 'alarmTask']);
export const HistoryActions = Object.freeze([
  'created', 'updated', 'completed', 'reopened', 'rescheduled', 'statusChanged', 'deleted', 'linked', 'unlinked',
  'synced', 'imported', 'restored',
]);

/** Ссылка на сущность. */
export function ref(kind, id) {
  return { kind, id };
}

export function refEquals(a, b) {
  if (!a || !b) return !a && !b;
  return a.kind === b.kind && a.id === b.id;
}

export function statusTitle(status) {
  switch (status) {
    case 'notStarted': return 'Не начата';
    case 'inProgress': return 'В процессе';
    case 'done': return 'Выполнена';
    case 'postponed': return 'Отложена';
    case 'cancelled': return 'Отменена';
    default: return '';
  }
}

export function isOpenStatus(status) {
  return status === 'notStarted' || status === 'inProgress' || status === 'postponed';
}

export function projectStatusTitle(status) {
  switch (status) {
    case 'active': return 'Активна';
    case 'completed': return 'Завершена';
    case 'cancelled': return 'Отменена';
    case 'archived': return 'В архиве';
    default: return '';
  }
}

// MARK: - Дата выполнения

/** `{year, month, day, hour, minute}`; без времени — `hour` и `minute` равны `null`. */
export function makeDue(year, month, day, hour = null, minute = null) {
  const h = hour ?? null;
  return { year, month, day, hour: h, minute: h === null ? null : (minute ?? 0) };
}

export function dueFromDate(date, hasTime) {
  const c = components(date);
  return makeDue(c.year, c.month, c.day, hasTime ? c.hour : null, hasTime ? c.minute : null);
}

export function dueHasTime(due) {
  return !!due && due.hour !== null && due.hour !== undefined;
}

/** Точный момент: для задач без времени — начало дня. */
export function dueToDate(due) {
  return mkDate(due.year, due.month - 1, due.day, due.hour ?? 0, due.minute ?? 0);
}

export function dueStartOfDay(due) {
  return mkDate(due.year, due.month - 1, due.day);
}

export function dueWithTime(due, hour, minute) {
  return makeDue(due.year, due.month, due.day, hour, minute);
}

export function dueWithDayOf(due, other) {
  return makeDue(other.year, other.month, other.day, due.hour, due.minute);
}

export function isSameDay(a, b) {
  return a.year === b.year && a.month === b.month && a.day === b.day;
}

/** Равенство двух необязательных дат (`DueDate? ==`). */
export function dueEquals(a, b) {
  if (!a || !b) return !a && !b;
  return a.year === b.year && a.month === b.month && a.day === b.day
    && (a.hour ?? null) === (b.hour ?? null) && (a.minute ?? null) === (b.minute ?? null);
}

// MARK: - Повторение

/** `{frequency: 'daily'|'weekly'|'monthly'|'yearly', interval, weekdays}`; дни недели 1 — вс … 7 — сб. */
export function makeRecurrence(frequency, interval = 1, weekdays = []) {
  return { frequency, interval: Math.max(1, interval), weekdays: [...weekdays].sort((a, b) => a - b) };
}

export const Recurrences = {
  daily: () => makeRecurrence('daily'),
  weekdaysOnly: () => makeRecurrence('weekly', 1, [2, 3, 4, 5, 6]),
  weekends: () => makeRecurrence('weekly', 1, [1, 7]),
};

export function recurrenceMatches(rule, day, anchorDay) {
  const weekday = weekdayOf(day);
  switch (rule.frequency) {
    case 'daily': {
      if (!(rule.interval > 1 && anchorDay)) return true;
      const days = daysBetween(dueStartOfDay(anchorDay), startOfDay(day));
      return days >= 0 && days % rule.interval === 0;
    }
    case 'weekly':
      if (rule.weekdays.length === 0) {
        if (!anchorDay) return true;
        return weekdayOf(dueStartOfDay(anchorDay)) === weekday;
      }
      return rule.weekdays.includes(weekday);
    case 'monthly':
      if (!anchorDay) return true;
      return day.getDate() === anchorDay.day;
    case 'yearly':
      if (!anchorDay) return true;
      return day.getMonth() + 1 === anchorDay.month && day.getDate() === anchorDay.day;
    default:
      return false;
  }
}

/** Следующее наступление строго после `after` для заданного времени суток. */
export function recurrenceNextOccurrence(rule, after, hour, minute, anchorDay) {
  after = toDate(after);
  const start = startOfDay(after);
  for (let offset = 0; offset <= 400; offset++) {
    const day = addDays(start, offset);
    const candidate = settingTime(day, hour, minute);
    if (!(candidate > after)) continue;
    if (recurrenceMatches(rule, day, anchorDay)) return candidate;
  }
  return null;
}

/** Следующая дата (день) повторения после указанной даты задачи. */
export function recurrenceNextDue(rule, due) {
  const base = dueStartOfDay(due);
  for (let offset = 1; offset <= 400; offset++) {
    const day = addDays(base, offset);
    if (recurrenceMatches(rule, day, due)) {
      return makeDue(day.getFullYear(), day.getMonth() + 1, day.getDate(), due.hour, due.minute);
    }
  }
  return null;
}

// MARK: - Конструкторы сущностей

export function makeArea({ id = uuid(), name, symbol, keywords, order, isFallback = false }) {
  return { id, name, symbol, keywords: [...keywords], order, isFallback };
}

export function makeProject({ id = uuid(), title, kind = 'goal', status = 'active', areaID = null, details = '',
  targetDate = null, createdAt }) {
  const t = ms(createdAt);
  return { id, title, kind, status, areaID, details, targetDate, createdAt: t, updatedAt: t, completedAt: null };
}

export function makeTask({ id = uuid(), title, details = '', kind = 'task', status = 'notStarted', projectID = null,
  parentID = null, areaID = null, tagIDs = [], due = null, recurrence = null, createdAt }) {
  const t = ms(createdAt);
  return {
    id, title, details, kind, status, projectID, parentID, areaID, tagIDs: [...tagIDs], due, recurrence,
    createdAt: t, updatedAt: t, completedAt: null, sync: null, syncDetached: false,
  };
}

export function makeAlert({ id = uuid(), taskID, offsetMinutes, createdAt }) {
  return { id, taskID, offsetMinutes, createdAt: ms(createdAt) };
}

export function makeAlarm({ id = uuid(), label, hour, minute, date, repeatWeekdays = [], anchor = null, enabled = true,
  snoozeMinutes = 9, createdAt }) {
  const t = ms(createdAt);
  return {
    id, label, hour, minute,
    date: date ? makeDue(date.year, date.month, date.day) : null,
    repeatWeekdays: [...repeatWeekdays].sort((a, b) => a - b),
    anchor, enabled, snoozeMinutes,
    mechanism: 'notScheduled', systemID: null, lastError: null,
    createdAt: t, updatedAt: t,
  };
}

export function makeNote({ id = uuid(), title, body, areaIDs = [], tagIDs = [], isInbox = false, createdAt }) {
  const t = ms(createdAt);
  return { id, title, body, areaIDs: [...areaIDs], tagIDs: [...tagIDs], isInbox, isArchived: false, createdAt: t, updatedAt: t };
}

export function makeTag({ id = uuid(), name }) {
  return { id, name };
}

export function makeRelation({ id = uuid(), from, to, kind, createdAt }) {
  return { id, from, to, kind, createdAt: ms(createdAt) };
}

export function makeHistoryEntry({ id = uuid(), date, ref: r, action, summary }) {
  return { id, date: ms(date), ref: r, action, summary };
}

export function makeSettings() {
  return { remindersSyncEnabled: false, reminderListIdentifier: null, reminderListName: 'Life OS', assistantEnabled: true };
}

// MARK: - Будильник

export function alarmIsRepeating(alarm) {
  return alarm.repeatWeekdays.length > 0;
}

/** Ближайшее срабатывание после `now` (null — однократный будильник уже в прошлом). */
export function alarmNextFireDate(alarm, now) {
  now = toDate(now);
  if (alarmIsRepeating(alarm)) {
    const rule = makeRecurrence('weekly', 1, alarm.repeatWeekdays);
    return recurrenceNextOccurrence(rule, now, alarm.hour, alarm.minute, null);
  }
  if (!alarm.date) return null;
  const fire = dueToDate(dueWithTime(alarm.date, alarm.hour, alarm.minute));
  return fire > now ? fire : null;
}

// MARK: - Направления по умолчанию

export const DefaultAreas = {
  learning: 'Обучение и развитие',
  work: 'Работа и проекты',
  ideas: 'Идеи и творчество',
  finance: 'Финансы',
  health: 'Здоровье и спорт',
  personal: 'Личная жизнь',
  selfGrowth: 'Саморазвитие',
  home: 'Дом и повседневные дела',
  people: 'Люди и коммуникации',
  other: 'Другое',

  make() {
    const A = DefaultAreas;
    return [
      makeArea({ name: A.learning, symbol: 'graduationcap', keywords: [
        'учеб', 'учить', 'изуч', 'курс', 'урок', 'англ', 'язык', 'книг', 'прочит', 'чтени', 'лекци', 'экзам',
        'школ', 'универ', 'обуч', 'навык', 'выуч', 'разобрат', 'освои', 'вебинар', 'конспект',
      ], order: 0 }),
      makeArea({ name: A.work, symbol: 'briefcase', keywords: [
        'работ', 'проект', 'клиент', 'встреч', 'отчет', 'офис', 'дедлайн', 'презентац', 'коллег', 'начальн',
        'созвон', 'бизнес', 'youtube', 'ютуб', 'канал', 'видео', 'ролик', 'монтаж', 'съемк', 'снят', 'контент',
        'блог', 'заказ', 'продаж', 'резюме', 'собеседов', 'публикац', 'опубликов',
      ], order: 1 }),
      makeArea({ name: A.ideas, symbol: 'lightbulb', keywords: [
        'иде', 'творч', 'рисов', 'музык', 'дизайн', 'придум', 'концепц', 'сценар', 'вдохнов', 'фото', 'креатив',
        'формат', 'сюжет', 'стих', 'песн',
      ], order: 2 }),
      makeArea({ name: A.finance, symbol: 'creditcard', keywords: [
        'деньг', 'денег', 'финанс', 'бюджет', 'оплат', 'заплат', 'плате', 'счет', 'кредит', 'долг', 'налог', 'зарплат',
        'инвест', 'накоп', 'банк', 'расход', 'доход', 'рубл', 'доллар', 'ипотек', 'аренд', 'сбережен',
      ], order: 3 }),
      makeArea({ name: A.health, symbol: 'heart', keywords: [
        'здоров', 'спорт', 'трениров', 'зал', 'бег', 'пробеж', 'футбол', 'йог', 'врач', 'доктор', 'анализ',
        'таблет', 'лекарств', 'сон', 'спать', 'диет', 'питани', 'вес', 'плаван', 'бассейн', 'стоматолог', 'зарядк',
        'растяжк', 'баскетбол', 'теннис', 'велосипед', 'витамин', 'больниц',
      ], order: 4 }),
      makeArea({ name: A.personal, symbol: 'person.2', keywords: [
        'семь', 'мам', 'пап', 'жен', 'муж', 'девушк', 'парн', 'ребен', 'дет', 'свидани', 'отношени', 'родител',
        'брат', 'сестр', 'рожден', 'подар', 'праздн', 'бабушк', 'дедушк', 'свадьб', 'отпуск', 'путешеств',
      ], order: 5 }),
      makeArea({ name: A.selfGrowth, symbol: 'sparkles', keywords: [
        'привычк', 'медитац', 'мотивац', 'дисциплин', 'саморазв', 'психолог', 'рефлекс', 'дневник', 'осознан',
        'продуктивн', 'планиров', 'цел', 'мечт', 'развива',
      ], order: 6 }),
      makeArea({ name: A.home, symbol: 'house', keywords: [
        'дом', 'квартир', 'уборк', 'убрат', 'стирк', 'постира', 'продукт', 'магазин', 'куп', 'молок', 'хлеб',
        'ремонт', 'приготов', 'посуд', 'мусор', 'коммунал', 'тетрад', 'почин', 'заказа', 'доставк', 'машин',
      ], order: 7 }),
      makeArea({ name: A.people, symbol: 'bubble.left.and.bubble.right', keywords: [
        'позвон', 'звонок', 'звонк', 'написат', 'сообщен', 'письм', 'почт', 'друг', 'друз', 'встрет', 'контакт',
        'нетворк', 'ответит', 'поздрав', 'пригласи', 'связат',
      ], order: 8 }),
      makeArea({ name: A.other, symbol: 'tray', keywords: [], order: 9, isFallback: true }),
    ];
  },
};
