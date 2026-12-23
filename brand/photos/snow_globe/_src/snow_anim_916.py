# Free snow-globe reel 9:16: clean start -> shake blizzard -> slow settle -> clean end.
import sys, numpy as np, cv2, subprocess
src, out = sys.argv[1], sys.argv[2]
OW, OH, FPS, DUR = 1080, 1920, 30, 10.0
T0, TEND = 1.6, 9.0            # shake moment, everything settled by TEND
im = cv2.imread(src); s = OW/im.shape[1]
still = cv2.resize(im, (OW, int(round(im.shape[0]*s))), interpolation=cv2.INTER_AREA)
SH = still.shape[0]; top = 440; bot = OH-top-SH
canvas = np.zeros((OH, OW, 3), np.float32)
canvas[top:top+SH] = still
# top: extend plain gradient background (repeat top rows, smooth)
row = still[:12].mean(0)
canvas[:top] = row[None]
# bottom: mirrored snow, softly blurred
m = still[SH-bot:][::-1].astype(np.float32)
canvas[top+SH:] = cv2.GaussianBlur(m, (0,0), 1.2)
# blend seams
for y0, n in ((top, 40), (top+SH, 30)):
    a = cv2.GaussianBlur(canvas[y0-n:y0+n], (0,0), 6)
    w = (1-np.abs(np.linspace(-1,1,2*n)))[:,None,None]
    canvas[y0-n:y0+n] = canvas[y0-n:y0+n]*(1-w)+a*w
bg = canvas
cx, cy, R = 930*s, 1040*s+top, 655*s
drift = lambda x: 1365*s+top + 0.00045/s*(x-cx)**2*s
rng = np.random.default_rng(11)
N = 7000
ang = rng.uniform(0, 2*np.pi, N); rad = R*np.sqrt(rng.uniform(0, 1, N))
px, py = cx+rad*np.cos(ang), cy+rad*np.sin(ang)
size = rng.choice([1.8, 2.6, 3.6, 4.8, 6.5], N, p=[.32, .3, .2, .12, .06])
depth = rng.uniform(0.45, 1.0, N)
term = rng.uniform(45, 115, N)
phase = rng.uniform(0, 2*np.pi, N); fade = np.ones(N)
# a few calm flakes for the clean parts
M = 60
qx = cx+R*0.8*rng.uniform(-1,1,M); qy = cy-R*0.8+rng.uniform(0,1.4*R,M); qs = rng.uniform(1.5,3,M)
yy, xx = np.mgrid[0:OH, 0:OW]
inglobe = cv2.GaussianBlur((((xx-cx)**2+(yy-cy)**2) < (R*0.99)**2).astype(np.float32), (0,0), 3)
cmd = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{OW}x{OH}','-r',str(FPS),'-i','-',
       '-c:v','libx264','-profile:v','high','-pix_fmt','yuv420p','-crf','16','-preset','slow','-movflags','+faststart',out]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE); dt = 1/FPS
for f in range(int(DUR*FPS)):
    t = f*dt; layer = np.zeros((OH, OW), np.float32)
    if t >= T0:
        u = t-T0
        swirl = 2.0*np.exp(-u/1.8)
        dx, dy = px-cx, py-cy
        vx = -swirl*dy + 14*np.sin(t*1.1+phase)
        vy = swirl*dx + term*(1-np.exp(-u/1.4))*0.75
        px += vx*dt; py += vy*dt
        r = np.hypot(px-cx, py-cy); o = r > R*0.96
        px[o] = cx+(px[o]-cx)*R*0.96/r[o]; py[o] = cy+(py[o]-cy)*R*0.96/r[o]
        fade[py > drift(px)] -= dt*1.8
        if t > TEND-1.0: fade -= dt*1.0
        fade = np.clip(fade, 0, 1)
        fin = min(1, u/0.45)
        for i in np.nonzero(fade > 0)[0]:
            cv2.circle(layer, (int(px[i]), int(py[i])), int(max(1, size[i])), float(depth[i]*fade[i]*fin), -1, cv2.LINE_AA)
    # calm flakes drifting slowly the whole time
    qy2 = qy + 22*t; qx2 = qx + 8*np.sin(t*0.9+qs*3)
    qy2 = cy-R*0.85 + (qy2-(cy-R*0.85)) % (1.55*R)
    for i in range(M):
        if qy2[i] < drift(qx2[i]):
            cv2.circle(layer, (int(qx2[i]), int(qy2[i])), int(qs[i]), 0.7, -1, cv2.LINE_AA)
    soft = cv2.GaussianBlur(layer, (0,0), 0.9) + 0.45*cv2.GaussianBlur(layer, (0,0), 3.0)
    a = np.clip(soft*0.95, 0, 1)*inglobe
    frame = bg*(1-a[...,None]) + np.array([250,250,255],np.float32)*a[...,None]
    p.stdin.write(np.clip(frame,0,255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
