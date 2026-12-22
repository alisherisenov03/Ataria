// Qazna — общий скрипт сайта: переходы между страницами, диалог на первом экране, переключатель языка.
(() => {
  const qhit = kind => { try {  // счётчик посетителей Qazna: без cookies, только случайный номер браузера
    let v = localStorage.qaznaVid; if (!v) { v = (Math.random().toString(36).slice(2, 10) + Date.now().toString(36)); localStorage.qaznaVid = v; }
    const q = new URLSearchParams(location.search), ref = document.referrer && new URL(document.referrer).origin !== location.origin ? document.referrer : '';
    navigator.sendBeacon('/api/hit', JSON.stringify({vid: v, kind, path: location.pathname, ref, utm: q.get('utm_source') || '', owner: localStorage.qaznaAdmin || localStorage.qaznaOwner ? 1 : 0}));
  } catch (e) {} };
  qhit('view');
  // Сайт — только для знакомства. Пригласительная ссылка (?r=…) запоминается для регистрации в приложении.
  // Кто уже пользуется приложением (или открыл его с главного экрана), сразу попадает в приложение.
  try {
    const q = new URLSearchParams(location.search);
    if (q.get('r')) localStorage.qaznaRef = q.get('r').slice(0, 12);
    const home = /^\/(kk\/)?(index\.html)?$/.test(location.pathname);
    const fresh = !document.referrer || new URL(document.referrer).origin !== location.origin;
    const standalone = matchMedia('(display-mode: standalone)').matches || navigator.standalone;
    if (home && !q.has('site') && (standalone || (fresh && localStorage.qaznaToken))) { location.replace('/app/'); return; }
  } catch (e) {}
  const root = document.documentElement;
  root.classList.add('js');
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Переходы: браузеры с View Transitions делают их сами (см. site.css).
  // Остальным — мягкое затухание при уходе и появление при входе.
  const native = 'onpagereveal' in window;
  if (!native && !calm) {
    root.classList.add('fx');
    document.addEventListener('click', e => {
      const a = e.target.closest('a[href]');
      if (!a || a.target || e.metaKey || e.ctrlKey || e.shiftKey || a.hasAttribute('download')) return;
      const url = new URL(a.href, location.href);
      if (url.origin !== location.origin || url.hash && url.pathname === location.pathname) return;
      e.preventDefault();
      root.classList.add('leaving');
      setTimeout(() => { location.href = url.href; }, 190);
    });
    addEventListener('pageshow', e => { if (e.persisted) root.classList.remove('leaving'); });
  }

  // Активный пункт меню
  const here = location.pathname.replace(/index\.html$/, '').replace(/\/$/, '') || '/';
  document.querySelectorAll('.links a').forEach(a => {
    const p = new URL(a.href, location.href).pathname.replace(/index\.html$/, '').replace(/\/$/, '') || '/';
    if (p === here) a.setAttribute('aria-current', 'page');
  });

  // Диалог в телефоне: сообщения появляются по очереди, один раз
  const thread = document.querySelector('.thread');
  if (thread) {
    const msgs = [...thread.querySelectorAll('.msg')];
    if (calm) msgs.forEach(m => m.classList.add('in'));
    else msgs.forEach((m, i) => setTimeout(() => m.classList.add('in'), 500 + i * 900));
  }

  // Переключатель «Русский / Қазақша»
  const sw = document.querySelector('[data-lang-switch]');
  if (sw) {
    const T = {
      ru: {me: 'продукты 4500', qaz: 'Записал: <b>Продукты −4 500 ₸</b>.<br>До зарплаты 29 дн. Можно тратить <b>11 486 ₸ в день</b>.'},
      kk: {me: 'азық-түлік 4500', qaz: 'Жаздым: <b>Азық-түлік −4 500 ₸</b>.<br>Жалақыға дейін 29 күн. Күніне <b>11 486 ₸</b> жұмсауға болады.'}
    };
    const me = document.querySelector('[data-say="me"]'), qaz = document.querySelector('[data-say="qaz"]');
    sw.querySelectorAll('button').forEach(b => b.onclick = () => {
      if (b.getAttribute('aria-pressed') === 'true') return;
      sw.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b));
      const t = T[b.dataset.lang];
      [me, qaz].forEach(el => el.classList.add('out'));
      setTimeout(() => { me.textContent = t.me; qaz.innerHTML = t.qaz; [me, qaz].forEach(el => el.classList.remove('out')); }, calm ? 0 : 220);
    });
  }

  // Кнопки WhatsApp ведут в чат с Qaz, как только сервер сообщит, что бот подключён
  const sq = new URLSearchParams(location.search);
  fetch('/api/config?from=site' + (sq.get('utm_source') ? '&' + ['utm_source', 'utm_medium', 'utm_campaign'].map(k => k + '=' + encodeURIComponent(sq.get(k) || '')).join('&') : '')).then(r => r.json()).then(c => {
    if (!c.wa) return;
    document.querySelectorAll('[data-wa]').forEach(a => a.addEventListener('click', () => qhit('wa')));
    document.querySelectorAll('[data-wa]').forEach(a => { a.href = 'https://wa.me/' + c.wa + '?text=' + encodeURIComponent(document.documentElement.lang === 'kk' ? 'Сәлем, Qaz!' : 'Привет, Qaz!'); });
  }).catch(() => {});

  if (window.isSecureContext && 'serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
})();
