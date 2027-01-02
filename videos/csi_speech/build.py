#!/usr/bin/env python3
"""CSI speech - cinematic cut (v4: +2 short clips, zoom in on "million", out on "billion", no push-ins; v3: HD clip 3 added, minimal zoom, closing pull-back; v2: Naman's video only - no audience photo, no text), 1080x1920 @ 50 fps.

Opens on the conference layout (19,847,323), pushes into the live speaker video and stays
speaker-only (framing follows the face, push-ins per shot, gradual close-up for the finale).
Only the edits asked for are removed; every pause longer than 0.5 s is shortened to 0.5 s.
Real audience photo for brief cutaways. Minimal serif typography with his exact words.
Music: drop a file at raw/music.(mp3|wav|m4a) and re-run - it is mixed under the voice.
PREVIEW=out_seconds,... writes .tmp/pv_XX.XX.png instead of encoding.
"""
import os, sys, glob, json, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
TMP = ".tmp"; os.makedirs(TMP, exist_ok=True); os.makedirs("output", exist_ok=True)
OUT = os.environ.get("OUT", "output/csi_speech_cinematic_9x16.mp4")
W, H, FPS, SR = 1080, 1920, 50, 48000
IX, IY, IW, IH = 17, 94, 282, 280                 # live speaker video inside the 1280x720 layout (layout units)
VIDS = ("v1", "v2", "v3", "v4", "v5", "v6")
FSZ = {"v1": (1280, 720), "v2": (1280, 720), "v3": (1920, 1080), "v4": (1920, 1080), "v5": (1280, 720), "v6": (1280, 720)}
INSET_PX = {v: ((26, 140, 422 / 282) if FSZ[v][0] == 1920 else (17, 94, 1.0)) for v in VIDS}   # pixel origin + scale per video
ease = lambda u: 0.5 - 0.5 * np.cos(np.pi * min(max(u, 0.0), 1.0))

# ------------------------------------------------------------------ audio + edit list
AUD = {v: np.fromfile(f"{TMP}/{v}.f32", np.float32) if os.path.exists(f"{TMP}/{v}.f32") else None for v in VIDS}
for v in AUD:
    if AUD[v] is None:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"raw/{v}.mp4", "-ac", "1", "-ar", str(SR), "-f", "f32le", f"{TMP}/{v}.f32"], check=True)
        AUD[v] = np.fromfile(f"{TMP}/{v}.f32", np.float32)
DB = {}
for v, a in AUD.items():
    n = SR // 100; DB[v] = 20 * np.log10(np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9)
VDUR = {"v1": 138.10, "v2": 47.42}
g20 = lambda t: round(t * FPS) / FPS                # frame grid (20 ms)

def first_on(v, a, b, thr=-46):
    r = DB[v]; i0, i1 = int(a * 100), int(b * 100)
    on = np.where(r[i0:i1] > thr)[0]; return (i0 + on[0]) / 100, (i0 + on[-1] + 1) / 100

