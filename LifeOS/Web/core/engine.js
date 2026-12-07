// Порт Engine/CommandEngine.swift и Engine/CommandEngine+Operations.swift:
// исполнение структурированных команд над базой. Внешние действия вычисляются отдельно (EffectPlanner).

import { toDate, ms } from './util.js';
import { TextNormalizer, Stemmer, Rx, trimWS, trimSpaces } from './text.js';
import { startOfDay, addDays, addMinutes, weekdayOf } from './calendar.js';
import {
  ref, isOpenStatus, statusTitle, makeDue, dueFromDate, dueHasTime, dueToDate, dueStartOfDay, dueWithTime,
  dueEquals, isSameDay, recurrenceMatches, makeTask, makeProject, makeNote, makeAlarm, makeAlert, alarmIsRepeating,
  alarmNextFireDate,
} from './model.js';
import {
  task as taskByID, project as projectByID, note as noteByID, alarm as alarmByID, area as areaByID, tag as tagByID,
  record, updateTask, updateProject, updateNote, updateAlarm, link as linkRefs, tagID, deleteTask as dbDeleteTask,
  openTasks, activeProjects, tasksIn, alertsFor, alarmsAnchoredTo, projectsForNote, progressOf, tasksDueOn,
  overdueTasks, todayTasks, scheduledTasks, taskOrder,
} from './db.js';
import {
  setDue, completeTask, setStatus, deleteProject, deleteNote, deleteAlarm, addAnchoredAlarm,
} from './operations.js';
import { Fmt } from './format.js';
import { DateTimeExtractor, scheduleIsEmpty } from './datetime.js';
import { createCommand, cloneCommand, makeOption } from './command.js';
import { CommandParser } from './parser.js';
import { Classifier } from './classifier.js';
import { Resolver } from './resolver.js';
import { searchIndex } from './search.js';
import { makeResult, CommandResult, contextIsFresh } from './effects.js';

const info = CommandResult.info;
const error = CommandResult.error;

// MARK: - Вход

/**
 * Исполняет команду: меняет `db` и `ctx` на месте, возвращает CommandResult.
 */
export function execute(cmd, db, ctx, nowArg) {
  const now = toDate(nowArg);
  let result;
  switch (cmd.intent) {
    case 'createTask':
    case 'createSubtask': result = createTask(cmd, 'task', db, ctx, now); break;
    case 'createReminder': result = createTask(cmd, 'reminder', db, ctx, now); break;
    case 'addSubtasks': result = addSubtasks(cmd, db, ctx, now); break;
    case 'createProject': result = createProject(cmd, db, ctx, now); break;
    case 'createNote': result = createNote(cmd, false, db, ctx, now); break;
    case 'createInbox': result = createNote(cmd, true, db, ctx, now); break;
    case 'createAlarm': result = createAlarm(cmd, db, ctx, now); break;
    case 'addReminderToTask': result = addReminder(cmd, db, ctx, now); break;
    case 'complete': result = complete(cmd, db, ctx, now); break;
    case 'start': result = changeStatus(cmd, 'inProgress', db, ctx, now); break;
    case 'reschedule': result = reschedule(cmd, false, db, ctx, now); break;
    case 'postpone': result = reschedule(cmd, true, db, ctx, now); break;
    case 'cancel': result = cancel(cmd, db, ctx, now); break;
    case 'delete': result = remove(cmd, db, ctx, now); break;
    case 'rename': result = rename(cmd, db, ctx, now); break;
    case 'disableAlarm': result = toggleAlarm(cmd, false, db, ctx, now); break;
    case 'enableAlarm': result = toggleAlarm(cmd, true, db, ctx, now); break;
    case 'link': result = link(cmd, db, ctx, now); break;
    case 'move': result = move(cmd, db, ctx, now); break;
    case 'extractTasks': result = extractTasks(cmd, db, ctx, now); break;
    case 'breakdown': result = breakdown(cmd, db, ctx, now); break;
    case 'completeProject': result = completeProject(cmd, db, ctx, now); break;
    case 'query': result = query(cmd, db, ctx, now); break;
    case 'search': result = search(cmd, db, ctx, now); break;
    default: result = info('Не понял команду. Попробуй, например: «Напомни завтра в 10:00 позвонить».');
  }
  result.command = cmd;
  if (result.kind !== 'clarification') ctx.lastActionAt = ms(now);
  if (result.kind === 'clarification' && result.options.length > 0) {
    ctx.pending = { type: 'choice', question: result.message, options: result.options };
  }
  return result;
}

// MARK: - Уточнения

function ask(question, options) {
  return makeResult('clarification', question, { options });
}

function askText(question, cmd, ctx) {
  ctx.pending = { type: 'awaitingTitle', question, command: cmd };
  return makeResult('clarification', question);
}

// MARK: - Дата

/**
 * Превращает распознанные фрагменты в конкретную дату. Никогда не придумывает дату.
 * Возвращает `{type:'none'}`, `{type:'due', due, recurrence}`, `{type:'ask', result}` или `{type:'invalid', message}`.
 */
function resolveDue(cmd, forAlarm, now) {
  if (cmd.resolvedDue) return { type: 'due', due: cmd.resolvedDue, recurrence: cmd.schedule.recurrence };
  const s = cmd.schedule;
  if (s.invalidReason) return { type: 'invalid', message: s.invalidReason + '. Уточни, пожалуйста.' };
  const today = dueFromDate(now, false);
  const tomorrow = dueFromDate(addDays(startOfDay(now), 1), false);

  const option = (label, due) => {
    const c = cloneCommand(cmd);
    c.resolvedDue = due;
    c.dueConfirmed = true;
    return makeOption(label, c);
  };

  if (s.recurrence) {
    const rule = s.recurrence;
    const anchor = s.date ?? today;
    let first = anchor;
    let dayDate = dueStartOfDay(anchor);
    for (let i = 0; i < 400; i++) {
      const candidate = dueWithTime(dueFromDate(dayDate, false), s.hour, s.minute);
      const okDay = recurrenceMatches(rule, dayDate, anchor);
      const notPast = !dueHasTime(candidate) ? dayDate >= startOfDay(now) : dueToDate(candidate) > now;
      if (okDay && notPast) {
        first = candidate;
        break;
      }
      dayDate = addDays(dayDate, 1);
    }
    const r = { ...rule, weekdays: [...rule.weekdays] };
    if (r.frequency === 'weekly' && r.weekdays.length === 0) {
      r.weekdays = [weekdayOf(dueStartOfDay(first))];
    }
    return { type: 'due', due: first, recurrence: r };
  }

  if (s.hour === null || s.hour === undefined) {
    if (s.date) return { type: 'due', due: s.date, recurrence: null };
    return { type: 'none' };
  }
  let hour = s.hour;
  const minute = s.minute ?? 0;
  if (s.isExactRelative && s.date) return { type: 'due', due: dueWithTime(s.date, hour, minute), recurrence: null };

  const baseDay = s.date ?? today;
  if (s.hourIsBare && !forAlarm && !cmd.dueConfirmed) {
    if (hour >= 1 && hour <= 6) {
      const am = dueWithTime(baseDay, hour, minute);
      const pm = dueWithTime(baseDay, hour + 12, minute);
      let options = [];
      if (dueToDate(am) > now || s.date) options.push(option(Fmt.time(hour, minute), am));
      if (dueToDate(pm) > now) options.push(option(Fmt.time(hour + 12, minute), pm));
      if (options.length === 0) {
        options = [
          option(`Завтра в ${Fmt.time(hour, minute)}`, dueWithTime(tomorrow, hour, minute)),
          option(`Завтра в ${Fmt.time(hour + 12, minute)}`, dueWithTime(tomorrow, hour + 12, minute)),
        ];
      }
      if (options.length === 1 && options[0].command?.resolvedDue) {
        return { type: 'due', due: options[0].command.resolvedDue, recurrence: null };
      }
      return { type: 'ask', result: ask(`«В ${hour}» — это ${Fmt.time(hour, minute)} или ${Fmt.time(hour + 12, minute)}?`, options) };
    }
    if (hour >= 7 && hour <= 11 && !s.date) {
      const am = dueToDate(dueWithTime(today, hour, minute));
      const pm = dueToDate(dueWithTime(today, hour + 12, minute));
      if (am <= now && pm > now) hour += 12;
    }
  }
  if (s.partOfDay && s.hourIsBare && !forAlarm) {
    hour = DateTimeExtractor.convert(hour, s.partOfDay);
  }

  const candidate = dueWithTime(baseDay, hour, minute);
  if (dueToDate(candidate) > now) return { type: 'due', due: candidate, recurrence: null };
  if (forAlarm) {
    if (!s.date) return { type: 'due', due: dueWithTime(tomorrow, hour, minute), recurrence: null };
    return { type: 'invalid', message: `Время ${Fmt.time(hour, minute)} ${Fmt.day(baseDay, now)} уже прошло.` };
  }
  if (cmd.dueConfirmed) return { type: 'due', due: candidate, recurrence: null };
  const tomorrowDue = dueWithTime(tomorrow, hour, minute);
  const question = !s.date || isSameDay(baseDay, today)
    ? `Время ${Fmt.time(hour, minute)} сегодня уже прошло. Поставить на завтра?`
    : `Дата ${Fmt.due(candidate, now)} уже в прошлом. Поставить на завтра?`;
  return {
    type: 'ask',
    result: ask(question, [
      option(`Да, на завтра в ${Fmt.time(hour, minute)}`, tomorrowDue),
      makeOption('Отмена', null),
    ]),
  };
}

