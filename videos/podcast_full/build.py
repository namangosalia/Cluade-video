"""Naman Gosalia full podcast, part 2 of 3: clean conversation edit, original 16:9 frame (1280x720, 24 fps).

Cuts (Naman's list):
- "but first, we have to ... our concept is ... only old people get heart attack, young population are immune, aisa nahi hai"
- "aisa nahi ki sirf old age ko hota hai, so that's one part" (with "the second part is, you know", which led into it)
- keep "heart attack ke bahut saare risk factors"; cut "and all these risk factors ... don't discriminate between age,
  gender ... kisi ko bhi ho sakta hai"
- "ek to pehla yeh baat hai"; "ab risk factors ... uske saath so many other factors ... modern lifestyle"; "right?"
- "can't escape it, right" and "uske upar other factors like genetic factors, the way we live, the way we eat, the way
  I mean" -> picks up at "our physical inactivity ... aur yeh humein pata hi nahi hai"
- "toh yeh cheez, dusri cheez, India's study ... we are very much aligned with the study"
- "haina, wo"; the second "one third of the population"; the closing "but yeh itna hyper focus ... uncommon"
Polish: long pauses tightened to a breath, studio voice chain + -14 LUFS, a gentle punch-in on cuts that stay on the
same camera (so jump cuts read as a camera change), lower third for Naman, small clean captions.
"""
import json, os, subprocess, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
SRC = os.path.join(HERE, "raw", "part2.mp4")
OUT = os.path.join(HERE, "output", "podcast_part2_16x9.mp4")
W, H, FPS, SR = 1280, 720, 24, 48000
INTER = "/usr/share/fonts/opentype/inter/"
WHITE, BLUE = (255, 255, 255), (88, 170, 255)
def F(n, s): return ImageFont.truetype(INTER + n, s)
def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- edit decision list (raw seconds)
PIECES = [(0.00, 13.74), (26.80, 31.19), (36.22, 39.60), (46.30, 55.00), (70.15, 73.64), (84.56, 102.74),
          (110.52, 119.27), (121.24, 122.74), (124.85, 128.12)]
p = os.path.join(TMP, "a.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-ac", "2", "-ar", str(SR), p], check=True)
w = wave.open(p); A = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, 2) / 32768
mono = A.mean(1)[::3]                                       # 16 kHz for the pause finder
rms = np.array([20 * np.log10(np.sqrt(np.mean(mono[i:i + 320] ** 2)) + 1e-9) for i in range(0, len(mono) - 320, 320)])
SIL = min(-32.0, float(np.percentile(rms[rms > -90], 90)) - 22.0)
keep = []
for s, e in PIECES:                                         # inside each piece, pauses over 0.55 s become 0.34 s
    i0, i1 = int(s / 0.02), int(e / 0.02); run = None; t = s
    for i in range(i0, i1 + 1):
        q = i < i1 and rms[i] < SIL
        if q and run is None: run = i
        if not q and run is not None:
            q0, q1 = run * 0.02, i * 0.02
            if q1 - q0 > 0.55 and q0 > s + 0.1 and q1 < e - 0.1:
                keep.append((t, q0 + 0.17)); t = q1 - 0.17
            run = None
    keep.append((t, e))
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
        if tn < acc + (e - s): return s + tn - acc
        acc += e - s
    return keep[-1][1]
print(f"{len(keep)} pieces, {BODY:.1f}s (raw {len(A) / SR:.1f}s)")

# ---------------------------------------------------------------- camera / punch-in planning
cap = cv2.VideoCapture(SRC); SFPS = cap.get(5); SN = int(cap.get(7)); _st = {"pos": 0, "cur": None}
def raw_frame(t):
    k = min(max(0, int(round(t * SFPS))), SN - 1)
    if _st["pos"] != k: cap.set(cv2.CAP_PROP_POS_FRAMES, k)
    ok, f = cap.read(); _st["pos"] = k + 1
    if ok: _st["cur"] = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
    return _st["cur"]
SHOTS = [0, 4.75, 21.96, 24.79, 31.04, 34.75, 35.96, 40.12, 53.88, 76.29, 97.17, 105.5, 124.54, 128.08, 999]
GRAPHIC = (35.96, 40.12)                                    # the risk-factors graphic: never zoomed
shot_of = lambda t: max(i for i, s in enumerate(SHOTS) if s <= t)
fc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
def face_centre(t0, t1):
    xs, ys = [], []
    for t in np.linspace(t0 + 0.1, t1 - 0.1, 5):
        g = cv2.cvtColor(raw_frame(t), cv2.COLOR_RGB2GRAY)
        d = fc.detectMultiScale(g, 1.1, 5, minSize=(60, 60))
        if len(d):
            x, y, w_, h_ = max(d, key=lambda b: b[2]); xs.append(x + w_ / 2); ys.append(y + h_ / 2)
    return (float(np.median(xs)), float(np.median(ys))) if xs else (W / 2, H * 0.4)
