"""Risk-factor explainer (Gunjan Talks podcast clips 5_3, 4_1, 1_3_3_3), landscape, original podcast frame.

As Naman names each risk factor, its image SNAPS in big over the (dimmed) video, holds, then zooms out and flies to
the right-hand rail, where it parks as a small circle; the circles build up into the full "cardiac package".
- images in Naman's order: Lp(a), LDL, ApoB (zoom into the LDL particle's protein), smoking, cigarettes / tobacco
  (the two halves of the smoking-heart image), alcohol, fructose, refined carbs, stress, physical activity (blue: the
  positive one), inflammation, systemic inflammation. (Two images were attached twice; the duplicates are not reused.)
- clip joins are hard snaps (white flash + punch-in), not fades; short whoosh / pop sounds on the snaps
- light pause trimming only; clean bottom captions (white, red = risk, blue = good)
- ends: snap to black, LEARN MORE for 2 s
"""
import json, os, subprocess, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
OUT = os.path.join(HERE, "output", "risk_factors_explainer_16x9.mp4")
W, H, FPS = 1920, 1080, 25
POP = os.path.join(REPO, "assets", "fonts", "poppins-latin-800-normal.woff")
POP7 = os.path.join(REPO, "assets", "fonts", "poppins-latin-700-normal.woff")
INTER = "/usr/share/fonts/opentype/inter/"
WHITE, RED, BLUE = (255, 255, 255), (240, 72, 72), (88, 170, 255)
def F(n, s): return ImageFont.truetype(INTER + n, s)
def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def back(x):                                              # ease-out with a little overshoot (the "snap")
    x = min(max(x, 0.0), 1.0); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------------------------------------------------------------- sources
parts = [os.path.join(HERE, "raw", f"part{i}.mp4") for i in (1, 2, 3)]
comb = os.path.join(TMP, "combined.mkv")
fc = "".join(f"[{i}:v]fps={FPS},format=yuv420p,setpts=PTS-STARTPTS[v{i}];[{i}:a]aresample=48000,asetpts=PTS-STARTPTS[a{i}];" for i in range(3))
fc += "".join(f"[v{i}][a{i}]" for i in range(3)) + "concat=n=3:v=1:a=1[v][a]"
subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum([["-i", p] for p in parts], []) + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]",
               "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-c:a", "pcm_s16le", comb], check=True)
durs = [float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True,
                             text=True).stdout) for p in parts]
JOINS = list(np.cumsum(durs)[:-1])
words = json.load(open(os.path.join(HERE, "words.json")))
wav = os.path.join(TMP, "a.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", comb, "-ac", "1", "-ar", "16000", wav], check=True)
w = wave.open(wav); a16 = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
DUR = len(a16) / 16000

# ---------------------------------------------------------------- edit: long pauses shortened to a breath
rms = np.array([20 * np.log10(np.sqrt(np.mean(a16[i:i + 400] ** 2)) + 1e-9) for i in range(0, len(a16), 160)])
SIL = min(-30.0, float(np.percentile(rms[rms > -90], 90)) - 20.0)
ends = [wd[1] for wd in words if wd[2].strip().endswith((".", "?", "!"))]
cuts, s_ = [], None
for i, q in enumerate(np.append(rms < SIL, False)):
    if q and s_ is None: s_ = i
    if not q and s_ is not None:
        q0, q1 = s_ / 100, i / 100
        if q1 - q0 >= 0.40:
            k = 0.40 if any(e - 0.2 <= q0 <= e + 0.35 for e in ends) else 0.26
            if q1 - q0 > k: cuts.append((q0 + k / 2, q1 - k / 2))
        s_ = None
keep, t0 = [], 0.0
for s, e in sorted(cuts):
    if s > t0 + 0.04: keep.append((t0, s))
    t0 = max(t0, e)
keep.append((t0, DUR))
BODY = sum(e - s for s, e in keep)
def out_of(t):
    acc = 0.0
    for s, e in keep:
        if t < s: return acc
        if t <= e: return acc + t - s
        acc += e - s
    return acc
