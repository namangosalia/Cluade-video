"""AnginaX Meta ad, landscape, original podcast frame (1280x720, no crop / zoom):
black-and-white trailer -> 1 s black -> main clip with small bottom captions and explainer images -> the HeartPass icon (a dot circling it) + 'Get Your HeartPass(TM)' (2.5 s).

- trailer: the host's "we only see a cardiologist on the stretcher, that line really hit me" (split-screen clip,
  upscaled from 640x360 to the main clip's 1280x720, dark black & white with grain)
- main (Naman_Video_7_1): pauses shortened to a breath; the word "death" is cut (with its "is happening,"), and the
  overlapping repeat after "...the stage of angina" is cut
- images SNAP in over the dimmed video while Naman says the thing: angina / chest pain, bypass surgery, angioplasty. "Reaching the stage of angina" is an animated graph: a red risk line
  climbs to the angina stage; then a blue "with prevention" line stays under it and "50% saved" pops.
- captions: small, white, at the bottom (red = disease, blue = good); a dark band hides the podcast's own subtitles
"""
import json, os, subprocess, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
OUT = os.path.join(HERE, "output", "anginax_meta_ad_16x9.mp4")
W, H, FPS, SR = 1280, 720, 25, 48000
INTER = "/usr/share/fonts/opentype/inter/"
WHITE, RED, BLUE = (255, 255, 255), (240, 72, 72), (88, 170, 255)
def F(n, s): return ImageFont.truetype(INTER + n, s)
def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def back(x):
    x = min(max(x, 0.0), 1.0); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------------------------------------------------------------- sources: audio + pause trimming
def load_audio(path):
    p = os.path.join(TMP, "x.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ac", "1", "-ar", str(SR), p], check=True)
    w = wave.open(p); return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

def plan(a, words, forced, min_pause=0.40):
    dur = len(a) / SR; a16 = a[::3]
    rms = np.array([20 * np.log10(np.sqrt(np.mean(a16[i:i + 400] ** 2)) + 1e-9) for i in range(0, len(a16), 160)])
    sil = min(-30.0, float(np.percentile(rms[rms > -90], 90)) - 20.0)
    ends = [wd[1] for wd in words if wd[2].strip().endswith((".", "?", "!"))]
    cuts, s_ = list(forced), None
    for i, q in enumerate(np.append(rms < sil, False)):
        if q and s_ is None: s_ = i
        if not q and s_ is not None:
            q0, q1 = s_ / 100, i / 100
            if q1 - q0 >= min_pause:
                k = 0.40 if any(e - 0.2 <= q0 <= e + 0.35 for e in ends) else 0.26
                if q1 - q0 > k: cuts.append((q0 + k / 2, q1 - k / 2))
            s_ = None
    keep, t0 = [], 0.0
    for s, e in sorted(cuts):
        if s > t0 + 0.04: keep.append((t0, s))
        t0 = max(t0, e)
    keep.append((t0, dur))
    return keep

TR = dict(path=os.path.join(HERE, "trailer", "raw", "part1.mp4"), words=json.load(open(os.path.join(HERE, "trailer", "words.json"))))
MN = dict(path=os.path.join(HERE, "raw", "part1.mp4"), words=json.load(open(os.path.join(HERE, "words.json"))))
for S, forced in ((TR, []), (MN, [(20.06, 20.90), (27.42, 30.02), (36.18, 36.68)])):
    S["a"] = load_audio(S["path"]); S["keep"] = plan(S["a"], S["words"], forced)
    S["len"] = sum(e - s for s, e in S["keep"])
BLACK, CTA_HOLD = 1.0, 2.5
T_MAIN = TR["len"] + BLACK
BODY_END = T_MAIN + MN["len"]
TOTAL = BODY_END + CTA_HOLD
def out_of(S, t):
    acc = 0.0
    for s, e in S["keep"]:
        if t < s: return acc
        if t <= e: return acc + t - s
        acc += e - s
    return acc
def src_of(S, tn):
    acc = 0.0
    for s, e in S["keep"]:
        if tn <= acc + (e - s): return s + tn - acc
        acc += e - s
    return S["keep"][-1][1]