// MARK: - Поиск проекта

function contextProject(ctx, db, now) {
  const f = ctx.focused;
  if (f) {
    if (f.kind === 'project') {
      const p = projectByID(db, f.id);
      if (p) return p;
    }
    if (f.kind === 'task') {
      const p = projectByID(db, taskByID(db, f.id)?.projectID);
      if (p) return p;
    }
  }
  if (!contextIsFresh(ctx, now)) return null;
  const p = projectByID(db, ctx.lastProjectID);
  if (p && p.status === 'active') return p;
  return null;
}

function contextTask(ctx, db, now) {
  const f = ctx.focused;
  if (f && f.kind === 'task') {
    const t = taskByID(db, f.id);
    if (t) return t;
  }
  if (!contextIsFresh(ctx, now)) return null;
  return taskByID(db, ctx.lastTaskID);
}

/** `{type:'project', project}`, `{type:'parentTask', task}`, `{type:'none'}`, `{type:'ask', result}`. */
function resolveProject(cmd, title, db, ctx, now) {
  if (cmd.skipProject) return { type: 'none' };
  if (cmd.projectRef) {
    const p = projectByID(db, cmd.projectRef);
    if (p) return { type: 'project', project: p };
  }
  if (cmd.projectText !== null && cmd.projectText !== undefined) {
    const name = cmd.projectText;
    const res = Resolver.best(name, db.projects.filter((p) => p.status === 'active'), (p) => p.title);
    switch (res.type) {
      case 'found': return { type: 'project', project: res.value };
      case 'ambiguous':
        return {
          type: 'ask',
          result: ask('Какая цель имеется в виду?', res.list.map((p) => {
            const c = cloneCommand(cmd);
            c.projectRef = p.id;
            c.projectText = null;
            return makeOption(p.title, c);
          })),
        };
      default: {
        if (cmd.createMissingProject) {
          return { type: 'project', project: makeProjectIn(name, db, now) };
        }
        const create = cloneCommand(cmd);
        create.createMissingProject = true;
        const without = cloneCommand(cmd);
        without.skipProject = true;
        without.projectText = null;
        return {
          type: 'ask',
          result: ask(`Не нашёл цель «${name}». Создать её?`, [
            makeOption(`Создать цель «${name}»`, create),
            makeOption('Без цели', without),
          ]),
        };
      }
    }
  }
  if (!(cmd.projectFromContext || cmd.explicitSubtask || cmd.intent === 'createSubtask' || cmd.intent === 'addSubtasks')) {
    const p = contextProject(ctx, db, now);
    if (p && ctx.focused?.kind === 'project') return { type: 'project', project: p };
    return { type: 'none' };
  }
  const f = ctx.focused;
  if (f && f.kind === 'project') {
    const p = projectByID(db, f.id);
    if (p) return { type: 'project', project: p };
  }
  if (cmd.explicitSubtask && !cmd.projectFromContext && f && f.kind === 'task') {
    const t = taskByID(db, f.id);
    if (t) return { type: 'parentTask', task: t };
  }
  const active = activeProjects(db);
  // Явный указатель («туда», «к проекту») — контекст важнее смысла; иначе сначала смысловое совпадение.
  if (cmd.projectFromContext) {
    const p = contextProject(ctx, db, now);
    if (p) return { type: 'project', project: p };
  }
  if (active.length > 1) {
    const best = Classifier.bestProject(title, db, 1);
    if (best) return { type: 'project', project: best };
  }
  const cp = contextProject(ctx, db, now);
  if (cp) return { type: 'project', project: cp };
  if (active.length === 1) return { type: 'project', project: active[0] };
  if (active.length === 0) {
    if (cmd.explicitSubtask) {
      const t = contextTask(ctx, db, now);
      if (t) return { type: 'parentTask', task: t };
    }
    return { type: 'none' };
  }
  const options = active.map((p) => {
    const c = cloneCommand(cmd);
    c.projectRef = p.id;
    return makeOption(p.title, c);
  });
  const without = cloneCommand(cmd);
  without.skipProject = true;
  options.push(makeOption('Без цели', without));
  return { type: 'ask', result: ask(`К какой цели добавить «${title}»?`, options) };
}

function makeProjectIn(title, db, now) {
  const areaID = Classifier.primaryArea(title, db);
  const p = makeProject({ title, kind: 'goal', areaID, createdAt: now });
  db.projects.push(p);
  record(db, ref('project', p.id), 'created', `Создана цель «${title}»`, now);
  return p;
}

// MARK: - Создание задачи / напоминания

function createTask(cmd, kind, db, ctx, now) {
  const title = cmd.title;
  if (!title) {
    let q;
    if (kind === 'reminder') q = 'О чём напомнить?';
    else if (cmd.intent === 'createSubtask') q = 'Как назвать подзадачу?';
    else q = 'Как назвать задачу?';
    return askText(q, cmd, ctx);
  }

  // Дата.
  let due = null;
  let recurrence = null;
  const dr = resolveDue(cmd, false, now);
  switch (dr.type) {
    case 'due': due = dr.due; recurrence = dr.recurrence ?? null; break;
    case 'ask': return dr.result;
    case 'invalid': return error(dr.message);
    default: break;
  }

  // Проект / родительская задача.
  let projectID = null;
  let parentID = null;
  const pr = resolveProject(cmd, title, db, ctx, now);
  switch (pr.type) {
    case 'project': projectID = pr.project.id; break;
    case 'parentTask': parentID = pr.task.id; projectID = pr.task.projectID ?? null; break;
    case 'ask': return pr.result;
    default: break;
  }

  // Защита от дублей.
  const key = TextNormalizer.normalize(title);
  const existing = db.tasks.find((t) => isOpenStatus(t.status) && TextNormalizer.normalize(t.title) === key
    && dueEquals(t.due, due) && (t.projectID ?? null) === projectID && (t.parentID ?? null) === parentID);
  if (existing) {
    ctx.lastTaskID = existing.id;
    return info(`Такая задача уже есть: «${existing.title}». Дубликат не создан.`, [ref('task', existing.id)]);
  }

  const areaID = projectByID(db, projectID)?.areaID ?? Classifier.primaryArea(title, db);
  const t = makeTask({ title, kind, projectID, parentID, areaID, due, recurrence, createdAt: now });
  t.tagIDs = Classifier.tags(title).slice(0, 3).map((name) => tagID(db, name));
  db.tasks.push(t);
  record(db, ref('task', t.id), 'created', (kind === 'reminder' ? 'Создано напоминание «' : 'Создана задача «') + title + '»', now);

  const parts = [];
  const noun = kind === 'reminder' ? 'Создано напоминание' : (projectID !== null || parentID !== null ? 'Создана подзадача' : 'Создана задача');
  parts.push(`${noun} «${title}».`);
  if (due) {
    if (dueHasTime(due)) {
      db.reminders.push(makeAlert({ taskID: t.id, offsetMinutes: 0, createdAt: now }));
      parts.push(kind === 'reminder'
        ? `Когда — ${Fmt.due(due, now)}.`
        : `Срок — ${Fmt.day(due, now)}. Напоминание — ${Fmt.time(due.hour, due.minute ?? 0)}.`);
    } else {
      parts.push(`Срок — ${Fmt.day(due, now)}, без времени.`);
    }
  } else if (kind === 'task') {
    parts.push('Без срока.');
  }
  if (recurrence) parts.push(`Повтор — ${Fmt.recurrence(recurrence)}.`);
  if (cmd.reminderOffset !== null && cmd.reminderOffset !== undefined) {
    const offset = cmd.reminderOffset;
    if (dueHasTime(due)) {
      db.reminders.push(makeAlert({ taskID: t.id, offsetMinutes: offset, createdAt: now }));
      parts.push(`Ещё напоминание — за ${Fmt.offset(offset)}.`);
    } else {
      parts.push(`Напоминание «за ${Fmt.offset(offset)}» не добавлено: у задачи нет времени.`);
    }
  }
  if (cmd.alarmOffset !== null && cmd.alarmOffset !== undefined) {
    const res = addAnchoredAlarm(db, t.id, cmd.alarmOffset, now);
    if (res.ok) {
      ctx.lastAlarmID = res.alarm.id;
      parts.push(`Будильник — ${Fmt.time(res.alarm.hour, res.alarm.minute)}.`);
    } else {
      parts.push(res.message);
    }
  }
  const p = projectByID(db, projectID);
  const parent = taskByID(db, parentID);
  if (p) {
    parts.push(`Связано с целью «${p.title}».`);
    ctx.lastProjectID = p.id;
  } else if (parent) {
    parts.push(`Входит в задачу «${parent.title}».`);
  }
  ctx.lastTaskID = t.id;
  return makeResult('success', parts.join(' '), { items: [ref('task', t.id)] });
}

