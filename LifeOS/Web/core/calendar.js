// Календарь: локальный часовой пояс среды выполнения (геттеры/сеттеры Date), неделя с понедельника.
// Дни недели в нотации Swift `Calendar`: 1 — воскресенье … 7 — суббота (= getDay() + 1).

/** Локальная дата из компонентов (`month0` — 0…11). Годы < 100 не сдвигаются на 1900. */
export function mkDate(year, month0, day, hour = 0, minute = 0, second = 0) {
  const d = new Date(2000, 0, 1, 0, 0, 0, 0);
  d.setFullYear(year, month0, day);
  d.setHours(hour, minute, second, 0);
  return d;
}

export function startOfDay(date) {
  return mkDate(date.getFullYear(), date.getMonth(), date.getDate());
}

/** `calendar.date(byAdding: .day, value: n, to: date)` — время суток сохраняется. */
export function addDays(date, n) {
  const d = new Date(date.getTime());
  d.setDate(d.getDate() + n);
  return d;
}

export function daysInMonth(year, month0) {
  return mkDate(year, month0 + 1, 0).getDate();
}

/** `calendar.date(byAdding: .month, …)` — день ограничивается концом месяца. */
export function addMonths(date, n) {
  const d = new Date(date.getTime());
  const day = d.getDate();
  d.setDate(1);
  d.setMonth(d.getMonth() + n);
  d.setDate(Math.min(day, daysInMonth(d.getFullYear(), d.getMonth())));
  return d;
}

export function addMinutes(date, minutes) {
  return new Date(date.getTime() + minutes * 60000);
}

/** День недели: 1 — воскресенье … 7 — суббота. */
export function weekdayOf(date) {
  return date.getDay() + 1;
}

/** Календарных дней от начала дня `a` до начала дня `b`. */
export function daysBetween(a, b) {
  const ua = Date.UTC(a.getFullYear(), a.getMonth(), a.getDate());
  const ub = Date.UTC(b.getFullYear(), b.getMonth(), b.getDate());
  return Math.round((ub - ua) / 86400000);
}

/** Тот же момент с другим временем суток (`bySettingHour:minute:second:of:`). */
export function settingTime(date, hour, minute) {
  return mkDate(date.getFullYear(), date.getMonth(), date.getDate(), hour, minute, 0);
}

/** Компоненты даты в локальном поясе. */
export function components(date) {
  return {
    year: date.getFullYear(),
    month: date.getMonth() + 1,
    day: date.getDate(),
    hour: date.getHours(),
    minute: date.getMinutes(),
  };
}
