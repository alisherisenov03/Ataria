const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1600,height:6400},deviceScaleFactor:1});
await p.goto('file://'+process.cwd()+'/page.html',{waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
await p.screenshot({path:'full.png',fullPage:true});
for(let i=0;i<4;i++) await p.screenshot({path:`t${i+1}.png`,clip:{x:0,y:i*1600,width:1600,height:1600}});
await b.close()})();
