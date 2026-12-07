// Порт Tests/LifeOSCoreTests/TestSupport.swift. Тесты запускаются с TZ=Europe/Moscow.
import assert from 'node:assert/strict';
import { createDatabase, LifeSession, CommandParser } from '../index.js';

export const T = {
  /** По умолчанию — воскресенье, 6 декабря 2026, 10:00. */
  date(y = 2026, m = 12, d = 6, h = 10, min = 0) {
    const r = new Date(2000, 0, 1, 0, 0, 0, 0);
    r.setFullYear(y, m - 1, d);
    r.setHours(h, min, 0, 0);
    return r;
  },
  get now() {
    return T.date();
  },
  session(db = createDatabase()) {
    return new LifeSession(db);
  },
  parse(text, section = 'home', now = T.now) {
    return CommandParser.parse(text, section, now);
  },
};

const verbose = !!globalThis.process?.env?.LIFEOS_VERBOSE;

export function say(s, text, at = T.now) {
  const r = s.submit(text, at);
  if (verbose) {
    console.log(`› ${text}\n  ‹ [${r.kind}] ${r.message}` + (r.options.length === 0 ? '' : ' ' + r.options.map((o) => `[${o.label}]`).join(' ')));
  }
  return r;
}

export function taskTitled(s, title) {
  return s.db.tasks.find((t) => t.title === title) ?? null;
}

export function assertDue(due, y, m, d, h = null, min = null) {
  assert.ok(due, 'Нет даты');
  assert.deepEqual([due.year, due.month, due.day], [y, m, d], 'дата');
  assert.equal(due.hour ?? null, h, 'час');
  if (min !== null) assert.equal(due.minute, min, 'минуты');
}
