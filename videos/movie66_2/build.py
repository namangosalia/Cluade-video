"""My movie 66_2 -> vertical explainer short, 1080x1920, 24 fps.

Naman's brief:
  - the built landscape video stays exactly as it is: whole frame, never zoomed or cropped (scaled to 1080 wide)
  - the space above it carries explainer graphics, the space below it small captions (style cues from the reference
    short: a visual panel over the speaker, big numbers, labels, a quote bubble, article cards)
  - opening, while Payal asks why young people are facing heart attacks: the real news headlines flow up and away
  - the cartoon heart animation (15.7-19.7 s) is replaced by the anatomy heart clip, over "condition of their heart,
    their heart health, their cardiovascular health"
  - cut: "young" in "one third of the young population", the repeated "one third of the population", "haina", "woh"
  - pass 2: calmer pace (slower entrances, no hard pops), the gap / 25-45 / "no need to check" told with sketches and the
    artery-calcium picture instead of words,
    pass 5: real photos (Unsplash) carry the explainer, old-style LEARN MORE end;
    pass 4: fewer words, yellow marker highlights on key words, Learn More button on a 4 s end card,
    pass 3: PREVENTION in blue zooming in, an all-ages men/women chart with 25-45 picked out, illustrated myth /
    no-pain cards / risk gauge instead of word panels, the "mujhe kuch nahi hoga" bubble points at Payal, and the closing
    "Where does your heart stand?" image holds 3 s at the punch line
"""
import json, math, os, subprocess, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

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
END_OUT = None
_end_out = omap(71.00) + 5.4
if len(mix) < int(_end_out * SR): mix = np.concatenate([mix, np.zeros((int(_end_out * SR) - len(mix) + SR // 10, 2), np.float32)])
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
    D, gap = 4.4, 0.78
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
    put(o, NEWS_HDR, W / 2, 150 + dy, a * fade * (1 - ease((t - 1.6) / 0.5)))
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

def heart_poly(cx, cy, sc):
    ts = np.linspace(0, 2 * np.pi, 120)
    return [(cx + sc * 16 * np.sin(q) ** 3, cy - sc * (13 * np.cos(q) - 5 * np.cos(2 * q) - 2 * np.cos(3 * q) - np.cos(4 * q))) for q in ts]
def silhouette(d, cx, top, s, fill=None, outline=None, width=6):
    d.ellipse((cx - 52 * s, top, cx + 52 * s, top + 104 * s), fill=fill, outline=outline, width=width)
    d.rounded_rectangle((cx - 110 * s, top + 120 * s, cx + 110 * s, top + 330 * s), int(90 * s), fill=fill, outline=outline, width=width)
def sketch_gap():                            # a person; the heart inside is a question mark
    img = Image.new("RGBA", (620, 470), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    silhouette(d, 310, 10, 1.25, fill=(38, 50, 76, 255), outline=(150, 165, 195, 255), width=5)
    hp = heart_poly(310, 285, 4.6); d.polygon(hp, fill=(200, 40, 48, 70)); d.line(hp + [hp[0]], fill=(255, 90, 90, 255), width=6)
    d.text((310, 290), "?", font=F("Black", 120), fill=(255, 255, 255, 255), anchor="mm")
    for k, (x, y) in enumerate([(120, 120), (500, 150), (90, 330), (530, 360)]):      # faint question marks around
        d.text((x, y), "?", font=F("Black", 60 - 8 * (k % 2)), fill=(150, 165, 195, 120), anchor="mm")
    return np.asarray(img).astype(np.float32) / 255
def sketch_age():                             # five young people, each heart unknown
    img = Image.new("RGBA", (980, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for k in range(5):
        cx = 98 + k * 196; silhouette(d, cx, 20, 0.80, fill=(70, 84, 114, 255))
        hp = heart_poly(cx, 205, 2.6); d.polygon(hp, fill=(255, 76, 76, 255))
        d.text((cx, 208), "?", font=F("Black", 54), fill=(255, 255, 255, 255), anchor="mm")
    return np.asarray(img).astype(np.float32) / 255
def sketch_check():                           # a heart check-up report, crossed out
    img = Image.new("RGBA", (560, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((150, 30, 410, 400), 26, fill=(236, 240, 247, 255)); d.rounded_rectangle((225, 12, 335, 60), 14, fill=(120, 134, 160, 255))
    hp = heart_poly(280, 150, 3.0); d.polygon(hp, fill=(255, 76, 76, 255))
    ecg = [(180, 280), (225, 280), (240, 245), (258, 320), (276, 230), (292, 300), (306, 280), (380, 280)]
    d.line(ecg, fill=(255, 76, 76, 255), width=7, joint="curve")
    for y in (335, 365): d.rounded_rectangle((185, y, 375, y + 12), 6, fill=(190, 198, 214, 255))
    d.ellipse((60, 20, 500, 410), outline=(255, 76, 76, 235), width=22); d.line((120, 370, 440, 60), fill=(255, 76, 76, 235), width=22)
    return np.asarray(img).astype(np.float32) / 255
SK_GAP, SK_AGE, SK_CHECK = sketch_gap(), sketch_age(), sketch_check()
HEART_IMG = cv2.cvtColor(cv2.imread(os.path.join(RAW, "heart_calcium.png")), cv2.COLOR_BGR2RGB).astype(np.float32)
KB_W, KB_H = 1020, int(1020 * 941 / 1672)
KB_FOCUS = (600, 390)                         # the calcium deposit in the picture
KB_MASK = np.zeros((KB_H, KB_W), np.float32); cv2.rectangle(KB_MASK, (0, 0), (KB_W - 1, KB_H - 1), 1, -1)
KB_MASK = cv2.GaussianBlur(cv2.erode(KB_MASK, np.ones((5, 5), np.uint8)), (0, 0), 1.2)[..., None]
RISK_PILL = pill("hidden risk", F("Bold", 36), (200, 40, 48))
def draw_kb(o, t, t_in, t_end, fade):
    u = ease((t - t_in) / 0.7); z = ease((t - t_in) / max(0.1, t_end - t_in)) * 0.22   # slow push-in on the deposit
    ih, iw = HEART_IMG.shape[:2]; cw, ch = iw / (1 + z), ih / (1 + z)
    fx, fy = KB_FOCUS; x0 = min(max(fx - cw * (fx / iw), 0), iw - cw); y0 = min(max(fy - ch * (fy / ih), 0), ih - ch)
    M = np.float32([[KB_W / cw, 0, -x0 * KB_W / cw], [0, KB_H / ch, -y0 * KB_H / ch]])
    img = cv2.warpAffine(HEART_IMG, M, (KB_W, KB_H), flags=cv2.INTER_AREA if z < 0.6 else cv2.INTER_LINEAR)
    cy = 520; y_top = int(cy - KB_H / 2); x_l = (W - KB_W) // 2; al = KB_MASK * u * fade
    o[y_top:y_top + KB_H, x_l:x_l + KB_W] = o[y_top:y_top + KB_H, x_l:x_l + KB_W] * (1 - al) + img * al
    rt = (t - 16.60) / 0.6                    # ring around the calcium once he says "their heart"
    if rt > 0:
        px, py = x_l + (fx - x0) * KB_W / cw, y_top + (fy - y0) * KB_H / ch
        ring = np.zeros((260, 260, 4), np.float32); pulse = 1 + 0.06 * math.sin((t - 16.6) * 4)
        cv2.circle(ring, (130, 130), int(95 * pulse), (1.0, 0.32, 0.32, 1.0), 7, cv2.LINE_AA)
        put(o, ring, px, py, ease(rt) * fade, 0.8 + 0.2 * ease(rt))
        put(o, RISK_PILL, px, y_top + KB_H + 46, ease((t - 17.0) / 0.6) * fade)
# end card: "Where does your heart stand?" for 3 s over the punch line
END_SRC = 71.00
END_IMG = cv2.cvtColor(cv2.imread(os.path.join(RAW, "end_where_stand.png")), cv2.COLOR_BGR2RGB).astype(np.float32)
_cov = cv2.resize(END_IMG, (int(END_IMG.shape[1] * H / END_IMG.shape[0]), H), interpolation=cv2.INTER_AREA)
_x = (_cov.shape[1] - W) // 2
END_BG = cv2.GaussianBlur(_cov[:, _x:_x + W], (0, 0), 38) * 0.50
_sh = np.zeros((H, W), np.float32); _sh[960 - 300:960 + 320, 10:W - 10] = 1; END_BG *= (1 - cv2.GaussianBlur(_sh, (0, 0), 22) * 0.55)[..., None]
def cta_button():
    w, h = 600, 132; img = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), h // 2, fill=(40, 120, 230, 255))
    d.text((40 + w / 2 - 22, 40 + h / 2), "Learn More", font=F("ExtraBold", 60), fill=(255, 255, 255, 255), anchor="mm")
    ax = 40 + w - 92; ay = 40 + h / 2
    d.line([(ax, ay - 20), (ax + 20, ay), (ax, ay + 20)], fill=(255, 255, 255, 255), width=9, joint="curve")
    arr = np.asarray(img).astype(np.float32) / 255
    glow = cv2.GaussianBlur(arr[..., 3], (0, 0), 16) * 0.55; out = arr.copy()
    out[..., :3] = arr[..., :3] * arr[..., 3:4] + np.array([0.30, 0.60, 1.0]) * (1 - arr[..., 3:4])
    out[..., 3] = np.maximum(arr[..., 3], glow); return out
def make_cta(text):                           # same pill as oneliner / thanvi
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
CTA_OLD = make_cta("LEARN MORE")
def end_frame(te):                            # te = seconds into the end card
    z = 1 + 0.045 * ease(te / 3.0); fw = int(W * z); fh = int(fw * END_IMG.shape[0] / END_IMG.shape[1])
    fg = cv2.resize(END_IMG, (fw, fh), interpolation=cv2.INTER_AREA)
    o = END_BG.copy(); y0 = 960 - fh // 2; x0 = (W - fw) // 2
    xa = max(0, x0); sub = fg[:, xa - x0:xa - x0 + min(W, fw)]
    o[y0:y0 + fh, xa:xa + sub.shape[1]] = sub
    if te > 3.0:                              # then, like the earlier videos: soft blur in + white LEARN MORE pill
        mb = ease((te - 3.0) / 0.4); o = o * (1 - mb) + cv2.GaussianBlur(o, (0, 0), 26) * 0.55 * mb
        ca = ease((te - 3.1) / 0.3)
        if ca > 0: put(o, CTA_OLD, W / 2, H / 2, ca)
    return o

PANELS = []                                # (t0, t1, [elements]); element = (t_in, image, cx, cy, kind)
def P(t0, t1, *els): PANELS.append((t0, t1, list(els)))
P(11.30, 15.05,                             # the gap: a sketch, not just a word
  (11.45, LBL("THE GAP", (200, 40, 48)), W / 2, 200, "slide"),
  (13.65, text_img("Heart condition: ^unknown^", F("ExtraBold", 62)), W / 2, 790, "slide"))
P(15.05, 19.60,                             # condition of their heart: the artery / calcium picture
  (15.10, LBL("HEART CONDITION", (32, 84, 150)), W / 2, 190, "slide"),
  (15.10, None, W / 2, 520, "kb"))
P(22.85, 26.70,
  (22.95, text_img("^No^ heart check-ups", F("ExtraBold", 66)), W / 2, 220, "slide", 25.15),
  (24.40, text_img("too busy, \"no need\"", F("ExtraBold", 58)), W / 2, 790, "slide", 25.15))
P(26.70, 30.95,                             # her line, the bubble pointing down at her in the two-shot
  (26.75, box([("\u201cI am young,", F("ExtraBold", 64), INK), ("mujhe kuch nahi hoga.\u201d", F("ExtraBold", 64), INK)],
              tail=True, tail_x=0.74, tail_to=0.14, tail_len=125), W / 2 + 50, 640, "pop"))
NP, NS = text_img("No pain", F("Black", 96)), text_img("No symptoms", F("Black", 96))
TL = (34.60, 43.10)                        # the 25 -> 45 timeline, drawn live
P(43.10, 57.40,
  (43.25, text_img("*1 in 3*", F("Black", 170)), W / 2, 245, "pop"),
  (44.20, None, 0, 0, "people"),
  (45.85, text_img("^STEMI^ patients, India", FBD), W / 2, 620, "slide"),
  (47.75, pill("severe heart attack", F("Bold", 36), (200, 40, 48)), W / 2, 710, "pop"),
  (50.20, pill("major coronary artery block", F("Bold", 36), (70, 82, 110)), W / 2, 790, "pop"),
  (54.15, text_img("were *under 50*", F("Black", 78)), W / 2, 620, "swap"))
RISE = (57.40, 66.60)
P(66.60, DUR,
  (67.40, text_img("Their ^heart health^ ?", F("ExtraBold", 72)), W / 2, 260, "slide"))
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
        fade = 1 - ease((t - (t1 - 0.45)) / 0.45)
        for e in els:
            t_in, img, cx, cy, kind = e[:5]
            if t < t_in: continue
            if kind == "people":
                for k in range(3):
                    uk = ease((t - t_in - k * 0.30) / 0.55)
                    put(o, FACES[k], W / 2 + (k - 1) * 225, 450 + (1 - uk) * 30, uk * fade)
                continue
            a, dy = enter(t, t_in); f2 = fade
            if kind == "slide_until": kind = "slide"
            if len(e) > 5:
                f2 = fade * (1 - ease((t - e[5]) / 0.4))
                if f2 <= 0: continue
            if kind == "pop":
                u = (t - t_in) / 0.60; put(o, img, cx, cy, ease(u * 1.4) * f2, 0.82 + 0.18 * back(u))
            elif kind == "stamp":
                u = (t - t_in) / 0.35; put(o, img, cx, cy, ease(u * 2) * f2, 1.0 + 0.5 * (1 - ease(u)), -8)
            elif kind == "kb":
                draw_kb(o, t, t_in, t1, f2)
            elif kind == "fadein":
                put(o, img, cx, cy, ease((t - t_in) / 0.8) * f2)
            else:
                put(o, img, cx, cy + dy, a * f2)

# timeline panel (34.25 - 43.10): heart attack at 45 ... disease began at 25 ... doesn't happen suddenly
TL_T1 = text_img("Heart attack at *45* ?", F("Black", 74))
TL_SUD = text_img("^Not sudden^", F("ExtraBold", 66))
TL_25L, TL_45L = text_img("AGE 25", F("ExtraBold", 40), GREY), text_img("AGE 45", F("ExtraBold", 40), GREY)
TL_25T, TL_45T = text_img("disease begins", F("Bold", 38), (255, 190, 110)), text_img("heart attack", F("Bold", 38), RED)
TL_MID = text_img("*20 silent years*", F("ExtraBold", 44))
def draw_timeline(o, t):
    t0, t1 = TL
    if not (t0 <= t < t1): return
    fade = 1 - ease((t - (t1 - 0.30)) / 0.30)
    a, dy = enter(t, 34.70); put(o, TL_T1, W / 2, 250 + dy, a * fade)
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
RISE_1, RISE_2 = text_img("^Young^ heart attacks", F("ExtraBold", 70)), text_img("", F("ExtraBold", 10))
RISE_L1, RISE_L2 = text_img("then: rare", F("SemiBold", 36), GREY), text_img("now: *rising*", F("ExtraBold", 42))
def draw_rise(o, t):
    t0, t1 = RISE
    if not (t0 <= t < t1): return
    fade = 1 - ease((t - (t1 - 0.30)) / 0.30)
    a, dy = enter(t, 57.70); put(o, RISE_1, W / 2, 230 + dy, a * fade)
    pass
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


# ================================================================ illustrated panels (pass 3)
def fig(kind, h=300, col=(150, 165, 195), heart=None):   # simple figures: "man", "woman", "old"
    s_ = h / 300; img = Image.new("RGBA", (int(220 * s_), int(320 * s_)), (0, 0, 0, 0)); d = ImageDraw.Draw(img); cx = 110 * s_
    c = col + (255,)
    if kind == "old":
        d.ellipse((cx - 40 * s_, 10 * s_, cx + 40 * s_, 90 * s_), fill=c)
        d.rounded_rectangle((cx - 72 * s_, 100 * s_, cx + 62 * s_, 300 * s_), int(55 * s_), fill=c)
        d.line((cx + 92 * s_, 170 * s_, cx + 92 * s_, 312 * s_), fill=(200, 175, 140, 255), width=int(10 * s_))
        d.arc((cx + 62 * s_, 150 * s_, cx + 112 * s_, 200 * s_), 180, 360, fill=(200, 175, 140, 255), width=int(10 * s_))
        d.ellipse((cx - 44 * s_, 4 * s_, cx + 44 * s_, 40 * s_), fill=(225, 228, 235, 255))       # grey hair
    elif kind == "woman":
        d.ellipse((cx - 40 * s_, 10 * s_, cx + 40 * s_, 90 * s_), fill=c)
        d.polygon([(cx - 40 * s_, 100 * s_), (cx + 40 * s_, 100 * s_), (cx + 92 * s_, 300 * s_), (cx - 92 * s_, 300 * s_)], fill=c)
        d.pieslice((cx - 48 * s_, 4 * s_, cx + 48 * s_, 110 * s_), 150, 390, fill=c)               # hair
    else:
        d.ellipse((cx - 40 * s_, 10 * s_, cx + 40 * s_, 90 * s_), fill=c)
        d.rounded_rectangle((cx - 82 * s_, 100 * s_, cx + 82 * s_, 300 * s_), int(55 * s_), fill=c)
    if heart:
        hp = heart_poly(cx - 18 * s_, 175 * s_, 1.9 * s_); d.polygon(hp, fill=heart + (255,))
    return np.asarray(img).astype(np.float32) / 255
def heart_icon(size, col):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.polygon(heart_poly(size / 2, size * 0.47, size / 36), fill=col + (255,)); return np.asarray(img).astype(np.float32) / 255
def glow_text(text, font, col):
    t = text_img(text, font, col, shadow=False); a = t[..., 3]
    g = cv2.GaussianBlur(a, (0, 0), 18) * 0.9; out = np.zeros_like(t); out[..., :3] = np.array(col, np.float32) / 255
    out[..., 3] = np.maximum(g, a); al = a[..., None]; out[..., :3] = out[..., :3] * (1 - al) + t[..., :3] * al
    return out

# --- 6.40-11.30 common belief: an older person vs a young person ... MYTH
OLD_F, YOUNG_F = fig("old", 300, (128, 140, 168)), fig("man", 300, (128, 140, 168))
RED_H, GREY_H = heart_icon(70, RED), heart_icon(70, (95, 106, 132))
MY_T = text_img("Only ^old people^ ?", F("ExtraBold", 72))
MY_L1, MY_L2 = text_img("60+", F("ExtraBold", 44), GREY), text_img("25", F("ExtraBold", 44), GREY)
MY_STAMP = stamp("MYTH"); MY_LBL = LBL("COMMON BELIEF", (70, 82, 110))
def draw_myth(o, t):
    if not (6.40 <= t < 11.30): return
    fade = 1 - ease((t - 10.85) / 0.45)
    a, dy = enter(t, 6.5); put(o, MY_LBL, W / 2, 190 + dy, a * fade)
    a, dy = enter(t, 7.6); put(o, MY_T, W / 2, 290 + dy, a * fade)
    for x, F_, L_, t_in in [(330, OLD_F, MY_L1, 6.8), (750, YOUNG_F, MY_L2, 7.1)]:
        a, dy = enter(t, t_in); put(o, F_, x, 560 + dy, a * fade); put(o, L_, x, 755 + dy, a * fade)
    hb = 1 + 0.08 * max(0, math.sin((t - 9.5) * 7))
    put(o, GREY_H, 750 - 18 * 300 / 300 + 0, 560 + (175 - 160) , ease((t - 7.1) / 0.5) * fade)
    put(o, RED_H if t >= 9.45 else GREY_H, 330 - 18, 575, ease((t - 6.8) / 0.5) * fade, hb if t >= 9.45 else 1)
    if t >= 10.22:                           # "not young" -> the young heart is at risk too
        u = ease((t - 10.22) / 0.4); put(o, RED_H, 750 - 18, 575, u * fade, 1 + 0.1 * math.sin((t - 10.2) * 8) ** 2)
        put(o, MY_STAMP, W / 2, 500, ease((t - 10.22) / 0.3) * fade, 1.0 + 0.5 * (1 - ease((t - 10.22) / 0.35)), -10)

# --- 19.60-22.85 age chart (men | women), then only 25-45 stays lit
AGES = ["70+", "65", "60", "55", "50", "45", "40", "35", "30", "25", "20", "15", "10", "5", "0"]
VALS = [0.30, 0.24, 0.30, 0.37, 0.45, 0.53, 0.62, 0.70, 0.78, 0.85, 0.91, 0.95, 0.94, 0.90, 0.86]
HL = {6, 7, 8, 9}                             # bands 25-29 ... 40-44  -> "25 to 45"
PY_LBL = LBL("ALL AGES", (70, 82, 110)); PY_LBL2 = LBL("AGE 25 – 45", (200, 40, 48))
PY_M, PY_W = fig("man", 120, (86, 150, 230)), fig("woman", 120, (236, 112, 158))
PY_MT, PY_WT = text_img("MEN", F("ExtraBold", 36), (120, 175, 245)), text_img("WOMEN", F("ExtraBold", 36), (245, 140, 180))
PY_AGE = [text_img(a_, F("SemiBold", 22), GREY, shadow=False) for a_ in AGES]
PY_NOTE = text_img("", F("SemiBold", 10))
def draw_pyramid(o, t):
    if not (19.60 <= t < 22.85): return
    fade = 1 - ease((t - 22.40) / 0.45); hl = ease((t - 20.35) / 0.6)
    a, dy = enter(t, 19.62); put(o, PY_LBL, W / 2, 175 + dy, a * fade * (1 - hl)); put(o, PY_LBL2, W / 2, 175, hl * fade)
    put(o, PY_M, 150, 285, a * fade); put(o, PY_W, 930, 285, a * fade)
    put(o, PY_MT, 150, 400, a * fade); put(o, PY_WT, 930, 400, a * fade)
    top, bh, gap, cx, maxw = 325, 27, 4, W / 2, 330
    for k, (lab, v) in enumerate(zip(AGES, VALS)):
        y = top + k * (bh + gap); grow = ease((t - 19.70 - (14 - k) * 0.03) / 0.55); w_ = int(maxw * v * grow)
        dim = 1 - 0.75 * hl if k not in HL else 1.0
        cm = np.array([86, 150, 230], np.float32); cw = np.array([236, 112, 158], np.float32)
        if k in HL:
            cm = cm * (1 - hl) + np.array([255, 90, 90], np.float32) * hl * 0 + cm * hl * 1.15
            cw = cw * (1 - hl) + cw * hl * 1.15
        al = fade * dim
        if w_ > 0:
            o[y:y + bh, int(cx - 38 - w_):int(cx - 38)] = o[y:y + bh, int(cx - 38 - w_):int(cx - 38)] * (1 - al) + np.minimum(cm, 255) * al
            o[y:y + bh, int(cx + 38):int(cx + 38 + w_)] = o[y:y + bh, int(cx + 38):int(cx + 38 + w_)] * (1 - al) + np.minimum(cw, 255) * al
        put(o, PY_AGE[k], cx, y + bh / 2, grow * fade * (dim if k not in HL else 1))
    if hl > 0:                               # the 25-45 band boxed in red
        y0 = top + min(HL) * (bh + gap) - 8; y1 = top + (max(HL) + 1) * (bh + gap) + 3
        lay = np.zeros((H, W, 4), np.float32)
        cv2.rectangle(lay, (110, y0), (W - 110, y1), (1.0, 0.33, 0.33, 1.0), 5, cv2.LINE_AA)
        al = lay[..., 3:4] * hl * fade; o[:] = o * (1 - al) + lay[..., :3] * 255 * al
        a2, dy2 = enter(t, 20.9); put(o, PY_NOTE, W / 2, 838 + dy2, a2 * fade)

# --- 25.15-26.70 PREVENTION, blue, zooming in: that's what they have to do
PV_PRE = text_img("what they need", F("SemiBold", 46), GREY)
PV_WORD = glow_text("PREVENTION", F("Black", 140), BLUE)
def shield_icon(size=200):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(img); s_ = size / 200
    d.polygon([(100 * s_, 8 * s_), (180 * s_, 40 * s_), (172 * s_, 120 * s_), (100 * s_, 192 * s_), (28 * s_, 120 * s_), (20 * s_, 40 * s_)], fill=(40, 110, 200, 255))
    d.polygon(heart_poly(100 * s_, 92 * s_, 2.6 * s_), fill=(255, 255, 255, 255))
    d.line([(70 * s_, 100 * s_), (92 * s_, 122 * s_), (134 * s_, 76 * s_)], fill=(40, 110, 200, 255), width=int(12 * s_))
    return np.asarray(img).astype(np.float32) / 255
PV_SHIELD = shield_icon(190)
def draw_prevention(o, t):
    if not (25.15 <= t < 26.70): return
    fade = 1 - ease((t - 26.40) / 0.30)
    a, dy = enter(t, 25.20); put(o, PV_PRE, W / 2, 300 + dy, a * fade)
    u = ease((t - 25.25) / 0.7); put(o, PV_SHIELD, W / 2, 470, u * fade, 0.7 + 0.3 * u)
    z = 0.55 + 0.45 * ease((t - 25.35) / 0.6) + 0.10 * max(0, t - 25.95)          # zoom in, then keep pushing
    put(o, PV_WORD, W / 2, 680, ease((t - 25.35) / 0.4) * fade, z)

# --- 30.95-34.60 no pain, no symptoms: icon cards
def card_img(icon_fn, label):
    img = Image.new("RGBA", (400, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 399, 359), 34, fill=(30, 40, 62, 245), outline=(70, 84, 114, 255), width=3)
    icon_fn(d); d.text((200, 312), label, font=F("ExtraBold", 50), fill=(255, 255, 255, 255), anchor="mm")
    return np.asarray(img).astype(np.float32) / 255
def ic_pain(d):                                # a chest with a lightning-bolt of pain
    d.ellipse((160, 30, 240, 110), fill=(128, 140, 168, 255)); d.rounded_rectangle((100, 118, 300, 262), 50, fill=(128, 140, 168, 255))
    d.polygon([(210, 130), (168, 196), (198, 196), (182, 250), (236, 176), (206, 176), (226, 130)], fill=(255, 200, 70, 255))
def ic_symp(d):                                # thermometer + ECG
    d.rounded_rectangle((120, 40, 160, 210), 20, fill=(200, 206, 220, 255)); d.ellipse((104, 190, 176, 262), fill=(255, 76, 76, 255))
    d.rectangle((132, 120, 148, 220), fill=(255, 76, 76, 255))
    d.line([(190, 160), (215, 160), (228, 120), (246, 210), (262, 140), (276, 170), (310, 170)], fill=(255, 76, 76, 255), width=8, joint="curve")
NP_C, NS_C = card_img(ic_pain, "No pain"), card_img(ic_symp, "No symptoms")
NX = X_mark(84); NP_LBL = LBL("", (70, 82, 110))
NP_END = text_img("so they ^don't know^", F("ExtraBold", 66))
def draw_nopain(o, t):
    if not (30.95 <= t < 34.60): return
    fade = 1 - ease((t - 34.15) / 0.45)
    pass
    for x, C, t_in in [(310, NP_C, 32.55), (770, NS_C, 33.25)]:
        a, dy = enter(t, t_in - 0.9); put(o, C, x, 470 + dy, a * fade)
        if t >= t_in:
            u = (t - t_in) / 0.45; put(o, NX, x + 165, 310, ease(u * 1.5) * fade, 0.8 + 0.2 * back(u))
    a, dy = enter(t, 33.85); put(o, NP_END, W / 2, 760 + dy, a * fade)

# --- 66.60-71.00 a risk gauge whose needle can't settle: where do they stand?
GA_Q = text_img("?", F("Black", 120))
def draw_gauge(o, t):
    if not (67.0 <= t < 71.2): return
    fade = ease((t - 67.0) / 0.6)
    lay = np.zeros((560, 760, 4), np.float32); cx_, cy_, R = 380, 470, 300
    segs_ = [((60, 200, 110), 180, 225), ((255, 210, 70), 225, 270), ((255, 120, 70), 270, 315), ((255, 70, 70), 315, 360)]
    for col, a0, a1 in segs_:
        cv2.ellipse(lay, (cx_, cy_), (R, R), 0, a0 + 1, a1 - 1, (col[0] / 255, col[1] / 255, col[2] / 255, 1.0), 46, cv2.LINE_AA)
    ang = math.radians(270 + 70 * math.sin((t - 67) * 1.7) * math.cos((t - 67) * 0.6))
    tip = (int(cx_ + (R - 60) * math.cos(ang)), int(cy_ + (R - 60) * math.sin(ang)))
    cv2.line(lay, (cx_, cy_), tip, (1, 1, 1, 1), 10, cv2.LINE_AA); cv2.circle(lay, (cx_, cy_), 22, (1, 1, 1, 1), -1, cv2.LINE_AA)
    put(o, lay, W / 2, 640, fade); put(o, GA_Q, W / 2, 610 - 120, fade * (0.6 + 0.4 * abs(math.sin((t - 67) * 2))))


# ================================================================ photo explainers (pass 5: real pictures, few words)
PH_DIR = os.path.join(RAW, "photos")
def photo(name): return cv2.cvtColor(cv2.imread(os.path.join(PH_DIR, name + ".jpg")), cv2.COLOR_BGR2RGB).astype(np.float32)
def cover(img, w, h, fx=0.5, fy=0.5, z=1.0):     # crop to fill w x h around a focus point, z >= 1 zooms in
    ih, iw = img.shape[:2]; s_ = max(w / iw, h / ih) * z; cw, ch = w / s_, h / s_
    x0 = min(max(fx * iw - cw / 2, 0), iw - cw); y0 = min(max(fy * ih - ch / 2, 0), ih - ch)
    M = np.float32([[s_, 0, -x0 * s_], [0, s_, -y0 * s_]])
    return cv2.warpAffine(img, M, (int(w), int(h)), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
def circle_photo(name, d, fx=0.5, fy=0.4, ring=(255, 255, 255), rw=7):
    img = cover(photo(name), d, d, fx, fy); pad = 30; S = d + 2 * pad
    out = np.zeros((S, S, 4), np.float32)
    sh = np.zeros((S, S), np.float32); cv2.circle(sh, (S // 2, S // 2 + 8), d // 2, 1, -1, cv2.LINE_AA); sh = cv2.GaussianBlur(sh, (0, 0), 10) * 0.55
    m = np.zeros((S, S), np.float32); cv2.circle(m, (S // 2, S // 2), d // 2, 1, -1, cv2.LINE_AA)
    out[pad:pad + d, pad:pad + d, :3] = img / 255
    rg = np.zeros((S, S), np.float32); cv2.circle(rg, (S // 2, S // 2), d // 2 - rw // 2, 1, rw, cv2.LINE_AA)
    out[..., :3] = out[..., :3] * (1 - rg[..., None]) + np.array(ring, np.float32) / 255 * rg[..., None]
    out[..., 3] = np.maximum(m, sh); out[..., :3] *= (m[..., None] > 0) | True
    out[..., :3] = out[..., :3] * m[..., None]        # shadow is black
    return out
def red_ring(d, w=10):
    S = d + 60; L = np.zeros((S, S, 4), np.float32); cv2.circle(L, (S // 2, S // 2), d // 2, (1.0, 0.30, 0.30, 1.0), w, cv2.LINE_AA); return L
def q_heart(size=120):
    img = Image.new("RGBA", (size + 20, size + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.polygon(heart_poly(size / 2 + 10, size * 0.47 + 10, size / 36), fill=(235, 55, 60, 255))
    d.text((size / 2 + 10, size * 0.50 + 10), "?", font=F("Black", int(size * 0.55)), fill=(255, 255, 255, 255), anchor="mm")
    a = np.asarray(img).astype(np.float32) / 255; g = cv2.GaussianBlur(a[..., 3], (0, 0), 8) * 0.6
    a[..., :3] *= a[..., 3:4]; a[..., 3] = np.maximum(a[..., 3], g); a[..., :3] = a[..., :3] / np.maximum(a[..., 3:4], 1e-4)
    return a
QH, QH_S = q_heart(130), q_heart(84)
# full top-panel picture: slow push-in, darkened toward the bottom so the words read, soft edge into the video
FADE_V = np.ones((PANEL_H + 20, 1), np.float32)
_g = np.linspace(0, 1, PANEL_H + 20)[:, None]
SHADE = (0.80 - 0.45 * np.clip((_g - 0.45) / 0.55, 0, 1) ** 1.2 - 0.18 * np.clip((0.18 - _g) / 0.18, 0, 1))[..., None]
EDGE = np.clip((PANEL_H + 20 - np.arange(PANEL_H + 20)) / 90, 0, 1)[:, None, None]
PH_CACHE = {}
def full_photo(o, t, name, t0, t1, fx=0.5, fy=0.45, dark=1.0, zoom=0.10):
    if not (t0 <= t < t1): return
    if name not in PH_CACHE: PH_CACHE[name] = photo(name)
    a = ease((t - t0) / 0.6) * (1 - ease((t - (t1 - 0.45)) / 0.45))
    z = 1.0 + zoom * ease((t - t0) / max(0.1, t1 - t0))
    img = cover(PH_CACHE[name], W, PANEL_H + 20, fx, fy, z) * SHADE * dark
    al = EDGE * a; o[:PANEL_H + 20] = o[:PANEL_H + 20] * (1 - al) + img * al

def draw_photos(o, t):                         # drawn first, under every label
    full_photo(o, t, "young_woman", 11.30, 15.05, 0.5, 0.30)                  # unaware
    full_photo(o, t, "laptop_steth", 22.85, 25.25, 0.55, 0.55)                # no check-ups: busy, stethoscope ignored
    full_photo(o, t, "bp_check", 25.15, 26.70, 0.45, 0.45, 0.55, 0.06)        # PREVENTION over a BP check
    full_photo(o, t, "office_young", 30.95, 34.60, 0.70, 0.40)                # feels fine, at work: no pain, no symptoms
    full_photo(o, t, "mumbai_gateway", 57.40, 66.60, 0.5, 0.62, 0.80, 0.08)   # young India
    full_photo(o, t, "women_group", 66.60, 71.40, 0.5, 0.52)                  # their heart health?
    if 12.55 <= t < 15.05:                     # a "?" heart on her chest
        u = (t - 12.55) / 0.6; f = 1 - ease((t - 14.6) / 0.45)
        put(o, QH, W / 2 + 10, 640, ease(u * 1.4) * f, (0.8 + 0.2 * back(u)) * (1 + 0.05 * math.sin((t - 12.5) * 5)))
    if 67.6 <= t < 71.4:                       # one on each of them
        f = 1 - ease((t - 70.95) / 0.45)
        for k, x in enumerate([235, 445, 650, 860]):
            u = (t - 67.6 - k * 0.25) / 0.55; put(o, QH_S, x, 560, ease(u * 1.4) * f, 0.8 + 0.2 * back(u))

# --- common belief: an old person / a young person
C_OLD, C_YNG = circle_photo("old_hands", 340, 0.5, 0.45), circle_photo("young_man_laugh", 340, 0.5, 0.42)
RING_R = red_ring(340)
def draw_myth(o, t):
    if not (6.40 <= t < 11.30): return
    fade = 1 - ease((t - 10.85) / 0.45)
    a, dy = enter(t, 6.5); put(o, MY_LBL, W / 2, 150 + dy, a * fade)
    a, dy = enter(t, 7.6); put(o, MY_T, W / 2, 240 + dy, a * fade)
    for x, C, L_, t_in in [(300, C_OLD, MY_L1, 6.8), (780, C_YNG, MY_L2, 7.1)]:
        a, dy = enter(t, t_in); put(o, C, x, 520 + dy, a * fade); put(o, L_, x, 735 + dy, a * fade)
    if t >= 9.45: put(o, RED_H, 300 + 120, 520 + 120, ease((t - 9.45) / 0.4) * fade, 1 + 0.08 * max(0, math.sin((t - 9.5) * 7)))
    if t >= 10.22:
        u = ease((t - 10.22) / 0.4)
        put(o, RING_R, 780, 520, u * fade); put(o, RED_H, 780 + 120, 520 + 120, u * fade, 1 + 0.1 * math.sin((t - 10.2) * 8) ** 2)
        put(o, MY_STAMP, W / 2, 520, ease((t - 10.22) / 0.3) * fade, 1.0 + 0.5 * (1 - ease((t - 10.22) / 0.35)), -10)

# --- age chart keeps its shape; real faces instead of figures
PY_M, PY_W = circle_photo("young_man_beard", 150, 0.55, 0.40), circle_photo("young_woman", 150, 0.5, 0.33)

# --- no pain / no symptoms over the photo
NP_P, NS_P = pill("No pain", F("Black", 64), (24, 30, 46)), pill("No symptoms", F("Black", 64), (24, 30, 46))
def draw_nopain(o, t):
    if not (30.95 <= t < 34.60): return
    fade = 1 - ease((t - 34.15) / 0.45)
    for y, Pp, t_in in [(250, NP_P, 32.55), (400, NS_P, 33.25)]:
        a, dy = enter(t, t_in - 0.35); x = 120 + Pp.shape[1] / 2 + 50
        put(o, Pp, x, y + dy, a * fade)
        if t >= t_in:
            u = (t - t_in) / 0.45; put(o, NX, 120, y, ease(u * 1.5) * fade, 0.8 + 0.2 * back(u))
    a, dy = enter(t, 33.85); put(o, NP_END, W / 2, 790 + dy, a * fade)

def draw_gauge(o, t): return
def draw_prevention(o, t):
    if not (25.15 <= t < 26.70): return
    fade = 1 - ease((t - 26.40) / 0.30)
    a, dy = enter(t, 25.20); put(o, PV_PRE, W / 2, 230 + dy, a * fade)
    u = ease((t - 25.25) / 0.7); put(o, PV_SHIELD, W / 2, 430, u * fade, 0.7 + 0.3 * u)
    z = 0.55 + 0.45 * ease((t - 25.35) / 0.6) + 0.10 * max(0, t - 25.95)
    put(o, PV_WORD, W / 2, 680, ease((t - 25.35) / 0.4) * fade, z)

# --- 1 in 3: three real young faces, the third ringed red
FACES = [circle_photo("young_man_beard", 195, 0.55, 0.40), circle_photo("young_woman", 195, 0.5, 0.33),
         circle_photo("young_man_laugh", 195, 0.5, 0.42, ring=(255, 76, 76), rw=11)]

# --- 25 -> 45 timeline with a face at each end
C25, C45 = circle_photo("young_man_laugh", 210, 0.5, 0.42), circle_photo("man_45", 210, 0.5, 0.36, ring=(255, 76, 76), rw=9)
def draw_timeline(o, t):
    t0, t1 = TL
    if not (t0 <= t < t1): return
    fade = 1 - ease((t - (t1 - 0.30)) / 0.30)
    a, dy = enter(t, 34.70); put(o, TL_T1, W / 2, 160 + dy, a * fade)
    xa, xb, y = 200, 880, 580
    u_ax = ease((t - 34.9) / 0.6)
    if u_ax > 0:
        x1 = int(xa + (xb - xa) * u_ax)
        o[y - 3:y + 3, xa:x1] = o[y - 3:y + 3, xa:x1] * (1 - 0.5 * fade) + np.array(GREY, np.float32) * 0.5 * fade
    u_fill = ease((t - 39.6) / 2.0)
    if u_fill > 0:
        x1 = int(xa + (xb - xa) * u_fill)
        grad = np.linspace(0, 1, xb - xa)[None, :x1 - xa, None]
        col = np.array([255, 190, 110], np.float32) * (1 - grad) + np.array(RED, np.float32) * grad
        o[y - 9:y + 9, xa:x1] = o[y - 9:y + 9, xa:x1] * (1 - fade) + col * fade
        a2, dy2 = enter(t, 40.2); put(o, TL_MID, W / 2, y - 70 + dy2, a2 * fade)
    for (age_t, x, C, lab, txt) in [(35.30, xb, C45, TL_45L, TL_45T), (39.58, xa, C25, TL_25L, TL_25T)]:
        if t < age_t: continue
        u = (t - age_t) / 0.45; al = ease(u * 1.4) * fade
        put(o, C, x, 380, al, 0.85 + 0.15 * back(u))
        col = RED if x == xb else (255, 190, 110)
        dot = np.zeros((60, 60, 4), np.float32); cv2.circle(dot, (30, 30), 24, (*[c / 255 for c in col], 1.0), -1, cv2.LINE_AA)
        cv2.circle(dot, (30, 30), 10, (1, 1, 1, 1), -1, cv2.LINE_AA)
        put(o, dot, x, y, al); put(o, lab, x, y + 58, al); put(o, txt, x, y + 108, al)
    a3, dy3 = enter(t, 42.05); put(o, TL_SUD, W / 2, 810 + dy3, a3 * fade)

# --- young heart attacks over a Mumbai crowd; the line rises on "uncommon"
def draw_rise(o, t):
    t0, t1 = RISE
    if not (t0 <= t < t1): return
    fade = 1 - ease((t - (t1 - 0.30)) / 0.30)
    a, dy = enter(t, 57.70); put(o, RISE_1, W / 2, 170 + dy, a * fade)
    u = ease((t - 63.9) / 1.8)
    if u <= 0: return
    xa, xb, yb, yt = 190, 890, 800, 520
    pts = []
    for k in range(80):
        v = k / 79
        if v > u: break
        pts.append((xa + (xb - xa) * v, yb - 20 - (yb - yt) * (max(0, v - 0.45) / 0.55) ** 1.8))
    if len(pts) > 1:
        lay = np.zeros((H, W, 4), np.float32)
        cv2.line(lay, (xa, yb), (xb, yb), (0.85, 0.88, 0.95, 0.8), 3, cv2.LINE_AA)
        for p0, p1 in zip(pts, pts[1:]):
            v = (p0[0] - xa) / (xb - xa); c = (1.0, 0.30 + 0.4 * (1 - v), 0.30, 1.0) if v > 0.45 else (0.9, 0.92, 0.97, 1.0)
            cv2.line(lay, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), c, 10, cv2.LINE_AA)
        al = lay[..., 3:4] * fade; o[:] = o * (1 - al) + lay[..., :3] * 255 * al
    put(o, RISE_L1, 360, yb - 50, ease((t - 64.3) / 0.4) * fade)
    if u > 0.75: put(o, RISE_L2, xb - 60, yt - 40, ease((u - 0.75) / 0.25) * fade)

# ---------------------------------------------------------------- captions (source seconds)
CAPS = [
    (0.00, "I really want to understand"), (1.50, "why ^young^ people nowadays"), (3.68, "are facing this problem"),
    (5.00, "of ^heart attack^"), (6.46, "Because they have that concept"), (8.28, "that only ^old people^"),
    (9.50, "get *heart attack*,"), (10.22, "not young."), (11.46, "So the gap here is"), (13.70, "they are ^unaware^"),
    (14.76, "of the ^condition^"), (16.08, "of their heart,"), (16.74, "their _heart health_,"),
    (18.48, "their _cardiovascular health_."), (19.50, "Age group of ^25 to 45^ years old."), (21.50, "Absolutely. Okay."),
    (22.94, "Those people, they don't see"), (24.50, "the need of signing up"), (26.12, "for ^prevention^."),
    (26.50, "\"I am young,"), (27.76, "mujhe kuch nahi hoga.\""), (28.96, "Aisa aap kehna chah rahe hain?"),
    (30.26, "Exactly."), (31.12, "They don't see the need"), (32.02, "because they don't have ^pain^,"),
    (33.36, "they don't have any ^symptoms^."), (34.34, "If someone is having"), (35.06, "*heart attack* at 45,"),
    (37.42, "that means he or she"), (38.70, "has developed that"), (39.58, "^heart disease^ at 25,"),
    (42.08, "so it doesn't happen ^suddenly^."), (43.20, "One third of the population"), (44.88, "in India,"),
    (45.88, "who represented ^STEMI^,"), (47.74, "which is a *severe heart attack*,"), (49.70, "it's called"),
    (50.18, "*major coronary artery block*,"), (54.10, "they were ^under the age of 50^."), (57.46, "So, we know that"),
    (58.78, "younger population is getting"), (60.50, "*heart attack*,"), (61.08, "but we're so hyper-focused on it"),
    (64.18, "because traditionally"), (65.06, "it was ^uncommon^."), (67.10, "So young people"),
    (68.22, "don't know their ^heart health^."), (71.06, "^Where do they stand?^"),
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
END_OUT = omap(END_SRC); TOTAL_OUT = END_OUT + 5.4
def finish(o, t_out):
    if t_out >= END_OUT:
        a = ease((t_out - END_OUT) / 0.6); o[:] = o * (1 - a) + end_frame(t_out - END_OUT) * a
    return o
for ts, fr in source_stream():
    t_out = n / FPS
    if t_out >= TOTAL_OUT: break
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
    draw_photos(o, ts)
    draw_panel(o, ts); draw_timeline(o, ts); draw_rise(o, ts)
    draw_myth(o, ts); draw_pyramid(o, ts); draw_prevention(o, ts); draw_nopain(o, ts); draw_gauge(o, ts)
    ci = max([i for i, c in enumerate(CAP_T) if c <= t_out + 1e-6], default=None)
    if ci is not None:
        c0 = CAP_T[ci]; c1 = CAP_T[ci + 1] if ci + 1 < len(CAP_T) else TOTAL
        if t_out < min(c1, c0 + 2.8):
            u = ease((t_out - c0) / 0.10); put(o, CAP_IMGS[ci], W / 2, CAP_Y, 1.0, 0.94 + 0.06 * u)
    finish(o, t_out)
    if PREVIEW:
        cv2.imwrite(os.path.join(TMP, f"pv_{ts:05.2f}.png"), cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
    else:
        enc.stdin.write(np.clip(o, 0, 255).astype(np.uint8).tobytes())
    n += 1
while n / FPS < TOTAL_OUT - 1e-6:            # the end card runs on past the last frame of the conversation
    o = end_frame(n / FPS - END_OUT)
    if PREVIEW:
        if any(abs(n / FPS - p) < 0.5 / FPS for p in PREVIEW): cv2.imwrite(os.path.join(TMP, f"pv_out{n / FPS:05.2f}.png"), cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
    else:
        enc.stdin.write(np.clip(o, 0, 255).astype(np.uint8).tobytes())
    n += 1
if enc: enc.stdin.close(); enc.wait()
print("wrote", OUT, n, "frames", round(n / FPS, 2), "s")
