# Цельный ролик комбайна SM23 — v2 (Google Flow)

Решение владельца 14.12.2026 по клипу v1: в целом понравился. Нужно: подача дорогая, как у Борк;
человек и живые детали, как у KitchenAid; профессиональная работа с кадрами; **каждая деталь комбайна видна и точна.**

Итог: вертикальный ролик 9:16, ~35–40 с, из 8 клипов по 8 с (в монтаже каждый обрезается до 3–6 с).
Монтаж в Scenebuilder Flow, общая музыка и звук — одним треком на весь ролик.

## Ошибки клипа v1 (исправить)

Сравнение с реальными фото `refs/08_speed_guide_display.jpg`, `refs/24_display_on_0030.jpg`, `refs/25_panel_display_on.jpg`:
| Деталь | В клипе v1 | Как на самом деле |
|---|---|---|
| Подсказки скоростей (3 овала справа на голове) | каракули вместо цифр, значки размыты | тонкая белая линия-рамка; внутри слева значок насадки, по центру текст, справа значок блюда: **крюк · `1-2` · хлеб и батон**; **венчик · `1-max.` · миска крема с яйцом**; **лопатка · `1-max.` · миска салата** |
| Дисплей | `181` | синие сегментные цифры **`00:30`** с двоеточием на чёрном стекле, серебристая рамка |
| Кнопки под дисплеем | неразборчивые значки | три круглые сенсорные кнопки с тонким белым контуром: **`TIME`**, **`+`**, **`−`** |

Почему так вышло: видео-модели плохо рисуют мелкий текст с нуля. Поэтому:
1. **Крупные планы панели и ручки делаются из реального фото** — режим **Frames to Video**, первый кадр = реальное фото,
   движение минимальное (наезд, проход света). Тогда цифры и значки берутся с фото, а не выдумываются.
2. В остальных кадрах панель или не в фокусе, или мелко; камера не задерживается на ней.
3. В промпте каждого клипа — точный текст деталей (блок ниже).
4. Если в готовом клипе текст всё равно искажён — клип не берём, переделываем с меньшим движением камеры.

## Блок описания комбайна (в начало КАЖДОГО промпта, дословно)

```
The mixer is the EXACT machine in the reference images, reproduced 1:1, never redesigned: ATARIA stand mixer in matte dark titanium grey (not black, not glossy) with a faint metallic sheen; elongated capsule-shaped head with rounded corners; vertical column on the right; wide base with rounded corners. The word ATARIA in widely spaced light-grey capitals on the left of the head. On the right of the head three thin white outlined ovals one above another, printed on the body, not buttons: oval 1 = dough-hook icon, text "1-2", bread-loaf icon; oval 2 = whisk icon, text "1-max.", bowl-of-cream-with-egg icon; oval 3 = flat-beater icon, text "1-max.", salad-bowl icon. Below them on the column a small square display in a silver frame: black glass with bright blue seven-segment digits reading exactly "00:30", and under the digits three round touch keys with thin white outlines labelled "TIME", "+", "−". Below the display a chrome tilt lever with a small lock icon. Below that a chrome speed knob: brushed radial centre, knurled chrome ring, numbers 0–6 around it and a soft blue glowing ring. Mirror-polished stainless-steel 7 L bowl with two handles and a clear splash guard with a loading chute. No other text or markings anywhere. Hands have five natural fingers. Photorealistic, true-to-life materials, no CGI look, no on-screen captions.
```

## Стиль (добавлять после блока описания)

```
Premium appliance commercial cinematography: dark graphite studio or a calm warm real kitchen, sculpted soft key light, thin warm rim light, deep soft shadows, controlled reflections on chrome and steel. Shot on a cinema camera with prime lenses, slow deliberate motion-control camera moves, macro details with shallow depth of field, slow motion for flour and dough. Real food, natural textures (flour, dough, cream, linen, stone, dark wood). Warm, expensive, honest.
```

