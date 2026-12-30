"""Podcast v2 -> vertical short (Instagram Reels / YouTube Shorts), 1080x1920, 24 fps.

Source = the merged v2 conversation (high-quality render of merge.py, same timeline as output/podcast_v2_16x9.mp4).
Naman's cut list:
  - host question kept; Naman's "First of all it's unfortunate ... But first jo haina" removed -> he starts at "We have to de-link this"
  - keep "1/3 of the young population ... represented STEMI, which is a severe heart attack ... under the age of 50 years"
    remove "jo major coronary artery block haina wo" and the repeated "one third of the population"
  - cut "age group of 25 to 45 years old"
  - her repeated lines cut to one: "I am fine, mujhe kuch nahi hoga"
  - remove "what's the point of going to doctor ... main kya karunga hospital jaake ... why do I spend so much time, effort ...
    main fit hoon main young hoon"
  - remove "bahut saare risk factors hai and all these risk factors ... don't discriminate ... kisi ko bhi ho sakta hai"
  - remove "So if you look at your risk factors, individually they all may look normal, but together ... puts us into high risk"
  - remove "physical inactivity ... heart risk"; keep "aur yeh hume pata hi nahi hai"
  - remove "Haina", "right", "exactly" fillers and the repeat "because they have that concept that only old people get heart attack"
  - dead air tightened inside every piece
Layout: close-ups are reframed on the face; the wide two-shot becomes a split screen (Naman top, Payal bottom); cutaways
and graphics sit full width on a blurred fill. Small crisp captions low in frame (red = danger, blue = positive), a hook
headline for the opening and a stat pop on the 1-in-3 line.
"""
import json, os, subprocess, sys, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get("SRC", "/tmp/claude-0/s/801418826729/scratchpad/p2/v2_hq.mp4")
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True)
OUT = os.path.join(HERE, "output", "podcast_v2_short_9x16.mp4")
W, H, FPS, SR = 1080, 1920, 24, 48000

# ---------------------------------------------------------------- what stays (seconds on the v2 timeline)
KEEP = [
    (0.00, 18.70),     # host: Tamil actor, 43, heart attack ... why young people are facing this problem of heart attack
    (28.36, 40.62),    # We have to de-link this that only old age people get heart attack. One third ... STEMI, a severe heart attack
    (45.08, 46.90),    # they were under the age of 50 years
    (48.74, 57.40),    # so we know younger population is getting heart attack ... traditionally it was uncommon
    (61.62, 65.86),    # Those people, they don't see the need of signing up for prevention
    (73.40, 75.88),    # (her) I am fine, mujhe kuch nahi hoga
    (80.10, 83.24),    # They don't see the need because they don't have pain, they don't have any symptoms
    (91.68, 92.42),    # The second part is,
    (102.58, 111.40),  # if someone is having heart attack at 45 ... developed at 25, so it does not happen suddenly
    (134.12, 137.62),  # We are bound to live this modern way of living
    (149.66, 150.96),  # aur yeh hume pata hi nahi hai
    (151.96, 157.12),  # So young people don't know their heart health, where do they stand
    (161.86, 169.50),  # So the gap here is they are unaware of the condition of their heart or their cardiovascular health
    (169.90, 180.30),  # So their first interaction to cardiologist is when they get heart attack, instead of ... preventive measures
]
GAP_MIN, GAP_KEEP = 0.42, 0.13      # pauses longer than GAP_MIN are cut down to 2 x GAP_KEEP

x16 = None
def load16():
    global x16
    if x16 is None:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
        x16 = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    return x16
x = load16()
rms = np.array([20 * np.log10(np.sqrt(np.mean(x[i:i + 320] ** 2)) + 1e-9) for i in range(0, len(x) - 320, 320)])
fr_ = lambda t: round(t * FPS) / FPS

pieces = []                                                 # (start, end) after pause tightening, frame-exact
for a, b in KEEP:
    i0, i1 = int(a / 0.02), int(b / 0.02); q = rms[i0:i1] < -44
    cuts, s = [], None
    for k, v in enumerate(list(q) + [False]):
        if v and s is None: s = k
        if not v and s is not None:
            if (k - s) * 0.02 >= GAP_MIN and s > 0 and k < len(q): cuts.append(((i0 + s) * 0.02 + GAP_KEEP, (i0 + k) * 0.02 - GAP_KEEP))
            s = None
    t = a
    for c0, c1 in cuts:
        pieces.append((fr_(t), fr_(c0))); t = c1
    pieces.append((fr_(t), fr_(b)))
