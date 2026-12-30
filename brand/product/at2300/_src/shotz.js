const {chromium}=require('playwright');const L=require('./list.json');
(async()=>{const b=await chromium.launch();await Promise.all([0,1,2,3].map(async q=>{const p=await b.newPage({deviceScaleFactor:3});
for(const [k,n,w,h] of L.filter((_,i)=>i%4==q)){await p.setViewportSize({width:w,height:h});await p.goto(`file://${process.cwd()}/pg_${k}_${n}.html`,{waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);
for(const m of ['print','foil']){await p.evaluate(m=>{document.getElementById('p').className='p '+m+'mode'},m);await p.screenshot({path:`out/t_${k}_${n}_${m}.png`})}}}));await b.close()})()
