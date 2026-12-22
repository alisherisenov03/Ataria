"""Сборка страниц сайта Qazna из общего шаблона: python3 site/_pages.py
Шапка, подвал и переходы одинаковые на всех страницах; меняется только содержимое."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

HEAD = """<!doctype html>
<html lang="{html_lang}">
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
<link rel="alternate" hreflang="ru" href="{ru_url}"><link rel="alternate" hreflang="kk" href="{kk_url}">
</head>
<body>
<header class="top">
  <div class="wrap">
    <a class="logo" href="{base}" aria-label="{home_aria}"><img src="/brand/mascot-128.png" alt=""><b>Qazna</b></a>
    <nav class="links" aria-label="{nav_aria}">
      <a href="{base}">{n_home}</a>
      <a href="{base}features.html">{n_feat}</a>
      <a href="{base}pricing.html">{n_price}</a>
      <a href="{base}safety.html">{n_safe}</a>
    </nav>
    <a class="lang-btn" href="{alt_url}" hreflang="{alt_lang}" lang="{alt_lang}" title="{alt_title}">{alt_label}</a>
    <a class="btn jade small" href="/app/">{open_app}</a>
  </div>
</header>
<main>
"""

FOOT = """</main>
<footer>
  <div class="wrap">
    <div>
      <a class="logo" href="{base}" style="margin-bottom:14px"><img src="/brand/mascot-128.png" alt=""><b>Qazna</b></a>
      <p style="max-width:320px">{f_about}</p>
    </div>
    <div><h4>{f_prod}</h4><a href="{base}features.html">{n_feat}</a><a href="{base}pricing.html">{n_price}</a><a href="/app/">{f_app}</a></div>
    <div><h4>{f_help}</h4><a href="{base}safety.html">{f_safe}</a><a href="/app/?tab=chat" data-wa>{f_write}</a><a href="{base}privacy.html">{f_priv}</a></div>
    <div class="legal"><span>© 2026 Qazna. {f_legal}</span><span>{f_noinv}</span></div>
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
      <p class="lead">Напишите «продукты 4500». Гусь Qaz посчитает, сколько можно тратить сегодня, напомнит о рассрочках и поможет накопить на цель.</p>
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
      <div class="step"><h3>Пишите траты</h3><p>Обычным сообщением: <code>такси 2000</code>. Категорию Qaz поставит сам.</p></div>
      <div class="step"><h3>Получайте ответы картинками</h3><p>Сколько можно тратить сегодня, отчёт за неделю, календарь платежей и копилки. Напоминания приходят заранее.</p></div>
    </div>
  </div>
</section>

<section class="sec dark">
  <div class="wrap lang">
    <div>
      <div class="sec-head" style="margin-bottom:0">
        <h2>Говорит на вашем языке</h2>
        <p>Пишите по-русски или по-казахски. Qaz ответит на том же языке, и карточки тоже будут на нём.</p>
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
        <ul><li>Категории расставляются сами</li><li>Сравнение с прошлой неделей</li><li>Можно прислать фото чека</li></ul>
        <span class="say">«отчёт за неделю»</span>
      </div>
      <div class="shot"><img src="/media/card-week.jpg" alt="Карточка недельного отчёта" width="720" height="720" loading="lazy"></div>
    </div>
    <div class="feature">
      <div>
        <h2>По-казахски — полностью</h2>
        <p>Qaz понимает казахские сообщения: суммы словами, месяцы, «15-і», «7 ай қалды». И отвечает по-казахски, вместе с карточками и напоминаниями.</p>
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
        <ul><li>Учёт трат сообщениями и по чекам</li><li>Отчёт за неделю</li><li>Одна копилка</li><li>Русский и казахский</li></ul>
        <a class="btn navy" href="/app/">Начать бесплатно</a>
      </div>
      <div class="plan main">
        <h2>Qazna Plus</h2>
        <div class="price">1 999 ₸ <small>в месяц</small></div>
        <p class="note">Первые 3 дня бесплатно</p>
        <ul><li>«Можно тратить сегодня» и прогноз до зарплаты</li><li>Рассрочки и напоминания о платежах</li><li>Безлимит копилок и семейный бюджет</li><li>Месячные сторис, аватар и награды</li></ul>
        <a class="btn jade" href="/app/">Попробовать Plus</a>
      </div>
      <div class="plan">
        <h2>Qazna Семья</h2>
        <div class="price">3 990 ₸ <small>в месяц</small></div>
        <p class="note">До 2 человек. До 5 человек — 5 990 ₸</p>
        <ul><li>Всё из Plus у каждого в семье</li><li>Общий бюджет: видно, кто сколько потратил</li><li>У каждого своё приложение и свой WhatsApp</li><li>Семейные копилки</li></ul>
        <a class="btn navy" href="/app/">Попробовать</a>
      </div>
    </div>
    <table class="cmp">
      <caption class="sr">Сравнение тарифов</caption>
      <thead><tr><th scope="col">Возможность</th><th scope="col">Старт</th><th scope="col">Plus</th></tr></thead>
      <tbody>
        <tr><td>Учёт трат сообщениями и по чекам</td><td class="yes">Да</td><td class="yes">Да</td></tr>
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
      <details><summary>Кто видит мои данные?</summary><p>Только вы. Удалить все свои данные можно в приложении или в WhatsApp. Подробнее — в <a href="/privacy.html">политике конфиденциальности</a>.</p></details>
      <details><summary>Qaz понимает казахский?</summary><p>Да. Пишите по-казахски, Qaz ответит по-казахски. Можно в любой момент перейти на русский.</p></details>
      <details><summary>Нужно ли скачивать приложение?</summary><p>Не обязательно. Можно общаться в WhatsApp, а приложение ставится на телефон с сайта одной кнопкой.</p></details>
      <details><summary>Это инвестиционный совет?</summary><p>Нет. Qazna помогает с бюджетом, платежами и накоплениями. Советов по покупке акций и других активов мы не даём.</p></details>
    </div>
  </div>
