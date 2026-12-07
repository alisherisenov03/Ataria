// Порт SearchIndex (Engine/CommandEngine+Operations.swift): поиск по всем сущностям.

import { TextNormalizer, Stemmer, trimWS } from './text.js';
import { ref, isOpenStatus } from './model.js';
import { Resolver } from './resolver.js';
import { Fmt } from './format.js';

export function searchIndex(query, db, limit = 60) {
  const q = trimWS(query);
  if (q === '') return [];
  const nq = TextNormalizer.normalize(q);
  const scored = [];
  const score = (text) => {
    const nt = TextNormalizer.normalize(text);
    if (nt.includes(nq)) return 1.0;
    return Stemmer.similarity(q, text);
  };
  const tagHits = new Set(db.tags.filter((t) => TextNormalizer.normalize(t.name).includes(nq.replaceAll('#', ''))).map((t) => t.id));
  const areaHits = new Set(db.areas.filter((a) => TextNormalizer.normalize(a.name).includes(nq)).map((a) => a.id));
  const hasArea = (id) => id !== null && id !== undefined && areaHits.has(id);
  for (const t of db.tasks) {
    let s = score(t.title + ' ' + t.details);
    if (t.tagIDs.some((id) => tagHits.has(id)) || hasArea(t.areaID)) s = Math.max(s, 0.8);
    if (s >= Resolver.threshold) scored.push([ref('task', t.id), s + (isOpenStatus(t.status) ? 0.01 : 0)]);
  }
  for (const p of db.projects) {
    const s = Math.max(score(p.title + ' ' + p.details), hasArea(p.areaID) ? 0.8 : 0);
    if (s >= Resolver.threshold) scored.push([ref('project', p.id), s + 0.02]);
  }
  for (const n of db.notes) {
    let s = score(n.title + ' ' + n.body);
    if (n.tagIDs.some((id) => tagHits.has(id)) || n.areaIDs.some((id) => areaHits.has(id))) s = Math.max(s, 0.8);
    if (s >= Resolver.threshold) scored.push([ref('note', n.id), s]);
  }
  for (const a of db.alarms) {
    const s = score(a.label + ' ' + Fmt.time(a.hour, a.minute));
    if (s >= Resolver.threshold) scored.push([ref('alarm', a.id), s]);
  }
  return scored.sort((a, b) => b[1] - a[1]).slice(0, limit).map(([r]) => r);
}

export const SearchIndex = { search: searchIndex };
