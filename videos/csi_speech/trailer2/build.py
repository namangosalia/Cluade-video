#!/usr/bin/env python3
"""Inspirational trailer (STYLE=gold: gold/white reference look, STYLE=blue: tracked-white + bold-blue look) from Naman's finalized edit (trailer2/in.mp4).
Spoken content untouched: the edit is only split at its own silent joins to place black title screens.
Ivory (#F2EFE6) serif typography on pure black, gentle camera drift on the speaker footage."""
import os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
W, H, FPS, SR = 1080, 1920, 30, 48000
SRC = "in2.mp4"                                         # finalized edit v2 (no "Imagine a nation", no fades)
TMP = "../.tmp/t2"; os.makedirs(TMP, exist_ok=True)
F_CORM, F_CINZEL = "../fonts/Cormorant.ttf", "../fonts/Cinzel.ttf"
F_SANS = "../fonts/Unbounded.ttf"                       # wide, heavy display sans (stand-in for Druk Wide / Monument Extended)
IVORY = np.array([0xFA, 0xF7, 0xF5], np.float32) / 255          # Ice white #F5F7FA (BGR)

def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

# ------------------------------------------------------------------ timeline
# ("card", name, dur) | ("black", dur) | ("video", a, b, fade_in, pause, fade_out, audio_until)
#   video: plays source a..b; then holds the last frame for pause+fade_out while fading to black;
#   audio_until lets the speech run on under the held/fading frame (else silence after b).
AGE = "age.mp4"                                         # complete "one third ... below age 50 ... age 35" clip
SEQ = [   # every message: 2 s in total (words fade up, then slowly grow toward you, then fade back to the speaker)
    ("card", "leading", 2.0),
    ("card", "how", 2.0),
    # ("video", src, a, b, fade_in, pause, fade_out, audio_until, dissolve_from_previous)
    ("video", SRC, 0.00, 6.43, 0.45, 0.00, 0.00, None, False),     # But these are not numbers ... our communities.
    ("video", AGE, 0.00, 7.04, 0.00, 0.00, 0.00, None, True),      # One third ... below age 50. Many had not even reached to age 35.
    ("video", SRC, 9.43, 26.03, 0.00, 0.00, 0.45, None, True),     # At the age ... without realizing it.
    ("card", "heart", 2.0),
    ("video", SRC, 26.03, 34.27, 0.45, 0.25, 0.45, None, False),   # Something has to change ... assess it episodically?
    ("card", "question1", 2.0),
    ("card", "question2", 2.0),
    ("video", SRC, 34.27, 61.45, 0.45, 1.00, 1.20, 63.20, False),  # India has ... save a billion lives. (pause on his face, Thank you.)
    ("black", 0.30),
    ("card", "history", 2.0),
    ("card", "billion", 2.0),
    ("card", "brand", 2.6) if os.environ.get("STYLE", "gold") != "blue" else ("card", "cta", 3.4),
]
DISSOLVE = [27.27, 39.57, 47.17]                # clip joins inside the edit -> soft dissolve instead of a hard cut
DISS_D = 0.40

# ------------------------------------------------------------------ camera: a distinct move on every shot
# (start, end, zoom0, zoom1, x0, x1)  x = horizontal offset of the framing centre, fraction of frame width
SHOTS = [(0.00, 6.43, 1.04, 1.16, 0.000, 0.020),      # push in, drifting right
         (9.43, 26.03, 1.05, 1.21, 0.025, -0.020),    # long slow push in, drifting left
         (26.03, 27.27, 1.12, 1.17, 0.000, 0.010),
         (27.27, 34.27, 1.21, 1.06, 0.000, 0.000),    # the question: pull back to reveal
         (34.27, 39.57, 1.05, 1.15, -0.022, 0.022),   # push in, drifting right
         (39.57, 47.17, 1.11, 1.17, 0.025, -0.025),   # lateral glide
         (47.17, 63.50, 1.04, 1.25, 0.000, 0.000)]    # climax: long building push toward his face
