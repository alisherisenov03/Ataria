// Общие помощники: идентификаторы, глубокое копирование и сравнение, время.

/** Новый идентификатор (строка UUID). */
export function uuid() {
  return globalThis.crypto.randomUUID();
}

/** Глубокая копия JSON-совместимого значения (аналог семантики значений Swift). */
export function clone(value) {
  if (value === undefined) return undefined;
  if (typeof globalThis.structuredClone === 'function') return globalThis.structuredClone(value);
  return JSON.parse(JSON.stringify(value));
}

function isNil(v) {
  return v === null || v === undefined;
}

/**
 * Глубокое сравнение (аналог `Hashable ==` в Swift). `null`, `undefined` и отсутствующий ключ равны.
 */
export function deepEqual(a, b) {
  if (isNil(a) && isNil(b)) return true;
  if (isNil(a) || isNil(b)) return false;
  if (a === b) return true;
  if (typeof a !== typeof b) return false;
  if (typeof a !== 'object') return Number.isNaN(a) && Number.isNaN(b);
  if (Array.isArray(a) !== Array.isArray(b)) return false;
  if (Array.isArray(a)) {
    if (a.length !== b.length) return false;
    for (let i = 0; i < a.length; i++) if (!deepEqual(a[i], b[i])) return false;
    return true;
  }
  const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
  for (const k of keys) if (!deepEqual(a[k], b[k])) return false;
  return true;
}

/** Момент времени в миллисекундах (принимает Date или число). */
export function ms(value) {
  if (value instanceof Date) return value.getTime();
  return value;
}

/** Целое число из строки — как `Int(String)` в Swift (только цифры, необязательный знак). */
export function parseIntStrict(s) {
  if (s === null || s === undefined) return null;
  if (!/^[+-]?\d+$/.test(s)) return null;
  const n = Number(s);
  return Number.isSafeInteger(n) ? n : null;
}

/** Количество символов (кодовых точек) — аналог `String.count`. */
export function charCount(s) {
  let n = 0;
  for (const _ of s) n++;
  return n;
}

/** Строка без последних `n` символов. */
export function dropLast(s, n) {
  const chars = [...s];
  return chars.slice(0, Math.max(0, chars.length - n)).join('');
}

/** Строка без первых `n` символов. */
export function dropFirst(s, n) {
  return [...s].slice(n).join('');
}

/** Момент времени как Date (принимает Date, число мс или ничего — тогда «сейчас»). */
export function toDate(value) {
  if (value instanceof Date) return value;
  if (value === undefined || value === null) return new Date();
  return new Date(value);
}