# (video, window_a, window_b, lead, tail, hard_a, hard_b)   lead/tail = room kept around speech
# hard_* = exact cut (words run together there)
RANGES = [("v1",   0.00,  12.00, 0.00, 0.25, None,   None),    # 19,847,323 cardiovascular death a year
          ("v1",  14.00,  20.40, 0.25, 0.25, None,   None),    # 628 million people are living with cardiovascular disease
          ("v1",  28.00,  30.56, 0.00, 0.25, 28.24,  None),    # 40% of healthcare expenditures
          ("v1",  33.80,  38.80, 0.25, 0.25, None,   None),    # that's 2.2 trillion dollars per year
          ("v1",  44.50,  46.55, 0.25, 0.08, None,   None),    # one-third of population
          ("v1",  48.60,  50.44, 0.08, 0.00, None,   50.44),   # were below age 50 (full "fifty")
          ("v1",  55.20,  72.95, 0.25, 0.25, None,   None),    # many had not even reached to age 35 ... something has to change
          ("v1",  96.30, 100.40, 0.25, 0.45, None,   None),    # at the age where people have to build their careers,
          ("v1", 100.78, 104.12, 0.00, 0.00, 100.78, 104.12),  # [they have to] think about raising families, or
          ("v1", 104.58, 126.70, 0.00, 0.25, 104.58, None),    # [they should be] contributing towards ... national developmental priority
          ("v1", 129.50, 136.30, 0.00, 0.25, 129.80, None),    # India has tremendous opportunity to lead this transformation
          ("v4",   0.00,   9.60, 0.25, 0.25, None,   None),    # Three deployments: advanced medical science, AI, a global commitment to prevention
          ("v3",   0.20,   9.60, 0.25, 0.25, None,   None),    # If cardiovascular disease develops continuously, why assess it episodically?
          ("v5",   0.00,  11.60, 0.25, 0.25, None,   None),    # That means in your clinical practice ... actively preserving their health
          ("v6",   0.00,   4.08, 0.00, 0.25, None,   None),    # Imagine a nation that's measuring
          ("v6",   9.37,  10.30, 0.25, 0.00, None,   10.30),   # progress of  (full "of")
          ("v6",   5.86,   6.34, 0.00, 0.00, 5.86,   6.34),    # health  (clean take from "its health of its population" - the later one runs into "cardiovascular")
          ("v6",  11.07,  15.60, 0.00, 0.25, 11.07,  None),    # health of population, district by district, years after years
          ("v2",   1.60,  12.44, 0.25, 0.00, None,   12.44),   # Cardiovascular prevention ... economic importance
          ("v2",  10.80,  11.10, 0.00, 0.00, 10.80,  11.10),   # 0.3 s of his own pause (room tone) -> 0.5 s sentence gap
          ("v2",  13.00,  34.38, 0.25, 0.00, None,   34.38),   # Investment ... let them remember
          ("v2",  36.64,  47.42, 0.00, 0.00, 36.64,  47.42)]   # 2027 a year where India ... Thank you.  ("2026 or" removed)
PIECES = []                                         # (video, src_a, src_b)   on the 20 ms grid
for v, wa, wb, lead, tail, ha, hb in RANGES:
    try: sa, sb = first_on(v, wa, wb)
    except IndexError: sa, sb = wa, wb
    a = ha if ha is not None else max(wa, sa - lead)
    b = hb if hb is not None else min(wb, sb + tail)
    # every silence longer than 0.56 s inside the range -> keep 0.25 s each side (0.5 s pause)
    r = DB[v]; i, segs, cur = int(a * 100), [], a
    quiet = r < -44
    i2 = 0                                          # tiny noise blips (< 0.2 s) inside a pause count as quiet
    while i2 < len(quiet):
        if not quiet[i2]:
            j2 = i2
            while j2 < len(quiet) and not quiet[j2]: j2 += 1
            if j2 - i2 < 20 and r[i2:j2].max() < -40: quiet[i2:j2] = True
            i2 = j2
        else: i2 += 1
    while i < int(b * 100):
        if quiet[i]:
            j = i
            while j < int(b * 100) and quiet[j]: j += 1
            if (j - i) / 100 > 0.56 and i / 100 > a + 0.05 and j / 100 < b - 0.05:
                segs.append((cur, i / 100 + 0.25)); cur = j / 100 - 0.25
            i = j
        else: i += 1
    segs.append((cur, b))
    for x, y in segs:
        x, y = g20(x), g20(y)
        if y - x >= 0.1: PIECES.append((v, x, y))
# joins between ranges: 0.5 s pause between sentences is already made by lead/tail (0.25 + 0.25)
OFFS, acc = [], 0.0
for v, a, b in PIECES: OFFS.append(acc); acc += b - a
SPEECH = acc
END_FREEZE, END_FADE, END_CARD = 1.00, 1.40, 0.3
TOTAL = SPEECH + END_FREEZE + END_FADE + END_CARD
NF = int(round(TOTAL * FPS))

