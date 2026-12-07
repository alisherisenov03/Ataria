// Порт Engine/LifeSession.swift: разбор → исполнение → эффекты, отмена, уточнения, внешние изменения.

import { clone, deepEqual, toDate, parseIntStrict, charCount } from './util.js';
import { TextNormalizer, Stemmer, Rx, trimWS } from './text.js';
import { CommandParser } from './parser.js';
import { execute } from './engine.js';
import { createContext, CommandResult, makeResult, EffectPlanner } from './effects.js';

export const undoLimit = 30;

/** Сопоставление ответа пользователя с вариантами: `{option}`, `{declined: true}` или `null`. */
export function matchAnswer(answer, options) {
  const a = TextNormalizer.trimPunctuation(TextNormalizer.normalize(answer));
  const n = parseIntStrict(a);
  if (n !== null && n >= 1 && n <= options.length) return { option: options[n - 1] };
  const ordinals = [['перв', 1], ['втор', 2], ['трет', 3], ['четверт', 4], ['пят', 5], ['шест', 6]];
  for (const [stem, k] of ordinals) {
    if (a.startsWith(stem) && charCount(a) <= charCount(stem) + 3 && k <= options.length) return { option: options[k - 1] };
  }
  if (Rx.test('^(?:да|ага|угу|конечно|давай|ок|окей|хорошо|верно|yes|да,?\\s+.*)$', a)) {
    const first = options.find((o) => o.command);
    if (first) return { option: first };
  }
  if (Rx.test('^(?:нет|не\\s+надо|не\\s+нужно|отмена|отмени|пока\\s+нет|no|никакой|ничего)$', a)) {
    return { declined: true };
  }
  const exact = options.find((o) => TextNormalizer.normalize(o.label) === a);
  if (exact) return { option: exact };
  const scored = options.map((o) => [o, Stemmer.similarity(a, o.label)]).filter(([, s]) => s >= 0.6).sort((x, y) => y[1] - x[1]);
  const best = scored[0];
  if (best && (scored.length === 1 || scored[1][1] < best[1])) return { option: best[0] };
  return null;
}

/**
 * Сеанс работы с данными. Единственная точка изменения базы — эффекты для интеграций не теряются.
 * Каждое изменение заменяет `db` новым объектом (прежние снимки неизменны).
 */
export class LifeSession {
  #undoStack = [];

  constructor(db) {
    this.db = db;
    this.context = createContext();
    this.revision = 0;
  }

  get canUndo() {
    return this.#undoStack.length > 0;
  }

  /** Открыта карточка цели — ввод по умолчанию становится её этапом. */
  get effectiveSection() {
    const c = this.context;
    if (c.focused?.kind === 'project' && (c.section === 'projects' || c.section === 'projectDetail')) return 'projectDetail';
    return c.section;
  }

  /** Обрабатывает фразу пользователя. Учитывает незавершённые уточнения. */
  submit(text, nowArg = new Date()) {
    const now = toDate(nowArg);
    const trimmed = trimWS(text);
    if (trimmed === '') return CommandResult.info('Напиши, что нужно сделать или сохранить.');

    const pending = this.context.pending;
    if (pending) {
      this.context.pending = null;
      if (pending.type === 'choice') {
        const answer = matchAnswer(trimmed, pending.options);
        if (answer) {
          if (answer.option) return this.choose(answer.option, now);
          return CommandResult.info('Хорошо, ничего не меняю.');
        }
      } else if (pending.type === 'awaitingTitle') {
        const stored = pending.command;
        const fresh = CommandParser.parse(trimmed, this.effectiveSection, now);
        if (fresh.fallback) {
          const combined = CommandParser.parse(stored.raw + ' ' + trimmed, this.effectiveSection, now);
          if (combined.intent !== stored.intent && stored.intent !== 'addReminderToTask') combined.intent = stored.intent;
          if (!combined.targetRef) combined.targetRef = stored.targetRef ?? null;
          if (!combined.projectRef) combined.projectRef = stored.projectRef ?? null;
          if (combined.projectText === null) combined.projectText = stored.projectText ?? null;
          combined.projectFromContext = combined.projectFromContext || stored.projectFromContext;
          combined.explicitSubtask = combined.explicitSubtask || stored.explicitSubtask;
          combined.skipProject = stored.skipProject;
          combined.createMissingProject = stored.createMissingProject;
          if (combined.alarmOffset === null) combined.alarmOffset = stored.alarmOffset ?? null;
          if (combined.reminderOffset === null) combined.reminderOffset = stored.reminderOffset ?? null;
          if (combined.title === null && (stored.intent === 'createReminder' || stored.intent === 'createTask' || stored.intent === 'createSubtask')) {
            combined.title = TextNormalizer.cleanTitle(trimmed);
          }
          return this.perform(combined, now);
        }
        if (fresh.intent === 'undo') return this.undo(now);
        return this.perform(fresh, now);
      }
    }
    const cmd = CommandParser.parse(trimmed, this.effectiveSection, now);
    if (cmd.intent === 'undo') return this.undo(now);
    return this.perform(cmd, now);
  }

  /** Выбор варианта в уточнении. */
  choose(option, nowArg = new Date()) {
    this.context.pending = null;
    if (!option || !option.command) return CommandResult.info('Хорошо, ничего не меняю.');
    return this.perform(option.command, nowArg);
  }

  /** Исполняет готовую команду (из текста, уточнения или кнопки интерфейса). */
  perform(cmd, nowArg = new Date()) {
    const now = toDate(nowArg);
    const before = this.db;
    const working = clone(this.db);
    const result = execute(cmd, working, this.context, now);
    result.effects = this.#commit(working, before, cmd.raw);
    return result;
  }

  /** Изменение из интерфейса: `fn` получает копию базы и меняет её на месте. Попадает в историю отмены. */
  mutate(description, fn) {
    const before = this.db;
    const working = clone(this.db);
    fn(working);
    return this.#commit(working, before, description);
  }

  /** Изменение, пришедшее извне (синхронизация). Не попадает в отмену. */
  applyExternal(fn) {
    const before = this.db;
    const working = clone(this.db);
    fn(working);
    if (deepEqual(working, before)) return [];
    this.db = working;
    this.revision += 1;
    return EffectPlanner.effects(before, working);
  }

  /** Полная замена базы (восстановление из резервной копии). */
  replaceDatabase(newDB, description) {
    return this.#commit(newDB, this.db, description);
  }

  #commit(working, previous, description) {
    if (deepEqual(working, previous)) return [];
    this.#undoStack.push({ snapshot: previous, description });
    if (this.#undoStack.length > undoLimit) this.#undoStack.shift();
    this.db = working;
    this.revision += 1;
    return EffectPlanner.effects(previous, working);
  }

  undo(nowArg = new Date()) {
    const entry = this.#undoStack.pop();
    if (!entry) return CommandResult.info('Отменять нечего.');
    const before = this.db;
    // Сохраняем связи с системными записями, полученные после снимка, чтобы не плодить дубликаты.
    const restored = clone(entry.snapshot);
    for (const t of restored.tasks) {
      const current = before.tasks.find((x) => x.id === t.id);
      if (current && current.sync) t.sync = clone(current.sync);
    }
    for (const a of restored.alarms) {
      const current = before.alarms.find((x) => x.id === a.id);
      if (current) {
        a.systemID = current.systemID ?? null;
        a.mechanism = current.mechanism;
      }
    }
    this.db = restored;
    this.revision += 1;
    this.context.pending = null;
    const result = makeResult('success', `Отменено: «${entry.description}».`);
    result.effects = EffectPlanner.effects(before, restored);
    return result;
  }
}
