// Работа без интернета. Код (HTML/JS/CSS) — «сначала сеть»: при наличии интернета всегда свежая
// и согласованная версия, без сети — из кэша. Картинки — «сначала кэш».
const VERSION = 'lifeos-c69a28497c';
const SHELL = [
  './', './index.html', './styles.css', './app.js', './manifest.webmanifest',
  './icons/icon-192.png', './icons/icon-512.png', './icons/apple-touch-icon.png',
  // __CORE__
  './core/calendar.js',
  './core/classifier.js',
  './core/command.js',
  './core/datetime.js',
  './core/db.js',
  './core/effects.js',
  './core/engine.js',
  './core/format.js',
  './core/index.js',
  './core/model.js',
  './core/notifications.js',
  './core/operations.js',
  './core/parser.js',
  './core/reconciler.js',
  './core/resolver.js',
  './core/search.js',
  './core/session.js',
  './core/text.js',
  './core/util.js',
];

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(VERSION);
    // По одному файлу: отсутствие одного не должно ломать установку целиком.
    await Promise.all(SHELL.map((url) => cache.add(new Request(url, { cache: 'reload' })).catch(() => {})));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) if (key !== VERSION) await caches.delete(key);
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  const url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== self.location.origin) return;
  const isCode = req.mode === 'navigate' || /\.(js|css|html|webmanifest)$/.test(url.pathname) || url.pathname.endsWith('/');
  event.respondWith((async () => {
    const cache = await caches.open(VERSION);
    const key = req.mode === 'navigate' ? './index.html' : req;
    if (isCode) {
      try {
        const res = await fetch(req, { cache: 'no-cache' });
        if (res.ok) await cache.put(key, res.clone());
        return res;
      } catch {
        const cached = await cache.match(key, { ignoreSearch: true });
        return cached || new Response('Нет соединения', { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
      }
    }
    const cached = await cache.match(req);
    if (cached) return cached;
    const res = await fetch(req);
    if (res.ok) cache.put(req, res.clone());
    return res;
  })());
});