</section>
"""

INDEX_KK = """
<section class="hero dark">
  <div class="wrap">
    <div class="copy">
      <h1>Ақшаңыз бақылауда. Кестесіз.</h1>
      <p class="lead">«Азық-түлік 4500» деп жазыңыз немесе айтыңыз. Qaz бүгін қанша жұмсауға болатынын есептейді, бөліп төлеулер туралы еске салады және мақсатқа жинауға көмектеседі.</p>
      <div class="cta">
        <a class="btn jade" href="/app/">Қосымшаны ашу</a>
        <a class="btn line" href="/app/?tab=chat" data-wa>Qaz-ға жазу</a>
      </div>
      <div class="trust">
        <span>{bank}Банкке кіру рұқсатынсыз</span>
        <span>{lang}Қазақша және орысша</span>
        <span>{chat}WhatsApp және қосымша</span>
      </div>
    </div>
    <div class="stage" aria-label="Qaz-бен хат алмасу үлгісі">
      <img class="goose" src="/brand/qaz-praise.png" alt="">
      <div class="phone">
        <div class="bar"><img src="/brand/mascot-128.png" alt=""><div><b>Qaz</b><small>желіде</small></div></div>
        <div class="thread">
          <div class="msg me">азық-түлік 4500</div>
          <div class="msg qaz">Жаздым: <b>Азық-түлік −4 500 ₸</b>. Күніне <b>11 990 ₸</b> жұмсауға болады.</div>
          <div class="msg me">бүгін қанша жұмсауға болады?</div>
          <div class="msg qaz"><img src="/media/card-today-kk.jpg" alt="Карточка: бүгін қанша жұмсауға болады" width="200" height="200">Жалақыға дейін 20 күн. Жоспардан таймайық!</div>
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
      <h2>Үш қадам — бюджет өзі реттеледі</h2>
      <p>Кесте де, санаттарды қолмен толтыру да керек емес. Qaz-ға досыңызға жазғандай жаза беріңіз.</p>
    </div>
    <div class="steps">
      <div class="step"><h3>Ақшаңыз туралы айтыңыз</h3><p>Бір рет қана: жалақы және оның күні, бөліп төлеулер, балабақша, коммуналдық төлемдер. Мысалы, <code>жалақы 350000, 10-ы</code>.</p></div>
      <div class="step"><h3>Шығындарды жазыңыз</h3><p>Қарапайым хабарламамен: <code>такси 2000</code>. Санатын Qaz өзі қояды.</p></div>
      <div class="step"><h3>Жауаптарды суретпен алыңыз</h3><p>Бүгін қанша жұмсауға болады, апталық есеп, төлемдер күнтізбесі және жинақтар. Еске салулар алдын ала келеді.</p></div>
    </div>
  </div>
</section>

<section class="sec dark">
  <div class="wrap lang">
    <div>
      <div class="sec-head" style="margin-bottom:0">
        <h2>Сіздің тіліңізде сөйлейді</h2>
        <p>Қазақша немесе орысша жазыңыз. Qaz сол тілде жауап береді, карточкалар да сол тілде болады.</p>
      </div>
      <div class="switch" data-lang-switch role="group" aria-label="Мысалдың тілі">
        <button type="button" data-lang="kk" aria-pressed="true">Қазақша</button>
        <button type="button" data-lang="ru" aria-pressed="false">Русский</button>
      </div>
    </div>
    <div class="chatbox" aria-live="polite">
      <div class="msg me swap" data-say="me">азық-түлік 4500</div>
      <div class="msg qaz swap" data-say="qaz">Жаздым: <b>Азық-түлік −4 500 ₸</b>.<br>Жалақыға дейін 29 күн. Күніне <b>11 486 ₸</b> жұмсауға болады.</div>
    </div>
  </div>