FACE_Y = 0.34                                          # his face/upper chest sits here in the source frame
SHOTS_BY = {AGE: [(0.00, 7.10, 1.15, 1.03, -0.015, 0.010)]}    # age clip: pull back
def cam_at(s, src=SRC):
    for s0, s1, z0, z1, x0, x1 in SHOTS_BY.get(src, SHOTS):
        if s0 <= s < s1 or (s1 == SHOTS[-1][1] and s >= s0):
            u = min(1.0, max(0.0, (s - s0) / (s1 - s0))); e = 0.45 * u + 0.55 * smooth(u)   # steady glide, soft ends
            return z0 + (z1 - z0) * e, x0 + (x1 - x0) * e
    return 1.05, 0.0
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((_xx - W / 2) / (W / 2)) ** 2 * 0.9 + ((_yy - H / 2) / (H / 2)) ** 2)
VIGNETTE = (1 - 0.30 * np.clip(_r / 1.25, 0, 1) ** 2.4)[..., None].astype(np.float32)   # subtle cinema vignette

def camera(fr, s, src=SRC):
    h, w = fr.shape[:2]; z, xo = cam_at(s, src); sc = W / w * z
    px, py = (0.5 + xo) * w, FACE_Y * h                 # source point that lands at the output anchor
    ox, oy = W * 0.5, H * FACE_Y
    px = min(max(px, ox / sc), w - (W - ox) / sc); py = min(max(py, oy / sc), h - (H - oy) / sc)   # never show an edge
    M = np.float32([[sc, 0, ox - sc * px], [0, sc, oy - sc * py]])
    o = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    return (o.astype(np.float32) * VIGNETTE).astype(np.uint8)

# ------------------------------------------------------------------ typography (two looks, chosen with STYLE=gold|blue)
STYLE = os.environ.get("STYLE", "gold")
INTER = "/usr/share/fonts/opentype/inter/"
GOLD, YELLOW, WHITE, BLUE = (222, 184, 110), (255, 221, 0), (255, 255, 255), (70, 174, 240)
def font(path, size, wght=None):
    f = ImageFont.truetype(path, size)
    if wght:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f
# role -> (font path, size, weight, RGB colour, tracking as fraction of size, force caps)
ROLES = {
    "gold": {"lead": (INTER + "Inter-Bold.otf", 64, None, WHITE, 0.0, False),
             "ital": ("../fonts/PlayfairDisplay-Italic.ttf", 96, 700, GOLD, 0.0, False),
             "big":  ("../fonts/BarlowSemiCondensed-ExtraBold.ttf", 165, None, GOLD, 0.012, True),
             "hi":   ("../fonts/BarlowSemiCondensed-ExtraBold.ttf", 190, None, YELLOW, 0.015, True),
             "huge": ("../fonts/BarlowSemiCondensed-ExtraBold.ttf", 280, None, GOLD, 0.01, True),
             "brand": ("../fonts/PlayfairDisplay-Italic.ttf", 190, 700, GOLD, 0.0, False)},
    "blue": {"lead": (INTER + "Inter-SemiBold.otf", 44, None, (236, 239, 243), 0.20, True),
             "ital": ("../fonts/Montserrat.ttf", 140, 800, BLUE, -0.01, True),
             "big":  ("../fonts/Montserrat.ttf", 140, 800, BLUE, -0.01, True),
             "hi":   ("../fonts/Montserrat.ttf", 150, 800, BLUE, -0.01, True),
             "huge": ("../fonts/Montserrat.ttf", 250, 800, BLUE, -0.01, True),
             "brand": ("../fonts/Montserrat.ttf", 170, 800, BLUE, -0.01, False),
             "card":  ("../fonts/Montserrat.ttf", 118, 800, BLUE, -0.005, True),
             "cap":   ("../fonts/Montserrat.ttf", 84, 800, BLUE, 0.0, True),
             "cta_s": (INTER + "Inter-SemiBold.otf", 46, None, (40, 52, 66), 0.22, True),
             "cta":   ("../fonts/Montserrat.ttf", 150, 800, (24, 132, 214), -0.01, False),
             "capb":  ("../fonts/Montserrat.ttf", 100, 800, BLUE, 0.0, True),
             "num":   ("../fonts/Montserrat.ttf", 170, 800, BLUE, -0.01, True),
             "yr":    ("../fonts/Montserrat.ttf", 240, 800, BLUE, -0.01, True)}}[STYLE]
