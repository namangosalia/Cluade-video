"""My movie 66_2 -> vertical explainer short, 1080x1920, 24 fps.

Naman's brief:
  - the built landscape video stays exactly as it is: whole frame, never zoomed or cropped (scaled to 1080 wide)
  - the space above it carries explainer graphics, the space below it small captions (style cues from the reference
    short: a visual panel over the speaker, big numbers, labels, a quote bubble, article cards)
  - opening, while Payal asks why young people are facing heart attacks: the real news headlines flow up and away
  - the cartoon heart animation (15.7-19.7 s) is replaced by the anatomy heart clip, over "condition of their heart,
    their heart health, their cardiovascular health"
  - cut: "young" in "one third of the young population", the repeated "one third of the population", "haina", "woh"
"""
import json, math, os, subprocess, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
SRC, BROLL = os.path.join(RAW, "main.mp4"), os.path.join(RAW, "broll_heart.mp4")
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
OUT = os.path.join(HERE, "output", "movie66_2_explainer_9x16.mp4")
W, H, FPS, SR = 1080, 1920, 24, 48000
SW, SH = 1280, 720
VW, VH, VY = 1080, 608, 900               # the landscape video: full frame, 1080 wide, top edge at y=900
PANEL_H = 880                             # explainer area above the video
CAP_Y = 1590                              # captions under the video
BROLL_T = (15.10, 19.708)                 # source seconds covered by the anatomy heart clip
REMOVE = [(44.12, 44.33),                 # "young" (one third of the young population)
          (52.20, 54.00),                 # "haina, woh"
          (55.60, 57.40)]                 # repeated "one third of the population"
DUR = 72.64
fr_ = lambda t: round(t * FPS) / FPS
REMOVE = [(fr_(a), fr_(b)) for a, b in REMOVE]
PIECES, t = [], 0.0
for a, b in REMOVE:
    PIECES.append((t, a)); t = b
PIECES.append((t, fr_(DUR)))
def omap(t):                               # source time -> output time
    return t - sum(min(max(t - a, 0), b - a) for a, b in REMOVE)
TOTAL = omap(fr_(DUR))
print("pieces", PIECES, "total", round(TOTAL, 2))

# ---------------------------------------------------------------- audio
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
A = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768
segs, r = [], int(0.010 * SR)
for a, b in PIECES:
    s = A[int(round(a * SR)):int(round(a * SR)) + int(round((b - a) * SR))].copy()
    s[:r] *= np.linspace(0, 1, r)[:, None]; s[-r:] *= np.linspace(1, 0, r)[:, None]; segs.append(s)
mix = np.concatenate(segs)
wav = os.path.join(TMP, "mix.wav")
with wave.open(wav, "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
lu = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", "loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
j = json.loads(lu[lu.rindex("{"):lu.rindex("}") + 1])
LN = (f"loudnorm=I=-14:TP=-1:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")

# ---------------------------------------------------------------- drawing helpers
INTER = "/usr/share/fonts/opentype/inter/"
F = lambda w, s: ImageFont.truetype(INTER + f"Inter-{w}.otf", s)
WHITE, RED, BLUE, GREY, INK = (255, 255, 255), (255, 76, 76), (86, 172, 255), (160, 172, 196), (16, 20, 30)
def ease(v):
    v = min(max(v, 0.0), 1.0); return v * v * (3 - 2 * v)
def back(v):                               # ease-out with a little overshoot
    v = min(max(v, 0.0), 1.0); c = 1.6; return 1 + (c + 1) * (v - 1) ** 3 + c * (v - 1) ** 2
def words(text, base=WHITE):               # *red*  _blue_
    out, cur = [], base
    for tok in text.split(" "):
        if tok.startswith("*"): cur = RED
        if tok.startswith("_"): cur = BLUE
        w = tok.replace("*", "").replace("_", "")
        out.append((w, cur))
        if tok.rstrip(",.?!\"'").endswith(("*", "_")): cur = base
    return out
def text_img(text, font, base=WHITE, stroke=0, stroke_col=(0, 0, 0), shadow=True, track=0):
    ws = words(text, base); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); sp = d0.textlength(" ", font=font)
    lens = [d0.textlength(w, font=font) + track * len(w) for w, _ in ws]
    tw = int(sum(lens) + sp * (len(ws) - 1)) + 2 * stroke + 30; asc, desc = font.getmetrics(); th = asc + desc + 2 * stroke + 30
    img = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = 15 + stroke
    for (w, col), L in zip(ws, lens):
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
def box(text_lines, fill=(255, 255, 255), radius=34, pad=(48, 34), tail=None):
    imgs = [text_img(t, f, c, shadow=False) for t, f, c in text_lines]
    w = max(i.shape[1] for i in imgs) - 30 + 2 * pad[0]; h = sum(i.shape[0] - 30 for i in imgs) + 2 * pad[1]
    th = 46 if tail else 0
    img = Image.new("RGBA", (w, h + th), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=fill + (255,))
    if tail: d.polygon([(w * 0.30, h - 2), (w * 0.30 + 70, h - 2), (w * 0.24, h + th)], fill=fill + (255,))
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
def enter(t, t0, d=0.35):                  # alpha and upward slide for an element appearing at t0
    u = ease((t - t0) / d); return u, (1 - u) * 34

