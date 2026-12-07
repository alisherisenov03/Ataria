// Порт Tests/LifeOSCoreTests/TestSupport.swift. Тесты запускаются с TZ=Europe/Moscow.
import assert from 'node:assert/strict';
import { createDatabase, LifeSession, CommandParser } from '../index.js';

export const T = {
  /** По умолчанию — воскресенье, 6 декабря 2026, 10:00. */
  date(y = 2026, m = 12, d = 6, h = 10, min = 0) {
    const r = new Date(2000, 0, 1, 0, 0, 0, 0);
    r.setFullYear(y, m - 1, d);
    r.setHours(h, min, 0, 0);
    return r;
  },
  get now() {
    return T.date();
  },
  session(db = createDatabase()) {
    return new LifeSession(db);
  },
  parse(text, section = 'home', now = T.now) {
    return CommandParser.parse(text, section, now);
  },
};

const verbose = !!globalThis.process?.env?.LIFEOS_VERBOSE;

export function say(s, text, at = T.now) {
  const r = s.submit(text, at);
  if (verbose) {
    console.log(`› ${text}\n  ‹ [${r.kind}] ${r.message}` + (r.options.length === 0 ? '' : ' ' + r.options.map((o) => `[${o.label}]`).join(' ')));
  }
  return r;
}

export function taskTitled(s, title) {
  return s.db.tasks.find((t) => t.title === title) ?? null;
}

export function assertDue(due, y, m, d, h = null, min = null) {
  assert.ok(due, 'Нет даты');
  assert.deepEqual([due.year, due.month, due.day], [y, m, d], 'дата');
  assert.equal(due.hour ?? null, h, 'час');
  if (min !== null) assert.equal(due.minute, min, 'минуты');
}

// MARK: - Хранилище (только для тестов)

import { mkdirSync, existsSync, readFileSync, writeFileSync, renameSync, readdirSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { currentSchemaVersion } from '../index.js';

/**
 * Тестовый аналог `JSONStore.swift` (локальное хранилище с ежедневными копиями). Библиотека платформенно-независима:
 * хранение на вебе делает приложение, поэтому здесь — эмуляция на node:fs для тестов 16 и 18.
 */
export class TestJSONStore {
  static backupsToKeep = 14;

  constructor(directory = join(tmpdir(), crypto.randomUUID())) {
    this.directory = directory;
  }

  get databasePath() { return join(this.directory, 'database.json'); }
  get backupsDirectory() { return join(this.directory, 'Backups'); }

  decode(text) {
    const db = JSON.parse(text);
    if (typeof db !== 'object' || db === null || !Array.isArray(db.tasks)) throw new Error('Неверный формат базы');
    if (db.schemaVersion > currentSchemaVersion) throw new Error(`Файл создан более новой версией приложения (схема ${db.schemaVersion}).`);
    return db;
  }

  save(db, now) {
    mkdirSync(this.directory, { recursive: true });
    const data = JSON.stringify(db);
    const tmp = this.databasePath + '.tmp';
    writeFileSync(tmp, data);
    renameSync(tmp, this.databasePath);
    mkdirSync(this.backupsDirectory, { recursive: true });
    const d = new Date(now);
    const pad = (n) => String(n).padStart(2, '0');
    const name = `lifeos-${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}.json`;
    const path = join(this.backupsDirectory, name);
    if (!existsSync(path)) writeFileSync(path, data);
    for (const old of this.backups().slice(TestJSONStore.backupsToKeep)) rmSync(old, { force: true });
  }

  /** Резервные копии, новые первыми. */
  backups() {
    if (!existsSync(this.backupsDirectory)) return [];
    return readdirSync(this.backupsDirectory).filter((f) => f.endsWith('.json')).sort().reverse()
      .map((f) => join(this.backupsDirectory, f));
  }

  /** `{db, outcome}`; outcome — `{type:'fresh'|'loaded'}` или `{type:'restoredFromBackup', name}`. */
  load(fresh) {
    mkdirSync(this.directory, { recursive: true });
    if (!existsSync(this.databasePath)) return { db: fresh(), outcome: { type: 'fresh' } };
    try {
      return { db: this.decode(readFileSync(this.databasePath, 'utf8')), outcome: { type: 'loaded' } };
    } catch (error) {
      for (const backup of this.backups()) {
        let db;
        try { db = this.decode(readFileSync(backup, 'utf8')); } catch { continue; }
        try { renameSync(this.databasePath, join(this.directory, `database-damaged-${Math.floor(Date.now() / 1000)}.json`)); } catch { /* как try? */ }
        return { db, outcome: { type: 'restoredFromBackup', name: backup.split(/[\\/]/).pop() } };
      }
      throw error;
    }
  }
}
