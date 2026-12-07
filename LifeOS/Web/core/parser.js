// Порт NLP/CommandParser.swift: разбор русской фразы в структурированную команду. Только правила.

import { toDate, charCount, dropLast, parseIntStrict } from './util.js';
import { TextNormalizer, Rx, MaskedText, trimWS, trimSpaces } from './text.js';
import { DateTimeExtractor, scheduleIsEmpty } from './datetime.js';
import { dueFromDate, isSameDay } from './model.js';
import { createCommand } from './command.js';

// MARK: - Словари шаблонов

const createVerb = '(?:создай|создать|создадим|добавь|добавить|добавим|заведи|завести|сделай|поставь|поставить|запиши|запланируй|внеси|новая|новую|новый|новое)';
const filler = '(?:(?:мне|еще|ещё|одну|один|одно|новую|новый|новое|подходящий|подходящую|отдельную|отдельный)\\s+)*';
const contextWords = '(?:туда|сюда|в\\s+него|в\\s+нее|к\\s+нему|к\\s+ней|в\\s+этот\\s+проект|в\\s+эту\\s+цель|к\\s+этому\\s+проекту|к\\s+этой\\s+цели|в\\s+нее\\s+же|к\\s+ней\\s+же)';
const typedNoun = '(задачу|задача|задачи|дело|таск|подзадачу|подзадача|подзадачи|этап|этапы|шаг|шаги|заметку|заметка|цель|проект|напоминание|будильник|идею|идея|мысль)';
const offsetUnit = '(минуту|минуты|минут|мин|час|часа|часов)';

function offsetMinutes(numberText, unit) {
  const n = DateTimeExtractor.number(numberText) ?? 1;
  const u = TextNormalizer.normalize(unit ?? 'мин');
  return u.startsWith('час') ? n * 60 : n;
}

// MARK: - Помощники текста

function stripLeadingFillers(mt) {
  let m;
  while ((m = Rx.first('^\\s*(?:пожалуйста|слушай|так|окей|ок|хорошо|давай|эй|life\\s*os)[,!.\\s]+', mt.current))) {
    mt.remove(m.range);
  }
  if ((m = Rx.first('[,\\s]+пожалуйста\\s*[.!]?\\s*$', mt.current))) mt.remove(m.range);
}

/** Чистит фразу-указатель на существующую сущность. */
function cleanTarget(text) {
  let t = TextNormalizer.trimPunctuation(TextNormalizer.collapseSpaces(text));
  let m;
  while ((m = Rx.first('^(?:про|о|об|на|с|со|в|во|к|у|мою|мой|мое|моё|задачу|подзадачу|что|как|уже|тот|ту|то|все|всё)\\s+', TextNormalizer.normalize(t)))) {
    t = t.substring(m.range.length);
  }
  if ((m = Rx.first('\\s+(?:как|на|в|во|к|и|уже)$', TextNormalizer.normalize(t)))) {
    t = t.substring(0, m.range.location);
  }
  return TextNormalizer.trimPunctuation(t);
}

function stripLeadingNoise(text) {
  let t = TextNormalizer.trimPunctuation(text);
  let m;
  while ((m = Rx.first('^(?:[:—–-]\\s*|что\\s+|чтобы\\s+|мне\\s+нужно\\s+|мне\\s+надо\\s+|нужно\\s+|надо\\s+|о\\s+том,?\\s+что\\s+)', TextNormalizer.normalize(t)))) {
    t = t.substring(m.range.length);
  }
  return TextNormalizer.trimPunctuation(t);
}

/** Короткое название заметки: первая фраза, без служебных слов, до 7 слов. */
function shortTitle(text) {
  let first = text.split(/[.!?\n]/)[0] ?? text;
  first = stripLeadingNoise(first);
  const m = Rx.first('^(?:мне\\s+)?(?:нужно|надо|необходимо|стоит|хочу|хотелось\\s+бы)\\s+', TextNormalizer.normalize(first));
  if (m) first = first.substring(m.range.length);
  const words = first.split(' ').filter((w) => w.length > 0);
  let title = words.slice(0, 7).join(' ');
  title = TextNormalizer.trimPunctuation(title);
  if (words.length > 7) title += '…';
  return TextNormalizer.capitalizeFirst(title);
}

function isVerbLike(w) {
  return w.endsWith('ть') || w.endsWith('ться') || w.endsWith('ти') || w.endsWith('чь');
}

/** Фраза похожа на действие: начинается с глагола в инфинитиве или повелительном наклонении. */
function looksActionable(text) {
  const words = TextNormalizer.words(text);
  const first = words[0];
  if (first === undefined) return false;
  if (isVerbLike(first)) return true;
  return words.length <= 4 && !text.includes('.');
}

const VOWELS = new Set([...'аеёиоуыэюя']);

/** Простое приведение первого слова из винительного падежа: «съёмку первого ролика» → «Съёмка первого ролика». */
function nominativeGuess(text) {
  const words = text.split(' ').filter((w) => w.length > 0);
  if (words.length === 0) return text;
  const conv = (word) => {
    const lower = TextNormalizer.normalize(word);
    if (isVerbLike(lower)) return null;
    if (charCount(lower) < 4) return null;
    if (lower.endsWith('ую')) return dropLast(word, 2) + 'ая';
    if (lower.endsWith('юю')) return dropLast(word, 2) + 'яя';
    if (lower.endsWith('ью')) return dropLast(word, 1) + 'я';
    const chars = [...lower];
    const prev = chars[chars.length - 2];
    if (lower.endsWith('у') && prev !== undefined && !VOWELS.has(prev)) return dropLast(word, 1) + 'а';
    if (lower.endsWith('ю') && prev !== undefined && !VOWELS.has(prev) && prev !== 'ь') return dropLast(word, 1) + 'я';
    return null;
  };
  const first = conv(words[0]);
  if (first !== null) {
    const wasAdjective = TextNormalizer.normalize(words[0]).endsWith('ую');
    words[0] = first;
    if (wasAdjective && words.length > 1) {
      const second = conv(words[1]);
      if (second !== null) words[1] = second;
    }
  }
  return words.join(' ');
}

