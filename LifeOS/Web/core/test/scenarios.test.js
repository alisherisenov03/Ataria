// Порт RequiredScenarioTests.swift: обязательные тесты из раздела 17 и сценарии A–G из раздела 13.
// Проверяется не только ответ, но и фактическое состояние данных и вычисленные системные эффекты.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, writeFileSync } from 'node:fs';
import {
  createDatabase, project, task, alarm, area, tag, titleOf, alertsFor, scheduledTasks, tasksIn, progressOf,
  alarmsLinkedTo, projectsForNote, notesForProject, updateTask, makeDue, dueEquals, DefaultAreas, SearchIndex,
  SyncFingerprint, ReminderReconciler, reportIsEmpty, emptyReport, NotificationPlan,
} from '../index.js';
import { T, say, taskTitled, assertDue, TestJSONStore } from './support.js';

const after = (seconds) => new Date(T.now.getTime() + seconds * 1000);
const remote = (identifier, externalIdentifier, title, isCompleted, due) => ({ identifier, externalIdentifier, title, isCompleted, due });
const offsets = (s, id) => alertsFor(s.db, id).map((a) => a.offsetMinutes);

/** Сценарий D: подзадача с напоминанием и будильником в одной фразе. */
function scenarioD() {
  const s = T.session();
  say(s, 'Создай цель развивать YouTube');
  const r = say(s, 'Добавь к проекту съёмку первого ролика сегодня в 21:00 и поставь будильник за 5 минут');
  assert.equal(r.kind, 'success', r.message);
  return s;
}

// 1. Задача без даты.
test('01 task without date', () => {
  const s = T.session();
  const r = say(s, 'Создай задачу изучать английский');
  assert.equal(r.kind, 'success');
  assert.equal(s.db.tasks.length, 1);
  const t = s.db.tasks[0];
  assert.equal(t.title, 'Изучать английский');
  assert.equal(t.due, null);
  assert.equal(t.status, 'notStarted');
  assert.equal(alertsFor(s.db, t.id).length, 0);
  assert.deepEqual(r.effects, [{ type: 'syncTask', taskID: t.id }], 'Задача без даты всё равно уходит в Apple «Напоминания»');
});

// 2. Задача с датой без времени.
test('02 task with date, no time', () => {
  const s = T.session();
  say(s, 'Создай задачу прочитать книгу завтра');
  const t = s.db.tasks[0];
  assert.equal(t.title, 'Прочитать книгу');
  assertDue(t.due, 2026, 12, 7, null);
  assert.equal(alertsFor(s.db, t.id).length, 0, 'Время не придумывается');
});

// 3. Задача с датой и временем.
test('03 task with date and time', () => {
  const s = T.session();
  const r = say(s, 'Создай задачу снять видео сегодня в 21:00');
  const t = s.db.tasks[0];
  assertDue(t.due, 2026, 12, 6, 21, 0);
  assert.deepEqual(offsets(s, t.id), [0]);
  assert.equal(s.db.tasks.length, 1, 'Задача с напоминанием — одна сущность');
  assert.ok(scheduledTasks(s.db).some((x) => x.id === t.id), 'Видна в разделе напоминаний');
  assert.ok(r.message.includes('21:00'));
});

// 4. Напоминание естественным языком.
test('04 reminder in natural language', () => {
  const s = T.session();
  say(s, 'Напомни завтра в 10:00 позвонить');
  const t = s.db.tasks[0];
  assert.equal(t.kind, 'reminder');
  assert.equal(t.title, 'Позвонить');
  assertDue(t.due, 2026, 12, 7, 10, 0);

  say(s, 'Напомни через 30 минут проверить сообщение');
  assertDue(taskTitled(s, 'Проверить сообщение')?.due, 2026, 12, 6, 10, 30);

  say(s, 'Напомни завтра купить тетрадь');
  assertDue(taskTitled(s, 'Купить тетрадь')?.due, 2026, 12, 7, null);

  const q = say(s, 'Напомни каждый понедельник в 9 утра');
  assert.equal(q.kind, 'clarification', 'Нет текста — спросить, о чём напомнить');
  say(s, 'позвонить маме');
  const weekly = taskTitled(s, 'Позвонить маме');
  assert.deepEqual(weekly?.recurrence?.weekdays, [2]);
  assertDue(weekly?.due, 2026, 12, 7, 9, 0);
});

