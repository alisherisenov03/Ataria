# Исследование 2. Оплата, WhatsApp, право, Instagram, стоимость ИИ (декабрь 2026)

Обозначения: **[факт]** — есть источник; **[не проверено]** — источники расходятся/реклама; **[оценка]** — расчёт.

## 1. Приём оплаты
| Способ | Автосписание | Комиссия | Комментарий |
|---|---|---|---|
| Kaspi Pay (QR / счёт / ссылка) | **Официального автосписания не найдено** | подключение бесплатно; абонплата 0 ₸ в 1-й месяц, далее 1 950 ₸/мес; Kaspi QR/Gold 0,95%, др. карты 1,35% [факт; в старом PDF 2,3% — уточнить] | на старте: ежемесячный счёт/ссылка + напоминание. Сторонний Smart Pay обещает регулярные счета [не проверено] |
| CloudPayments KZ | подписки/рекуррент есть в функционале | тариф РК не найден | анкета на sales@cloudpayments.kz |
| Halyk ePay | сохранение карты (cardverification) | «от 0,9%» / 1% | |
| Freedom Pay | не найдено | POS 0,8% / 1,6–1,8% | |
| ioka, Robokassa KZ | не найдено | — | запросить у менеджеров |
| Telegram Stars | есть | вывод через Fragment, задержка 21 день | неудобно для РК |

**Решение:** старт — Kaspi-счёт раз в месяц (ручная оплата + напоминание за 2–3 дня). Этап 2 — рекуррент по карте (CloudPayments / Halyk ePay), тарифы получить письменно.

## 2. WhatsApp и Telegram
- **Политика Meta [факт]:** в условиях WhatsApp Business Solution раздел «AI Providers» запрещает использовать API, когда **ИИ-ассистент общего назначения — основной продукт** (для всех с 15.01.2026). Разрешены боты конкретного бизнеса, где ИИ вспомогателен к услуге. Про узкие репетиторские боты прямо не сказано [не проверено] → бот должен отвечать **только по ПДД РК** и отказывать в посторонних темах.
- **Цены (с 01.10.2026) [факт, Meta]:** оплата за доставленное сообщение; Казахстан — отдельный рынок (+7). 1 000 бесплатных service-сообщений на номер в месяц; utility внутри 24-часового окна платные; с рекламы Click-to-WhatsApp ответы бесплатны 7 дней. ≈ 8 ₸ за сообщение сверх лимита (bizmedia.kz) [сверить с прайсом].
- **Экономика [оценка]:** активный ученик = 300–600 ответов бота в месяц → 2 400–4 800 ₸ только на WhatsApp. **Подписка 1000 ₸ этого не выдержит.**
- Неофициальные шлюзы (Green-API и т. п.) — риск блокировки номера. BSP (Wazzup) ≈ 6 000 ₽/мес за канал [не проверено].
- **Решение:** обучение — в **веб-тренажёре + Telegram-боте** (сообщения бесплатны). WhatsApp на номере владельца — продажи, оплата, короткие напоминания, поддержка (вручную через WhatsApp Business App — бесплатно).

## 3. Юридическое
- ИП — уведомительно, бесплатно, через eGov / банк; нужна ЭЦП. С 01.01.2026 есть режим самозанятого. [факт]
- Упрощёнка по новому НК 2026: форма 910.00, полугодие, базовая ставка 4% (маслихат ±50% → 2–6%). Лимит 600 000 МРП [годовой/полугодовой — не проверено].
- Лицензия: доп. образование лицензированию не подлежит (ответ МОН 2020) [не проверено на 2026]. **МВД: права — только после лицензированной автошколы**; предупреждает о рекламе «ускоренных онлайн-курсов». → Позиционирование: **«тренажёр к теоретическому экзамену, дополнение к автошколе»**. Никаких «гарантий прав» и «вместо автошколы».
- Персональные данные (Закон № 94-V): **основная база с ПДн — на серверах в РК**, согласие на обработку обязательно. В зарубежный ИИ-API — только текст вопросов без идентификаторов.
- Автопродление: отдельной нормы РК не найдено; юристы — законно при надлежащем информировании [не проверено]. → Оферта + явная галочка + уведомление до списания + отмена в 1 клик.
- Реклама: достоверность, цены в тенге, казахская версия (закон «О языках»), закон «Об онлайн-платформах и онлайн-рекламе» (с 10.09.2023). Без «100% сдашь».

