"""LANDSCAPE / EDUCATIONAL VERSION.

Blockages & blood flow (Gunjan Talks podcast, clips 1_3_1, 1_3_2_1, 1_3_3_1..3) in the style of Naman's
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
OUT = os.path.join(HERE, "output", "blood_flow_16x9.mp4")
W, H, FPS = 1920, 1080, 25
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
END_SRC = DUR                                       # keep the last line whole: "...karne ka tarika kya hai?" ends at the clip's end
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
END_XF, CTA_HOLD = 0.8, 2.3                         # slow fade, then LEARN MORE on screen for 2 s
TOTAL = BODY + END_XF + CTA_HOLD
print(f"{len(keep)} pieces, body {BODY:.1f}s (raw {DUR:.1f}s)")


# ---------------------------------------------------------------- picture: the original 16:9 podcast frame, as it is
cap = cv2.VideoCapture(comb); SW, SH = int(cap.get(3)), int(cap.get(4)); N = int(cap.get(7))
_pos, _cur = [0], [None]
def frame_at(k):
    if _pos[0] != k: cap.set(cv2.CAP_PROP_POS_FRAMES, k)
    ok, f = cap.read(); _pos[0] = k + 1
    if ok: _cur[0] = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
    return _cur[0]
def view(src_t, z=1.0):
    o = cv2.resize(frame_at(min(int(round(src_t * FPS)), N - 1)), (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    return o * 1.2 - cv2.GaussianBlur(o, (0, 0), 1.6) * 0.2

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
    z = 1.0 + 0.08 * ease(u / 6.0)                                      # slow push-in to the heart
    cw = HW_ / z; ch = cw * 9 / 16
    x0 = float(np.clip(HC[0] - cw / 2, 0, HW_ - cw)); y0 = float(np.clip(HC[1] - ch * 0.48, 0, HH_ - ch))
    sc = W / cw
    M = np.array([[sc, 0, -x0 * sc], [0, sc, -y0 * sc]], np.float32)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
BAND = (1 - 0.62 * np.exp(-((np.arange(H, dtype=np.float32) - H * 0.60) / 170) ** 2))[:, None, None]
CUTS_HEART = [(66, 74, "calm"), (157, 169, "clot")]
HEART = [(out_of(words[a][0]) - 0.1, out_of(words[b][1]) + 0.4, m) for a, b, m in CUTS_HEART]


# ---------------------------------------------------------------- captions: whole sentences, {red} = bad, [blue] = good
SENT = [(0, 5, "One is like {blockages} in arteries."), (6, 9, "Blood vessels get {clogged.}"),
        (10, 17, "That's why blood supply doesn't reach the heart,"), (18, 21, "and it gets {arrested.}"),
        (22, 27, "Is there anything else to it?"), (28, 35, "This blockage is called, in medical terms, {plaque.}"),
        (36, 41, "Can we survive with blockages? [Yes.]"), (42, 54, "If anyone has {80% blockages,} does it mean they'll die tomorrow? [No.]"),
        (55, 65, "[You can survive.] You can live [longer] as well, with blockages."), (66, 74, "You should just know what is your [blood flow.]"),
        (76, 83, "Right? And what kind of [lifestyle] you have?"), (84, 90, "How do you not {rupture} that plaque?"),
        (91, 107, "It's not like if you find out that you have {80% blockage,} then you'll die tomorrow."),
        (108, 113, "[You don't have to be afraid.]"), (114, 126, "You need to be [aware] of not adding {more blockages} to it."),
        (127, 138, "There are two ways: there's one hard plaque, and one {soft plaque.}"), (139, 143, "Soft plaque is {more dangerous,}"),
        (144, 150, "because it can easily get {ruptured.} Correct."), (151, 161, "And once the blockage gets ruptured, it becomes a {clot,}"),
        (162, 170, "and then it interferes with the {blood flow.} Exactly."), (171, 177, "All these macrophages go through white blood,"),
        (178, 186, "and that's when they {oxidise} in the plaque,"), (187, 191, "and then it creates {rupture,}"),
        (192, 204, "and then you get {angina,} or chest pain, or any kind of symptom."),
        (205, 211, "Blockages ko [identify] karne ka tarika kya hai?")]
F_CAP = ImageFont.truetype(INTER + "Inter-SemiBold.otf", 46)
dd = ImageDraw.Draw(Image.new("L", (1, 1)))
def tokens(text):
    out, col = [], WHITE
    for raw in text.split():
        if raw.startswith("{"): col = RED
        if raw.startswith("["): col = BLUE
        out.append((raw.replace("{", "").replace("}", "").replace("[", "").replace("]", ""), col))
        if "}" in raw or "]" in raw: col = WHITE
    return out
BAND_Y, BAND_H = 900, 180                                 # caption band over the bottom (also covers the podcast's own subtitles)
def cap_layer(text):
    toks = tokens(text); sp = dd.textlength(" ", font=F_CAP)
    lines, cur, cw = [], [], 0
    for t, c in toks:
        wv = dd.textlength(t, font=F_CAP)
        if cur and cw + sp + wv > 1640: lines.append(cur); cur, cw = [], 0
        cur.append((t, c, wv)); cw += (sp if len(cur) > 1 else 0) + wv
    lines.append(cur)
    img = Image.new("RGBA", (W, BAND_H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    y0 = (BAND_H - 60 * len(lines)) / 2
    for li, ln in enumerate(lines):
        lw = sum(x[2] for x in ln) + sp * (len(ln) - 1); x = (W - lw) / 2
        for t, c, wv in ln:
            d.text((x, y0 + li * 60), t, font=F_CAP, fill=c + (255,)); x += wv + sp
    return np.asarray(img).astype(np.float32) / 255
caps = []
for i, (w0, w1, text) in enumerate(SENT):
    s, e = out_of(words[w0][0]) - 0.05, out_of(words[w1][1]) + 0.4
    if i + 1 < len(SENT):
        nx = out_of(words[SENT[i + 1][0]][0]) - 0.05
        if nx - e < 0.6: e = nx
    caps.append((s, e, cap_layer(text)))
caps[-1] = (caps[-1][0], BODY + 0.4, caps[-1][2])                 # the last line stays up until the fade
_g = np.linspace(0, 1, BAND_H, dtype=np.float32)
BAND = (0.55 + 0.37 * np.clip(_g * 2.2, 0, 1))[:, None, None]          # dark band: hides the podcast's own subtitles

# ---------------------------------------------------------------- educational cards (top right)
def card(title, line, col):
    ft, fl = ImageFont.truetype(POP, 40), F("Inter-Medium.otf", 30)
    wv = int(max(dd.textlength(title, font=ft), dd.textlength(line, font=fl))) + 70
    pad = 20; hh = 118
    img = Image.new("RGBA", (wv + 2 * pad, hh + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", img.size, 0); ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 8, pad + wv, pad + hh + 8), 18, fill=150)
    img.putalpha(sh.filter(ImageFilter.GaussianBlur(12))); d = ImageDraw.Draw(img)
    d.rounded_rectangle((pad, pad, pad + wv, pad + hh), 18, fill=(10, 14, 24, 225))
    d.rectangle((pad, pad + 14, pad + 6, pad + hh - 14), fill=col + (255,))
    d.text((pad + 32, pad + 14), title, font=ft, fill=col + (255,))
    d.text((pad + 32, pad + 70), line, font=fl, fill=(232, 236, 244, 255))
    return np.asarray(img).astype(np.float32) / 255
CARDS = [(28, 35, card("PLAQUE", "A blockage inside the artery wall", RED)),
         (42, 54, card("80% BLOCKAGE", "Does not mean death tomorrow", BLUE)),
         (66, 74, card("KNOW YOUR BLOOD FLOW", "How well blood reaches the heart", BLUE)),
         (131, 143, card("SOFT PLAQUE", "More dangerous: it ruptures easily", RED)),
         (151, 170, card("RUPTURE TURNS INTO A CLOT", "The clot blocks the blood flow", RED)),
         (192, 204, card("SYMPTOMS", "Angina (chest pain) and more", RED)),
         (205, 211, card("IDENTIFY BLOCKAGES", "Know where your heart stands", BLUE))]
CARDS = [(out_of(words[a][0]), out_of(words[b][1]) + 1.0, L) for a, b, L in CARDS]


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
XJ = 0.35
last, blur = None, None
for fi in range(int(round(TOTAL * FPS))):
    tn = fi / FPS
    if tn < BODY:
        fr = view(src_of(tn))
        for j in OUT_JOINS:
            if j <= tn < j + XJ:
                m = ease((tn - j) / XJ); fr = view(src_of(max(0.0, j - 1.0 / FPS))) * (1 - m) + fr * m
        for h0, h1, mood in HEART:
            if h0 - 0.5 <= tn < h1 + 0.5:
                m = ease((tn - (h0 - 0.5)) / 0.5) * (1 - ease((tn - h1) / 0.5))
                fr = fr * (1 - m) + heart_frame(tn - (h0 - 0.5), mood) * m
        if tn < 0.4: fr = fr * ease(tn / 0.4)
        fr[BAND_Y:BAND_Y + BAND_H] *= (1 - BAND)
        last = fr.copy()                                       # (with the band, so the podcast's subtitle stays hidden at the end)
        for s, e, L in caps:
            if s <= tn < e:
                put(fr, L, 0, BAND_Y, ease((tn - s) / 0.15) * (1 - ease((tn - (e - 0.15)) / 0.15))); break
        for s, e, L in CARDS:
            if s <= tn < e:
                a = ease((tn - s) / 0.4) * (1 - ease((tn - (e - 0.4)) / 0.4))
                put(fr, L, 30 - int(30 * (1 - a)) if a >= 1 else max(0, 30 - int(30 * (1 - a))), 30, a)   # top left (the podcast logo is top right)
    else:
        u = tn - BODY
        if blur is None: blur = cv2.GaussianBlur(last, (0, 0), 26) * 0.55
        mb = ease(u / END_XF); fr = last * (1 - mb) + blur * mb
        ca = ease((u - 0.0) / 0.3)
        if ca > 0: put(fr, CTA, (W - CTA.shape[1]) // 2, (H - CTA.shape[0]) // 2, ca)
    enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print("wrote", OUT)
