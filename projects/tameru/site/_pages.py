"""Сборка страниц сайта Qazna из общего шаблона: python3 site/_pages.py
Шапка, подвал и переходы одинаковые на всех страницах; меняется только содержимое."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

HEAD = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#0F1B33">
<meta name="view-transition" content="same-origin">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" href="/brand/mascot-192.png">
<link rel="apple-touch-icon" href="/brand/mascot-180.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Unbounded:wght@500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css">
</head>
<body>
<header class="top">
  <div class="wrap">
    <a class="logo" href="/" aria-label="Qazna — на главную"><img src="/brand/mascot-128.png" alt=""><b>Qazna</b></a>
    <nav class="links" aria-label="Разделы сайта">
      <a href="/">Главная</a>
      <a href="/features.html">Возможности</a>
      <a href="/pricing.html">Тарифы</a>
      <a href="/safety.html">Безопасность</a>
    </nav>
    <a class="btn jade small" href="/app/">Открыть приложение</a>
  </div>
</header>
<main>
"""

FOOT = """</main>
<footer>
  <div class="wrap">
    <div>
      <a class="logo" href="/" style="margin-bottom:14px"><img src="/brand/mascot-128.png" alt=""><b>Qazna</b></a>
      <p style="max-width:320px">Помощник по личным деньгам в WhatsApp и приложении. Понимает русский и казахский.</p>
    </div>
    <div><h4>Продукт</h4><a href="/features.html">Возможности</a><a href="/pricing.html">Тарифы</a><a href="/app/">Приложение</a></div>
    <div><h4>Помощь</h4><a href="/safety.html">Безопасность и вопросы</a><a href="/app/?tab=chat" data-wa>Написать Qaz</a></div>
    <div class="legal"><span>© 2026 Qazna. [ИП / ТОО, БИН]</span><span>Qazna не даёт инвестиционных советов.</span></div>
  </div>
</footer>
<script src="/assets/site.js"></script>
</body>
</html>
"""

ICON = {
    "bank": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#3FD0A0" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l8 4v2H4V7z"/><path d="M6 10v7M10 10v7M14 10v7M18 10v7M3 20h18"/></svg>',
    "lang": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#3FD0A0" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/></svg>',
    "chat": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#3FD0A0" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/></svg>',
}

