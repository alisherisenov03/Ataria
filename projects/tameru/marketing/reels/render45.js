// 4:5 (1080x1350) version of a 9:16 reel page: widens the stage to 1536x1920 and scales it by 0.703125,
// so every caption stays in frame and the illustrations fill the sides.
// Usage: node render45.js <reelDir> out.mp4 [fps]   |   node render45.js <reelDir> --stills dir t1 t2 ...
const { chromium } = require('playwright'); const { spawn } = require('child_process'); const path = require('path'); const fs = require('fs');
const CSS = `html,body{width:1080px!important;height:1350px!important}
#stage{width:1536px!important;height:1920px!important;transform:scale(.703125);transform-origin:0 0}
.scene{left:228px!important;right:auto!important;width:1080px!important;overflow:visible!important}
.bg{left:-268px!important;width:1616px!important;height:2000px!important}
.shade{left:-228px!important;right:-228px!important}`;
(async () => {
  const [dir, ...args] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1350 } });
  const tf = path.resolve(dir, 'times.json');
  if (fs.existsSync(tf)) { const j = JSON.parse(fs.readFileSync(tf)); await p.addInitScript(j => { window.LINES = j.lines; window.DUR = j.dur; }, j); }
  await p.goto('file://' + path.resolve(dir, 'index.html')); await p.addStyleTag({ content: CSS });
  await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
  if (args[0] === '--stills') { for (const t of args.slice(2)) { await p.evaluate(x => render(+x), t); await p.screenshot({ path: path.join(args[1], `t${t}.png`) }); } await b.close(); return; }
  const out = args[0], fps = +(args[1] || 30), dur = await p.evaluate(() => DUR);
  const ff = spawn('ffmpeg', ['-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', '-movflags', '+faststart', out], { stdio: ['pipe', 'ignore', 'inherit'] });
  const n = Math.round(dur * fps);
  for (let f = 0; f < n; f++) { await p.evaluate(x => render(x), f / fps); const buf = await p.screenshot({ type: 'jpeg', quality: 92 }); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
})();
