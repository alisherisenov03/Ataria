// Порт Engine/Resolver.swift: поиск существующих сущностей по фразе. Никогда не выбирает наугад.

import { charCount, parseIntStrict } from './util.js';
import { TextNormalizer, Stemmer, Rx, trimWS } from './text.js';

export const Resolver = {
  threshold: 0.5,

  /**
   * Лучший вариант среди `items`. Возвращает `{type: 'found', value}`, `{type: 'ambiguous', list}` или `{type: 'notFound'}`.
   * `tieBreak(a, b)` — «a предпочтительнее b» (как `areInIncreasingOrder`).
   */
  best(query, items, text, tieBreak = null) {
    const q = trimWS(query);
    if (q === '') return { type: 'notFound' };
    const nq = TextNormalizer.normalize(q);
    let scored = items.map((item) => {
      const t = text(item);
      let s = Stemmer.similarity(q, t);
      const nt = TextNormalizer.normalize(t);
      if (nt === nq) s += 1;
      else if (nt.includes(nq) && charCount(nq) >= 3) s = Math.max(s, 0.9);
      return [item, s];
    });
    scored = scored.filter(([, s]) => s >= Resolver.threshold).sort((a, b) => b[1] - a[1]);
    const top = scored[0];
    if (!top) return { type: 'notFound' };
    const ties = scored.filter(([, s]) => Math.abs(s - top[1]) < 0.001);
    if (ties.length === 1) return { type: 'found', value: top[0] };
    if (tieBreak) {
      const sorted = ties.map(([x]) => x).sort((a, b) => (tieBreak(a, b) ? -1 : tieBreak(b, a) ? 1 : 0));
      // Если правило предпочтения однозначно выделяет один вариант (например, единственная открытая задача).
      if (sorted.length >= 2 && tieBreak(sorted[0], sorted[1]) && !tieBreak(sorted[1], sorted[0])) {
        return { type: 'found', value: sorted[0] };
      }
    }
    return { type: 'ambiguous', list: ties.map(([x]) => x) };
  },

  /** Время в тексте («7:00», «7.30») — для поиска будильника. `[hour, minute]` или `null`. */
  time(text) {
    const m = Rx.first('(\\d{1,2})[:.](\\d{2})', text) ?? Rx.first('^\\s*(?:на\\s+)?(\\d{1,2})\\s*$', text);
    if (!m) return null;
    const h = parseIntStrict(m.group(1));
    const mm = m.groups.length > 2 && m.groups[2] !== null ? parseIntStrict(m.group(2)) : 0;
    return [h, mm];
  },
};