# ---------------------------------------------------------------- background
yy = np.linspace(0, 1, H)[:, None]
BG = np.zeros((H, W, 3), np.float32)
top, mid = np.array([9, 13, 22], np.float32), np.array([20, 28, 46], np.float32)
g = np.exp(-((yy - 0.27) / 0.30) ** 2)
BG[:] = (top * (1 - g) + mid * g)[:, None, :]
xx = np.linspace(-1, 1, W)[None, :]
glow = np.exp(-(xx ** 2) / 0.35 - ((yy - 0.25) / 0.16) ** 2)[..., None]
BG += glow * np.array([60, 18, 22], np.float32) * 0.55
VSHADOW = np.zeros((H, W), np.float32); VSHADOW[VY - 6:VY + VH + 14, 8:W - 8] = 1
VSHADOW = cv2.GaussianBlur(VSHADOW, (0, 0), 16) * 0.65

# ---------------------------------------------------------------- news cards (opening)
CARDS = []
for i in range(8):
    c = Image.open(os.path.join(TMP, "cards", f"c{i}.png")).convert("RGBA")
    c = c.resize((860, int(c.height * 860 / c.width)), Image.LANCZOS)
    arr = np.asarray(c).astype(np.float32) / 255
    a = cv2.erode(arr[..., 3], np.ones((5, 5), np.uint8)); arr[..., 3] = cv2.GaussianBlur(a, (0, 0), 0.8)
    pad = 40; big = np.zeros((arr.shape[0] + 2 * pad, arr.shape[1] + 2 * pad, 4), np.float32)
    sh = np.zeros(big.shape[:2], np.float32); sh[pad + 10:pad + 10 + arr.shape[0], pad:pad + arr.shape[1]] = arr[..., 3]
    sh = cv2.GaussianBlur(sh, (0, 0), 14) * 0.6; big[..., 3] = sh
    sub = big[pad:pad + arr.shape[0], pad:pad + arr.shape[1]]; al = arr[..., 3:4]
    sub[..., :3] = arr[..., :3] * al + sub[..., :3] * (1 - al); sub[..., 3] = al[..., 0] + sub[..., 3] * (1 - al[..., 0])
    CARDS.append(big)
ORDER = [0, 3, 4, 1, 5, 2, 6, 7]           # actor deaths and the strongest lines early, "Young hearts can fail too" last
NEWS_HDR = pill("IN THE NEWS", F("ExtraBold", 30), (200, 40, 48))
PANEL_MASK = np.ones((PANEL_H, 1), np.float32)
PANEL_MASK[:150] = np.linspace(0, 1, 150)[:, None] ** 1.5
PANEL_MASK[-120:] = np.linspace(1, 0, 120)[:, None] ** 1.2
def news_panel(o, t, t_end):
    cv = np.zeros((PANEL_H, W, 3), np.float32); ca = np.zeros((PANEL_H, W, 1), np.float32)
    D, gap = 3.2, 0.62
    for n, ci in enumerate(ORDER):
        u = (t - (0.05 + n * gap)) / D
        if not (0 <= u <= 1.05): continue
        y = 980 - u * 1180; x = W / 2 + (40 if n % 2 else -40) * math.sin(u * math.pi * 0.9)
        rot = (3.2 if n % 2 else -3.2) * (1 - u) + (-1.0 if n % 2 else 1.0) * u
        sc = 0.80 + 0.18 * ease(u * 1.4)
        L = CARDS[ci]; tmp = np.zeros((PANEL_H, W, 3), np.float32); ta = np.zeros((PANEL_H, W, 1), np.float32)
        lay = np.dstack([tmp, ta])
        put_rgba(lay, L, x, y, sc, rot)
        al = lay[..., 3:4]; cv = cv * (1 - al) + lay[..., :3] * al; ca = ca * (1 - al) + al
    fade = 1 - ease((t - (t_end - 0.35)) / 0.35)
    al = ca * PANEL_MASK[..., None] * fade
    o[:PANEL_H] = o[:PANEL_H] * (1 - al) + cv * 255 * al / np.maximum(ca, 1e-4) * (ca > 0)
    a, dy = enter(t, 0.1)
    put(o, NEWS_HDR, W / 2, 150 + dy, a * fade)
