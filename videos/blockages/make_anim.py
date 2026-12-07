"""Blockage animations (9:16, 25 fps, SDR) made from Naman's coronary-calcium image (img/calcium.png),
used as cutaways in the reel instead of the illustrated 'flow' shots.

broll/plaque.mp4   - slow push into the artery, onto the calcified plaque, with a soft pulse on the plaque
broll/rupture.mp4  - slow pan along the artery to the plaque, the plaque glowing red (rupture / clot)
broll/cac.mp4      - the two scan panels stacked vertically (Agatston CAC score 415, AI-based calcium analysis)
"""
import os, subprocess
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "broll"); os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1080, 1920, 25
IMG = cv2.cvtColor(cv2.imread(os.path.join(HERE, "img", "calcium.png")), cv2.COLOR_BGR2RGB).astype(np.float32)
# for the artery close-ups: drop the caption text, the pointer line and the bottom title (they'd be cut mid-word)
_u8 = IMG.astype(np.uint8); _m = np.zeros(_u8.shape[:2], np.uint8)
_m[110:200, 600:920] = 255 * (_u8[110:200, 600:920].min(2) > 170)
cv2.line(_m, (690, 205), (590, 378), 255, 9); cv2.circle(_m, (591, 376), 12, 255, -1)
_m = cv2.dilate(_m, np.ones((7, 7), np.uint8))
ART = cv2.inpaint(cv2.cvtColor(_u8, cv2.COLOR_RGB2BGR), _m, 7, cv2.INPAINT_TELEA)
ART = cv2.cvtColor(ART, cv2.COLOR_BGR2RGB).astype(np.float32)[:745]
IH, IW = IMG.shape[:2]
def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

def writer(name, dur):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", "-t", f"{dur:.2f}",
                             os.path.join(OUT, name)], stdin=subprocess.PIPE)

def window(img, cx, cy, h):
    """a 9:16 window of height h (image px) centred at (cx, cy), resized to the output"""
    w_ = h * 9 / 16
    x0 = float(np.clip(cx - w_ / 2, 0, img.shape[1] - w_)); y0 = float(np.clip(cy - h / 2, 0, img.shape[0] - h))
    sc = W / w_
    M = np.array([[sc, 0, -x0 * sc], [0, sc, -y0 * sc]], np.float32)
    o = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    return o * 1.15 - cv2.GaussianBlur(o, (0, 0), 2.2) * 0.15, (x0, y0, sc)

PLAQ = (600, 470)                              # the calcified plaque in the image
def glow_mask(x0, y0, sc, r):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    px, py = (PLAQ[0] - x0) * sc, (PLAQ[1] - y0) * sc
    return np.exp(-(((xx - px) ** 2 + (yy - py) ** 2) / (2 * (r * sc) ** 2)))[..., None]

# ---- plaque: push in from the vessel to the calcium, soft warm pulse
dur = 7.0; enc = writer("plaque.mp4", dur)
for i in range(int(dur * FPS)):
    t = i / FPS; u = ease(t / dur)
    cx = 470 + (PLAQ[0] - 470) * u; cy = 470 + (PLAQ[1] - 470) * u
    fr, (x0, y0, sc) = window(ART, cx, cy, 740 - 220 * u)
    pulse = 0.5 + 0.5 * np.sin(t * 2 * np.pi * 0.8)
    fr = fr + glow_mask(x0, y0, sc, 110) * np.array([255, 200, 120], np.float32) * 0.18 * pulse
    enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()

# ---- rupture: along the artery to the plaque, which turns angry red and flickers (rupture -> clot)
dur = 6.0; enc = writer("rupture.mp4", dur)
for i in range(int(dur * FPS)):
    t = i / FPS; u = ease(t / dur)
    cx = 300 + (PLAQ[0] + 40 - 300) * u; cy = 330 + (PLAQ[1] - 330) * u
    fr, (x0, y0, sc) = window(ART, cx, cy, 700 - 200 * u)
    k = ease((t - 1.5) / 2.5) * (0.75 + 0.25 * np.sin(t * 2 * np.pi * 2.2))
    m = glow_mask(x0, y0, sc, 120)
    fr = fr * (1 - m * 0.55 * k) + np.array([210, 30, 30], np.float32) * m * 0.55 * k
    enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()

# ---- CAC: the two scan panels, stacked, on the image's dark blue
top = IMG[28:370, 955:1650]; bot = IMG[388:725, 955:1650]; title = IMG[760:900, 120:1560]
bg = cv2.resize(cv2.GaussianBlur(IMG[0:941, 900:1672], (0, 0), 25), (W, H)) * 0.55
def place(fr, img, y, wmax):
    s_ = wmax / img.shape[1]; r = cv2.resize(img, (int(img.shape[1] * s_), int(img.shape[0] * s_)), interpolation=cv2.INTER_CUBIC)
    x = (W - r.shape[1]) // 2; fr[y:y + r.shape[0], x:x + r.shape[1]] = r
    return y + r.shape[0]
dur = 7.0; enc = writer("cac.mp4", dur)
for i in range(int(dur * FPS)):
    t = i / FPS
    fr = bg.copy()
    y = place(fr, top, 230, 1020) + 40
    a2 = ease((t - 1.6) / 0.8)
    tmp = fr.copy(); y2 = place(tmp, bot, y, 1020); fr = fr * (1 - a2) + tmp * a2
    a3 = ease((t - 3.2) / 0.8)
    tmp = fr.copy(); place(tmp, title, y2 + 70, 1060); fr = fr * (1 - a3) + tmp * a3
    z = 1.0 + 0.05 * t / dur                                       # slow push
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
    fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print("done")