def omap(v, t):                                     # source time -> output time
    best = None
    for (pv, a, b), o in zip(PIECES, OFFS):
        if pv != v: continue
        if a - 1e-6 <= t <= b + 1e-6: return o + t - a
        if t < a and best is None: best = o
    return best if best is not None else SPEECH
def src_at(T):                                      # output time -> (piece index, video, src time)
    k = max(0, np.searchsorted(OFFS, T + 1e-9) - 1); v, a, b = PIECES[k]
    return k, v, min(a + T - OFFS[k], b - 1 / FPS)

# ------------------------------------------------------------------ face track (inset coords), cached
def track(v):                                        # face track sampled at 10 fps by timestamp, returned at 50 fps
    fn = f"{TMP}/track50_{v}.npy"
    if os.path.exists(fn): return np.load(fn)
    fc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    x0, y0, sv = INSET_PX[v]; cw, ch = int(round(IW * sv)), int(round(IH * sv))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"raw/{v}.mp4", "-vf", f"fps=10,crop={cw}:{ch}:{x0}:{y0}",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    rows = []
    while True:
        b_ = p.stdout.read(cw * ch * 3)
        if len(b_) < cw * ch * 3: break
        c = cv2.resize(np.frombuffer(b_, np.uint8).reshape(ch, cw, 3), (IW, IH), interpolation=cv2.INTER_AREA)
        u = cv2.resize(c, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        g = cv2.equalizeHist(cv2.cvtColor(u, cv2.COLOR_BGR2GRAY))
        fs = [(x / 3 + w / 6, y / 3 + h / 6, w / 3) for x, y, w, h in fc.detectMultiScale(g, 1.08, 5, minSize=(30, 30))]
        fs = [q for q in fs if q[1] < 135]
        rows.append(max(fs, key=lambda q: q[2] - 0.15 * q[1]) if fs else (np.nan,) * 3)
    out = np.array(rows, float); n = len(out); idx = np.arange(n); m = ~np.isnan(out[:, 0])
    for k in range(3):                               # reject outliers vs running median, interpolate
        col = out[:, k]; med = np.array([np.nanmedian(col[max(0, i - 10):i + 10]) for i in idx])
        good = m & (np.abs(col - med) < [18, 14, 10][k]); out[:, k] = np.interp(idx, idx[good], col[good])
    t10 = idx / 10.0; t50 = np.arange(int(n * 5)) / 50.0
    o50 = np.stack([np.interp(t50, t10, out[:, k]) for k in range(3)], 1)
    ker = np.exp(-0.5 * (np.arange(-90, 91) / 32.0) ** 2); ker /= ker.sum()
    for k in range(3): o50[:, k] = np.convolve(np.pad(o50[:, k], 90, mode="edge"), ker, "valid")
    np.save(fn, o50); return o50
TRK = {v: track(v) for v in VIDS}

# ------------------------------------------------------------------ shot plan
def in_src(v, t, zones): return any(zv == v and a <= t <= b for zv, a, b in zones)
CLOSE = [("v1", 63.8, 67.4), ("v1", 71.7, 73.0), ("v1", 121.9, 126.7), ("v2", 23.3, 24.6)]
MEDC = [("v1", 111.3, 114.2), ("v1", 129.7, 136.0), ("v2", 19.0, 23.2)]
FINALE_SRC = 24.9                                    # v2 "and finally" -> continuous close-up to the end
FIN_T0 = omap("v2", FINALE_SRC); FIN_T1 = omap("v2", 43.9)
OUT_T0 = omap("v2", 45.66); OUT_T1 = OUT_T0 + 2.2     # "billion" -> back out to the full conference screen
if os.environ.get("NO_OUTRO"): OUT_T0 = OUT_T1 = 1e9    # speaker-only render (trailer)
VSRC = lambda v: os.environ.get("V1SRC", "raw/v1.mp4") if v == "v1" else f"raw/{v}.mp4"   # picture source (audio stays raw)
ZOOM_T0 = omap("v1", 1.34); ZOOM_T1 = ZOOM_T0 + 2.6    # "19 million" -> push from the layout into the speaker
SHOT_T = sorted(set([round(o, 3) for o in OFFS])) + [SPEECH]   # every jump = new framing
PLAN = []
cyc = [(1.00, 1.02), (1.07, 1.09), (1.03, 1.05), (1.10, 1.12)]
def _src_of(T):
    k = max(0, np.searchsorted(OFFS, T + 1e-9) - 1); v, a, b = PIECES[k]; return v, a + T - OFFS[k]
for j in range(len(SHOT_T) - 1):
    v, t = _src_of(min(SHOT_T[j] + 0.5, SHOT_T[j + 1] - 0.01))
    if in_src(v, t, CLOSE): PLAN.append((1.14, 1.18))
    elif in_src(v, t, MEDC): PLAN.append((1.10, 1.13))
    else: PLAN.append(cyc[j % 4])
    if j and abs(PLAN[j][0] - PLAN[j - 1][0]) < 0.03: PLAN[j] = (PLAN[j][0] + 0.05, PLAN[j][1] + 0.05)

def scale_at(T, k):
    return 1.0                                       # v4: no push-ins - the speaker is shown at the least possible magnification
    if T >= FIN_T0:
        u = ease((T - FIN_T0) / max(0.1, FIN_T1 - FIN_T0)); return 1.0 + 0.16 * u
    j = max(0, min(len(PLAN) - 1, np.searchsorted(SHOT_T, T + 1e-9) - 1)); s0, s1 = PLAN[j]
    u = (T - SHOT_T[j]) / max(0.2, SHOT_T[j + 1] - SHOT_T[j])
    return s0 + (s1 - s0) * u
def speaker_rect(T):                                 # (cx, cy, view_h) in full-frame pixels
    k, v, t = src_at(T); fr = TRK[v][min(int(t * FPS), len(TRK[v]) - 1)]
    fx, fy, fw = fr; s = scale_at(T, k)
    side = max(20.0, min(fx, IW - fx))
    s_edge = IH / min(IH, side / 0.30 * H / W)      # push in a little more if the face would sit near a frame edge
    s_head = IH / max(IH / 1.6, 2.2 * fw)           # never so tight that the head is cropped
    s = 1.0; vh = IH / s; vw = vh * W / H
    cx = IX + np.clip(fx, vw / 2, IW - vw / 2)
    want = fy + vh * (0.5 - 0.36)                   # face about 36% from the top when pushed in (head room)
    cy = IY + np.clip(want if s > 1.001 else IH / 2, vh / 2, IH - vh / 2)
    return cx, cy, vh

# ------------------------------------------------------------------ audience cutaways (real photo, no fabricated reaction)
AUDI = cv2.imread("raw/audience1.jpg")
CUTS = [("v1", 60.85, 63.45, (1030, 0, 1.00, 1.06, -18)),   # "I know most of you are familiar with these numbers"
        ("v1", 103.9, 106.2, (330, 0, 1.04, 1.10, 14)),     # "they should be contributing towards the economic growth"
        ("v2", 17.9, 20.4, (620, 0, 1.00, 1.05, 10))]       # "our people require your help. We need to work together"
CUT_T = []                                          # v2: speaker only - no audience photo
def audience(T, t0, t1, p):
    x0, y0, s0, s1, pan = p; u = (T - t0) / (t1 - t0); s = s0 + (s1 - s0) * u
    ch = AUDI.shape[0] / s; cw = ch * W / H; cx = x0 + 879 / 2 + pan * u * 4; cy = AUDI.shape[0] / 2
    cx = np.clip(cx, cw / 2, AUDI.shape[1] - cw / 2)
    M = np.float32([[W / cw, 0, -(cx - cw / 2) * W / cw], [0, H / ch, -(cy - ch / 2) * H / ch]])
    return cv2.warpAffine(AUDI, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)

# ------------------------------------------------------------------ typography (exact words)
FONTD = "fonts/Cormorant.ttf"; FONTI = "fonts/Cormorant-Italic.ttf"
INTER = "/usr/share/fonts/opentype/inter/Inter-Light.otf"
def font(path, size, var=None):
    f = ImageFont.truetype(path, size)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f
WHITE, GOLD = (246, 242, 234), (232, 196, 128)
STY = {"fig": (FONTD, 150, "SemiBold", GOLD, 0), "fig2": (FONTD, 124, "SemiBold", GOLD, 0),
       "line": (FONTD, 56, "SemiBold", WHITE, 0), "gold": (FONTD, 58, "SemiBold", GOLD, 0),
       "stmt": (FONTD, 80, "Medium", WHITE, 0), "stmtg": (FONTD, 90, "SemiBold", GOLD, 0),
       "ital": (FONTI, 56, "Medium", WHITE, 0), "small": (INTER, 30, None, (225, 225, 225), 7),
       "title": (INTER, 30, None, (235, 235, 235), 9), "name": (FONTD, 96, "Medium", WHITE, 6)}
def text_rgba(s, sty):
    path, size, var, col, track_ = STY[sty]; f = font(path, size, var)
    chars = list(s); ws = [f.getlength(c) for c in chars]; tw = int(sum(ws) + track_ * (len(chars) - 1)) + 80
    asc, desc = f.getmetrics(); th = asc + desc + 60
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 40
    for c, w_ in zip(chars, ws): d.text((x, 30), c, font=f, fill=col + (255,)); x += w_ + track_
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.split()[3].point(lambda p: int(p * 0.75)))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    out = Image.alpha_composite(sh, im); return np.asarray(out).astype(np.float32) / 255
def blend(o, L, cx, cy, a):
    if a <= 0.003: return
    h, w = L.shape[:2]; x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb: return
    Ls = L[ya - y0:yb - y0, xa - x0:xb - x0]; al = Ls[..., 3:4] * a
    o[ya:yb, xa:xb] = o[ya:yb, xa:xb] * (1 - al) + Ls[..., :3][..., ::-1] * 255 * al

