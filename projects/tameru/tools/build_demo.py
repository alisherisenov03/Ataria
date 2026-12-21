"""Демо-сборка Qazna для опубликованной страницы: сайт (рус + каз) + приложение без сервера."""
# Запуск: сервер бота на 127.0.0.1:8090, затем OUT=папка python3 tools/build_demo.py
import json, urllib.request, shutil, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.environ.get('OUT', '/tmp/qazna-demo')
shutil.rmtree(P, ignore_errors=True)
os.makedirs(P + '/img'); os.makedirs(P + '/brand')
shutil.copytree(ROOT + '/site/assets', P + '/assets')
shutil.copytree(ROOT + '/site/media', P + '/media')
shutil.copytree(ROOT + '/brand/avatars', P + '/brand/avatars')
for f in ['qaz.png', 'qaz-joy.png', 'qaz-praise.png', 'qaz-concern.png', 'qaz-remind.png', 'mascot-128.png', 'mascot-180.png', 'mascot-192.png'] + [f'avatar-{i}.png' for i in range(1, 7)]:
    shutil.copy(f'{ROOT}/brand/{f}', f'{P}/brand/{f}')

# ответы бота для демо-чата
qs = ["сколько можно тратить", "отчёт за неделю", "мои рассрочки", "мои цели", "бүгін қанша жұмсауға болады"]
demo = {}
for q in qs:
    req = urllib.request.Request("http://127.0.0.1:8090/api/msg", data=json.dumps({"user": "demo", "text": q}).encode(), headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req))
    for x in r.get("replies", []):
        if x.get("image"):
            name = os.path.basename(x["image"]); shutil.copy(os.path.join(ROOT, "bot/out", name), os.path.join(P, "img", name)); x["image"] = "img/" + name
    demo[q] = r
json.dump(demo, open(P + "/demo.json", "w"), ensure_ascii=False)
state = urllib.request.urlopen("http://127.0.0.1:8090/api/state?user=demo").read()
open(P + "/state.json", "wb").write(state)

def links(s):
    s = s.replace('<link rel="manifest" href="/manifest.webmanifest">', '')
    s = s.replace('href="/app/?tab=chat"', 'href="app.html#chat"').replace('href="/app/"', 'href="app.html"')
    s = re.sub(r'(href|src)="/kk/"', r'\1="kk-index.html"', s)
    s = re.sub(r'(href|src)="/kk/(features|pricing|safety)\.html"', r'\1="kk-\2.html"', s)
    s = s.replace('href="/"', 'href="index.html"')
    s = re.sub(r'(href|src)="/(features|pricing|safety)\.html"', r'\1="\2.html"', s)
    s = re.sub(r'"/(brand|assets|media)/', r'"\1/', s)
    return s

for pg in ['index', 'features', 'pricing', 'safety']:
    open(f'{P}/{pg}.html', 'w').write(links(open(f'{ROOT}/site/{pg}.html').read()))
    open(f'{P}/kk-{pg}.html', 'w').write(links(open(f'{ROOT}/site/kk/{pg}.html').read()))
js = open(P + '/assets/site.js').read()
js = re.sub(r"\n  if \(window.isSecureContext && 'serviceWorker'[^\n]*\n", "\n", js)
open(P + '/assets/site.js', 'w').write(js)

a = links(open(ROOT + '/site/app/index.html').read())
a = re.sub(r"if \(window.isSecureContext && 'serviceWorker' in navigator\)[^\n]*\n", "", a)
a = a.replace('/brand/', 'brand/')
shim = '''<script>
/* Демо без сервера: данные Алии сохранены в state.json, бот отвечает на примеры из demo.json */
{const real=window.fetch.bind(window);let D=null,ST=null;
const J=b=>new Response(JSON.stringify(b),{headers:{'Content-Type':'application/json'}});
window.fetch=async(u,o)=>{u=String(u);
 if(u.startsWith('/api/state')){ST=ST||await (await real('state.json')).json();return J(ST);}
 if(u.startsWith('/api/profile')){ST=ST||await (await real('state.json')).json();const b=JSON.parse(o.body);if('name' in b)ST.name=b.name;if(b.avatar)ST.profile=b.avatar;return J(ST);}
 if(u.startsWith('/api/paykey'))return J({url:'https://example.com/api/pay?key=demo-(в-полной-версии-здесь-ваша-личная-ссылка)'});
 if(u.startsWith('/api/msg')){D=D||await (await real('demo.json')).json();const t=JSON.parse(o.body).text.toLowerCase().trim();
  const k=Object.keys(D).find(k=>k===t)||Object.keys(D).find(k=>t.includes(k.split(' ').pop())||k.includes(t));
  const body=k?D[k]:/\\d/.test(t)?{replies:[{text:'Это демо: запись не сохраняется. В полной версии Qaz запишет «'+t+'» и сразу пересчитает бюджет.'}]}:{replies:[{text:'Это демо-страница без сервера: здесь Qaz отвечает только на примеры — «сколько можно тратить», «отчёт за неделю», «мои рассрочки», «мои цели», «бүгін қанша жұмсауға болады». Полная версия понимает любые траты текстом и голосом.'}]};
  return new Response(JSON.stringify(body),{headers:{'Content-Type':'application/json'}});}
 if(u.startsWith('/api/upload'))return J({replies:[{text:'В полной версии Qaz прочитает чек (сумму и магазин) или выписку Kaspi в PDF и запишет траты. Это демо: файл никуда не отправлен.'}]});
 if(u.startsWith('/api/voice'))return new Response(JSON.stringify({replies:[{text:'Голос работает в полной версии.'}]}));
 return real(u,o)};}
</script>'''
a = a.replace('<script>', shim + '\n<script>', 1)
# в демо добавляем ссылку обратно на сайт
a = a.replace('<header class="ah" id="head"></header>', '<a href="index.html" style="display:block;background:#0A1428;color:#A6E9CF;font:600 13px Inter,sans-serif;text-align:center;padding:8px;text-decoration:none">Это демо. Вернуться на сайт</a>\n  <header class="ah" id="head"></header>')
open(P + '/app.html', 'w').write(a)
left = [m for f in os.listdir(P) if f.endswith('.html') for m in re.findall(r'"/(?:brand|assets|media|app|features|pricing|safety|kk)[^"]*"', open(f'{P}/{f}').read())]
print('корневых ссылок осталось:', left)