// MARK: - Разбор

function parse(raw, section = 'home', nowArg = new Date()) {
  const now = toDate(nowArg);
  const trimmed = trimWS(raw);
  const mt = new MaskedText(trimmed);
  stripLeadingFillers(mt);
  const norm = trimSpaces(mt.current);
  let m;

  // 0. Отмена последнего действия.
  if (Rx.test('^(?:отмени|верни|откати)\\s+(?:последнее(?:\\s+действие)?|это\\s+действие|последнюю\\s+команду|назад|как\\s+было)\\s*[.!]?$|^(?:undo|отменить\\s+последнее)$', norm)) {
    return createCommand('undo', trimmed);
  }

  // 0.1 Задачи из заметки: «создай задачи по этому плану».
  if ((m = Rx.first('^(?:выдели|выделить|вытащи|достань|извлеки|создай|сделай|составь|сформируй)\\s+(?:мне\\s+)?задачи\\s+(?:из|по)\\b|^(?:преврати|сделай)\\s+(?:эту\\s+)?заметку\\s+в\\s+задачи\\b', norm))) {
    mt.remove(m.range);
    const cmd = createCommand('extractTasks', trimmed);
    cmd.targetKind = 'note';
    const rest = mt.current;
    if (Rx.test('\\b(?:эт(?:ой|ого|у|от)|нее|него|последней)\\b', rest) || cleanTarget(mt.remainingOriginal) === '' || Rx.test('^\\s*(?:этому\\s+)?плану\\s*$', rest)) {
      cmd.refersToContext = true;
    } else {
      let t = mt.remainingOriginal;
      const p = Rx.first('^\\s*(?:заметки|заметке|плана|плану)\\s+', TextNormalizer.normalize(t));
      if (p) t = t.substring(p.range.length);
      cmd.targetText = cleanTarget(t);
    }
    return cmd;
  }
  // 1. Явный тип: «создай задачу …», «добавь туда подзадачу …», «будильник …», «цель: …».
  if ((m = Rx.first(`^(?:${createVerb}\\s+)?${filler}(${contextWords}\\s+)?${filler}${typedNoun}\\b`, norm))) {
    const noun = m.group(2);
    const ctx = m.group(1) !== null;
    return parseTyped(noun, m.range, ctx, mt, trimmed, section, now);
  }

  // 2. Завершение цели: «заверши цель X».
  if ((m = Rx.first('^(?:заверши|завершить|закрой|закрыть)\\s+(?:эту\\s+)?(?:цель|проект)\\b', norm))) {
    const cmd = createCommand('completeProject', trimmed);
    mt.remove(m.range);
    fillProjectTarget(cmd, mt);
    return cmd;
  }

  // 3. Запросы и поиск.
  if (Rx.test('^(?:покажи|показать|выведи|открой|список|какие|какое|какой|что\\s+(?:у\\s+меня|на|по|запланировано|осталось|сегодня|завтра|есть)|сколько|есть\\s+ли|мои\\s+задачи|прогресс)\\b', norm)) {
    return parseQuery(mt, trimmed, now);
  }
  if ((m = Rx.first('^(?:найди|найти|поищи|поиск|ищи|где)\\b\\s*', norm))) {
    mt.remove(m.range);
    const cmd = createCommand('search', trimmed);
    cmd.targetText = cleanTarget(mt.remainingOriginal);
    return cmd;
  }

  // 4. Статусы.
  if ((m = Rx.first('^(?:я\\s+)?(?:уже\\s+)?(?:начал|начала|начинаю|приступил|приступила|приступаю|взял\\s+в\\s+работу|взяла\\s+в\\s+работу|возьми\\s+в\\s+работу|работаю\\s+над)\\b', norm))) {
    mt.remove(m.range);
    return parseTarget('start', mt, trimmed, now);
  }
  if ((m = Rx.first('^(?:отметь|отметить|пометь|пометить|отмечай|закрой|закрыть)\\b', norm))) {
    mt.remove(m.range);
    if (Rx.test('\\b(?:в\\s+процессе|начат|в\\s+работе)', norm)) {
      const s = Rx.first('\\b(?:как\\s+)?(?:в\\s+процессе|начат\\S*|в\\s+работе)', mt.current);
      if (s) mt.remove(s.range);
      return parseTarget('start', mt, trimmed, now);
    }
    return parseTarget('complete', mt, trimmed, now);
  }
  if ((m = Rx.first('^(?:я\\s+)?(?:уже\\s+|только\\s+что\\s+)?(?:выполнил|выполнила|сделал|сделала|закончил|закончила|завершил|завершила|доделал|доделала|сделано|готово|выполнено|заверши|завершить|выполни)\\b', norm))) {
    mt.remove(m.range);
    return parseTarget('complete', mt, trimmed, now);
  }

  // 5. Перемещение в проект.
  if (Rx.test('^(?:перемести|переместить|перенеси|перенести|переведи|прикрепи)\\b.*\\b(?:в|во|к)\\s+(?:проект|цел)', norm)) {
    return parseMove(mt, trimmed, now);
  }
  // 6. Перенос, откладывание, переименование.
  if ((m = Rx.first('^(?:перенеси|перенести|сдвинь|сдвинуть|передвинь|перекинь|перекинуть|измени\\s+(?:время|дату|срок)|поменяй\\s+(?:время|дату|срок)|смени\\s+(?:время|дату))\\b', norm))) {
    mt.remove(m.range);
    return parseTarget('reschedule', mt, trimmed, now);
  }
  if ((m = Rx.first('^(?:отложи|отложить|отложим)\\b', norm))) {
    mt.remove(m.range);
    return parseTarget('postpone', mt, trimmed, now);
  }
  if ((m = Rx.first('^(?:переименуй|переименовать|измени\\s+(?:текст|название)|поменяй\\s+(?:текст|название)|исправь\\s+(?:текст|название))\\b', norm))) {
    mt.remove(m.range);
    return parseRename(mt, trimmed, now);
  }

  // 7. Будильники: включить/выключить.
  if ((m = Rx.first('^(?:отключи|выключи|отключить|выключить|останови|деактивируй)\\b', norm))) {
    mt.remove(m.range);
    if (Rx.test('напоминани', norm)) return parseTarget('cancel', mt, trimmed, now);
    const cmd = parseTarget('disableAlarm', mt, trimmed, now);
    cmd.targetKind = 'alarm';
    return cmd;
  }
  if ((m = Rx.first('^(?:включи|включить|активируй)\\b', norm))) {
    mt.remove(m.range);
    const cmd = parseTarget('enableAlarm', mt, trimmed, now);
    cmd.targetKind = 'alarm';
    return cmd;
  }

  // 8. Отмена и удаление.
  if ((m = Rx.first('^(?:отмени|отменить|отменяю|отменяем)\\b', norm))) {
    mt.remove(m.range);
    const cmd = parseTarget('cancel', mt, trimmed, now);
    if (cmd.targetKind === 'alarm') cmd.intent = 'disableAlarm';
    return cmd;
  }
  if ((m = Rx.first('^(?:удали|удалить|убери|убрать|сотри|стереть)\\b', norm))) {
    mt.remove(m.range);
    return parseTarget('delete', mt, trimmed, now);
  }

  // 9. Связи, извлечение задач, декомпозиция.
  if ((m = Rx.first('^(?:привяжи|привязать|свяжи|связать|прикрепи|прикрепить)\\b', norm))) {
    mt.remove(m.range);
    return parseLink(mt, trimmed);
  }
  if ((m = Rx.first('^(?:разбей|разбить|распиши|расписать|раздели|разделить|разложи|декомпозируй|спланируй\\s+этапы)\\b', norm))) {
    mt.remove(m.range);
    const cmd = createCommand('breakdown', trimmed);
    const s = Rx.first('\\s+на\\s+(?:этапы|шаги|подзадачи|задачи|части)\\b.*$', mt.current);
    if (s) mt.remove(s.range);
    fillProjectTarget(cmd, mt);
    return cmd;
  }

  // 10. Напоминания.
  if ((m = Rx.first('^(?:напомни|напомнить|напоминай|напомните)\\b(?:\\s+мне)?', norm))) {
    mt.remove(m.range);
    return parseReminder(mt, trimmed, now);
  }

  // 11. Будильник в начале фразы.
  if ((m = Rx.first(`^(?:(?:поставь|добавь|создай|заведи|установи|сделай|включи)\\s+)?${filler}(?:будильник|будильники)\\b|^(?:разбуди|разбудить)(?:\\s+меня)?\\b`, norm))) {
    mt.remove(m.range);
    return parseAlarm(mt, trimmed, now);
  }

  // 12. Заметки и идеи.
  if ((m = Rx.first('^(?:запиши|записать|запомни|запомнить|сохрани|сохранить|зафиксируй|note)\\b', norm))) {
    mt.remove(m.range);
    return parseNote(mt, trimmed, false);
  }

  // 13. Цели.
  if (Rx.test('\\bэто\\s+(?:моя\\s+)?(?:главная\\s+|новая\\s+|большая\\s+)?цель\\b|^(?:моя\\s+)?(?:новая\\s+|главная\\s+)?цель\\s*[:—–-]|^моя\\s+(?:новая\\s+|главная\\s+)?цель\\b|^хочу\\s+(?:поставить\\s+)?цель\\b', norm)) {
    return parseProject(mt, trimmed, now);
  }

  // 14. Входящие.
  if ((m = Rx.first('^(?:во\\s+входящие|входящие|в\\s+инбокс|инбокс)\\b[:,]?', norm))) {
    mt.remove(m.range);
    const cmd = createCommand('createInbox', trimmed);
    const text = TextNormalizer.cleanBody(mt.remainingOriginalLines);
    cmd.body = text;
    cmd.title = shortTitle(text);
    return cmd;
  }

  // 15. Добавление в проект без слова «задача»: «добавь к проекту съёмку первого ролика …».
  if ((m = Rx.first(`^(?:добавь|добавить|создай|запланируй|внеси)\\s+(?=(?:в|во|к|для)\\s+(?:проект|цел)|${contextWords}\\b)`, norm))) {
    mt.remove(m.range);
    const cmd = createCommand('createSubtask', trimmed);
    cmd.explicitSubtask = true;
    buildCreation(cmd, mt, now, true);
    return cmd;
  }

  // 16. «Надо …», «нужно …» — задача (кроме раздела заметок).
  if (section !== 'notes' && section !== 'inbox'
    && (m = Rx.first('^(?:мне\\s+)?(?:надо|нужно|необходимо|не\\s+забыть|не\\s+забудь|важно)\\b', norm))) {
    mt.remove(m.range);
    const cmd = createCommand('createTask', trimmed);
    buildCreation(cmd, mt, now, false);
    return cmd;
  }

  // 17. Будильник где-то внутри фразы.
  if (Rx.test('\\bбудильник', norm)) {
    const a = Rx.first(`(?:\\b(?:поставь|добавь|создай|заведи|установи)\\s+)?${filler}будильник\\S*`, norm);
    if (a) mt.remove(a.range);
    return parseAlarm(mt, trimmed, now);
  }

  // 18. «Добавь X», «создай X» — тип по разделу.
  if ((m = Rx.first('^(?:добавь|добавить|создай|создать|запланируй|внеси)\\b', norm))) {
    mt.remove(m.range);
    return parseDefault(mt, trimmed, section, now, true);
  }

  // 19. Без глагола — по разделу и эвристике.
  return parseDefault(mt, trimmed, section, now, false);
}