TWm = lambda i: T_MAIN + out_of(MN, MN["words"][i][0])          # absolute output time of main word i (start)
TEm = lambda i: T_MAIN + out_of(MN, MN["words"][i][1])          # ... (end)
TWt = lambda i: out_of(TR, TR["words"][i][0]); TEt = lambda i: out_of(TR, TR["words"][i][1])
print(f"trailer {TR['len']:.1f}s, main {MN['len']:.1f}s, total {TOTAL:.1f}s")

# ---------------------------------------------------------------- video frames
for S in (TR, MN):
    S["cap"] = cv2.VideoCapture(S["path"]); S["N"] = int(S["cap"].get(7)); S["fps"] = S["cap"].get(5); S["pos"] = 0; S["cur"] = None
def frame(S, tn):
    k = min(int(round(src_of(S, tn) * S["fps"])), S["N"] - 1)
    if S["pos"] != k: S["cap"].set(cv2.CAP_PROP_POS_FRAMES, k)
    ok, f = S["cap"].read(); S["pos"] = k + 1
    if ok: S["cur"] = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
    o = S["cur"].astype(np.float32)
    if o.shape[1] != W: o = cv2.resize(o, (W, H), interpolation=cv2.INTER_LANCZOS4)
    return o
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.55 * np.clip(((_xx - W / 2) / (W * 0.62)) ** 2 + ((_yy - H / 2) / (H * 0.62)) ** 2, 0, 1))[..., None]
LUT = np.interp(np.arange(256), [0, 64, 128, 204, 255], [0, 31, 102, 199, 240]).astype(np.float32)
rng_v = np.random.default_rng(3)
def bw(o):                                                        # dark cinematic black & white + grain
    o = o * 1.5 - cv2.GaussianBlur(o, (0, 0), 1.6) * 0.5            # offset the 2x upscale softness
    g = np.clip(o @ np.array([0.299, 0.587, 0.114], np.float32), 0, 255)
    g = LUT[g.astype(np.uint8)] * VIG[..., 0] + rng_v.normal(0, 7, (H, W)).astype(np.float32)
    return np.repeat(g[..., None], 3, 2)

# ---------------------------------------------------------------- layers
def put(fr, L, x, y, a):
    x, y = int(x), int(y)
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + L.shape[1]), min(H, y + L.shape[0])
    if x1 <= x0 or y1 <= y0 or a <= 0: return
    L = L[y0 - y:y1 - y, x0 - x:x1 - x]; al = L[..., 3:4] * a
    fr[y0:y1, x0:x1] = fr[y0:y1, x0:x1] * (1 - al) + L[..., :3] * 255 * al
def rounded_mask(w_, h_, r):
    m = Image.new("L", (w_, h_), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w_ - 1, h_ - 1), int(r), fill=255)
    return (np.asarray(m).astype(np.float32) / 255)[..., None]
def shadow(fr, x, y, w_, h_, a):
    m = Image.new("L", (int(w_) + 60, int(h_) + 60), 0)
    ImageDraw.Draw(m).rounded_rectangle((30, 40, 30 + int(w_), 40 + int(h_)), 14, fill=190)
    s_ = (np.asarray(m.filter(ImageFilter.GaussianBlur(15))).astype(np.float32) / 255)[..., None]
    x, y = int(x) - 30, int(y) - 30
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + s_.shape[1]), min(H, y + s_.shape[0])
    fr[y0:y1, x0:x1] *= (1 - s_[y0 - y:y1 - y, x0 - x:x1 - x] * 0.8 * a)
F_TAG = F("Inter-Bold.otf", 26)
def tag_layer(text, col):
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); tw_ = int(d0.textlength(text, font=F_TAG)) + 34
    img = Image.new("RGBA", (tw_, 46), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, tw_ - 1, 45), 10, fill=(10, 14, 24, 235)); d.rectangle((0, 9, 4, 37), fill=col + (255,))
    d.text((18, 7), text, font=F_TAG, fill=(255, 255, 255, 255))
    return np.asarray(img).astype(np.float32) / 255