// 5. Будильник естественным языком.
test('05 alarm in natural language', () => {
  const s = T.session();
  const r = say(s, 'Будильник завтра в 7:00');
  assert.equal(s.db.alarms.length, 1);
  const a = s.db.alarms[0];
  assert.deepEqual([a.hour, a.minute], [7, 0]);
  assert.ok(dueEquals(a.date, makeDue(2026, 12, 7)));
  assert.deepEqual(r.effects, [{ type: 'scheduleAlarm', alarmID: a.id }]);

  say(s, 'Будильник каждый день в 7:30');
  assert.deepEqual(s.db.alarms[1].repeatWeekdays, [1, 2, 3, 4, 5, 6, 7]);
  say(s, 'Разбуди меня по будням в 6:45');
  assert.deepEqual(s.db.alarms[2].repeatWeekdays, [2, 3, 4, 5, 6]);
  // Время уже прошло сегодня — будильник на завтра (как в «Часах»).
  say(s, 'Будильник в 8:00');
  assert.ok(dueEquals(s.db.alarms[3].date, makeDue(2026, 12, 7)));
});

// 6. Цель с несколькими подзадачами (сценарий C).
test('06 goal with subtasks', () => {
  const s = T.session();
  say(s, 'Создай цель начать снимать видео');
  say(s, 'Добавь подзадачу изучить оборудование');
  say(s, 'Добавь подзадачу подготовить сценарий');
  assert.equal(s.db.projects.length, 1);
  const p = s.db.projects[0];
  assert.equal(p.title, 'Начать снимать видео');
  assert.deepEqual(tasksIn(s.db, p.id).map((t) => t.title), ['Изучить оборудование', 'Подготовить сценарий']);
  assert.equal(progressOf(s.db, p.id).total, 2);
});

// 7. Привязка подзадачи к существующему проекту, уточнение при нескольких целях.
test('07 subtask to existing project', () => {
  const s = T.session();
  say(s, 'Создай цель развивать YouTube');
  say(s, 'Создай цель выучить испанский');
  const later = after(5 * 3600); // контекст устарел
  const r = say(s, 'Добавь подзадачу купить микрофон', later);
  assert.equal(r.kind, 'clarification');
  assert.equal(s.db.tasks.length, 0, 'Пока не выбран проект — ничего не создаётся');
  const r2 = say(s, '1', later);
  assert.equal(r2.kind, 'success');
  assert.equal(project(s.db, s.db.tasks[0].projectID)?.title, 'Развивать YouTube');
  // Явное название проекта.
  say(s, 'Добавь подзадачу купить учебник в проект испанский', later);
  assert.equal(project(s.db, taskTitled(s, 'Купить учебник')?.projectID)?.title, 'Выучить испанский');
  // Однозначная близость по смыслу.
  say(s, 'Добавь подзадачу снять ролик про канал', later);
  assert.equal(project(s.db, taskTitled(s, 'Снять ролик про канал')?.projectID)?.title, 'Развивать YouTube');
  // Контекст «туда».
  say(s, 'Создай цель бегать марафон', later);
  say(s, 'Добавь туда задачу купить кроссовки', later);
  assert.equal(project(s.db, taskTitled(s, 'Купить кроссовки')?.projectID)?.title, 'Бегать марафон');
});

// 8. Напоминание, связанное с задачей.
test('08 reminder linked to task', () => {
  const s = T.session();
  say(s, 'Создай задачу подготовить отчёт');
  say(s, 'Поставь напоминание на завтра в 18:00');
  assert.equal(s.db.tasks.length, 1, 'Напоминание стало частью задачи, а не отдельной записью');
  const t = s.db.tasks[0];
  assertDue(t.due, 2026, 12, 7, 18, 0);
  assert.deepEqual(offsets(s, t.id), [0]);
  say(s, 'Напомни про отчёт за 30 минут');
  assert.deepEqual(new Set(offsets(s, t.id)), new Set([0, 30]));
});