</section>

<section class="sec">
  <div class="wrap">
    <div class="sec-head">
      <h2>Өз кейіпкеріңізді таңдаңыз</h2>
      <p>Қосымшада Qaz стиліндегі дайын 3D-аватарлар бар. Өзіңіздікін таңдап, фон түсін, тері реңкін және аксессуарларды таңдаңыз.</p>
    </div>
    <div class="heroes">
      <figure><div class="ring" style="background:#19B884"><img src="/brand/avatar-1.png" alt="Аватар: ұзын шашты қыз"></div></figure>
      <figure><div class="ring" style="background:#0F1B33"><img src="/brand/avatar-2.png" alt="Аватар: жас жігіт"></div></figure>
      <figure><div class="ring" style="background:#F2B544"><img src="/brand/avatar-3.png" alt="Аватар: орамал таққан әйел"></div></figure>
      <figure><div class="ring" style="background:#A6E9CF"><img src="/brand/avatar-4.png" alt="Аватар: көзілдірікті сақалды ер адам"></div></figure>
      <figure><div class="ring" style="background:#1D3060"><img src="/brand/avatar-5.png" alt="Аватар: көзілдірікті студент қыз"></div></figure>
      <figure><div class="ring" style="background:#19B884"><img src="/brand/avatar-6.png" alt="Аватар: кепка киген жігіт"></div></figure>
    </div>
  </div>
</section>

<section class="sec" style="padding-top:0">
  <div class="wrap">
    <div class="final">
      <div>
        <h2>Бір шығыннан бастаңыз</h2>
        <p>Бүгін қанша жұмсағаныңызды Qaz-ға жазыңыз. Қалғанын ол өзі есептейді.</p>
        <div class="cta" style="display:flex;flex-wrap:wrap;gap:12px"><a class="btn jade" href="/app/?tab=chat" data-wa>Qaz-ға жазу</a><a class="btn line" href="/kk/features.html">Qaz не істей алады</a></div>
      </div>
      <img src="/brand/qaz-joy.png" alt="">
    </div>
  </div>
</section>
"""

FEATURES_KK = """
<section class="page-hero dark">
  <div class="wrap">
    <h1>Әдетте кестеде жүргізілетін бәрі</h1>
    <p>Qaz бюджетті жалақыдан жалақыға дейін есептейді, бөліп төлеулерді қадағалайды, жинақтарды жүргізеді және есептерді сурет түрінде жібереді. Қазақша және орысша.</p>
  </div>
</section>
<section class="sec" style="padding-top:40px">
  <div class="wrap">
    <div class="feature">
      <div>
        <h2>Бүгін қанша жұмсауға болады</h2>
        <p>Qaz жалақыға дейінгі ақшаны қалған күндерге бөледі, міндетті төлемдерді алдын ала шегереді. Шығын жоспардан жылдам кетсе, қай жерден үнемдеу оңай екенін айтады.</p>
        <ul><li>Жалақыдан жалақыға дейін есептейді</li><li>Бөліп төлеулерді, балабақша мен коммуналдық төлемдерді ескереді</li><li>Ақша жетпейтін болса, алдын ала ескертеді</li></ul>
        <span class="say">«бүгін қанша жұмсауға болады»</span>
      </div>
      <div class="shot"><img src="/media/card-today-kk.jpg" alt="«Бүгін жұмсауға болады» карточкасы" width="720" height="720" loading="lazy"></div>
    </div>
    <div class="feature">
      <div>
        <h2>Барлық бөліп төлеулер бір жерде</h2>
        <p>Осы айда қанша төлеу керек, қанша төлем қалды және қай бөліп төлеу қашан аяқталады. Еске салу 2 күн бұрын және төлем күні келеді.</p>
        <ul><li>30 күндік төлем күнтізбесі</li><li>«Төледім» деген бір сөзбен белгілеу</li><li>Бөліп төлеу жабылғанда, Qaz босаған ақшаны жинаққа салуды ұсынады</li></ul>
        <span class="say">«бөліп төлеулерім»</span>
      </div>
      <div class="shot"><img src="/media/card-inst-kk.jpg" alt="Бөліп төлеулер карточкасы" width="720" height="720" loading="lazy"></div>
    </div>
    <div class="feature">
      <div>
        <h2>Мақсатқа арналған жинақтар</h2>
        <p>iPhone, демалыс, қаржылық қор. Мақсатты, соманы және мерзімді атаңыз — Qaz аптасына қанша салу керектігін айтады.</p>
        <ul><li>Бірнеше мақсат бір уақытта</li><li>Пайызбен көрсетілген прогресс</li><li>Мақсатқа жеткенде Qaz сізбен бірге қуанады</li></ul>
        <span class="say">«iPhone-ға жинаймын 500000 1 наурызға дейін»</span>
      </div>
      <div class="shot"><img src="/media/card-goals-kk.jpg" alt="Жинақтар карточкасы" width="720" height="720" loading="lazy"></div>
    </div>
    <div class="feature">
      <div>
        <h2>Апталық есеп</h2>
        <p>Әр жексенбі сайын: ақша қай санаттарға кеткені және өткен аптамен салыстыру. Сақтауға ыңғайлы сурет түрінде.</p>
        <ul><li>Санаттар өздігінен қойылады</li><li>Өткен аптамен салыстыру</li><li>Чектің суретін жіберуге болады</li></ul>
        <span class="say">«апталық есеп»</span>
      </div>
      <div class="shot"><img src="/media/card-week-kk.jpg" alt="Апталық есеп карточкасы" width="720" height="720" loading="lazy"></div>
    </div>
    <div class="feature">
      <div>
        <h2>Орысша да — толығымен</h2>
        <p>Qaz орысша хабарламаларды да түсінеді және орысша жауап береді, карточкалары мен еске салулары да орысша болады.</p>
        <ul><li>Жауап тілі — хабарламаңыздың тілінде</li><li>Тілді кез келген сәтте ауыстыруға болады</li></ul>
        <span class="say">«сколько можно тратить»</span>
      </div>
      <div class="shot"><img src="/media/card-today.jpg" alt="Орыс тіліндегі карточка" width="720" height="720" loading="lazy"></div>
    </div>
  </div>
