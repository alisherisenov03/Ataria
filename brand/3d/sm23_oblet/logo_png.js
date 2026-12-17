// Растеризация официального логотипа brand/logo/ataria_logo_white.svg в PNG с прозрачностью (Chromium/Playwright).
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const svg = fs.readFileSync(path.join(__dirname, '../../logo/ataria_logo_white.svg'), 'utf8');
  const W = 2234 * 1.0, H = 291 * 1.0;
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: W, height: H } });
  await p.setContent(`<html><body style="margin:0;background:transparent">${svg.replace('<svg ', `<svg width="${W}" height="${H}" `)}</body></html>`);
  await p.screenshot({ path: path.join(__dirname, 'tex/logo_white.png'), omitBackground: true });
  await b.close(); console.log('ok');
})();