// 9. Будильник за пять минут до задачи (раздел 6.2).
test('09 alarm five minutes before task', () => {
  const s = T.session();
  say(s, 'Задача: Снимать видео про зарубежный YouTube. Снять первый ролик сегодня в 21:00.');
  assert.deepEqual(s.db.projects.map((p) => p.title), ['Снимать видео про зарубежный YouTube']);
  const t = taskTitled(s, 'Снять первый ролик');
  assert.ok(t);
  assert.equal(t.projectID, s.db.projects[0].id);
  assertDue(t.due, 2026, 12, 6, 21, 0);
  const r = say(s, 'Добавь подходящий будильник за 5 минут до этого');
  assert.equal(r.kind, 'success');
  const a = s.db.alarms[0];
  assert.deepEqual([a.hour, a.minute], [20, 55]);
  assert.deepEqual(a.anchor, { taskID: t.id, offsetMinutes: 5 });
  assert.deepEqual(alarmsLinkedTo(s.db, t.id).map((x) => x.id), [a.id]);
});

// 10. Изменение времени задачи переносит будильник (сценарий G).
test('10 reschedule moves alarm', () => {
  const s = scenarioD();
  const t = taskTitled(s, 'Съёмка первого ролика');
  const alarmID = s.db.alarms[0].id;
  const r = say(s, 'Перенеси первый ролик на завтра на 18:00');
  assert.equal(r.kind, 'success', r.message);
  assertDue(task(s.db, t.id)?.due, 2026, 12, 7, 18, 0);
  const a = alarm(s.db, alarmID);
  assert.deepEqual([a.hour, a.minute], [17, 55]);
  assert.ok(dueEquals(a.date, makeDue(2026, 12, 7)));
  assert.ok(a.enabled);
  assert.ok(r.effects.some((e) => e.type === 'syncTask' && e.taskID === t.id), 'Системное напоминание обновляется');
  assert.ok(r.effects.some((e) => e.type === 'scheduleAlarm' && e.alarmID === alarmID), 'Старый будильник заменяется новым');
  // «Перенеси на пятницу» сохраняет время.
  say(s, 'Перенеси съёмку на пятницу');
  assertDue(task(s.db, t.id)?.due, 2026, 12, 11, 18, 0);
});

// 11. Выполнение задачи снимает связанный будильник.
test('11 completion cancels alarm', () => {
  const s = scenarioD();
  const alarmID = s.db.alarms[0].id;
  const r = say(s, 'Я закончил съёмку первого ролика');
  assert.equal(taskTitled(s, 'Съёмка первого ролика')?.status, 'done');
  assert.equal(alarm(s.db, alarmID).enabled, false);
  assert.ok(r.effects.some((e) => e.type === 'scheduleAlarm' && e.alarmID === alarmID), 'Исполнитель отменит системный будильник');
  assert.ok(r.message.includes('будильник'));

  // Если попросили оставить — будильник остаётся.
  const s2 = scenarioD();
  say(s2, 'Готово съёмка первого ролика, будильник оставь');
  assert.ok(s2.db.alarms[0].enabled);
});

// 12. Отметка выполнения внутри приложения.
test('12 complete in app', () => {
  const s = T.session();
  say(s, 'Создай задачу купить молоко');
  say(s, 'Создай задачу вынести мусор');
  say(s, 'Покажи все незавершённые задачи');
  say(s, 'Отметь первую задачу выполненной');
  assert.equal(taskTitled(s, 'Купить молоко')?.status, 'done');
  assert.equal(taskTitled(s, 'Вынести мусор')?.status, 'notStarted');
  assert.ok(s.db.history.some((h) => h.action === 'completed'));
});

