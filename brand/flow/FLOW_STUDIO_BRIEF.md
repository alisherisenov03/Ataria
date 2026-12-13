# ATARIA × Google Flow — студийные фото и видео

Задание для Claude Code, который управляет Google Flow в Chrome владельца.
Цель: новые фото и видео товаров ATARIA, как с дорогой студийной съёмки бытовой техники:
тёмный графитовый фон, скульптурный свет, глубокие мягкие тени, минимум предметов, премиальный каталог.
Всё должно быть реалистично, без «пластикового» ИИ-вида.

Источники правды (читать перед генерацией):
- комбайн: `brand/product/sm23/README.md` (ветка `claude/fervent-wright-rwdqps`), кратко ниже;
- «Бабочка» шёлковая (Премиум 40×60): `brand/photos/pillow1_silk/ETALON_PILLOW.md`;
- «Волна» (Классический 35×60): `brand/photos/pillow2_wave/ETALON_WAVE.md`;
- «Комфорт» 40×60: `brand/photos/pillow3_comfort_40x60/ETALON_COMFORT_40x60.md`;
- коробка: `brand/box/BOX.md`.

## Правила (от владельца, не нарушать)

1. **Референсы только реальные фото** из `brand/flow/refs/`. Старые генерации как образец не загружать никогда.
2. **Каждая картинка генерируется с нуля.** Блок описания товара вставлять в промпт дословно.
3. **До траты кредитов назвать цену** (сколько кредитов Flow уйдёт) и ждать «да» владельца.
4. Характеристики, отзывы и цифры не выдумывать. Текста и надписей на картинке нет, кроме логотипа на самом товаре.
5. После каждой генерации проверить по чек-листу товара. Неверную форму, цвет или надпись отбрасывать, а не «чинить» повторной генерацией поверх.
6. Без розового в сценах подушек «Волна» и «Комфорт». Розовый допустим только у шёлковой «Бабочки», если владелец попросит; по умолчанию сатин шампань/бежевый, как на коробке.
7. Видео делать из уже одобренного владельцем кадра этой серии (кадр как первый кадр видео), чтобы форма товара не «поплыла».

## Как загружать в Flow

- Перед генерацией в Flow добавить 2–3 реальных фото товара как ингредиенты или референсы (кнопка «+» в поле запроса).
- Папки: `refs/sm23/`, `refs/silk/`, `refs/wave/`, `refs/comfort/`, `refs/box/`.
- Фото: формат 4:5 для ленты, 1:1 для Kaspi, 9:16 для сторис и рилс. Видео: 9:16 и 16:9, 8 секунд.
- Сохранять результаты в `brand/flow/out/<товар>/`, имя файла `<товар>_<кадр>_v<N>.<ext>`.

## Общий студийный блок (добавлять в КАЖДЫЙ промпт)

```
High-end studio product photography for a premium home-appliance catalogue. Shot on a medium-format camera, 100mm lens, f/8, razor sharp, true-to-life materials and textures, photorealistic, no CGI look.
Seamless matte graphite backdrop (#1C1916 to #2A2622 gradient), the product on a low plinth of dark honed stone. Low-key sculpted lighting: one large soft key light from upper left, a thin warm rim light outlining the silhouette from behind, a subtle floor reflection, deep soft shadows. Calm, minimal, expensive; only the product and at most one or two natural props.
No text, no captions, no watermarks, no extra logos. Correct proportions, nothing added to or removed from the product.
```

Светлый вариант (для Kaspi или если владелец захочет светлее): заменить фон на
`seamless warm light-beige backdrop (#EEE8E0), light travertine plinth, soft daylight key from the left, gentle shadow`.

---

## 1. Комбайн ATARIA AT-SM23

Референсы: `refs/sm23/01_front.jpg` (главный), `02_front_angle.jpg`, `04_side.jpg`; для деталей добавить
`07_speed_knob.jpg`, `08_speed_guide_display.jpg`, `09_logo.jpg`; для насадок — `10_blender_jar.jpg`, `11_meat_grinder.jpg`,
`21_head_tilted_whisk_close.jpg`.

Блок описания товара (дословно):
```
The EXACT stand mixer from the reference photos, reproduced 1:1, do not redesign it: ATARIA AT-SM23 planetary stand mixer in matte dark titanium grey (#4A4846 to #5A5856) with a faint metallic sheen, not black, not glossy.
Shape: an elongated capsule-shaped head with rounded corners, a vertical column on the right, a wide base with rounded corners. Tilt-up head.
Front of head: the word ATARIA in widely spaced light-grey capital letters on the left; on the right three small printed white oval outlines one above another (hook 1-2, whisk 1-max., beater 1-max.) — printed guides, not buttons.
Column, top to bottom: a small timer display with blue digits in a silver frame with touch keys TIME + −; a chrome tilt lever with a lock icon; a chrome speed knob with a brushed centre, knurled ring and scale 0–6 with a soft blue glowing ring.
A mirror-polished stainless steel 7-litre bowl with handles and a clear splash guard with a loading chute.
No other text or markings on the body.
```