# (video, src_in, src_out, [(text, style, src_appear)])
TYPO = [("v1", 14.6, 20.6, [("628 million", "fig", 14.6), ("people are living with cardiovascular disease", "line", 17.8)]),
        ("v1", 28.3, 30.9, [("40%", "fig", 28.3), ("of healthcare expenditures", "line", 28.9)]),
        ("v1", 34.0, 39.0, [("2.2 trillion dollars", "fig2", 34.0), ("per year", "line", 37.1)]),
        ("v1", 44.9, 50.06, [("one-third", "fig", 44.9), ("of population were below age 50", "line", 48.8)]),
        ("v1", 55.5, 58.9, [("many had not even reached to age", "line", 55.5), ("35", "fig", 57.4)]),
        ("v1", 63.9, 67.7, [("These are not numbers.", "stmt", 63.9), ("These are families.", "stmtg", 66.1)]),
        ("v1", 71.86, 73.2, [("Something has to change.", "stmt", 71.86)]),
        ("v1", 122.2, 126.7, [("cardiovascular prevention had to become", "line", 122.2), ("a national developmental priority", "gold", 124.8)]),
        ("v1", 129.8, 136.0, [("India has tremendous opportunity", "line", 129.8), ("to lead this transformation", "gold", 133.99)]),
        ("v2", 19.9, 24.6, [("we have to work like our future depends on us", "line", 20.8), ("because it does.", "stmtg", 23.4)]),
        ("v2", 29.2, 32.7, [("if next generation looks back at the history,", "ital", 29.2)]),
        ("v2", 33.08, 37.6, [("let them remember", "small", 33.08), ("2026 or 2027", "fig2", 34.0)]),
        ("v2", 37.6, 43.5, [("a year where India changed the way", "line", 37.7), ("world prevents heart attacks.", "gold", 40.6)]),
        ("v2", 44.2, 47.2, [("Let's together", "stmt", 44.2), ("save a billion lives.", "stmtg", 44.8)])]