// 13. Выполнение в Apple «Напоминания» обновляет приложение, без циклов.
test('13 completed in Apple Reminders', () => {
  const s = scenarioD();
  const t = taskTitled(s, 'Съёмка первого ролика');
  // Имитация успешной записи в EventKit исполнителем.
  s.applyExternal((db) => {
    updateTask(db, t.id, T.now, (x) => {
      x.sync = { calendarItemIdentifier: 'EK-1', externalIdentifier: 'EXT-1', remoteFingerprint: SyncFingerprint.remoteOf(x), pushFingerprint: '' };
    });
  });
  const current = task(s.db, t.id);
  const unchanged = remote('EK-1', 'EXT-1', current.title, false, current.due);
  let report = emptyReport();
  s.applyExternal((db) => { report = ReminderReconciler.reconcile(db, [unchanged], T.now); });
  assert.ok(reportIsEmpty(report), 'Без внешних изменений ничего не меняется');

  const done = remote('EK-1', 'EXT-1', current.title, true, current.due);
  const effects = s.applyExternal((db) => { report = ReminderReconciler.reconcile(db, [done], T.now); });
  assert.deepEqual(report.completed, [t.id]);
  assert.equal(task(s.db, t.id)?.status, 'done');
  assert.equal(s.db.alarms[0].enabled, false, 'Будильник снят и при выполнении в «Напоминаниях»');
  assert.ok(effects.some((e) => e.type === 'scheduleAlarm' && e.alarmID === s.db.alarms[0].id));
  const p = s.db.projects[0];
  assert.equal(progressOf(s.db, p.id).done, 1);
  // Повторная сверка: состояние совпадает — ни изменений, ни обратной записи.
  const before = s.db;
  s.applyExternal((db) => { report = ReminderReconciler.reconcile(db, [done], T.now); });
  assert.ok(reportIsEmpty(report));
  assert.deepEqual(s.db, before);
  // Отпечаток для отправки совпадает — исполнитель не будет писать в EventKit повторно.
  const t2 = task(s.db, t.id);
  assert.equal(t2.sync?.pushFingerprint, SyncFingerprint.push(t2, s.db));
});

// 14. Заметки и автоматическая категоризация (сценарий E).
test('14 notes categorization', () => {
  const s = T.session();
  say(s, 'Запиши, что мне нужно изучить зарубежные YouTube-каналы и посмотреть, какие форматы сейчас популярны');
  const note = s.db.notes[0];
  assert.ok(note.title.startsWith('Изучить зарубежные YouTube-каналы'), note.title);
  const areas = note.areaIDs.map((id) => area(s.db, id)?.name).filter(Boolean);
  assert.ok(areas.includes(DefaultAreas.learning), areas.join(', '));
  const tags = note.tagIDs.map((id) => tag(s.db, id)?.name).filter(Boolean);
  assert.ok(tags.includes('YouTube'), tags.join(', '));

  say(s, 'Создай цель развивать YouTube');
  say(s, 'Идея: делать ролики с разбором интересных зарубежных каналов');
  const idea = s.db.notes.at(-1);
  assert.equal(area(s.db, idea.areaIDs[0])?.name, DefaultAreas.ideas);
  assert.deepEqual(projectsForNote(s.db, idea.id).map((p) => p.title), ['Развивать YouTube']);
  assert.equal(s.db.notes.filter((n) => n.body === idea.body).length, 1, 'Одна заметка с несколькими связями, не копии');
  assert.deepEqual(notesForProject(s.db, s.db.projects[0].id).map((n) => n.id), [idea.id]);
});

// 15. Поиск по всем сущностям.
test('15 search everywhere', () => {
  const s = T.session();
  say(s, 'Создай цель развивать YouTube');
  say(s, 'Добавь подзадачу изучить YouTube аналитику');
  say(s, 'Запиши идею: шортсы для YouTube');
  say(s, 'Будильник завтра в 7:00 YouTube стрим');
  say(s, 'Создай задачу купить хлеб');
  const r = say(s, 'Найди YouTube');
  const kinds = new Set(r.items.map((i) => i.kind));
  assert.deepEqual(kinds, new Set(['project', 'task', 'note', 'alarm']));
  assert.ok(!r.items.some((i) => titleOf(s.db, i) === 'Купить хлеб'));
  // Поиск по тегу.
  assert.ok(SearchIndex.search('#идея', s.db).length > 0);
});

// 16. Работа без интернета: вся логика локальная, без сетевых зависимостей.
test('16 offline operation', () => {
  const store = new TestJSONStore();
  const s = T.session();
  say(s, 'Создай задачу работать без сети завтра в 9:00');
  say(s, 'Запиши идею: всё хранится на устройстве');
  store.save(s.db, T.now);
  assert.ok(existsSync(store.databasePath));
  assert.equal(store.backups().length, 1, 'Ежедневная резервная копия создана локально');
});