</section>
"""

PRICING_KK = """
<section class="page-hero dark">
  <div class="wrap">
    <h1>Қарапайым тарифтер</h1>
    <p>Тегін бастаңыз. Plus бюджетті тыныш ететін бәрін ашады: жалақыға дейінгі болжам, бөліп төлеулер және еске салулар.</p>
  </div>
</section>
<section class="sec" style="padding-top:64px">
  <div class="wrap">
    <div class="plans">
      <div class="plan">
        <h2>Бастау</h2>
        <div class="price">0 ₸</div>
        <p class="note">Мерзімсіз</p>
        <ul><li>Шығындарды хабарлама және чек арқылы есепке алу</li><li>Апталық есеп</li><li>Бір жинақ</li><li>Қазақша және орысша</li></ul>
        <a class="btn navy" href="/app/">Тегін бастау</a>
      </div>
      <div class="plan main">
        <h2>Qazna Plus</h2>
        <div class="price">1 999 ₸ <small>айына</small></div>
        <p class="note">Алғашқы 3 күн тегін</p>
        <ul><li>«Бүгін қанша жұмсауға болады» және жалақыға дейінгі болжам</li><li>Бөліп төлеулер және төлем туралы еске салулар</li><li>Шексіз жинақтар және отбасылық бюджет</li><li>Айлық сторис, аватар және марапаттар</li></ul>
        <a class="btn jade" href="/app/">Plus-ты байқап көру</a>
      </div>
      <div class="plan">
        <h2>Qazna Отбасы</h2>
        <div class="price">3 990 ₸ <small>айына</small></div>
        <p class="note">2 адамға дейін. 5 адамға дейін — 5 990 ₸</p>
        <ul><li>Отбасының әр мүшесінде Plus мүмкіндіктері</li><li>Ортақ бюджет: кім қанша жұмсағаны көрінеді</li><li>Әркімде өз қосымшасы және WhatsApp</li><li>Отбасылық жинақтар</li></ul>
        <a class="btn navy" href="/app/">Байқап көру</a>
      </div>
    </div>
    <table class="cmp">
      <caption class="sr">Тарифтерді салыстыру</caption>
      <thead><tr><th scope="col">Мүмкіндік</th><th scope="col">Бастау</th><th scope="col">Plus</th></tr></thead>
      <tbody>
        <tr><td>Шығындарды хабарлама және чек арқылы есепке алу</td><td class="yes">Иә</td><td class="yes">Иә</td></tr>
        <tr><td>Қазақша және орысша</td><td class="yes">Иә</td><td class="yes">Иә</td></tr>
        <tr><td>Апталық есеп</td><td class="yes">Иә</td><td class="yes">Иә</td></tr>
        <tr><td>Жинақтар</td><td>1</td><td>Шексіз</td></tr>
        <tr><td>Бүгін қанша жұмсауға болады</td><td class="no">Жоқ</td><td class="yes">Иә</td></tr>
        <tr><td>Бөліп төлеулер және еске салулар</td><td class="no">Жоқ</td><td class="yes">Иә</td></tr>
        <tr><td>Отбасылық бюджет</td><td class="no">Жоқ</td><td class="yes">Иә</td></tr>
      </tbody>
    </table>
  </div>
