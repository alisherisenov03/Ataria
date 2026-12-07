// Порт CommandTests.swift: остальные команды из разделов 4.5, 5, 6, 7, 9.3.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { project, task, titleOf, projectsForNote, tasksIn, makeDue, dueEquals } from '../index.js';
import { T, say, taskTitled, assertDue } from './support.js';

const hours = (h) => new Date(T.now.getTime() + h * 3600 * 1000);

test('context references', () => {
  const s = T.session();
  say(s, 'Создай цель развивать YouTube');
  say(s, 'Добавь туда задачу изучить конкурентов');
  const t = taskTitled(s, 'Изучить конкурентов');
  assert.ok(t);
  assert.equal(project(s.db, t.projectID)?.title, 'Развивать YouTube');
  say(s, 'Поставь напоминание на завтра в 18:00');
  assertDue(task(s.db, t.id)?.due, 2026, 12, 7, 18, 0);
  // Через 3 часа контекст устарел — уточнение вместо случайного изменения.
  const r = say(s, 'Поставь напоминание на завтра в 19:00', hours(3));
  assert.equal(r.kind, 'clarification');
  assertDue(task(s.db, t.id)?.due, 2026, 12, 7, 18, 0);
});

test('postpone and queries', () => {
  const s = T.session();
  say(s, 'Создай задачу разобрать почту сегодня в 15:00');
  say(s, 'Отложи эту задачу на следующую неделю');
  const t = s.db.tasks[0];
  assert.equal(t.status, 'postponed');
  assertDue(t.due, 2026, 12, 7, 15, 0);

  say(s, 'Создай задачу позвонить в банк сегодня');
  const today = say(s, 'Какие задачи у меня на сегодня?');
  assert.deepEqual(today.items.map((r) => titleOf(s.db, r)), ['Позвонить в банк']);
  const open = say(s, 'Покажи все незавершённые задачи');
  assert.equal(open.items.length, 2);
});

test('cancel reminder and delete project', () => {
  const s = T.session();
  say(s, 'Напомни завтра в 19:00 про тренировку');
  const r = say(s, 'Отмени напоминание про тренировку');
  assert.equal(r.kind, 'success', r.message);
  assert.equal(s.db.tasks[0].status, 'cancelled');
  assert.ok(r.effects.some((e) => e.type === 'syncTask' && e.taskID === s.db.tasks[0].id));

  say(s, 'Создай цель выучить японский');
  say(s, 'Добавь подзадачу выучить хирагану');
  say(s, 'Отмени цель японский');
  assert.equal(s.db.projects[0].status, 'cancelled');
  assert.equal(taskTitled(s, 'Выучить хирагану')?.status, 'cancelled');
  const d = say(s, 'Удали отменённый проект');
  assert.equal(d.kind, 'success', d.message);
  assert.equal(s.db.projects.length, 0);
  assert.equal(taskTitled(s, 'Выучить хирагану'), null);
  assert.ok(d.effects.some((e) => e.type === 'removeTaskSync'));
});

test('reschedule by keyword', () => {
  const s = T.session();
  say(s, 'Напомни в 21:00 пойти на футбол');
  say(s, 'Перенеси футбол на субботу');
  assertDue(s.db.tasks[0].due, 2026, 12, 12, 21, 0);
  say(s, 'Добавь будильник за 10 минут до футбола');
  assert.deepEqual([s.db.alarms[0].hour, s.db.alarms[0].minute], [20, 50]);
  assert.ok(dueEquals(s.db.alarms[0].date, makeDue(2026, 12, 12)));
});

test('ambiguous target asks', () => {
  const s = T.session();
  say(s, 'Создай задачу позвонить маме');
  say(s, 'Создай задачу позвонить папе');
  say(s, 'Создай задачу позвонить врачу');
  const r = say(s, 'Отметь позвонить выполненной', hours(4));
  assert.equal(r.kind, 'clarification');
  assert.ok(s.db.tasks.every((t) => t.status === 'notStarted'), 'Ничего не изменено до уточнения');
  say(s, '2', hours(4));
  assert.equal(s.db.tasks.filter((t) => t.status === 'done').length, 1);
});