pieces = [(a, b) for a, b in pieces if b - a >= 2 / FPS]
total = sum(b - a for a, b in pieces)
print(len(pieces), "pieces,", round(total, 2), "s")

# ---------------------------------------------------------------- audio: pieces joined with 10 ms ramps
def build_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768
    out = []
    r = int(0.010 * SR)
    for s, e in pieces:
        seg = a[int(round(s * SR)):int(round(s * SR)) + int(round((e - s) * SR))].copy()
        seg[:r] *= np.linspace(0, 1, r)[:, None]; seg[-r:] *= np.linspace(1, 0, r)[:, None]
        out.append(seg)
    y = np.concatenate(out)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    return y
if "--pieces" in sys.argv:
    t = 0
    for a, b in pieces: print(f"{t:6.2f}  {a:7.2f}-{b:7.2f}"); t += b - a
    sys.exit(0)
aud = os.path.join(TMP, "short_audio.wav")
build_audio(aud)
if "--audio" in sys.argv:
    sys.exit(0)

# ---------------------------------------------------------------- shots on the v2 timeline and how each is framed
SHOT_CACHE = os.path.join(TMP, "short_shots.json")
JOINS = [91.54, 111.58, 134.04, 139.17, 157.75, 170.04]     # the dissolves between source clips
if os.path.exists(SHOT_CACHE):
    shots = json.load(open(SHOT_CACHE))
else:
    cap = cv2.VideoCapture(SRC); prev = None; k = 0; cuts = [0.0]
    while True:
        ok, f = cap.read()
        if not ok: break
        sm = cv2.resize(f, (64, 36)).astype(np.float32)
        if prev is not None and np.abs(sm - prev).mean() > 25: cuts.append(k / FPS)
        prev = sm; k += 1
    cuts = sorted(set(cuts + JOINS + [k / FPS]))
    hc = cv2.data.haarcascades
    FF, PF = cv2.CascadeClassifier(hc + "haarcascade_frontalface_default.xml"), cv2.CascadeClassifier(hc + "haarcascade_profileface.xml")
    def faces(f):
        g = cv2.equalizeHist(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)); out = []
        for c, fl in [(FF, 0), (PF, 0), (PF, 1)]:
            gg = cv2.flip(g, 1) if fl else g
            for (fx, fy, fw, fh) in c.detectMultiScale(gg, 1.1, 6, minSize=(90, 90)):
                if fl: fx = g.shape[1] - fx - fw
                out.append((fx + fw / 2, fy + fh / 2, fw))
        return out
    shots = []
    for a, b in zip(cuts, cuts[1:]):
        ov = [(max(a, s), min(b, e)) for s, e in pieces if min(b, e) - max(a, s) > 0]
        if not ov: continue
        L, R, S = [], [], []; n2 = 0; ns = 0
        ts = np.linspace(ov[0][0] + 0.05, ov[-1][1] - 0.05, 7)
        for t in ts:
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = cap.read()
            if not ok: continue
            fs = [q for q in faces(f) if q[2] > 150]
            l = [q for q in fs if q[0] < 860]; r = [q for q in fs if q[0] > 1060]
            if l and r:
                n2 += 1; L.append(max(l, key=lambda q: q[2])); R.append(max(r, key=lambda q: q[2]))
            elif fs:
                ns += 1; S.append(max(fs, key=lambda q: q[2]))
        if n2 >= max(2, ns):
            shots.append(dict(a=a, b=b, kind="two", L=[float(np.median([q[i] for q in L])) for i in range(3)],
                              R=[float(np.median([q[i] for q in R])) for i in range(3)]))
        elif ns >= 2:
            shots.append(dict(a=a, b=b, kind="one", F=[float(np.median([q[i] for q in S])) for i in range(3)]))
        else:
            shots.append(dict(a=a, b=b, kind="none"))
    json.dump(shots, open(SHOT_CACHE, "w"), indent=0)