</section>
"""

SAFETY_KK = """
<section class="page-hero dark">
  <div class="wrap">
    <h1>Ақшаңыз — өз қолыңызда</h1>
    <p>Qaz банкке қосылмайды және ештеңе есептен шығармайды. Ол тек сіз жазғанды есептейді.</p>
  </div>
</section>
<section class="sec dark" style="padding-top:0">
  <div class="wrap rules">
    <div class="rule">{bank}<h3>Банкке кіру рұқсатынсыз</h3><p>Qaz ешқашан құпиясөзді, SMS кодтарын немесе карта деректерін сұрамайды. Шығындарды өзіңіз жазасыз немесе чекті жібересіз.</p></div>
    <div class="rule">{chat}<h3>Деректеріңізді тек сіз көресіз</h3><p>Шығындарыңызды тек сіз көресіз. Біз оларды сатпаймыз және үшінші тұлғаларға бермейміз.</p></div>
    <div class="rule">{lang}<h3>Инвестициялық кеңессіз</h3><p>Qazna бюджет, төлемдер және жинақ бойынша көмектеседі. Акция немесе басқа активтер сатып алуға кеңес бермейміз.</p></div>
  </div>
</section>
<section class="sec">
  <div class="wrap">
    <div class="sec-head"><h2>Жиі қойылатын сұрақтар</h2></div>
    <div class="faq">
      <details><summary>Банкке кіру рұқсатын беру керек пе?</summary><p>Жоқ. Qaz банкке қосылмайды және құпиясөзді, SMS кодтарын немесе карта деректерін сұрамайды. Шығындарды өзіңіз жазасыз, чектің фотосын немесе үзінді көшірмені жібересіз.</p></details>
      <details><summary>Менің деректерімді кім көреді?</summary><p>Тек сіз. Барлық деректеріңізді қосымшада немесе WhatsApp-та өшіруге болады. Толығырақ — <a href="/kk/privacy.html">құпиялылық саясатында</a>.</p></details>
      <details><summary>Qaz орысша түсіне ме?</summary><p>Иә. Орысша жазсаңыз немесе айтсаңыз, Qaz орысша жауап береді. Кез келген уақытта қазақшаға ауысуға болады.</p></details>
      <details><summary>Қосымшаны жүктеу керек пе?</summary><p>Міндетті емес. WhatsApp арқылы сөйлесуге болады, ал қосымша сайттан телефонға бір батырмамен орнатылады.</p></details>
      <details><summary>Бұл инвестициялық кеңес пе?</summary><p>Жоқ. Qazna бюджет, төлемдер және жинақ бойынша көмектеседі. Акциялар мен басқа активтерді сатып алу бойынша кеңес бермейміз.</p></details>
    </div>
  </div>
</section>
"""

UI = {
    "ru": dict(base="/", home_aria="Qazna — на главную", nav_aria="Разделы сайта", n_home="Главная", n_feat="Возможности", n_price="Тарифы", n_safe="Безопасность",
               open_app="Открыть приложение", alt_lang="kk", alt_label="Қаз", alt_title="Қазақша нұсқа",
               f_about="Помощник по личным деньгам в WhatsApp и приложении. Понимает русский и казахский.", f_prod="Продукт", f_app="Приложение", f_help="Помощь",
               f_safe="Безопасность и вопросы", f_write="Написать Qaz", f_legal="ИП «Ecomkz» Исенов А. Ж., ИИН 030711550713", f_priv="Политика конфиденциальности", f_noinv="Qazna не даёт инвестиционных советов."),
    "kk": dict(base="/kk/", home_aria="Qazna — басты бетке", nav_aria="Сайт бөлімдері", n_home="Басты бет", n_feat="Мүмкіндіктер", n_price="Тарифтер", n_safe="Қауіпсіздік",
               open_app="Қосымшаны ашу", alt_lang="ru", alt_label="Рус", alt_title="Русская версия",
               f_about="WhatsApp пен қосымшадағы жеке қаржы көмекшісі. Қазақ және орыс тілдерін түсінеді.", f_prod="Өнім", f_app="Қосымша", f_help="Көмек",
               f_safe="Қауіпсіздік және сұрақтар", f_write="Qaz-ға жазу", f_legal="«Ecomkz» ЖК Исенов А. Ж., ЖСН 030711550713", f_priv="Құпиялылық саясаты", f_noinv="Qazna инвестициялық кеңес бермейді."),
}

PRIVACY = """
<section class="page-hero dark">
  <div class="wrap">
    <h1>Политика конфиденциальности</h1>
    <p>Какие данные собирает Qazna, зачем, где они хранятся и как их удалить. Редакция от 21 декабря 2026 года.</p>
  </div>