ALIGN_LEFT = False
MARGIN = 62

CARDS = {   # screens: rows of (role, text)
    "leading":   [("lead", "A man"), ("big", "Leading"), ("big", "the Change")],
    "how":       [("lead", "In how the world"), ("big", "Prevents"), ("hi", "Heart Attacks.")],
    "heart":     [("lead", "Every heart"), ("big", "Matters.")],
    "question1": [("lead", "One"), ("big", "Question.")],
    "question2": [("lead", "Challenging decades of"), ("big", "Conventional"), ("big", "Thinking.")],
    "history":   [("lead", "History is ours"), ("big", "to Change.")],
    "billion":   [("lead", "Let's save a"), ("hi", "Billion Lives.")],
    "brand":     [("brand", "AnginaX")],
}
if STYLE == "blue":   # cinematic message screens: centred lines, one bold blue voice, slow push-in (not the caption layout)
    CARDS = {"leading":   [("card", "A Man Leading"), ("card", "the Change")],
             "how":       [("card", "In How the World"), ("card", "Prevents"), ("card", "Heart Attacks.")],
             "heart":     [("card", "Every Heart"), ("card", "Matters.")],
             "question1": [("card", "One Question.")],
             "question2": [("card", "Challenging"), ("card", "Decades of"), ("card", "Conventional"), ("card", "Thinking.")],
             "history":   [("card", "History Is Ours"), ("card", "to Change.")],
             "billion":   [("card", "Let's Save a"), ("card", "Billion Lives.")],
             "brand":     [("brand", "AnginaX")],
             "cta":       [("cta_s", "Learn More"), ("cta", "anginaX.ai")]}
CARD_K = 1.25                                          # screens are set larger than on-video captions
SLOW = {"brand": 0.8}
FADE_IN, FADE_OUT = 0.50, 0.40

# key-word captions on the speaker: (source, start, end, rows) in source time
CAPS = [(AGE, 2.24, 3.75, [("lead", "Below age"), ("huge", "50")]), (AGE, 5.78, 7.00, [("lead", "Not even"), ("huge", "35")]),
        (SRC, 2.32, 3.38, [("lead", "These are"), ("big", "Families")]), (SRC, 3.42, 3.96, [("big", "Brothers")]), (SRC, 3.98, 4.62, [("big", "Sisters")]),
        (SRC, 4.66, 5.02, [("big", "Friends")]), (SRC, 5.04, 5.40, [("big", "Colleagues")]), (SRC, 5.42, 6.35, [("lead", "Our"), ("big", "Communities")]),
        (SRC, 12.04, 13.00, [("lead", "Build their"), ("big", "Careers")]), (SRC, 15.04, 16.25, [("lead", "Raising"), ("big", "Families")]),
        (SRC, 17.92, 20.10, [("lead", "Economic growth of"), ("big", "Our Nation")]),
        (SRC, 23.68, 25.95, [("lead", "Without"), ("big", "Realizing It")]), (SRC, 32.26, 34.25, [("lead", "Why assess it"), ("ital", "episodically?")]),
        (SRC, 34.58, 37.40, [("lead", "Tremendous opportunity"), ("big", "India")]), (SRC, 39.60, 41.10, [("big", "Our People"), ("lead", "Require your help")]),
        (SRC, 41.94, 42.90, [("lead", "Work"), ("big", "Together")]), (SRC, 44.16, 45.45, [("lead", "Our future"), ("ital", "depends on us")]),
        (SRC, 52.38, 54.10, [("lead", "Let them remember"), ("huge", "2027")]), (SRC, 60.52, 62.10, [("lead", "Save a"), ("hi", "Billion Lives")])]