// MARK: - Типизированное создание

function parseTyped(noun, trigger, contextual, inMT, raw, section, now) {
  const mt = inMT.clone();
  mt.remove(trigger);
  const n = TextNormalizer.normalize(noun);
  switch (n) {
    case 'заметку':
    case 'заметка':
      return parseNote(mt, raw, false);
    case 'идею':
    case 'идея':
    case 'мысль':
      return parseNote(mt, raw, n !== 'мысль');
    case 'цель':
    case 'проект': {
      const cmd = parseProject(mt, raw, now);
      if (n === 'проект') cmd.targetKind = 'project';
      return cmd;
    }
    case 'напоминание':
      return parseReminder(mt, raw, now, true);
    case 'будильник':
      return parseAlarm(mt, raw, now);
    default:
      break;
  }
  const isSub = n.startsWith('подзадач') || n.startsWith('этап') || n.startsWith('шаг');
  // Список: «добавь этапы: A, B, C».
  const rest = mt.current;
  if ((n.endsWith('и') || n === 'этапы' || n === 'шаги' || n === 'задачи') && (Rx.test(':', rest) || Rx.test(',', rest))) {
    const cmd = createCommand('addSubtasks', raw);
    cmd.explicitSubtask = isSub || contextual;
    cmd.projectFromContext = contextual;
    extractProjectMention(cmd, mt);
    const text = mt.remainingOriginal;
    let listPart;
    const idx = text.indexOf(':');
    if (idx >= 0) {
      const before = text.substring(0, idx);
      if (cmd.projectText === null && trimSpaces(before) !== '') {
        const tmp = new MaskedText(before);
        const probe = createCommand('addSubtasks', raw);
        extractProjectMention(probe, tmp);
        if (probe.projectText !== null || probe.projectFromContext) {
          cmd.projectText = probe.projectText;
          cmd.projectFromContext = cmd.projectFromContext || probe.projectFromContext;
        }
      }
      listPart = text.substring(idx + 1);
    } else {
      listPart = text;
    }
    cmd.items = listPart.split(/[,;\n]/).map((s) => TextNormalizer.cleanTitle(s)).filter((s) => s.length > 0);
    return cmd;
  }
  const cmd = createCommand(isSub || contextual ? 'createSubtask' : 'createTask', raw);
  cmd.explicitSubtask = isSub;
  cmd.projectFromContext = contextual;
  // «Задача: Снимать видео про YouTube. Снять первый ролик сегодня в 21:00.»
  const remaining = mt.remainingOriginal;
  let dot;
  if (Rx.test('^\\s*[:—–-]', remaining) && (dot = Rx.first('^\\s*[:—–-]\\s*([^.!?\\n]+)[.!?\\n]\\s*(\\S.*)$', remaining))) {
    const parent = TextNormalizer.cleanTitle(dot.group(1) ?? '');
    const child = dot.group(2) ?? '';
    if (parent !== '' && TextNormalizer.trimPunctuation(child) !== '') {
      const sub = createCommand('createSubtask', raw);
      sub.explicitSubtask = true;
      sub.projectText = parent;
      sub.createMissingProject = true;
      buildCreation(sub, new MaskedText(child), now, false);
      return sub;
    }
  }
  buildCreation(cmd, mt, now, false);
  if (cmd.projectText !== null || cmd.projectFromContext) cmd.intent = 'createSubtask';
  return cmd;
}