function addSubtasks(cmd, db, ctx, now) {
  if (cmd.items.length === 0) return askText('Перечисли этапы через запятую.', cmd, ctx);
  let projectID = null;
  let parentID = null;
  const pr = resolveProject(cmd, cmd.items.join(' '), db, ctx, now);
  switch (pr.type) {
    case 'project': projectID = pr.project.id; break;
    case 'parentTask': parentID = pr.task.id; projectID = pr.task.projectID ?? null; break;
    case 'ask': return pr.result;
    default: break;
  }
  const created = [];
  for (const item of cmd.items) {
    const key = TextNormalizer.normalize(item);
    if (db.tasks.some((t) => (t.projectID ?? null) === projectID && (t.parentID ?? null) === parentID
      && TextNormalizer.normalize(t.title) === key && t.status !== 'cancelled')) continue;
    const t = makeTask({
      title: item, projectID, parentID,
      areaID: projectByID(db, projectID)?.areaID ?? Classifier.primaryArea(item, db), createdAt: now,
    });
    db.tasks.push(t);
    record(db, ref('task', t.id), 'created', `Создан этап «${item}»`, now);
    created.push(ref('task', t.id));
    ctx.lastTaskID = t.id;
  }
  const p = projectByID(db, projectID);
  const parent = taskByID(db, parentID);
  const owner = p ? `цель «${p.title}»` : (parent ? `задачу «${parent.title}»` : 'задачи');
  if (projectID !== null) ctx.lastProjectID = projectID;
  if (created.length === 0) return info('Все эти этапы уже есть.');
  return makeResult('success', `В ${owner} добавлено: ${Fmt.count(created.length, 'этап', 'этапа', 'этапов')}.`, { items: created });
}

// MARK: - Цель

function createProject(cmd, db, ctx, now) {
  const title = cmd.title;
  if (!title) return askText('Как назвать цель?', cmd, ctx);
  const key = TextNormalizer.normalize(title);
  const existing = db.projects.find((p) => p.status === 'active' && TextNormalizer.normalize(p.title) === key);
  if (existing) {
    ctx.lastProjectID = existing.id;
    return info(`Цель «${existing.title}» уже есть.`, [ref('project', existing.id)]);
  }
  const p = makeProjectIn(title, db, now);
  let kind = p.kind;
  if (cmd.targetKind === 'project') {
    updateProject(db, p.id, now, (x) => { x.kind = 'project'; });
    kind = 'project';
  }
  if (cmd.schedule.date) {
    const date = cmd.schedule.date;
    updateProject(db, p.id, now, (x) => { x.targetDate = date; });
  }
  ctx.lastProjectID = p.id;
  ctx.lastTaskID = null;
  let msg = `${kind === 'project' ? 'Проект' : 'Цель'} «${title}» создан${kind === 'project' ? '' : 'а'}.`;
  const a = areaByID(db, p.areaID);
  if (a) msg += ` Направление — ${a.name}.`;
  if (cmd.schedule.date) msg += ` Срок — ${Fmt.day(cmd.schedule.date, now)}.`;
  msg += ' Добавляй этапы: «добавь подзадачу …».';
  return makeResult('success', msg, { items: [ref('project', p.id)] });
}

// MARK: - Заметка

function createNote(cmd, inbox, db, ctx, now) {
  const body = cmd.body;
  if (!body) return askText(inbox ? 'Что добавить во «Входящие»?' : 'Что записать?', cmd, ctx);
  const title = cmd.title ?? CommandParser.shortTitle(body);
  const dup = db.notes.find((n) => TextNormalizer.normalize(n.body) === TextNormalizer.normalize(body) && ms(now) - n.createdAt < 600000);
  if (dup) {
    ctx.lastNoteID = dup.id;
    return info(`Эта заметка уже сохранена: «${dup.title}».`, [ref('note', dup.id)]);
  }
  const n = makeNote({ title, body, isInbox: inbox, createdAt: now });
  if (!inbox) {
    n.areaIDs = Classifier.areas(body, db, { isIdea: cmd.isIdea });
    n.tagIDs = Classifier.tags(body, { isIdea: cmd.isIdea }).map((name) => tagID(db, name));
  }
  db.notes.push(n);
  record(db, ref('note', n.id), 'created', inbox ? `Во «Входящие»: «${title}»` : `Создана заметка «${title}»`, now);
  ctx.lastNoteID = n.id;
  if (inbox) {
    return makeResult('success', `Добавлено во «Входящие»: «${title}».`, { items: [ref('note', n.id)] });
  }
  const parts = [`Заметка «${title}» сохранена.`];
  const areaNames = n.areaIDs.map((id) => areaByID(db, id)?.name).filter((x) => x);
  if (areaNames.length > 0) parts.push(`Направление — ${areaNames.join(', ')}.`);
  const tagNames = n.tagIDs.map((id) => tagByID(db, id)?.name).filter((x) => x);
  if (tagNames.length > 0) parts.push(`Теги: ${tagNames.map((t) => '#' + t).join(' ')}.`);
  // Связь с проектом: открытый проект или совпадение по смыслу.
  let p = null;
  if (ctx.focused && ctx.focused.kind === 'project') p = projectByID(db, ctx.focused.id);
  if (!p) p = Classifier.bestProject(body, db);
  if (p) {
    linkRefs(db, ref('note', n.id), ref('project', p.id), 'noteProject', now);
    record(db, ref('note', n.id), 'linked', `Заметка «${title}» связана с целью «${p.title}»`, now);
    parts.push(`Связана с целью «${p.title}».`);
  }
  return makeResult('success', parts.join(' '), { items: [ref('note', n.id)] });
}

// MARK: - Будильник

function createAlarm(cmd, db, ctx, now) {
  if (cmd.alarmOffset !== null && cmd.alarmOffset !== undefined) {
    const offset = cmd.alarmOffset;
    const res = findTask(cmd, db, ctx, now, false, true);
    if (res.found) {
      const t = res.found;
      const r = addAnchoredAlarm(db, t.id, offset, now);
      if (r.ok) {
        ctx.lastAlarmID = r.alarm.id;
        ctx.lastTaskID = t.id;
        return makeResult('success',
          `Будильник — ${Fmt.alarm(r.alarm, now)}, за ${Fmt.offset(offset)} до «${t.title}». Связан с задачей.`,
          { items: [ref('alarm', r.alarm.id)] });
      }
      return r.error === 'noTask' ? error(r.message) : (r.error === 'duplicate' ? info(r.message) : error(r.message));
    }
    if (res.ask) return res.ask;
    return error(res.none ?? 'Не понял, до какой задачи поставить будильник.');
  }
  let due = null;
  let recurrence = null;
  const dr = resolveDue(cmd, true, now);
  switch (dr.type) {
    case 'none': return askText('На какое время поставить будильник?', cmd, ctx);
    case 'due': due = dr.due; recurrence = dr.recurrence ?? null; break;
    case 'ask': return dr.result;
    case 'invalid': return error(dr.message);
    default: break;
  }
  const fire = due;
  if (!fire || !dueHasTime(fire)) return askText('На какое время поставить будильник?', cmd, ctx);
  const hour = fire.hour;
  let weekdays = [];
  if (recurrence) {
    switch (recurrence.frequency) {
      case 'daily': weekdays = [1, 2, 3, 4, 5, 6, 7]; break;
      case 'weekly': weekdays = recurrence.weekdays.length === 0 ? [weekdayOf(dueStartOfDay(fire))] : recurrence.weekdays; break;
      default:
        return error('Будильник может повторяться по дням недели. Для ежемесячных событий используй напоминание.');
    }
  }
  const minute = fire.minute ?? 0;
  const sortedWD = [...weekdays].sort((a, b) => a - b);
  const day = makeDue(fire.year, fire.month, fire.day);
  const dup = db.alarms.find((a) => a.enabled && a.hour === hour && a.minute === minute
    && a.repeatWeekdays.length === sortedWD.length && a.repeatWeekdays.every((w, i) => w === sortedWD[i])
    && (weekdays.length === 0 ? dueEquals(a.date, day) : true));
  if (dup) return info(`Такой будильник уже есть — ${Fmt.alarm(dup, now)}.`, [ref('alarm', dup.id)]);
  const a = makeAlarm({
    label: cmd.title ?? 'Будильник', hour, minute,
    date: weekdays.length === 0 ? fire : null, repeatWeekdays: weekdays, createdAt: now,
  });
  db.alarms.push(a);
  record(db, ref('alarm', a.id), 'created', `Будильник ${Fmt.alarm(a, now)}`, now);
  ctx.lastAlarmID = a.id;
  return makeResult('success', `Будильник — ${Fmt.alarm(a, now)}.`, { items: [ref('alarm', a.id)] });
}