for s in shots: print(f"  shot {s['a']:7.2f}-{s['b']:7.2f} {s['kind']}", {k: [round(v) for v in s[k]] for k in ("L", "R", "F") if k in s})
def shot_at(t):
    for s in shots:
        if s["a"] - 1e-3 <= t < s["b"]: return s
    return shots[-1]
if "--shots" in sys.argv: sys.exit(0)

# ---------------------------------------------------------------- reframing
SW, SH = 1920, 1080
PH = 957                                                    # split screen: two panels of 1080x957 + a 6 px divider
def sharpen(o):
    return cv2.addWeighted(o, 1.35, cv2.GaussianBlur(o, (0, 0), 1.4), -0.35, 0)
def crop_scale(fr, cx, cy, cw, ch, ow, oh):
    cw = min(cw, SW); ch = min(ch, SH)
    x0 = int(round(min(max(cx - cw / 2, 0), SW - cw))); y0 = int(round(min(max(cy - ch / 2, 0), SH - ch)))
    return cv2.resize(fr[y0:y0 + int(ch), x0:x0 + int(cw)], (ow, oh), interpolation=cv2.INTER_LANCZOS4)
def frame_for(fr, s, zoom):
    if s["kind"] == "two":
        out = np.empty((H, W, 3), np.uint8); out[:] = (14, 16, 22)
        ch = 640 / zoom; cw = ch * W / PH
        fx, fy, _ = s["L"]; out[:PH] = crop_scale(fr, fx, fy + ch * (0.5 - 0.42), cw, ch, W, PH)
        fx, fy, _ = s["R"]; out[H - PH:] = crop_scale(fr, fx, fy + ch * (0.5 - 0.50), cw, ch, W, PH)
        return sharpen(out)
    ch = 1080 / zoom; cw = ch * W / H
    if s["kind"] == "one":
        fx, fy, _ = s["F"]; return sharpen(crop_scale(fr, fx, SH / 2 if zoom == 1 else fy + ch * 0.12, cw, ch, W, H))
    return sharpen(crop_scale(fr, SW / 2, SH / 2, cw, ch, W, H))

# ---------------------------------------------------------------- captions, hook, stat card, name labels
INTER = "/usr/share/fonts/opentype/inter/"
RED, BLUE, WHITE = (255, 72, 72), (80, 170, 255), (255, 255, 255)
CAPS = [  # (start on the short timeline, text); *word* = red, _word_ = blue
    (0.00, "I heard the news"), (1.70, "about a Tamil actor"), (3.18, "Bharat G.S."), (4.80, "he was just *43*"),
    (6.08, "years old,"), (6.84, "gone too young"), (7.76, "and the reason was"), (8.92, "*heart attack*"),
    (9.46, "I really want to understand"), (10.90, "why young people nowadays"), (13.08, "are facing this problem"),
    (14.40, "of *heart attack*"), (15.84, "We have to de-link this"), (17.94, "that only old age people"),
    (19.78, "get *heart attack*"), (20.52, "*One third*"), (21.24, "of the young population"), (22.12, "in India"),
    (22.80, "who represented *STEMI*,"), (24.76, "which is a"), (25.52, "*severe heart attack*"), (26.26, "were under"),
    (27.06, "the age of *50*"), (27.98, "So we know that"), (29.42, "younger population"),
    (30.02, "is getting *heart attack*"), (31.34, "but it's not"), (32.50, "hyper-focused"), (33.16, "because traditionally"),
    (35.28, "it was uncommon"), (36.22, "Those people"), (37.50, "don't see the need"), (38.72, "of signing up"),
    (39.70, "for _prevention_"), (40.40, "\"I am fine,"), (41.62, "mujhe kuch nahi hoga\""), (42.80, "They don't see the need"),
    (43.62, "because they don't have *pain*,"), (44.50, "they don't have"), (45.24, "any *symptoms*"),
    (45.92, "The second part is,"), (46.58, "if someone is having"), (47.70, "*heart attack*"), (48.06, "at the age of *45*,"),
    (49.20, "that means"), (49.94, "he or she has developed"), (51.22, "that *heart disease*"), (52.30, "at the age of *25*"),
    (54.02, "So it doesn't"), (54.34, "happen suddenly"), (54.70, "We are bound to live"), (56.54, "this modern way of living"),
    (58.24, "Aur yeh humein"), (58.60, "pata hi nahi hai"), (59.30, "So young people"), (60.38, "don't know"),
    (61.18, "their _heart health_"), (62.82, "Where do they stand?"), (64.44, "So the gap here is"),
    (66.00, "they are *unaware*"), (67.02, "of the condition"), (67.96, "of their heart"),
    (68.56, "or their _cardiovascular health_"), (70.28, "So their first interaction"), (71.80, "to a _cardiologist_"),
    (72.80, "is when they get"), (73.24, "*heart attack*"), (73.86, "instead of being"), (75.18, "more _preventive_,"),
    (76.78, "taking more"), (77.16, "_preventive measures_"), (77.90, "for _cardiovascular health_"),
]
F_CAP = ImageFont.truetype(INTER + "Inter-ExtraBold.otf", 64)
CAP_Y = 1190
def parse(text):
    out = []
    for tok in text.split(" "):
        col = WHITE
        if "*" in tok: col = RED
        if "_" in tok: col = BLUE
        out.append((tok.replace("*", "").replace("_", ""), col))
    # a colour opened on one word runs until it is closed
    res, cur = [], WHITE
    for tok, (raw) in zip(text.split(" "), out):
        w, col = raw
        if tok.startswith("*"): cur = RED
        if tok.startswith("_"): cur = BLUE
        res.append((w, cur if cur != WHITE else col))
        if tok.rstrip(",.?\"").endswith("*") or tok.rstrip(",.?\"").endswith("_"): cur = WHITE
    return res