# ---------------------------------------------------------------- the explainer images
IMG = {n: cv2.cvtColor(cv2.imread(os.path.join(HERE, "img", f)), cv2.COLOR_BGR2RGB).astype(np.float32)
       for n, f in [(1, "01_chest_pain.png"), (3, "03_bypass.png"), (4, "04_angioplasty.png")]}
BIG_MAXW, BIG_MAXH, BIG_C = 960, 520, (640, 330)
EVENTS = [  # (t_in, t_out, label, image, crop, colour)
    (TWm(29) - 0.1, TEm(40) + 0.35, "Angina  ·  chest pain", 1, None, RED),
    (TWm(128) - 0.1, TWm(133) - 0.12, "Bypass surgery", 3, None, RED),
    (TWm(133) - 0.1, TEm(136) + 0.45, "Angioplasty", 4, None, RED),
]
EV = []
for t_in, t_out, lab, n, crop, col in EVENTS:
    img = IMG[n] if crop is None else IMG[n][crop[1]:crop[3], crop[0]:crop[2]]
    ih, iw = img.shape[:2]; sc = min(BIG_MAXW / iw, BIG_MAXH / ih)
    bw_, bh_ = int(iw * sc) // 2 * 2, int(ih * sc) // 2 * 2
    EV.append(dict(big=cv2.resize(img, (int(bw_ * 1.04), int(bh_ * 1.04)), interpolation=cv2.INTER_AREA), bw=bw_, bh=bh_,
                   t_in=t_in, t_out=t_out, tag=tag_layer(lab, col)))
OUTD = 0.22
def draw_image(fr, e, tn):
    if tn < e["t_out"]:
        p = back((tn - e["t_in"]) / 0.24); sc = 0.86 + 0.14 * p; a = min(1.0, (tn - e["t_in"]) / 0.08)
    else:
        u = (tn - e["t_out"]) / OUTD; sc = 1.0 - 0.12 * ease(u); a = 1 - ease(u)
    bw_, bh_ = int(e["bw"] * sc), int(e["bh"] * sc)
    drift = 1.0 + 0.04 * ease((tn - e["t_in"]) / max(0.5, e["t_out"] - e["t_in"]))     # slow push inside the frame
    big = e["big"]; ch, cw = int(big.shape[0] / 1.04 / drift), int(big.shape[1] / 1.04 / drift)
    y0, x0 = (big.shape[0] - ch) // 2, (big.shape[1] - cw) // 2
    rgb = cv2.resize(big[y0:y0 + ch, x0:x0 + cw], (bw_, bh_), interpolation=cv2.INTER_AREA)
    fl = max(0.0, 1 - (tn - e["t_in"]) / 0.14) * 0.45
    rgb = rgb * (1 - fl) + 255 * fl
    x, y = BIG_C[0] - bw_ / 2, BIG_C[1] - bh_ / 2
    shadow(fr, x, y, bw_, bh_, a)
    m = rounded_mask(bw_, bh_, 14) * a
    fr[int(y):int(y) + bh_, int(x):int(x) + bw_] = fr[int(y):int(y) + bh_, int(x):int(x) + bw_] * (1 - m) + rgb * m
    ta = ease((tn - e["t_in"] - 0.12) / 0.2) * a
    put(fr, e["tag"], x, y - 56 - int(8 * (1 - ta)), ta)