// MARK: - Напоминание к существующей задаче

function addReminder(cmd, db, ctx, now) {
  const res = findTask(cmd, db, ctx, now, false, cmd.reminderOffset !== null && cmd.reminderOffset !== undefined);
  if (res.ask) return res.ask;
  if (!res.found) {
    if (cmd.title === null && cmd.targetText === null) {
      const c = cloneCommand(cmd);
      c.intent = 'createReminder';
      c.refersToContext = false;
      return askText('О чём напомнить?', c, ctx);
    }
    const c = cloneCommand(cmd);
    c.intent = 'createReminder';
    if (c.title === null) c.title = c.targetText !== null ? TextNormalizer.cleanTitle(c.targetText) : null;
    return createTask(c, 'reminder', db, ctx, now);
  }
  const t = res.found;
  const title = t.title;
  const originalDue = t.due;
  let parts = [];
  if (!scheduleIsEmpty(cmd.schedule) || cmd.resolvedDue) {
    const merged = cloneCommand(cmd);
    merged.schedule = mergeSchedule(cmd.schedule, originalDue);
    const dr = resolveDue(merged, false, now);
    switch (dr.type) {
      case 'due': {
        parts = parts.concat(setDue(db, t.id, dr.due, now));
        if (dr.recurrence) {
          const r = dr.recurrence;
          updateTask(db, t.id, now, (x) => { x.recurrence = r; });
        }
        parts.unshift(`Напоминание для «${title}» — ${Fmt.due(dr.due, now)}.`);
        break;
      }
      case 'ask': return dr.result;
      case 'invalid': return error(dr.message);
      default: break;
    }
  }
  if (cmd.reminderOffset !== null && cmd.reminderOffset !== undefined) {
    const offset = cmd.reminderOffset;
    const due = taskByID(db, t.id)?.due;
    if (!due || !dueHasTime(due)) {
      return error(`У задачи «${title}» нет времени — не от чего отсчитать «за ${Fmt.offset(offset)}». Скажи, например: «перенеси ${title.toLowerCase()} на завтра в 18:00».`);
    }
    if (!db.reminders.some((a) => a.taskID === t.id && a.offsetMinutes === offset)) {
      db.reminders.push(makeAlert({ taskID: t.id, offsetMinutes: offset, createdAt: now }));
      updateTask(db, t.id, now, () => {});
      record(db, ref('task', t.id), 'updated', `Напоминание за ${Fmt.offset(offset)} до «${title}»`, now);
    }
    const fire = addMinutes(dueToDate(due), -offset);
    parts.push(`Напоминание за ${Fmt.offset(offset)} до «${title}» — в ${Fmt.time(fire)}.`);
  }
  if (parts.length === 0) {
    if (originalDue && dueHasTime(originalDue)) {
      if (!db.reminders.some((a) => a.taskID === t.id && a.offsetMinutes === 0)) {
        db.reminders.push(makeAlert({ taskID: t.id, offsetMinutes: 0, createdAt: now }));
        updateTask(db, t.id, now, () => {});
      }
      parts.push(`Напоминание для «${title}» — ${Fmt.due(originalDue, now)}.`);
    } else {
      const c = cloneCommand(cmd);
      c.targetRef = ref('task', t.id);
      c.raw = 'напомни об этом';
      ctx.lastTaskID = t.id;
      return askText(`Когда напомнить о «${title}»?`, c, ctx);
    }
  }
  ctx.lastTaskID = t.id;
  return makeResult('success', parts.join(' '), { items: [ref('task', t.id)] });
}

/** Дополняет новую дату/время данными задачи: «перенеси на пятницу» сохраняет время, «на 18:00» — день. */
function mergeSchedule(s, current) {
  const r = { ...s, fragments: [...s.fragments] };
  if (!current) return r;
  if (r.isExactRelative || r.recurrence) return r;
  if (!r.date && r.hour !== null && r.hour !== undefined) r.date = makeDue(current.year, current.month, current.day);
  if ((r.hour === null || r.hour === undefined) && r.date && current.hour !== null && current.hour !== undefined) {
    r.hour = current.hour;
    r.minute = current.minute;
    r.hourIsBare = false;
  }
  return r;
}

// MARK: - Поиск задачи (результат: {found} | {ask} | {none: message|null})

function taskLabel(t, db, now) {
  let label = t.title;
  if (t.due) label += ' — ' + Fmt.shortDate(t.due, now);
  else {
    const p = projectByID(db, t.projectID);
    if (p) label += ' — ' + p.title;
  }
  if (!isOpenStatus(t.status)) label += ` (${statusTitle(t.status).toLowerCase()})`;
  return label;
}

function findTask(cmd, db, ctx, now, includeDone, preferTimed = false, reminderLike = false) {
  if (cmd.targetRef && cmd.targetRef.kind === 'task') {
    const t = taskByID(db, cmd.targetRef.id);
    return t ? { found: t } : { none: 'Задача не найдена — возможно, она удалена.' };
  }
  let pool = db.tasks.filter((t) => (includeDone ? t.status !== 'cancelled' || cmd.intent === 'delete' : isOpenStatus(t.status)));
  if (reminderLike || cmd.targetKind === 'reminder') {
    const filtered = pool.filter((t) => t.kind === 'reminder' || t.due || alertsFor(db, t.id).length > 0);
    if (filtered.length > 0) pool = filtered;
  }
  if (cmd.ordinal !== null && cmd.ordinal !== undefined) {
    const n = cmd.ordinal;
    let list = ctx.lastListing.filter((r) => r.kind === 'task').map((r) => taskByID(db, r.id)).filter((t) => t);
    if (list.length === 0) {
      list = cmd.targetKind === 'reminder' ? scheduledTasks(db) : openTasks(db).sort(taskOrder);
    }
    const index = n > 0 ? n - 1 : list.length + n;
    if (!(index >= 0 && index < list.length)) return { none: `В списке нет пункта №${n > 0 ? n : list.length + n + 1}.` };
    return { found: list[index] };
  }
  const text = cmd.targetText;
  if (!text || cmd.refersToContext) {
    const t = contextTask(ctx, db, now);
    if (t) return { found: t };
    return { none: 'Не понял, о какой задаче речь. Назови её, например: «перенеси съёмку на завтра».' };
  }
  const tieBreak = (a, b) => {
    const ao = isOpenStatus(a.status);
    const bo = isOpenStatus(b.status);
    if (ao !== bo) return ao;
    const at = dueHasTime(a.due);
    const bt = dueHasTime(b.due);
    if (preferTimed && at !== bt) return at;
    return false;
  };
  const res = Resolver.best(text, pool, (t) => t.title, tieBreak);
  switch (res.type) {
    case 'found': return { found: res.value };
    case 'ambiguous':
      return {
        ask: ask('Какую именно задачу?', res.list.slice(0, 6).map((t) => {
          const c = cloneCommand(cmd);
          c.targetRef = ref('task', t.id);
          return makeOption(taskLabel(t, db, now), c);
        }).concat([makeOption('Отмена', null)])),
      };
    default: {
      if (!includeDone) {
        const done = db.tasks.find((t) => !isOpenStatus(t.status) && Stemmer.similarity(text, t.title) >= Resolver.threshold);
        if (done) return { none: `Задача «${done.title}» уже ${done.status === 'done' ? 'выполнена' : 'отменена'}.` };
      }
      return { none: `Не нашёл задачу «${text}».` };
    }
  }
}

function projectOptions(question, list, cmd) {
  return ask(question, list.map((p) => {
    const c = cloneCommand(cmd);
    c.projectRef = p.id;
    return makeOption(p.title, c);
  }));
}