def render_line(words, font, stroke=6):
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); sp = d0.textlength(" ", font=font)
    ws = [d0.textlength(w, font=font) for w, _ in words]; tw = int(sum(ws) + sp * (len(ws) - 1)) + 2 * stroke + 8
    asc, desc = font.getmetrics(); th = asc + desc + 2 * stroke + 8
    img = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = stroke + 4
    for (w, col), ww in zip(words, ws):
        d.text((x, stroke + 4), w, font=font, fill=col + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255)); x += ww + sp
    sh = img.split()[3].filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(8))
    base = Image.new("RGBA", (tw + 20, th + 20), (0, 0, 0, 0))
    base.paste(Image.new("RGBA", (tw, th), (0, 0, 0, 150)), (10, 16), sh)
    base.alpha_composite(img, (10, 10))
    return np.asarray(base).astype(np.float32) / 255
CAP_IMGS = [render_line(parse(t), F_CAP) for _, t in CAPS]
def put(o, L, cx, cy, a=1.0, scale=1.0):
    if a <= 0: return
    if scale != 1.0:
        L = cv2.resize(L, (max(1, int(L.shape[1] * scale)), max(1, int(L.shape[0] * scale))), interpolation=cv2.INTER_LINEAR)
    hh, ww = L.shape[:2]; x0, y0 = int(cx - ww / 2), int(cy - hh / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + ww), min(H, y0 + hh)
    if xa >= xb or ya >= yb: return
    l = L[ya - y0:yb - y0, xa - x0:xb - x0]; al = l[..., 3:4] * a
    o[ya:yb, xa:xb] = o[ya:yb, xa:xb] * (1 - al) + l[..., :3] * 255 * al
def ease(v):
    v = min(max(v, 0.0), 1.0); return v * v * (3 - 2 * v)
def card(lines, pad=(46, 30), radius=30, fill=(12, 16, 26, 225), accent=RED):
    imgs = [render_line(parse(t), f, stroke=0) for t, f in lines]
    tw = max(i.shape[1] for i in imgs) + 2 * pad[0]; th = sum(i.shape[0] for i in imgs) + 2 * pad[1]
    base = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(base)
    d.rounded_rectangle((0, 0, tw - 1, th - 1), radius, fill=fill); d.rounded_rectangle((0, 0, 9, th - 1), 4, fill=accent + (255,))
    arr = np.asarray(base).astype(np.float32) / 255; y = pad[1]
    for i in imgs:
        x = (tw - i.shape[1]) // 2; al = i[..., 3:4]
        arr[y:y + i.shape[0], x:x + i.shape[1]] = arr[y:y + i.shape[0], x:x + i.shape[1]] * (1 - al) + i * al; y += i.shape[0]
    return arr
