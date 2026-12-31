"""NAMAN GOSALIA FULL PODCAST 3 -> 90 s vertical awareness short, 1080x1920, 24 fps.

v3: ends on the 4 steps over the labs / not-revenue / policy line (chapter 06 dropped to stay under 90 s)
v2: educative, not sales - biomarkers, cumulative risk, your report, individual not age, the goal, your heart history.
v1 brief (kept for reference):

Brief: max 90 s, high-end edit, the patient journey in five steps -
  1 blood test sample at home, 2 clinical assessment, 3 doctor's video consultation,
  4 digital health record account, 5 cardiologist consultation if needed - then the close and LEARN MORE.
Layout as the movie66_2 explainer: the podcast frame whole and unzoomed in the middle, the step's picture and a few
words above it (with a 1-5 step tracker), small captions below, old-style blurred LEARN MORE end.
Pictures: Naman's own (raw/*.webp, raw/health_record.png).
"""
import json, math, os, subprocess, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw"); SRC = os.path.join(RAW, "main.mp4")
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
OUT = os.environ.get("OUT", os.path.join(HERE, "output", "journey90_awareness_9x16.mp4"))
W, H, FPS, SR = 1080, 1920, 24, 48000
SW, SH = 840, 472
VW, VH, VY = 1080, 607, 900
PANEL_H = 880
CAP_Y = 1600
fr_ = lambda t: round(t * FPS) / FPS

# ---------------------------------------------------------------- the cut (source seconds), snapped to quiet + trimmed
CUT = [(8.24, 9.45), (10.88, 16.40),                           # Payal: 40 plus, every year blood tests, every time the doctor
       (36.10, 39.20), (42.30, 44.10), (45.45, 51.85),          # 01 biomarkers = blood tests; every body differs; specific tests
       (98.10, 100.70), (116.55, 124.80),                       # 02 not just a simple range; cumulative burden assessment
       (128.05, 135.12), (143.60, 154.20),                      # 03 risk zones; preventive measures, not generic
       (170.60, 175.30), (175.70, 181.70), (188.95, 192.40),     # 04 age-specific? individual. collective
       (239.05, 245.40),                                         # 05 the goal: bring risk down to low
       (309.20, 317.60),                                         # close: where you stand, bring risk down, not generic
       (359.85, 364.70), (366.10, 369.40), (372.95, 377.95), (382.15, 385.95)]   # labs capped, affordable, not revenue, policy
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
A = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768
_m = A.mean(1); HOP = SR // 100
RMS = 20 * np.log10(np.sqrt(np.convolve(_m ** 2, np.ones(HOP) / HOP, "same")[::HOP]) + 1e-5)   # 10 ms
def db(t): return RMS[min(max(int(t * 100), 0), len(RMS) - 1)]
def snap(t, win=0.10):                      # quietest 10 ms near t
    ks = range(int((t - win) * 100), int((t + win) * 100) + 1); k = min(ks, key=lambda k: RMS[k]); return k / 100
def trim(a, b, thr=-38):                    # drop dead air at the piece edges (keep 70 ms breathing room)
    x = a
    while x < b - 0.3 and db(x) < thr: x += 0.01
    y = b
    while y > a + 0.3 and db(y) < thr - 8: y -= 0.01                   # softer threshold at the end: keep word tails
    return max(a, x - 0.07), min(b, y + 0.12)
PIECES = []
for a, b in CUT:
    a, b = trim(snap(a), snap(b)); PIECES.append((fr_(a), fr_(b)))
OFFS, acc = [], 0.0
for a, b in PIECES: OFFS.append(acc); acc += b - a
SPEECH = acc
def omap(t):                                 # source -> output time (t inside or between pieces)
    for (a, b), o in zip(PIECES, OFFS):
        if t < a: return o
        if t <= b: return o + t - a
    return SPEECH
CTA_XF, CTA_HOLD = 0.45, 1.6
TOTAL = SPEECH + CTA_XF + CTA_HOLD
print("pieces", len(PIECES), "speech", round(SPEECH, 2), "total", round(TOTAL, 2))

# ---------------------------------------------------------------- audio: pieces joined with short ramps, gentle voice polish
segs, r = [], int(0.012 * SR)
for a, b in PIECES:
    s = A[int(round(a * SR)):int(round(b * SR))].copy()
    s[:r] *= np.linspace(0, 1, r)[:, None]; s[-r:] *= np.linspace(1, 0, r)[:, None]; segs.append(s)
