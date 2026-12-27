const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:750,height:750},deviceScaleFactor:2});
for(const n of process.argv.slice(2)){await p.goto('file://'+process.cwd()+'/s'+n+'.html',{waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(150);await p.screenshot({path:'o'+n+'.png'})}
await b.close()})();
