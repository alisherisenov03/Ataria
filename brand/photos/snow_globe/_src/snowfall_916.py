# Gentle continuous snowfall from the top inside the globe, 9:16, seamless loop.
import sys, numpy as np, cv2, subprocess
src, out = sys.argv[1], sys.argv[2]
OW, OH, FPS, DUR = 1080, 1920, 30, 10.0
im = cv2.imread(src); s = OW/im.shape[1]
still = cv2.resize(im, (OW, int(round(im.shape[0]*s))), interpolation=cv2.INTER_AREA)
SH = still.shape[0]; top = 440; bot = OH-top-SH
bg = np.zeros((OH, OW, 3), np.float32); bg[top:top+SH] = still
bg[:top] = still[:12].mean(0)[None]
bg[top+SH:] = cv2.GaussianBlur(still[SH-bot:][::-1].astype(np.float32), (0,0), 1.2)
for y0, n in ((top, 40), (top+SH, 30)):
    a = cv2.GaussianBlur(bg[y0-n:y0+n], (0,0), 6); w = (1-np.abs(np.linspace(-1,1,2*n)))[:,None,None]
    bg[y0-n:y0+n] = bg[y0-n:y0+n]*(1-w)+a*w
cx, cy, R = 930*s, 1040*s+top, 655*s
ytop = cy - R*0.95
drift = lambda x: 1390*s+top + 0.0008*(x-cx)**2
rng = np.random.default_rng(5)
N = 1500
# each flake: x, fall speed, phase; position is periodic in time -> seamless loop
x0 = cx + R*0.95*rng.uniform(-1, 1, N)
H_ = drift(cx) - ytop + 30                     # fall height
# speeds chosen so each flake makes an integer number of passes in DUR (seamless)
passes = rng.choice([1, 2, 3], N, p=[.35, .45, .2])
off = rng.uniform(0, 1, N)
size = rng.choice([1.6, 2.3, 3.2, 4.3, 5.8], N, p=[.3, .3, .22, .12, .06])
depth = rng.uniform(0.45, 1.0, N)
amp = rng.uniform(6, 22, N); wf = rng.integers(1, 4, N); ph = rng.uniform(0, 2*np.pi, N)
yy, xx = np.mgrid[0:OH, 0:OW]
inglobe = cv2.GaussianBlur((((xx-cx)**2+(yy-cy)**2) < (R*0.97)**2).astype(np.float32), (0,0), 3)
cmd = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{OW}x{OH}','-r',str(FPS),'-i','-',
       '-c:v','libx264','-profile:v','high','-pix_fmt','yuv420p','-crf','16','-preset','slow','-movflags','+faststart',out]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for f in range(int(DUR*FPS)):
    t = f/FPS
    u = (off + passes*t/DUR) % 1.0              # 0..1 progress of each flake's fall
    y = ytop + u*H_
    x = x0 + amp*np.sin(2*np.pi*wf*t/DUR + ph)
    a_in = np.clip(u/0.06, 0, 1)                # fade in at top
    d = drift(x); a_out = np.clip((d - y)/25, 0, 1)   # melt into the drift
    r = np.hypot(x-cx, y-cy); a_glass = np.clip((R*0.95 - r)/12, 0, 1)
    alpha = depth*a_in*a_out*a_glass
    layer = np.zeros((OH, OW), np.float32)
    for i in np.nonzero(alpha > 0.02)[0]:
        cv2.circle(layer, (int(x[i]), int(y[i])), int(max(1, size[i])), float(alpha[i]), -1, cv2.LINE_AA)
    soft = cv2.GaussianBlur(layer, (0,0), 0.9) + 0.45*cv2.GaussianBlur(layer, (0,0), 3.0)
    a = np.clip(soft*0.95, 0, 1)*inglobe
    frame = bg*(1-a[...,None]) + np.array([250,250,255],np.float32)*a[...,None]
    p.stdin.write(np.clip(frame,0,255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
