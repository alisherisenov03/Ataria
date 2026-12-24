// Qazna: сначала сеть, без сети — кэш. Приложение открывается офлайн; данные — последние сохранённые,
// новые записи ждут в телефоне (localStorage) и уходят сами, когда связь вернётся.
const C = 'qazna-v24';
const SHELL = ['/', '/features.html', '/pricing.html', '/safety.html', '/kk/', '/app/', '/assets/site.css', '/assets/site.js',
  '/brand/qaz.png', '/brand/qaz-joy.webp', '/brand/qaz-praise.png', '/brand/qaz-concern.png', '/brand/qaz-remind.png',
  '/brand/mascot-128.png', '/brand/mascot-192.png'];
self.addEventListener('install', e => e.waitUntil(caches.open(C).then(c => Promise.all(SHELL.map(u => c.add(u).catch(() => {})))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.pathname.startsWith('/api/')) return;
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const copy = r.clone(); caches.open(C).then(c => c.put(e.request, copy)); } return r; })
    .catch(() => caches.match(e.request, {ignoreSearch: u.pathname.startsWith('/app/')})));
});
