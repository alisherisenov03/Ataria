# Сцена 6 (камера неподвижна): исправить подсказки и подписи кнопок на «чистом» кадре и наложить на все кадры,
# пропуская места, где в кадре палец (по разнице с чистым кадром).
import sys, os, subprocess, numpy as np, cv2
sys.path.insert(0, '/home/user/Ataria/brand/marketing/black_friday/_src')
from panel_fix import hint_text, buttons_real2
from PIL import Image
CLIP, CLEAN, OUT, TMP = sys.argv[1:5]
X0, Y0, X1, Y1, K = 440, 570, 560, 730, 6
clean = np.array(Image.open(CLEAN).convert('RGB'))
big = Image.fromarray(clean[Y0:Y1, X0:X1]).resize(((X1 - X0) * K, (Y1 - Y0) * K), Image.LANCZOS)
s = lambda x, y: (int((x - X0) * K), int((y - Y0) * K))
for (cy, t) in [(587, '1-2'), (612, '1-max.'), (635, '1-max.')]:
    a = s(480.5, cy - 4.5); b = s(513, cy + 4.5)
    big = hint_text(big, (a[0], a[1], b[0], b[1]), t, cap=2.6 * K, weight='Medium', track=.1, erase='rect', color=(170, 170, 172))
big = buttons_real2(big, [s(478, 710), s(493.5, 710), s(509, 710)], 6.0 * K, 4.9 * K)
patch = np.array(big.resize((X1 - X0, Y1 - Y0), Image.LANCZOS)).astype(np.float32)
os.makedirs(TMP, exist_ok=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', CLIP, f'{TMP}/%04d.png'], check=True)
ref = clean[Y0:Y1, X0:X1].astype(np.float32)
for f in sorted(os.listdir(TMP)):
    p = os.path.join(TMP, f); fr = np.array(Image.open(p).convert('RGB')).astype(np.float32)
    reg = fr[Y0:Y1, X0:X1]; diff = np.abs(reg - ref).mean(2)
    diff[:120 - 0] *= 1; diff[:115, :] = 0   # палец только в зоне кнопок
    occ = cv2.dilate((diff > 20).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
    occ = cv2.GaussianBlur(occ, (0, 0), 1.5)[..., None]
    fr[Y0:Y1, X0:X1] = patch * (1 - occ) + reg * occ
    Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)).save(p)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', f'{TMP}/%04d.png', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', OUT], check=True)