TYPO_T = []
for v, a, b, lines in TYPO:
    TYPO_T.append((omap(v, a), omap(v, b), [(text_rgba(s, st), st, omap(v, ap)) for s, st, ap in lines]))
LINE_H = {"fig": 150, "fig2": 130, "line": 78, "gold": 80, "stmt": 104, "stmtg": 110, "ital": 72, "small": 56}
def grad_bottom(a):
    g = np.linspace(0, 1, 760) ** 1.6 * 0.62 * a; return g[:, None, None]
def draw_typo(o, T):
    return                                          # v2: no on-screen text
    for t0, t1, lines in TYPO_T:
        if not (t0 - 0.01 <= T < t1 + 0.45): continue
        fo = 1 - ease((T - t1) / 0.45) if T > t1 else 1.0
        total = sum(LINE_H[st] for _, st, _ in lines); y = 1560 - total / 2
        gi = ease((T - t0) / 0.5) * fo
        o[H - 760:] *= (1 - grad_bottom(gi))
        for L, st, ta in lines:
            yh = LINE_H[st]
            if T >= ta:
                u = ease((T - ta) / 0.7); blend(o, L, W / 2, y + yh / 2 + (1 - u) * 22, u * fo)
            y += yh

TITLE = text_rgba("THE MOST ELECTRIFYING SPEECH AT CSI", "title")
SUB = text_rgba("NAMAN GOSALIA", "small")
E_NAME = text_rgba("Naman Gosalia", "name"); E_T = text_rgba("THE MOST ELECTRIFYING SPEECH AT CSI", "title")
E_S = text_rgba("CSICON 2026", "small")