mix = np.concatenate(segs + [np.zeros((int((CTA_XF + CTA_HOLD + 0.2) * SR), 2), np.float32)])
wav = os.path.join(TMP, "mix.wav")
with wave.open(wav, "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
VOICE = "highpass=f=75,equalizer=f=220:t=q:w=1.0:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120"
lu = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", VOICE + ",loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
j = json.loads(lu[lu.rindex("{"):lu.rindex("}") + 1])
LN = VOICE + (f",loudnorm=I=-14:TP=-1:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
              f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")

# ---------------------------------------------------------------- drawing helpers
INTER = "/usr/share/fonts/opentype/inter/"
F = lambda w, s: ImageFont.truetype(INTER + f"Inter-{w}.otf", s)
WHITE, RED, BLUE, GREY, INK = (255, 255, 255), (255, 76, 76), (86, 172, 255), (160, 172, 196), (16, 20, 30)
def ease(v):
    v = min(max(v, 0.0), 1.0); return v * v * (3 - 2 * v)
def back(v):                               # ease-out with a little overshoot
    v = min(max(v, 0.0), 1.0); c = 0.7; return 1 + (c + 1) * (v - 1) ** 3 + c * (v - 1) ** 2
HLC = "HL"                                 # marker colour sentinel
MARK = (255, 212, 0)
def words(text, base=WHITE):               # *red*  _blue_  ^highlighter^
    out, cur = [], base
    for tok in text.split(" "):
        if tok.startswith("*"): cur = RED
        if tok.startswith("_"): cur = BLUE
        if tok.startswith("^"): cur = HLC
        w = tok.replace("*", "").replace("_", "").replace("^", "")
        out.append((w, cur))
        if tok.rstrip(",.?!\"'").endswith(("*", "_", "^")): cur = base
    return out
def text_img(text, font, base=WHITE, stroke=0, stroke_col=(0, 0, 0), shadow=True, track=0):
    ws = words(text, base); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); sp = d0.textlength(" ", font=font)
    lens = [d0.textlength(w, font=font) + track * len(w) for w, _ in ws]
    tw = int(sum(lens) + sp * (len(ws) - 1)) + 2 * stroke + 30; asc, desc = font.getmetrics(); th = asc + desc + 2 * stroke + 30
    img = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = 15 + stroke
    pad = max(6, int(font.size * 0.14)); xs, xx = [], x
    for i_, L in enumerate(lens):               # extra room around marker runs
        if ws[i_][1] == HLC and (i_ == 0 or ws[i_ - 1][1] != HLC): xx += pad
        xs.append(xx); xx += L + sp
        if ws[i_][1] == HLC and (i_ + 1 == len(ws) or ws[i_ + 1][1] != HLC): xx += pad
    if xx - sp + stroke + 15 > tw:
        img = Image.new("RGBA", (int(xx - sp + stroke + 16), th), (0, 0, 0, 0)); d = ImageDraw.Draw(img); tw = img.width
    k = 0
    while k < len(ws):                        # marker bands behind ^...^ runs
        if ws[k][1] == HLC:
            k2 = k
            while k2 + 1 < len(ws) and ws[k2 + 1][1] == HLC: k2 += 1
            d.rounded_rectangle((xs[k] - pad, 15 + stroke + font.size * 0.10, xs[k2] + lens[k2] + pad, 15 + stroke + font.size * 1.12),
                                int(font.size * 0.18), fill=MARK + (255,))
            k = k2 + 1
        else: k += 1
    ws = [(w, INK if c == HLC else c) for w, c in ws]
    for i_, ((w, col), L) in enumerate(zip(ws, lens)):
        x = xs[i_]
        if col == INK and stroke:
            d.text((x, 15 + stroke), w, font=font, fill=col + (255,)); continue
        if track:
            for ch in w:
                d.text((x, 15 + stroke), ch, font=font, fill=col + (255,), stroke_width=stroke, stroke_fill=stroke_col + (255,))
                x += d0.textlength(ch, font=font) + track
            x += sp
        else:
            d.text((x, 15 + stroke), w, font=font, fill=col + (255,), stroke_width=stroke, stroke_fill=stroke_col + (255,)); x += L + sp
    arr = np.asarray(img).astype(np.float32) / 255
    if shadow:
        a = cv2.GaussianBlur(arr[..., 3], (0, 0), 6) * 0.55
        sh = np.zeros_like(arr); sh[..., 3] = np.roll(a, 5, 0)
        out = sh.copy(); al = arr[..., 3:4]
        out[..., :3] = arr[..., :3] * al + sh[..., :3] * (1 - al); out[..., 3] = al[..., 0] + sh[..., 3] * (1 - al[..., 0])
        return out
    return arr
def pill(text, font, fill, fg=WHITE, padx=26, pady=12):
    t = text_img(text, font, fg, shadow=False, track=3); h, w = t.shape[:2]
    img = Image.new("RGBA", (w + 2 * padx - 30, h + 2 * pady - 30), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, img.width - 1, img.height - 1), img.height // 2, fill=fill + (255,))
    base = np.asarray(img).astype(np.float32) / 255; y0, x0 = pady - 15, padx - 15
    sub = base[max(0, y0):y0 + h, max(0, x0):x0 + w]; tt = t[:sub.shape[0], :sub.shape[1]]
    al = tt[..., 3:4]; sub[..., :3] = sub[..., :3] * (1 - al) + tt[..., :3] * al
    return base
def box(text_lines, fill=(255, 255, 255), radius=34, pad=(48, 34), tail=None, tail_x=0.30, tail_to=-0.06, tail_len=46):
    imgs = [text_img(t, f, c, shadow=False) for t, f, c in text_lines]
    w = max(i.shape[1] for i in imgs) - 30 + 2 * pad[0]; h = sum(i.shape[0] - 30 for i in imgs) + 2 * pad[1]
    th = tail_len if tail else 0
    img = Image.new("RGBA", (w, h + th), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=fill + (255,))
    if tail: d.polygon([(w * tail_x, h - 2), (w * tail_x + 70, h - 2), (w * (tail_x + tail_to), h + th)], fill=fill + (255,))
    base = np.asarray(img).astype(np.float32) / 255; y = pad[1] - 15
    for i in imgs:
        x = (w - i.shape[1]) // 2; al = i[..., 3:4]
        base[y:y + i.shape[0], x:x + i.shape[1], :3] = base[y:y + i.shape[0], x:x + i.shape[1], :3] * (1 - al) + i[..., :3] * al
        y += i.shape[0] - 30
    return base
def put(o, L, cx, cy, a=1.0, scale=1.0, rot=0.0):
    if a <= 0.003: return
    if scale != 1.0 or rot:
        h, w = L.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
        c, s = abs(M[0, 0]), abs(M[0, 1]); nw, nh = int(w * c + h * s) + 2, int(w * s + h * c) + 2
        M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
        L = cv2.warpAffine(L, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    h, w = L.shape[:2]; x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(o.shape[1], x0 + w), min(o.shape[0], y0 + h)
    if xa >= xb or ya >= yb: return
    l = L[ya - y0:yb - y0, xa - x0:xb - x0]; al = l[..., 3:4] * a
    o[ya:yb, xa:xb] = o[ya:yb, xa:xb] * (1 - al) + l[..., :3] * 255 * al
def enter(t, t0, d=0.55):                  # alpha and upward slide for an element appearing at t0
    u = ease((t - t0) / d); return u, (1 - u) * 34


# ---------------------------------------------------------------- background
yy = np.linspace(0, 1, H)[:, None]; xx = np.linspace(-1, 1, W)[None, :]
BG = np.zeros((H, W, 3), np.float32)
top, mid = np.array([8, 12, 22], np.float32), np.array([18, 27, 48], np.float32)
g = np.exp(-((yy - 0.25) / 0.30) ** 2); BG[:] = (top * (1 - g) + mid * g)[:, None, :]
BG += np.exp(-(xx ** 2) / 0.35 - ((yy - 0.24) / 0.17) ** 2)[..., None] * np.array([20, 46, 92], np.float32) * 0.6
VSHADOW = np.zeros((H, W), np.float32); VSHADOW[VY - 6:VY + VH + 14, 8:W - 8] = 1
BG_SH = BG * (1 - cv2.GaussianBlur(VSHADOW, (0, 0), 16)[..., None] * 0.65)

# ---------------------------------------------------------------- pictures
def load(name):
    im = Image.open(os.path.join(RAW, name)).convert("RGB"); return np.asarray(im).astype(np.float32)
def sharpen(img, amt=0.6):
    return np.clip(img + (img - cv2.GaussianBlur(img, (0, 0), 1.6)) * amt, 0, 255)
def card(img, w, h, fx=0.5, fy=0.5, z=1.0, radius=34):       # rounded picture card with a soft shadow, RGBA float
    ih, iw = img.shape[:2]; s_ = max(w / iw, h / ih) * z; cw, ch = w / s_, h / s_
    x0 = min(max(fx * iw - cw / 2, 0), iw - cw); y0 = min(max(fy * ih - ch / 2, 0), ih - ch)
    M = np.float32([[s_, 0, -x0 * s_], [0, s_, -y0 * s_]])
    pic = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    pad = 36; S = (w + 2 * pad, h + 2 * pad); out = np.zeros((S[1], S[0], 4), np.float32)
    m = Image.new("L", S, 0); ImageDraw.Draw(m).rounded_rectangle((pad, pad, pad + w - 1, pad + h - 1), radius, fill=255)
    m = np.asarray(m).astype(np.float32) / 255
    sh = Image.new("L", S, 0); ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 12, pad + w - 1, pad + h + 11), radius, fill=150)
    sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(16))).astype(np.float32) / 255
    out[pad:pad + h, pad:pad + w, :3] = pic / 255; out[..., :3] *= m[..., None]
    rim = cv2.dilate(m, np.ones((3, 3), np.uint8)) - cv2.erode(m, np.ones((3, 3), np.uint8))
    out[..., :3] = out[..., :3] * (1 - rim[..., None] * 0.5) + rim[..., None] * 0.5
    out[..., 3] = np.maximum(m, sh * (1 - m) + m); out[..., 3] = m + sh * (1 - m)
    return out
