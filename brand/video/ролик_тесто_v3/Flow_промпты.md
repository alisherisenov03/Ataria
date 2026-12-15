# Ролик «Тесто» — промпты для Google Flow (Veo 3.1)

## Как делать в Flow
1. Новый проект → режим **Frames to Video** → модель **Veo 3.1 – Quality** (не Fast), формат **9:16**.
2. В «First frame» загрузить кадр из папки `кадры/` (k1…k9). Last frame — пусто.
3. Вставить **общий блок** + **промпт плана** (ниже), всё на английском.
4. На каждый план — 2–4 варианта. Брать лучшие 2–3 секунды, остальное отрежу в монтаже.
5. Скачать в максимальном качестве (1080p, если есть апскейл) и прислать мне все удачные клипы.
   Я соберу монтаж, верну настоящий логотип/панель/цифры таймера по трекингу, сделаю цвет, зерно и звук.

## Правила, чтобы не было «ожившей фотографии»
- Одно простое действие на клип. Не просить «и потом…».
- Камера почти неподвижна: лёгкий наезд или слайдер. Никаких облётов и зумов.
- Описывать физику: вес, скорость, что падает и куда.
- Если комбайн «плывёт» или логотип меняется — не исправлять промптом, а просто сгенерировать заново.

## Общий блок (вставлять в начало каждого промпта)
```
Real commercial footage, shot on ARRI Alexa Mini with a 50mm prime lens, f/2.8, 24fps, 180° shutter, natural motion blur.
Camera on a tripod slider with very subtle handheld micro-movement. Soft single key light from the left with gentle real shadows.
Solid red seamless backdrop and red tabletop exactly as in the first frame. Real-time speed, real physics, no slow motion.
The kitchen machine stays completely rigid and unchanged: same shape, same buttons, same "ATARIA" text, no morphing, no new objects, no text appearing.
```

## Промпты по планам
| Кадр | Промпт плана (после общего блока) |
|---|---|
| k1_мука | `Flour pours in a steady thin stream from above into the steel bowl and settles into a small mound. A little light dust rises, no explosion, no cloud. Camera slowly pushes in.` |
| k2_яйца | `A hand enters from the top of frame and cracks one egg on the bowl rim; the yolk and white drop onto the flour, the shell halves leave the frame with the hand. Static camera.` |
| k3_таймер | `Static macro shot. The index finger presses the "+" button twice with a small real press; the finger then moves away. The display stays lit, the machine does not move.` |
| k4_замес | `The dough hook rotates at medium speed and the dough slowly folds and stretches around it inside the bowl. The machine body stays perfectly still with slight motor vibration. Camera slowly slides right.` |
| k5_ком | `Two hands lift the soft dough ball from the bowl, the dough sags slightly under its own weight, a thumb presses into it leaving a dent. Static camera.` |
| k6_насадка | `Macro shot. A thumb turns the metal dial of the pasta roller one click; the dial rotates a small step and stops. Nothing else moves. Shallow depth of field.` |
| k7_раскатка | `A thin sheet of dough comes out of the pasta roller at a steady speed; one hand gently guides it down. Rollers turn, machine body stays still. Static camera.` |
| k8_нарезка | `A chef knife cuts the dough sheet with two firm straight cuts; the dough separates slightly at each cut, small flour bits on the board. Top-down static camera.` |
| k9_финал | `Hand sprinkles a pinch of flour over the cut dough squares; the flour falls and settles. Squares are slightly uneven and hand-cut. Camera slowly pulls back. Machine stays still in background.` |

Если в Flow есть режим **Ingredients to Video**: добавлять фото комбайна `brand/product/sm23/refs` как ingredient — комбайн будет точнее. Но для каждого плана сначала пробовать Frames to Video: он держит композицию кадра.
