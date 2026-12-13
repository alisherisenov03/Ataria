# Пробный студийный ролик комбайна SM23 — для Google Flow (v1)

Стиль: профессиональная студия (как в рекламе премиальной техники) + реализм живой готовки (как у KitchenAid в Instagram).
Итог: ролик ~16–24 с из 2–3 клипов по 8 с, склеенных в Scenebuilder Flow. Формат 9:16 (если Flow даёт только 16:9 — делать 16:9).

## Как делать в Flow

1. Новый проект «ATARIA SM23 — студийный ролик v1».
2. Режим **Ingredients to Video** (видео по образцам). В ингредиенты — реальные фото из `brand/product/sm23/refs/`:
   Flow принимает максимум 3 фото на клип, поэтому фото подбираются под клип и не повторяют друг друга
   (`01` и `02` почти одинаковые — вместе не брать):
   - клип 1 (студия, весь комбайн): `01_front.jpg`, `04_side.jpg`, `07_speed_knob.jpg`;
   - клип 2 (ручка крупно): `07_speed_knob.jpg`, `08_speed_guide_display.jpg`, `01_front.jpg`;
   - клип 3 (тесто): `01_front.jpg`, `21_head_tilted_whisk_close.jpg`, `15_dough_hook.jpg`;
   - клип 4 (герой): `01_front.jpg`, `02_front_angle.jpg`, `09_logo.jpg`.
   Все остальные детали из паспорта `brand/product/sm23/README.md` передаются ТЕКСТОМ — блоком описания ниже.
   Фото с телефона — перед загрузкой проверить, что они не повёрнуты боком.
3. Модель — самая качественная Veo из доступных. Звук включён.
4. **Перед запуском назвать владельцу цену клипа в кредитах Flow и ждать «да».** Сначала только клип 1. Остальные — после «ок».
5. Если клип вышел с искажённым комбайном (не тот цвет, кнопки вместо подсказок, другая надпись, лишние детали) — не показывать как результат, сказать честно.
6. Удачный клип скачать в `brand/flow/out/sm23/video_v1_clip<N>.mp4`, записать в журнал брифа.
7. Когда все клипы одобрены — склеить в Scenebuilder (или «Extend» от последнего кадра) и скачать целиком.

## Блок описания комбайна (в начало КАЖДОГО промпта, дословно)

```
The mixer is the EXACT machine in the reference images, reproduced 1:1, never redesigned: ATARIA stand mixer in matte dark titanium grey (not black, not glossy) with a faint metallic sheen; elongated capsule-shaped head with rounded corners; vertical column on the right; wide base with rounded corners; the word ATARIA in widely spaced light-grey capitals on the left of the head; on the right of the head three small printed white oval outlines one above another (dough hook icon "1-2", whisk icon "1-max.", beater icon "1-max."), printed guides, not buttons; on the column from top to bottom: small timer display with blue digits in a silver frame with touch keys TIME + −, then a chrome tilt lever with a small lock icon, then a chrome speed knob with brushed centre, knurled ring, scale 0–6 and a soft blue glowing ring; the head tilts up on the column; top of the head is two matte panels; mirror-polished stainless-steel 7 L bowl with two handles and a clear splash guard with a loading chute; the bowl sits in a round recess of the base. No other text on the body. Hands have five natural fingers. Photorealistic, true-to-life materials, cinematic, no CGI look, no on-screen text.
```

## Клипы (8 с каждый)

**Клип 1 — студия, свет по корпусу (первый образец)**
```
Dark graphite seamless studio, the mixer stands on a low plinth of dark honed stone. It starts almost in darkness; a thin warm rim light slowly travels along the silhouette of the head and column from left to right, then a large soft key light fades up from the upper left and reveals the matte titanium texture and the chrome speed knob. Very slow dolly-in, 50mm lens, shallow depth of field. Quiet premium ambience, soft low tone, no voice.
```

**Клип 2 — ручка скоростей крупно**
```
Macro close-up in the same dark studio light. A hand with five natural fingers turns the chrome speed knob from 0 to 3; the blue ring around the knob glows brighter; behind it, out of focus, the steel bowl starts to turn. Slow push-in. Sound: a soft click of the knob and the motor hum rising.
```

**Клип 3 — живая готовка на настоящей кухне**
```
Warm real home kitchen, natural window light from the left, dark wood and stone counter. Flour pours into the steel bowl of the mixer and a soft puff of flour dust hangs in the window light; the S-shaped dough hook kneads a smooth ball of dough. A small linen towel and a ceramic bowl of flour beside the mixer. Slow handheld-feel camera drifting around the bowl. Sound: gentle kneading, motor hum, kitchen ambience, no voice.
```

**Клип 4 (по желанию) — финальный кадр-герой**
```
Hero shot: the whole mixer front-on on the dark stone plinth in soft warm studio light, a few grains of flour on the stone, a small linen towel folded beside it. Very slow push-in, the final second holds still with empty space above the mixer for a title. Quiet ambience fading out.
```

## Проверка каждого клипа
- [ ] корпус матовый тёмно-серый, не чёрный и не глянцевый
- [ ] `ATARIA` слева на голове, без искажений, других надписей нет
- [ ] справа три белые овальные подсказки, не кнопки
- [ ] на колонне сверху вниз: дисплей с синими цифрами → хромированный рычаг → ручка с синим кольцом
- [ ] чаша зеркальная, крюк S-образный, всё в своих портах
- [ ] руки с пятью пальцами, нет лишних предметов, «растущих» из комбайна
- [ ] нет текста и чужих логотипов в кадре