def src_of(tn):
    acc = 0.0
    for s, e in keep:
        if tn <= acc + (e - s): return s + tn - acc
        acc += e - s
    return keep[-1][1]
OUT_JOINS = [out_of(j) for j in JOINS]
CTA_HOLD = 2.0
TOTAL = BODY + CTA_HOLD
TW = lambda i: out_of(words[i][0])
print(f"{len(keep)} pieces, body {BODY:.1f}s (raw {DUR:.1f}s)")

# ---------------------------------------------------------------- video frames
cap = cv2.VideoCapture(comb); SW, SH = int(cap.get(3)), int(cap.get(4)); N = int(cap.get(7))
_pos, _cur = [0], [None]
def frame_at(k):
    if _pos[0] != k: cap.set(cv2.CAP_PROP_POS_FRAMES, k)
    ok, f = cap.read(); _pos[0] = k + 1
    if ok: _cur[0] = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
    return _cur[0]
def video(tn, z=1.0):
    src = frame_at(min(int(round(src_of(tn) * FPS)), N - 1))
    if z > 1.0001:
        cw, ch = SW / z, SH / z; x0, y0 = (SW - cw) / 2, (SH - ch) * 0.4
        src = src[int(y0):int(y0 + ch), int(x0):int(x0 + cw)]
    o = cv2.resize(src, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    return o * 1.2 - cv2.GaussianBlur(o, (0, 0), 1.6) * 0.2

# ---------------------------------------------------------------- images: (word, label, file, crop box in px or None, colour)
def load(n):
    import glob
    return cv2.cvtColor(cv2.imread(sorted(glob.glob(os.path.join(HERE, "img", f"{n:02d}_*")))[0]), cv2.COLOR_BGR2RGB)
IM = {n: load(n) for n in range(1, 14)}
EVENTS = [(52, "Lp(a)", 1, None, RED), (75, "LDL", 2, None, RED), (78, "ApoB", 2, (440, 180, 940, 560), RED),
          (82, "Smoking", 3, None, RED), (90, "Cigarettes", 4, (0, 0, 350, 379), RED), (96, "Tobacco", 4, (350, 0, 700, 379), RED),
          (101, "Alcohol", 5, None, RED), (105, "Fructose", 7, None, RED), (114, "Refined carbs", 9, None, RED),
          (121, "Stress", 10, None, RED), (128, "Activity", 11, None, BLUE), (133, "Inflammation", 12, None, RED),
          (144, "Systemic inflammation", 13, None, RED)]
BIG_MAXW, BIG_MAXH, BIG_C = 1360, 680, (800, 470)
CIRC, PITCH = 92, 118
NRING = 13
RING_SIDE, RING_R = (1590.0, 480.0), 222.0                  # the ring sits on the right, beside the speaker
RING_MID = (900.0, 470.0)                                   # ... and moves to the centre for "the whole package"
def ring_state(tn):
    """ring centre, radius scale, rotation (rad) at time tn"""
    if "PKG" not in globals(): return RING_SIDE, 1.0, 0.0
    a = ease((tn - PKG[0]) / 0.7) * (1 - ease((tn - PKG_END) / 0.7))
    cx = RING_SIDE[0] + (RING_MID[0] - RING_SIDE[0]) * a; cy = RING_SIDE[1] + (RING_MID[1] - RING_SIDE[1]) * a
    return (cx, cy), 1.0 + 0.45 * a, 0.035 * tn                  # a very slow rotation all along
def slot(i, tn=0.0):                                        # i-th place around the ring (clockwise from the top)
    (cx, cy), k, rot = ring_state(tn)
    ang = -np.pi / 2 + 2 * np.pi * i / NRING + rot
    return (cx + RING_R * k * np.cos(ang), cy + RING_R * k * np.sin(ang)), k
EV = []
for i, (wi, lab, n, crop, col) in enumerate(EVENTS):
    img = IM[n] if crop is None else IM[n][crop[1]:crop[3], crop[0]:crop[2]]
    ih, iw = img.shape[:2]; sc = min(BIG_MAXW / iw, BIG_MAXH / ih)
    t_in = TW(wi) - 0.08
    nxt = TW(EVENTS[i + 1][0]) - 0.08 if i + 1 < len(EVENTS) else t_in + 2.6
    hold_end = min(t_in + 2.4, max(t_in + 0.75, nxt - 0.30))
    EV.append(dict(img=img.astype(np.float32), lab=lab, col=col, bw=iw * sc, bh=ih * sc, t_in=t_in, t_fly=hold_end, idx=i))
FLY = 0.42

def rounded_mask(w_, h_, r):
    m = Image.new("L", (w_, h_), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w_ - 1, h_ - 1), max(0, int(r)), fill=255)
    return (np.asarray(m).astype(np.float32) / 255)[..., None]