# a "segment" = a stretch of output that shows one camera without an edit in between
segs, acc = [], 0.0
for s, e in keep:
    bounds = [s] + [b for b in SHOTS if s < b < e] + [e]
    for a, b in zip(bounds, bounds[1:]):
        segs.append(dict(t0=acc, t1=acc + b - a, s0=a, s1=b, shot=shot_of(a + 0.01))); acc += b - a
zoom = 1.0
for i, sg in enumerate(segs):
    g = GRAPHIC[0] <= sg["s0"] < GRAPHIC[1]
    if i and segs[i - 1]["shot"] == sg["shot"] and not g and abs(segs[i - 1]["s1"] - sg["s0"]) > 0.05:
        zoom = 1.12 if segs[i - 1]["z"] == 1.0 else 1.0       # same camera across an edit: change the framing
    elif i == 0 or segs[i - 1]["shot"] != sg["shot"]:
        zoom = 1.0
    sg["z"] = 1.0 if g else zoom
    sg["c"] = face_centre(sg["s0"], sg["s1"]) if sg["z"] > 1 else (W / 2, H / 2)
print("punch-ins at", [round(sg["t0"], 1) for sg in segs if sg["z"] > 1])
def frame_out(tn):
    sg = next(s for s in segs if tn < s["t1"]) if tn < segs[-1]["t1"] else segs[-1]
    f = raw_frame(min(src_of(tn), 128.04)).astype(np.float32)   # the camera changes at 128.08; audio runs to 128.12
    z = sg["z"]
    if z > 1.0:
        cw, ch = W / z, H / z
        cx, cy = sg["c"]; cy = cy + ch * 0.12                # keep some headroom above the face
        x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
        f = cv2.resize(f[int(y0):int(y0 + ch), int(x0):int(x0 + cw)], (W, H), interpolation=cv2.INTER_LANCZOS4)
        f = f * 1.2 - cv2.GaussianBlur(f, (0, 0), 1.4) * 0.2
    return f

# ---------------------------------------------------------------- lower third + captions
def put(fr, L, x, y, a=1.0):
    x, y = int(x), int(y)
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + L.shape[1]), min(H, y + L.shape[0])
    if x1 <= x0 or y1 <= y0 or a <= 0: return
    L = L[y0 - y:y1 - y, x0 - x:x1 - x]; al = L[..., 3:4] * a
    fr[y0:y1, x0:x1] = fr[y0:y1, x0:x1] * (1 - al) + L[..., :3] * 255 * al
def lower_third():
    f1, f2 = F("Inter-Bold.otf", 30), F("Inter-Medium.otf", 21)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    tw = int(max(d0.textlength("NAMAN GOSALIA", font=f1) + 3 * 12, d0.textlength("Founder, AnginaX", font=f2))) + 52
    img = Image.new("RGBA", (tw, 92), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, tw, 91), fill=(10, 14, 24, 215)); d.rectangle((0, 0, 5, 91), fill=BLUE + (255,))
    x = 26
    for ch in "NAMAN GOSALIA":
        d.text((x, 14), ch, font=f1, fill=(255, 255, 255, 255)); x += d0.textlength(ch, font=f1) + 3
    d.text((26, 54), "Founder, AnginaX", font=f2, fill=(170, 200, 235, 255))
    return np.asarray(img).astype(np.float32) / 255
