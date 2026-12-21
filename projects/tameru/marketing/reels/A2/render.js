// Renders index.html frame by frame into an MP4 (no audio). Usage:
//   node render.js out.mp4 [fps]          full video
//   node render.js --stills dir t1 t2 ... PNG stills at given seconds
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');

(async () => {
  const args = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const tf = path.resolve(__dirname, 'times.json');
  if (require('fs').existsSync(tf)) { const j = require(tf); await page.addInitScript(j => { window.LINES = j.lines; window.DUR = j.dur; }, j); }
  await page.goto('file://' + path.resolve(__dirname, 'index.html'));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);

  if (args[0] === '--stills') {
    const dir = args[1];
    for (const t of args.slice(2)) {
      await page.evaluate(x => render(+x), t);
      await page.screenshot({ path: path.join(dir, `t${t}.png`) });
    }
    await browser.close();
    return;
  }

  const out = args[0], fps = +(args[1] || 30);
  const dur = await page.evaluate(() => DUR);
  const ff = spawn('ffmpeg', ['-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', '-movflags', '+faststart', out],
    { stdio: ['pipe', 'ignore', 'inherit'] });
  const n = Math.round(dur * fps);
  for (let f = 0; f < n; f++) {
    await page.evaluate(x => render(x), f / fps);
    const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 60 === 0) process.stderr.write(`frame ${f}/${n}\n`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close();
})();
