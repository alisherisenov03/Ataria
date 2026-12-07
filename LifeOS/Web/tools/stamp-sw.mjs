// Перед публикацией: вписывает в sw.js список модулей ядра и версию (хэш всех файлов),
// чтобы телефон гарантированно получил новую согласованную версию.
// Запуск: node tools/stamp-sw.mjs
import { readFileSync, writeFileSync, readdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const core = readdirSync(join(root, 'core')).filter((f) => f.endsWith('.js')).sort();
const files = ['index.html', 'styles.css', 'app.js', 'manifest.webmanifest', ...core.map((f) => `core/${f}`)];
const hash = createHash('sha256');
for (const f of files) hash.update(readFileSync(join(root, f)));
const version = hash.digest('hex').slice(0, 10);

let sw = readFileSync(join(root, 'sw.js'), 'utf8');
sw = sw.replace(/const VERSION = 'lifeos-[^']*';/, `const VERSION = 'lifeos-${version}';`);
sw = sw.replace(/ {2}\/\/ __CORE__[\s\S]*?\n\];/, `  // __CORE__\n${core.map((f) => `  './core/${f}',`).join('\n')}\n];`);
writeFileSync(join(root, 'sw.js'), sw);
console.log(`sw.js: lifeos-${version}, ${core.length} core modules`);