/** Заполняет название, дату, модификаторы (будильник/напоминание за N минут), проект. */
function buildCreation(cmd, inMT, now, guessNominative) {
  const mt = inMT.clone();
  extractModifiers(cmd, mt, true, true);
  cmd.schedule = DateTimeExtractor.extract(mt, now);
  extractProjectMention(cmd, mt);
  let title = stripLeadingNoise(mt.remainingOriginal);
  if (guessNominative) title = nominativeGuess(title);
  cmd.title = TextNormalizer.cleanTitle(title);
  if (cmd.title === '') cmd.title = null;
}

/** «и поставь будильник за 5 минут», «с напоминанием за час», «оставь будильник». */
function extractModifiers(cmd, mt, allowAlarm, allowReminder) {
  const num = DateTimeExtractor.num;
  let m;
  if (allowAlarm && (m = Rx.first(`(?:\\s*,?\\s*(?:и|а\\s+также|плюс)\\s+)?(?:(?:поставь|добавь|сделай|заведи|создай|установи)\\s+)?(?:мне\\s+)?(?:(?:подходящий|еще|ещё|и)\\s+)?(?:с\\s+)?будильник(?:ом)?\\s+за\\s+(?:${num}\\s+)?${offsetUnit}\\b(?:\\s+до\\s+(?:этого|него|нее|начала|события|старта))?`, mt.current))) {
    cmd.alarmOffset = offsetMinutes(m.group(1), m.group(2));
    mt.remove(m.range);
  }
  if (allowReminder && (m = Rx.first(`(?:\\s*,?\\s*(?:и|а\\s+также|плюс)\\s+)?(?:(?:напомни|напомнить|поставь\\s+напоминание|добавь\\s+напоминание)|(?:с\\s+)?напоминанием)\\s+(?:мне\\s+)?за\\s+(?:${num}\\s+)?${offsetUnit}\\b(?:\\s+до\\s+(?:этого|него|нее|начала|события|старта))?`, mt.current))) {
    cmd.reminderOffset = offsetMinutes(m.group(1), m.group(2));
    mt.remove(m.range);
  }
  if ((m = Rx.first('(?:\\s*,?\\s*(?:но|и)\\s+)?(?:оставь|сохрани|не\\s+трогай|не\\s+удаляй|не\\s+отключай)\\s+будильник\\S*|будильник\\S*\\s+(?:оставь|не\\s+трогай|не\\s+удаляй|не\\s+отключай)', mt.current))) {
    cmd.keepAlarms = true;
    mt.remove(m.range);
  }
}