</section>
<section class="sec">
  <div class="wrap legal-text">
    <h2>Кто обрабатывает данные</h2>
    <p>Сервис Qazna (сайт qazna-kz.vercel.app, приложение и WhatsApp-бот Qaz) принадлежит индивидуальному предпринимателю «Ecomkz» Исенову Алишеру Жанатовичу, ИИН 030711550713, Республика Казахстан. Вопросы о данных: <a href="mailto:ataria.ecommerce@gmail.com">ataria.ecommerce@gmail.com</a>.</p>
    <p>Мы обрабатываем персональные данные по Закону Республики Казахстан «О персональных данных и их защите». Начиная пользоваться Qazna, вы соглашаетесь с этой политикой.</p>

    <h2>Какие данные мы получаем</h2>
    <ul>
      <li>Имя, которое вы указали, или имя из профиля WhatsApp.</li>
      <li>Номер WhatsApp, если вы пишете Qaz в WhatsApp или сохранили номер в приложении.</li>
      <li>То, что вы сами пишете Qaz: траты, доходы, платежи, рассрочки, долги, цели, кешбэк ваших карт, участники семейного бюджета.</li>
      <li>Фото чеков и выписки банков, которые вы присылаете. Мы распознаём в них суммы и сразу удаляем файл. Сохраняются только найденные записи.</li>
      <li>Переписку с Qaz, чтобы отвечать по смыслу и показывать историю в приложении.</li>
      <li>Ваши настройки: язык, рассылки, внешность героя.</li>
      <li>Голосовые сообщения: переводим в текст и не храним запись. Сохраняется только понятая запись.</li>
      <li>Селфи, если вы попросили нарисовать по нему 3D-героя. Само фото мы не храним — сохраняется только готовый герой, его можно удалить в профиле.</li>
    </ul>
    <p>Мы не просим и не храним пароли, коды из SMS, номера и данные банковских карт. Qazna не подключается к вашему банку.</p>

    <h2>Зачем</h2>
    <p>Только чтобы работал сервис: считать бюджет, напоминать о платежах, присылать отчёты и рассылки, которые вы включили, начислять бонусы за приглашения друзей. Мы не продаём данные и не используем их для чужой рекламы.</p>

    <h2>Кому данные передаются</h2>
    <p>Только техническим сервисам, без которых Qazna не работает:</p>
    <ul>
      <li>Meta Platforms (WhatsApp Business) — доставка сообщений в WhatsApp.</li>
      <li>Railway — сервер и база данных, расположены в Нидерландах (Европейский союз).</li>
      <li>Vercel — передача страниц сайта.</li>
      <li>Счётчик посещений сайта: случайный номер браузера, страница, откуда пришли и тип устройства (iPhone, Android, компьютер). Без cookies, IP-адресов, имени и номера телефона.</li>
      <li>OpenAI — распознаёт голосовые и неразборчивые сообщения и рисует 3D-героя по селфи. Передаём только само сообщение или фото, без номера и имени.</li>
    </ul>
    <p>Другим лицам данные передаются только по требованию закона.</p>

    <h2>Где хранится приложение у вас</h2>
    <p>Приложение сохраняет в браузере ваш ключ входа и копию записей, чтобы работать без интернета. Рекламных cookie и счётчиков слежения мы не используем.</p>

    <h2>Сколько хранятся данные</h2>
    <p>Пока у вас есть аккаунт. После удаления аккаунта записи стираются из базы.</p>

    <h2 id="delete">Как удалить свои данные</h2>
    <ul>
      <li>В приложении: «Я» → «Удалить мои данные» → «Удалить всё навсегда». Данные удаляются сразу.</li>
      <li>В WhatsApp: напишите Qaz «удалить мои данные» и подтвердите словами «удалить навсегда».</li>
      <li>Письмом на <a href="mailto:ataria.ecommerce@gmail.com">ataria.ecommerce@gmail.com</a> с номером WhatsApp или именем в Qazna.</li>
    </ul>
    <p>Если вы ведёте общий бюджет с семьёй, удаляются ваш аккаунт и переписка, а общие записи остаются у тех, кто продолжает им пользоваться.</p>

    <h2>Ваши права</h2>
    <p>Вы можете узнать, какие данные о вас хранятся, исправить их, отозвать согласие и потребовать удаления. Напишите на <a href="mailto:ataria.ecommerce@gmail.com">ataria.ecommerce@gmail.com</a>.</p>

    <h2>Изменения</h2>
    <p>Если политика изменится, новая редакция появится на этой странице с новой датой.</p>
  </div>