# ------------------------------------------------------------------ frame sources
class Reader:                                        # sequential decoder with light temporal denoise (re-seeks if asked to go back)
    def __init__(s, v, start=0):
        s.v = v; s.w, s.h = FSZ[v]; s.f = None
        s.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{start / FPS:.3f}", "-i", VSRC(v), "-vf", "fps=50,hqdn3d=1.2:1.0:3:2.5",
                                "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=10 ** 8)
        s.i = start - 1
    def get(s, i):
        if i < s.i or i > s.i + 500:
            s.p.kill(); s.__init__(s.v, i)
        while s.i < i:
            b = s.p.stdout.read(s.w * s.h * 3)
            if len(b) < s.w * s.h * 3: break
            s.f = np.frombuffer(b, np.uint8).reshape(s.h, s.w, 3); s.i += 1
        return s.f
class Seeker:                                        # previews: exact single-frame grab
    def __init__(s, v): s.v = v
    def get(s, i):
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{i / FPS:.3f}", "-i", f"raw/{s.v}.mp4", "-frames:v", "1",
                            "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
        w, h = FSZ[s.v]; return np.frombuffer(b[:w * h * 3], np.uint8).reshape(h, w, 3)

def sharpen(img):
    b = cv2.GaussianBlur(img, (0, 0), 1.6); return cv2.addWeighted(img, 1.32, b, -0.32, 0)
def layout_zoom(src, u, cx, cy, vh):               # u=0 full layout letterboxed, u=1 speaker full frame (v1/v2 only)
    dh = 607.5 * (1920 / 607.5) ** u; rh = 720 * (vh / 720) ** u; rw = rh * W / dh
    ccx = 640 + (cx - 640) * u; ccy = 360 + (cy - 360) * u
    sc = dh / rh; oy = (H - dh) / 2
    M = np.float32([[sc, 0, -(ccx - rw / 2) * sc], [0, sc, oy - (ccy - rh / 2) * sc]])
    img = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT)
    if dh < H - 1:
        m = np.zeros((H, 1), np.float32); m[int(oy):int(oy + dh)] = 1; img = (img * m[..., None]).astype(np.uint8)
    return sharpen(img) if u > 0.5 else img
