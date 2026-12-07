"""Blockages & blood flow (Gunjan Talks podcast, clips 1_3_1, 1_3_2_1, 1_3_3_1..3) in the style of Naman's
"one life." reference: tight close-up on whoever speaks, short bold lowercase phrases at chin level, crisp white
with key words in red (bad) or blue (good). Calm pace (only long pauses shortened), soft dissolves at the clip joins.
The heart image (img/heart.png) is a slow blood-flow animation on "what is your blood flow" (calm) and on
"it becomes a clot ... interferes with the blood flow" (the flow dims and turns red). Ends on LEARN MORE.
"""
import json, os, subprocess, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
OUT = os.path.join(HERE, "output", "blood_flow_9x16.mp4")
W, H, FPS = 1080, 1920, 25
POP = os.path.join(REPO, "assets", "fonts", "poppins-latin-800-normal.woff")
INTER = "/usr/share/fonts/opentype/inter/"
WHITE, RED, BLUE = (255, 255, 255), (240, 72, 72), (88, 170, 255)
def F(n, s): return ImageFont.truetype(INTER + n, s)
def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- sources (re-encoded join: the clips' streams differ)
parts = [os.path.join(HERE, "raw", f"part{i}.mp4") for i in range(1, 6)]
comb = os.path.join(TMP, "combined.mkv")
fc = "".join(f"[{i}:v]fps={FPS},format=yuv420p,setpts=PTS-STARTPTS[v{i}];[{i}:a]aresample=48000,asetpts=PTS-STARTPTS[a{i}];" for i in range(5))
fc += "".join(f"[v{i}][a{i}]" for i in range(5)) + "concat=n=5:v=1:a=1[v][a]"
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

# ---------------------------------------------------------------- edit: only long pauses shortened (not rushed)
rms = np.array([20 * np.log10(np.sqrt(np.mean(a16[i:i + 400] ** 2)) + 1e-9) for i in range(0, len(a16), 160)])
SIL = min(-30.0, float(np.percentile(rms[rms > -90], 90)) - 20.0)
ends = [wd[1] for wd in words if wd[2].strip().endswith((".", "?", "!"))]
cuts, s_ = [], None
for i, q in enumerate(np.append(rms < SIL, False)):
    if q and s_ is None: s_ = i
    if not q and s_ is not None:
        q0, q1 = s_ / 100, i / 100
        if q1 - q0 >= 0.45:
            k = 0.50 if any(e - 0.2 <= q0 <= e + 0.35 for e in ends) else 0.34
            if q1 - q0 > k: cuts.append((q0 + k / 2, q1 - k / 2))
        s_ = None
END_SRC = words[-1][1] + 0.4
keep, t0 = [], 0.0
for s, e in sorted(cuts):
    if s > t0 + 0.04 and s < END_SRC: keep.append((t0, s))
    t0 = max(t0, e)
keep.append((t0, min(END_SRC, DUR)))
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
END_XF, CTA_HOLD = 0.5, 2.0
TOTAL = BODY + END_XF + CTA_HOLD
print(f"{len(keep)} pieces, body {BODY:.1f}s (raw {DUR:.1f}s)")

# ---------------------------------------------------------------- framing: close-up on the speaker, per camera shot
cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
cap = cv2.VideoCapture(comb); SW, SH = int(cap.get(3)), int(cap.get(4))
faces, hists, graphic = [], [], []
while True:
    ok, f = cap.read()
    if not ok: break
    small = cv2.resize(f, (SW // 2, SH // 2), interpolation=cv2.INTER_AREA)
    hh = cv2.calcHist([cv2.cvtColor(small, cv2.COLOR_BGR2HSV)], [0, 1], None, [32, 32], [0, 180, 0, 256]); hists.append(cv2.normalize(hh, hh).flatten())
    d = cascade.detectMultiScale(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), 1.1, 5, minSize=(30, 30))
    big = [b for b in d if b[2] > 40]
    left = [b for b in big if b[0] + b[2] / 2 < SW / 4]; right = [b for b in big if b[0] + b[2] / 2 > SW / 4]
    faces.append(max(left, key=lambda b: b[2]) if (left and right) else (max(d, key=lambda b: b[2]) if len(d) else None))
    graphic.append(float(small[60:300, 200:440].mean()) > 175)              # the podcast's full-frame white graphic cards
N = len(hists)
shots = [0] + [k for k in range(1, N) if cv2.compareHist(hists[k - 1], hists[k], cv2.HISTCMP_BHATTACHARYYA) > 0.35] + [N]
FX, FY, FS = np.zeros(N), np.zeros(N), np.zeros(N)
for a_, b_ in zip(shots, shots[1:]):
    ks = [k for k in range(a_, b_) if faces[k] is not None]
    if ks:
        med = lambda v: np.array([np.median(v[max(0, j - 6):j + 7]) for j in range(len(v))])
        ker = np.exp(-0.5 * (np.arange(-40, 41) / 20.0) ** 2); ker /= ker.sum()
        sm = lambda v: np.convolve(np.pad(v, 40, mode="edge"), ker, mode="same")[40:-40]
        FX[a_:b_] = sm(np.interp(np.arange(a_, b_), ks, med(np.array([(faces[k][0] + faces[k][2] / 2) * 2 for k in ks], np.float32))))
        FY[a_:b_] = sm(np.interp(np.arange(a_, b_), ks, med(np.array([(faces[k][1] + faces[k][3] / 2) * 2 for k in ks], np.float32))))
        FS[a_:b_] = float(np.median([faces[k][2] * 2 for k in ks]))
    else:
        FX[a_:b_], FY[a_:b_], FS[a_:b_] = SW / 2, SH * 0.4, SH / 3
cap = cv2.VideoCapture(comb); _pos, _cur = [0], [None]
def frame_at(k):
    if _pos[0] != k: cap.set(cv2.CAP_PROP_POS_FRAMES, k)
    ok, f = cap.read(); _pos[0] = k + 1
    if ok: _cur[0] = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
    return _cur[0]
def view(src_t, z):
    k = min(int(round(src_t * FPS)), N - 1); src = frame_at(k)
    if graphic[k]:                                    # show the podcast's own graphic card whole, over a blurred fill
        cw = int(SH * W / H)
        bg = cv2.resize(src[:, (SW - cw) // 2:(SW + cw) // 2], (W // 20, H // 20), interpolation=cv2.INTER_AREA)
        fr = cv2.resize(cv2.GaussianBlur(bg, (0, 0), 2), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) * 0.45
        ph = int(W * SH / SW); fr[(H - ph) // 2 - 120:(H - ph) // 2 - 120 + ph] = cv2.resize(src, (W, ph), interpolation=cv2.INTER_LANCZOS4)
        return fr
    CLEAN = 596                                        # stop above the podcast's burned-in question subtitles
    ch = float(np.clip(FS[k] * 3.0, 420, CLEAN)) / z; cw = ch * 9 / 16
    x0 = float(np.clip(FX[k] - cw / 2, 0, SW - cw)); y0 = float(np.clip(FY[k] - ch * 0.36, 0, CLEAN - ch))
    sc = W / cw
    M = np.array([[sc, 0, -x0 * sc], [0, sc, -y0 * sc]], np.float32)
    o = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    return o * 1.3 - cv2.GaussianBlur(o, (0, 0), 2.0) * 0.3

# ---------------------------------------------------------------- blood-flow animation from the heart image
HIMG = cv2.cvtColor(cv2.imread(os.path.join(HERE, "img", "heart.png")), cv2.COLOR_BGR2RGB).astype(np.float32)
HH_, HW_ = HIMG.shape[:2]
HC = (690, 560)                                        # the heart in the image
_hsv = cv2.cvtColor(HIMG.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
GLOW = (np.clip((_hsv[..., 2] - 170) / 85, 0, 1) * np.clip((_hsv[..., 1] - 40) / 120, 0, 1) *
        ((_hsv[..., 0] < 30) | (_hsv[..., 0] > 165)))[..., None]          # the warm, glowing vessels
_yy, _xx = np.mgrid[0:HH_, 0:HW_].astype(np.float32)
DIST = np.sqrt((_xx - HC[0]) ** 2 + (_yy - HC[1]) ** 2)
def heart_frame(u, mood):
    """u: seconds into the cutaway. mood 'calm': warm pulses travel outward from the heart; 'clot': the flow dims, turns red"""
    beat = 1.0 if mood == "calm" else 0.75                               # beats per second (slows when clotting)
    wave_ = 0.5 + 0.5 * np.sin(2 * np.pi * (beat * u - DIST / 260.0))
    k = ease(u / 3.0) if mood == "clot" else 0.0
    gain = (0.14 * (1 - 0.6 * k)) * wave_[..., None] * GLOW
    img = HIMG * 0.82 * (1 + gain)                                      # calmer, so the captions read
    if mood == "clot":
        img = img * (1 - 0.35 * k) + img * np.array([1.25, 0.55, 0.55], np.float32) * 0.35 * k
    z = 1.0 + 0.10 * ease(u / 6.0)                                      # slow push-in to the heart
    ch = HH_ / z; cw = ch * 9 / 16
    x0 = float(np.clip(HC[0] - cw / 2, 0, HW_ - cw)); y0 = float(np.clip(HC[1] - ch * 0.48, 0, HH_ - ch))
    sc = W / cw
    M = np.array([[sc, 0, -x0 * sc], [0, sc, -y0 * sc]], np.float32)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
BAND = (1 - 0.62 * np.exp(-((np.arange(H, dtype=np.float32) - H * 0.60) / 170) ** 2))[:, None, None]
CUTS_HEART = [(66, 74, "calm"), (157, 169, "clot")]
HEART = [(out_of(words[a][0]) - 0.1, out_of(words[b][1]) + 0.4, m) for a, b, m in CUTS_HEART]

# ---------------------------------------------------------------- captions: lowercase phrases at chin level; {red} [blue]
CHUNKS = [(0, 3, "one is like {blockages}"), (4, 5, "in arteries."), (6, 9, "blood vessels get {clogged.}"),
          (10, 13, "that's why blood supply"), (14, 17, "doesn't reach the heart,"), (18, 21, "and it gets {arrested.}"),
          (22, 27, "is there anything else to it?"), (28, 31, "this blockage is called,"), (32, 35, "in medical terms, {plaque.}"),
          (36, 40, "can we survive with blockages?"), (41, 41, "[yes.]"), (42, 47, "if anyone has {80% blockages,}"),
          (48, 50, "does it mean"), (51, 53, "they'll die tomorrow?"), (54, 54, "[no.]"), (55, 57, "[you can survive,]"),
          (58, 63, "you can live [longer] as well"), (64, 65, "with blockages."), (66, 69, "you should just know"),
          (70, 74, "what is your [blood flow.]"), (76, 80, "right? and what kind"), (81, 83, "of [lifestyle] you have?"),
          (84, 90, "how do you not {rupture} that plaque?"), (91, 95, "it's not like if you"),
          (96, 103, "find out you have {80% blockage}"), (104, 107, "then you'll die tomorrow."),
          (108, 113, "[you don't have to be afraid.]"), (114, 118, "you need to be [aware]"),
          (119, 126, "not to add {more blockages} to it."), (127, 130, "there are two ways."), (131, 134, "there's one hard plaque"),
          (135, 138, "and one {soft plaque.}"), (139, 143, "soft plaque is {more dangerous.}"),
          (144, 149, "because it can easily get {ruptured.}"), (150, 150, "correct."), (151, 156, "and once the blockage gets ruptured,"),
          (157, 161, "it becomes a {clot}"), (162, 165, "and then it interferes"), (166, 169, "with the {blood flow.}"),
          (170, 170, "exactly."), (171, 173, "all these macrophages"), (174, 177, "go through white blood,"),
          (178, 182, "and that's when they {oxidise}"), (183, 186, "basically in the plaque,"), (187, 191, "and then it creates {rupture,}"),
          (192, 196, "and then you get {angina,}"), (197, 199, "or chest pain,"), (200, 204, "or any kind of symptom."),
          (205, 211, "what is the way to [identify blockages?]")]
F_CAP = ImageFont.truetype(POP, 78)
dd = ImageDraw.Draw(Image.new("L", (1, 1)))
def tokens(text):
    out, col = [], WHITE
    for raw in text.split():
        if raw.startswith("{"): col = RED
        if raw.startswith("["): col = BLUE
        out.append((raw.strip("{}[]"), col))
        if raw.endswith("}") or raw.endswith("]") or raw.rstrip(".,?!").endswith(("}", "]")): col = WHITE
    return out
def cap_layer(text):
    toks = tokens(text); sp = dd.textlength(" ", font=F_CAP)
    lines, cur, cw = [], [], 0
    for t, c in toks:
        wv = dd.textlength(t, font=F_CAP)
        if cur and cw + sp + wv > 920: lines.append(cur); cur, cw = [], 0
        cur.append((t, c, wv)); cw += (sp if len(cur) > 1 else 0) + wv
    lines.append(cur)
    img = Image.new("RGBA", (W, 96 * len(lines) + 60), (0, 0, 0, 0))
    def draw(d, shadow):
        for li, ln in enumerate(lines):
            lw = sum(x[2] for x in ln) + sp * (len(ln) - 1); x = (W - lw) / 2
            for t, c, wv in ln:
                d.text((x + (0 if not shadow else 0), 30 + li * 96 + (4 if shadow else 0)), t, font=F_CAP, fill=150 if shadow else c + (255,))
                x += wv + sp
    sh = Image.new("L", img.size, 0); draw(ImageDraw.Draw(sh), True)
    s2 = Image.new("RGBA", img.size, (0, 0, 0, 0)); s2.putalpha(sh.filter(ImageFilter.GaussianBlur(10)))
    img = Image.alpha_composite(img, s2); draw(ImageDraw.Draw(img), False)
    return np.asarray(img).astype(np.float32) / 255
caps = []
for i, (w0, w1, text) in enumerate(CHUNKS):
    s, e = out_of(words[w0][0]), out_of(words[w1][1]) + 0.35
    if i + 1 < len(CHUNKS):
        nx = out_of(words[CHUNKS[i + 1][0]][0])
        if nx - e < 0.45: e = nx
    caps.append((s, e, cap_layer(text)))
CAP_CY = int(H * 0.60)

def make_cta(text):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1))); f = F("Inter-SemiBold.otf", 40); track = 6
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

# ---------------------------------------------------------------- audio: the edit with short crossfades, clean voice
cutwav = os.path.join(TMP, "cut.wav")
fl = "".join(f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={max(0, e - s - 0.03):.3f}:d=0.03[a{i}];"
             for i, (s, e) in enumerate(keep)) + "".join(f"[a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=0:a=1,apad=whole_dur={TOTAL:.3f}[a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", comb, "-filter_complex", fl, "-map", "[a]", "-ar", "48000", "-t", f"{TOTAL:.3f}", cutwav], check=True)
VOICE = ("highpass=f=70,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2,highshelf=f=9000:g=1.5,"
         "deesser=i=0.3,acompressor=threshold=0.1:ratio=2.2:attack=8:release=160:makeup=1.4")
_m = subprocess.run(["ffmpeg", "-hide_banner", "-i", cutwav, "-af", VOICE + ",loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
_j = json.loads(_m[_m.rindex("{"):_m.rindex("}") + 1])
VOICE += (f",loudnorm=I=-14:TP=-1:LRA=7:measured_I={_j['input_i']}:measured_TP={_j['input_tp']}:measured_LRA={_j['input_lra']}:"
          f"measured_thresh={_j['input_thresh']}:offset={_j['target_offset']}:linear=true")

# ---------------------------------------------------------------- render
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", cutwav, "-map", "0:v", "-map", "1:a", "-af", VOICE, "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                        "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-colorspace", "bt709", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT],
                       stdin=subprocess.PIPE)
def put(fr, L, x, y, a):
    hh, ww = min(L.shape[0], H - y), min(L.shape[1], W - x)
    L = L[:hh, :ww]; sub = fr[y:y + hh, x:x + ww]; al = L[..., 3:4] * a
    sub[:] = sub * (1 - al) + L[..., :3] * 255 * al
XJ = 0.35                                              # soft dissolve at each clip join
last, blur = None, None
for fi in range(int(round(TOTAL * FPS))):
    tn = fi / FPS
    if tn < BODY:
        z = 1.0 + 0.04 * ((tn % 10) / 10)                              # very gentle push
        fr = view(src_of(tn), z)
        for j in OUT_JOINS:                                            # blend the end of the previous clip into the next
            if j <= tn < j + XJ:
                prev = view(src_of(max(0.0, j - 1.0 / FPS)), z)
                m = ease((tn - j) / XJ); fr = prev * (1 - m) + fr * m
        for h0, h1, mood in HEART:
            if h0 - 0.5 <= tn < h1 + 0.5:
                m = ease((tn - (h0 - 0.5)) / 0.5) * (1 - ease((tn - h1) / 0.5))
                hf = heart_frame(tn - (h0 - 0.5), mood) * BAND               # darker band so the captions read
                fr = fr * (1 - m) + hf * m
        if tn < 0.4: fr = fr * ease(tn / 0.4)
        last = fr.copy()
        for s, e, L in caps:
            if s - 0.02 <= tn < e:
                p = ease((tn - s) / 0.2); q = 1 - ease((tn - (e - 0.15)) / 0.15)
                sc = 0.95 + 0.05 * p
                Ls = cv2.resize(L, (int(L.shape[1] * sc), int(L.shape[0] * sc)), interpolation=cv2.INTER_AREA) if sc < 0.999 else L
                put(fr, Ls, (W - Ls.shape[1]) // 2, CAP_CY - Ls.shape[0] // 2, p * q); break
    else:
        u = tn - BODY
        if blur is None: blur = cv2.GaussianBlur(last, (0, 0), 26) * 0.55
        mb = ease(u / END_XF); fr = last * (1 - mb) + blur * mb
        ca = ease((u - 0.15) / 0.35)
        if ca > 0: put(fr, CTA, (W - CTA.shape[1]) // 2, (H - CTA.shape[0]) // 2, ca)
    enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print("wrote", OUT)
