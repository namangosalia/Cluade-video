"""Naman (podcast clip 5_1) on Lp(a): simple, straightforward vertical version (Naman's notes on the explainer cut):
one frame only (the original 16:9 podcast picture, uncropped, so its own "Lipoprotein (A)" / "Endothelial cells"
graphics stay as they were), no callouts, no black & white, no heart monitor. Plain captions under the picture.

- irrelevant bits removed: the host's "Okay"s, "This Lipoprotein A, one out of four individuals", "What does this do?
  LPA?", "It's made up?" exchange, "Just because of this"; kept her "Why is it so bad?" as the question he answers
- pauses shortened to a natural breath only (unhurried, easy to follow)
- ends on LEARN MORE
"""
import json, os, subprocess, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, ".tmp_simple"); os.makedirs(TMP, exist_ok=True)
SRC = os.path.join(HERE, "raw", "part1.mp4")
OUT = os.path.join(HERE, "output", "naman_lpa_simple_9x16.mp4")
W, H, FPS = 1080, 1920, 25
INTER = "/usr/share/fonts/opentype/inter/"
def F(n, s): return ImageFont.truetype(INTER + n, s)
def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

words = json.load(open(os.path.join(HERE, "words.json")))
wav = os.path.join(TMP, "a.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-ac", "1", "-ar", "16000", wav], check=True)
w = wave.open(wav); a16 = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

# ---------------------------------------------------------------- edit
START, END = 0.0, 71.80
CUTS = [(5.20, 5.98), (10.95, 15.72), (24.05, 27.04), (27.95, 28.70), (32.20, 32.90),
        (44.62, 50.95), (63.70, 64.74), (68.98, 69.70)]
rms = np.array([20 * np.log10(np.sqrt(np.mean(a16[i:i + 400] ** 2)) + 1e-9) for i in range(0, len(a16), 160)])
ends = [wd[1] for wd in words if wd[2].strip().endswith((".", "?", "!"))]
s_ = None
for i, q in enumerate(np.append(rms < -40, False)):
    if q and s_ is None: s_ = i
    if not q and s_ is not None:
        q0, q1 = s_ / 100, i / 100
        if q1 - q0 >= 0.45:                                  # only real pauses; a natural breath stays
            k = 0.50 if any(e - 0.2 <= q0 <= e + 0.35 for e in ends) else 0.34
            if q1 - q0 > k: CUTS.append((q0 + k / 2, q1 - k / 2))
        s_ = None
CUTS.sort(); merged = []
for s, e in CUTS:
    if merged and s <= merged[-1][1]: merged[-1] = (merged[-1][0], max(e, merged[-1][1]))
    else: merged.append((s, e))
keep, t0 = [], START
for s, e in merged:
    if s > t0 + 0.04 and s < END: keep.append((t0, s))
    t0 = max(t0, e)
keep.append((t0, END))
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
END_XF, CTA_HOLD = 0.5, 2.0
TOTAL = BODY + END_XF + CTA_HOLD
print(f"{len(keep)} pieces, body {BODY:.1f}s")

# ---------------------------------------------------------------- captions (source times; Hindi stays Hindi in English letters)
CAPS = [(0.00, 4.30, "There is one marker called LPA. Lipoprotein(a)."),
        (5.98, 10.95, "Now, the most dangerous one: one out of four or five Indians have it."),
        (15.72, 18.70, "So if it's that much important marker,"), (18.80, 21.95, "why don't we have that tested?"),
        (22.45, 24.05, "I mean, there is no medicine for that."), (27.04, 27.95, "Why is it so bad?"),
        (28.70, 32.20, "LPA is like one type of cholesterol, like bad cholesterol."),
        (32.90, 34.85, "It's genetically determined."), (34.90, 37.40, "It is very small. It goes under"),
        (37.40, 40.30, "the endothelial cell, which is like arteries ki jo wall hoti hai,"),
        (40.30, 42.95, "uske under oxidise hota hai,"), (42.95, 44.62, "woh plaque formation jo hota hai."),
        (50.95, 52.58, "It's a very atherogenic marker."),
        (52.62, 56.30, "We recently talked to one of the very big cardiologists in Mumbai."),
        (56.30, 58.40, "He has all his lipid profile fine."), (58.55, 61.05, "He got his angioplasty done"),
        (61.05, 63.70, "because of this one marker, LPA."), (64.74, 66.30, "And he's himself a cardiologist,"),
        (66.30, 67.95, "and he's talking about LPA as well."), (67.95, 68.98, "So he had elevated LPA."),
        (69.70, 71.80, "Now, obviously, normal people don't know about it.")]
