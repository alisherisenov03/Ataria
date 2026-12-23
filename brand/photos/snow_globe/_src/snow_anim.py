# Free snow-globe animation: particle snow inside the globe over the still.
import sys, numpy as np, cv2, subprocess
src, out = sys.argv[1], sys.argv[2]
OW, OH, FPS, DUR = 1080, 1350, 30, 6.0
im = cv2.imread(src)                      # BGR full res 1856x2304
s = OH / im.shape[0]
W = int(round(im.shape[1]*s)); bg = cv2.resize(im, (W, OH), interpolation=cv2.INTER_AREA)
x0 = (W-OW)//2; bg = bg[:, x0:x0+OW].astype(np.float32)
cx, cy, R = 930*s-x0, 1040*s, 655*s       # globe water area
drift = lambda x: 1365*s + 0.00045*(x-cx)**2   # snow drift surface (approx)
rng = np.random.default_rng(7)
N = 2600
ang = rng.uniform(0, 2*np.pi, N); rad = R*np.sqrt(rng.uniform(0, 1, N))
px, py = cx+rad*np.cos(ang), cy+rad*np.sin(ang)
size = rng.choice([2.0, 2.8, 3.8, 5.0, 7.0], N, p=[.3, .3, .2, .13, .07])
depth = rng.uniform(0.4, 1.0, N)
term = rng.uniform(35, 95, N)*s/0.586      # terminal fall speed px/s
alive = np.ones(N, bool); fade = np.ones(N)
phase = rng.uniform(0, 2*np.pi, N)
cmd = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{OW}x{OH}','-r',str(FPS),'-i','-',
       '-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','slow','-movflags','+faststart',out]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
dt = 1/FPS
yy, xx = np.mgrid[0:OH, 0:OW]
inglobe = (((xx-cx)**2+(yy-cy)**2) < (R*1.0)**2).astype(np.float32)
inglobe = cv2.GaussianBlur(inglobe, (0,0), 3)
for f in range(int(DUR*FPS)):
    t = f*dt
    swirl = 2.6*np.exp(-t/1.1)                         # rad/s, decays
    dx, dy = px-cx, py-cy
    vx = -swirl*dy + 18*np.sin(t*1.3+phase)*s/0.586
    vy = swirl*dx + term*(1-np.exp(-t/0.9)) - 40*np.exp(-t/0.6)*np.sign(dy)*0
    px += vx*dt; py += vy*dt
    r = np.hypot(px-cx, py-cy); o = r > R*0.97        # keep inside glass
    px[o] = cx+(px[o]-cx)*R*0.97/r[o]; py[o] = cy+(py[o]-cy)*R*0.97/r[o]
    landed = py > drift(px)
    fade[landed] -= dt*2.5; fade = np.clip(fade, 0, 1)
    layer = np.zeros((OH, OW), np.float32)
    for i in np.nonzero(fade > 0)[0]:
        cv2.circle(layer, (int(px[i]), int(py[i])), int(max(1, size[i]*s/0.586)), float(depth[i]*fade[i]), -1, cv2.LINE_AA)
    soft = cv2.GaussianBlur(layer, (0,0), 0.9) + 0.5*cv2.GaussianBlur(layer, (0,0), 2.5)
    a = np.clip(soft*0.95, 0, 1)*inglobe
    frame = bg*(1-a[...,None]) + np.array([250,250,255],np.float32)*a[...,None]
    p.stdin.write(np.clip(frame,0,255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