IMG = {k: sharpen(load(f)) for k, f in [("blood", "blood_test.webp"), ("assess", "assessment.webp"), ("video", "video_consult.webp"),
                                        ("cardio", "cardiologist.webp")]}
IMG["record"] = load("health_record.png"); IMG["gen"] = sharpen(load("generating.webp"), 0.4); IMG["cv"] = load("cv_health.png")
REC_CARD = card(IMG["record"][20:870, 0:985], 860, 462, 0.5, 0.45, 1.0)
CARD_CACHE = {}
def put_card(o, key, w, h, cx, cy, a, t_rel, dur, fx=0.5, fy=0.5, zoom=0.08):
    if a <= 0.003: return
    z = 1.0 + zoom * ease(t_rel / max(dur, 0.1)); q = round(z, 3)          # slow push-in
    ck = (key, w, h, q, fx, fy)
    if ck not in CARD_CACHE:
        if len(CARD_CACHE) > 40: CARD_CACHE.clear()
        CARD_CACHE[ck] = card(IMG[key], w, h, fx, fy, q)
    put(o, CARD_CACHE[ck], cx, cy, a, 0.96 + 0.04 * ease(t_rel / 0.7))

# ---------------------------------------------------------------- small graphics
BLUEP, REDP, GREENP, AMBER = (40, 110, 220), (200, 40, 48), (32, 150, 90), (230, 160, 30)
def chip(text, col=(28, 38, 62), fg=WHITE, size=40, icon=None):
    return pill(text, F("Bold", size), col, fg, padx=30, pady=16)