function findProject(cmd, db, ctx, now, statuses = ['active']) {
  if (cmd.projectRef) {
    const p = projectByID(db, cmd.projectRef);
    if (p) return { found: p };
  }
  if (cmd.targetRef && cmd.targetRef.kind === 'project') {
    const p = projectByID(db, cmd.targetRef.id);
    if (p) return { found: p };
  }
  let pool = db.projects.filter((p) => statuses.includes(p.status));
  const hint = cmd.targetStatusHint;
  if (hint) {
    if (hint.startsWith('отмен')) pool = db.projects.filter((p) => p.status === 'cancelled');
    else if (hint.startsWith('заверш') || hint.startsWith('выполн')) pool = db.projects.filter((p) => p.status === 'completed');
    else if (hint.startsWith('архив')) pool = db.projects.filter((p) => p.status === 'archived');
  }
  const name = cmd.projectText ?? cmd.targetText;
  if (name) {
    const res = Resolver.best(name, pool, (p) => p.title);
    switch (res.type) {
      case 'found': return { found: res.value };
      case 'ambiguous': return { ask: projectOptions('Какая цель?', res.list, cmd) };
      default: return { none: `Не нашёл цель «${name}».` };
    }
  }
  if (hint !== null && hint !== undefined) {
    if (pool.length === 1) return { found: pool[0] };
    if (pool.length === 0) return { none: 'Таких целей нет.' };
    return { ask: projectOptions('Какую цель?', pool, cmd) };
  }
  const cp = contextProject(ctx, db, now);
  if (cp) return { found: cp };
  const active = pool;
  if (active.length === 1) return { found: active[0] };
  if (active.length === 0) return { none: 'Нет подходящих целей.' };
  return { ask: projectOptions('Какую цель?', active, cmd) };
}

function findNote(cmd, db, ctx, now) {
  if (cmd.targetRef && cmd.targetRef.kind === 'note') {
    const n = noteByID(db, cmd.targetRef.id);
    if (n) return { found: n };
  }
  if (ctx.focused && ctx.focused.kind === 'note' && cmd.targetText === null) {
    const n = noteByID(db, ctx.focused.id);
    if (n) return { found: n };
  }
  if (cmd.ordinal !== null && cmd.ordinal !== undefined) {
    const n = cmd.ordinal;
    const list = ctx.lastListing.filter((r) => r.kind === 'note').map((r) => noteByID(db, r.id)).filter((x) => x);
    const all = list.length === 0 ? [...db.notes].sort((a, b) => b.updatedAt - a.updatedAt) : list;
    const i = n > 0 ? n - 1 : all.length + n;
    if (!(i >= 0 && i < all.length)) return { none: `Нет заметки №${n}.` };
    return { found: all[i] };
  }
  const text = cmd.targetText;
  if (text) {
    const res = Resolver.best(text, db.notes, (n) => n.title + ' ' + n.body);
    switch (res.type) {
      case 'found': return { found: res.value };
      case 'ambiguous':
        return {
          ask: ask('Какую заметку?', res.list.slice(0, 6).map((n) => {
            const c = cloneCommand(cmd);
            c.targetRef = ref('note', n.id);
            return makeOption(n.title, c);
          })),
        };
      default: return { none: `Не нашёл заметку «${text}».` };
    }
  }
  if (contextIsFresh(ctx, now)) {
    const n = noteByID(db, ctx.lastNoteID);
    if (n) return { found: n };
  }
  return { none: 'Не понял, о какой заметке речь. Открой её или назови.' };
}

function alarmOrder(a, b) {
  return a.hour !== b.hour ? a.hour - b.hour : a.minute - b.minute;
}

function findAlarm(cmd, db, ctx, now) {
  if (cmd.targetRef && cmd.targetRef.kind === 'alarm') {
    const a = alarmByID(db, cmd.targetRef.id);
    if (a) return { found: [a] };
  }
  if (cmd.targetText !== null && Rx.test('^(?:все|всё)(?:\\s|$)', TextNormalizer.normalize(cmd.targetText))) {
    return { found: [...db.alarms] };
  }
  if (cmd.ordinal !== null && cmd.ordinal !== undefined) {
    const n = cmd.ordinal;
    const list = [...db.alarms].sort(alarmOrder);
    const i = n > 0 ? n - 1 : list.length + n;
    if (!(i >= 0 && i < list.length)) return { none: `Нет будильника №${n}.` };
    return { found: [list[i]] };
  }
  const text = cmd.targetText;
  const optionFor = (a) => {
    const c = cloneCommand(cmd);
    c.targetRef = ref('alarm', a.id);
    return makeOption(Fmt.alarm(a, now) + ' — ' + a.label, c);
  };
  if (text) {
    const tm = Resolver.time(text);
    if (tm) {
      const [h, m] = tm;
      const matches = db.alarms.filter((a) => a.hour === h && a.minute === m);
      if (matches.length > 0) return { found: matches };
      return { none: `Будильника на ${Fmt.time(h, m)} нет.` };
    }
    const labeled = db.alarms.map((a) => {
      const taskTitle = a.anchor ? (taskByID(db, a.anchor.taskID)?.title ?? '') : '';
      return [a, a.label + ' ' + taskTitle];
    });
    const res = Resolver.best(text, labeled, (x) => x[1]);
    switch (res.type) {
      case 'found': return { found: [res.value[0]] };
      case 'ambiguous': return { ask: ask('Какой будильник?', res.list.map((x) => optionFor(x[0]))) };
      default: return { none: `Не нашёл будильник «${text}».` };
    }
  }
  if (ctx.focused && ctx.focused.kind === 'alarm') {
    const a = alarmByID(db, ctx.focused.id);
    if (a) return { found: [a] };
  }
  if (contextIsFresh(ctx, now)) {
    const a = alarmByID(db, ctx.lastAlarmID);
    if (a) return { found: [a] };
  }
  if (db.alarms.length === 1) return { found: [...db.alarms] };
  if (db.alarms.length === 0) return { none: 'Будильников пока нет.' };
  return { ask: ask('Какой будильник?', db.alarms.map(optionFor)) };
}

// MARK: - Выполнение и статусы

function complete(cmd, db, ctx, now) {
  if (cmd.targetKind === 'project') return completeProject(cmd, db, ctx, now);
  if (cmd.targetKind === 'alarm') return toggleAlarm(cmd, false, db, ctx, now);
  const res = findTask(cmd, db, ctx, now, false);
  if (res.ask) return res.ask;
  if (!res.found) {
    if (cmd.targetText !== null) {
      const pr = findProject(cmd, db, ctx, now);
      if (pr.found && Stemmer.similarity(cmd.targetText, pr.found.title) >= 0.8) {
        const c = cloneCommand(cmd);
        c.projectRef = pr.found.id;
        return completeProject(c, db, ctx, now);
      }
    }
    return error(res.none ?? 'Не нашёл задачу.');
  }
  const t = res.found;
  const title = t.title;
  const wasRecurring = !!t.recurrence && !!t.due;
  const projectID = t.projectID;
  const notes = completeTask(db, t.id, now, cmd.keepAlarms);
  ctx.lastTaskID = t.id;
  const parts = [wasRecurring ? `Готово: «${title}».` : `Готово: «${title}» выполнена.`, ...notes];
  const result = makeResult('success', '', { items: [ref('task', t.id)] });
  const p = projectByID(db, projectID);
  if (p) {
    const progress = progressOf(db, p.id);
    parts.push(`Прогресс цели «${p.title}»: ${progress.done} из ${progress.total} (${progress.percent}%).`);
    ctx.lastProjectID = p.id;
    if (progress.total > 0 && progress.done === progress.total && p.status === 'active') {
      const finish = createCommand('completeProject', 'заверши цель');
      finish.projectRef = p.id;
      parts.push('Все этапы выполнены. Завершить цель?');
      result.kind = 'clarification';
      result.options = [makeOption('Завершить цель', finish), makeOption('Пока нет', null)];
      ctx.lastActionAt = ms(now);
    }
  }
  result.message = parts.join(' ');
  return result;
}

function changeStatus(cmd, status, db, ctx, now) {
  const res = findTask(cmd, db, ctx, now, true);
  if (res.found) {
    const t = res.found;
    const title = t.title;
    setStatus(db, t.id, status, now);
    ctx.lastTaskID = t.id;
    return makeResult('success', `«${title}» — ${statusTitle(status).toLowerCase()}.`, { items: [ref('task', t.id)] });
  }
  if (res.ask) return res.ask;
  return error(res.none ?? 'Не нашёл задачу.');
}

