// Порт NLP/Classifier.swift: направления жизни, теги, подходящий проект.

import { charCount } from './util.js';
import { TextNormalizer, Stemmer, Rx } from './text.js';
import { DefaultAreas } from './model.js';
import { fallbackArea, area as areaByID, activeProjects } from './db.js';

/** Смысловые теги и их ключевые основы. */
const tagConcepts = [
  { name: 'YouTube', keys: ['youtube', 'ютуб', 'канал', 'блог'] },
  { name: 'видео', keys: ['видео', 'ролик', 'монтаж', 'съемк', 'снять', 'сниму', 'снимать', 'смонтир', 'shorts', 'reels'] },
  { name: 'английский', keys: ['англ', 'english'] },
  { name: 'спорт', keys: ['спорт', 'трениров', 'футбол', 'бег', 'пробеж', 'зал', 'йог', 'плаван', 'баскетбол', 'теннис'] },
  { name: 'финансы', keys: ['деньг', 'денег', 'бюджет', 'финанс', 'оплат', 'налог', 'кредит', 'инвест', 'зарплат'] },
  { name: 'здоровье', keys: ['врач', 'здоров', 'лекарств', 'анализ', 'стоматолог', 'больниц', 'таблет'] },
  { name: 'покупки', keys: ['купить', 'куплю', 'покупк', 'магазин', 'заказать'] },
  { name: 'книги', keys: ['книг', 'прочит', 'чтени'] },
  { name: 'учёба', keys: ['учеб', 'курс', 'урок', 'изуч', 'выучи', 'лекци', 'экзам'] },
  { name: 'работа', keys: ['работ', 'клиент', 'офис', 'отчет', 'дедлайн', 'созвон'] },
  { name: 'семья', keys: ['мам', 'пап', 'семь', 'родител', 'брат', 'сестр', 'бабушк', 'дедушк'] },
  { name: 'звонки', keys: ['позвон', 'звонок', 'звонк', 'созвон'] },
  { name: 'путешествия', keys: ['путешеств', 'поездк', 'билет', 'отпуск', 'отел'] },
];

function wordMatches(word, key) {
  if (!word.startsWith(key)) return false;
  // Короткие ключи (3 буквы) — только для коротких слов, чтобы «дом» не совпадал с «домофоном» и т.п.
  return charCount(key) >= 4 || charCount(word) <= charCount(key) + 3;
}

/** Понятия текста — в порядке `tagConcepts` (в Swift — неупорядоченное множество). */
function concepts(text) {
  const words = TextNormalizer.words(text);
  const result = [];
  for (const c of tagConcepts) {
    if (words.some((w) => c.keys.some((k) => wordMatches(w, k)))) result.push(c.name);
  }
  return result;
}

export const Classifier = {
  tagConcepts,
  wordMatches,
  concepts,

  /** Направления по ключевым словам. Возвращает до `limit` идентификаторов направлений, лучшие первыми. */
  areas(text, db, { isIdea = false, limit = 2 } = {}) {
    const words = TextNormalizer.words(text);
    const scores = [];
    for (const a of db.areas) {
      if (a.isFallback) continue;
      const nameKey = TextNormalizer.normalize(a.name);
      const keys = a.keywords.map((k) => TextNormalizer.normalize(k)).concat(nameKey.includes(' ') ? [] : [nameKey]);
      const score = words.reduce((acc, w) => acc + (keys.some((k) => wordMatches(w, k)) ? 1 : 0), 0);
      if (score > 0) scores.push([a, score]);
    }
    scores.sort((x, y) => (x[1] !== y[1] ? y[1] - x[1] : x[0].order - y[0].order));
    let result = scores.slice(0, limit).map(([a]) => a.id);
    if (isIdea) {
      const ideas = db.areas.find((a) => a.name === DefaultAreas.ideas);
      if (ideas) {
        result = result.filter((id) => id !== ideas.id);
        result.unshift(ideas.id);
        result = result.slice(0, limit);
      }
    }
    if (result.length === 0) {
      const fb = fallbackArea(db);
      if (fb) result = [fb.id];
    }
    return result;
  },

  primaryArea(text, db) {
    const ids = Classifier.areas(text, db, { limit: 1 });
    const id = ids[0];
    if (id === undefined) return null;
    const a = areaByID(db, id);
    if (!a || a.isFallback !== false) return null;
    return id;
  },

  /** Теги: #хэштеги, смысловые понятия и латинские названия (TikTok, Instagram…). */
  tags(text, { isIdea = false } = {}) {
    const result = [];
    const add = (t) => {
      if (!result.some((x) => TextNormalizer.normalize(x) === TextNormalizer.normalize(t))) result.push(t);
    };
    for (const m of Rx.all('#([\\p{L}\\d_]+)', text)) {
      const t = m.group(1);
      if (t !== null) add(t);
    }
    if (isIdea) add('идея');
    for (const c of concepts(text)) add(c);
    const ignore = new Set(['life', 'os', 'ok', 'the']);
    for (const m of Rx.all('\\b([A-Z][A-Za-z]{2,}(?:[A-Z][a-z]+)*)\\b', text)) {
      const word = m.group(1);
      if (word !== null && !ignore.has(word.toLowerCase()) && !result.some((x) => x.toLowerCase() === word.toLowerCase())) {
        add(word);
      }
    }
    return result.slice(0, 5);
  },

  /** Проект, к которому по смыслу относится текст. `null`, если совпадение слабое или неоднозначное. */
  bestProject(text, db, minimumScore = 1) {
    const stems = [...new Set(Stemmer.significantStems(text).filter((s) => charCount(s) >= 4))];
    const textConcepts = new Set(concepts(text));
    const scored = [];
    for (const p of activeProjects(db)) {
      const projectText = p.title + ' ' + p.details;
      const pStems = [...new Set(Stemmer.significantStems(projectText).filter((s) => charCount(s) >= 4))];
      const stemHits = pStems.filter((ps) => stems.some((s) => Stemmer.matches(ps, s))).length;
      const conceptHits = concepts(projectText).filter((c) => textConcepts.has(c)).length;
      const score = stemHits + conceptHits;
      if (score >= minimumScore) scored.push([p, score]);
    }
    scored.sort((a, b) => b[1] - a[1]);
    const best = scored[0];
    if (!best) return null;
    if (scored.length > 1 && scored[1][1] === best[1]) return null;
    return best[0];
  },
};