def step_pill(n): return pill(f"STEP {n}", F("ExtraBold", 30), BLUEP)
STEP_NAMES = ["Blood test", "Assessment", "Video consult", "Health record", "Cardiologist"]
def tick_img(size, done, active, n):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    if done:
        d.ellipse((2, 2, size - 3, size - 3), fill=(46, 170, 105, 255))
        d.line([(size * .28, size * .52), (size * .44, size * .68), (size * .73, size * .36)], fill=(255, 255, 255, 255), width=int(size * .11), joint="curve")
    elif active:
        d.ellipse((2, 2, size - 3, size - 3), fill=BLUEP + (255,))
        d.text((size / 2, size / 2), str(n), font=F("Black", int(size * .5)), fill=(255, 255, 255, 255), anchor="mm")
    else:
        d.ellipse((2, 2, size - 3, size - 3), outline=(90, 104, 136, 255), width=4)
        d.text((size / 2, size / 2), str(n), font=F("Bold", int(size * .45)), fill=(120, 134, 166, 255), anchor="mm")
    return np.asarray(img).astype(np.float32) / 255
TICK = {(n, s): tick_img(56, s == "done", s == "active", n) for n in range(1, 6) for s in ("done", "active", "todo")}
LAB_ON = [text_img(s_, F("Bold", 25), WHITE, shadow=False) for s_ in STEP_NAMES]
LAB_OFF = [text_img(s_, F("SemiBold", 25), (120, 134, 166), shadow=False) for s_ in STEP_NAMES]
XS = [140 + k * 200 for k in range(5)]
def tracker(o, t, a):                         # 1-5 journey tracker along the top of the panel
    if a <= 0.003: return
    cur = sum(1 for s_ in STEP_T if t >= s_)       # 0 before step 1, 5 after step 5 starts
    allx = t >= CLOSE_T
    y = 92
    lay_a = a
    for k in range(4):                            # connecting line, filled up to the current step
        x0, x1 = XS[k] + 34, XS[k + 1] - 34
        o[y - 2:y + 2, x0:x1] = o[y - 2:y + 2, x0:x1] * (1 - 0.6 * lay_a) + np.array([70, 84, 114], np.float32) * 0.6 * lay_a
        if cur >= k + 2 or allx:
            u = 1.0 if (cur > k + 2 or allx) else ease((t - STEP_T[k + 1]) / 0.6)
            xe = int(x0 + (x1 - x0) * u)
            o[y - 3:y + 3, x0:xe] = o[y - 3:y + 3, x0:xe] * (1 - lay_a) + np.array([46, 170, 105], np.float32) * lay_a
    for k in range(5):
        n = k + 1
        st = "done" if (cur > n or allx) else ("active" if cur == n else "todo")
        sc = 1.0
        if st == "active": sc = 1.0 + 0.18 * ease((t - STEP_T[k]) / 0.4)
        put(o, TICK[(n, st)], XS[k], y, a, sc)
        put(o, (LAB_ON if st != "todo" else LAB_OFF)[k], XS[k], y + 52, a)

# ---------------------------------------------------------------- the explainer: six short chapters (source seconds)
SECTIONS = [(PIECES[0][0], PIECES[1][1]), (PIECES[2][0], PIECES[4][1]), (PIECES[5][0], PIECES[6][1]), (PIECES[7][0], PIECES[8][1]),
            (PIECES[9][0], PIECES[11][1]), (PIECES[12][0], PIECES[12][1]), (PIECES[13][0], PIECES[13][1]), (PIECES[14][0], PIECES[17][1] + 0.01)]
def sec_alpha(t, i, fin=0.45, fout=0.40):
    a, b = SECTIONS[i]; oa, ob = omap(a), omap(b); to = omap(t)
    if not (a <= t <= b + 1e-6): return 0.0, 0.0
    return ease((to - oa) / fin) * (1 - ease((to - (ob - fout)) / fout)), to - oa
def since(t, k): return omap(t) - omap(PIECES[k][0]) if t >= PIECES[k][0] else -1.0     # output seconds since piece k began

KICK = {i: pill(f"{i:02d} · {name}", F("ExtraBold", 30), (32, 84, 160)) for i, name in
        [(1, "WHAT IS A BIOMARKER?"), (2, "HOW RISK IS ASSESSED"), (3, "WHAT YOUR REPORT SHOWS"), (4, "AGE OR INDIVIDUAL?"),
         (5, "THE REAL GOAL"), (6, "YOUR HEART HISTORY")]}
TT = lambda s_, sz=58, col=WHITE: text_img(s_, F("ExtraBold", sz), col)
def pop(o, L, cx, cy, a, t_rel, t_in, d=0.5):
    if t_rel < t_in: return
    u = (t_rel - t_in) / d; put(o, L, cx, cy + (1 - ease(u)) * 18, a * ease(u * 1.3), 0.9 + 0.1 * back(u))