## Героиня — новая (решение владельца 14.12.2026)

Старую «Айгерим» (свитер, фартук) НЕ использовать: ни фото, ни описание. Нужна женщина того же возраста,
опрятная, красиво и дорого одетая. **Главное — максимальный реализм.** Если реализма добиться не удаётся —
человека в кадре нет, только руки (руки модели получаются надёжно).

**Шаг 0 — сначала героиня отдельно, до роликов.** В Flow (раздел «Персонажи» или генерация изображения)
сделать 2–3 портрета по тексту ниже и выбрать лучший по проверке. Только выбранный портрет идёт ингредиентом в клипы 4 и 6.
На портрете НЕ должно быть комбайна (иначе модель перенесёт его форму в ролики).

Промпт портрета:
```
Photorealistic editorial portrait photograph, indistinguishable from a real photo. A beautiful, well-groomed Kazakh woman about 32 years old, natural elegance: oval face, high cheekbones, warm brown almond eyes, natural brows, light natural make-up, healthy real skin with visible pores and subtle natural asymmetry, no beauty filter, no plastic skin. Dark brown hair in a sleek low chignon, neat, a few soft strands at the temples. Outfit: an ivory silk blouse with a soft collar, sleeves neatly rolled to the forearm, tucked into high-waisted tailored taupe trousers; small gold hoop earrings, a slim gold watch, neat short nude manicure. Calm, confident, a soft genuine smile. Standing in a bright modern kitchen with warm stone and light oak, soft window light from the left, 85mm lens, shallow depth of field, shot on a full-frame camera. No appliances in frame, no text.
```
Проверка портрета: выглядит как настоящее фото (кожа, волосы, руки, глаза — без «пластика»), опрятная дорогая одежда,
возраст ~30–35, пять пальцев. Если хоть что-то выдаёт ИИ — не утверждать, переделать или перейти на кадры только с руками.

Текст героини в промпты клипов (после одобрения портрета; портрет — ингредиент):
```
The woman is the same person as in the woman reference image: well-groomed Kazakh woman about 32, sleek low chignon, light natural make-up, ivory silk blouse with sleeves neatly rolled, small gold hoop earrings, slim gold watch, neat nude manicure. Photorealistic real skin and hands, natural movement, elegant and calm.
```
Где человек в кадре: клип 3 (рука), клип 4 (героиня по пояс, лицо в мягком фокусе), клип 6 (рука на рычаге), клип 7 (руки).
Запасной вариант без героини: клип 4 — только руки высыпают муку; клип 6 — только рука. Остальное без изменений.

## Новый порядок работы v2.1 (14.12.2026) — ГЛАВНОЕ, важнее колонки «Ингредиенты» ниже

**Почему 3 фото давали неправильный комбайн.** В режиме Ingredients модель не копирует фото, а «вдохновляется»
ими: из 3 случайных ракурсов она додумывает остальное — отсюда чужие надписи, не те кнопки, не та форма.
К тому же на реальных фото фон с подушками и коробками, и модель путает, что из этого товар.
Видео-модель вообще не умеет точно держать мелкий текст, если не видит его в первом кадре.

**Решение — два шага на каждый кадр:**

**Шаг А. Ключевой кадр (картинка, не видео).** В Flow → создание изображения. Основа — ОДНО настоящее фото
из таблицы ниже (не генерация). Вторым и третьим ингредиентом — карты товара:
`brand/flow/refs/sm23_sheet_1_body.jpg` (6 ракурсов корпуса) и `brand/flow/refs/sm23_sheet_2_details.jpg`
(панель `00:30`, ручка 0–6, логотип, поднятая голова). Для насадок — `sm23_sheet_3_attachments.jpg`.
Промпт картинки: блок описания комбайна + стиль + задача кадра + обязательно:

> Use the first image as the exact product: keep the stand mixer identical in shape, proportions, colour,
> every button, label, icon and text. Change ONLY the background, surface and lighting. The other images are
> reference sheets of the same mixer from other angles — use them only to keep details correct.
> The reference photos are casual phone shots with a cluttered background (pillows, boxes, bottles, bags) —
> ignore everything except the mixer. No extra text, no other logos.

Сделать 2–4 варианта, выбрать один, проверить по чек-листу (сравнить с картами рядом). Не прошёл — ещё раз.
Сохранить: `brand/flow/out/sm23/v2/key<N>.png`.

**Шаг Б. Видео.** Flow → **Frames to Video**, первый кадр = одобренный `key<N>.png`. Промпт: что движется
(свет, камера, рука, мука) + «the mixer itself does not change, all text and buttons stay exactly the same».
Движение камеры — маленькое (медленный наезд/сдвиг), без облёта вокруг комбайна: при облёте модель
дорисовывает невидимые стороны и ошибается.

Режим Ingredients — только запасной вариант, и тогда всегда: `sheet_1_body` + `sheet_2_details` + 1 фото кадра.

| № | Основа ключевого кадра (настоящее фото) | Доп. ингредиенты | Во что превратить |
|---|---|---|---|
| 1 | `01_front` | sheet_1, sheet_2 | тёмная студия, тёмный камень, контурный свет |
| 2 | `25_panel_display_on` (крупнее, чем 24) | sheet_2 | без изменений, только свет/фон — можно сразу Frames to Video из самого фото |
| 3 | `07_speed_knob` | sheet_2 | без изменений — сразу Frames to Video из самого фото |
| 4 | `01_front` | sheet_1, портрет героини | светлая кухня, героиня рядом с миской муки |
| 5 | `21_head_tilted_whisk_close` | sheet_3 (крюк), sheet_1 | вид сверху в чашу, крюк, мука |
| 6 | `03_head_tilted_whisk` | sheet_2, портрет героини | светлая кухня, рука героини у рычага |
| 7а | `10_blender_jar` | sheet_1, sheet_3 | тёплая кухня, смузи в колбе |
| 7б | `11_meat_grinder` | sheet_1, sheet_3 | тёплая кухня, фарш в керамической миске |
| 8 | `01_front` | sheet_1, `09_logo` | тёмная студия, камень, хлеб, лён |

Карты товара собираются без ИИ скриптом `python3 brand/flow/_make_sheets.py` (только раскладка реальных фото).

## Раскадровка

| № | Режим Flow | Ингредиенты / первый кадр | Кадр | В ролике |
|---|---|---|---|---|
| 1 | Ingredients | `01_front`, `04_side`, `07_speed_knob` | **Открытие.** Тёмная студия, комбайн на тёмной каменной подставке почти в темноте. Тонкий тёплый контурный свет медленно проходит по силуэту головы и колонны, затем мягко поднимается основной свет. Медленный наезд. | 0–5 с |
| 2 | **Frames** | первый кадр: `24_display_on_0030.jpg` | **Панель.** Статичная камера, очень медленный наезд; полоса мягкого света проходит сверху вниз по подсказкам и дисплею; цифры `00:30` светятся синим. Ничего не меняется в цифрах и надписях. | 5–9 с |
| 3 | **Frames** | первый кадр: `07_speed_knob.jpg` | **Ручка.** Рука с пятью пальцами входит в кадр и плавно поворачивает ручку с 0 на 3; синее кольцо разгорается. Камера неподвижна. Тихий щелчок. | 9–13 с |
| 4 | Ingredients | `01_front`, `15_dough_hook`, одобренный портрет героини | **Человек.** Светлая настоящая кухня, свет из окна слева. Героиня высыпает муку из стеклянной миски в чашу; облако муки в рапиде висит в луче света. Камера на уровне чаши, медленно сдвигается вбок. Лицо в мягком фокусе, руки и мука резкие. | 13–18 с |
| 5 | Ingredients | `01_front`, `15_dough_hook`, `21_head_tilted_whisk_close` | **Тесто, макро.** Вид сверху в чашу: S-образный крюк вращается и собирает гладкий шар теста, мука оседает. Рапид, малая глубина резкости. | 18–23 с |
| 6 | Ingredients | `03_head_tilted_whisk`, `21_head_tilted_whisk_close`, одобренный портрет героини | **Подъём головы.** Рука героини (видны манжета шёлковой блузы и тонкие золотые часы) нажимает хромированный рычаг, голова комбайна плавно поднимается; на венчике — пик взбитых сливок. Крупный план руки и венчика, лицо вне фокуса. | 23–28 с |
| 7 | Ingredients | `10_blender_jar`, `11_meat_grinder`, `01_front` | **Возможности.** Быстрый, но плавный проход: стеклянная колба блендера на верхнем порту с ягодным смузи → мясорубка на боковом порту, свежий фарш в керамической миске. Тёплая кухня. | 28–32 с |
| 8 | Ingredients | `01_front`, `02_front_angle`, `09_logo` | **Финал-герой.** Тёмная студия, комбайн целиком спереди на каменной подставке, рядом свежий хлеб и льняное полотенце, немного муки на камне. Очень медленный наезд, последние 2 с — статика, сверху пустое место под логотип ATARIA (накладывается в монтаже настоящим логотипом). | 32–38 с |