if STYLE == "blue":   # the captions of the approved cut (same words and timing), in the bold blue font
    CAPS = [(AGE, 2.24, 3.75, [("cap", "< Age"), ("num", "50")]), (AGE, 5.78, 7.00, [("cap", "Age"), ("num", "35")]),
            (SRC, 2.32, 3.38, [("capb", "Families")]), (SRC, 3.42, 3.96, [("cap", "Brothers")]), (SRC, 3.98, 4.62, [("cap", "Sisters")]),
            (SRC, 4.66, 5.02, [("cap", "Friends")]), (SRC, 5.04, 5.40, [("cap", "Colleagues")]), (SRC, 5.42, 6.35, [("cap", "Communities")]),
            (SRC, 12.04, 13.00, [("cap", "Careers")]), (SRC, 15.04, 16.25, [("capb", "Families")]), (SRC, 17.92, 20.10, [("cap", "Economic"), ("cap", "Growth")]),
            (SRC, 23.68, 25.95, [("cap", "Without"), ("cap", "Realizing It")]), (SRC, 33.00, 34.25, [("cap", "Episodically?")]),
            (SRC, 34.58, 37.40, [("capb", "India")]), (SRC, 39.60, 41.10, [("capb", "Our People")]), (SRC, 41.94, 42.90, [("cap", "Work"), ("cap", "Together")]),
            (SRC, 44.16, 45.45, [("cap", "Our Future")]), (SRC, 52.38, 54.10, [("yr", "2027")]), (SRC, 60.52, 62.10, [("cap", "A Billion"), ("cap", "Lives")])]
CAP_Y = 0.66                                             # at his tie, below the face

def row_mask(role, text, k=1.0, limit=None):
    path, size, wght, col, trf, caps = ROLES[role]
    t = text.upper() if caps else text; size = int(size * k); limit = limit or (W - 2 * MARGIN)
    while True:
        f1 = font(path, size, wght); tr = trf * size
        wd = sum(f1.getlength(c) for c in t) + tr * (len(t) - 1)
        if wd <= limit: break
        size -= 2
    S = 2; fS = font(path, size * S, wght)
    ref = "H" if (caps or t.isupper() or t.isdigit()) else "Hdg"
    bb = f1.getbbox(ref); top, bot = bb[1], bb[3]
    if role == "ital": bb2 = f1.getbbox("Hhgy"); top, bot = bb2[1], bb2[3]
    pad = 30
    im = Image.new("L", (int(wd * S) + 2 * pad * S, (bot - top) * S + 2 * pad * S), 0); d = ImageDraw.Draw(im); x = pad * S
    for c in t:
        d.text((x, pad * S - top * S), c, font=fS, fill=255); x += fS.getlength(c) + tr * S
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255, bot - top, col, size

def block(rows, k=1.0, gap=None, left=None):
    """Lay rows out into an RGB colour plane + alpha, centred or left-aligned."""
    R = [row_mask(r, t, k) for r, t in rows]; pad = 30
    g = gap if gap is not None else int(18 * k)
    wmax = max(m.shape[1] for m, *_ in R); hsum = sum(h for _, h, _, _ in R) + g * (len(R) - 1) + 2 * pad
    A = np.zeros((hsum, wmax), np.float32); C = np.zeros((hsum, wmax, 3), np.float32); y = 0
    for m, h, col, _ in R:
        x = 0 if (ALIGN_LEFT if left is None else left) else (wmax - m.shape[1]) // 2
        sub = A[y:y + m.shape[0], x:x + m.shape[1]]; upd = m > sub
        C[y:y + m.shape[0], x:x + m.shape[1]][upd] = np.array(col[::-1], np.float32) / 255
        A[y:y + m.shape[0], x:x + m.shape[1]] = np.maximum(sub, m); y += h + g
    SH = np.clip(cv2.GaussianBlur(A, (0, 0), 9) * 0.85, 0, 1)   # soft drop shadow, as in the reference looks
    return C, A, SH