Кадры (фото):
| № | Кадр | Формат | Что дописать к промпту |
|---|---|---|---|
| SM-01 | Герой, строго спереди | 4:5 и 1:1 | `Front view, eye level with the bowl, the mixer centred on the plinth.` |
| SM-02 | Три четверти | 4:5 | `Three-quarter view from the front-left, slightly above eye level, long elegant shadow to the right.` |
| SM-03 | Макро ручки скоростей | 4:5 | `Macro close-up of the speed knob and its blue glowing ring, shallow depth of field, chrome reflections.` Реф: `07_speed_knob.jpg` |
| SM-04 | Голова поднята, венчик | 4:5 | `Head tilted up, wire whisk attached, a soft cloud of whipped cream in the bowl.` Реф: `21_head_tilted_whisk_close.jpg` |
| SM-05 | Тесто | 4:5 | `Head down, S-shaped dough hook kneading a smooth ball of dough in the bowl, a light dusting of flour on the plinth.` |
| SM-06 | Блендер | 4:5 | `Glass 1.5 L blender jar mounted on the top port, filled with a green smoothie.` Реф: `10_blender_jar.jpg` |
| SM-07 | Мясорубка | 4:5 | `Light-metal meat grinder mounted on the side port of the head, fresh mince coming out into a ceramic bowl.` Реф: `11_meat_grinder.jpg` |

Видео (из одобренного кадра, 8 с):
| № | Сцена | Промпт |
|---|---|---|
| SM-V1 | Облёт | `Slow smooth 90-degree camera orbit around the mixer, lighting fixed, the rim light glints along the edges. Product unchanged, no morphing.` |
| SM-V2 | Свет «проходит» | `Static camera. A soft beam of light slowly sweeps across the mixer from left to right, revealing the matte titanium texture and the chrome knob.` |
| SM-V3 | Ручка | `Macro. A hand with five fingers turns the speed knob from 0 to 6, the blue ring glows brighter.` |
| SM-V4 | Месит | `Dough hook kneading dough in the bowl in real time, slow dolly-in towards the bowl.` |

Чек-лист: цвет тёмно-серый матовый; `ATARIA` без искажений; три овальные подсказки справа, не кнопки; дисплей, рычаг, ручка на колонне в правильном порядке; насадка в своём порту; руки с пятью пальцами.

---

## 2. Подушка «Бабочка» шёлковая — Премиум 40×60

Референсы: `refs/silk/video_frame_9s.jpg`, `02_top_button_pocket.jpg`, `01_three_quarter_wing.jpg`.
Блок описания подушки — дословно из промпта эталона в `brand/photos/pillow1_silk/ETALON_PILLOW.md`
(раздел «Промпт эталона», от «The pillow is an exact copy…» до «…near long side.»), заменив цвет на
`champagne-beige satin (#E9DCC8)`, если владелец не попросит розовый.
Запрещённые слова: two-tier, layer, pocket, undercut, slot, gap, stacked.

Кадры: SL-01 герой три четверти на плинте (4:5, 1:1); SL-02 макро сатина и кнопки по центру; SL-03 на матовой чёрной коробке ATARIA (реф коробки `refs/box/box_real_photo.jpg`).
Видео: SL-V1 медленный облёт; SL-V2 `a hand presses gently into the centre, the memory foam slowly recovers its shape`.

## 3. Подушка «Волна» — Классический 35×60

Референсы: `refs/wave/01_top_three_quarter.jpg`, `03_side_wave.jpg`, `gd_frame_8s.jpg` (бирка).
Блок описания — дословно «Мастер-промпт» из `brand/photos/pillow2_wave/ETALON_WAVE.md`, НО высоты валиков
**11 см и 9 см** (в мастер-промпте устаревшие 13/11 — заменить).
Кадры: WV-01 герой три четверти; WV-02 строго с торца — видна волна и тёмно-синий кант; WV-03 макро трикотажа с точками и крыльями тон-в-тон.
Видео: WV-V1 медленный облёт; WV-V2 `side view of the wave profile, a hand presses the dip and the foam slowly rises back`.
Чек-лист — в `ETALON_WAVE.md`.

## 4. Подушка «Комфорт» 40×60 (серая «бабочка»)

Референсы: `refs/comfort/04_top_angle.jpg`, `06_side_view_dims.jpg`, `02_label_corner.jpg`; наволочка — `09_pillowcase_crop.jpg`.
Блок описания:
```
The EXACT orthopedic pillow from the reference photos, reproduced 1:1: a butterfly-shaped memory-foam pillow 40 x 60 cm with two rollers along the long sides. Cover: white quilted knit with a diamond pattern on the sides, a smooth grey insert on top with a small button in the centre. One small black fabric label with a white ATARIA logo on the corner seam. No other labels.
```
Синюю бирку чужого бренда с фото поставщика не переносить. Сатиновую наволочку мокко/тауп показывать отдельно (не писать «натуральный шёлк»).
Кадры: CF-01 герой три четверти; CF-02 подушка + сложенная наволочка мокко рядом. Видео: CF-V1 облёт.

## 5. Общий кадр линейки

LN-01: три подушки («Волна», «Комфорт», «Бабочка») на графитовом плинте ступенями, рядом матовая чёрная коробка ATARIA с серебряным тиснением. Делать только после того, как каждая подушка отдельно одобрена владельцем.

---

## Порядок работы

1. Начать с SM-01 (комбайн спереди): 1 генерация, показать владельцу.
2. После «да» — остальные фото комбайна, затем видео SM-V1 из одобренного кадра.
3. Затем подушки в порядке: «Бабочка» → «Волна» → «Комфорт» → общий кадр.
4. Каждый одобренный файл скачать в `brand/flow/out/…` и закоммитить.
