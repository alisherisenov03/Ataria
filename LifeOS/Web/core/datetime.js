// Порт NLP/DateTimeExtractor.swift: распознавание дат, времени и повторений в русской фразе.

import { toDate, parseIntStrict } from './util.js';
import { TextNormalizer, Rx } from './text.js';
import { mkDate, startOfDay, addDays, addMonths, addMinutes, weekdayOf, daysInMonth, components } from './calendar.js';
import { makeDue, dueFromDate, makeRecurrence, Recurrences } from './model.js';

/** Пустой результат разбора расписания (`ScheduleParse`). */
export function emptySchedule() {
  return {
    date: null,
    hour: null,
    minute: null,
    recurrence: null,
    isExactRelative: false,
    hourIsBare: false,
    partOfDay: null,
    invalidReason: null,
    fragments: [],
  };
}

export function scheduleHasTime(s) {
  return s.hour !== null && s.hour !== undefined;
}

export function scheduleIsEmpty(s) {
  return !s.date && (s.hour === null || s.hour === undefined) && !s.recurrence && !s.invalidReason;
}

const numberWords = {
  'один': 1, 'одну': 1, 'одна': 1, 'два': 2, 'две': 2, 'пару': 2, 'три': 3, 'четыре': 4, 'пять': 5, 'шесть': 6,
  'семь': 7, 'восемь': 8, 'девять': 9, 'десять': 10, 'одиннадцать': 11, 'двенадцать': 12, 'пятнадцать': 15,
  'двадцать': 20, 'тридцать': 30, 'сорок': 40, 'пятьдесят': 50,
};
const num = '(\\d{1,3}|одну|один|одна|две|два|пару|три|четыре|пять|шесть|семь|восемь|девять|десять|одиннадцать|двенадцать|пятнадцать|двадцать|тридцать|сорок|пятьдесят)';
const hourWord = '(\\d{1,2}|один|два|три|четыре|пять|шесть|семь|восемь|девять|десять|одиннадцать|двенадцать)';

const months = {
  'января': 1, 'февраля': 2, 'марта': 3, 'апреля': 4, 'мая': 5, 'июня': 6, 'июля': 7, 'августа': 8,
  'сентября': 9, 'октября': 10, 'ноября': 11, 'декабря': 12,
};

/** Дни недели в нотации Calendar (1 — воскресенье). */
function weekday(word) {
  const w = TextNormalizer.normalize(word);
  if (w.startsWith('понедельник')) return 2;
  if (w.startsWith('вторник')) return 3;
  if (w.startsWith('сред')) return 4;
  if (w.startsWith('четверг')) return 5;
  if (w.startsWith('пятниц')) return 6;
  if (w.startsWith('суббот')) return 7;
  if (w.startsWith('воскресен')) return 1;
  return null;
}

function number(s) {
  if (s === null || s === undefined) return null;
  const n = parseIntStrict(s);
  if (n !== null) return n;
  return numberWords[TextNormalizer.normalize(s)] ?? null;
}

const weekdayAlt = '(?:понедельник(?:ам|и)?|вторник(?:ам|и)?|сред[ауы]|средам|четверг(?:ам|и)?|пятниц[аую]|пятницам|суббот[аую]|субботам|воскресень[ея]|воскресеньям)';

function applyExact(date, result) {
  const c = components(date);
  result.date = makeDue(c.year, c.month, c.day);
  result.hour = c.hour;
  result.minute = c.minute;
  result.isExactRelative = true;
}

function convert(hour, part) {
  switch (part) {
    case 'morning': return hour === 12 ? 0 : hour;
    case 'day': return hour <= 5 ? hour + 12 : hour;
    case 'evening': return hour < 12 ? hour + 12 : hour;
    default: return hour === 12 ? 0 : (hour >= 9 && hour < 12 ? hour + 12 : hour);
  }
}

function setTime(hour, minute, part, bare, result) {
  if (!(hour >= 0 && hour <= 24 && minute >= 0 && minute <= 59)) {
    result.invalidReason = `Не понял время «${hour}:${String(minute).padStart(2, '0')}»`;
    return;
  }
  let h = hour === 24 ? 0 : hour;
  let isBare = bare;
  if (part !== null && part !== undefined) {
    let p;
    switch (TextNormalizer.normalize(part)) {
      case 'утра': p = 'morning'; break;
      case 'дня': p = 'day'; break;
      case 'вечера': p = 'evening'; break;
      default: p = 'night';
    }
    h = convert(h, p);
    isBare = false;
  }
  if (isBare && (h === 0 || h >= 13)) isBare = false;
  result.hour = h;
  result.minute = minute;
  result.hourIsBare = isBare;
}