# ---------------------------------------------------------------- animated graph: risk climbing to the angina stage
G_IN, G_RED1 = TWm(68) - 0.1, TEm(78)
G_BLUE0, G_BADGE, G_OUT = TWm(100) - 0.05, TWm(112) - 0.05, TEm(117) + 0.5
CW_, CH_ = 960, 520; CX, CY = BIG_C[0] - CW_ // 2, BIG_C[1] - CH_ // 2
PX0, PX1, PY0, PY1 = 110, 900, 120, 440                      # plot area inside the card
Y_ANG = 150
def card_base():
    img = Image.new("RGBA", (CW_, CH_), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, CW_ - 1, CH_ - 1), 22, fill=(9, 18, 38, 245), outline=(70, 150, 255, 255), width=2)
    fT, fS, fL = F("Inter-Bold.otf", 30), F("Inter-Medium.otf", 20), F("Inter-SemiBold.otf", 21)
    d.text((36, 26), "Heart risk over the years", font=fT, fill=(255, 255, 255, 255))
    d.line((PX0, PY1, PX1, PY1), fill=(150, 170, 200, 255), width=2); d.line((PX0, PY0 - 20, PX0, PY1), fill=(150, 170, 200, 255), width=2)
    for i, lab in enumerate(["Age 30", "40", "50", "60"]):
        x = PX0 + (PX1 - PX0) * i / 3
        d.line((x, PY1, x, PY1 + 8), fill=(150, 170, 200, 255), width=2)
        tw_ = d.textlength(lab, font=fS); d.text((x - tw_ / 2, PY1 + 16), lab, font=fS, fill=(190, 205, 225, 255))
    for x in range(PX0, PX1, 22): d.line((x, Y_ANG, x + 12, Y_ANG), fill=RED + (255,), width=3)       # dashed: angina stage
    tw_ = d.textlength("Angina stage", font=fL); d.text((PX1 - tw_, Y_ANG - 34), "Angina stage", font=fL, fill=RED + (255,))
    return np.asarray(img).astype(np.float32) / 255
CARD = card_base()
xs_ = np.linspace(0, 1, 240)
RED_Y = PY1 - 20 - (PY1 - 20 - Y_ANG) * (np.exp(2.6 * xs_) - 1) / (np.exp(2.6) - 1)
BLUE_Y = PY1 - 20 - 95 * (1 - np.exp(-3.2 * xs_))
def grad_col(u):                                            # green -> yellow -> red along the line
    return np.interp(u, [0, 0.45, 1], [70, 245, 240]), np.interp(u, [0, 0.45, 1], [210, 200, 64]), np.interp(u, [0, 0.45, 1], [110, 60, 64])
F_LAB = F("Inter-SemiBold.otf", 21)
def text_layer(t, col, f=F_LAB, pad=0):
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); tw_ = int(d0.textlength(t, font=f)) + 4
    img = Image.new("RGBA", (tw_, f.size + 12), (0, 0, 0, 0)); ImageDraw.Draw(img).text((2, 2), t, font=f, fill=col + (255,))
    return np.asarray(img).astype(np.float32) / 255
L_NOPREV = text_layer("Without prevention", RED); L_PREV = text_layer("With prevention", BLUE)
def badge():
    f = F("Inter-Bold.otf", 30); t = "50% saved"
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); tw_ = int(d0.textlength(t, font=f)) + 44
    img = Image.new("RGBA", (tw_, 58), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, tw_ - 1, 57), 29, fill=BLUE + (255,)); d.text((22, 9), t, font=f, fill=(255, 255, 255, 255))
    return np.asarray(img).astype(np.float32) / 255