function completeProject(cmd, db, ctx, now) {
  const res = findProject(cmd, db, ctx, now);
  if (res.found) {
    const p = res.found;
    const title = p.title;
    updateProject(db, p.id, now, (x) => {
      x.status = 'completed';
      x.completedAt = ms(now);
    });
    record(db, ref('project', p.id), 'completed', `Цель «${title}» завершена`, now);
    const progress = progressOf(db, p.id);
    const open = progress.total - progress.done;
    let msg = `Цель «${title}» завершена.`;
    if (open > 0) msg += ` Невыполненных этапов: ${open} — они остались в списке задач.`;
    return makeResult('success', msg, { items: [ref('project', p.id)] });
  }
  if (res.ask) return res.ask;
  return error(res.none ?? 'Не нашёл цель.');
}

// MARK: - Перенос

function reschedule(cmd, postpone, db, ctx, now) {
  if (cmd.targetKind === 'alarm') return rescheduleAlarm(cmd, db, ctx, now);
  const res = findTask(cmd, db, ctx, now, false, false, cmd.targetKind === 'reminder');
  if (res.ask) return res.ask;
  if (!res.found) return error(res.none ?? 'Не нашёл задачу.');
  const t = res.found;
  const title = t.title;
  const oldDue = t.due;
  const oldStatus = t.status;
  ctx.lastTaskID = t.id;
  if (scheduleIsEmpty(cmd.schedule) && !cmd.resolvedDue) {
    if (postpone) {
      setStatus(db, t.id, 'postponed', now);
      return makeResult('success', `«${title}» отложена без новой даты.`, { items: [ref('task', t.id)] });
    }
    const c = cloneCommand(cmd);
    c.targetRef = ref('task', t.id);
    c.raw = 'перенеси';
    return askText(`На когда перенести «${title}»?`, c, ctx);
  }
  const merged = cloneCommand(cmd);
  merged.schedule = mergeSchedule(cmd.schedule, oldDue);
  let newDue;
  let newRule = null;
  const dr = resolveDue(merged, false, now);
  switch (dr.type) {
    case 'due': newDue = dr.due; newRule = dr.recurrence ?? null; break;
    case 'ask': return dr.result;
    case 'invalid': return error(dr.message);
    default: return error('Не понял новую дату.');
  }
  if (dueEquals(oldDue, newDue) && !postpone) return info(`«${title}» уже стоит на ${Fmt.due(newDue, now)}.`);
  const parts = [`«${title}» ${postpone ? 'отложена' : 'перенесена'} на ${Fmt.dueAfterNa(newDue, now)}.`];
  const alarmNotes = setDue(db, t.id, newDue, now);
  if (newRule) updateTask(db, t.id, now, (x) => { x.recurrence = newRule; });
  if (postpone) setStatus(db, t.id, 'postponed', now);
  else if (oldStatus === 'postponed') setStatus(db, t.id, 'notStarted', now);
  if (dueHasTime(newDue)) parts.push('Напоминание обновлено.');
  parts.push(...alarmNotes);
  return makeResult('success', parts.join(' '), { items: [ref('task', t.id)] });
}

function rescheduleAlarm(cmd, db, ctx, now) {
  const c = cloneCommand(cmd);
  // Время в фразе — это новое время, а не указатель на будильник.
  c.targetText = cmd.targetText !== null && Resolver.time(cmd.targetText) === null ? cmd.targetText : null;
  const res = findAlarm(c, db, ctx, now);
  if (res.ask) return res.ask;
  if (!res.found) return error(res.none ?? 'Не нашёл будильник.');
  const alarms = res.found;
  if (alarms.length !== 1) return error('Уточни, какой будильник перенести.');
  const a = alarms[0];
  const dr = resolveDue(cmd, true, now);
  switch (dr.type) {
    case 'due': {
      const d = dr.due;
      const r = dr.recurrence;
      if (!dueHasTime(d)) return error('Укажи новое время будильника.');
      updateAlarm(db, a.id, now, (x) => {
        x.hour = d.hour;
        x.minute = d.minute ?? 0;
        x.anchor = null;
        x.enabled = true;
        if (r) {
          x.repeatWeekdays = r.frequency === 'daily' ? [1, 2, 3, 4, 5, 6, 7] : [...r.weekdays];
          x.date = null;
        } else if (!alarmIsRepeating(x) || cmd.schedule.date) {
          x.repeatWeekdays = [];
          x.date = makeDue(d.year, d.month, d.day);
        }
      });
      const updated = alarmByID(db, a.id);
      record(db, ref('alarm', a.id), 'rescheduled', `Будильник → ${Fmt.alarm(updated, now)}`, now);
      ctx.lastAlarmID = a.id;
      return makeResult('success', `Будильник перенесён: ${Fmt.alarm(updated, now)}.`, { items: [ref('alarm', a.id)] });
    }
    case 'ask': return dr.result;
    case 'invalid': return error(dr.message);
    default: return error('Укажи новое время будильника.');
  }
}

// MARK: - Отмена, удаление, переименование

function cancel(cmd, db, ctx, now) {
  if (cmd.targetKind === 'alarm') return toggleAlarm(cmd, false, db, ctx, now);
  if (cmd.targetKind === 'project') {
    const res = findProject(cmd, db, ctx, now);
    if (res.found) {
      const p = res.found;
      updateProject(db, p.id, now, (x) => { x.status = 'cancelled'; });
      let cancelled = 0;
      for (const t of [...db.tasks]) {
        if (t.projectID === p.id && isOpenStatus(t.status)) {
          setStatus(db, t.id, 'cancelled', now);
          cancelled += 1;
        }
      }
      record(db, ref('project', p.id), 'statusChanged', `Цель «${p.title}» отменена`, now);
      let msg = `Цель «${p.title}» отменена.`;
      if (cancelled > 0) msg += ` Открытые этапы (${cancelled}) тоже отменены, их напоминания сняты.`;
      return makeResult('success', msg, { items: [ref('project', p.id)] });
    }
    if (res.ask) return res.ask;
    return error(res.none ?? 'Не нашёл цель.');
  }
  const isReminder = cmd.targetKind === 'reminder';
  const res = findTask(cmd, db, ctx, now, false, false, isReminder);
  if (res.found) {
    const t = res.found;
    const title = t.title;
    const kind = t.kind;
    ctx.lastTaskID = t.id;
    if (isReminder && kind === 'task') {
      db.reminders = db.reminders.filter((a) => a.taskID !== t.id);
      updateTask(db, t.id, now, () => {});
      record(db, ref('task', t.id), 'updated', `Сняты напоминания для «${title}»`, now);
      return makeResult('success', `Напоминания для «${title}» отменены. Сама задача осталась.`, { items: [ref('task', t.id)] });
    }
    setStatus(db, t.id, 'cancelled', now);
    const noun = kind === 'reminder' ? 'Напоминание' : 'Задача';
    return makeResult('success', `${noun} «${title}» отменен${kind === 'reminder' ? 'о' : 'а'}.`, { items: [ref('task', t.id)] });
  }
  if (res.ask) return res.ask;
  return error(res.none ?? 'Не нашёл, что отменить.');
}

function kindName(kind) {
  switch (kind) {
    case 'task': return 'Задача';
    case 'project': return 'Цель';
    case 'note': return 'Заметка';
    case 'alarm': return 'Будильник';
    case 'reminder': return 'Напоминание';
    case 'area': return 'Направление';
    case 'tag': return 'Тег';
    default: return '';
  }
}

function remove(cmd, db, ctx, now) {
  switch (cmd.targetKind) {
    case 'alarm': {
      const res = findAlarm(cmd, db, ctx, now);
      if (res.found) {
        const list = res.found;
        for (const a of list) deleteAlarm(db, a.id, now);
        return makeResult('success', list.length === 1
          ? `Будильник ${Fmt.time(list[0].hour, list[0].minute)} удалён.`
          : `Удалено будильников: ${list.length}.`);
      }
      if (res.ask) return res.ask;
      return error(res.none ?? 'Не нашёл будильник.');
    }
    case 'note': {
      const res = findNote(cmd, db, ctx, now);
      if (res.found) {
        deleteNote(db, res.found.id, now);
        return makeResult('success', `Заметка «${res.found.title}» удалена.`);
      }
      if (res.ask) return res.ask;
      return error(res.none ?? 'Не нашёл заметку.');
    }
    case 'project': {
      const res = findProject(cmd, db, ctx, now, ['active', 'completed', 'cancelled', 'archived']);
      if (res.found) {
        const p = res.found;
        const n = deleteProject(db, p.id, now);
        return makeResult('success', `Цель «${p.title}» удалена` + (n > 0 ? ` вместе с этапами (${n}).` : '.'));
      }
      if (res.ask) return res.ask;
      return error(res.none ?? 'Не нашёл цель.');
    }
    default:
      break;
  }
  // Задача / напоминание; без явного типа — ищем по всем разделам.
  if (cmd.targetKind === null && cmd.targetText !== null && !cmd.refersToContext && cmd.ordinal === null) {
    const text = cmd.targetText;
    const candidates = [
      ...db.tasks.map((t) => [ref('task', t.id), t.title]),
      ...db.projects.map((p) => [ref('project', p.id), p.title]),
      ...db.notes.map((n) => [ref('note', n.id), n.title]),
      ...db.alarms.map((a) => [ref('alarm', a.id), a.label]),
    ];
    const res = Resolver.best(text, candidates, (x) => x[1]);
    switch (res.type) {
      case 'found': {
        const r = res.value[0];
        const c = cloneCommand(cmd);
        c.targetKind = r.kind;
        c.targetRef = r;
        c.projectRef = r.kind === 'project' ? r.id : null;
        if (r.kind !== 'task') return remove(c, db, ctx, now);
        return deleteTaskCmd(c, db, ctx, now);
      }
      case 'ambiguous':
        return ask('Что именно удалить?', res.list.slice(0, 6).map((item) => {
          const c = cloneCommand(cmd);
          c.targetKind = item[0].kind;
          c.targetRef = item[0];
          c.projectRef = item[0].kind === 'project' ? item[0].id : null;
          return makeOption(`${kindName(item[0].kind)}: ${item[1]}`, c);
        }).concat([makeOption('Отмена', null)]));
      default:
        return error(`Не нашёл «${text}».`);
    }
  }
  return deleteTaskCmd(cmd, db, ctx, now);
}