test('alarm management', () => {
  const s = T.session();
  say(s, 'Будильник каждый день в 7:30');
  say(s, 'Выключи будильник на 7:30');
  assert.equal(s.db.alarms[0].enabled, false);
  say(s, 'Включи будильник на 7:30');
  assert.equal(s.db.alarms[0].enabled, true);
  say(s, 'Перенеси будильник на 8:15');
  assert.deepEqual([s.db.alarms[0].hour, s.db.alarms[0].minute], [8, 15]);
  assert.equal(s.db.alarms[0].repeatWeekdays.length, 7, 'Повтор сохраняется');
  const r = say(s, 'Удали будильник');
  assert.equal(s.db.alarms.length, 0);
  assert.ok(r.effects.some((e) => e.type === 'cancelAlarm'));
});

test('extract tasks from note', () => {
  const s = T.session();
  say(s, 'Создай цель запустить подкаст');
  say(s, 'Запиши план подкаста:\n- купить микрофон\n- придумать название\n- записать пилот');
  const note = s.db.notes[0];
  say(s, 'Привяжи эту заметку к моему проекту');
  assert.equal(projectsForNote(s.db, note.id)[0]?.title, 'Запустить подкаст');
  const r = say(s, 'Создай задачи по этому плану');
  assert.equal(r.kind, 'success', r.message);
  const titles = new Set(s.db.tasks.map((t) => t.title));
  for (const t of ['Купить микрофон', 'Придумать название', 'Записать пилот']) assert.ok(titles.has(t), [...titles].join(', '));
  assert.ok(s.db.tasks.every((t) => t.projectID === s.db.projects[0].id));
  assert.equal(s.db.relations.filter((r) => r.kind === 'taskFromNote').length, 3);
  // Повтор не плодит дубли.
  say(s, 'Создай задачи по этому плану');
  assert.equal(s.db.tasks.length, 3);
});

test('add subtask list', () => {
  const s = T.session();
  say(s, 'Создай цель переезд');
  say(s, 'Добавь этапы: найти квартиру, собрать вещи, заказать грузчиков');
  assert.deepEqual(tasksIn(s.db, s.db.projects[0].id).map((t) => t.title), ['Найти квартиру', 'Собрать вещи', 'Заказать грузчиков']);
});

test('undo', () => {
  const s = T.session();
  say(s, 'Создай задачу полить цветы');
  const id = s.db.tasks[0].id;
  const r = say(s, 'Отмени последнее действие');
  assert.equal(s.db.tasks.length, 0);
  assert.deepEqual(r.effects, [{ type: 'removeTaskSync', taskID: id, link: null }]);
});

test('recurring completion advances', () => {
  const s = T.session();
  say(s, 'Напомни каждый день в 21:00 выпить витамины');
  const t = s.db.tasks[0];
  assertDue(t.due, 2026, 12, 6, 21, 0);
  say(s, 'Выполнил выпить витамины');
  assert.equal(s.db.tasks[0].status, 'notStarted');
  assertDue(s.db.tasks[0].due, 2026, 12, 7, 21, 0);
});

test('inbox and section context', () => {
  const s = T.session();
  s.context.section = 'inbox';
  say(s, 'Может стоит попробовать вести дневник благодарности');
  assert.ok(s.db.notes[0].isInbox);
  s.context.section = 'notes';
  say(s, 'Создай задачу купить ежедневник');
  assert.equal(s.db.tasks.length, 1, 'Явная команда важнее раздела');
  s.context.section = 'projects';
  say(s, 'Научиться плавать');
  assert.deepEqual(s.db.projects.map((p) => p.title), ['Научиться плавать']);
  // Открыт экран цели — ввод становится её подзадачей.
  s.context.section = 'projects';
  s.context.focused = { kind: 'project', id: s.db.projects[0].id };
  say(s, 'Купить очки для плавания');
  assert.equal(taskTitled(s, 'Купить очки для плавания')?.projectID, s.db.projects[0].id);
});

test('rename', () => {
  const s = T.session();
  say(s, 'Создай задачу съёмка трейлера');
  say(s, 'Переименуй съёмку трейлера в Снять трейлер канала');
  assert.equal(s.db.tasks[0].title, 'Снять трейлер канала');
});

test('missing project asks', () => {
  const s = T.session();
  const r = say(s, 'Добавь подзадачу купить гантели в проект спортзал');
  assert.equal(r.kind, 'clarification');
  say(s, '1');
  assert.deepEqual(s.db.projects.map((p) => p.title), ['Спортзал']);
  assert.equal(taskTitled(s, 'Купить гантели')?.projectID, s.db.projects[0].id);
});