Монтаж: ритм спокойный, склейки по движению (рука → рука, мука → мука). Звук: один музыкальный трек без слов
(тёплый минимализм: фортепиано / мягкий бит), поверх — реальные звуки: щелчок ручки, гул мотора, мука, тесто.
Подпись и логотип — только в монтаже, не генерировать в кадре.

## Порядок (решение владельца 14.12.2026: цену НЕ спрашивать, делать всё сразу)

Работать без остановок и без вопросов о цене. Владелец смотрит готовый результат.
1. Шаг 0: 2–3 портрета героини. Самому выбрать самый реалистичный по проверке портрета. Если ни один не проходит —
   сделать ещё 2; если снова нет — перейти на запасной вариант «только руки» и не тратить больше кредитов на героиню.
2. Для каждого клипа: сначала ключевой кадр (Шаг А), потом видео (Шаг Б). Клипы 2 и 3 (из реальных фото), затем 1, 4, 5, 6, 7а, 7б, 8.
3. Каждый клип проверить по чек-листу. Брак переделать один раз с меньшим движением камеры / уточнённым промптом;
   если снова брак — взять лучший вариант и отметить проблему в журнале.
4. Склеить ролик в Scenebuilder, скачать: клипы — `brand/flow/out/sm23/v2/clip<N>.mp4`,
   итог — `brand/flow/out/sm23/v2/ATARIA_SM23_v2.mp4`, портрет — `brand/flow/out/sm23/v2/heroine.png`.
5. В конце показать владельцу ролик, выбранный портрет и короткий отчёт: что получилось, что переделывалось,
   сколько кредитов Flow ушло всего. Если кредиты Flow закончились — остановиться и сказать, на каком клипе.

## Чек-лист каждого клипа
- [ ] корпус матовый тёмно-серый, не чёрный и не глянцевый
- [ ] `ATARIA` слева на голове без искажений; других надписей нет
- [ ] три овала: `1-2`, `1-max.`, `1-max.` и верные значки (если видны)
- [ ] дисплей `00:30` синим, кнопки `TIME` `+` `−` (если видны)
- [ ] рычаг с замком, ручка 0–6 с синим кольцом, порядок сверху вниз верный
- [ ] насадка в своём порту; крюк S-образный; чаша зеркальная
- [ ] руки с пятью пальцами; героиня похожа на одобренный портрет, одежда та же, выглядит как настоящий человек
- [ ] нет текста и чужих логотипов в кадре