BADGE = badge()
def draw_graph(fr, tn):
    if tn < G_OUT:
        p = back((tn - G_IN) / 0.26); sc = 0.88 + 0.12 * p; a = min(1.0, (tn - G_IN) / 0.08)
    else:
        u = (tn - G_OUT) / OUTD; sc = 1 - 0.12 * ease(u); a = 1 - ease(u)
    lay = np.zeros((CH_, CW_, 3), np.float32); card = CARD.copy()
    pr = ease((tn - G_IN - 0.25) / max(0.8, G_RED1 - G_IN - 0.25))            # red line drawn to the angina stage
    pb = ease((tn - G_BLUE0) / 1.4)
    dim_red = 1 - 0.45 * pb
    n = max(2, int(len(xs_) * pr))
    pts = np.stack([PX0 + (PX1 - PX0) * xs_[:n], RED_Y[:n]], 1)
    glow = np.zeros_like(lay)
    for j in range(n - 1):
        r_, g_, b_ = grad_col(xs_[j])
        p0, p1 = tuple(int(v) for v in pts[j]), tuple(int(v) for v in pts[j + 1])
        cv2.line(lay, p0, p1, (r_ * dim_red, g_ * dim_red, b_ * dim_red), 5, cv2.LINE_AA)
        cv2.line(glow, p0, p1, (r_, g_, b_), 14, cv2.LINE_AA)
    if pr > 0.02 and pb < 1:
        tip = tuple(int(v) for v in pts[-1]); r_, g_, b_ = grad_col(xs_[n - 1])
        cv2.circle(lay, tip, 9, (255, 255, 255), -1, cv2.LINE_AA); cv2.circle(lay, tip, 9, (r_, g_, b_), 3, cv2.LINE_AA)
        if pr > 0.985:                                                         # it hits the angina stage: a red flash ring
            k = min(1.0, (tn - (G_RED1)) / 0.5) if tn > G_RED1 else 0.0
            cv2.circle(glow, tip, int(12 + 40 * k), RED, 4, cv2.LINE_AA)
    if pb > 0:
        nb = max(2, int(len(xs_) * pb))
        ptsb = np.stack([PX0 + (PX1 - PX0) * xs_[:nb], BLUE_Y[:nb]], 1).astype(np.int32)
        cv2.polylines(lay, [ptsb], False, BLUE, 5, cv2.LINE_AA); cv2.polylines(glow, [ptsb], False, BLUE, 14, cv2.LINE_AA)
        cv2.circle(lay, tuple(ptsb[-1]), 9, (255, 255, 255), -1, cv2.LINE_AA)
    lay += cv2.GaussianBlur(glow, (0, 0), 9) * 0.55 * (1 - 0.4 * pb)
    m = np.clip(lay.max(2, keepdims=True) / 255, 0, 1)
    card[..., :3] = card[..., :3] * (1 - m) + np.clip(lay / 255, 0, 1) * m
    full = card.copy()
    def blit(L, x, y, al):
        x, y = int(x), int(y); hh, ww = L.shape[:2]; aa = L[..., 3:4] * al
        full[y:y + hh, x:x + ww, :3] = full[y:y + hh, x:x + ww, :3] * (1 - aa) + L[..., :3] * aa
        full[y:y + hh, x:x + ww, 3:4] = np.maximum(full[y:y + hh, x:x + ww, 3:4], aa)
    blit(L_NOPREV, 770 - L_NOPREV.shape[1], 226, ease((tn - G_IN - 0.9) / 0.3))
    blit(L_PREV, PX1 - L_PREV.shape[1], BLUE_Y[-1] + 14, ease((tn - G_BLUE0 - 0.8) / 0.3))
    if tn >= G_BADGE:
        bp = back((tn - G_BADGE) / 0.3); B = cv2.resize(BADGE, (max(2, int(BADGE.shape[1] * (0.6 + 0.4 * bp))), max(2, int(BADGE.shape[0] * (0.6 + 0.4 * bp)))))
        blit(B, PX0 + 240 - B.shape[1] / 2, PY1 - 175 - B.shape[0] / 2, min(1, (tn - G_BADGE) / 0.08))
    if abs(sc - 1) > 0.003: full = cv2.resize(full, (int(CW_ * sc), int(CH_ * sc)), interpolation=cv2.INTER_AREA)
    x, y = BIG_C[0] - full.shape[1] / 2, BIG_C[1] - full.shape[0] / 2
    shadow(fr, x, y, full.shape[1], full.shape[0], a)
    fl = max(0.0, 1 - (tn - G_IN) / 0.14) * 0.4
    full[..., :3] = full[..., :3] * (1 - fl) + fl
    put(fr, full, x, y, a)

def dim_at(tn):
    d = 0.0
    for t0, t1 in [(e["t_in"], e["t_out"]) for e in EV] + [(G_IN, G_OUT)]:
        if t0 <= tn < t1 + OUTD: d = max(d, ease((tn - t0) / 0.15) * (1 - ease((tn - t1) / OUTD)))
    return d

