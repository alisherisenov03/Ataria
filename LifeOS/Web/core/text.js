// Порт NLP/TextTools.swift: нормализация, стемминг, регулярные выражения, «вырезаемый» текст.

import { charCount, dropLast, dropFirst } from './util.js';

// MARK: - Наборы символов

const WS_RE = /^\s$/u;
/** Пробелы и переводы строк (`CharacterSet.whitespacesAndNewlines`). */
function isWhitespaceOrNewline(ch) {
  return WS_RE.test(ch);
}
/** Только пробелы и табуляция (`CharacterSet.whitespaces`). */
function isWhitespace(ch) {
  return ch === '\t' || /^\p{Zs}$/u.test(ch);
}

function trimWhere(text, predicate) {
  const chars = [...text];
  let start = 0;
  let end = chars.length;
  while (start < end && predicate(chars[start])) start++;
  while (end > start && predicate(chars[end - 1])) end--;
  return chars.slice(start, end).join('');
}

/** `trimmingCharacters(in: .whitespacesAndNewlines)` */
export function trimWS(text) {
  return trimWhere(text, isWhitespaceOrNewline);
}
/** `trimmingCharacters(in: .whitespaces)` */
export function trimSpaces(text) {
  return trimWhere(text, isWhitespace);
}

const PUNCT = new Set([...'.,;:!?-–—«»"\'()']);
const BODY_PUNCT = new Set([...',;:—–-']);

// MARK: - Нормализация

export const TextNormalizer = {
  /**
   * Нижний регистр, «ё» → «е». Длина строки в UTF-16 сохраняется, поэтому диапазоны,
   * найденные в нормализованном тексте, применимы к исходному.
   */
  normalize(text) {
    let result = '';
    for (const ch of text) {
      const lower = ch.toLowerCase();
      if (lower.length === ch.length) {
        result += lower === 'ё' ? 'е' : lower;
      } else {
        result += ch;
      }
    }
    return result;
  },

  /** Слова (буквы и цифры) в нормализованном виде. */
  words(text) {
    return TextNormalizer.normalize(text).split(/[^\p{L}\p{M}\p{N}]+/u).filter((w) => w.length > 0);
  },

  collapseSpaces(text) {
    return text.split(/\s+/u).filter((w) => w.length > 0).join(' ');
  },

  /** Убирает пробелы и знаки препинания по краям. */
  trimPunctuation(text) {
    return trimWhere(text, (ch) => isWhitespaceOrNewline(ch) || PUNCT.has(ch));
  },

  capitalizeFirst(text) {
    if (!text) return text;
    const cp = text.codePointAt(0);
    const first = String.fromCodePoint(cp);
    return first.toUpperCase() + text.slice(first.length);
  },

  /** Текст заметки: края без мусора, первая буква заглавная, переносы строк сохраняются. */
  cleanBody(text) {
    return TextNormalizer.capitalizeFirst(trimWhere(text, (ch) => isWhitespaceOrNewline(ch) || BODY_PUNCT.has(ch)));
  },

  /** Аккуратно приводит фрагмент к виду названия. */
  cleanTitle(text) {
    return TextNormalizer.capitalizeFirst(TextNormalizer.trimPunctuation(TextNormalizer.collapseSpaces(text)));
  },
};

// MARK: - Стемминг

const ENDINGS = [
  'иями', 'ями', 'ами', 'ого', 'его', 'ому', 'ему', 'ыми', 'ими', 'ией', 'ость', 'ости', 'ться', 'тся',
  'ешь', 'ете', 'ует', 'уют', 'ают', 'яют', 'ала', 'ила', 'ыла', 'ела', 'али', 'или', 'ыли', 'ели',
  'ать', 'ять', 'ить', 'еть', 'уть', 'ыть', 'ова', 'ева', 'ые', 'ие', 'ый', 'ий', 'ой', 'ая', 'яя',
  'ое', 'ее', 'ую', 'юю', 'ах', 'ях', 'ов', 'ев', 'ей', 'ом', 'ем', 'ам', 'ям', 'ешь', 'ла', 'ли',
  'а', 'я', 'о', 'е', 'ы', 'и', 'у', 'ю', 'ь', 'й',
].sort((a, b) => charCount(b) - charCount(a));