/** Упоминание проекта: «в проект YouTube», «к цели «Спорт»», «к проекту» (без названия — из контекста). */
function extractProjectMention(cmd, mt) {
  const projWord = '(?:проект(?:у|а|е)?|цел(?:ь|и|ью|ям))';
  let m;
  // В кавычках — где угодно.
  if ((m = Rx.first(`\\b(?:в|во|к|для|из)\\s+${projWord}\\s+[«"“]([^»"”]+)[»"”]`, mt.current))) {
    cmd.projectText = TextNormalizer.cleanTitle(mt.originalIn(m.groups[1]));
    mt.remove(m.range);
    return;
  }
  // «в проект YouTube задачу X»
  if ((m = Rx.first(`^\\s*(?:в|во|к|для)\\s+${projWord}\\s+(.+?)\\s+(?:задачу|подзадачу|этап|шаг|дело)\\s+`, mt.current))) {
    cmd.projectText = TextNormalizer.cleanTitle(mt.originalIn(m.groups[1]));
    mt.remove(m.range);
    return;
  }
  // В начале без названия: «к проекту съёмку первого ролика».
  if ((m = Rx.first(`^\\s*(?:в|во|к|для)\\s+(?:этот\\s+|эту\\s+|мой\\s+|мою\\s+|моему\\s+|моей\\s+|текущий\\s+|текущему\\s+|текущей\\s+)?${projWord}\\b`, mt.current))) {
    cmd.projectFromContext = true;
    mt.remove(m.range);
    return;
  }
  // В конце: «… в проект YouTube», «… к цели».
  if ((m = Rx.first(`\\s(?:в|во|к|для)\\s+(?:этот\\s+|эту\\s+|мой\\s+|мою\\s+|моему\\s+|моей\\s+)?${projWord}(?:\\s+(.+?))?\\s*[.!]?\\s*$`, mt.current))) {
    if (m.groups.length > 1 && m.groups[1] !== null) {
      const name = TextNormalizer.cleanTitle(mt.originalIn(m.groups[1]));
      if (name !== '') cmd.projectText = name; else cmd.projectFromContext = true;
    } else {
      cmd.projectFromContext = true;
    }
    mt.remove(m.range);
    return;
  }
  // Указатели контекста: «туда», «к ней».
  if ((m = Rx.first(`^\\s*${contextWords}\\b|\\s${contextWords}\\s*$`, mt.current))) {
    cmd.projectFromContext = true;
    mt.remove(m.range);
  }
}

// MARK: - Отдельные типы

function parseProject(inMT, raw, now) {
  const mt = inMT.clone();
  const cmd = createCommand('createProject', raw);
  for (const pattern of [
    '[.,;!—–-]?\\s*это\\s+(?:моя\\s+)?(?:главная\\s+|новая\\s+|большая\\s+)?цель\\s*[.!]?',
    '^\\s*(?:моя\\s+)?(?:новая\\s+|главная\\s+)?цель\\s*[:—–-]?',
    '^\\s*(?:хочу\\s+)?(?:поставить\\s+)?цель\\s*[:—–-]?',
    '^\\s*[:—–-]',
  ]) {
    const m = Rx.first(pattern, mt.current);
    if (m) mt.remove(m.range);
  }
  const w = Rx.first('^\\s*(?:я\\s+)?(?:хочу|хотел\\s+бы|хотела\\s+бы|планирую|собираюсь|мечтаю)\\s+', mt.current);
  if (w) mt.remove(w.range);
  // Срок цели: «к концу месяца», «до 1 марта».
  cmd.schedule = DateTimeExtractor.extract(mt, now);
  const title = TextNormalizer.cleanTitle(mt.remainingOriginal);
  cmd.title = title === '' ? null : title;
  return cmd;
}

function parseNote(inMT, raw, isIdea) {
  const mt = inMT.clone();
  const cmd = createCommand('createNote', raw);
  cmd.isIdea = isIdea;
  let m;
  if ((m = Rx.first('^\\s*(?:мне\\s+)?(?:идею|идея|мысль|заметку|заметка|в\\s+заметки)\\b', mt.current))) {
    cmd.isIdea = cmd.isIdea || Rx.test('иде', m.text);
    mt.remove(m.range);
  }
  if ((m = Rx.first('^\\s*[,:—–-]?\\s*(?:что|о\\s+том,?\\s+что)?\\s*[,:]?', mt.current)) && m.range.length > 0) {
    mt.remove(m.range);
  }
  const body = TextNormalizer.cleanBody(mt.remainingOriginalLines);
  cmd.body = body;
  cmd.title = shortTitle(body);
  return cmd;
}