def row(o, items, cy, a, t_rel, gap=16):        # items: [(img, t_in)] centred as a row
    ws = [i.shape[1] for i, _ in items]; x = W / 2 - (sum(ws) - 20 * (len(ws) - 1) + gap * (len(ws) - 1)) / 2
    for (L, t_in), w_ in zip(items, ws):
        pop(o, L, x + w_ / 2, cy, a, t_rel, t_in); x += w_ - 20 + gap

H_EVERY = text_img("Every year:", F("ExtraBold", 54), GREY); H_40 = text_img("*40+*", F("Black", 170))
H_BT, H_DOC = chip("blood tests", REDP, size=46), chip("doctor visits", REDP, size=46)
H_Q = text_img("What do these tests ^really tell you?^", F("ExtraBold", 52))
B_EQ1, B_EQ2, B_EQ3 = TT("Biomarker", 62), text_img("=", F("Black", 70), GREY), TT("a ^blood test^", 58)
B_C = [chip("Every body is different"), chip("Specific to your biology", BLUEP), chip("Not a whole bunch of tests")]
A_NOT = text_img("Not just the *\"normal range\"*", F("ExtraBold", 52))
A_PARTS = [chip("Blood tests", size=36), chip("Exams", size=36), chip("History", size=36)]
A_PLUS = text_img("+", F("Black", 52), GREY)
A_TOTAL = pill("= your total heart burden", F("ExtraBold", 40), BLUEP, padx=30, pady=18)
ZONES = [("Low", (46, 170, 105)), ("Moderate", (232, 196, 40)), ("High", (235, 110, 40)), ("Very high", (220, 40, 48))]
ZONE_IMG = [pill(z, F("ExtraBold", 34), c, padx=22, pady=14) for z, c in ZONES]
R_PREV = [chip("Diet", size=36), chip("Exercise", size=36), chip("Sleep", size=36), chip("Next tests", size=36)]
R_SPEC = text_img("Specific to ^your biology^ — not generic", F("ExtraBold", 46))
I_AGE = text_img("Age-specific?", F("ExtraBold", 60), GREY); I_IND = text_img("^Individual-specific^", F("Black", 66))
I_COL = text_img("one picture of your ^cardiovascular health^", F("SemiBold", 40), (220, 228, 240))
def strike(L):
    o = L.copy(); h, w = o.shape[:2]; cv2.line(o, (14, h // 2 + 4), (w - 14, h // 2 + 4), (1.0, 0.30, 0.30, 1.0), 7, cv2.LINE_AA); return o
I_AGE_X = strike(I_AGE)
G_T1, G_T2 = TT("Not just", 56, GREY), TT("^where you stand^", 58)
G_HI = pill("HIGH RISK", F("Black", 46), (200, 40, 48), padx=32, pady=18); G_LO = pill("LOW RISK", F("Black", 46), (46, 170, 105), padx=32, pady=18)
def arrow_down(h=110):
    L = np.zeros((h + 20, 90, 4), np.float32)
    cv2.line(L, (45, 8), (45, h - 30), (1, 1, 1, 1), 12, cv2.LINE_AA)
    cv2.fillConvexPoly(L, np.array([[12, h - 44], [78, h - 44], [45, h + 6]], np.int32), (1, 1, 1, 1), cv2.LINE_AA)
    return L
ARROW = arrow_down()
Y_T = text_img("Your heart history ^travels with you^", F("ExtraBold", 50))
Y_C = [chip("Past results", size=38), chip("Prescriptions", size=38), chip("Every consult", size=38)]
Y_N = text_img("the cardiologist sees the ^whole story^", F("SemiBold", 40), (220, 228, 240))
C_1 = text_img("Know ^where you stand^", F("Black", 72)); C_2 = text_img("then bring your _risk down_", F("ExtraBold", 56))
C_3 = [chip("Individualized", size=44), chip("Personalized", size=44), chip("Not generic", BLUEP, size=44)]

def draw_panel(o, t):
    a, tr = sec_alpha(t, 0)                                   # hook
    if a:
        a1, dy = enter(tr, 0.1); put(o, H_EVERY, W / 2, 200 + dy, a * a1)
        pop(o, H_40, W / 2, 350, a, tr, 0.05, 0.6)
        pop(o, H_BT, W / 2 - 210, 530, a, tr, 2.1); pop(o, H_DOC, W / 2 + 210, 530, a, tr, 4.6)
        if tr >= 5.4: a2, dy = enter(tr, 5.4); put(o, H_Q, W / 2, 720 + dy, a * a2)
    a, tr = sec_alpha(t, 1)                                   # 01 biomarker
    if a:
        a1, dy = enter(tr, 0.1); put(o, KICK[1], W / 2, 90 + dy, a * a1)
        put_card(o, "blood", 380, 580, 260, 520, a, tr, 11.0, 0.5, 0.45)
        pop(o, B_EQ1, 760, 250, a, tr, 0.6); pop(o, B_EQ2, 760, 330, a, tr, 1.3); pop(o, B_EQ3, 760, 410, a, tr, 1.6)
        for k, (C, tk) in enumerate([(B_C[0], since(t, 3) + 0.0 if since(t, 3) >= 0 else 99), (B_C[1], 0), (B_C[2], 0)]):
            pass
        k3, k4 = since(t, 3), since(t, 4)
        if k3 >= 0: pop(o, B_C[0], 760, 560, a, k3, 0.1)
        if k4 >= 0: pop(o, B_C[1], 760, 660, a, k4, 0.8); pop(o, B_C[2], 760, 760, a, k4, 3.8)
    a, tr = sec_alpha(t, 2)                                   # 02 assessment
    if a:
        a1, dy = enter(tr, 0.1); put(o, KICK[2], W / 2, 90 + dy, a * a1)
        put_card(o, "gen", 760, 506, W / 2, 425, a, tr, 10.0, 0.5, 0.5, 0.06)
        pop(o, A_NOT, W / 2, 735, a * (1 - ease((since(t, 6) - 0.2) / 0.3) if since(t, 6) >= 0 else a), tr, 0.4)
        k6 = since(t, 6)
        if k6 >= 0:
            items = [(A_PARTS[0], 0.9), (A_PLUS, 1.1), (A_PARTS[1], 4.0), (A_PLUS, 4.2), (A_PARTS[2], 5.6)]
            row(o, items, 735, a, k6, gap=4)
            pop(o, A_TOTAL, W / 2, 835, a, k6, 1.8)
    a, tr = sec_alpha(t, 3)                                   # 03 report
    if a:
        a1, dy = enter(tr, 0.1); put(o, KICK[3], W / 2, 90 + dy, a * a1)
        put_card(o, "assess", 700, 436, W / 2, 400, a, tr, 17.0, 0.5, 0.5, 0.05)
        k8 = since(t, 8)
        zf = 1 - ease((k8 - 0.0) / 0.3) if k8 >= 0 else 1
        ws = [i.shape[1] - 20 for i in ZONE_IMG]; tot = sum(ws) + 16 * 3; x = W / 2 - tot / 2
        for k, (Z, wz) in enumerate(zip(ZONE_IMG, ws)):
            u = (tr - [3.5, 4.4, 5.1, 5.6][k]) / 0.4
            put(o, Z, x + wz / 2, 700, a * zf * (0.25 + 0.75 * ease(u * 1.3)), 0.92 + 0.08 * back(u) if u > 0 else 0.92); x += wz + 16
        if k8 >= 0:
            row(o, [(R_PREV[0], 0.9), (R_PREV[1], 1.2), (R_PREV[2], 1.5), (R_PREV[3], 1.8)], 700, a, k8)
            pop(o, R_SPEC, W / 2, 810, a, k8, 5.3)
    a, tr = sec_alpha(t, 4)                                   # 04 age or individual
    if a:
        a1, dy = enter(tr, 0.1); put(o, KICK[4], W / 2, 90 + dy, a * a1)
        put_card(o, "cv", 880, 495, W / 2, 400, a, tr, 13.0, 0.62, 0.5, 0.08)
        k10 = since(t, 10)
        pop(o, I_AGE_X if k10 >= 0.2 else I_AGE, W / 2, 715, a, tr, 0.3)
        if k10 >= 0: pop(o, I_IND, W / 2, 800, a, k10, 0.1)
    a, tr = sec_alpha(t, 5)                                   # 05 the goal
    if a:
        a1, dy = enter(tr, 0.1); put(o, KICK[5], W / 2, 90 + dy, a * a1)
        put_card(o, "cardio", 380, 470, 260, 470, a, tr, 6.0, 0.5, 0.4)
        pop(o, G_T1, 760, 230, a, tr, 0.3); pop(o, G_T2, 760, 300, a, tr, 1.6)
        pop(o, G_HI, 760, 420, a, tr, 3.6); u = ease((tr - 4.2) / 0.5); put(o, ARROW, 760, 540, a * u, 0.7 + 0.3 * u)
        pop(o, G_LO, 760, 670, a, tr, 4.7)
    a, tr = sec_alpha(t, 6)                                   # close
    if a:
        pop(o, C_1, W / 2, 330, a, tr, 0.1, 0.6)
        pop(o, C_2, W / 2, 460, a, tr, 2.1, 0.6)
        row(o, [(C_3[0], 4.2), (C_3[1], 5.9), (C_3[2], 7.6)], 650, a, tr)
    a, tr = sec_alpha(t, 7, fout=0.01)                        # finale: the 4 steps, while he explains labs / revenue / policy
    if a:
        a1, dy = enter(tr, 0.1); put(o, KICK_HOW, W / 2, 85 + dy, a * a1)
        for k, (cx, cy) in enumerate([(285, 315), (795, 315), (285, 650), (795, 650)]):
            t_in = 0.5 + 1.1 * k
            if tr >= t_in:
                u = (tr - t_in) / 0.55; put(o, STEP_CARDS[k], cx, cy + (1 - ease(u)) * 24, a * ease(u * 1.3), 0.92 + 0.08 * back(u))
        for k, L in enumerate(BANNERS):
            ks = since(t, 14 + k); ke = since(t, 15 + k) if k < 3 else -1
            if ks < 0 or ke >= 0.25: continue
            fo = 1 - ease(ke / 0.25) if ke >= 0 else 1
            a2, dy = enter(ks, 0.15); put(o, L, W / 2, 862 + dy, a * a2 * fo)

KICK_HOW = pill("HOW IT WORKS · 4 STEPS", F("ExtraBold", 30), (32, 84, 160))
IMG["video"] = sharpen(load("video_consult.webp"))
def step_card(n, key, title, fx=0.5, fy=0.4, crop=None):
    cw, chh, ih = 470, 315, 215
    src = IMG[key] if crop is None else IMG[key][crop[1]:crop[3], crop[0]:crop[2]]
    pic = card(src, cw, ih, fx, fy, 1.0, radius=26)[36:36 + ih, 36:36 + cw, :3]
    img = Image.new("RGBA", (cw + 60, chh + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    sh = Image.new("L", img.size, 0); ImageDraw.Draw(sh).rounded_rectangle((30, 40, 30 + cw, 40 + chh), 26, fill=140)
    img.putalpha(sh.filter(ImageFilter.GaussianBlur(14))); d = ImageDraw.Draw(img)
    d.rounded_rectangle((30, 30, 30 + cw, 30 + chh), 26, fill=(26, 36, 60, 255), outline=(70, 90, 130, 255), width=2)
    arr = np.asarray(img).astype(np.float32) / 255
    m = np.zeros((ih, cw), np.float32); mi = Image.new("L", (cw, ih + 30), 0); ImageDraw.Draw(mi).rounded_rectangle((0, 0, cw - 1, ih + 29), 26, fill=255)
    m = (np.asarray(mi).astype(np.float32) / 255)[:ih]
    arr[30:30 + ih, 30:30 + cw, :3] = arr[30:30 + ih, 30:30 + cw, :3] * (1 - m[..., None]) + pic * m[..., None]
    num = Image.new("RGBA", (64, 64), (0, 0, 0, 0)); dn = ImageDraw.Draw(num); dn.ellipse((0, 0, 63, 63), fill=BLUEP + (255,))
    dn.text((32, 32), str(n), font=F("Black", 36), fill=(255, 255, 255, 255), anchor="mm"); num = np.asarray(num).astype(np.float32) / 255
    al = num[..., 3:4]; arr[44:108, 44:108, :3] = arr[44:108, 44:108, :3] * (1 - al) + num[..., :3] * al; arr[44:108, 44:108, 3:4] = np.maximum(arr[44:108, 44:108, 3:4], al)
    T = text_img(title, F("ExtraBold", 34), shadow=False); th_, tw_ = T.shape[:2]
    y0 = 30 + ih + (chh - ih - th_) // 2 + 2; x0 = 30 + (cw - tw_) // 2; al = T[..., 3:4]
    arr[y0:y0 + th_, x0:x0 + tw_, :3] = arr[y0:y0 + th_, x0:x0 + tw_, :3] * (1 - al) + T[..., :3] * al
    return arr
STEP_CARDS = [step_card(1, "blood", "Blood collection at home", 0.5, 0.35), step_card(2, "gen", "Clinical assessment", 0.55, 0.45),
              step_card(3, "video", "Video consult with doctor", 0.6, 0.55), step_card(4, "record", "Digital health account", 0.3, 0.4, (0, 20, 985, 870))]
BANNERS = [text_img("Lab prices ^capped^ through partnerships", F("ExtraBold", 40)), text_img("^Affordable^ biomarkers for everyone", F("ExtraBold", 40)),
           text_img("You are ^not our revenue^", F("ExtraBold", 44)), text_img("^Population health^ · for policy makers", F("ExtraBold", 40))]

# ---------------------------------------------------------------- captions (source time, text)
CAPS = [(8.24, "\"40 plus, every year"), (11.55, "there's a problem of ^blood tests^,"), (14.0, "every time you have to go to the *doctor*.\""),
        (36.10, "There are advanced ^biomarkers^ —"), (37.55, "biomarkers are nothing but ^blood tests^."), (42.30, "Every individual body is ^different^."),
        (45.45, "For your body, your biology,"), (47.95, "there are ^specific blood tests^ we need —"), (50.20, "not a whole bunch of blood tests."),
        (98.10, "Assessment is not just a simple ^range^."), (116.55, "It's a ^cumulative burden^ assessment"), (120.30, "for your body,"),
        (121.30, "with the other examinations collected from you."),
        (128.05, "Your report shows which ^risk^ you're at:"), (130.85, "_green_ zone, yellow zone, *red zone*,"), (133.85, "very bright *red zone*."),
        (143.60, "Which ^preventive measures^ you need —"), (145.70, "in lifestyle: diet, exercise."), (148.90, "And it's not generic —"),
        (150.50, "it's ^specific to your body^, your biology."),
        (170.60, "\"So it's not age-specific —"), (173.10, "it's ^individual-specific^?\""), (175.70, "Yes, it is very ^individual^."),
        (177.80, "It's focused on the ^risk your body has^."), (188.95, "It's a ^collective^ view of your cardiovascular health."),
        (239.05, "The goal isn't just to see where you stand —"), (242.95, "it's to bring your risk down to _low risk_."),
        (309.20, "You know ^where you stand^ —"), (311.30, "and the goal is to bring your ^risk down^,"), (313.15, "^individualized^, personalized to you."),
        (316.75, "It is not generic."),
        (359.85, "We partnered with the labs"), (362.55, "so they ^cannot increase^ this price."), (366.10, "We give ^affordable^ biomarkers to everyone."),
        (372.95, "You are ^not our revenue^ —"), (375.85, "we're not making money out of you."), (382.15, "We're doing large ^population health^"), (384.20, "for ^policy makers^.")]
F_CAP = F("ExtraBold", 48)
CAP_IMGS = [text_img(c, F_CAP, stroke=5) for _, c in CAPS]
CAP_T = [omap(t) for t, _ in CAPS]

# ---------------------------------------------------------------- video frames: each piece decoded with 2 spare frames, 4-frame blends at cuts
def piece_frames(a, b, pad=2):
    s0 = max(0.0, a - pad / FPS); n = int(round((b - s0) * FPS)) + pad
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s0:.4f}", "-i", SRC, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    fs, last = [], None
    for _ in range(n):
        bb = dec.stdout.read(SW * SH * 3)
        last = np.frombuffer(bb, np.uint8).reshape(SH, SW, 3) if len(bb) == SW * SH * 3 else last
        fs.append(last)
    dec.stdout.close(); dec.wait()
    pre = int(round((a - s0) * FPS)); nb = int(round((b - a) * FPS))
    return fs[:pre], fs[pre:pre + nb], fs[pre + nb:]
def source_stream():
    data = [piece_frames(*PIECES[0])]
    for i, (a, b) in enumerate(PIECES):
        if i + 1 < len(PIECES): data.append(piece_frames(*PIECES[i + 1]))
        pre, body, post = data[i]; nxt = data[i + 1] if i + 1 < len(PIECES) else None
        for k, f in enumerate(body):
            f = f.astype(np.float32)
            if i and k < 2 and len(data[i - 1][2]) > k:
                u = ease((3 + k) / 5); f = data[i - 1][2][k].astype(np.float32) * (1 - u) + f * u
            jj = len(body) - 1 - k
            if nxt is not None and jj < 2 and len(nxt[0]) >= 2:
                u = ease((2 - jj) / 5); f = f * (1 - u) + nxt[0][1 - jj].astype(np.float32) * u
            yield a + k / FPS, f
        if i >= 1: data[i - 1] = None

def make_cta(text):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1))); f = F("SemiBold", 40); track = 6
    widths = [d.textlength(ch, font=f) for ch in text]; t_w = sum(widths) + track * (len(text) - 1)
    pw, ph, pad = int(t_w + 150), 110, 34
    img = Image.new("RGBA", (pw + 2 * pad, ph + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", img.size, 0); ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 8, pad + pw, pad + ph + 8), ph // 2, fill=110)
    img.putalpha(sh.filter(ImageFilter.GaussianBlur(14))); dr = ImageDraw.Draw(img)
    dr.rounded_rectangle((pad, pad, pad + pw, pad + ph), ph // 2, fill=(255, 255, 255, 255))
    x = pad + (pw - t_w) / 2; asc, desc = f.getmetrics(); y = pad + (ph - (asc + desc)) / 2 + 2
    for ch, wd in zip(text, widths):
        dr.text((x, y), ch, font=f, fill=(34, 36, 40, 255)); x += wd + track
    return np.asarray(img).astype(np.float32) / 255
CTA = make_cta("LEARN MORE")

# ---------------------------------------------------------------- render
PREVIEW = [float(v) for v in os.environ.get("PREVIEW", "").split(",") if v]     # output seconds
enc = None if PREVIEW else subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav, "-map", "0:v", "-map", "1:a", "-af", LN, "-ar", "48000", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
        "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT], stdin=subprocess.PIPE)
def emit(o, t_out):
    if PREVIEW:
        if any(abs(t_out - p) < 0.5 / FPS for p in PREVIEW):
            cv2.imwrite(os.path.join(TMP, f"pv_{t_out:05.2f}.png"), cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
    else: enc.stdin.write(np.clip(o, 0, 255).astype(np.uint8).tobytes())
n, last = 0, None
for ts, fr in source_stream():
    t_out = n / FPS
    if PREVIEW and not any(abs(t_out - p) < 0.5 / FPS for p in PREVIEW) and t_out < SPEECH - 0.1:
        n += 1; continue
    o = BG_SH.copy()
    o[VY:VY + VH] = cv2.resize(fr, (VW, VH), interpolation=cv2.INTER_CUBIC)
    o[VY - 1:VY] = o[VY - 1:VY] * 0.9 + 25; o[VY + VH:VY + VH + 1] = o[VY + VH:VY + VH + 1] * 0.9 + 25
    draw_panel(o, ts)
    ci = max([i for i, c in enumerate(CAP_T) if c <= t_out + 1e-6], default=None)
    if ci is not None:
        c0 = CAP_T[ci]; c1 = CAP_T[ci + 1] if ci + 1 < len(CAP_T) else SPEECH
        if t_out < min(c1, c0 + 3.2):
            u = ease((t_out - c0) / 0.10); put(o, CAP_IMGS[ci], W / 2, CAP_Y, 1.0, 0.94 + 0.06 * u)
    emit(o, t_out); last = o; n += 1
blur = cv2.GaussianBlur(last, (0, 0), 26) * 0.55
while n / FPS < TOTAL - 1e-6:                 # old-style end: soft blur in, white LEARN MORE pill
    u = n / FPS - SPEECH; mb = ease(u / CTA_XF); o = last * (1 - mb) + blur * mb
    put(o, CTA, W / 2, H / 2, ease((u - 0.1) / 0.3))
    emit(o, n / FPS); n += 1
if enc: enc.stdin.close(); enc.wait()
print("wrote", OUT, n, "frames", round(n / FPS, 2), "s")
