// Собирает слайды 03–13 (900×1200) и снимает все в jpg: node build.js
const fs=require('fs'),{chromium}=require('playwright');
const R='../../../pillow2_wave/real/',G='../gen/',F=G+'fix/';
const bar=a=>`<div class=bar style="left:44px;right:44px;bottom:40px;height:150px">${a.map(([b,s])=>`<div style="font-size:25px;line-height:1.15"><b style="font-size:${a.size||35}px;margin-bottom:6px">${b}</b>${s}</div>`).join('')}</div>`;
const head=(a,b,p,s=88)=>`<h1 style="left:42px;top:48px;font-size:${s}px">${a}<span>${b}</span></h1>`+(p?`<div class=pill style="left:44px;top:${70+s*2.02}px;padding:13px 24px;font-size:31px">${p}</div>`:'');
const page=(bg,body,fade='linear-gradient(#f4eee4 8%,#f4eee4d8 20%,#f4eee400 36%)')=>`<link rel=stylesheet href=style.css><div class=c style="width:900px;height:1200px">${bg}<div style="inset:0;background:${fade}"></div>${body}</div>`;
const dark=(bg,body,f='linear-gradient(#0b1530f0,#0b1530a0 22%,#0b153000 40%)')=>page(bg,body,f).replace('class=c ','class="c dk" ');
const im=(s,css='width:900px;left:0;top:0')=>`<img src="${s}" style="${css}">`;
const tile=(s,pos,size,t,css)=>`<div class=tile style="${css}"><i style="height:100%;background-image:url(${s});background-position:${pos};background-size:${size}"></i><p style="position:absolute;left:0;right:0;bottom:0;background:#17264f;font-size:28px;padding:14px 6px 16px">${t}</p></div>`;
const tag=(t,x,y)=>`<div class=pill style="left:${x}px;top:${y}px;font-size:36px;font-weight:750;padding:8px 22px">${t}</div>`;
const S={
'03':dark(im(F+'51t.jpg','width:900px;left:0;top:0'),head('Пена','с памятью','Подстраивается под голову и шею')+bar([['Memory foam','наполнитель'],['Один блок','не сбивается в комки']])),
'04':page(im(F+'04t.jpg'),head('Сон','на спине','Голова лежит в мягкой ложбинке')+bar([['Шея','на валике'],['Голова','в ложбинке'],['Плечи','на матрасе']])),
'05':page(im(F+'05t.jpg'),head('Сон','на боку','Валик поддерживает шею')+bar([['Шея','на валике'],['Щека','на мягкой ткани'],['Плечо','на матрасе']])),
'06':dark(im(F+'52.jpg','width:900px;left:0;top:0'),head('Два валика','на выбор','Разверните, как вам удобнее')+`<svg width=900 height=1200 style="left:0;top:0"><g stroke=#fff stroke-width=4 fill=#fff><path d="M190 430V582M712 430V616"/><circle cx=190 cy=588 r=9 /><circle cx=712 cy=622 r=9 /></g></svg>`+tag('Выше',118,370)+tag('Ниже',640,370)+bar([['Высокий','если любите повыше'],['Низкий','если любите пониже']])),
'07':page(im(G+'07.png'),head('Рельефная','ткань','Объёмные точки по всей поверхности')+bar([['Белая','ткань чехла'],['Знак','выткан тон в тон'],['Синий кант','по краю волны']])),
'08':dark(im(F+'53w.jpg'),head('Чехол','снимается','Молния снизу, во сне не мешает')+bar([['1','переверните подушку'],['2','расстегните молнию'],['3','снимите чехол']])),
'09':page(im(F+'09.jpg','width:900px;left:0;top:-5px'),head('Доброе','утро','',74)+`<div class=pill style="left:44px;top:222px;padding:12px 20px;font-size:29px;line-height:1.2">Начинается<br>с удобной подушки</div>`,'linear-gradient(90deg,#f4eee4d0,#f4eee400 45%)'),
'10':dark(im('../../box/box_gift.jpg','width:900px;left:0;top:-70px')+'<div style="left:0;right:0;bottom:0;height:330px;background:linear-gradient(#0b153000,#0b1530 80%)"></div>',head('В подарочной','коробке','Готова к вручению')+bar([['Матовый','чёрный картон'],['Серебро','тиснение логотипа']])),
'11':page(im(F+'11.jpg'),head('Простой','уход','Чехол можно стирать')+bar(Object.assign([['30°','стирка'],['Средний','отжим'],['Без','отбеливателя']],{size:40}))),
'12':page(im(F+'12.jpg','width:900px;left:0;top:78px'),head('Для себя','и близких','Подушка «Волна», 60×35 см')),
'13':dark('',head('Качество','в деталях','Каждая мелочь на своём месте')+
 tile(G+'54.jpg','35% 58%','150%','Ровный кант','left:44px;top:350px;width:394px;height:390px')+
 tile(F+'52.jpg','66% 71.5%','560%','Бирка ATARIA','left:462px;top:350px;width:394px;height:390px')+
 tile(F+'51.jpg','42% 48%','420%','Объёмная ткань','left:44px;top:766px;width:394px;height:390px')+
 tile(F+'53.jpg','55% 58%','270%','Аккуратная молния','left:462px;top:766px;width:394px;height:390px'),'linear-gradient(#0b1530,#22386f)')};
(async()=>{for(const n in S)fs.writeFileSync(`${__dirname}/${n}.html`,S[n]);
const b=await chromium.launch();await Promise.all(['01','02',...Object.keys(S)].map(async n=>{const p=await b.newPage({viewport:{width:1000,height:1200}});await p.goto(`file://${__dirname}/${n}.html`);await p.evaluate(()=>document.fonts.ready);await p.locator('.c').screenshot({path:`${__dirname}/../wave_${n}.jpg`,type:'jpeg',quality:94})}));await b.close()})()