def cover(img, w_, h_):
    ih, iw = img.shape[:2]; s_ = max(w_ / iw, h_ / ih)
    r = cv2.resize(img, (max(1, int(iw * s_ + 1)), max(1, int(ih * s_ + 1))), interpolation=cv2.INTER_AREA)
    y0, x0 = (r.shape[0] - h_) // 2, (r.shape[1] - w_) // 2
    return r[y0:y0 + h_, x0:x0 + w_]
F_TAG = ImageFont.truetype(POP, 40); F_SMALL = F("Inter-SemiBold.otf", 17)
def tag_layer(text, col):
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); tw_ = int(d0.textlength(text, font=F_TAG)) + 44
    img = Image.new("RGBA", (tw_, 66), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, tw_ - 1, 65), 14, fill=(10, 14, 24, 235)); d.rectangle((0, 12, 6, 54), fill=col + (255,))
    d.text((24, 6), text, font=F_TAG, fill=(255, 255, 255, 255))
    return np.asarray(img).astype(np.float32) / 255
def circle_thumb(e):
    d = CIRC; th = cover(e["img"], d, d)
    m = rounded_mask(d, d, d / 2)
    img = np.zeros((d + 20, d + 20, 4), np.float32)
    ring = Image.new("RGBA", (d + 20, d + 20), (0, 0, 0, 0)); dr = ImageDraw.Draw(ring)
    dr.ellipse((4, 4, d + 15, d + 15), outline=e["col"] + (255,), width=4)
    ring = np.asarray(ring).astype(np.float32) / 255
    img[10:10 + d, 10:10 + d, :3] = th / 255; img[10:10 + d, 10:10 + d, 3:4] = m
    a = ring[..., 3:4]; out = img.copy()
    out[..., :3] = img[..., :3] * (1 - a) + ring[..., :3] * a; out[..., 3:4] = np.maximum(img[..., 3:4], a)
    return out
for e in EV:
    e["tag"] = tag_layer(e["lab"], e["col"]); e["thumb"] = circle_thumb(e)

def put(fr, L, x, y, a):
    x, y = int(x), int(y)
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + L.shape[1]), min(H, y + L.shape[0])
    if x1 <= x0 or y1 <= y0: return
    L = L[y0 - y:y1 - y, x0 - x:x1 - x]; al = L[..., 3:4] * a
    fr[y0:y1, x0:x1] = fr[y0:y1, x0:x1] * (1 - al) + L[..., :3] * 255 * al
def put_rgb(fr, rgb, mask, x, y, a):
    x, y = int(x), int(y)
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + rgb.shape[1]), min(H, y + rgb.shape[0])
    if x1 <= x0 or y1 <= y0: return
    rgb = rgb[y0 - y:y1 - y, x0 - x:x1 - x]; al = mask[y0 - y:y1 - y, x0 - x:x1 - x] * a
    fr[y0:y1, x0:x1] = fr[y0:y1, x0:x1] * (1 - al) + rgb * al