INDEX = """
<section class="hero dark">
  <div class="wrap">
    <div class="copy">
      <h1>Деньги под присмотром. Без таблиц.</h1>
      <p class="lead">Напишите или скажите голосом «продукты 4500». Гусь Qaz посчитает, сколько можно тратить сегодня, напомнит о рассрочках и поможет накопить на цель.</p>
      <div class="cta">
        <a class="btn jade" href="/app/">Открыть приложение</a>
        <a class="btn line" href="/app/?tab=chat" data-wa>Написать Qaz</a>
      </div>
      <div class="trust">
        <span>{bank}Без доступа к банку</span>
        <span>{lang}Русский и қазақша</span>
        <span>{chat}WhatsApp и приложение</span>
      </div>
    </div>
    <div class="stage" aria-label="Пример переписки с Qaz">
      <img class="goose" src="/brand/qaz-praise.png" alt="">
      <div class="phone">
        <div class="bar"><img src="/brand/mascot-128.png" alt=""><div><b>Qaz</b><small>онлайн</small></div></div>
        <div class="thread">
          <div class="msg me">продукты 4500</div>
          <div class="msg qaz">Записал: <b>Продукты −4 500 ₸</b>. Можно тратить <b>11 990 ₸ в день</b>.</div>
          <div class="msg me">сколько можно тратить?</div>
          <div class="msg qaz"><img src="/media/card-today.jpg" alt="Карточка: сколько можно тратить сегодня" width="200" height="200">До зарплаты 20 дн. Держимся плана!</div>
          <div class="msg me">телефон төледім</div>
          <div class="msg qaz">Телефон төлемі белгіленді. Қалған төлем: <b>2 / 12</b>.</div>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="sec">
  <div class="wrap">
    <div class="sec-head">
      <h2>Три шага, и бюджет ведёт себя сам</h2>
      <p>Никаких таблиц и категорий вручную. Достаточно писать Qaz так, как вы написали бы другу.</p>
    </div>
    <div class="steps">
      <div class="step"><h3>Расскажите о деньгах</h3><p>Один раз: зарплата и её день, рассрочки, садик, коммуналка. Например, <code>зарплата 350000, 10 числа</code>.</p></div>
      <div class="step"><h3>Пишите или говорите траты</h3><p>Текстом или голосом: <code>такси 2000</code>. Категорию Qaz поставит сам.</p></div>
      <div class="step"><h3>Получайте ответы картинками</h3><p>Сколько можно тратить сегодня, отчёт за неделю, календарь платежей и копилки. Напоминания приходят заранее.</p></div>
    </div>
  </div>
</section>

<section class="sec dark">
  <div class="wrap lang">
    <div>
      <div class="sec-head" style="margin-bottom:0">
        <h2>Говорит на вашем языке</h2>
        <p>Пишите по-русски или по-казахски, текстом или голосом. Qaz ответит на том же языке, и карточки тоже будут на нём.</p>
      </div>
      <div class="switch" data-lang-switch role="group" aria-label="Язык примера">
        <button type="button" data-lang="ru" aria-pressed="true">Русский</button>
        <button type="button" data-lang="kk" aria-pressed="false">Қазақша</button>
      </div>
    </div>
    <div class="chatbox" aria-live="polite">
      <div class="msg me swap" data-say="me">продукты 4500</div>
      <div class="msg qaz swap" data-say="qaz">Записал: <b>Продукты −4 500 ₸</b>.<br>До зарплаты 29 дн. Можно тратить <b>11 486 ₸ в день</b>.</div>
    </div>
  </div>
</section>

<section class="sec">
  <div class="wrap">
    <div class="sec-head">
      <h2>Выберите своего героя</h2>
      <p>В приложении есть готовые 3D-аватары в стиле Qaz. Выберите своего и подберите цвет фона.</p>
    </div>
    <div class="heroes">
      <figure><div class="ring" style="background:#19B884"><img src="/brand/avatar-1.png" alt="Аватар: девушка с длинными волосами"></div></figure>
      <figure><div class="ring" style="background:#0F1B33"><img src="/brand/avatar-2.png" alt="Аватар: молодой мужчина"></div></figure>
      <figure><div class="ring" style="background:#F2B544"><img src="/brand/avatar-3.png" alt="Аватар: женщина в платке"></div></figure>
      <figure><div class="ring" style="background:#A6E9CF"><img src="/brand/avatar-4.png" alt="Аватар: мужчина в очках с бородой"></div></figure>
      <figure><div class="ring" style="background:#1D3060"><img src="/brand/avatar-5.png" alt="Аватар: студентка в очках"></div></figure>
      <figure><div class="ring" style="background:#19B884"><img src="/brand/avatar-6.png" alt="Аватар: парень в кепке"></div></figure>
    </div>
  </div>
</section>

<section class="sec" style="padding-top:0">
  <div class="wrap">
    <div class="final">
      <div>
        <h2>Начните с одной траты</h2>
        <p>Напишите Qaz, сколько потратили сегодня. Остальное он посчитает сам.</p>
        <div class="cta" style="display:flex;flex-wrap:wrap;gap:12px"><a class="btn jade" href="/app/?tab=chat" data-wa>Написать Qaz</a><a class="btn line" href="/features.html">Что умеет Qaz</a></div>
      </div>
      <img src="/brand/qaz-joy.png" alt="">
    </div>
  </div>
</section>
"""