def render_speaker(src, T, v):
    cx, cy, vh = speaker_rect(T); vw = vh * W / H
    if T < ZOOM_T1:                                  # opening: layout -> push into the speaker
        return layout_zoom(src, ease((T - ZOOM_T0) / (ZOOM_T1 - ZOOM_T0)) if T > ZOOM_T0 else 0.0, cx, cy, vh)
    if T >= OUT_T0 and v == "v2":                    # closing: pull back out to the full conference screen
        return layout_zoom(src, 1 - ease((T - OUT_T0) / (OUT_T1 - OUT_T0)), cx, cy, vh)
    x0, y0, sv = INSET_PX[v]; sc = H / vh            # layout units -> this video's pixels
    M = np.float32([[sc / sv, 0, sc * (IX - x0 / sv - (cx - vw / 2))], [0, sc / sv, sc * (IY - y0 / sv - (cy - vh / 2))]])
    return sharpen(cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE))

def frame(T, get):
    if T >= SPEECH:                                   # finale: freeze last frame, fade to black, end card
        k = len(PIECES) - 1; v, a, b = PIECES[k]
        img = render_speaker(get(v, int(round(b * FPS)) - 2), T, v).astype(np.float32)
        fa = ease((T - SPEECH - END_FREEZE) / END_FADE); img *= (1 - fa)
        if False:
            tc = T - (SPEECH + END_FREEZE + END_FADE * 0.6); fo = 1 - ease((T - (TOTAL - 0.8)) / 0.8)
            blend(img, E_T, W / 2, 820, ease(tc / 0.9) * fo); blend(img, E_NAME, W / 2, 930, ease((tc - 0.4) / 1.0) * fo)
            ln = ease((tc - 0.7) / 1.0) * fo; img[1000:1002, int(W / 2 - 160 * ln):int(W / 2 + 160 * ln)] = np.array(GOLD[::-1], np.float32) * ln
            blend(img, E_S, W / 2, 1060, ease((tc - 1.0) / 1.0) * fo)
        return np.clip(img, 0, 255).astype(np.uint8)
    for t0, t1, p in CUT_T:
        if t0 <= T < t1:
            img = audience(T, t0, t1, p).astype(np.float32); draw_typo(img, T); return np.clip(img, 0, 255).astype(np.uint8)
    k, v, t = src_at(T)
    img = render_speaker(get(v, int(round(t * FPS))), T, v).astype(np.float32)
    if T < ZOOM_T1:                                  # film title in the black band while the layout is on screen
        ta = ease(T / 1.2) * (1 - ease((T - ZOOM_T0) / 0.8))
        pass
    draw_typo(img, T)
    return np.clip(img, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ audio build
MUTE = [("v2", 25.00, 25.50, 27.00)]                 # someone says "okay" in the background before "And finally" (room tone from 27.00)
def build_audio():
    parts = []; ramp = int(0.010 * SR)
    for k, (v, a, b) in enumerate(PIECES):
        x = AUD[v][int(round(a * SR)):int(round(b * SR))].copy()
        for mv, m0, m1, r0 in MUTE:                  # background voice off-mic -> replace with the room's own tone
            if mv == v and a < m1 and b > m0:
                i0, i1 = int(round((max(a, m0) - a) * SR)), int(round((min(b, m1) - a) * SR))
                tone = AUD[v][int(r0 * SR):int(r0 * SR) + (i1 - i0)].copy(); f = int(0.02 * SR)
                w = np.ones(i1 - i0, np.float32); w[:f] = np.linspace(0, 1, f); w[-f:] = np.linspace(1, 0, f)
                x[i0:i1] = x[i0:i1] * (1 - w) + tone * w
        if k == len(PIECES) - 1:                     # fade the last piece (outro music starts right after "thank you")
            fl = int(0.12 * SR); x[-fl:] *= np.linspace(1, 0, fl)
        x[:ramp] *= np.linspace(0, 1, ramp); x[-ramp:] *= np.linspace(1, 0, ramp); parts.append(x)
    voice = np.concatenate(parts + [np.zeros(int((TOTAL - SPEECH) * SR) + SR, np.float32)])[:int(TOTAL * SR)]
    voice.astype(np.float32).tofile(f"{TMP}/voice.f32")
    VCH = "highpass=f=70,equalizer=f=3000:t=q:w=1.2:g=1.2"
    def loudnorm(inp, outp, extra_in="-f f32le -ar 48000 -ac 1"):
        r = subprocess.run(f"ffmpeg -v info -hide_banner {extra_in} -i {inp} -af {VCH},loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null -",
                           shell=True, capture_output=True, text=True).stderr
        j = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
        ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
              f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
        subprocess.run(f"ffmpeg -v error -y {extra_in} -i {inp} -af {VCH},{ln} -ar 48000 -ac 2 {outp}", shell=True, check=True)
    music = sorted(glob.glob("raw/music.*"))
    if not music:
        loudnorm(f"{TMP}/voice.f32", f"{TMP}/mix.wav"); return
    # music bed: quiet under speech, lifts in pauses, builds through the finale (crescendo into the end card)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", music[0], "-ac", "1", "-ar", str(SR), "-t", str(TOTAL + 1), "-f", "f32le", f"{TMP}/m.f32"], check=True)
    m = np.fromfile(f"{TMP}/m.f32", np.float32); m = np.pad(m, (0, max(0, len(voice) - len(m))))[:len(voice)]
    env = np.abs(voice); k = int(0.25 * SR); env = np.convolve(env, np.ones(k) / k, "same"); sp = env / (env.max() + 1e-9)
    talk = np.clip(sp * 25, 0, 1)
    t = np.arange(len(voice)) / SR
    base = np.interp(t, [0, 8, FIN_T0 - 4, FIN_T0, SPEECH - 3, SPEECH, TOTAL - 1.2, TOTAL], [0.10, 0.14, 0.18, 0.22, 0.34, 0.55, 0.45, 0.0])
    gain = base * (1 - 0.45 * talk)
    mrms = np.sqrt(np.mean(m[m != 0] ** 2)) if np.any(m) else 1; m = m / (mrms + 1e-9) * 0.05
    (voice + m * gain).astype(np.float32).tofile(f"{TMP}/vm.f32")
    loudnorm(f"{TMP}/vm.f32", f"{TMP}/mix.wav")

# ------------------------------------------------------------------ main
if __name__ == "__main__":
    print(f"pieces {len(PIECES)} speech {SPEECH:.2f} total {TOTAL:.2f}  zoom {ZOOM_T0:.2f}-{ZOOM_T1:.2f}  finale {FIN_T0:.2f}")
    pv = os.environ.get("PREVIEW")
    if pv:
        sk = {v: Seeker(v) for v in VIDS}
        for T in [float(x) for x in pv.split(",")]:
            cv2.imwrite(f"{TMP}/pv_{T:06.2f}.png", frame(T, lambda v, i: sk[v].get(i)))
        sys.exit()
    build_audio()
    rd = {}
    def get(v, i):
        if v not in rd: rd[v] = Reader(v)
        return rd[v].get(i)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-ss", os.environ.get("T0", "0"), "-i", f"{TMP}/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                            "-profile:v", "high", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    n0, n1 = int(float(os.environ.get("T0", 0)) * FPS), int(float(os.environ.get("T1", TOTAL)) * FPS)
    for n in range(n0, min(n1, NF)):
        enc.stdin.write(frame(n / FPS, get).tobytes())
        if n % 500 == 0: print(f"  {n}/{NF}", flush=True)
    enc.stdin.close(); enc.wait()
    print("wrote", os.path.abspath(OUT), NF, "frames", f"{TOTAL:.2f} s")