# ---------------------------------------------------------------- captions: small, bottom
F_CAP = F("Inter-SemiBold.otf", 29)
dd = ImageDraw.Draw(Image.new("L", (1, 1)))
BAND_Y, BAND_H = 560, 160
def cap_layer(text):
    toks, col = [], WHITE
    for raw in text.split():
        if raw.startswith("{"): col = RED
        if raw.startswith("["): col = BLUE
        toks.append((raw.strip("{}[]").replace("{", "").replace("[", ""), col))
        if "}" in raw or "]" in raw: col = WHITE
    sp = dd.textlength(" ", font=F_CAP)
    lw = sum(dd.textlength(t, font=F_CAP) for t, _ in toks) + sp * (len(toks) - 1)
    img = Image.new("RGBA", (W, BAND_H), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = (W - lw) / 2
    for t, c in toks:
        d.text((x + 1, 103), t, font=F_CAP, fill=(0, 0, 0, 160)); d.text((x, 101), t, font=F_CAP, fill=c + (255,))
        x += dd.textlength(t, font=F_CAP) + sp
    return np.asarray(img).astype(np.float32) / 255
SENT_T = [(0, 10, "As you said, we only see a cardiologist {on the stretcher,}"), (11, 15, "that line really hit me.")]
SENT_M = [(0, 4, "So, what does AnginaX do?"), (5, 9, "How does it prevent it?"), (10, 14, "What exactly are you doing?"),
          (15, 19, "What problem are you solving?"), (20, 32, "I want to solve the problem of: no one should be feeling {angina.}"),
          (33, 40, "Okay. No one should be feeling {chest pain.}"), (41, 43, "And AnginaX means?"), (44, 47, "Chest pain ko X karna."),
          (48, 52, "No one has {chest pain.}"), (53, 59, "We completely remove angina from medical literature,"),
          (60, 67, "that angina, no one should be feeling."), (68, 78, "Or no one should be reaching the {stage of angina.}"),
          (100, 117, "If they don't reach it, then at least [50% people] will be saved."),
          (118, 127, "The instant {cardiac arrest} is happening, it will stop."),
          (128, 136, "Bypass surgeries are not there, angioplasty is not there,"), (137, 141, "how can we [prevent] that?"),
          (142, 155, "Of course, we are not saying you should stop your acute care settings."),
          (156, 159, "That's for emergency. Right."), (160, 164, "ICU is kept for accidents."),
          (165, 170, "It should be for [emergency only.]")]
def build_caps(sent, tw, te, end):
    out = []
    for i, (w0, w1, text) in enumerate(sent):
        s, e = tw(w0) - 0.05, te(w1) + 0.4
        if i + 1 < len(sent):
            nx = tw(sent[i + 1][0]) - 0.05
            if nx - e < 0.6 or e > nx: e = nx
        out.append([s, e, cap_layer(text)])
    out[-1][1] = end
    return out
CAPS = build_caps(SENT_T, TWt, TEt, TR["len"]) + build_caps(SENT_M, TWm, TEm, BODY_END)
_g = np.linspace(0, 1, BAND_H, dtype=np.float32)
BAND_LIGHT = (0.55 * np.clip(_g * 1.6, 0, 1) ** 1.3)[:, None, None]
BAND_HEAVY = (0.25 + 0.75 * np.clip(_g * 4.0, 0, 1))[:, None, None]
SUB_END = T_MAIN + out_of(MN, 6.6)                          # the podcast's question subtitles are on screen until ~6.4 s

# ---------------------------------------------------------------- end card
def make_headline():                                        # "Get Your HeartPass(TM)" under the icon (HeartPass in blue)
    f = F("Inter-Bold.otf", 54); ftm = F("Inter-SemiBold.otf", 22); parts = [("Get Your ", WHITE), ("HeartPass", BLUE)]
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); tw_ = int(sum(d0.textlength(t, font=f) for t, _ in parts) + d0.textlength("TM", font=ftm)) + 12
    img = Image.new("RGBA", (tw_, 78), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = 4
    for t, c in parts:
        d.text((x, 4), t, font=f, fill=c + (255,)); x += d0.textlength(t, font=f)
    d.text((x + 3, 10), "TM", font=ftm, fill=BLUE + (255,))
    return np.asarray(img).astype(np.float32) / 255
HEAD = make_headline()
ICON_S, ORBIT_R = 112, 104                                  # HeartPass icon: blue rounded square + white heart, a dot circling it
def make_icon():
    k = 4; S_ = ICON_S * k
    yy, xx = np.mgrid[0:S_, 0:S_].astype(np.float32) / S_
    g = np.clip((xx * 0.55 + yy * 0.45), 0, 1)[..., None]
    rgb = np.array([78, 140, 226], np.float32) * (1 - g) + np.array([128, 196, 240], np.float32) * g
    m = Image.new("L", (S_, S_), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, S_ - 1, S_ - 1), int(S_ * 0.24), fill=255)
    t = np.linspace(0, 2 * np.pi, 400)
    hx = 16 * np.sin(t) ** 3; hy = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    sc = S_ * 0.52 / 34
    heart = Image.new("L", (S_, S_), 0)
    ImageDraw.Draw(heart).polygon([(S_ / 2 + x_ * sc, S_ / 2 + 0.02 * S_ + y_ * sc) for x_, y_ in zip(hx, hy)], fill=255)
    hm = (np.asarray(heart).astype(np.float32) / 255)[..., None]
    rgb = rgb * (1 - hm) + 255 * hm
    out = np.concatenate([rgb / 255, np.asarray(m).astype(np.float32)[..., None] / 255], 2)
    return cv2.resize(out, (ICON_S, ICON_S), interpolation=cv2.INTER_AREA)
