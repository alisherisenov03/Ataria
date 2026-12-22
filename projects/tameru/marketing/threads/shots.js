// Phone screenshots of the live site: node shots.js
const { chromium } = require('playwright'); const path = require('path');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true });
  for (const [u, f] of [['/', 'site_home'], ['/features.html', 'site_features'], ['/app/', 'site_app']]) {
    await p.goto('https://qazna-kz.vercel.app' + u, { waitUntil: 'networkidle' }); await p.waitForTimeout(800);
    await p.screenshot({ path: path.join('/tmp/claude-0/s/221459177890/scratchpad/th', f + '_full.png'), fullPage: true });
  }
  await b.close();
})();
