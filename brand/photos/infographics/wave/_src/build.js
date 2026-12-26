// Собирает слайды 03–13 (900×1200) и снимает все в jpg: node build.js
const fs=require('fs'),{chromium}=require('playwright');
const R='../../../pillow2_wave/real/',G='../gen/',F=G+'fix/';
const bar=a=>`<div class=bar style="left:44px;right:44px;bottom:40px;height:150px">${a.map(([b,s])=>`<div style="font-size:25px;line-height:1.15"><b style="font-size:${a.size||35}px;margin-bottom:6px">${b}</b>${s}</div>`).join('')}</div>`;
const head=(a,b,p,s=88)=>`<h1 style="left:42px;top:48px;font-size:${s}px">${a}<span>${b}</span></h1>`+(p?`<div class=pill style="left:44px;top:${70+s*2.02}px;padding:13px 24px;font-size:31px">${p}</div>`:'');
const page=(bg,body,fade='linear-gradient(#f4eee4 8%,#f4eee4d8 20%,#f4eee400 36%)')=>`<link rel=stylesheet href=style.css><div class=c style="width:900px;height:1200px">${bg}<div style="inset:0;background:${fade}"></div>${body}</div>`;
const im=(s,css='width:900px;left:0;top:0')=>`<img src="${s}" style="${css}">`;
const tile=(s,pos,size,t,css)=>`<div class=tile style="${css}"><i style="height:100%;background-image:url(${s});background-position:${pos};background-size:${size}"></i><p style="position:absolute;left:0;right:0;bottom:0;background:#17264f;font-size:28px;padding:14px 6px 16px">${t}</p></div>`;
const tag=(t,x,y)=>`<div class=pill style="left:${x}px;top:${y}px;font-size:36px;font-weight:750;padding:8px 22px">${t}</div>`;
const S={
'03':page(im(R+'gd_frame_34s.jpg','width:900px;left:0;top:-90px'),head('Пена','с памятью','Подстраивается под голову и шею')+bar([['Memory foam','наполнитель'],['Один блок','не сбивается в комки']])),
'04':page(im(G+'04b.png'),head('Сон','на спине','Голова лежит в мягкой ложбинке')+bar([['Шея','на валике'],['Голова','в ложбинке'],['Плечи','на матрасе']])),
'05':page(im(G+'05b.png'),head('Сон','на боку','Валик поддерживает шею')+bar([['Шея','на валике'],['Щека','на мягкой ткани'],['Плечо','на матрасе']])),
'06':page(im(F+'06.jpg','width:1260px;left:-60px;top:-150px'),head('Два валика','на выбор','Разверните, как вам удобнее')+`<svg width=900 height=1200 style="left:0;top:0"><g stroke=#17264f stroke-width=4 fill=#17264f><path d="M118 520V655M425 520V742"/><circle cx=118 cy=660 r=9 /><circle cx=425 cy=748 r=9 /></g></svg>`+tag('Выше',44,455)+tag('Ниже',352,455)+bar([['Высокий','если любите повыше'],['Низкий','если любите пониже']])),
'07':page(im(G+'07.png'),head('Рельефная','ткань','Объёмные точки по всей поверхности')+bar([['Белая','ткань чехла'],['Знак','выткан тон в тон'],['Синий кант','по краю волны']])),
'08':page(im(R+'gd_frame_28s.jpg','width:900px;left:0;top:-60px'),head('Чехол','снимается','Молния снизу, во сне не мешает')+bar([['1','переверните подушку'],['2','расстегните молнию'],['3','снимите чехол']])),
'09':page(im(F+'09.jpg','width:900px;left:0;top:-5px'),head('Доброе','утро','',74)+`<div class=pill style="left:44px;top:222px;padding:12px 20px;font-size:29px;line-height:1.2">Начинается<br>с удобной подушки</div>`,'linear-gradient(90deg,#f4eee4d0,#f4eee400 45%)'),
'10':page('<div style="inset:0;background:radial-gradient(circle at 50% 58%,#fbf7f0,#e6dccd 75%)"></div><svg width=900 height=1200 style="left:0;top:0;filter:blur(13px)"><path d="M50 745L707 935L865 870L885 915L712 985L45 800z" fill="#3b2f1f" opacity=".5"/></svg>'+im('../../../../kaspi/wave_35x60/gen/box_cutout.png','width:830px;left:35px;top:410px'),head('В подарочной','коробке','Готова к вручению')+bar([['Матовый','чёрный картон'],['Серебро','тиснение логотипа']]),'none'),
'11':page(im(F+'11.jpg'),head('Простой','уход','Чехол можно стирать')+bar(Object.assign([['30°','стирка'],['Средний','отжим'],['Без','отбеливателя']],{size:40}))),
'12':page(im(F+'12.jpg','width:900px;left:0;top:78px'),head('Для себя','и близких','Подушка «Волна», 60×35 см')),
'13':page('',head('Качество','в деталях','Реальные фото нашей подушки')+
 tile(R+'gd_frame_8s.jpg','50% 45%','cover','Ровный кант','left:44px;top:350px;width:394px;height:390px')+
 tile(R+'gd_frame_13s_label.jpg','68% 96%','190%','Бирка ATARIA','left:462px;top:350px;width:394px;height:390px')+
 tile(R+'video_frame_12s_texture.jpg','40% 45%','cover','Объёмная ткань','left:44px;top:766px;width:394px;height:390px')+
 tile(R+'gd_frame_45s_zipper.jpg','100% 40%','170%','Аккуратная молния','left:462px;top:766px;width:394px;height:390px'),'linear-gradient(#f4eee4,#e6dccd)')};
(async()=>{for(const n in S)fs.writeFileSync(`${__dirname}/${n}.html`,S[n]);
const b=await chromium.launch();await Promise.all(['01','02',...Object.keys(S)].map(async n=>{const p=await b.newPage({viewport:{width:1000,height:1200}});await p.goto(`file://${__dirname}/${n}.html`);await p.evaluate(()=>document.fonts.ready);await p.locator('.c').screenshot({path:`${__dirname}/../wave_${n}.jpg`,type:'jpeg',quality:94})}));await b.close()})()