F_CAP = F("Inter-SemiBold.otf", 50)
dd = ImageDraw.Draw(Image.new("L", (1, 1)))
def cap_layer(text):
    lines, cur = [], ""
    for w_ in text.split():
        if cur and dd.textlength(cur + " " + w_, font=F_CAP) > 940: lines.append(cur); cur = w_
        else: cur = (cur + " " + w_).strip()
    lines.append(cur)
    img = Image.new("RGBA", (W, 66 * len(lines) + 40), (0, 0, 0, 0))
    sh = Image.new("L", img.size, 0); ds = ImageDraw.Draw(sh)
    for i, ln in enumerate(lines): ds.text((W / 2, 20 + i * 66 + 3), ln, font=F_CAP, fill=230, anchor="ma")
    s2 = Image.new("RGBA", img.size, (0, 0, 0, 0)); s2.putalpha(sh.filter(ImageFilter.GaussianBlur(6)))
    img = Image.alpha_composite(img, s2); d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines): d.text((W / 2, 20 + i * 66), ln, font=F_CAP, fill=(255, 255, 255, 255), anchor="ma")
    return np.asarray(img).astype(np.float32) / 255
caps = []
for i, (s, e, t) in enumerate(CAPS):
    so, eo = out_of(s), out_of(e) + 0.25
    if i + 1 < len(CAPS):
        nx = out_of(CAPS[i + 1][0])
        if nx - eo < 0.5: eo = nx
    caps.append((so, eo, cap_layer(t)))

# ---------------------------------------------------------------- layout: one frame, the whole original picture
cap = cv2.VideoCapture(SRC); SW, SH = int(cap.get(3)), int(cap.get(4)); N = int(cap.get(7))
PH = int(round(W * SH / SW)); PY = 560                 # 1080 x 608 picture, upper-middle
CAP_Y = PY + PH + 50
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

# ---------------------------------------------------------------- audio
cutwav = os.path.join(TMP, "cut.wav")
fc_a = "".join(f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={max(0, e - s - 0.02):.3f}:d=0.02[a{i}];"
               for i, (s, e) in enumerate(keep)) + "".join(f"[a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=0:a=1,apad=whole_dur={TOTAL:.3f}[a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", fc_a, "-map", "[a]", "-ar", "48000", "-t", f"{TOTAL:.3f}", cutwav], check=True)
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
_pos, _cur = [0], [None]
def frame_at(k):
    if _pos[0] != k: cap.set(cv2.CAP_PROP_POS_FRAMES, k)
    ok, f = cap.read(); _pos[0] = k + 1
    if ok: _cur[0] = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
    return _cur[0]
def put(fr, L, x, y, a):
    hh, ww = min(L.shape[0], H - y), min(L.shape[1], W - x)
    L = L[:hh, :ww]; sub = fr[y:y + hh, x:x + ww]; al = L[..., 3:4] * a
    sub[:] = sub * (1 - al) + L[..., :3] * 255 * al
last = None
for fi in range(int(round(TOTAL * FPS))):
    tn = fi / FPS
    if tn < BODY:
        src = frame_at(min(int(round(src_of(tn) * FPS)), N - 1))
        # background: the same picture, softly blurred and dimmed, filling the vertical frame
        cw = int(SH * W / H)
        bg = cv2.resize(src[:, (SW - cw) // 2:(SW + cw) // 2], (W // 20, H // 20), interpolation=cv2.INTER_AREA)
        fr = cv2.resize(cv2.GaussianBlur(bg, (0, 0), 2.0), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) * 0.40
        pic = cv2.resize(src, (W, PH), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        fr[PY:PY + PH] = pic * 1.15 - cv2.GaussianBlur(pic, (0, 0), 1.6) * 0.15
        if tn < 0.4: fr = fr * ease(tn / 0.4)
        last = fr.copy()
        for s, e, L in caps:
            if s - 0.02 <= tn < e:
                put(fr, L, 0, CAP_Y, ease((tn - s) / 0.15) * (1 - ease((tn - (e - 0.15)) / 0.15))); break
    else:
        u = tn - BODY
        blur = cv2.GaussianBlur(last, (0, 0), 24) * 0.55
        mb = ease(u / END_XF); fr = last * (1 - mb) + blur * mb
        ca = ease((u - 0.15) / 0.35)
        if ca > 0: put(fr, CTA, (W - CTA.shape[1]) // 2, (H - CTA.shape[0]) // 2, ca)
    enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print("wrote", OUT)