F_H1, F_H2 = ImageFont.truetype(INTER + "Inter-Black.otf", 92), ImageFont.truetype(INTER + "Inter-SemiBold.otf", 46)
HOOK = card([("*Heart attack* at 43?", F_H1), ("Why are young Indians at risk?", F_H2)])
STAT = card([("*1 in 3*", ImageFont.truetype(INTER + "Inter-Black.otf", 120)),
             ("severe heart attack (STEMI) patients", F_H2), ("in India were *under 50*", F_H2)])
F_N1, F_N2 = ImageFont.truetype(INTER + "Inter-Bold.otf", 44), ImageFont.truetype(INTER + "Inter-Medium.otf", 32)
def name_tag(n, t):
    return card([(n, F_N1), (t, F_N2)], pad=(36, 20), radius=18, fill=(12, 16, 26, 215), accent=BLUE)
TAG_N, TAG_P = name_tag("NAMAN GOSALIA", "Founder, AnginaX"), name_tag("PAYAL MITTAL", "Communication Head, TWCN")
OVERLAYS = [  # (image, start, end, centre y) on the short timeline
    (HOOK, 0.15, 3.30, 1000), (TAG_P, 9.60, 12.40, 1000), (TAG_N, 15.90, 18.70, 1000), (STAT, 20.55, 28.00, 990),
]

# ---------------------------------------------------------------- render
fl = os.path.join(TMP, "short_ln.json")
lu = subprocess.run(["ffmpeg", "-hide_banner", "-i", aud, "-af", "loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
j = json.loads(lu[lu.rindex("{"):lu.rindex("}") + 1])
LN = (f"loudnorm=I=-14:TP=-1:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", aud, "-map", "0:v", "-map", "1:a", "-af", LN, "-ar", "48000", "-c:v", "libx264", "-preset", "slow",
                        "-crf", "17", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                        "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
                        "-shortest", OUT], stdin=subprocess.PIPE)
T = 0.0; prev_shot, zoom = None, 1.0; nfr = 0
for s0, e0 in pieces:
    n = int(round((e0 - s0) * FPS)); s_mid = shot_at(s0 + 0.02)
    if prev_shot is not None and s_mid is prev_shot:       # jump cut inside one shot: switch framing so it reads as a cut
        zoom = 1.12 if zoom == 1.0 else 1.0
    else:
        zoom = 1.0
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s0:.4f}", "-i", SRC, "-frames:v", str(n), "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    last = None
    for k in range(n):
        b = dec.stdout.read(SW * SH * 3)
        fr = np.frombuffer(b, np.uint8).reshape(SH, SW, 3) if len(b) == SW * SH * 3 else last
        last = fr
        t_src = s0 + k / FPS; sh_ = shot_at(t_src)
        o = frame_for(fr, sh_, zoom if sh_ is s_mid else 1.0).astype(np.float32)
        t = T + k / FPS
        for img, a, b2, cy in OVERLAYS:
            if a <= t < b2:
                al = ease((t - a) / 0.25) * (1 - ease((t - (b2 - 0.25)) / 0.25)); put(o, img, W / 2, cy, al, 0.94 + 0.06 * ease((t - a) / 0.25))
        ci = max([i for i, (c0, _) in enumerate(CAPS) if c0 <= t + 1e-6], default=None)
        if ci is not None:
            c0 = CAPS[ci][0]; c1 = CAPS[ci + 1][0] if ci + 1 < len(CAPS) else total
            if t < min(c1, c0 + 2.6):
                u = ease((t - c0) / 0.10); put(o, CAP_IMGS[ci], W / 2, CAP_Y, 1.0, 0.92 + 0.08 * u)
        enc.stdin.write(np.clip(o, 0, 255).astype(np.uint8).tobytes()); nfr += 1
    dec.stdout.close(); dec.wait()
    T += n / FPS; prev_shot = s_mid
enc.stdin.close(); enc.wait()
print("wrote", OUT, nfr, "frames")