def place(o, C, A, SH, cx, cy, a, sc=1.0, left=None):
    left = ALIGN_LEFT if left is None else left
    """Composite a block onto frame o (uint8 BGR); (cx, cy) = anchor (left edge or centre x, centre y)."""
    if sc != 1.0:
        nw, nh = max(1, int(A.shape[1] * sc)), max(1, int(A.shape[0] * sc))
        C = cv2.resize(C, (nw, nh), interpolation=cv2.INTER_AREA); A = cv2.resize(A, (nw, nh), interpolation=cv2.INTER_AREA); SH = cv2.resize(SH, (nw, nh), interpolation=cv2.INTER_AREA)
    h, w = A.shape; x = int(cx - 30 if left else cx - w / 2); y = int(cy - h / 2)
    xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if xb <= xa or yb <= ya: return o
    a_ = A[ya - y:yb - y, xa - x:xb - x, None] * a; sh = SH[ya - y:yb - y, xa - x:xb - x, None] * a
    reg = o[ya:yb, xa:xb].astype(np.float32)
    reg = reg * (1 - sh) ; reg = reg * (1 - a_) + C[ya - y:yb - y, xa - x:xb - x] * 255 * a_
    o[ya:yb, xa:xb] = np.clip(reg, 0, 255).astype(np.uint8); return o

_capc = {}
def draw_caption(o, src, s):
    for i, (c_src, t0, t1, rows) in enumerate(CAPS):
        if c_src == src and t0 - 0.02 <= s < t1 + 0.22:
            a = smooth((s - t0 + 0.02) / 0.22) * (1 - smooth((s - t1) / 0.22))
            if i not in _capc: _capc[i] = block(rows, gap=30)
            sc = (1 + 0.05 * smooth((s - t0) / max(0.4, t1 - t0 + 0.2))) / 1.05   # subtle 100% -> 105%
            o = place(o, *_capc[i], MARGIN if ALIGN_LEFT else W / 2, H * CAP_Y, a, sc)
    return o

CARD_CENTER = STYLE == "blue"
_r2 = np.sqrt(((_xx - W / 2) / W) ** 2 + ((_yy - H / 2) / H) ** 2)
_rc = np.sqrt((_xx - W / 2) ** 2 + (_yy - H / 2) ** 2) / H               # round distance from centre
LIGHT = np.clip(1.0 - 0.10 * (_r2 / 0.7) ** 2, 0.86, 1.0).astype(np.float32)   # white page, brightest at the centre
def build_card(name):
    if CARD_CENTER: return block(CARDS[name], 1.0, gap=26, left=False)
    return block(CARDS[name], CARD_K, gap=int(22 * CARD_K))

