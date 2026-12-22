// Offline work + "time is up" notifications.
// Pages, styles and scripts: network first, the saved copy when there is no connection. Photos, fonts and the 3D model: saved copy first (their links carry a version).
const C = "ataria-v1", IMG = "ataria-img-v1", MAX_IMG = 260;
const SHELL = ["/style.css", "/site.js", "/app.js", "/anim.js", "/motion.js", "/lab.js", "/img/logo.png", "/offline.html", "/app-data.json", "/app-data-kk.json"];
self.addEventListener("install", (e) => { self.skipWaiting(); e.waitUntil(caches.open(C).then((c) => c.addAll(SHELL)).catch(() => {})); });
self.addEventListener("activate", (e) => e.waitUntil((async () => { for (const k of await caches.keys()) if (k.startsWith("ataria-") && k !== C && k !== IMG) await caches.delete(k); await self.clients.claim(); })()));

const keep = async (name, req, res) => { if (res && (res.ok || res.type === "opaque")) { const c = await caches.open(name); await c.put(req, res.clone()); if (name === IMG) { const ks = await c.keys(); for (const k of ks.slice(0, Math.max(0, ks.length - MAX_IMG))) c.delete(k); } } return res; };
async function fresh(req, page) {
  const saved = caches.match(req, { ignoreSearch: page });
  try {
    const net = fetch(req).then((r) => keep(C, req, r));
    const slow = new Promise((ok) => setTimeout(async () => ok(await saved), 3500)); // a weak signal must not leave a blank screen
    return (await Promise.race([net, slow])) || (await net);
  } catch (err) { return (await saved) || (page ? caches.match("/offline.html") : Response.error()); }
}
self.addEventListener("fetch", (e) => {
  const r = e.request, u = new URL(r.url); if (r.method !== "GET" || r.headers.has("range")) return;
  if (u.origin === location.origin) {
    if (/\.(mp4|webm|hdr)$/.test(u.pathname)) return;
    if (/\.(jpg|png|webp|glb)$/.test(u.pathname)) { e.respondWith(caches.match(r).then((x) => x || fetch(r).then((res) => keep(IMG, r, res)))); return; }
    e.respondWith(fresh(r, r.mode === "navigate"));
  } else if (/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)) e.respondWith(caches.match(r).then((x) => x || fetch(r).then((res) => keep(IMG, r, res))));
});
// asked by app.js: save every recipe page with its photo for the chosen language, a few at a time
self.addEventListener("message", (e) => {
  if (!e.data?.save) return;
  e.waitUntil((async () => {
    const p = e.data.save === "kk" ? "/kk" : "", c = await caches.open(C), d = await fetch(`/app-data${p ? "-kk" : ""}.json`).then((r) => r.json()).catch(() => null); if (!d) return;
    const urls = [...["today", "recipes", "plan", "list", "start", "speeds", "attachments", "care", "help"].map((x) => `${p}/sm23/${x}/`), `${p}/sm23/`, ...d.recipes.map((r) => `${p}/sm23/recipes/${r.id}/`)];
    for (const x of urls) if (!(await c.match(x))) await fetch(x).then((r) => r.ok && c.put(x, r)).catch(() => {});
    const i = await caches.open(IMG); for (const r of d.recipes) if (!(await i.match(r.i))) await fetch(r.i).then((x) => x.ok && i.put(r.i, x)).catch(() => {});
  })());
});

self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || "/";
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((cs) => {
    for (const c of cs) if ("focus" in c) return c.focus();
    return self.clients.openWindow(url);
  }));
});

// Web Push from the server: shown when the timer ends and the page is not open in front of the user.
self.addEventListener("push", (e) => {
  let d = {};
  try { d = e.data.json(); } catch (err) { d = { title: "ATARIA", body: e.data ? e.data.text() : "" }; }
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((cs) => {
    if (cs.some((c) => c.visibilityState === "visible")) return;
    return self.registration.showNotification(d.title || "ATARIA", {
      body: d.body || "", tag: "ataria-timer", requireInteraction: true, vibrate: [300, 150, 300, 150, 300],
      icon: "/img/icon-192.png", data: { url: d.url || "/" },
    });
  }));
});