</section>
"""

PRIVACY_KK = """
<section class="page-hero dark">
  <div class="wrap">
    <h1>Құпиялылық саясаты</h1>
    <p>Qazna қандай деректер жинайды, не үшін, қайда сақтайды және оларды қалай өшіруге болады. 2026 жылғы 21 желтоқсандағы редакция.</p>
  </div>
</section>
<section class="sec">
  <div class="wrap legal-text">
    <h2>Деректерді кім өңдейді</h2>
    <p>Qazna сервисі (qazna-kz.vercel.app сайты, қосымша және Qaz WhatsApp-боты) «Ecomkz» жеке кәсіпкері Исенов Алишер Жанатовичке тиесілі, ЖСН 030711550713, Қазақстан Республикасы. Деректер бойынша сұрақтар: <a href="mailto:ataria.ecommerce@gmail.com">ataria.ecommerce@gmail.com</a>.</p>
    <p>Дербес деректерді Қазақстан Республикасының «Дербес деректер және оларды қорғау туралы» Заңына сәйкес өңдейміз. Qazna-ны пайдалана бастап, сіз осы саясатпен келісесіз.</p>

    <h2>Қандай деректерді аламыз</h2>
    <ul>
      <li>Сіз көрсеткен есім немесе WhatsApp профиліндегі есім.</li>
      <li>WhatsApp нөмірі — Qaz-ға WhatsApp арқылы жазсаңыз немесе нөмірді қосымшада сақтасаңыз.</li>
      <li>Qaz-ға өзіңіз жазатын мәліметтер: шығындар, табыс, төлемдер, бөліп төлеулер, қарыздар, мақсаттар, карталарыңыздың кешбэгі, отбасылық бюджет қатысушылары.</li>
      <li>Сіз жіберетін чек суреттері мен банк үзінділері. Олардан сомаларды танып, файлды бірден өшіреміз. Тек табылған жазбалар сақталады.</li>
      <li>Мағынасына қарай жауап беру және тарихты қосымшада көрсету үшін Qaz-бен хат алмасу.</li>
      <li>Баптауларыңыз: тіл, хабарламалар, кейіпкердің келбеті.</li>
      <li>Дауыстық хабарламалар: мәтінге айналдырамыз, жазбаның өзін сақтамаймыз. Тек түсінілген жазба сақталады.</li>
      <li>Селфи — егер ол бойынша 3D-кейіпкер салуды сұрасаңыз. Фотоның өзін сақтамаймыз, тек дайын кейіпкер сақталады, оны профильде өшіруге болады.</li>
    </ul>
    <p>Құпиясөздерді, SMS кодтарын, банк карталарының нөмірлері мен деректерін сұрамаймыз және сақтамаймыз. Qazna банкіңізге қосылмайды.</p>

    <h2>Не үшін</h2>
    <p>Тек сервис жұмыс істеуі үшін: бюджетті есептеу, төлемдер туралы еске салу, есептер мен сіз қосқан хабарламаларды жіберу, достарды шақырғаны үшін бонус беру. Деректерді сатпаймыз және бөтен жарнамаға пайдаланбаймыз.</p>

    <h2>Деректер кімге беріледі</h2>
    <p>Тек Qazna жұмысына қажет техникалық сервистерге:</p>
    <ul>
      <li>Meta Platforms (WhatsApp Business) — WhatsApp хабарламаларын жеткізу.</li>
      <li>Railway — сервер және дерекқор, Нидерландта (Еуропалық одақ) орналасқан.</li>
      <li>Vercel — сайт беттерін жеткізу.</li>
      <li>Сайтқа кіру санағышы: браузердің кездейсоқ нөмірі, бет, қайдан келгені және құрылғы түрі (iPhone, Android, компьютер). Cookies, IP-мекенжай, есім мен телефон нөмірінсіз.</li>
      <li>OpenAI — дауыстық және түсініксіз хабарламаларды таниды, селфи бойынша 3D-кейіпкер салады. Тек хабарламаның немесе фотоның өзін береміз, нөмір мен есімсіз.</li>
    </ul>
    <p>Басқа тұлғаларға деректер тек заң талабы бойынша беріледі.</p>

    <h2>Құрылғыңызда не сақталады</h2>
    <p>Қосымша интернетсіз жұмыс істеу үшін браузерде кіру кілтіңізді және жазбалардың көшірмесін сақтайды. Жарнамалық cookie және бақылау санауыштарын қолданбаймыз.</p>

    <h2>Деректер қанша сақталады</h2>
    <p>Аккаунтыңыз бар болғанша. Аккаунт өшірілгеннен кейін жазбалар дерекқордан жойылады.</p>

    <h2 id="delete">Деректерімді қалай өшіремін</h2>
    <ul>
      <li>Қосымшада: «Я» → «Удалить мои данные» → «Удалить всё навсегда». Деректер бірден өшіріледі.</li>
      <li>WhatsApp-та: Qaz-ға «деректерімді өшіру» деп жазып, «біржола өшіру» деп растаңыз.</li>
      <li>WhatsApp нөміріңізді немесе Qazna-дағы есіміңізді көрсетіп, <a href="mailto:ataria.ecommerce@gmail.com">ataria.ecommerce@gmail.com</a> поштасына хат жазыңыз.</li>
    </ul>
    <p>Отбасымен ортақ бюджет жүргізсеңіз, аккаунтыңыз бен хат алмасуыңыз өшіріледі, ал ортақ жазбалар оны әрі қарай пайдаланатындарда қалады.</p>

    <h2>Құқықтарыңыз</h2>
    <p>Сіз туралы қандай деректер сақталғанын білуге, оларды түзетуге, келісімді кері қайтарып алуға және өшіруді талап етуге құқығыңыз бар. <a href="mailto:ataria.ecommerce@gmail.com">ataria.ecommerce@gmail.com</a> поштасына жазыңыз.</p>

    <h2>Өзгерістер</h2>
    <p>Саясат өзгерсе, жаңа редакция осы бетте жаңа күнімен шығады.</p>
  </div>