FEATURES = """
<section class="page-hero dark">
  <div class="wrap">
    <h1>Всё, что обычно ведут в таблицах</h1>
    <p>Qaz считает бюджет от зарплаты до зарплаты, следит за рассрочками, ведёт копилки и присылает отчёты картинками. По-русски и по-казахски.</p>
  </div>
</section>
<section class="sec" style="padding-top:40px">
  <div class="wrap">
    <div class="feature">
      <div>
        <h2>Сколько можно тратить сегодня</h2>
        <p>Qaz делит деньги до зарплаты на оставшиеся дни, заранее вычитая обязательные платежи. Если траты идут быстрее плана, он скажет, где проще сэкономить.</p>
        <ul><li>Считает от зарплаты до зарплаты</li><li>Учитывает рассрочки, садик и коммуналку</li><li>Предупреждает, если денег не хватит</li></ul>
        <span class="say">«сколько можно тратить»</span>
      </div>
      <div class="shot"><img src="/media/card-today.jpg" alt="Карточка «Можно тратить сегодня»" width="720" height="720" loading="lazy"></div>
    </div>
    <div class="feature">
      <div>
        <h2>Все рассрочки в одном месте</h2>
        <p>Сколько платить в этом месяце, сколько платежей осталось и когда какая рассрочка закончится. Напоминание приходит за 2 дня и в день оплаты.</p>
        <ul><li>Календарь платежей на 30 дней</li><li>Отметка «оплатила» одной фразой</li><li>Когда рассрочка закрыта, Qaz предложит отправить освободившиеся деньги в копилку</li></ul>
        <span class="say">«мои рассрочки»</span>
      </div>
      <div class="shot"><img src="/media/card-inst.jpg" alt="Карточка рассрочек" width="720" height="720" loading="lazy"></div>
    </div>
    <div class="feature">
      <div>
        <h2>Копилки на цели</h2>
        <p>iPhone, отпуск, подушка безопасности. Назовите цель, сумму и срок, и Qaz скажет, сколько откладывать в неделю.</p>
        <ul><li>Несколько целей одновременно</li><li>Прогресс в процентах</li><li>Qaz радуется вместе с вами, когда цель достигнута</li></ul>
        <span class="say">«копилка iPhone 500000 к 1 марта»</span>
      </div>
      <div class="shot"><img src="/media/card-goals.jpg" alt="Карточка копилок" width="720" height="720" loading="lazy"></div>
    </div>
    <div class="feature">
      <div>
        <h2>Отчёт за неделю</h2>
        <p>Каждое воскресенье: куда ушли деньги по категориям и сравнение с прошлой неделей. Картинкой, которую удобно сохранить.</p>
        <ul><li>Категории расставляются сами</li><li>Сравнение с прошлой неделей</li><li>Траты можно наговорить голосом</li></ul>
        <span class="say">«отчёт за неделю»</span>
      </div>
      <div class="shot"><img src="/media/card-week.jpg" alt="Карточка недельного отчёта" width="720" height="720" loading="lazy"></div>
    </div>
    <div class="feature">
      <div>
        <h2>По-казахски — полностью</h2>
        <p>Qaz понимает казахские сообщения и голосовые: суммы словами, месяцы, «15-і», «7 ай қалды». И отвечает по-казахски, вместе с карточками и напоминаниями.</p>
        <ul><li>Язык ответа — как у вашего сообщения</li><li>Можно переключаться в любой момент</li></ul>
        <span class="say">«бүгін қанша жұмсауға болады»</span>
      </div>
      <div class="shot"><img src="/media/card-today-kk.jpg" alt="Карточка на казахском языке" width="720" height="720" loading="lazy"></div>
    </div>
  </div>
</section>
"""

PRICING = """
<section class="page-hero dark">
  <div class="wrap">
    <h1>Простые тарифы</h1>
    <p>Начните бесплатно. Plus открывает всё, что делает бюджет спокойным: прогноз до зарплаты, рассрочки и напоминания.</p>
  </div>
</section>
<section class="sec" style="padding-top:64px">
  <div class="wrap">
    <div class="plans">
      <div class="plan">
        <h2>Старт</h2>
        <div class="price">0 ₸</div>
        <p class="note">Навсегда</p>
        <ul><li>Учёт трат текстом и голосом</li><li>Отчёт за неделю</li><li>Одна копилка</li><li>Русский и казахский</li></ul>
        <a class="btn navy" href="/app/">Начать бесплатно</a>
      </div>
      <div class="plan main">
        <h2>Qazna Plus</h2>
        <div class="price">[ЦЕНА] ₸ <small>в месяц</small></div>
        <p class="note">Первый месяц бесплатно</p>
        <ul><li>«Можно тратить сегодня» и прогноз до зарплаты</li><li>Рассрочки и напоминания о платежах</li><li>Безлимит копилок и семейный бюджет</li><li>Месячные сторис, аватар и награды</li></ul>
        <a class="btn jade" href="/app/">Попробовать Plus</a>
      </div>
    </div>
    <table class="cmp">
      <caption class="sr">Сравнение тарифов</caption>
      <thead><tr><th scope="col">Возможность</th><th scope="col">Старт</th><th scope="col">Plus</th></tr></thead>
      <tbody>
        <tr><td>Учёт трат текстом и голосом</td><td class="yes">Да</td><td class="yes">Да</td></tr>
        <tr><td>Русский и казахский</td><td class="yes">Да</td><td class="yes">Да</td></tr>
        <tr><td>Отчёт за неделю</td><td class="yes">Да</td><td class="yes">Да</td></tr>
        <tr><td>Копилки</td><td>1</td><td>Без лимита</td></tr>
        <tr><td>Сколько можно тратить сегодня</td><td class="no">Нет</td><td class="yes">Да</td></tr>
        <tr><td>Рассрочки и напоминания</td><td class="no">Нет</td><td class="yes">Да</td></tr>
        <tr><td>Семейный бюджет</td><td class="no">Нет</td><td class="yes">Да</td></tr>
      </tbody>
    </table>
  </div>
</section>
"""