function parseReminder(inMT, raw, now, nounForm = false) {
  const mt = inMT.clone();
  const cmd = createCommand('createReminder', raw);
  extractModifiers(cmd, mt, true, false);
  const num = DateTimeExtractor.num;
  let m;
  // «напомни за 30 минут до съёмки» / «напомни об этом за час».
  if ((m = Rx.first(`\\bза\\s+(?:${num}\\s+)?${offsetUnit}\\b(?:\\s+до\\s+(.+))?$`, mt.current))) {
    cmd.reminderOffset = offsetMinutes(m.group(1), m.group(2));
    if (m.groups.length > 3 && m.groups[3] !== null) {
      cmd.targetText = cleanTarget(mt.originalIn(m.groups[3]));
    }
    mt.remove(m.range);
  }
  cmd.schedule = DateTimeExtractor.extract(mt, now);
  if ((m = Rx.first('^\\s*(?:об\\s+этом|о\\s+ней|о\\s+нем|про\\s+это|про\\s+нее|про\\s+него|об\\s+этой\\s+задаче|про\\s+эту\\s+задачу|это)\\s*$', mt.current))) {
    mt.remove(m.range);
    cmd.refersToContext = true;
  }
  let title = stripLeadingNoise(mt.remainingOriginal);
  if ((m = Rx.first('^(?:мне\\s+)?(?:что(?:бы)?\\s+)?(?:надо\\s+|нужно\\s+)?', TextNormalizer.normalize(title))) && m.range.length > 0) {
    title = title.substring(m.range.length);
  }
  title = TextNormalizer.cleanTitle(title);
  if (cmd.reminderOffset !== null && cmd.targetText === null && title !== '') {
    // «напомни про съёмку за 30 минут» — сигнал к существующей задаче.
    let t = title;
    const p = Rx.first('^(?:про|о|об)\\s+', TextNormalizer.normalize(t));
    if (p) t = t.substring(p.range.length);
    cmd.targetText = cleanTarget(t);
    title = '';
  }
  if (cmd.reminderOffset !== null || cmd.refersToContext || (nounForm && title === '' && !scheduleIsEmpty(cmd.schedule))) {
    if (cmd.targetText === null) cmd.refersToContext = true;
    cmd.intent = 'addReminderToTask';
  }
  cmd.title = title === '' ? null : title;
  return cmd;
}

function parseAlarm(inMT, raw, now) {
  const mt = inMT.clone();
  const cmd = createCommand('createAlarm', raw);
  const num = DateTimeExtractor.num;
  let m;
  if ((m = Rx.first(`\\bза\\s+(?:${num}\\s+)?${offsetUnit}\\b(?:\\s+до\\s+(.+))?`, mt.current))) {
    cmd.alarmOffset = offsetMinutes(m.group(1), m.group(2));
    if (m.groups.length > 3 && m.groups[3] !== null) {
      const target = mt.originalIn(m.groups[3]);
      if (Rx.test('^\\s*(?:этого|него|нее|неё|этой\\s+задачи|начала|события|старта)\\s*[.!]?\\s*$', TextNormalizer.normalize(target))) {
        cmd.refersToContext = true;
      } else {
        cmd.targetText = cleanTarget(target);
      }
    } else {
      cmd.refersToContext = true;
    }
    mt.remove(m.range);
    return cmd;
  }
  cmd.schedule = DateTimeExtractor.extract(mt, now);
  let label = stripLeadingNoise(mt.remainingOriginal);
  if ((m = Rx.first('^(?:меня\\s+)?(?:на|с\\s+подписью|подпись|с\\s+названием)?\\s*[:—–-]?\\s*', TextNormalizer.normalize(label))) && m.range.length > 0
    && !Rx.test('^на\\s', TextNormalizer.normalize(label))) {
    label = label.substring(m.range.length);
  }
  label = TextNormalizer.cleanTitle(label);
  cmd.title = label === '' ? null : label;
  return cmd;
}

function parseQuery(inMT, raw, now) {
  const mt = inMT.clone();
  const cmd = createCommand('query', raw);
  const norm = mt.current;
  const schedule = DateTimeExtractor.extract(mt, now);
  cmd.schedule = schedule;
  const today = dueFromDate(now, false);
  let m;
  if (schedule.date && isSameDay(schedule.date, today)) {
    cmd.query = 'today';
  } else if (schedule.date) {
    cmd.query = 'tomorrow';
    cmd.resolvedDue = schedule.date;
  } else if (Rx.test('просроч', norm)) {
    cmd.query = 'overdue';
  } else if (Rx.test('(?:выполненн|сделанн|завершенн|законченн|готовые|архив)', norm) && !Rx.test('невыполн|незаверш', norm)) {
    cmd.query = 'completed';
  } else if (Rx.test('будильник', norm)) {
    cmd.query = 'alarms';
  } else if (Rx.test('напоминани', norm)) {
    cmd.query = 'reminders';
  } else if (Rx.test('входящ', norm)) {
    cmd.query = 'inbox';
  } else if (Rx.test('заметк|иде[ия]', norm)) {
    cmd.query = 'notes';
    if ((m = Rx.first('\\b(?:про|о|об|по)\\s+(.+)$', mt.current))) {
      cmd.targetText = cleanTarget(mt.originalIn(m.groups[1]));
    }
  } else if ((m = Rx.first('задач\\S*\\s+(?:по|в|из|для)?\\s*(?:проект\\S*|цел\\S*)\\s+(.+)$', mt.current))) {
    cmd.query = 'projectTasks';
    cmd.projectText = cleanTarget(mt.originalIn(m.groups[1]));
  } else if (Rx.test('цел|проект|прогресс', norm)) {
    cmd.query = 'projects';
    if ((m = Rx.first('(?:прогресс|цел\\S*|проект\\S*)\\s+(?:по\\s+)?(?:цели\\s+|проекту\\s+)?(.+)$', mt.current))) {
      const name = cleanTarget(mt.originalIn(m.groups[1]));
      if (name !== '') {
        cmd.projectText = name;
        cmd.query = 'projectTasks';
      }
    }
  } else {
    cmd.query = 'openTasks';
  }
  return cmd;
}