LT = lower_third(); LT_T = (out_of(5.0), out_of(10.6))
F_CAP = F("Inter-SemiBold.otf", 28)
dd = ImageDraw.Draw(Image.new("L", (1, 1)))
def cap_layer(text):
    tw = int(dd.textlength(text, font=F_CAP)) + 40
    img = Image.new("RGBA", (tw, 52), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for dx, dy, al in ((0, 2, 150), (1, 2, 110), (-1, 2, 110)): d.text((20 + dx, 8 + dy), text, font=F_CAP, fill=(0, 0, 0, al))
    d.text((20, 8), text, font=F_CAP, fill=(255, 255, 255, 255))
    return np.asarray(img).astype(np.float32) / 255
CAPS_RAW = [  # (raw start, raw end, text)
    (0.00, 4.55, "...people are now at a major risk of getting a heart attack."),
    (4.85, 8.90, "First of all, it's unfortunate that an actor"),
    (9.10, 13.30, "who was assumed to be fit got a heart attack at the age of 43."),
    (26.80, 31.10, "Heart attack can happen at any age, to men and women alike."),
    (36.22, 39.55, "Heart attack ke bahut saare risk factors hain."),
    (46.30, 49.40, "If someone is having a heart attack at the age of 45,"),
    (49.45, 53.65, "that means he or she developed that heart disease at the age of 25."),
    (53.70, 54.95, "So it doesn't happen suddenly."),
    (70.15, 73.62, "We are bound to live this modern way of living."),
    (84.56, 90.25, "Our physical inactivity, metabolic profile, genetic susceptibility, environmental exposures,"),
    (90.30, 95.05, "all these co-create complex cardiovascular risk, which is heart risk."),
    (95.10, 96.60, "Aur yeh humein pata hi nahi hai."),
    (97.40, 102.72, "So young people don't know their heart health, where they stand."),
    (110.52, 114.80, "One third of the young population in India who presented with STEMI,"),
    (114.85, 119.25, "which is a severe heart attack, a major coronary artery block,"),
    (121.24, 122.72, "they were under the age of 50."),
    (124.85, 128.12, "So we know that the younger population is getting heart attacks."),
]
CAPS = []
for s, e, t in CAPS_RAW:
    L = cap_layer(t)
    if L.shape[1] > W - 60: L = cv2.resize(L, (W - 60, int(L.shape[0] * (W - 60) / L.shape[1])), interpolation=cv2.INTER_AREA)
    CAPS.append((out_of(s), out_of(e), L))
_g = np.linspace(0, 1, 150, dtype=np.float32)
BAND = (0.5 * np.clip(_g * 1.4, 0, 1) ** 1.4)[:, None, None]  # soft shade behind the captions

# ---------------------------------------------------------------- audio
parts = []
for s, e in keep:
    x = A[int(s * SR):int(e * SR)].copy(); fz = min(len(x) // 2, int(0.02 * SR))
    if fz: x[:fz] *= np.linspace(0, 1, fz)[:, None]; x[-fz:] *= np.linspace(1, 0, fz)[:, None]
    parts.append(x)
cutw = os.path.join(TMP, "cut.wav")
with wave.open(cutw, "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((np.clip(np.concatenate(parts), -1, 1) * 32767).astype("<i2").tobytes())
VOICE = ("highpass=f=75,afftdn=nr=12:nf=-40,equalizer=f=220:t=q:w=1:g=-2,equalizer=f=3000:t=q:w=1.2:g=2.5,"
         "highshelf=f=9000:g=1.5,deesser=i=0.3,acompressor=threshold=0.09:ratio=2.5:attack=6:release=150:makeup=1.5,"
         "afade=t=out:st=" + f"{BODY - 0.06:.3f}" + ":d=0.06")
vw = os.path.join(TMP, "voice.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", cutw, "-af", VOICE, vw], check=True)
_m = subprocess.run(["ffmpeg", "-hide_banner", "-i", vw, "-af", "loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
_j = json.loads(_m[_m.rindex("{"):_m.rindex("}") + 1])
LN = (f"loudnorm=I=-14:TP=-1:LRA=7:measured_I={_j['input_i']}:measured_TP={_j['input_tp']}:measured_LRA={_j['input_lra']}:"
      f"measured_thresh={_j['input_thresh']}:offset={_j['target_offset']}:linear=true")

# ---------------------------------------------------------------- render
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", vw, "-map", "0:v", "-map", "1:a", "-af", LN, "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                        "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{BODY:.3f}", OUT], stdin=subprocess.PIPE)
for fi in range(int(round(BODY * FPS))):
    tn = fi / FPS
    fr = frame_out(tn)
    fr[H - 150:] *= (1 - BAND)
    if LT_T[0] <= tn < LT_T[1]:
        a = ease((tn - LT_T[0]) / 0.35) * (1 - ease((tn - (LT_T[1] - 0.35)) / 0.35))
        put(fr, LT, 40 - 30 * (1 - a), 470, a)
    for s, e, L in CAPS:
        if s <= tn < e:
            put(fr, L, (W - L.shape[1]) / 2, H - 78, ease((tn - s) / 0.1) * (1 - ease((tn - (e - 0.1)) / 0.1))); break
    enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print("wrote", OUT, f"{BODY:.2f}s")
