"""NAMAN GOSALIA FULL PODCAST 3 -> 90 s vertical "how AnginaX works" short, 1080x1920, 24 fps.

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
OUT = os.environ.get("OUT", os.path.join(HERE, "output", "journey90_9x16.mp4"))
W, H, FPS, SR = 1080, 1920, 24, 48000
SW, SH = 840, 472
VW, VH, VY = 1080, 607, 900
PANEL_H = 880
CAP_Y = 1600
fr_ = lambda t: round(t * FPS) / FPS

# ---------------------------------------------------------------- the cut (source seconds), snapped to quiet + trimmed
CUT = [(8.24, 9.45), (10.88, 16.40),                           # Payal: 40 plus, every year blood tests, every time the doctor
       (64.55, 67.00), (73.10, 77.20),                          # 1 lab at your home, they come and take the blood
       (83.80, 88.80), (128.05, 135.12), (165.00, 168.35),      # 2 result -> AnginaX care team; risk zones; individual plan
       (215.05, 219.98), (226.40, 228.40), (232.50, 238.62), (239.05, 245.40),   # 3 video consult, choose doctor, goal
       (249.55, 254.98), (260.70, 266.12), (267.05, 270.62),    # 4 digital health record, free, your data anywhere
       (274.35, 278.98), (289.80, 295.52), (296.35, 299.25),    # 5 cardiologist sees the history
       (301.25, 305.92), (307.40, 310.78)]                     # close (Payal's "okay" lifted out)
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
    while y > a + 0.3 and db(y) < thr: y -= 0.01
    return max(a, x - 0.07), min(b, y + 0.09)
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
CTA_XF, CTA_HOLD = 0.45, 2.4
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
IMG["record"] = load("health_record.png")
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

# ---------------------------------------------------------------- the explainer, section by section (source seconds)
STEP_T = [PIECES[2][0], PIECES[4][0], PIECES[7][0], PIECES[11][0], PIECES[14][0]]
CLOSE_T = PIECES[17][0]
CLOSE_END = PIECES[18][1]
SECTIONS = [(PIECES[0][0], PIECES[1][1]), (PIECES[2][0], PIECES[3][1]), (PIECES[4][0], PIECES[6][1]),
            (PIECES[7][0], PIECES[10][1]), (PIECES[11][0], PIECES[13][1]), (PIECES[14][0], PIECES[16][1]), (PIECES[17][0], CLOSE_END + 0.01)]
def sec_alpha(t, i, fin=0.45, fout=0.40):
    a, b = SECTIONS[i]; oa, ob = omap(a), omap(b); to = omap(t)
    if not (a <= t <= b + 1e-6): return 0.0, 0.0
    return ease((to - oa) / fin) * (1 - ease((to - (ob - fout)) / fout)), to - oa

T_HOOK1 = text_img("Every year:", F("ExtraBold", 54), GREY)
T_40 = text_img("*40+*", F("Black", 170))
C_BT, C_DOC = chip("blood tests", REDP, size=46), chip("doctor visits", REDP, size=46)
T_SIMPLE = text_img("Here's the ^simpler way^", F("ExtraBold", 60))
T_5 = text_img("5 steps · from home", F("SemiBold", 40), GREY)

def right_col(o, t_rel, a, n, title_lines, chips):     # STEP n / title / chips, right of a portrait card
    x = 760
    a1, dy = enter(t_rel, 0.15); put(o, STEP_PILL[n], x, 235 + dy, a * a1)
    for k, L in enumerate(title_lines):
        a2, dy = enter(t_rel, 0.30 + 0.12 * k); put(o, L, x, 315 + 70 * k + dy, a * a2)
    y0 = 315 + 70 * len(title_lines) + 70
    for k, (t_in, C) in enumerate(chips):
        if t_rel < t_in: continue
        u = (t_rel - t_in) / 0.5; put(o, C, x, y0 + 92 * k + (1 - ease(u)) * 20, a * ease(u * 1.3), 0.9 + 0.1 * back(u))
STEP_PILL = {n: step_pill(n) for n in range(1, 6)}
TT = lambda s_, sz=58: text_img(s_, F("ExtraBold", sz))
S1_T = [TT("Blood test"), TT("^at home^")]
S1_C = [chip("Leading labs of India"), chip("They come to you"), chip("15 advanced biomarkers", BLUEP)]
S2_T = TT("Clinical assessment", 62)
S2_C = chip("AnginaX care team · Mumbai")
ZONES = [("Low", (46, 170, 105)), ("Moderate", (232, 196, 40)), ("High", (235, 110, 40)), ("Very high", (220, 40, 48))]
ZONE_IMG = [pill(z, F("ExtraBold", 34), c, padx=22, pady=14) for z, c in ZONES]
S2_PLAN = text_img("Your ^individualized plan^", F("ExtraBold", 54))
S2_PC = [chip("Diet", size=34), chip("Exercise", size=34), chip("Sleep", size=34), chip("Next tests", size=34)]
S3_T = [TT("Doctor's"), TT("^video consult^")]
S3_C = [chip("At your home"), chip("5 minutes", BLUEP), chip("Choose your doctor")]
S3_GOAL = text_img("The goal:", F("ExtraBold", 52), GREY)
S3_HI, S3_LO = pill("HIGH RISK", F("Black", 46), (200, 40, 48), padx=32, pady=18), pill("LOW RISK", F("Black", 46), (46, 170, 105), padx=32, pady=18)
S4_T = text_img("Digital ^health record^", F("ExtraBold", 62))
S4_C = [chip("Lifetime free", (46, 150, 95), size=38), chip("Your heart data · anywhere", size=38)]
S5_T = [TT("Cardiologist"), TT("^if needed^")]
S5_C = [chip("High risk → specialist", REDP), chip("Sees your full history"), chip("Prescriptions on record")]
CL_C = [chip("At home", size=58), chip("From your phone", size=58), chip("5 minutes", BLUEP, size=58)]
CL_T = text_img("Know ^where you stand^", F("Black", 76))

def arrow_down(h=150):
    L = np.zeros((h + 20, 90, 4), np.float32)
    cv2.line(L, (45, 8), (45, h - 30), (1, 1, 1, 1), 12, cv2.LINE_AA)
    cv2.fillConvexPoly(L, np.array([[12, h - 44], [78, h - 44], [45, h + 6]], np.int32), (1, 1, 1, 1), cv2.LINE_AA)
    return L
ARROW = arrow_down(110)

def draw_panel(o, t):
    tr_a = 0.0
    # hook (Payal): 40+ ... every year, blood tests and doctor visits
    a, tr = sec_alpha(t, 0)
    if a:
        a1, dy = enter(tr, 0.10); put(o, T_HOOK1, W / 2, 230 + dy, a * a1)
        u = (tr - 0.05) / 0.6; put(o, T_40, W / 2, 380, a * ease(u * 1.3), 0.85 + 0.15 * back(u))
        for k, (C, t_in) in enumerate([(C_BT, 2.1), (C_DOC, 4.6)]):
            if tr >= t_in:
                u = (tr - t_in) / 0.5; put(o, C, W / 2 + (k * 2 - 1) * 210, 560, a * ease(u * 1.3), 0.9 + 0.1 * back(u))
        if tr >= 5.6:
            a2, dy = enter(tr, 5.6); put(o, T_SIMPLE, W / 2, 720 + dy, a * a2); put(o, T_5, W / 2, 800 + dy, a * a2)
    # step 1: blood test at home
    a, tr = sec_alpha(t, 1); tr_a = max(tr_a, a)
    if a:
        put_card(o, "blood", 400, 612, 270, 540, a, tr, 7.0, 0.5, 0.45)
        right_col(o, tr, a, 1, S1_T, [(1.6, S1_C[0]), (2.6, S1_C[1]), (4.2, S1_C[2])])
    # step 2: assessment -> risk zones -> individual plan
    a, tr = sec_alpha(t, 2); tr_a = max(tr_a, a)
    if a:
        a1, dy = enter(tr, 0.15); put(o, STEP_PILL[2], W / 2, 205 + dy, a * a1); put(o, S2_T, W / 2, 275 + dy, a * a1)
        put_card(o, "assess", 700, 436, W / 2, 530, a, tr, 15.0, 0.5, 0.5, 0.05)
        if tr >= 2.6 and t < PIECES[5][0]:
            u = (tr - 2.6) / 0.5; put(o, S2_C, W / 2, 830, a * ease(u * 1.3) * (1 - ease((tr - 4.6) / 0.3)))
        if t >= PIECES[5][0] and t < PIECES[6][0]:
            zt = t - PIECES[5][0]
            ws = [i.shape[1] - 20 for i in ZONE_IMG]; tot = sum(ws) + 16 * 3; x = W / 2 - tot / 2
            for k, (Z, wz) in enumerate(zip(ZONE_IMG, ws)):
                t_in = [3.5, 4.4, 5.1, 5.6][k]; u = (zt - t_in) / 0.4
                put(o, Z, x + wz / 2, 835, a * (0.25 + 0.75 * ease(u * 1.3)), 0.92 + 0.08 * back(u) if u > 0 else 0.92)
                x += wz + 16
        if t >= PIECES[6][0]:
            zt = t - PIECES[6][0]
            a2, dy = enter(zt, 0.0); put(o, S2_PLAN, W / 2, 792 + dy, a * a2)
            ws = [i.shape[1] - 20 for i in S2_PC]; tot = sum(ws) + 14 * 3; x = W / 2 - tot / 2
            for k, (Cc, wz) in enumerate(zip(S2_PC, ws)):
                u = (zt - 0.5 - 0.35 * k) / 0.45; put(o, Cc, x + wz / 2, 860, a * ease(u * 1.3)); x += wz + 14
    # step 3: video consult, then the goal: high -> low risk
    a, tr = sec_alpha(t, 3); tr_a = max(tr_a, a)
    if a:
        goal = t >= PIECES[10][0]
        g_u = ease((t - PIECES[10][0]) / 0.5) if goal else 0
        put_card(o, "video", 400, 602, 270, 540, a, tr, 19.0, 0.5, 0.5)
        right_col(o, tr, a * (1 - g_u), 3, S3_T, [(0.9, S3_C[0]), (3.2, S3_C[1]), (5.3, S3_C[2])])
        if goal:
            gt = t - PIECES[10][0]
            a2, dy = enter(gt, 0.2); put(o, S3_GOAL, 760, 260 + dy, a * a2)
            put(o, S3_HI, 760, 370, a * ease((gt - 0.5) / 0.4))
            u = ease((gt - 3.4) / 0.6); put(o, ARROW, 760, 500, a * u, 0.7 + 0.3 * u)
            u = (gt - 3.9) / 0.5; put(o, S3_LO, 760, 640, a * ease(u * 1.3), 0.85 + 0.15 * back(u))
    # step 4: digital health record
    a, tr = sec_alpha(t, 4); tr_a = max(tr_a, a)
    if a:
        a1, dy = enter(tr, 0.15); put(o, STEP_PILL[4], W / 2, 205 + dy, a * a1); put(o, S4_T, W / 2, 275 + dy, a * a1)
        put_card(o, "record", 900, 484, W / 2, 572, a, tr, 12.0, 0.42, 0.45, 0.10)
        for k, t_s in enumerate([PIECES[12][0] + 0.9, PIECES[13][0] + 0.3]):
            if t >= t_s:
                ws = [c.shape[1] for c in S4_C]; x0 = W / 2 - (sum(ws) - 20) / 2; cx = x0 + sum(ws[:k]) + ws[k] / 2 - 10 * k
                u = (t - t_s) / 0.5; put(o, S4_C[k], cx, 858, a * ease(u * 1.3), 0.9 + 0.1 * back(u))
    # step 5: cardiologist if needed
    a, tr = sec_alpha(t, 5); tr_a = max(tr_a, a)
    if a:
        put_card(o, "cardio", 420, 560, 270, 540, a, tr, 12.0, 0.5, 0.4)
        right_col(o, tr, a, 5, S5_T, [(0.6, S5_C[0]), (5.4, S5_C[1]), (11.0, S5_C[2])])
    # close: at home, from your phone, 5 minutes -> know where you stand
    a, tr = sec_alpha(t, 6, fout=0.01); tr_a = max(tr_a, a)
    if a:
        for k, (C, t_in) in enumerate([(CL_C[0], 1.3), (CL_C[1], 3.1), (CL_C[2], 4.85)]):
            u = (tr - t_in) / 0.5
            if u > 0: put(o, C, W / 2, 290 + 125 * k + (1 - ease(u)) * 20, a * ease(u * 1.3), 0.9 + 0.1 * back(u))
        u = (tr - 6.45) / 0.6
        if u > 0: put(o, CL_T, W / 2, 720, a * ease(u * 1.3), 0.85 + 0.15 * back(u))
    tracker(o, t, tr_a)

# ---------------------------------------------------------------- captions (source time, text)
CAPS = [(8.24, "\"40 plus, every year"), (11.55, "there's a problem of ^blood tests^,"), (14.0, "every time you have to go to the *doctor*.\""),
        (64.55, "At your home, you order a ^lab^."), (73.10, "They come to your ^home^,"), (75.35, "and take the ^blood^ from you."),
        (83.80, "When the blood test result comes,"), (85.76, "it goes to ^AnginaX^ —"), (87.14, "a clinical care team in Mumbai."),
        (128.05, "Your report shows your ^risk^:"), (130.85, "_green_ zone, yellow zone, *red zone*,"), (133.85, "very bright *red zone*."),
        (165.00, "An ^individualized treatment plan^."),
        (215.05, "A ^video consultation^"), (217.95, "at your home, in ^5 minutes^."), (226.40, "You can ^choose your doctor^."),
        (232.50, "They assess your ^cardiovascular health^,"), (235.05, "consult, and prescribe if you need."),
        (239.05, "The goal isn't just to see where you stand —"), (242.95, "it's to bring your risk down to _low risk_."),
        (249.60, "Fourth: a ^digital health record^."), (260.70, "There's no price for it — _lifetime free_."), (264.62, "It's your ^heart data^."),
        (267.05, "Take that report ^anywhere you go^."),
        (274.35, "If you're at *high risk*"), (275.45, "and need a ^cardiologist^,"), (289.80, "that cardiologist can see"),
        (292.05, "what happened ^previously^,"), (296.35, "what prescription was given —"), (297.50, "your ^longitudinal risk governance^."),
        (301.25, "^Prevention^ — at your home,"), (304.70, "from your phone,"), (307.40, "in ^5 minutes^ you're done."), (309.15, "You know ^where you stand^.")]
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