SHADOW_CACHE = {}
def shadow(fr, x, y, w_, h_, r, a):
    key = (int(w_), int(h_), int(r))
    if key not in SHADOW_CACHE:
        m = Image.new("L", (int(w_) + 80, int(h_) + 80), 0)
        ImageDraw.Draw(m).rounded_rectangle((40, 52, 40 + int(w_), 52 + int(h_)), max(0, int(r)), fill=190)
        SHADOW_CACHE.clear(); SHADOW_CACHE[key] = (np.asarray(m.filter(ImageFilter.GaussianBlur(20))).astype(np.float32) / 255)[..., None]
    s_ = SHADOW_CACHE[key]; x, y = int(x) - 40, int(y) - 40
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + s_.shape[1]), min(H, y + s_.shape[0])
    fr[y0:y1, x0:x1] *= (1 - s_[y0 - y:y1 - y, x0 - x:x1 - x] * 0.8 * a)

def draw_events(fr, tn):
    dim = 0.0
    for e in EV:                                           # background dims while a big image is up
        if e["t_in"] <= tn < e["t_fly"] + FLY * 0.6:
            dim = max(dim, ease((tn - e["t_in"]) / 0.15) * (1 - ease((tn - e["t_fly"]) / (FLY * 0.6))))
    ra = ease((tn - PKG[0]) / 0.7) * (1 - ease((tn - PKG_END) / 0.7))   # dim while the ring is in the centre
    dim = max(dim, 0.8 * ra)
    if dim > 0: fr *= (1 - 0.55 * dim)
    # the ring line: drawn as far as the circles have arrived, closing into a full circle with the last one
    parked = [e for e in EV if tn >= e["t_fly"] + FLY]
    if parked:
        (rcx, rcy), rk, rot = ring_state(tn)
        last = parked[-1]["idx"]; done = len(parked) == NRING
        a0 = -90 + np.degrees(rot); a1 = a0 + (360 if done else 360 * last / NRING)
        if done:
            close = ease((tn - (EV[-1]["t_fly"] + FLY)) / 0.6); a1 = a0 + 360 * (12 / 13 + close / 13)
        lay = np.zeros_like(fr)
        cv2.ellipse(lay, (int(rcx), int(rcy)), (int(RING_R * rk), int(RING_R * rk)), 0, a0, a1, (255, 255, 255), 3, cv2.LINE_AA)
        fr += lay * 0.55
        if done and tn < EV[-1]["t_fly"] + FLY + 0.9:              # a glow pulse when the circle closes
            g = np.sin(min(1, (tn - (EV[-1]["t_fly"] + FLY)) / 0.9) * np.pi)
            glow = np.zeros_like(fr)
            cv2.circle(glow, (int(rcx), int(rcy)), int(RING_R * rk), (120, 200, 255), 14, cv2.LINE_AA)
            fr += cv2.GaussianBlur(glow, (0, 0), 14) * 0.8 * g
    for ei, e in enumerate(EV):                            # parked circles
        tp = e["t_fly"] + FLY
        if tn >= tp:
            pulse = 0.0
            if PKG[0] <= tn < PKG[1]:                     # "the entire combination ... the whole package": a ripple
                ph = (tn - PKG[0]) * 2.2 - ei * 0.12
                pulse = max(0.0, np.sin(np.clip(ph, 0, 1) * np.pi))
            land = max(0.0, 1 - (tn - tp) / 0.35)
            (cx, cy), rk = slot(e["idx"], tn)
            L = e["thumb"]; sc = rk * (1.0 + 0.10 * pulse + 0.12 * land * np.sin(min(1, (tn - tp) / 0.35) * np.pi))
            if abs(sc - 1) > 0.005: L = cv2.resize(L, (int(L.shape[1] * sc), int(L.shape[0] * sc)), interpolation=cv2.INTER_AREA)
            put(fr, L, cx - L.shape[1] / 2, cy - L.shape[0] / 2, 1.0)
            if land > 0:                                   # landing ring
                rr = int(CIRC / 2 + 8 + 34 * (1 - land))
                cv2.circle(fr, (int(cx), int(cy)), rr, tuple(float(v) * land for v in e["col"]) , 3, cv2.LINE_AA)
    for e in EV:                                           # big image + flight
        if not (e["t_in"] <= tn < e["t_fly"] + FLY): continue
        if tn < e["t_fly"]:
            p = back((tn - e["t_in"]) / 0.24)
            sc = 0.86 + 0.14 * p; a = min(1.0, (tn - e["t_in"]) / 0.08)
            bw, bh = e["bw"] * sc, e["bh"] * sc
            zoom = 1.0 + 0.035 * ease((tn - e["t_in"]) / max(0.5, e["t_fly"] - e["t_in"]))   # slow drift inside the frame
            rgb = cover(e["img"], int(bw * zoom), int(bh * zoom))
            rgb = rgb[(rgb.shape[0] - int(bh)) // 2:(rgb.shape[0] - int(bh)) // 2 + int(bh), (rgb.shape[1] - int(bw)) // 2:(rgb.shape[1] - int(bw)) // 2 + int(bw)]
            x, y = BIG_C[0] - bw / 2, BIG_C[1] - bh / 2
            shadow(fr, x, y, bw, bh, 18, a)
            m = rounded_mask(rgb.shape[1], rgb.shape[0], 18)
            fl = max(0.0, 1 - (tn - e["t_in"]) / 0.14) * 0.45          # white flash on the snap
            rgb = rgb * (1 - fl) + 255 * fl
            put_rgb(fr, rgb, m, x, y, a)
            ta = ease((tn - e["t_in"] - 0.12) / 0.2)
            put(fr, e["tag"], x, y - 80 - int(10 * (1 - ta)), ta)           # above the image, not over its own text
        else:
            u = ease((tn - e["t_fly"]) / FLY)
            cx0, cy0 = BIG_C; (cx1, cy1), _ = slot(e["idx"], tn)
            cx = cx0 + (cx1 - cx0) * u; cy = cy0 + (cy1 - cy0) * u - 120 * np.sin(u * np.pi)   # a small arc
            asp0 = e["bw"] / e["bh"]; asp = asp0 + (1 - asp0) * u
            hh = e["bh"] + (CIRC - e["bh"]) * u; ww = hh * asp
            r = 18 + (min(ww, hh) / 2 - 18) * u
            rgb = cover(e["img"], max(2, int(ww)), max(2, int(hh)))
            m = rounded_mask(rgb.shape[1], rgb.shape[0], r)
            shadow(fr, cx - ww / 2, cy - hh / 2, ww, hh, r, 1 - u)
            put_rgb(fr, rgb, m, cx - ww / 2, cy - hh / 2, 1.0)
PKG = (TW(146) - 0.1, TW(154))
PKG_END = 1e9                                               # the circle stays in the centre to the end

# ---------------------------------------------------------------- captions (bottom band; covers the podcast's own subtitles)
SENT = [(0, 12, "About {25%} of heart attacks are under 40–50 years of age,"), (13, 19, "which is a very big number."),
        (20, 31, "So this started happening at an early age, which didn't happen before."),
        (32, 44, "Why do you think this is happening now, at such an early age?"),
        (45, 59, "As I mentioned, {Lp(a)} is the marker in Indian South Asians."), (60, 65, "So that's one of the factors."),
        (66, 72, "There are {risk factors} for heart attacks."), (73, 78, "What is your LDL? What is your ApoB?"),
        (79, 83, "What is your smoking status?"), (84, 92, "How many cigarettes do you smoke?"),
        (93, 97, "What is your tobacco consumption?"), (98, 102, "What is your alcohol consumption?"),
        (103, 110, "How much fructose are you taking in your diet?"), (111, 118, "How much refined carbs are in your diet?"),
        (119, 124, "How much stress are you taking?"), (125, 129, "What is your [physical activity?]"),
        (130, 136, "What is the inflammation in your body?"), (137, 145, "How much is driving your systemic inflammation?"),
        (146, 153, "The entire combination, the whole package, the [cardiac package,]"),
        (154, 158, "doesn't come in the {echocardiogram.}"), (159, 162, "Of course, that's true."),
        (163, 169, "Blockages ko [identify] karne ka tarika kya hai?")]
F_CAP = F("Inter-SemiBold.otf", 44)
dd = ImageDraw.Draw(Image.new("L", (1, 1)))
BAND_Y, BAND_H = 860, 220
def cap_layer(text):
    toks, col = [], WHITE
    for raw in text.split():
        if raw.startswith("{"): col = RED
        if raw.startswith("["): col = BLUE
        toks.append((raw.replace("{", "").replace("}", "").replace("[", "").replace("]", ""), col))
        if "}" in raw or "]" in raw: col = WHITE
    sp = dd.textlength(" ", font=F_CAP); xs = []
    lw = sum(dd.textlength(t, font=F_CAP) for t, _ in toks) + sp * (len(toks) - 1)
    img = Image.new("RGBA", (W, BAND_H), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = (W - lw) / 2 - 110   # centred on the stage, clear of the rail
    for t, c in toks:
        d.text((x, 120), t, font=F_CAP, fill=c + (255,)); x += dd.textlength(t, font=F_CAP) + sp
    return np.asarray(img).astype(np.float32) / 255
caps = []
for i, (w0, w1, text) in enumerate(SENT):
    s, e = TW(w0) - 0.05, out_of(words[w1][1]) + 0.4
    if i + 1 < len(SENT):
        nx = TW(SENT[i + 1][0]) - 0.05
        if nx - e < 0.6: e = nx
    caps.append((s, e, cap_layer(text)))
caps[-1] = (caps[-1][0], BODY, caps[-1][2])
_g = np.linspace(0, 1, BAND_H, dtype=np.float32)
BAND = (0.15 + 0.80 * np.clip(_g * 2.6, 0, 1))[:, None, None]

# ---------------------------------------------------------------- end card: black, LEARN MORE
def make_cta(text):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1))); f = F("Inter-SemiBold.otf", 42); track = 6
    widths = [d.textlength(ch, font=f) for ch in text]; t_w = sum(widths) + track * (len(text) - 1)
    pw, ph, pad = int(t_w + 160), 116, 34
    img = Image.new("RGBA", (pw + 2 * pad, ph + 2 * pad), (0, 0, 0, 0)); dr = ImageDraw.Draw(img)
    dr.rounded_rectangle((pad, pad, pad + pw, pad + ph), ph // 2, fill=(255, 255, 255, 255))
    x = pad + (pw - t_w) / 2; asc, desc = f.getmetrics(); y = pad + (ph - (asc + desc)) / 2 + 2
    for ch, wd in zip(text, widths):
        dr.text((x, y), ch, font=f, fill=(20, 22, 26, 255)); x += wd + track
    return np.asarray(img).astype(np.float32) / 255
CTA = make_cta("LEARN MORE")

# ---------------------------------------------------------------- audio: voice + soft whoosh / pop on the snaps
cutwav = os.path.join(TMP, "cut.wav")
fl_ = "".join(f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.025,afade=t=out:st={max(0, e - s - 0.025):.3f}:d=0.025[a{i}];"
              for i, (s, e) in enumerate(keep)) + "".join(f"[a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=0:a=1,apad=whole_dur={TOTAL:.3f}[a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", comb, "-filter_complex", fl_, "-map", "[a]", "-ar", "48000", "-t", f"{TOTAL:.3f}", cutwav], check=True)