function deleteTaskCmd(cmd, db, ctx, now) {
  const isReminder = cmd.targetKind === 'reminder';
  const res = findTask(cmd, db, ctx, now, true, false, isReminder);
  if (res.found) {
    const t = res.found;
    const title = t.title;
    if (isReminder && t.kind === 'task') {
      db.reminders = db.reminders.filter((a) => a.taskID !== t.id);
      updateTask(db, t.id, now, () => {});
      return makeResult('success', `Напоминания для «${title}» удалены. Сама задача осталась.`);
    }
    for (const a of alarmsAnchoredTo(db, t.id)) deleteAlarm(db, a.id, now);
    const removed = dbDeleteTask(db, t.id, now);
    if (ctx.lastTaskID === t.id) ctx.lastTaskID = null;
    const extra = removed.length > 1 ? ` (вместе с подзадачами: ${removed.length - 1})` : '';
    return makeResult('success', `Удалено: «${title}»${extra}.`);
  }
  if (res.ask) return res.ask;
  return error(res.none ?? 'Не нашёл, что удалить.');
}

function rename(cmd, db, ctx, now) {
  const newTitle = cmd.newTitle;
  if (!newTitle) return error('Напиши так: «переименуй съёмку в Снять трейлер».');
  switch (cmd.targetKind) {
    case 'project': {
      const res = findProject(cmd, db, ctx, now);
      if (res.found) {
        const p = res.found;
        const old = p.title;
        updateProject(db, p.id, now, (x) => { x.title = newTitle; });
        record(db, ref('project', p.id), 'updated', `Цель «${old}» → «${newTitle}»`, now);
        return makeResult('success', `Цель переименована: «${newTitle}».`, { items: [ref('project', p.id)] });
      }
      if (res.ask) return res.ask;
      return error(res.none ?? 'Не нашёл цель.');
    }
    case 'note': {
      const res = findNote(cmd, db, ctx, now);
      if (res.found) {
        updateNote(db, res.found.id, now, (x) => { x.title = newTitle; });
        return makeResult('success', `Заметка переименована: «${newTitle}».`, { items: [ref('note', res.found.id)] });
      }
      if (res.ask) return res.ask;
      return error(res.none ?? 'Не нашёл заметку.');
    }
    default: {
      const res = findTask(cmd, db, ctx, now, true);
      if (res.found) {
        const t = res.found;
        const old = t.title;
        updateTask(db, t.id, now, (x) => { x.title = newTitle; });
        for (const a of alarmsAnchoredTo(db, t.id)) updateAlarm(db, a.id, now, (x) => { x.label = newTitle; });
        record(db, ref('task', t.id), 'updated', `«${old}» → «${newTitle}»`, now);
        ctx.lastTaskID = t.id;
        return makeResult('success', `Переименовано: «${newTitle}».`, { items: [ref('task', t.id)] });
      }
      if (res.ask) return res.ask;
      return error(res.none ?? 'Не нашёл задачу.');
    }
  }
}

function toggleAlarm(cmd, enabled, db, ctx, now) {
  const res = findAlarm(cmd, db, ctx, now);
  if (res.found) {
    const list = res.found.map((a) => ({ ...a }));
    let changed = 0;
    for (const a of list) {
      if (a.enabled === enabled) continue;
      if (enabled && !alarmIsRepeating(a) && alarmNextFireDate(a, now) === null) continue;
      updateAlarm(db, a.id, now, (x) => { x.enabled = enabled; });
      record(db, ref('alarm', a.id), 'statusChanged', `Будильник ${Fmt.time(a.hour, a.minute)} ${enabled ? 'включён' : 'выключен'}`, now);
      changed += 1;
    }
    if (changed === 0) {
      if (enabled && list.some((a) => !alarmIsRepeating(a) && alarmNextFireDate(a, now) === null)) {
        return error('Время этого будильника уже прошло. Скажи новое время: «перенеси будильник на 7:30».');
      }
      return info(enabled ? 'Будильник уже включён.' : 'Будильник уже выключен.');
    }
    if (list[0]) ctx.lastAlarmID = list[0].id;
    const what = list.length === 1 ? `Будильник ${Fmt.alarm(list[0], now)}` : `Будильники (${changed})`;
    return makeResult('success', `${what} ${enabled ? 'включен' : 'выключен'}${list.length === 1 ? '' : 'ы'}.`,
      { items: list.map((a) => ref('alarm', a.id)) });
  }
  if (res.ask) return res.ask;
  return error(res.none ?? 'Не нашёл будильник.');
}

// MARK: - Связи

function link(cmd, db, ctx, now) {
  if (cmd.targetKind === 'task') return move(cmd, db, ctx, now);
  const nr = findNote(cmd, db, ctx, now);
  if (nr.ask) return nr.ask;
  if (!nr.found) return error(nr.none ?? 'Не нашёл заметку.');
  const n = nr.found;
  const pc = cloneCommand(cmd);
  pc.targetText = null;
  pc.targetRef = null;
  let p;
  const best = cmd.projectText === null && cmd.projectRef === null ? Classifier.bestProject(n.title + ' ' + n.body, db) : null;
  if (best && activeProjects(db).length > 1) {
    p = best;
  } else {
    const pr = findProject(pc, db, ctx, now);
    if (pr.ask) {
      const r = pr.ask;
      for (const o of r.options) if (o.command) o.command.targetRef = ref('note', n.id);
      return r;
    }
    if (!pr.found) return error(pr.none ?? 'Не нашёл цель.');
    p = pr.found;
  }
  const added = linkRefs(db, ref('note', n.id), ref('project', p.id), 'noteProject', now);
  if (added) {
    updateNote(db, n.id, now, (x) => { x.isInbox = false; });
    record(db, ref('note', n.id), 'linked', `Заметка «${n.title}» → цель «${p.title}»`, now);
  }
  ctx.lastNoteID = n.id;
  ctx.lastProjectID = p.id;
  return makeResult(added ? 'success' : 'info',
    added ? `Заметка «${n.title}» привязана к цели «${p.title}».` : `Заметка уже привязана к «${p.title}».`,
    { items: [ref('note', n.id), ref('project', p.id)] });
}

function move(cmd, db, ctx, now) {
  if (cmd.targetKind === 'note') return link(cmd, db, ctx, now);
  const tc = cloneCommand(cmd);
  tc.projectText = null;
  const tr = findTask(tc, db, ctx, now, true);
  if (tr.ask) return tr.ask;
  if (!tr.found) return error(tr.none ?? 'Не нашёл задачу.');
  const t = tr.found;
  const title = t.title;
  const pc = cloneCommand(cmd);
  pc.targetText = null;
  pc.targetRef = null;
  const pr = findProject(pc, db, ctx, now);
  if (pr.found) {
    const p = pr.found;
    updateTask(db, t.id, now, (x) => {
      x.projectID = p.id;
      x.parentID = null;
      if (x.areaID === null || x.areaID === undefined) x.areaID = p.areaID;
    });
    record(db, ref('task', t.id), 'linked', `«${title}» → цель «${p.title}»`, now);
    ctx.lastTaskID = t.id;
    ctx.lastProjectID = p.id;
    const progress = progressOf(db, p.id);
    return makeResult('success', `«${title}» теперь в цели «${p.title}». Прогресс: ${progress.done} из ${progress.total}.`,
      { items: [ref('task', t.id)] });
  }
  if (pr.ask) {
    const r = pr.ask;
    for (const o of r.options) if (o.command) o.command.targetRef = ref('task', t.id);
    return r;
  }
  return error(pr.none ?? 'Не нашёл цель.');
}