SAFETY = """
<section class="page-hero dark">
  <div class="wrap">
    <h1>Ваши деньги остаются вашими</h1>
    <p>Qaz не подключается к банку и ничего не списывает. Он только считает то, что вы ему пишете.</p>
  </div>
</section>
<section class="sec dark" style="padding-top:0">
  <div class="wrap rules">
    <div class="rule">{bank}<h3>Без доступа к банку</h3><p>Qaz никогда не просит пароли, коды из SMS или данные карт. Траты вы пишете сами или присылаете чек.</p></div>
    <div class="rule">{chat}<h3>Только ваши данные</h3><p>Ваши траты видите только вы. Мы не продаём и не передаём их третьим лицам.</p></div>
    <div class="rule">{lang}<h3>Без советов по инвестициям</h3><p>Qazna помогает с бюджетом, платежами и накоплениями. Покупать акции или другие активы мы не советуем.</p></div>
  </div>
</section>
<section class="sec">
  <div class="wrap">
    <div class="sec-head"><h2>Частые вопросы</h2></div>
    <div class="faq">
      <details><summary>Нужно ли давать доступ к банку?</summary><p>Нет. Qaz не подключается к банку и не просит пароли, коды из SMS или данные карт. Вы сами пишете траты, присылаете фото чека или выписку.</p></details>
      <details><summary>Кто видит мои данные?</summary><p>Только вы. Данные можно удалить по запросу. [Политика конфиденциальности — ссылка]</p></details>
      <details><summary>Qaz понимает казахский?</summary><p>Да. Пишите или говорите по-казахски, Qaz ответит по-казахски. Можно в любой момент перейти на русский.</p></details>
      <details><summary>Нужно ли скачивать приложение?</summary><p>Не обязательно. Можно общаться в WhatsApp, а приложение ставится на телефон с сайта одной кнопкой.</p></details>
      <details><summary>Это инвестиционный совет?</summary><p>Нет. Qazna помогает с бюджетом, платежами и накоплениями. Советов по покупке акций и других активов мы не даём.</p></details>
    </div>
  </div>
</section>
"""

PAGES = {
    "index.html": ("Qazna — деньги под присмотром", "Qazna — помощник по личным деньгам в WhatsApp и приложении. Пишите или говорите траты по-русски или по-казахски, а гусь Qaz считает бюджет, напоминает о рассрочках и ведёт копилки.", INDEX),
    "features.html": ("Возможности — Qazna", "Что умеет Qaz: сколько можно тратить сегодня, рассрочки и напоминания, копилки, недельные отчёты, русский и казахский.", FEATURES),
    "pricing.html": ("Тарифы — Qazna", "Тарифы Qazna: бесплатный Старт и Qazna Plus.", PRICING),
    "safety.html": ("Безопасность и вопросы — Qazna", "Qaz не подключается к банку и не просит пароли. Ответы на частые вопросы.", SAFETY),
}

for name, (title, desc, body) in PAGES.items():
    html = HEAD.format(title=title, desc=desc) + body.replace("{bank}", ICON["bank"]).replace("{lang}", ICON["lang"]).replace("{chat}", ICON["chat"]) + FOOT
    with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
        f.write(html)
    print("ok", name)