SR = 48000; sfx = np.zeros(int(TOTAL * SR) + SR, np.float32); rng = np.random.default_rng(5)
def whoosh(t, amp=0.05, d=0.28):
    n = int(d * SR); x = rng.normal(0, 1, n).astype(np.float32)
    x = np.convolve(x, np.ones(18) / 18, mode="same") - np.convolve(x, np.ones(90) / 90, mode="same")     # band-limited
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    i0 = int(t * SR); sfx[i0:i0 + n] += x * env * amp
def pop(t, amp=0.06):
    n = int(0.07 * SR); tt = np.arange(n) / SR
    i0 = int(t * SR); sfx[i0:i0 + n] += np.sin(2 * np.pi * 880 * tt) * np.exp(-tt / 0.015) * amp
for e in EV:
    whoosh(max(0, e["t_in"] - 0.06)); pop(e["t_fly"] + FLY - 0.03)
for j in OUT_JOINS: whoosh(max(0, j - 0.08), 0.07, 0.24)
whoosh(BODY - 0.08, 0.07, 0.24)
sfxwav = os.path.join(TMP, "sfx.wav")
with wave.open(sfxwav, "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(sfx, -1, 1) * 32767).astype("<i2").tobytes())
VOICE = ("highpass=f=70,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2,highshelf=f=9000:g=1.5,"
         "deesser=i=0.3,acompressor=threshold=0.1:ratio=2.2:attack=8:release=160:makeup=1.4")
mixwav = os.path.join(TMP, "mix.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", cutwav, "-i", sfxwav, "-filter_complex",
                f"[0:a]{VOICE}[v];[1:a]aresample=48000[s];[v][s]amix=inputs=2:normalize=0[m]", "-map", "[m]", "-t", f"{TOTAL:.3f}", mixwav], check=True)
