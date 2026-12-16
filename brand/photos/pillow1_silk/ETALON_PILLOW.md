> ⚠️ ГЛАВНЫЙ ЭТАЛОН С 16.12.2026 — `brand/ETALON/README.md` (кадр + media_id 2a1de732-9286-4a36-b379-2723ec628342). Бирки — только `_src/tagprint.py` (бирку ИИ не трогать, менять только надпись: крылья сверху, ATARIA снизу, посередине). Разделы ниже про relabel/fix_labels устарели.

# ЭТАЛОН ПОДУШКИ — ОДОБРЕН ВЛАДЕЛЬЦЕМ 07.12.2026 («Другое дело!»)
Кадр-эталон 4K: `gen/silk_39_pillow_etalon_4k_labels.png` (job da1dee94-852d-4166-8833-6f34a362f644, 3712×4608, новый аккаунт Higgsfield 08.12.2026).
Первый одобренный вариант 2K: `gen/silk_38_pillow_etalon_labels.png` (job aad1efb8-…).
ВСЕГДА брать за основу. Перепроверять перед КАЖДОЙ генерацией.

## Правила владельца (сказано «первый и последний раз»)
1. Перед новой генерацией НЕ использовать старую (сгенерированную) фотографию — ни как образец, ни как основу. Сам эталон-кадр тоже не прикладывать.
2. Каждый раз — новая генерация с нуля.
3. Не забывать логотип: после генерации накладывать настоящий логотип на бирку (`_src/fix_labels.py`, по одной `--box`/`--keep` за вызов).
4. Всегда перепроверять: подушка = эталон, все размеры учтены (40×61, валики 13 верхний / 11 нижний), совпадает с реальными фото и кадрами видео владельца.

## Как получен эталон (повторять так же)
- Модель nano_banana_pro, 4:5. Для 4K: resolution "4k" (4 кредита).
- Образцы — ТОЛЬКО реальные: `real_detail/video_frame_9s.jpg` (media bfa00870-3333-488f-8643-3341a53a354a),
  `real_detail/02_top_button_pocket.jpg` (d8f2281e-9e6d-4f86-bae2-a3feac4ea26a), `real_detail/01_three_quarter_wing.jpg` (364a21ab-3aa6-45ae-99ba-18718ddb2cb2).
  Новый аккаунт (08.12.2026): video_frame_9s fe6249be-2bdf-41f6-8bdd-2af8125a418e, 02 5e10667c-a243-41e1-b9b6-b2377283ca9c, 01 0cc31eea-ef26-4899-8e4f-1d74a860d8a9.
  (Старые id — из прежнего аккаунта; при недоступности — загрузить файлы заново, повернув по EXIF.)
- Логотип на 4K: `fix_labels.py ... --keep x,y --r 220 --grow 1.06` (иначе окно поиска режет бирку и логотип ложится квадратом).
- Промпт эталона:
```
Studio product photograph of ONE pillow, ultra sharp, photorealistic, no people, no text, no logos except the small label. The pillow lies flat on a smooth light blush-pink seamless surface (#ecd6d8), soft diffused light, camera at a 3/4 angle from above exactly like image 1, the whole pillow in frame with margin around it.

The pillow is an exact copy of the real product in images 1, 2 and 3. Reproduce precisely: the same silhouette, the same smooth sculpted top, the same smooth wavy side walls, the same seams. Change ONLY the colour to light dusty-pink satin #dfb3b9 (instead of the beige in the photos).
Details to copy:
- A single solid moulded memory-foam pillow, 61 x 40 cm, firm, everything one continuous smooth form. The side walls curve inward in a smooth S-shaped wave from the top edge down to the bottom edge, as in images 1 and 3, smooth surface all the way, nothing open.
- Outline from above: rounded wing at each of the four corners, concave curves between them; far long edge roller higher (13 cm), near long edge roller lower (11 cm).
- Top surface: FOUR round soft dimples, one near each corner wing, clearly visible exactly as in image 1, making the near long edge softly scalloped; a wide shallow centre; a tiny white plastic button sunk in the exact centre with the satin dipping softly into it, no pulled radiating lines.
- Glossy satin fitted tight and smooth, plain thin seams following the contours, no piping.
- One small black woven label with a white logo sewn on the bottom part of the side wall at a corner of the near long side.
Clean premium e-commerce look, accurate product.
```
- Для сцен: этот же блок описания подушки вставлять дословно; запрещённые слова: two-tier, layer, pocket, undercut, slot, gap, stacked.

## Чек-лист после генерации — см. `brand/pillow-1-silk.md`, раздел «ОБЯЗАТЕЛЬНАЯ ПРОВЕРКА».

## Сцены с героиней (08.12.2026)
- Образцы: 3 реальных фото подушки + ТОЛЬКО `characters/silk_heroine/face_only.jpg` (новый аккаунт media f1d55d61-5474-4131-ad7b-798a14d94677).
  НЕ давать character_card / full_body — на них старые подушки.
- Блок описания подушки — дословно из промпта эталона. Удачный пример: silk_41 (job e4e30a0b-…).

## Бирка — как накладывать (замечание владельца 08.12.2026)
- Бирка ВЕРТИКАЛЬНАЯ (выше, чем шире), маленькая, на боковой стенке основания у угла длинной стороны — как на реальных фото.
- Естественно, «не светится»: тёмно-синяя ткань (не чисто чёрная), логотип светло-серый (не белый), свет и резкость как у места.
- Инструмент: `_src/relabel.py in out cx,cy,w,h,blur[,dx,dy]` — убирает бирку ИИ (перенос ткани со сдвигом dx,dy вдоль края или inpaint) и рисует вертикальную бирку.
  Пример silk_45: задние `462,2125,34,84,2.6` и `3450,2140,34,84,3.0`; передняя `2693,3880,32,74,1.2,-260,-32`.
- Старый `fix_labels.py` (горизонтальная яркая бирка) для сцен больше не использовать.