# ------------------------------------------------------------------ end CTA: HeartPass icon + "Get Your HeartPass(TM)"
CTA_BLUE = np.array([0xEF, 0x8D, 0x5B], np.float32) / 255           # #5B8DEF (BGR)
def _cta_layers():
    S = 3; R = 150; cx, cy = W // 2, int(H * 0.455)
    # thin ring
    im = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(im)
    d.ellipse([(cx - R) * S, (cy - R) * S, (cx + R) * S, (cy + R) * S], outline=255, width=int(2.2 * S))
    ring = np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    # rounded-square app icon with a soft top-to-bottom blue gradient
    q = 74; im = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(im)
    d.rounded_rectangle([(cx - q) * S, (cy - q) * S, (cx + q) * S, (cy + q) * S], radius=30 * S, fill=255)
    icon = np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    g = np.clip((np.arange(H, dtype=np.float32) - (cy - q)) / (2 * q), 0, 1)[:, None, None]
    top, bot = np.array([0xF2, 0xA2, 0x72], np.float32) / 255, np.array([0xE6, 0x7E, 0x4A], np.float32) / 255   # #72A2F2 -> #4A7EE6
    icol = top * (1 - g) + bot * g
    # white heart
    t = np.linspace(0, 2 * np.pi, 400); hx = 16 * np.sin(t) ** 3; hy = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    k = 2.55; pts = [((cx + x * k) * S, (cy + 4 + y * k) * S) for x, y in zip(hx, hy)]
    im = Image.new("L", (W * S, H * S), 0); ImageDraw.Draw(im).polygon(pts, fill=255)
    heart = np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    # text: "Get Your " white + "HeartPass" blue + superscript TM
    f = font("../fonts/Montserrat.ttf", 68 * S, 700); fs = font("../fonts/Montserrat.ttf", 30 * S, 600)
    a_, b_, tm = "Get Your ", "HeartPass", "TM"
    wa, wb, wt = f.getlength(a_), f.getlength(b_), fs.getlength(tm)
    x0 = (W * S - (wa + wb + wt + 4 * S)) / 2; ty = int(cy + R + 95) * S; bb = f.getbbox("H")
    mw = Image.new("L", (W * S, H * S), 0); mb = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mw).text((x0, ty - bb[1]), a_, font=f, fill=255)
    ImageDraw.Draw(mb).text((x0 + wa, ty - bb[1]), b_, font=f, fill=255)
    ImageDraw.Draw(mb).text((x0 + wa + wb + 4 * S, ty - bb[1] - 6 * S), tm, font=fs, fill=255)
    tw = np.asarray(mw.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    tb = np.asarray(mb.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    return dict(cx=cx, cy=cy, R=R, ring=ring, icon=icon, icol=icol, heart=heart, tw=tw, tb=tb)
_CTA = {}
def render_cta(u, D):
    if not _CTA: _CTA.update(_cta_layers())
    L = _CTA; cx, cy, R = L["cx"], L["cy"], L["R"]
    a1 = smooth(u / 0.7); a2 = smooth((u - 0.45) / 0.6)              # mark first, then the words
    img = np.zeros((H, W, 3), np.float32)
    img += L["ring"][..., None] * np.array([0.78, 0.66, 0.55], np.float32) * 0.75 * a1    # cool blue-grey ring
    # glowing point of light travelling around the ring (starts at the top)
    ang = -np.pi / 2 + 2 * np.pi * smooth(u / D); px, py = cx + R * np.cos(ang), cy + R * np.sin(ang)
    d2 = (_xx - px) ** 2 + (_yy - py) ** 2
    glow = (np.exp(-d2 / (2 * 7.0 ** 2)) + 0.55 * np.exp(-d2 / (2 * 22.0 ** 2)))[..., None]
    img = img + glow * (CTA_BLUE * 0.9 + 0.25) * a1
    ia = L["icon"][..., None] * a1
    img = img * (1 - ia) + L["icol"] * ia
    ha = L["heart"][..., None] * a1; img = img * (1 - ha) + ha
    img = img * (1 - L["tw"][..., None] * a2) + L["tw"][..., None] * a2
    tb = L["tb"][..., None] * a2; img = img * (1 - tb) + CTA_BLUE * tb
    sc = 0.965 + 0.035 * smooth(u / D)                                # gentle forward drift
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, sc)
    img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC)
    return np.clip(img * 255, 0, 255).astype(np.uint8)

def render_card(name, layers, u, D):
    C, A, SH = layers
    if name == "cta": return render_cta(u, D)
    rv = SLOW.get(name, FADE_IN)
    a = smooth(u / rv) * (1 - smooth((u - (D - FADE_OUT)) / FADE_OUT))
    zk = 0.10 if CARD_CENTER else 0.05                  # cinematic push-in on the message screens
    sc = (1.0 + zk * (0.35 * (u / D) + 0.65 * smooth((u - 0.25) / (D - 0.25)))) / (1 + zk)
    o = np.zeros((H, W, 3), np.uint8)
    if CARD_CENTER: return place(o, C, A, SH, W / 2, H / 2, a, sc, left=False)
    return place(o, C, A, SH, MARGIN if ALIGN_LEFT else W / 2, H / 2, a, sc)

# ------------------------------------------------------------------ media
SIZE = {}
def src_size(src):
    if src not in SIZE:
        b_ = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
        im = cv2.imdecode(np.frombuffer(b_, np.uint8), cv2.IMREAD_COLOR); SIZE[src] = (im.shape[1], im.shape[0])
    return SIZE[src]
def frames(src, a, b):
    fw, fh = src_size(src)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", src, "-t", f"{b - a:.3f}", "-vf", f"fps={FPS}",
                         "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=10 ** 8)
    n, last = int(round((b - a) * FPS)), None
    for i in range(n):
        buf = p.stdout.read(fw * fh * 3)
        if len(buf) == fw * fh * 3: last = np.frombuffer(buf, np.uint8).reshape(fh, fw, 3)
        yield last
    p.kill()

_aud = {}
def audio(src, a, b):
    if src not in _aud:
        _aud[src] = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                                                 capture_output=True).stdout, np.float32).reshape(-1, 2)
    x = _aud[src][int(a * SR):int(b * SR)].copy(); n = int(round((b - a) * SR))
    y = np.zeros((n, 2), np.float32); y[:len(x)] = x[:n]
    k = 240; y[:k] *= np.linspace(0, 1, k)[:, None]; y[-k:] *= np.linspace(1, 0, k)[:, None]
    return y

