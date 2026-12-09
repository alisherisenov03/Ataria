const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage();p.on('console',m=>console.log('C:',m.text()));p.on('pageerror',e=>console.log('E:',e.message));
for(const v of process.argv.slice(2)){const [name,w,h]=v.split(':');
await p.goto(`http://127.0.0.1:8765/scene.html?view=${name}&w=${w||1600}&h=${h||1600}`);
await p.waitForFunction('window.ready===true',null,{timeout:60000});
const d=await p.evaluate('window.render()');fs.writeFileSync(`out_${name}.png`,Buffer.from(d.split(',')[1],'base64'));console.log('ok',name);}
await b.close();})();
