// Порт DateTimeTests.swift: даты и время (раздел 9.2). «Сейчас» — воскресенье, 6 декабря 2026, 10:00 (Москва).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { MaskedText, DateTimeExtractor, Recurrences, scheduleIsEmpty } from '../index.js';
import { T, assertDue } from './support.js';

function schedule(text, now = T.now) {
  const mt = new MaskedText(text);
  const s = DateTimeExtractor.extract(mt, now);
  return [s, mt.remainingOriginal];
}

test('day words', () => {
  assertDue(schedule('позвонить сегодня')[0].date, 2026, 12, 6);
  assertDue(schedule('позвонить завтра')[0].date, 2026, 12, 7);
  assertDue(schedule('позвонить послезавтра')[0].date, 2026, 12, 8);
  assert.equal(schedule('позвонить завтра')[1], 'позвонить');
});

test('relative', () => {
  const [s1, rest1] = schedule('через 30 минут проверить сообщение');
  assert.ok(s1.isExactRelative);
  assert.equal(s1.hour, 10); assert.equal(s1.minute, 30);
  assert.equal(rest1, 'проверить сообщение');
  assert.equal(schedule('через час')[0].hour, 11);
  assert.equal(schedule('через два часа')[0].hour, 12);
  assertDue(schedule('через неделю')[0].date, 2026, 12, 13);
  assert.equal(schedule('через полчаса')[0].minute, 30);
});

test('weekdays', () => {
  assertDue(schedule('в понедельник')[0].date, 2026, 12, 7);
  assertDue(schedule('в пятницу')[0].date, 2026, 12, 11);
  assertDue(schedule('в следующую пятницу')[0].date, 2026, 12, 11);
  assertDue(schedule('в среду')[0].date, 2026, 12, 9);
  // Со среды «в следующую пятницу» — пятница следующей недели.
  const wednesday = T.date(2026, 12, 9, 10, 0);
  assertDue(schedule('в пятницу', wednesday)[0].date, 2026, 12, 11);
  assertDue(schedule('в следующую пятницу', wednesday)[0].date, 2026, 12, 18);
  // «окружающую среду» — не дата.
  assert.equal(schedule('беречь окружающую среду')[0].date, null);
});

test('end of week and next week', () => {
  const wednesday = T.date(2026, 12, 9, 10, 0);
  assertDue(schedule('в конце недели', wednesday)[0].date, 2026, 12, 11);
  assertDue(schedule('на следующую неделю', wednesday)[0].date, 2026, 12, 14);
});

test('times', () => {
  const a = schedule('в 21:00')[0];
  assert.equal(a.hour, 21); assert.equal(a.hourIsBare, false);
  const b = schedule('в 9 утра')[0];
  assert.equal(b.hour, 9); assert.equal(b.hourIsBare, false);
  assert.equal(schedule('в 7 вечера')[0].hour, 19);
  assert.equal(schedule('в 3 часа дня')[0].hour, 15);
  assert.equal(schedule('в 12 ночи')[0].hour, 0);
  assert.equal(schedule('в 11 вечера')[0].hour, 23);
  assert.equal(schedule('в полдень')[0].hour, 12);
  assert.equal(schedule('на 18:00')[0].hour, 18);
  assert.equal(schedule('в 21.30')[0].minute, 30);
  const bare = schedule('в 5')[0];
  assert.equal(bare.hour, 5); assert.ok(bare.hourIsBare);
  assert.equal(schedule('вечером в 7')[0].hour, 19);
  assert.equal(schedule('в семь утра')[0].hour, 7);
  // Числа, не являющиеся временем.
  assert.equal(schedule('прочитать в 2 раза больше')[0].hour, null);
});

test('explicit dates', () => {
  assertDue(schedule('7 декабря')[0].date, 2026, 12, 7);
  assertDue(schedule('1 января')[0].date, 2027, 1, 1);
  assertDue(schedule('15.12')[0].date, 2026, 12, 15);
  assertDue(schedule('15.12.2027')[0].date, 2027, 12, 15);
  assert.notEqual(schedule('31 февраля')[0].invalidReason ?? null, null);
});

test('recurrence', () => {
  assert.deepEqual(schedule('каждый день')[0].recurrence, Recurrences.daily());
  assert.deepEqual(schedule('ежедневно')[0].recurrence, Recurrences.daily());
  assert.equal(schedule('каждую неделю')[0].recurrence?.frequency, 'weekly');
  assert.deepEqual(schedule('каждый вторник и четверг')[0].recurrence?.weekdays, [3, 5]);
  assert.deepEqual(schedule('каждый понедельник в 9 утра')[0].recurrence?.weekdays, [2]);
  assert.equal(schedule('каждый понедельник в 9 утра')[0].hour, 9);
  assert.deepEqual(schedule('по будням')[0].recurrence?.weekdays, [2, 3, 4, 5, 6]);
  assert.deepEqual(schedule('по понедельникам и средам')[0].recurrence?.weekdays, [2, 4]);
  assert.equal(schedule('каждый месяц')[0].recurrence?.frequency, 'monthly');
});

test('never invents date', () => {
  const s = schedule('изучать английский')[0];
  assert.ok(scheduleIsEmpty(s));
});