def main():
    pv = os.environ.get("PREVIEW")
    enc = None if pv else subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", f"{TMP}/v.mp4"], stdin=subprocess.PIPE)
    out_a, t = [], 0.0; last_out = None
    for ev in SEQ:
        if ev[0] == "black":
            D = ev[1]; out_a.append(np.zeros((int(round(D * SR)), 2), np.float32))
            if enc:
                z = np.zeros((H, W, 3), np.uint8).tobytes()
                for i in range(int(round(D * FPS))): enc.stdin.write(z)
        elif ev[0] == "card":
            _, name, D = ev; L = build_card(name); out_a.append(np.zeros((int(round(D * SR)), 2), np.float32))
            if pv:
                for u in [float(x) for x in pv.split(",")]:
                    if u < D: cv2.imwrite(f"{TMP}/card_{name}_{u:.1f}.png", render_card(name, L, u, D))
            else:
                for i in range(int(round(D * FPS))): enc.stdin.write(render_card(name, L, i / FPS, D).tobytes())
        else:
            _, src, a, b, fi, pause, fo, aud_until, link = ev; D = b - a; hold = pause + fo
            au = audio(src, a, aud_until if aud_until else b)
            tot = int(round((D + hold) * SR)); au2 = np.zeros((tot, 2), np.float32); au2[:min(tot, len(au))] = au[:tot]
            if aud_until:                                   # speech runs on under the fade; ease it out at the very end
                k = int(0.5 * SR); e = min(tot, int((aud_until - a) * SR)); au2[e - k:e] *= np.linspace(1, 0, k)[:, None]; au2[e:] = 0
            out_a.append(au2)
            if enc:
                last = None
                prev = None; held = {}
                for i, fr in enumerate(frames(src, a, b)):
                    s = a + i / FPS; g = smooth((i / FPS) / fi) if fi else 1.0
                    for c in DISSOLVE:                  # freeze the outgoing shot and melt it into the incoming one
                        if a < c < b and c <= s < c + DISS_D:
                            if c not in held: held[c] = prev
                            k = smooth((s - c) / DISS_D)
                            if held[c] is not None: fr = (held[c].astype(np.float32) * (1 - k) + fr.astype(np.float32) * k).astype(np.uint8)
                    if not any(c <= s < c + DISS_D for c in DISSOLVE): prev = fr
                    o = draw_caption(camera(fr, s, src), src, s); last = (fr, s)
                    if link and last_out is not None and i / FPS < DISS_D:     # dissolve from the previous clip
                        k = smooth((i / FPS) / DISS_D); o = (last_out.astype(np.float32) * (1 - k) + o.astype(np.float32) * k).astype(np.uint8)
                    if i / FPS >= DISS_D or not link: pass
                    o = (o.astype(np.float32) * g).astype(np.uint8) if g < 0.999 else o
                    enc.stdin.write(o.tobytes()); cur_out = o
                last_out = cur_out
                fr, s = last
                for i in range(int(round(hold * FPS))):       # hold on his face (camera keeps drifting), then fade
                    u = i / FPS; g = 1 - smooth((u - pause) / fo) if fo else 1.0; s2 = s + u
                    o = draw_caption(camera(fr, s2, src), src, s2)
                    enc.stdin.write((o.astype(np.float32) * g).astype(np.uint8).tobytes())
            D = D + hold
        t += D if ev[0] == "video" else ev[-1] if ev[0] == "black" else ev[2]
        print(f"{t:7.2f}  {ev[0]} {ev[1]}", file=sys.stderr)
    if pv: return
    enc.stdin.close(); enc.wait()
    np.concatenate(out_a).astype(np.float32).tofile(f"{TMP}/a.f32")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", f"{TMP}/a.f32",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", f"{TMP}/a1.wav"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{TMP}/a1.wav",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", f"{TMP}/a.wav"], check=True)
    print("total", round(t, 2))

if __name__ == "__main__":
    main()