function makeDate(day, month, year, result, today) {
  const currentYear = today.getFullYear();
  let y = year ?? currentYear;
  const valid = (yy) => {
    if (!(month >= 1 && month <= 12 && day >= 1)) return null;
    const d = mkDate(yy, month - 1, day);
    if (d.getDate() !== day || d.getMonth() + 1 !== month) return null;
    return d;
  };
  let date = valid(y);
  if (!date) {
    result.invalidReason = `Такой даты не существует: ${day}.${month}`;
    return;
  }
  if (year === null || year === undefined) {
    if (date < today) {
      const next = valid(y + 1);
      if (next) {
        y += 1;
        date = next;
      }
    }
  }
  result.date = dueFromDate(date, false);
}

function nextMonday(today) {
  const current = weekdayOf(today);
  const delta = ((2 - current + 7) % 7 === 0) ? 7 : (2 - current + 7) % 7;
  return addDays(today, delta);
}

/** Ближайший указанный день недели. Если сегодня этот же день — через неделю (кроме `allowToday`). */
function dateForWeekday(wd, next, today, allowToday = false) {
  const current = weekdayOf(today);
  let delta = (wd - current + 7) % 7;
  if (delta === 0 && !allowToday) delta = 7;
  let date = addDays(today, delta);
  if (next) {
    // «в следующую пятницу» — пятница следующей календарной недели (неделя с понедельника).
    const monday = nextMonday(today);
    if (date < monday) date = addDays(date, 7);
    const sundayAfter = addDays(monday, 7);
    while (date >= sundayAfter) date = addDays(date, -7);
  }
  return date;
}

/** «В конце недели»: пятница текущей недели; если пятница уже наступила — воскресенье. */
function endOfWeek(today) {
  const current = weekdayOf(today);
  if (current >= 2 && current <= 5) return dateForWeekday(6, false, today);
  return dateForWeekday(1, false, today, true);
}