const KINDS = [
  ['будильник\\S*', 'alarm'], ['напоминани\\S*', 'reminder'], ['заметк\\S*|иде[юяи]\\b', 'note'],
  ['проект\\S*|цел(?:ь|и)\\b', 'project'], ['подзадач\\S*|задач\\S*|этап\\S*|дело\\b', 'task'],
];
const ORDINALS = [['перв', 1], ['втор', 2], ['трет', 3], ['четверт', 4], ['пят', 5], ['шест', 6], ['седьм', 7], ['последн', -1]];

/** Поиск существующей сущности: «первую задачу», «эту задачу», «съёмку первого ролика». */
function parseTarget(intent, inMT, raw, now) {
  const mt = inMT.clone();
  const cmd = createCommand(intent, raw);
  extractModifiers(cmd, mt, intent === 'reschedule', false);
  let m;
  // Статусные слова.
  if ((m = Rx.first('\\b(?:как\\s+)?(?:выполненн(?:ой|ым|ую|ое|ая)|сделанн(?:ой|ым|ую|ое)|готов(?:ой|ым|ую)|завершенн(?:ой|ым|ую))\\b', mt.current))) {
    mt.remove(m.range);
  }
  if ((m = Rx.first('\\b(отмененн|отменен|завершенн|выполненн|архивн)\\S*', mt.current))) {
    cmd.targetStatusHint = TextNormalizer.normalize(m.group(1));
    mt.remove(m.range);
  }
  if (intent === 'reschedule' || intent === 'postpone') {
    cmd.schedule = DateTimeExtractor.extract(mt, now);
    if ((m = Rx.first('\\s+на\\s*$', mt.current))) mt.remove(m.range);
  }
  // Порядковый номер: «первую задачу», «задачу 2», «последнее напоминание».
  if ((m = Rx.first('\\b(перв|втор|трет|четверт|пят|шест|седьм|последн)(?:ую|ый|ое|ой|юю|ий|ее|ая|ья|ье|ьей)\\s+(задач\\S*|подзадач\\S*|этап\\S*|напоминани\\S*|будильник\\S*|заметк\\S*|пункт\\S*|дело)', mt.current))) {
    const stem = TextNormalizer.normalize(m.group(1));
    cmd.ordinal = ORDINALS.find(([s]) => s === stem)?.[1] ?? null;
    mt.remove(m.range);
  } else if ((m = Rx.first('\\b(?:задач\\S*|пункт\\S*|номер|№)\\s*(\\d{1,3})\\b', mt.current))) {
    cmd.ordinal = parseIntStrict(m.group(1));
    mt.remove(m.range);
  }
  const lowerRaw = raw.toLowerCase();
  if (cmd.ordinal !== null && Rx.test('напоминани', lowerRaw)) cmd.targetKind = 'reminder';
  if (cmd.ordinal !== null && Rx.test('будильник', lowerRaw)) cmd.targetKind = 'alarm';
  if (cmd.ordinal !== null && Rx.test('заметк', lowerRaw)) cmd.targetKind = 'note';
  // Указатели: «эту задачу», «это», «её».
  if ((m = Rx.first('^\\s*(?:эт(?:у|от|о|ого|ой)|ее|её|его|нее|него|последн(?:юю|ий|ее))(?:\\s+(?:задачу|подзадачу|напоминание|будильник|заметку|цель|проект|дело))?\\s*$', mt.current))) {
    cmd.refersToContext = true;
    for (const [pattern, kind] of KINDS) {
      if (Rx.test(pattern, m.text)) {
        cmd.targetKind = kind;
        break;
      }
    }
    mt.remove(m.range);
  }
  if (cmd.targetKind === null) {
    for (const [pattern, kind] of KINDS) {
      let k = Rx.first(`^\\s*(?:${pattern})(?:\\s+(?:про|о|об|с|на|для))?`, mt.current);
      if (k) {
        cmd.targetKind = kind;
        mt.remove(k.range);
        break;
      }
      k = Rx.first(`\\s(?:${pattern})\\s*$`, mt.current);
      if (k) {
        cmd.targetKind = kind;
        mt.remove(k.range);
        break;
      }
    }
  }
  const target = cleanTarget(mt.remainingOriginal);
  if (target !== '' && !cmd.refersToContext) {
    cmd.targetText = target;
  } else if (target === '' && cmd.ordinal === null && cmd.targetStatusHint === null) {
    cmd.refersToContext = true;
  }
  return cmd;
}