const PREFIXES = ['пере', 'под', 'при', 'раз', 'рас', 'про', 'по', 'вы', 'за', 'до', 'от', 'на', 'об', 'с'];

function commonPrefixLength(a, b) {
  const x = [...a];
  const y = [...b];
  let n = 0;
  while (n < x.length && n < y.length && x[n] === y[n]) n++;
  return n;
}

function hasCyrillic(w) {
  for (const ch of w) {
    const v = ch.codePointAt(0);
    if (v >= 0x0400 && v <= 0x04ff) return true;
  }
  return false;
}

/**
 * Упрощённый стеммер для русского языка: отбрасывает типичные окончания.
 */
export const Stemmer = {
  stem(word) {
    const w = TextNormalizer.normalize(word);
    if (!(charCount(w) > 3 && hasCyrillic(w))) return w;
    for (const ending of ENDINGS) {
      if (w.endsWith(ending)) {
        const stem = dropLast(w, charCount(ending));
        if (charCount(stem) >= 3) return stem;
      }
    }
    return w;
  },

  /** Совпадение основ: равны либо одна является началом другой (не короче 4 символов). */
  matches(a, b) {
    if (a === b) return true;
    const [short, long] = charCount(a) <= charCount(b) ? [a, b] : [b, a];
    if (charCount(short) >= 4 && long.startsWith(short)) return true;
    for (const prefix of PREFIXES) {
      for (const [x, y] of [[a, b], [b, a]]) {
        if (!x.startsWith(prefix)) continue;
        const stripped = dropFirst(x, charCount(prefix));
        if (charCount(stripped) >= 4 && charCount(y) >= 4 && commonPrefixLength(stripped, y) >= 4) return true;
      }
    }
    return false;
  },

  commonPrefixLength,

  /** Слова, которые не несут смысла при сопоставлении. */
  stopWords: new Set([
    'и', 'в', 'во', 'на', 'с', 'со', 'к', 'ко', 'по', 'за', 'до', 'из', 'от', 'у', 'о', 'об', 'про', 'для', 'что',
    'это', 'этот', 'эту', 'эта', 'этого', 'этой', 'мне', 'меня', 'мой', 'моя', 'мою', 'моего', 'моей', 'моему',
    'я', 'мы', 'ты', 'он', 'она', 'оно', 'они', 'его', 'ее', 'их', 'а', 'но', 'или', 'же', 'бы', 'ли', 'не',
    'задачу', 'задача', 'задачи', 'задаче', 'подзадачу', 'подзадача', 'напоминание', 'напоминания', 'заметку',
    'заметка', 'цель', 'цели', 'проект', 'проекта', 'проекту', 'будильник', 'будильника', 'пожалуйста', 'все',
    'всё', 'как', 'уже', 'тоже', 'также', 'надо', 'нужно', 'чтобы', 'там', 'тут', 'туда', 'сюда',
  ]),

  /** Значимые основы текста. */
  significantStems(text) {
    return TextNormalizer.words(text).filter((w) => !Stemmer.stopWords.has(w)).map((w) => Stemmer.stem(w));
  },

  /** Доля значимых основ запроса, найденных в кандидате (0…1). */
  similarity(query, candidate) {
    const q = Stemmer.significantStems(query);
    if (q.length === 0) return 0;
    const c = Stemmer.significantStems(candidate);
    if (c.length === 0) return 0;
    const matched = q.filter((qs) => c.some((cs) => Stemmer.matches(qs, cs))).length;
    let score = matched / q.length;
    const covered = c.filter((cs) => q.some((qs) => Stemmer.matches(cs, qs))).length;
    if (covered === c.length) score += 0.05;
    return score;
  },
};

// MARK: - Регулярные выражения

// ICU (NSRegularExpression) считает границей слова переход между \w и \W, где \w — Unicode-буквы,
// метки, цифры и соединители. В JS `\b` работает только с ASCII, поэтому заменяем его на lookaround.
const WORD = '[\\p{Alphabetic}\\p{M}\\p{Nd}\\p{Pc}\\u200c\\u200d]';
const BOUNDARY = `(?:(?<=${WORD})(?!${WORD})|(?<!${WORD})(?=${WORD}))`;

