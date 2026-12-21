// Renders design.html frames to PNG: node render.js
const { chromium } = require('playwright'); const path = require('path');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1200, height: 2000 } });
  await p.goto('file://' + path.resolve(__dirname, 'design.html')); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(400);
  const out = { avatar: 'avatar_qazna.png', st1: 'story_1_hello.png', st2: 'story_2_poll.png', st3: 'story_3_how.png', st4: 'story_4_newyear.png' };
  for (const [id, f] of Object.entries(out)) await (await p.$('#' + id)).screenshot({ path: path.join(__dirname, f) });
  await b.close();
})();
