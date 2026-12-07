// Порт ParserTests.swift: распознавание намерений (раздел 9.1).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CommandParser } from '../index.js';
import { T, assertDue } from './support.js';

test('intents', () => {
  const cases = [
    ['Напомни завтра в 15:00 позвонить', 'createReminder'],
    ['Создай задачу изучить монтаж видео', 'createTask'],
    ['Запиши, что мне нужно изучить зарубежный YouTube', 'createNote'],
    ['Добавь будильник за 10 минут до футбола', 'createAlarm'],
    ['Перенеси съёмку на пятницу', 'reschedule'],
    ['Отметь первую задачу выполненной', 'complete'],
    ['Закончил монтаж', 'complete'],
    ['Добавь ещё одну подзадачу к проекту', 'createSubtask'],
    ['Покажи все незавершённые задачи', 'query'],
    ['Какие задачи у меня на сегодня?', 'query'],
    ['Отложи эту задачу на следующую неделю', 'postpone'],
    ['Удали отменённый проект', 'delete'],
    ['Хочу изучать зарубежный YouTube. Это моя цель', 'createProject'],
    ['Создай цель начать снимать видео', 'createProject'],
    ['Будильник завтра в 7:00', 'createAlarm'],
    ['Будильник каждый день в 7:30', 'createAlarm'],
    ['Отмени напоминание про тренировку', 'cancel'],
    ['Выдели задачи из этой заметки', 'extractTasks'],
    ['Создай задачи по этому плану', 'extractTasks'],
    ['Привяжи эту заметку к моему проекту', 'link'],
    ['Запиши идею: сделать канал с разбором зарубежных YouTube-каналов', 'createNote'],
    ['Я закончил съёмку первого ролика', 'complete'],
    ['Перенеси первый ролик на завтра на 18:00', 'reschedule'],
    ['Добавь к проекту съёмку первого ролика сегодня в 21:00 и поставь будильник за 5 минут', 'createSubtask'],
    ['Добавь подходящий будильник за 5 минут до этого', 'createAlarm'],
    ['Поставь напоминание на завтра в 18:00', 'addReminderToTask'],
    ['Найди YouTube', 'search'],
    ['Отмени последнее действие', 'undo'],
    ['Разбей цель YouTube на этапы', 'breakdown'],
    ['Выключи будильник на 7:00', 'disableAlarm'],
    ['Добавь туда задачу изучить конкурентов', 'createSubtask'],
  ];
  for (const [text, intent] of cases) {
    assert.equal(T.parse(text).intent, intent, text);
  }
});

test('titles', () => {
  assert.equal(T.parse('Создай задачу изучать английский').title, 'Изучать английский');
  assert.equal(T.parse('Создай задачу прочитать книгу завтра').title, 'Прочитать книгу');
  assert.equal(T.parse('Напомни в 21:00 пойти на футбол').title, 'Пойти на футбол');
  assert.equal(T.parse('Напомни через 30 минут проверить сообщение').title, 'Проверить сообщение');
  const d = T.parse('Добавь к проекту съёмку первого ролика сегодня в 21:00 и поставь будильник за 5 минут');
  assert.equal(d.title, 'Съёмка первого ролика');
  assert.equal(d.alarmOffset, 5);
  assert.ok(d.projectFromContext);
  assert.equal(T.parse('Хочу изучать зарубежный YouTube. Это моя цель').title, 'Изучать зарубежный YouTube');
});

test('targets', () => {
  const c = T.parse('Отметь первую задачу выполненной');
  assert.equal(c.ordinal, 1);
  assert.equal(c.targetText, null);
  const r = T.parse('Перенеси первый ролик на завтра на 18:00');
  assert.equal(r.targetText, 'первый ролик');
  assert.equal(r.ordinal, null);
  assertDue(r.schedule.date, 2026, 12, 7);
  assert.equal(r.schedule.hour, 18);
  const x = T.parse('Отмени напоминание про тренировку');
  assert.equal(x.targetKind, 'reminder');
  assert.equal(x.targetText, 'тренировку');
  const a = T.parse('Добавь будильник за 10 минут до футбола');
  assert.equal(a.alarmOffset, 10);
  assert.equal(a.targetText, 'футбола');
  const p = T.parse('Удали отменённый проект');
  assert.equal(p.targetKind, 'project');
  assert.equal(p.targetStatusHint?.startsWith('отмен'), true);
});

test('section defaults', () => {
  assert.equal(T.parse('Купить молоко и хлеб', 'notes').intent, 'createNote');
  assert.equal(T.parse('Купить молоко', 'tasks').intent, 'createTask');
  // Явная команда важнее текущего раздела.
  assert.equal(T.parse('Создай задачу купить молоко', 'notes').intent, 'createTask');
  assert.equal(T.parse('в 7:00', 'alarms').intent, 'createAlarm');
});

test('two-sentence task form', () => {
  const c = T.parse('Задача: Снимать видео про зарубежный YouTube. Снять первый ролик сегодня в 21:00.');
  assert.equal(c.intent, 'createSubtask');
  assert.equal(c.projectText, 'Снимать видео про зарубежный YouTube');
  assert.equal(c.title, 'Снять первый ролик');
  assert.ok(c.createMissingProject);
  assert.equal(c.schedule.hour, 21);
});

test('nominative guess', () => {
  assert.equal(CommandParser.nominativeGuess('съёмку первого ролика'), 'съёмка первого ролика');
  assert.equal(CommandParser.nominativeGuess('первую встречу'), 'первая встреча');
  assert.equal(CommandParser.nominativeGuess('изучить оборудование'), 'изучить оборудование');
});
