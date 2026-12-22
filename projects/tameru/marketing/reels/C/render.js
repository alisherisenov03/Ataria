// Usage: node render.js full|short 916|45 out.mp4 [fps]   |   node render.js full 916 --stills dir t1 t2 ...
const { chromium } = require('playwright'); const { spawn } = require('child_process'); const path = require('path'); const fs = require('fs');
const CSS45 = `html,body{width:1080px!important;height:1350px!important}
#stage{width:1536px!important;height:1920px!important;transform:scale(.703125);transform-origin:0 0}
.scene{left:228px!important;right:auto!important;width:1080px!important;overflow:visible!important}
.bg{left:-268px!important;width:1616px!important;height:2000px!important}
.shade{left:-228px!important;right:-228px!important}
#v1,#v2,#v3{left:-228px!important;top:0!important;width:1536px!important;height:1920px!important}
#s1a{top:1500px!important}#s1b{top:1615px!important}#s2a{top:1490px!important}#s2b{top:1635px!important}#s6t{top:1570px!important}#q1{top:1700px!important}
#s1 .shade{background:linear-gradient(0deg,rgba(15,27,51,.88) 0%,rgba(15,27,51,.7) 22%,rgba(15,27,51,0) 42%)!important}
#s6 .shade{background:linear-gradient(0deg,rgba(15,27,51,.9) 0%,rgba(15,27,51,.65) 17%,rgba(15,27,51,0) 30%)!important}
#s2 .shade{background:linear-gradient(0deg,rgba(238,242,248,.96) 0%,rgba(238,242,248,.85) 22%,rgba(238,242,248,0) 38%)!important}`;
(async () => {
  const [ver, fmt, ...a] = process.argv.slice(2); const H = fmt === '45' ? 1350 : 1920;
  const CFG = JSON.parse(fs.readFileSync(path.join(__dirname, ver + '.json'))), CLIPS = JSON.parse(fs.readFileSync(path.join(__dirname, 'clips.json')));
  const b = await chromium.launch({ args: ['--allow-file-access-from-files'] }); const p = await b.newPage({ viewport: { width: 1080, height: H } });
  p.on('pageerror', e => { console.error('PAGE', e.message); process.exitCode = 1; });
  await p.addInitScript(([c, k]) => { window.CFG = c; window.CLIPS = k; }, [CFG, CLIPS]);
  await p.goto('file://' + path.join(__dirname, 'index.html')); if (fmt === '45') { await p.addStyleTag({ content: CSS45 }); await p.evaluate(() => { window.F45 = true; for (const k of ['v1', 'v2', 'v3']) document.getElementById(k).height = 1350; }); }
  await p.evaluate(async () => { await document.fonts.ready; await window.ready; }); await p.waitForTimeout(300);
  if (a[0] === '--stills') { for (const t of a.slice(2)) { await p.evaluate(x => render(+x), t); await p.screenshot({ path: path.join(a[1], `t${t}.jpg`), quality: 85, type: 'jpeg' }); } return b.close(); }
  const fps = +(a[1] || 30), n = Math.round(CFG.dur * fps);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', '-movflags', '+faststart', a[0]], { stdio: ['pipe', 'ignore', 'inherit'] });
  for (let f = 0; f < n; f++) { await p.evaluate(x => render(x), f / fps); const s = await p.screenshot({ type: 'jpeg', quality: 92 }); if (!ff.stdin.write(s)) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
})();
