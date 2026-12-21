// Qazna: сначала сеть, при отсутствии сети — кэш (оболочка приложения открывается офлайн)
const C = 'qazna-v2';
self.addEventListener('install', e => e.waitUntil(caches.open(C).then(c => c.addAll(['/', '/features.html', '/pricing.html', '/safety.html', '/app/', '/assets/site.css', '/assets/site.js', '/brand/qaz.png', '/brand/mascot-192.png'])).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).pathname.startsWith('/api/')) return;
  e.respondWith(fetch(e.request).then(r => { const copy = r.clone(); caches.open(C).then(c => c.put(e.request, copy)); return r; }).catch(() => caches.match(e.request)));
});