// MARK: - Задачи из заметки, декомпозиция

function extractTasks(cmd, db, ctx, now) {
  const nr = findNote(cmd, db, ctx, now);
  if (nr.ask) return nr.ask;
  if (!nr.found) return error(nr.none ?? 'Открой заметку или назови её.');
  const n = nr.found;
  const lines = actionLines(n.body, Rx.test('план', TextNormalizer.normalize(cmd.raw)));
  if (lines.length === 0) return info(`В заметке «${n.title}» не нашёл пунктов-действий. Разбей план на строки или пункты.`);
  const p = projectsForNote(db, n.id).find((x) => x.status === 'active') ?? null;
  const created = [];
  for (const line of lines) {
    const key = TextNormalizer.normalize(line);
    if (db.tasks.some((t) => isOpenStatus(t.status) && TextNormalizer.normalize(t.title) === key)) continue;
    const t = makeTask({
      title: line, projectID: p?.id ?? null,
      areaID: p?.areaID ?? n.areaIDs[0] ?? Classifier.primaryArea(line, db), createdAt: now,
    });
    db.tasks.push(t);
    linkRefs(db, ref('task', t.id), ref('note', n.id), 'taskFromNote', now);
    record(db, ref('task', t.id), 'created', `Задача «${line}» из заметки «${n.title}»`, now);
    created.push(ref('task', t.id));
    ctx.lastTaskID = t.id;
  }
  ctx.lastNoteID = n.id;
  if (created.length === 0) return info('Задачи из этой заметки уже созданы.');
  let msg = `Из заметки «${n.title}» создано: ${Fmt.count(created.length, 'задача', 'задачи', 'задач')}.`;
  if (p) msg += ` Добавлены в цель «${p.title}».`;
  return makeResult('success', msg, { items: created });
}

/** Строки-действия: пункты списка, строки, предложения с глаголом. */
export function actionLines(body, planMode) {
  let raw = body.split(/[\n;]/);
  if (raw.length <= 1) raw = body.split(/[.!?]/);
  if (raw.length <= 1) raw = body.split(',');
  const cleaned = raw.filter((line) => !trimSpaces(line).endsWith(':'))
    .map((line) => {
      let l = trimWS(line);
      let m = Rx.first('^(?:[-•*–—]|\\d+[.)]|\\[\\s?[xх ]?\\])\\s*', l);
      if (m) l = l.substring(m.range.length);
      l = CommandParser.stripLeadingNoise(l);
      m = Rx.first('^(?:мне\\s+)?(?:нужно|надо|необходимо|стоит|хочу)\\s+', TextNormalizer.normalize(l));
      if (m) l = l.substring(m.range.length);
      return TextNormalizer.cleanTitle(l);
    })
    .filter((l) => [...l].length >= 3);
  if (planMode) return cleaned;
  const actionable = cleaned.filter((line) => {
    const first = TextNormalizer.words(line)[0];
    if (first === undefined) return false;
    return first.endsWith('ть') || first.endsWith('ться') || first.endsWith('ти') || first.endsWith('чь')
      || first.endsWith('й') || first.endsWith('и');
  });
  return actionable.length === 0 ? cleaned : actionable;
}

function breakdown(cmd, db, ctx, now) {
  const res = findProject(cmd, db, ctx, now);
  if (res.found) {
    const p = res.found;
    ctx.lastProjectID = p.id;
    const r = makeResult('info', `Составляю этапы для цели «${p.title}»…`, { items: [ref('project', p.id)] });
    r.assistantRequest = { projectID: p.id, projectTitle: p.title };
    return r;
  }
  if (res.ask) return res.ask;
  return error(res.none ?? 'Не нашёл цель.');
}

// MARK: - Запросы и поиск

function query(cmd, db, ctx, now) {
  const list = (tasks, title, empty) => {
    const refs = tasks.map((t) => ref('task', t.id));
    ctx.lastListing = refs;
    if (tasks.length === 0) return info(empty);
    return makeResult('info', title, { items: refs });
  };
  switch (cmd.query ?? 'openTasks') {
    case 'today': {
      const tasks = todayTasks(db, now).filter((t) => isOpenStatus(t.status));
      return list(tasks, `На сегодня — ${Fmt.count(tasks.length, 'дело', 'дела', 'дел')}:`, 'На сегодня дел нет.');
    }
    case 'tomorrow': {
      const day = cmd.resolvedDue ?? dueFromDate(addDays(startOfDay(now), 1), false);
      const tasks = tasksDueOn(db, day).filter((t) => isOpenStatus(t.status));
      return list(tasks, `На ${Fmt.day(day, now).replaceAll('в ', '')} — ${Fmt.count(tasks.length, 'дело', 'дела', 'дел')}:`,
        `На ${Fmt.day(day, now)} ничего не запланировано.`);
    }
    case 'openTasks': {
      const tasks = openTasks(db).sort(taskOrder);
      return list(tasks, `Незавершённые задачи — ${tasks.length}:`, 'Все задачи выполнены.');
    }
    case 'overdue': {
      const tasks = overdueTasks(db, now);
      return list(tasks, `Просрочено — ${tasks.length}:`, 'Просроченных задач нет.');
    }
    case 'completed': {
      const tasks = db.tasks.filter((t) => t.status === 'done')
        .sort((a, b) => (b.completedAt ?? -Infinity) - (a.completedAt ?? -Infinity));
      return list(tasks.slice(0, 50), `Выполнено — ${tasks.length}:`, 'Выполненных задач пока нет.');
    }
    case 'reminders': {
      const tasks = scheduledTasks(db);
      return list(tasks, `Напоминания — ${tasks.length}:`, 'Запланированных напоминаний нет.');
    }
    case 'alarms': {
      const alarms = [...db.alarms].sort(alarmOrder);
      ctx.lastListing = alarms.map((a) => ref('alarm', a.id));
      if (alarms.length === 0) return info('Будильников нет.');
      return makeResult('info', `Будильники — ${alarms.length}:`, { items: ctx.lastListing });
    }
    case 'notes': {
      let notes = db.notes.filter((n) => !n.isArchived);
      const text = cmd.targetText;
      if (text) notes = notes.filter((n) => Stemmer.similarity(text, n.title + ' ' + n.body) >= Resolver.threshold);
      notes.sort((a, b) => b.updatedAt - a.updatedAt);
      ctx.lastListing = notes.map((n) => ref('note', n.id));
      if (notes.length === 0) return info('Заметок не найдено.');
      return makeResult('info', `Заметки — ${notes.length}:`, { items: ctx.lastListing });
    }
    case 'inbox': {
      const items = db.notes.filter((n) => n.isInbox);
      ctx.lastListing = items.map((n) => ref('note', n.id));
      if (items.length === 0) return info('Во «Входящих» пусто.');
      return makeResult('info', `Во «Входящих» — ${items.length}:`, { items: ctx.lastListing });
    }
    case 'projects': {
      const projects = activeProjects(db);
      ctx.lastListing = projects.map((p) => ref('project', p.id));
      if (projects.length === 0) return info('Активных целей нет. Создай: «создай цель …».');
      const lines = projects.map((p) => {
        const pr = progressOf(db, p.id);
        return `${p.title} — ${pr.done}/${pr.total} (${pr.percent}%)`;
      });
      return makeResult('info', 'Цели:\n' + lines.join('\n'), { items: ctx.lastListing });
    }
    case 'projectTasks': {
      const c = cloneCommand(cmd);
      c.targetText = null;
      const res = findProject(c, db, ctx, now, ['active', 'completed']);
      if (res.found) {
        const p = res.found;
        const tasks = tasksIn(db, p.id);
        const pr = progressOf(db, p.id);
        ctx.lastProjectID = p.id;
        return list(tasks, `«${p.title}»: выполнено ${pr.done} из ${pr.total} (${pr.percent}%).`, `В цели «${p.title}» пока нет этапов.`);
      }
      if (res.ask) return res.ask;
      return error(res.none ?? 'Не нашёл цель.');
    }
    case 'all':
      return search(cmd, db, ctx, now);
    default:
      return info('Не понял команду. Попробуй, например: «Напомни завтра в 10:00 позвонить».');
  }
}

function search(cmd, db, ctx) {
  const text = cmd.targetText;
  if (!text) return info('Что найти?');
  const refs = searchIndex(text, db);
  ctx.lastListing = refs;
  if (refs.length === 0) return info(`По запросу «${text}» ничего не найдено.`);
  return makeResult('info', `Найдено — ${refs.length}:`, { items: refs });
}

export const CommandEngine = { execute, actionLines };