// 17. Отказ в разрешении на синхронизацию: данные и напоминания сохраняются, используется резервный путь.
test('17 permission denied', () => {
  const s = T.session();
  assert.equal(s.db.settings.remindersSyncEnabled, false);
  say(s, 'Создай задачу снять видео сегодня в 21:00 и напомни за 30 минут');
  const t = s.db.tasks[0];
  const plan = NotificationPlan.requestsForTask(t, s.db, T.now);
  assert.equal(plan.length, 2, 'Без EventKit — локальные уведомления на 20:30 и 21:00');
  const hours = plan.filter((r) => r.trigger.type === 'once')
    .map((r) => r.trigger.components.hour * 100 + r.trigger.components.minute)
    .sort((a, b) => a - b);
  assert.deepEqual(hours, [2030, 2100]);
  say(s, 'Будильник по будням в 7:00');
  const alarmPlan = NotificationPlan.requestsForAlarm(s.db.alarms[0], s.db, T.now);
  assert.equal(alarmPlan.length, 5, 'Резервные будильники — по уведомлению на каждый будний день');
});

// 18. Повторное открытие приложения после перезапуска.
test('18 restart restores state', () => {
  const store = new TestJSONStore();
  const s = scenarioD();
  say(s, 'Запиши идею: обложки в одном стиле');
  store.save(s.db, T.now);

  const { db: loaded, outcome } = store.load(createDatabase);
  assert.deepEqual(outcome, { type: 'loaded' });
  assert.deepEqual(loaded, s.db);
  const restarted = T.session(loaded);
  say(restarted, 'Отметь съёмку первого ролика выполненной', after(60));
  assert.equal(taskTitled(restarted, 'Съёмка первого ролика')?.status, 'done');

  // Повреждённый файл — восстановление из резервной копии.
  writeFileSync(store.databasePath, '{broken');
  const { db: recovered, outcome: outcome2 } = store.load(createDatabase);
  assert.equal(recovered.tasks.length, s.db.tasks.length);
  assert.equal(outcome2.type, 'restoredFromBackup', 'Ожидалось восстановление из копии');
});

// 19. Нет дублей задач и напоминаний.
test('19 no duplicates', () => {
  const s = T.session();
  say(s, 'Создай задачу купить молоко завтра');
  const r = say(s, 'Создай задачу купить молоко завтра');
  assert.equal(r.kind, 'info');
  assert.equal(s.db.tasks.length, 1);
  assert.equal(r.effects.length, 0);

  // Сбой между записью в EventKit и сохранением связи: запись в «Напоминаниях» связывается, а не импортируется второй раз.
  const t = s.db.tasks[0];
  const rem = remote('EK-9', null, t.title, false, t.due);
  let report = emptyReport();
  s.applyExternal((db) => { report = ReminderReconciler.reconcile(db, [rem], T.now); });
  assert.deepEqual(report.relinked, [t.id]);
  assert.equal(s.db.tasks.length, 1);
  // Новая запись, созданная в «Напоминаниях», импортируется один раз.
  const external = remote('EK-10', null, 'Записаться к врачу', false, null);
  s.applyExternal((db) => { report = ReminderReconciler.reconcile(db, [rem, external], T.now); });
  s.applyExternal((db) => { report = ReminderReconciler.reconcile(db, [rem, external], T.now); });
  assert.equal(s.db.tasks.filter((x) => x.title === 'Записаться к врачу').length, 1);
  // Будильник не дублируется.
  say(s, 'Будильник завтра в 7:00');
  say(s, 'Будильник завтра в 7:00');
  assert.equal(s.db.alarms.length, 1);
});

// 20. Неоднозначные даты и время.
test('20 ambiguous date and time', () => {
  const s = T.session();
  // Время уже прошло — вопрос, а не молчаливый перенос.
  const r = say(s, 'Напомни в 9:00 полить цветы');
  assert.equal(r.kind, 'clarification');
  assert.equal(s.db.tasks.length, 0);
  say(s, 'да');
  assertDue(taskTitled(s, 'Полить цветы')?.due, 2026, 12, 7, 9, 0);

  // «В 5» ночью — 05:00 или 17:00?
  const night = T.date(2026, 12, 6, 3, 0);
  const r2 = say(s, 'Напомни в 5 позвонить брату', night);
  assert.equal(r2.kind, 'clarification');
  assert.deepEqual(r2.options.map((o) => o.label), ['05:00', '17:00']);
  say(s, '17:00', night);
  assertDue(taskTitled(s, 'Позвонить брату')?.due, 2026, 12, 6, 17, 0);

  // Днём «в 8» — ближайшие 20:00 (08:00 уже прошло).
  say(s, 'Напомни в 8 выключить духовку');
  assertDue(taskTitled(s, 'Выключить духовку')?.due, 2026, 12, 6, 20, 0);

  // Несуществующая дата — ошибка, ничего не создано.
  const r3 = say(s, 'Создай задачу сдать отчёт 31 февраля');
  assert.equal(r3.kind, 'error');
  assert.equal(taskTitled(s, 'Сдать отчёт'), null);
});