## 4. Instagram / Reels
- Аудитория Instagram в РК ≈ 14,4 млн (NapoleonCat, ноябрь 2026) [факт по рекламным данным Meta].
- 9:16, 1080×1920; не ставить важное в верхние ~250 px и нижние ~350 px и в правый нижний угол [источники расходятся — проверить на телефоне].
- Лучше всего 7–30 с; хук в первые 1,5–3 с; со звуком; речь + музыка; текст на экране.
- Структура «хук → проблема → решение → доказательство → призыв», склейки каждые 1–3 с — отраслевая практика [первоисточника Meta нет].
- Частота: 3–5 постов в неделю — оптимум, 6–9 дают больший рост (Buffer, корреляция).
- CPM в РК — «от 400 ₸» (объявление таргетолога) [оценка]; таргетолог 25–100 тыс. ₸/мес.

## 5. Стоимость ИИ (за 1 млн токенов вход/выход, по прайсам на дату исследования)
- Gemini 2.5 Flash-Lite: 0,10 $ / 0,40 $; Gemini 2.5 Flash: 0,30 $ / 2,50 $.
- Claude Haiku 5.5: 0,10 $ / 0,50 $ (до 100 тыс. токенов в запросе); Haiku 4.5: 1 $ / 5 $.
- **[оценка]** 600 сообщений/мес × (1 500 вход + 300 выход): Flash-Lite ≈ 0,16 $, Haiku 5.5 ≈ 0,18 $ на ученика в месяц ≈ 70–80 ₸ (курс ≈ 446,56 ₸/$). **ИИ — не главная статья расходов.**

## Источники
Kaspi: https://guide.kaspi.kz/partner/ru/kaspi_pay/conditions/q1445 · https://guide.kaspi.kz/cdn/content/pay/documents/tarifniy-plan-Kaspi-Pay.pdf
CloudPayments: https://kapital.kz/finance/87635/cloudpayments-zapustil-v-kazakhstane-servis-arendy-oblachnykh-kass.html
Halyk ePay: https://halykbank.kz/en/business/payment/epay · https://epayment.kz/en-US/docs/cardverificationpaymentForm
Freedom: https://bankffin.kz/docs/new-freepay-tariffs_ru.pdf
Telegram: https://core.telegram.org/bots/payments-stars
WhatsApp AI-политика: https://techcrunch.com/2025/10/18/whatssapp-changes-its-terms-to-bar-general-purpose-chatbots-from-its-platform/ · https://respond.io/blog/whatsapp-general-purpose-chatbots-ban
WhatsApp цены: https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing · https://bizmedia.kz/2026-09-23-whatsapp-vvodit-platu-za-biznes-soobshheniya-v-kazahstane/
Шлюзы: https://green-api.com/blog/reduce-the-risk-of-WA-blocking/
ИП/налоги: https://egov.kz/cms/ru/articles/ip-registration · https://finance.kz/articles/uproshchennaya-deklaratsiya-2026-kak-pereyti
Лицензия/МВД: https://cdb.kz/sistema/pravovaya-baza/trebuetsya-li-litsenziya-na-deyatelnost-v-oblasti-dopolnitelnogo-obrazovaniya/ · https://bizmedia.kz/2026-02-02-poluchit-prava-voditelya-mozhno-tolko-posle-obucheniya-i-praktiki-v-avtoshkolah-s-liczenziyami/
ПДн: https://uppersetup.com/ru/blog/personal-data-and-localisation-in-kazakhstan-in-2026-law-no · https://astanahub.com/ru/blog/server-v-kazakhstane-gde-khraniatsia-rezervnye-kopii-i-zhurnaly
Автосписания: https://digitalbusiness.kz/2026-02-20/yurist-dal-pravovuyu-otsenku-avtomaticheskim-spisaniyam-s-bankovskih-kart-kazahstantsev/
Реклама: https://alataucitybank.kz/business/osim/articles/zakon-o-reklame-chto-nuzhno-znat-predprinimatelyam-kazakhstana
Instagram: https://stats.napoleoncat.com/instagram-users-in-kazakhstan/ · https://buffer.com/resources/how-often-to-post-on-instagram/ · https://www.socialmediatoday.com/news/meta-shares-reels-ad-tips/729122/
ИИ-цены: https://aistudio.google.com/docs/pricing · https://anthropic.com/claude/haiku