function parseMove(inMT, raw) {
  const mt = inMT.clone();
  const cmd = createCommand('move', raw);
  let m;
  if ((m = Rx.first('^\\s*(?:перемести|переместить|перенеси|перенести|переведи|прикрепи)\\s+', mt.current))) mt.remove(m.range);
  extractProjectMention(cmd, mt);
  if ((m = Rx.first('^\\s*(?:задачу|подзадачу|заметку|этап)\\s+', mt.current))) {
    cmd.targetKind = Rx.test('заметк', m.text) ? 'note' : 'task';
    mt.remove(m.range);
  }
  const target = cleanTarget(mt.remainingOriginal);
  if (target === '' || Rx.test('^(?:эт(?:у|от|о)|ее|её|его)$', TextNormalizer.normalize(target))) {
    cmd.refersToContext = true;
  } else {
    cmd.targetText = target;
  }
  return cmd;
}

function parseRename(inMT, raw, now) {
  const cmd = parseTarget('rename', inMT, raw, now);
  const source = cmd.targetText ?? '';
  // «X в Y» / «X на Y»: новое название — после последнего « на » или « в ».
  const norm = TextNormalizer.normalize(source);
  let split = norm.lastIndexOf(' на ');
  let splitLength = 4;
  if (split < 0) {
    split = norm.lastIndexOf(' в ');
    splitLength = 3;
  }
  if (split >= 0) {
    cmd.targetText = cleanTarget(source.substring(0, split));
    cmd.newTitle = TextNormalizer.cleanTitle(source.substring(split + splitLength));
    if (cmd.targetText === '' || Rx.test('^(?:эт(?:у|от|о)|ее|её|его)$', TextNormalizer.normalize(cmd.targetText ?? ''))) {
      cmd.targetText = null;
      cmd.refersToContext = true;
    } else {
      cmd.refersToContext = false;
    }
  } else if (source.includes(':')) {
    const parts = source.split(':').filter((s) => s.length > 0);
    const last = parts[parts.length - 1];
    if (last !== undefined) {
      cmd.newTitle = TextNormalizer.cleanTitle(last);
      cmd.targetText = null;
      cmd.refersToContext = true;
    }
  }
  return cmd;
}

function parseLink(inMT, raw) {
  const mt = inMT.clone();
  const cmd = createCommand('link', raw);
  extractProjectMention(cmd, mt);
  const m = Rx.first('^\\s*(?:эту|этот|это)?\\s*(заметку|задачу|идею)\\b', mt.current);
  if (m) {
    cmd.targetKind = Rx.test('задач', m.text) ? 'task' : 'note';
    if (Rx.test('эт', m.text)) cmd.refersToContext = true;
    mt.remove(m.range);
  }
  const target = cleanTarget(mt.remainingOriginal);
  if (target === '') cmd.refersToContext = true; else cmd.targetText = target;
  return cmd;
}

function fillProjectTarget(cmd, mt) {
  let name = mt.remainingOriginal;
  const m = Rx.first('^\\s*(?:цель|проект|цели|проекта)\\s+', TextNormalizer.normalize(name));
  if (m) name = name.substring(m.range.length);
  const cleaned = cleanTarget(name);
  if (cleaned === '' || Rx.test('^(?:эт(?:у|от|о)|ее|её|его|мою|мой)(?:\\s+(?:цель|проект))?$', TextNormalizer.normalize(cleaned))) {
    cmd.projectFromContext = true;
  } else {
    cmd.projectText = cleaned;
  }
}

function parseDefault(inMT, raw, section, now, guessNominative) {
  const cmd = parseDefaultInner(inMT, raw, section, now, guessNominative);
  cmd.fallback = !guessNominative;
  return cmd;
}

function inboxCommand(inMT, raw) {
  const cmd = createCommand('createInbox', raw);
  const text = TextNormalizer.cleanBody(inMT.remainingOriginalLines);
  cmd.body = text;
  cmd.title = shortTitle(text);
  return cmd;
}

function parseDefaultInner(inMT, raw, section, now, guessNominative) {
  switch (section) {
    case 'notes':
      return parseNote(inMT, raw, false);
    case 'inbox':
      return inboxCommand(inMT, raw);
    case 'reminders':
      return parseReminder(inMT, raw, now);
    case 'alarms':
      return parseAlarm(inMT, raw, now);
    case 'projects':
      return parseProject(inMT, raw, now);
    case 'projectDetail': {
      const cmd = createCommand('createSubtask', raw);
      cmd.projectFromContext = true;
      buildCreation(cmd, inMT, now, guessNominative);
      return cmd;
    }
    case 'tasks': {
      const cmd = createCommand('createTask', raw);
      buildCreation(cmd, inMT, now, guessNominative);
      if (cmd.projectText !== null) cmd.intent = 'createSubtask';
      return cmd;
    }
    default: {
      const cmd = createCommand('createTask', raw);
      buildCreation(cmd, inMT, now, guessNominative);
      if (cmd.projectText !== null) cmd.intent = 'createSubtask';
      // Без даты, без глагола-действия и длинный текст — во «Входящие».
      if (scheduleIsEmpty(cmd.schedule) && cmd.projectText === null && !cmd.projectFromContext && !guessNominative
        && !looksActionable(cmd.title ?? '')) {
        return inboxCommand(inMT, raw);
      }
      return cmd;
    }
  }
}

/** Разбор русской фразы в структурированную команду. */
export const CommandParser = {
  parse,
  cleanTarget,
  stripLeadingNoise,
  shortTitle,
  looksActionable,
  nominativeGuess,
  offsetMinutes,
};

export { parse, cleanTarget, stripLeadingNoise, shortTitle, looksActionable, nominativeGuess };