export const DateTimeExtractor = {
  num,
  hourWord,
  numberWords,
  months,
  weekday,
  number,
  convert,
  dateForWeekday,
  nextMonday,
  endOfWeek,

  /** Извлекает дату/время из текста (`MaskedText`) и вырезает найденные фрагменты. */
  extract(text, nowArg) {
    const now = toDate(nowArg);
    const result = emptySchedule();
    const today = startOfDay(now);

    const cut = (m) => {
      result.fragments.push(text.originalIn(m.range));
      text.remove(m.range);
    };
    const setDate = (date) => {
      if (!result.date) result.date = dueFromDate(date, false);
    };
    let m;

    // 1. Повторения.
    if ((m = Rx.first('\\b(?:каждый|каждую|каждое)\\s+(?:день|утро|вечер|ночь)\\b|\\bежедневно\\b', text.current))) {
      result.recurrence = Recurrences.daily();
      if (m.text.includes('утро')) result.partOfDay = 'morning';
      if (m.text.includes('вечер')) result.partOfDay = 'evening';
      cut(m);
    } else if ((m = Rx.first('\\bпо\\s+будн(?:ям|ним\\s+дням)\\b|\\bкаждый\\s+будний\\s+день\\b|\\bпо\\s+рабочим\\s+дням\\b', text.current))) {
      result.recurrence = Recurrences.weekdaysOnly();
      cut(m);
    } else if ((m = Rx.first('\\bпо\\s+выходным\\b|\\bкаждые\\s+выходные\\b', text.current))) {
      result.recurrence = Recurrences.weekends();
      cut(m);
    } else if ((m = Rx.first(`\\b(?:каждый|каждую|каждое|по)\\s+${weekdayAlt}(?:\\s*(?:,|и)\\s*(?:(?:каждый|каждую|каждое|по)\\s+)?${weekdayAlt})*\\b`, text.current))) {
      const days = Rx.all(weekdayAlt, m.text).map((x) => weekday(x.text)).filter((x) => x !== null);
      result.recurrence = makeRecurrence('weekly', 1, [...new Set(days)]);
      cut(m);
    } else if ((m = Rx.first(`\\bкаждые\\s+${num}\\s+(?:дня|дней)\\b`, text.current))) {
      result.recurrence = makeRecurrence('daily', number(m.group(1)) ?? 1);
      cut(m);
    } else if ((m = Rx.first('\\b(?:каждую\\s+неделю|еженедельно|раз\\s+в\\s+неделю)\\b', text.current))) {
      result.recurrence = makeRecurrence('weekly');
      cut(m);
    } else if ((m = Rx.first('\\b(?:каждый\\s+месяц|ежемесячно|раз\\s+в\\s+месяц)\\b', text.current))) {
      result.recurrence = makeRecurrence('monthly');
      cut(m);
    } else if ((m = Rx.first('\\b(?:каждый\\s+год|ежегодно|раз\\s+в\\s+год)\\b', text.current))) {
      result.recurrence = makeRecurrence('yearly');
      cut(m);
    }

    // 2. Относительное время: «через 30 минут», «через час», «через 2 дня».
    if ((m = Rx.first('\\bчерез\\s+полчаса\\b', text.current))) {
      applyExact(addMinutes(now, 30), result);
      cut(m);
    } else if ((m = Rx.first('\\bчерез\\s+полтора\\s+часа\\b', text.current))) {
      applyExact(addMinutes(now, 90), result);
      cut(m);
    } else if ((m = Rx.first(`\\bчерез\\s+(?:${num}\\s+)?(минуту|минуты|минут|мин|час|часа|часов|день|дня|дней|сутки|неделю|недели|недель|месяц|месяца|месяцев)\\b`, text.current))) {
      const n = number(m.group(1)) ?? 1;
      const unit = TextNormalizer.normalize(m.group(2) ?? '');
      if (unit.startsWith('мин')) {
        applyExact(addMinutes(now, n), result);
      } else if (unit.startsWith('час')) {
        applyExact(addMinutes(now, n * 60), result);
      } else if (unit.startsWith('д') || unit === 'сутки') {
        setDate(addDays(today, n));
      } else if (unit.startsWith('нед')) {
        setDate(addDays(today, 7 * n));
      } else {
        setDate(addMonths(today, n));
      }
      cut(m);
    }

    // 3. Время с двоеточием (в т.ч. «на 18:00», «к 9:30 утра»).
    if (result.hour === null && (m = Rx.first('(?:\\b(?:в|во|к|на|до|около)\\s+)?\\b(\\d{1,2}):(\\d{2})\\b(?:\\s*(утра|дня|вечера|ночи)\\b)?', text.current))) {
      setTime(parseIntStrict(m.group(1)), parseIntStrict(m.group(2)), m.group(3), false, result);
      cut(m);
    } else if (result.hour === null && (m = Rx.first('\\b(?:в|во|к|на|около)\\s+(\\d{1,2})\\.(\\d{2})\\b(?:\\s*(утра|дня|вечера|ночи)\\b)?', text.current))) {
      setTime(parseIntStrict(m.group(1)), parseIntStrict(m.group(2)), m.group(3), false, result);
      cut(m);
    }

    // 4. Даты с названием месяца: «7 декабря», «1-го января 2027».
    if (!result.date && (m = Rx.first('\\b(?:(?:на|к|до)\\s+)?(\\d{1,2})(?:-?го)?\\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)(?:\\s+(\\d{4})(?:\\s*(?:г\\.?|года))?)?', text.current))) {
      const day = parseIntStrict(m.group(1));
      const month = months[TextNormalizer.normalize(m.group(2))];
      makeDate(day, month, parseIntStrict(m.group(3)), result, today);
      cut(m);
    }
    // ISO: 2026-12-07
    if (!result.date && (m = Rx.first('\\b(\\d{4})-(\\d{2})-(\\d{2})\\b', text.current))) {
      makeDate(parseIntStrict(m.group(3)), parseIntStrict(m.group(2)), parseIntStrict(m.group(1)), result, today);
      cut(m);
    }
    // Числовая дата: 07.12 или 07.12.2026
    if (!result.date && (m = Rx.first('\\b(?:(?:на|к|до)\\s+)?(\\d{1,2})[./](\\d{1,2})(?:[./](\\d{2,4}))?\\b', text.current))) {
      let year = parseIntStrict(m.group(3));
      if (year !== null && year < 100) year = 2000 + year;
      makeDate(parseIntStrict(m.group(1)), parseIntStrict(m.group(2)), year, result, today);
      cut(m);
    }

    // 5. Слова-дни.
    if ((m = Rx.first('\\b(?:на\\s+)?(послезавтра|завтра|сегодня)\\b', text.current))) {
      const word = TextNormalizer.normalize(m.group(1));
      const offset = word === 'сегодня' ? 0 : (word === 'завтра' ? 1 : 2);
      setDate(addDays(today, offset));
      cut(m);
    }

    // 6. Дни недели: «в пятницу», «на следующую субботу», «во вторник».
    if (!result.date && !result.recurrence
      && (m = Rx.first('\\b(?:в|во|на|к|до)\\s+(?:(эт(?:у|от|о))\\s+|(следующ(?:ую|ий|ее))\\s+|(ближайш(?:ую|ий|ее))\\s+)?(понедельник|вторник|среду|четверг|пятницу|субботу|воскресенье)\\b', text.current))) {
      const target = weekday(m.group(4));
      const isNext = m.group(2) !== null;
      setDate(dateForWeekday(target, isNext, today));
      cut(m);
    } else if (!result.date && result.recurrence && result.recurrence.frequency === 'weekly' && result.recurrence.weekdays.length === 0
      && (m = Rx.first('\\b(?:в|во|по)\\s+(понедельник|вторник|среду|четверг|пятницу|субботу|воскресенье)\\b', text.current))) {
      // «каждую неделю в пятницу»
      result.recurrence = makeRecurrence('weekly', 1, [weekday(m.group(1))]);
      cut(m);
    }

    // 7. Недели и месяцы.
    if (!result.date) {
      if ((m = Rx.first('\\b(?:в|к|до)\\s+конц[уеа]\\s+недели\\b', text.current))) {
        setDate(endOfWeek(today));
        cut(m);
      } else if ((m = Rx.first('\\b(?:на\\s+)?выходных\\b|\\bна\\s+выходные\\b', text.current))) {
        setDate(dateForWeekday(7, false, today, true));
        cut(m);
      } else if ((m = Rx.first('\\bна\\s+следующ(?:ей|ую)\\s+недел[юе]\\b', text.current))) {
        setDate(nextMonday(today));
        cut(m);
      } else if ((m = Rx.first('\\b(?:в|к|до)\\s+конц[уеа]\\s+месяца\\b', text.current))) {
        setDate(mkDate(today.getFullYear(), today.getMonth(), daysInMonth(today.getFullYear(), today.getMonth())));
        cut(m);
      }
    }

    // 8. Час с указанием части суток: «в 9 утра», «7 вечера», «в 3 часа дня».
    if (result.hour === null && (m = Rx.first(`\\b(?:(?:в|во|к|на|около)\\s+)?${hourWord}(?:\\s+(?:час|часа|часов))?\\s+(утра|дня|вечера|ночи)\\b`, text.current))) {
      const h = number(m.group(1));
      if (h !== null) {
        setTime(h, 0, m.group(2), false, result);
        cut(m);
      }
    }
    // «в полдень», «в полночь»
    if (result.hour === null && (m = Rx.first('\\b(?:в\\s+|к\\s+)?(полдень|полночь)\\b', text.current))) {
      setTime(TextNormalizer.normalize(m.group(1)) === 'полдень' ? 12 : 0, 0, null, false, result);
      cut(m);
    }

    // 9. Часть суток словом: «утром», «вечером».
    if ((m = Rx.first('\\b(утром|днем|вечером|ночью)\\b', text.current))) {
      switch (TextNormalizer.normalize(m.group(1))) {
        case 'утром': result.partOfDay = 'morning'; break;
        case 'днем': result.partOfDay = 'day'; break;
        case 'вечером': result.partOfDay = 'evening'; break;
        default: result.partOfDay = 'night';
      }
      cut(m);
    }

    // 10. «Голый» час: «в 7», «к 18», «в 5 часов».
    if (result.hour === null && (m = Rx.first(`\\b(?:в|во|к|около)\\s+${hourWord}(?:\\s+(?:час|часа|часов))?\\b(?!\\s*(?:минут|мин|дн|день|недел|раз|штук|шт|глав|страниц|км|кг|%|числа|-го|года|лет|человек|утра|вечера|дня|ночи))`, text.current))) {
      const h = number(m.group(1));
      if (h !== null && h <= 23) {
        setTime(h, 0, null, true, result);
        cut(m);
      }
    }

    // Часть суток уточняет «голый» час: «вечером в 7» → 19:00.
    if (result.hourIsBare && result.hour !== null && result.partOfDay) {
      result.hour = convert(result.hour, result.partOfDay);
      result.hourIsBare = false;
    }
    return result;
  },
};