def put_rgba(lay, L, cx, cy, scale, rot):   # composite RGBA onto an RGBA layer (straight alpha)
    h, w = L.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
    c, s = abs(M[0, 0]), abs(M[0, 1]); nw, nh = int(w * c + h * s) + 2, int(w * s + h * c) + 2
    M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
    L = cv2.warpAffine(L, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    x0, y0 = int(cx - nw / 2), int(cy - nh / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(lay.shape[1], x0 + nw), min(lay.shape[0], y0 + nh)
    if xa >= xb or ya >= yb: return
    l = L[ya - y0:yb - y0, xa - x0:xb - x0]; al = l[..., 3:4]; dst = lay[ya:yb, xa:xb]
    dst[..., :3] = l[..., :3] * al + dst[..., :3] * (1 - al); dst[..., 3:4] = al + dst[..., 3:4] * (1 - al)

# ---------------------------------------------------------------- explainer panels (times in source seconds)
FB, FXB, FBD, FSB, FM = F("Black", 92), F("ExtraBold", 64), F("Bold", 54), F("SemiBold", 40), F("Medium", 34)
LBL = lambda s, col=(200, 40, 48): pill(s, F("ExtraBold", 30), col)
def X_mark(size=58, col=RED):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.ellipse((0, 0, size - 1, size - 1), fill=col + (255,)); m = size * 0.30
    d.line((m, m, size - m, size - m), fill=(255, 255, 255, 255), width=7); d.line((m, size - m, size - m, m), fill=(255, 255, 255, 255), width=7)
    return np.asarray(img).astype(np.float32) / 255
def person(col, s=1.0):
    img = Image.new("RGBA", (int(120 * s), int(190 * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.ellipse((30 * s, 0, 90 * s, 60 * s), fill=col + (255,)); d.rounded_rectangle((8 * s, 70 * s, 112 * s, 190 * s), int(40 * s), fill=col + (255,))
    return np.asarray(img).astype(np.float32) / 255
def stamp(text):
    f = F("Black", 96); t = text_img(text, f, RED, shadow=False, track=8); h, w = t.shape[:2]
    img = Image.new("RGBA", (w + 40, h + 10), (0, 0, 0, 0)); ImageDraw.Draw(img).rounded_rectangle((6, 6, w + 33, h + 3), 18, outline=RED + (255,), width=10)
    b = np.asarray(img).astype(np.float32) / 255; al = t[..., 3:4]
    b[5:5 + h, 20:20 + w] = b[5:5 + h, 20:20 + w] * (1 - al) + t * al
    return b

PANELS = []                                # (t0, t1, [elements]); element = (t_in, image, cx, cy, kind)
def P(t0, t1, *els): PANELS.append((t0, t1, list(els)))
P(6.40, 11.30,
  (6.50, LBL("COMMON BELIEF", (70, 82, 110)), W / 2, 230, "slide"),
  (7.70, text_img("Only *old people*", FXB), W / 2, 380, "slide"),
  (9.30, text_img("get heart attacks", FXB), W / 2, 470, "slide"),
  (10.22, stamp("MYTH"), W / 2, 640, "stamp"))
P(11.30, 19.60,
  (11.45, LBL("THE GAP"), W / 2, 220, "slide"),
  (13.55, text_img("Young people are", FBD), W / 2, 340, "slide"),
  (14.25, text_img("*UNAWARE*", F("Black", 120)), W / 2, 460, "pop"),
  (15.10, text_img("of their heart's condition", FSB, GREY), W / 2, 575, "slide"),
  (16.70, pill("Heart health ?", F("Bold", 38), (32, 84, 150)), W / 2, 690, "pop"),
  (18.45, pill("Cardiovascular health ?", F("Bold", 38), (32, 84, 150)), W / 2, 780, "pop"))
P(19.60, 22.85,
  (19.62, LBL("AGE GROUP", (70, 82, 110)), W / 2, 260, "slide"),
  (19.95, text_img("*25 – 45*", F("Black", 190)), W / 2, 460, "pop"),
  (21.15, text_img("YEARS OLD", F("ExtraBold", 58), GREY, track=6), W / 2, 625, "slide"))
P(22.85, 26.45,
  (22.95, text_img("They don't see the need", FBD), W / 2, 360, "slide"),
  (24.50, text_img("to sign up for", FSB, GREY), W / 2, 450, "slide"),
  (25.40, text_img("_PREVENTION_", F("Black", 116)), W / 2, 570, "pop"))
P(26.45, 30.95,
  (26.55, box([("\u201cI am young,", F("ExtraBold", 66), INK), ("mujhe kuch nahi hoga.\u201d", F("ExtraBold", 66), INK)], tail=True), W / 2, 430, "pop"),
  (27.80, text_img("the usual mindset", FSB, GREY), W / 2, 690, "slide"))
NP, NS = text_img("No pain", F("Black", 96)), text_img("No symptoms", F("Black", 96))
P(30.95, 34.25,
  (31.10, LBL("WHY THEY SKIP CHECK-UPS", (70, 82, 110)), W / 2, 260, "slide"),
  (32.70, NP, 250 + NP.shape[1] / 2, 420, "slide"), (32.70, X_mark(76), 200, 422, "pop"),
  (33.36, NS, 250 + NS.shape[1] / 2, 560, "slide"), (33.36, X_mark(76), 200, 562, "pop"))
TL = (34.25, 43.10)                        # the 25 -> 45 timeline, drawn live
P(43.10, 57.40,
  (43.25, text_img("*1 in 3*", F("Black", 170)), W / 2, 270, "pop"),
  (44.20, None, 0, 0, "people"),
  (45.85, text_img("STEMI patients in India", FBD), W / 2, 590, "slide"),
  (47.75, pill("STEMI = severe heart attack", F("Bold", 36), (200, 40, 48)), W / 2, 690, "pop"),
  (50.20, pill("major coronary artery block", F("Bold", 36), (70, 82, 110)), W / 2, 770, "pop"),
  (54.15, text_img("were *under 50*", F("Black", 78)), W / 2, 590, "swap"))
RISE = (57.40, 66.60)
P(66.60, DUR,
  (67.40, text_img("Young people don't know", FBD), W / 2, 330, "slide"),
  (69.80, text_img("their _heart health_", FXB), W / 2, 420, "slide"),
  (71.00, text_img("Where do they stand?", F("Black", 84)), W / 2, 590, "pop"))
PERSON_G, PERSON_R = person((96, 110, 140)), person(RED)
# the 1-in-3 panel: "STEMI patients in India" gives way to "were under 50" at 54.15
def stat_fix():
    for idx, (t0, t1, els) in enumerate(PANELS):
        if t0 == 43.10:
            new = []
            for e in els:
                if e[4] == "slide" and e[0] == 45.85:
                    new.append((e[0], e[1], e[2], e[3], "slide_until", 54.15))
                elif e[4] == "swap":
                    new.append((e[0], e[1], e[2], e[3], "slide"))
                else:
                    new.append(e)
            PANELS[idx] = (t0, t1, new)
stat_fix()
def draw_panel(o, t):
    for t0, t1, els in PANELS:
        if not (t0 <= t < t1): continue
        fade = 1 - ease((t - (t1 - 0.30)) / 0.30)
        for e in els:
            t_in, img, cx, cy, kind = e[:5]
            if t < t_in: continue
            if kind == "people":
                for k in range(3):
                    uk = ease((t - t_in - k * 0.15) / 0.35)
                    put(o, PERSON_R if k == 2 else PERSON_G, W / 2 + (k - 1) * 150, 445 + (1 - uk) * 30, uk * fade)
                continue
            a, dy = enter(t, t_in); f2 = fade
            if kind == "slide_until":
                f2 = fade * (1 - ease((t - e[5]) / 0.2))
                kind = "slide"
            if kind == "pop":
                u = (t - t_in) / 0.35; put(o, img, cx, cy, ease(u * 1.5) * f2, 0.6 + 0.4 * back(u))
            elif kind == "stamp":
                u = (t - t_in) / 0.22; put(o, img, cx, cy, ease(u * 2) * f2, 1.0 + 0.8 * (1 - ease(u)), -8)
            else:
                put(o, img, cx, cy + dy, a * f2)

# timeline panel (34.25 - 43.10): heart attack at 45 ... disease began at 25 ... doesn't happen suddenly
TL_T1 = text_img("Heart attack at *45* ?", F("Black", 74))
TL_SUD = text_img("It doesn't happen *suddenly*", F("ExtraBold", 54))
TL_25L, TL_45L = text_img("AGE 25", F("ExtraBold", 40), GREY), text_img("AGE 45", F("ExtraBold", 40), GREY)
TL_25T, TL_45T = text_img("disease begins", F("Bold", 38), (255, 190, 110)), text_img("heart attack", F("Bold", 38), RED)
TL_MID = text_img("20 silent years of build-up", F("SemiBold", 36), GREY)
def draw_timeline(o, t):
    t0, t1 = TL
    if not (t0 <= t < t1): return
    fade = 1 - ease((t - (t1 - 0.30)) / 0.30)
    a, dy = enter(t, 34.40); put(o, TL_T1, W / 2, 250 + dy, a * fade)
    xa, xb, y = 200, 880, 520
    u_ax = ease((t - 34.9) / 0.6)
    if u_ax > 0:
        x1 = int(xa + (xb - xa) * u_ax)
        o[y - 3:y + 3, xa:x1] = o[y - 3:y + 3, xa:x1] * (1 - 0.5 * fade) + np.array(GREY, np.float32) * 0.5 * fade
    u_fill = ease((t - 39.6) / 2.0)
    if u_fill > 0:                         # build-up bar from 25 to 45, amber -> red
        x1 = int(xa + (xb - xa) * u_fill)
        grad = np.linspace(0, 1, xb - xa)[None, :x1 - xa, None]
        col = np.array([255, 190, 110], np.float32) * (1 - grad) + np.array(RED, np.float32) * grad
        o[y - 9:y + 9, xa:x1] = o[y - 9:y + 9, xa:x1] * (1 - fade) + col * fade
        a2, dy2 = enter(t, 40.2); put(o, TL_MID, W / 2, y + 150 + dy2, a2 * fade)
    for (age_t, x, lab, txt) in [(35.30, xb, TL_45L, TL_45T), (39.58, xa, TL_25L, TL_25T)]:
        if t < age_t: continue
        u = (t - age_t) / 0.35; sc = 0.5 + 0.5 * back(u); al = ease(u * 1.5) * fade
        col = RED if x == xb else (255, 190, 110)
        dot = np.zeros((60, 60, 4), np.float32); cv2.circle(dot, (30, 30), 24, (*[c / 255 for c in col], 1.0), -1, cv2.LINE_AA)
        cv2.circle(dot, (30, 30), 10, (1, 1, 1, 1), -1, cv2.LINE_AA)
        put(o, dot, x, y, al, sc); put(o, lab, x, y - 70, al); put(o, txt, x, y + 66, al)
    a3, dy3 = enter(t, 42.05); put(o, TL_SUD, W / 2, 760 + dy3, a3 * fade)

# rising panel (57.40 - 66.60): young people ARE getting heart attacks; traditionally uncommon
RISE_1, RISE_2 = text_img("Young people *are*", F("ExtraBold", 66)), text_img("getting *heart attacks*", F("ExtraBold", 66))
RISE_L1, RISE_L2 = text_img("traditionally: uncommon", F("SemiBold", 34), GREY), text_img("now: rising", F("Bold", 38), RED)
def draw_rise(o, t):
    t0, t1 = RISE
    if not (t0 <= t < t1): return
    fade = 1 - ease((t - (t1 - 0.30)) / 0.30)
    a, dy = enter(t, 57.70); put(o, RISE_1, W / 2, 230 + dy, a * fade)
    a, dy = enter(t, 60.45); put(o, RISE_2, W / 2, 320 + dy, a * fade)
    u = ease((t - 63.9) / 1.8)
    if u <= 0: return
    xa, xb, yb, yt = 190, 890, 760, 470
    pts = []
    for k in range(80):
        v = k / 79
        if v > u: break
        yv = yb - 20 - (yb - yt) * (max(0, v - 0.45) / 0.55) ** 1.8
        pts.append((xa + (xb - xa) * v, yv))
    if len(pts) > 1:
        lay = np.zeros((H, W, 4), np.float32)
        cv2.line(lay, (xa, yb), (xb, yb), (0.5, 0.55, 0.65, 0.7), 3, cv2.LINE_AA)
        for p0, p1 in zip(pts, pts[1:]):
            v = (p0[0] - xa) / (xb - xa); c = (1.0, 0.30 + 0.4 * (1 - v), 0.30, 1.0) if v > 0.45 else (0.65, 0.70, 0.80, 1.0)
            cv2.line(lay, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), c, 9, cv2.LINE_AA)
        al = lay[..., 3:4] * fade
        o[:] = o * (1 - al) + lay[..., :3] * 255 * al
    put(o, RISE_L1, 360, yb + 50, ease((t - 64.3) / 0.4) * fade)
    if u > 0.75: put(o, RISE_L2, xb - 60, yt - 40, ease((u - 0.75) / 0.25) * fade)

# ---------------------------------------------------------------- captions (source seconds)
CAPS = [
    (0.00, "I really want to understand"), (1.50, "why young people nowadays"), (3.68, "are facing this problem"),
    (5.00, "of *heart attack*"), (6.46, "Because they have that concept"), (8.28, "that only old people"),
    (9.50, "get *heart attack*,"), (10.22, "not young."), (11.46, "So the gap here is"), (13.70, "they are *unaware*"),
    (14.76, "of the condition"), (16.08, "of their heart,"), (16.74, "their _heart health_,"),
    (18.48, "their _cardiovascular health_."), (19.50, "Age group of 25 to 45 years old."), (21.50, "Absolutely. Okay."),
    (22.94, "Those people, they don't see"), (24.50, "the need of signing up"), (26.12, "for _prevention_."),
    (26.50, "\"I am young,"), (27.76, "mujhe kuch nahi hoga.\""), (28.96, "Aisa aap kehna chah rahe hain?"),
    (30.26, "Exactly."), (31.12, "They don't see the need"), (32.02, "because they don't have *pain*,"),
    (33.36, "they don't have any *symptoms*."), (34.34, "If someone is having"), (35.06, "*heart attack* at 45,"),
    (37.42, "that means he or she"), (38.70, "has developed that"), (39.58, "*heart disease* at 25,"),
    (42.08, "so it doesn't happen suddenly."), (43.20, "One third of the population"), (44.88, "in India,"),
    (45.88, "who represented *STEMI*,"), (47.74, "which is a *severe heart attack*,"), (49.70, "it's called"),
    (50.18, "*major coronary artery block*,"), (54.10, "they were under the age of *50*."), (57.46, "So, we know that"),
    (58.78, "younger population is getting"), (60.50, "*heart attack*,"), (61.08, "but we're so hyper-focused on it"),
    (64.18, "because traditionally"), (65.06, "it was uncommon."), (67.10, "So young people"),
    (68.22, "don't know their _heart health_."), (71.06, "Where do they stand?"),
]
F_CAP = F("ExtraBold", 50)
CAP_IMGS = [text_img(c, F_CAP, stroke=5) for _, c in CAPS]
CAP_T = [omap(max(t, 0)) for t, _ in CAPS]
for i in range(len(CAP_T)):                # a caption whose start fell inside a cut starts at the cut
    CAP_T[i] = max(CAP_T[i], CAP_T[i - 1] + 0.2) if i else CAP_T[i]

# ---------------------------------------------------------------- video frames
def piece_frames(a, b, pad=2):
    s0 = max(0.0, a - pad / FPS); n = int(round((b - s0) * FPS)) + pad
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s0:.4f}", "-i", SRC, "-frames:v", str(n), "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    fs, last = [], None
    for _ in range(n):
        bb = dec.stdout.read(SW * SH * 3)
        last = np.frombuffer(bb, np.uint8).reshape(SH, SW, 3) if len(bb) == SW * SH * 3 else last
        fs.append(last)
    dec.stdout.close(); dec.wait()
    pre = int(round((a - s0) * FPS)); nb = int(round((b - a) * FPS))
    return fs[:pre], fs[pre:pre + nb], fs[pre + nb:]
def source_stream():                        # (source time, frame) with 4-frame blends at the word cuts
    data = [piece_frames(a, b) for a, b in PIECES[:1]]
    for i, (a, b) in enumerate(PIECES):
        if i + 1 < len(PIECES): data.append(piece_frames(*PIECES[i + 1]))
        pre, body, post = data[i]
        nxt = data[i + 1] if i + 1 < len(PIECES) else None
        for k, f in enumerate(body):
            f = f.astype(np.float32)
            if i and k < 2 and len(data[i - 1][2]) > k:
                u = ease((3 + k) / 5); f = data[i - 1][2][k].astype(np.float32) * (1 - u) + f * u
            jj = len(body) - 1 - k
            if nxt is not None and jj < 2 and len(nxt[0]) >= 2:
                u = ease((2 - jj) / 5); f = f * (1 - u) + nxt[0][1 - jj].astype(np.float32) * u
            yield a + k / FPS, f
        if i >= 1: data[i - 1] = None
# anatomy heart clip, retimed to fill the window
bdec = subprocess.run(["ffmpeg", "-v", "error", "-i", BROLL, "-vf", f"scale={VW}:{VH}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                      capture_output=True).stdout
BFR = np.frombuffer(bdec, np.uint8).reshape(-1, VH, VW, 3)
print("b-roll frames", len(BFR))
def broll_at(ts):
    u = (ts - BROLL_T[0]) / (BROLL_T[1] - BROLL_T[0]); x = u * (len(BFR) - 1)
    i0 = int(min(max(math.floor(x), 0), len(BFR) - 1)); i1 = min(i0 + 1, len(BFR) - 1); w = x - math.floor(x)
    return BFR[i0].astype(np.float32) * (1 - w) + BFR[i1].astype(np.float32) * w

# ---------------------------------------------------------------- render
enc = None if os.environ.get("PREVIEW") else subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", wav, "-map", "0:v", "-map", "1:a", "-af", LN, "-ar", "48000", "-c:v", "libx264", "-preset", "slow",
                        "-crf", "17", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
BG_SH = BG * (1 - VSHADOW[..., None])
PREVIEW = [float(v) for v in os.environ.get("PREVIEW", "").split(",") if v]
n = 0
for ts, fr in source_stream():
    t_out = n / FPS
    if PREVIEW and not any(abs(ts - p) < 0.5 / FPS for p in PREVIEW):
        n += 1; continue
    o = BG_SH.copy()
    v = cv2.resize(fr, (VW, VH), interpolation=cv2.INTER_AREA)
    if BROLL_T[0] <= ts < BROLL_T[1]:
        b = broll_at(ts); u = ease((ts - BROLL_T[0]) / 0.30)
        v = v * (1 - u) + b * u
    o[VY:VY + VH] = v
    o[VY - 1:VY, :] = o[VY - 1:VY, :] * 0.6 + 255 * 0.4 * 0.25; o[VY + VH:VY + VH + 1, :] = o[VY + VH:VY + VH + 1, :] * 0.6 + 255 * 0.4 * 0.25
    if ts < 6.40:
        news_panel(o, ts, 6.40)
    draw_panel(o, ts); draw_timeline(o, ts); draw_rise(o, ts)
    ci = max([i for i, c in enumerate(CAP_T) if c <= t_out + 1e-6], default=None)
    if ci is not None:
        c0 = CAP_T[ci]; c1 = CAP_T[ci + 1] if ci + 1 < len(CAP_T) else TOTAL
        if t_out < min(c1, c0 + 2.8):
            u = ease((t_out - c0) / 0.10); put(o, CAP_IMGS[ci], W / 2, CAP_Y, 1.0, 0.94 + 0.06 * u)
    if PREVIEW:
        cv2.imwrite(os.path.join(TMP, f"pv_{ts:05.2f}.png"), cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
    else:
        enc.stdin.write(np.clip(o, 0, 255).astype(np.uint8).tobytes())
    n += 1
if enc: enc.stdin.close(); enc.wait()
print("wrote", OUT, n, "frames", round(n / FPS, 2), "s")