ICON = make_icon()
def draw_endcard(u):
    fr = np.zeros((H, W, 3), np.float32)
    cx, cy = W // 2, H // 2 - 70
    ia = min(1.0, u / 0.1); p = back(u / 0.32); sc = 0.7 + 0.3 * p
    ra = ease((u - 0.1) / 0.3)                                # the orbit ring
    ring = np.zeros_like(fr)
    cv2.circle(ring, (cx, cy), ORBIT_R, (150, 190, 235), 2, cv2.LINE_AA)
    fr += ring * 0.55 * ra
    glow = np.zeros_like(fr)
    cv2.circle(glow, (cx, cy), int(ICON_S * 0.62 * sc), (80, 150, 240), -1, cv2.LINE_AA)
    fr += cv2.GaussianBlur(glow, (0, 0), 26) * 0.35 * ia
    L = cv2.resize(ICON, (max(2, int(ICON_S * sc)), max(2, int(ICON_S * sc))), interpolation=cv2.INTER_AREA)
    put(fr, L, cx - L.shape[1] / 2, cy - L.shape[0] / 2, ia)
    ang = np.pi + 2 * np.pi * (u / 2.5)                       # the dot circles the icon slowly: one full turn over the 2.5 s card
    dx, dy = int(cx + ORBIT_R * np.cos(ang)), int(cy + ORBIT_R * np.sin(ang))
    dot = np.zeros_like(fr)
    cv2.circle(dot, (dx, dy), 14, (30, 160, 255), -1, cv2.LINE_AA)
    fr += cv2.GaussianBlur(dot, (0, 0), 7) * 1.2 * ra
    cv2.circle(fr, (dx, dy), 7, tuple(v * ra for v in (60, 175, 255)), -1, cv2.LINE_AA)
    ha = ease((u - 0.25) / 0.3)
    put(fr, HEAD, (W - HEAD.shape[1]) / 2, cy + ORBIT_R + 34 + 14 * (1 - ha), ha)
    return fr