function convertPattern(pattern) {
  let out = '';
  let inClass = false;
  for (let i = 0; i < pattern.length; i++) {
    const c = pattern[i];
    if (c === '\\') {
      const n = pattern[i + 1];
      if (n === 'b' && !inClass) {
        out += BOUNDARY;
      } else {
        out += c + (n ?? '');
      }
      i++;
      continue;
    }
    if (c === '[' && !inClass) inClass = true;
    else if (c === ']' && inClass) inClass = false;
    out += c;
  }
  return out;
}

const cache = new Map();
const cacheGlobal = new Map();

function compile(pattern, global) {
  const map = global ? cacheGlobal : cache;
  let r = map.get(pattern);
  if (!r) {
    r = new RegExp(convertPattern(pattern), global ? 'giud' : 'iud');
    map.set(pattern, r);
  }
  return r;
}

/**
 * Результат совпадения в терминах UTF-16: `range` и `groups` — `{location, length}` или `null`
 * (аналог `NSRange` с `NSNotFound`).
 */
function wrap(m, source) {
  const groups = m.indices.map((r) => (r ? { location: r[0], length: r[1] - r[0] } : null));
  return {
    range: groups[0],
    groups,
    text: m[0],
    group(i) {
      const g = i < groups.length ? groups[i] : null;
      return g ? source.substring(g.location, g.location + g.length) : null;
    },
  };
}

export const Rx = {
  regex(pattern) {
    return compile(pattern, false);
  },
  first(pattern, text) {
    const m = compile(pattern, false).exec(text);
    return m ? wrap(m, text) : null;
  },
  all(pattern, text) {
    const r = compile(pattern, true);
    return [...text.matchAll(r)].map((m) => wrap(m, text));
  },
  test(pattern, text) {
    return Rx.first(pattern, text) !== null;
  },
};

// MARK: - Вырезаемый текст

/**
 * Текст, из которого можно «вырезать» распознанные фрагменты. Нормализованная и исходная строки
 * имеют одинаковую длину в UTF-16, поэтому диапазоны совместимы.
 * В Swift — значимый тип: копии делаются явно через `clone()`.
 */
export class MaskedText {
  constructor(text) {
    this.original = text;
    this.normalized = TextNormalizer.normalize(text);
    this.mask = new Array(text.length).fill(true);
  }

  clone() {
    const c = Object.create(MaskedText.prototype);
    c.original = this.original;
    c.normalized = this.normalized;
    c.mask = this.mask.slice();
    return c;
  }

  /** Нормализованный текст, где вырезанные места заменены пробелами (диапазоны сохраняются). */
  get current() {
    let s = '';
    for (let i = 0; i < this.normalized.length; i++) s += this.mask[i] ? this.normalized[i] : ' ';
    return s;
  }

  remove(range) {
    if (!range) return;
    const end = Math.min(range.location + range.length, this.mask.length);
    for (let i = range.location; i < end; i++) this.mask[i] = false;
  }

  #maskedOriginal(from = 0, to = this.original.length) {
    let s = '';
    for (let i = from; i < to; i++) s += this.mask[i] ? this.original[i] : ' ';
    return s;
  }

  /** Оставшийся исходный текст (с сохранением регистра). */
  get remainingOriginal() {
    return TextNormalizer.collapseSpaces(this.#maskedOriginal());
  }

  /** Оставшийся исходный текст с сохранением переносов строк (для заметок). */
  get remainingOriginalLines() {
    const text = this.#maskedOriginal();
    return text
      .split('\n')
      .map((line) => line.split(/[\t\p{Zs}]/u).filter((w) => w.length > 0).join(' '))
      .filter((line) => line.length > 0)
      .join('\n');
  }

  /** Исходный текст в диапазоне, без вырезанных частей. */
  originalIn(range) {
    return TextNormalizer.collapseSpaces(this.#maskedOriginal(range.location, range.location + range.length));
  }
}