_m = subprocess.run(["ffmpeg", "-hide_banner", "-i", mixwav, "-af", "loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
_j = json.loads(_m[_m.rindex("{"):_m.rindex("}") + 1])
LN = (f"loudnorm=I=-14:TP=-1:LRA=7:measured_I={_j['input_i']}:measured_TP={_j['input_tp']}:measured_LRA={_j['input_lra']}:"
      f"measured_thresh={_j['input_thresh']}:offset={_j['target_offset']}:linear=true")

# ---------------------------------------------------------------- render
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", mixwav, "-map", "0:v", "-map", "1:a", "-af", LN, "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                        "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-colorspace", "bt709", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT],
                       stdin=subprocess.PIPE)
for fi in range(int(round(TOTAL * FPS))):
    tn = fi / FPS
    if tn < BODY:
        z, flash = 1.0, 0.0
        for j in OUT_JOINS:                                # hard snap at each clip join: punch-in + white flash
            if j <= tn < j + 0.35:
                z = 1.0 + 0.07 * (1 - ease((tn - j) / 0.35)); flash = max(flash, 0.55 * (1 - (tn - j) / 0.14))
        fr = video(tn, z)
        if tn < 0.3: fr = fr * ease(tn / 0.3)
        fr[BAND_Y:BAND_Y + BAND_H] *= (1 - BAND)
        draw_events(fr, tn)
        for s, e, L in caps:
            if s <= tn < e:
                put(fr, L, 0, BAND_Y, ease((tn - s) / 0.12) * (1 - ease((tn - (e - 0.12)) / 0.12))); break
        if flash > 0: fr = fr * (1 - flash) + 255 * flash
    else:
        u = tn - BODY
        fr = np.zeros((H, W, 3), np.float32)              # snap to black
        if u < 0.12: fr += 255 * 0.5 * (1 - u / 0.12)
        p = back(u / 0.3)
        sc = 0.9 + 0.1 * p
        L = cv2.resize(CTA, (int(CTA.shape[1] * sc), int(CTA.shape[0] * sc)), interpolation=cv2.INTER_AREA)
        put(fr, L, (W - L.shape[1]) / 2, (H - L.shape[0]) / 2, min(1.0, u / 0.1))
    enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print("wrote", OUT)
