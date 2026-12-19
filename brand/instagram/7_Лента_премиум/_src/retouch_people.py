# Ручная ретушь кадров Soul 2: убрать надписи/даты (инпейнт), скопировать выбранные кадры в папку исходников.
import sys, os, shutil, numpy as np, cv2
P, GEN = sys.argv[1], sys.argv[2]   # папка с вариантами r*.png, папка исходников для compose
def fix(src, dst, rects):
    a = cv2.imread(os.path.join(P, src)); m = np.zeros(a.shape[:2], np.uint8)
    for r in rects: cv2.rectangle(m, r[:2], r[2:], 255, -1)
    if not rects:
        cv2.imwrite(os.path.join(GEN, dst), a); return
    f = cv2.inpaint(a, m, 9, cv2.INPAINT_TELEA).astype(np.float32)
    f = cv2.GaussianBlur(f, (0, 0), 25) * (m[..., None] > 0) + f * (m[..., None] == 0)   # убрать «крест» от инпейнта
    # зерно как у соседних участков (оценка по краю маски)
    ring = cv2.dilate(m, np.ones((41, 41), np.uint8)) - m
    hp = a.astype(np.float32) - cv2.GaussianBlur(a.astype(np.float32), (0, 0), 3)
    sd = hp[ring > 0].std(axis=0)
    rng = np.random.default_rng(1); noise = rng.normal(0, 1, a.shape[:2])[..., None] * sd
    noise = noise - cv2.GaussianBlur(noise.astype(np.float32), (0, 0), 3)
    f = f + noise * (m[..., None] > 0)
    w = cv2.GaussianBlur((m > 0).astype(np.float32), (0, 0), 6)[..., None]          # мягкий край
    out = f * w + a.astype(np.float32) * (1 - w)
    cv2.imwrite(os.path.join(GEN, dst), np.clip(out, 0, 255).astype(np.uint8))
fix('r2.png', 'p_chai.png', [(1185, 1245, 1435, 1478)])        # принт с абракадаброй на футболке
fix('r35.png', 'p_uzhin.png', [(1395, 30, 1505, 230)])          # дата плёнки
fix('r43.png', 'p_utro.png', [(5, 1800, 85, 1995)])             # дата плёнки
for s, d in [('r22.png', 'p_muka.png'), ('r50.png', 'p_manty.png'), ('r71.png', 'p_step1.png'),
             ('r82.png', 'p_step3.png'), ('r90.png', 'p_step4.png')]:
    fix(s, d, [])