// MARK: - Сценарии A–G

test('scenario A: reminder', () => {
  const s = T.session();
  const r = say(s, 'Напомни завтра в 10:00 позвонить');
  assert.equal(r.kind, 'success');
  assert.deepEqual(r.effects, [{ type: 'syncTask', taskID: s.db.tasks[0].id }]);
});

test('scenario B: task without date', () => {
  const s = T.session();
  const r = say(s, 'Создай задачу изучать монтаж');
  assert.equal(s.db.tasks[0].due, null);
  assert.equal(s.db.tasks[0].title, 'Изучать монтаж');
  // Задача без срока тоже уходит в «Напоминания» (запись без даты).
  assert.deepEqual(r.effects, [{ type: 'syncTask', taskID: s.db.tasks[0].id }]);
});

test('scenario C: project with subtasks', () => {
  const s = T.session();
  assert.equal(say(s, 'Создай цель начать снимать видео').kind, 'success');
  assert.equal(say(s, 'Добавь подзадачу изучить оборудование').kind, 'success');
  assert.equal(say(s, 'Добавь подзадачу подготовить сценарий').kind, 'success');
  assert.equal(s.db.projects.length, 1);
  const p = s.db.projects[0];
  const stages = tasksIn(s.db, p.id).map((t) => t.title);
  assert.deepEqual(new Set(stages), new Set(['Изучить оборудование', 'Подготовить сценарий']));
  assert.equal(progressOf(s.db, p.id).total, 2);
});

test('scenario D: subtask with reminder and alarm', () => {
  const s = scenarioD();
  const t = taskTitled(s, 'Съёмка первого ролика');
  assert.ok(t);
  assert.equal(project(s.db, t.projectID)?.title, 'Развивать YouTube');
  assertDue(t.due, 2026, 12, 6, 21, 0);
  assert.deepEqual(offsets(s, t.id), [0]);
  assert.equal(s.db.alarms.length, 1);
  assert.deepEqual([s.db.alarms[0].hour, s.db.alarms[0].minute], [20, 55]);
});

test('scenario E: idea', () => {
  const s = T.session();
  say(s, 'Создай цель развивать YouTube');
  const r = say(s, 'Запиши идею: сделать канал с разбором зарубежных YouTube-каналов');
  const note = s.db.notes[0];
  assert.equal(area(s.db, note.areaIDs[0])?.name, DefaultAreas.ideas);
  assert.ok(projectsForNote(s.db, note.id).length > 0);
  assert.ok(r.message.includes('Связана с целью'));
});

test('scenario F: completion', () => {
  const s = scenarioD();
  say(s, 'Добавь подзадачу смонтировать видео');
  say(s, 'Я закончил съёмку первого ролика');
  const p = s.db.projects[0];
  assert.equal(progressOf(s.db, p.id).done, 1);
  assert.ok(s.db.history.some((h) => h.action === 'completed' && h.summary.includes('Съёмка первого ролика')));
  const r = say(s, 'Закончил монтаж');
  assert.equal(taskTitled(s, 'Смонтировать видео')?.status, 'done');
  assert.equal(r.kind, 'clarification', 'Все этапы выполнены — предложить завершить цель');
  assert.equal(s.db.projects[0].status, 'active', 'Крупная цель не завершается без подтверждения');
  say(s, 'да');
  assert.equal(s.db.projects[0].status, 'completed');
});

test('scenario G: reschedule', () => {
  const s = scenarioD();
  const oldAlarm = s.db.alarms[0];
  const r = say(s, 'Перенеси первый ролик на завтра на 18:00');
  assert.ok(r.message.includes('17:55'), r.message);
  assert.equal(s.db.alarms.length, 1, 'Старый будильник заменён, а не продублирован');
  assert.equal(s.db.alarms[0].id, oldAlarm.id);
});