</section>
"""

PAGES = {
    "index.html": {
        "ru": ("Qazna — деньги под присмотром", "Qazna — помощник по личным деньгам в WhatsApp и приложении. Пишите траты по-русски или по-казахски, а гусь Qaz считает бюджет, напоминает о рассрочках и ведёт копилки.", INDEX),
        "kk": ("Qazna — ақшаңыз бақылауда", "Qazna — WhatsApp пен қосымшадағы жеке қаржы көмекшісі. Шығындарды қазақша немесе орысша жазыңыз — Qaz бюджетті есептейді, бөліп төлеулер туралы еске салады және жинақтарды жүргізеді.", INDEX_KK)},
    "features.html": {
        "ru": ("Возможности — Qazna", "Что умеет Qaz: сколько можно тратить сегодня, рассрочки и напоминания, копилки, недельные отчёты, русский и казахский.", FEATURES),
        "kk": ("Мүмкіндіктер — Qazna", "Qaz не істей алады: бүгін қанша жұмсауға болады, бөліп төлеулер мен еске салулар, жинақтар, апталық есептер, қазақ және орыс тілдері.", FEATURES_KK)},
    "pricing.html": {
        "ru": ("Тарифы — Qazna", "Тарифы Qazna: бесплатный Старт и Qazna Plus.", PRICING),
        "kk": ("Тарифтер — Qazna", "Qazna тарифтері: тегін Бастау және Qazna Plus.", PRICING_KK)},
    "safety.html": {
        "ru": ("Безопасность и вопросы — Qazna", "Qaz не подключается к банку и не просит пароли. Ответы на частые вопросы.", SAFETY),
        "kk": ("Қауіпсіздік және сұрақтар — Qazna", "Qaz банкке қосылмайды және құпиясөз сұрамайды. Жиі қойылатын сұрақтарға жауаптар.", SAFETY_KK)},
    "privacy.html": {
        "ru": ("Политика конфиденциальности — Qazna", "Какие данные собирает Qazna, зачем, где хранит и как их удалить.", PRIVACY),
        "kk": ("Құпиялылық саясаты — Qazna", "Qazna қандай деректер жинайды, не үшін, қайда сақтайды және оларды қалай өшіруге болады.", PRIVACY_KK)},
}


def url(lang, name):
    base = UI[lang]["base"]
    return base if name == "index.html" else base + name


os.makedirs(os.path.join(HERE, "kk"), exist_ok=True)
for name, langs in PAGES.items():
    for lang, (title, desc, body) in langs.items():
        alt = "kk" if lang == "ru" else "ru"
        vals = dict(UI[lang], html_lang=lang, title=title, desc=desc, ru_url=url("ru", name), kk_url=url("kk", name), alt_url=url(alt, name))
        html = HEAD + body + FOOT
        for k, v in vals.items():
            html = html.replace("{" + k + "}", v)
        html = html.replace("{bank}", ICON["bank"]).replace("{lang}", ICON["lang"]).replace("{chat}", ICON["chat"])
        out = os.path.join(HERE, name) if lang == "ru" else os.path.join(HERE, "kk", name)
        with open(out, "w", encoding="utf-8") as f:
            f.write(html)
        print("ok", lang, name)
