"""One look for close-ups and scenes that stay in their own place: warm, deep, calm. python grade.py out.png src x y w asp ev warm sat con [mask bgmul]"""
import sys, glob, numpy as np, cv2
from scipy.ndimage import gaussian_filter as gf
lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
srg = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - .055)
def grade(out, src, x=0, y=0, w=1, asp=1.25, ev=.85, warm=.5, sat=.88, con=1.1, W=960, mask=None, bg=(1, 1, 1), hi=.82, vig=.26):
    a = cv2.imread(glob.glob(f'src/{src}.*')[0])[:, :, ::-1] / 255.; h0, w0 = a.shape[:2]; X, Y, Q = int(x * w0), int(y * h0), int(w * w0); R = min(int(Q * asp), h0 - Y); H = round(W * asp)
    f = lambda im: cv2.resize(im[Y:Y + R, X:X + Q], (W, H), interpolation=cv2.INTER_AREA if Q > W else cv2.INTER_CUBIC)
    J = lin(f(a).clip(0, 1)); blue = np.clip((J[..., 2] - J[..., 0] * 1.5) * 6, 0, 1)[..., None]
    if mask: m = gf(f(cv2.imread(f'm/{mask}.png', 0) / 255.), 1.2)[..., None]; J = J * m + J * np.array(bg) * (1 - m)
    J = J * ev; J = J * (np.array([1 + .13 * warm, 1, 1 - .2 * warm]) * (1 - blue) + blue); l = J @ np.array([.25, .65, .1]); l = l[..., None]
    J = l + (J - l) * (sat * (1 - blue) + blue); k = (l / .18 + 1e-6) ** (con - 1); J = J * np.clip(k, .3, 1.6); J = np.where(J > hi * .6, hi * .6 + (1 - np.exp(-(J - hi * .6) / (hi * .4))) * hi * .4, J)
    yy, xx = np.mgrid[0:H, 0:W]; J = J * (1 - vig * np.clip(np.hypot((xx / W - .5) / .75, (yy / H - .5) / .72) - .4, 0, 1) ** 1.3)[..., None]
    o = srg(J.clip(0, 1)) + np.random.default_rng(1).normal(0, 1, (H, W, 1)) * .0055; cv2.imwrite(out, (o.clip(0, 1) * 255 + .5).astype(np.uint8)[:, :, ::-1])
if __name__ == '__main__':
    S = dict(
     hook=dict(src='0443', y=.1, w=1, ev=.7, warm=.25, sat=.85, mask='0443', bg=(.42, .34, .28)), planet=dict(src='0351', x=.4688, y=.205, w=.531, ev=.85, warm=.5), timer=dict(src='0198', x=.031, y=.338, w=.9375, ev=.95, warm=.35),
     speed=dict(src='0017', x=.1, y=.36, w=.88, ev=1.0, warm=.8), controls=dict(src='0205', y=.302, ev=.95, warm=.2), g05=dict(src='0288', ev=1.0, warm=.8), dialr=dict(src='dialr', asp=1, ev=.72, warm=.9, sat=.25, W=1000), 
     g06=dict(src='0041', ev=.95, warm=.6, sat=.7),
     grind=dict(src='0318', x=.073, w=.8, ev=1.0, warm=1.0, sat=.85, con=1.06),
     host=dict(src='host', asp=1100 / 614, W=614, ev=.62, warm=.7, sat=.8), g10=dict(src='0024', ev=.8, warm=.35, sat=.8), g11=dict(src='0400', ev=.75, warm=.0, sat=.72), side=dict(src='0021', ev=.85, warm=.2, sat=.8), power=dict(src='power', ev=.92, warm=.15, sat=.78, con=1.08, mask='power', bg=(.40, .30, .235)))
    for k in sys.argv[1:] or S: grade(f'c/{k}.png', **S[k])