# ---------------------------------------------------------------- audio
def cut_audio(S):
    parts = []
    for s, e in S["keep"]:
        x = S["a"][int(s * SR):int(e * SR)].copy(); f = min(len(x) // 2, int(0.025 * SR))
        if f > 0: x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
        parts.append(x)
    return np.concatenate(parts)
def place(buf, x, t):
    i0 = int(round(t * SR)); buf[i0:i0 + len(x)] += x[:max(0, len(buf) - i0)]
voice = np.zeros(int(TOTAL * SR) + SR, np.float32)
place(voice, cut_audio(TR), 0.0); place(voice, cut_audio(MN), T_MAIN)
sfx = np.zeros_like(voice); rng = np.random.default_rng(5)
def whoosh(t, amp=0.05, d=0.28):
    n = int(d * SR); x = rng.normal(0, 1, n).astype(np.float32)
    x = np.convolve(x, np.ones(18) / 18, mode="same") - np.convolve(x, np.ones(90) / 90, mode="same")
    place(sfx, x * np.sin(np.linspace(0, np.pi, n)) ** 2 * amp, t)
for e in EV: whoosh(max(0, e["t_in"] - 0.06)); whoosh(e["t_out"], 0.025, 0.2)
whoosh(G_IN - 0.06); whoosh(G_OUT, 0.025, 0.2)
whoosh(BODY_END - 0.08, 0.06, 0.24)
def wav_write(p, x):
    with wave.open(p, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
vw, sw = os.path.join(TMP, "voice.wav"), os.path.join(TMP, "sfx.wav"); wav_write(vw, voice); wav_write(sw, sfx)
VOICE = ("highpass=f=70,afftdn=nr=10:nf=-42,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2,highshelf=f=9000:g=1.5,"
         "deesser=i=0.3,acompressor=threshold=0.1:ratio=2.2:attack=8:release=160:makeup=1.4")
mixwav = os.path.join(TMP, "mix.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vw, "-i", sw, "-filter_complex",
                f"[0:a]{VOICE}[v];[v][1:a]amix=inputs=2:normalize=0[m]", "-map", "[m]", "-t", f"{TOTAL:.3f}", mixwav], check=True)
_m = subprocess.run(["ffmpeg", "-hide_banner", "-i", mixwav, "-af", "loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
_j = json.loads(_m[_m.rindex("{"):_m.rindex("}") + 1])
LN = (f"loudnorm=I=-14:TP=-1:LRA=7:measured_I={_j['input_i']}:measured_TP={_j['input_tp']}:measured_LRA={_j['input_lra']}:"
      f"measured_thresh={_j['input_thresh']}:offset={_j['target_offset']}:linear=true")

# ---------------------------------------------------------------- render
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", mixwav, "-map", "0:v", "-map", "1:a", "-af", LN, "-ac", "2", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                        "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT], stdin=subprocess.PIPE)
for fi in range(int(round(TOTAL * FPS))):
    tn = fi / FPS
    if tn < TR["len"]:                                     # black & white trailer
        fr = bw(frame(TR, tn))
        if tn < 0.25: fr *= ease(tn / 0.25)
        fr[BAND_Y:] *= (1 - BAND_LIGHT)
    elif tn < T_MAIN:                                      # one second of black
        fr = np.zeros((H, W, 3), np.float32)
    elif tn < BODY_END:                                    # main
        o = frame(MN, tn - T_MAIN); o = o * 1.15 - cv2.GaussianBlur(o, (0, 0), 1.4) * 0.15
        fr = o
        hv = 1 - ease((tn - SUB_END) / 0.3)
        fr[BAND_Y:] *= (1 - (BAND_HEAVY * hv + BAND_LIGHT * (1 - hv)))
        d = dim_at(tn)
        if d > 0: fr[:BAND_Y] *= (1 - 0.55 * d); fr[BAND_Y:] *= (1 - 0.3 * d)
        for e in EV:
            if e["t_in"] <= tn < e["t_out"] + OUTD: draw_image(fr, e, tn)
        if G_IN <= tn < G_OUT + OUTD: draw_graph(fr, tn)
    else:                                                  # end card: HeartPass icon + "Get Your HeartPass(TM)"
        fr = draw_endcard(tn - BODY_END)
    if tn < BODY_END:
        for s, e, L in CAPS:
            if s <= tn < e:
                put(fr, L, 0, BAND_Y, ease((tn - s) / 0.12) * (1 - ease((tn - (e - 0.12)) / 0.12))); break
    enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print("wrote", OUT, f"{TOTAL:.2f}s")
