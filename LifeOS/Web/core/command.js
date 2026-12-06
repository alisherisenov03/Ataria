// Порт NLP/Command.swift: намерения, разделы, структурированная команда, варианты уточнения.

import { uuid, clone } from './util.js';
import { emptySchedule } from './datetime.js';

export const Intents = Object.freeze([
  'createTask', 'createSubtask', 'addSubtasks', 'createProject', 'createNote', 'createInbox', 'createReminder', 'createAlarm',
  'addReminderToTask',
  'complete', 'start', 'reschedule', 'postpone', 'cancel', 'delete', 'rename',
  'disableAlarm', 'enableAlarm',
  'link', 'move', 'extractTasks', 'breakdown', 'completeProject',
  'query', 'search', 'undo',
  'unknown',
]);

/** Разделы приложения: определяют действие по умолчанию. */
export const AppSections = Object.freeze([
  'home', 'today', 'tasks', 'reminders', 'notes', 'alarms', 'projects', 'projectDetail', 'areas', 'archive', 'inbox',
  'search', 'settings',
]);

export const QueryKinds = Object.freeze([
  'today', 'tomorrow', 'openTasks', 'overdue', 'completed', 'projects', 'reminders', 'alarms', 'notes', 'inbox',
  'projectTasks', 'all',
]);

/** Структурированная операция — результат разбора фразы (все поля Swift `Command` со значениями по умолчанию). */
export function createCommand(intent, raw) {
  return {
    intent,
    raw,
    title: null,
    body: null,
    targetText: null,
    targetKind: null,
    targetRef: null,
    ordinal: null,
    refersToContext: false,
    projectText: null,
    projectRef: null,
    projectFromContext: false,
    explicitSubtask: false,
    schedule: emptySchedule(),
    resolvedDue: null,
    dueConfirmed: false,
    alarmOffset: null,
    reminderOffset: null,
    keepAlarms: false,
    query: null,
    items: [],
    isIdea: false,
    newTitle: null,
    skipProject: false,
    createMissingProject: false,
    targetStatusHint: null,
    fallback: false,
  };
}

/** Копия команды (в Swift — значимый тип). */
export function cloneCommand(cmd) {
  return clone(cmd);
}

/** Вариант ответа на уточняющий вопрос: `{id, label, command|null}`. */
export function makeOption(label, command) {
  return { id: uuid(), label, command: command ?? null };
}
