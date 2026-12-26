const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
for(const n of ['01','02']){const p=await b.newPage({viewport:{width:1000,height:1200}});await p.goto('file://'+__dirname+'/'+n+'.html');await p.evaluate(()=>document.fonts.ready);await p.locator('.c').screenshot({path:`${__dirname}/../wave_${n}_proba.jpg`,type:'jpeg',quality:95})}await b.close()})()
