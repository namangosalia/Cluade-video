"""Naman Gosalia podcast, v2 (7 clips): Naman's edit "My movie 65_1" + 1_2_2, 1_3_2, 1_2_3_1, 1_2_3_2, 1_3_1_1_1, 1_4
joined into one conversation with SMOOTH transitions, 1920x1080, 24 fps.

- order = the order the clips were sent (it reads as one answer: risk factors -> "together" -> modern living ->
  physical inactivity -> "only old people" concept -> first interaction with a cardiologist)
- each join is a 0.5 s dissolve (picture; where a clip has no spare frames its edge frame is held under the dissolve)
  with the sound overlapped only over the breath between sentences: the outgoing
  clip's tail fades out while the next clip comes in, so no words are blurred or doubled
- the letterboxed wide two-shot is cropped to the picture and scaled to full frame; the podcast logo is put back where it
  sits on the other cameras; in the opening shot the burned-in name tags are redrawn as clean lower thirds
- 720p clips upscaled; every clip levelled to the same loudness, one studio voice chain, -14 LUFS
"""
import glob, json, os, subprocess, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
OUT = os.environ.get("OUT", os.path.join(HERE, "output", "podcast_v2_16x9.mp4"))
CLIPS = sorted(glob.glob(os.path.join(HERE, "raw", "*.mp4")))
W, H, FPS, SR = 1920, 1080, 24, 48000
HEAD_KEEP, TAIL_KEEP = 0.25, 0.40                            # breath kept before the first / after the last word
NAMES_CLIP, NAMES_UNTIL, NAMES_TOP = "a_my_movie_65_1.mp4", 4.0, 608   # opening two-shot: crop above the burned-in name tags

# ---------------------------------------------------------------- per clip: trim, loudness
plan = []
for c in CLIPS:
    name = os.path.basename(c)
    wav = os.path.join(TMP, "c.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", c, "-ac", "1", "-ar", "16000", wav], check=True)
    w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    rms = np.array([20 * np.log10(np.sqrt(np.mean(x[i:i + 320] ** 2)) + 1e-9) for i in range(0, len(x) - 320, 320)])
    on = np.where(rms > float(np.percentile(rms, 90)) - 24)[0]
    dur = len(x) / 16000
    s = max(0.0, on[0] * 0.02 - HEAD_KEEP); e = min(dur, (on[-1] + 1) * 0.02 + TAIL_KEEP)
    s, e = round(s * FPS) / FPS, round(e * FPS) / FPS         # frame-exact so picture and sound stay locked
    lu = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{s:.3f}", "-to", f"{e:.3f}", "-i", c, "-af", "loudnorm=print_format=json",
                         "-f", "null", "-"], capture_output=True, text=True).stderr
    gain = -23.0 - float(json.loads(lu[lu.rindex("{"):lu.rindex("}") + 1])["input_i"])
    cap = cv2.VideoCapture(c); sw, sh = int(cap.get(3)), int(cap.get(4)); cap.release()
    plan.append(dict(path=c, name=name, s=s, e=e, gain=gain, w=sw, h=sh, lead=on[0] * 0.02 - s, tail=e - (on[-1] + 1) * 0.02))
    print(f"{name}: {s:.2f}-{e:.2f} of {dur:.2f}s, gain {gain:+.1f} dB, {sw}x{sh}")

# ---------------------------------------------------------------- letterbox detection per shot
def bar_rows(fr):                                           # black rows at the bottom (a row counts if >90% near-black)
    dark = (fr.max(2) < 35).mean(1)[::-1]
    n = 0
    for v in dark:
        if v > 0.9: n += 1
        else: break
    return n
def read_all(p):
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{p['s']:.3f}", "-i", p["path"], "-t", f"{p['e'] - p['s']:.3f}",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = p["w"] * p["h"] * 3
    while True:
        b = dec.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(p["h"], p["w"], 3)
    dec.wait()
for p in plan:                                              # pass 1: shot cuts + bar height of every frame
    bars, hists = [], []
    for fr in read_all(p):
        bars.append(bar_rows(fr))
        sm = cv2.resize(fr[: int(p["h"] * 0.8)], (160, 72))
        h_ = cv2.calcHist([cv2.cvtColor(sm, cv2.COLOR_RGB2HSV)], [0, 1], None, [32, 32], [0, 180, 0, 256]); hists.append(cv2.normalize(h_, h_).flatten())
    cuts = [0] + [k for k in range(1, len(hists)) if cv2.compareHist(hists[k - 1], hists[k], cv2.HISTCMP_BHATTACHARYYA) > 0.3] + [len(hists)]
    crop = np.zeros(len(bars), np.int32)
    for a, b in zip(cuts, cuts[1:]):
        m = int(np.median(bars[a:b]))
        crop[a:b] = m + 4 if m >= 20 else 0                  # rows to remove at the bottom
    if p["name"] == NAMES_CLIP:
        k_ = int(NAMES_UNTIL * FPS); crop[:k_] = np.where(crop[:k_] > 0, p["h"] - NAMES_TOP, crop[:k_])
    p["crop"] = crop; p["n"] = len(bars)
    print(p["name"], "letterboxed frames:", int((crop > 0).sum()), "of", len(bars))

# ---------------------------------------------------------------- name tags for the opening two-shot
INTER = "/usr/share/fonts/opentype/inter/"
def tag(name, title):
    f1, f2 = ImageFont.truetype(INTER + "Inter-Bold.otf", 40), ImageFont.truetype(INTER + "Inter-Medium.otf", 27)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    wn = sum(d0.textlength(ch, font=f1) + 3 for ch in name); tw = int(max(wn, d0.textlength(title, font=f2))) + 64
    img = Image.new("RGBA", (tw, 116), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, tw, 115), fill=(10, 14, 24, 220)); d.rectangle((0, 0, 7, 115), fill=(88, 170, 255, 255))
    x = 32
    for ch in name:
        d.text((x, 16), ch, font=f1, fill=(255, 255, 255, 255)); x += d0.textlength(ch, font=f1) + 3
    d.text((32, 70), title, font=f2, fill=(170, 200, 235, 255))
    return np.asarray(img).astype(np.float32) / 255
TAG_L, TAG_R = tag("NAMAN GOSALIA", "Founder, AnginaX"), tag("PAYAL MITTAL", "Communication Head, TWCN")
TAGS_T = (0.0, 4.0)
def put(fr, L, x, y, a):
    x, y = int(x), int(y); hh, ww = L.shape[:2]; al = L[..., 3:4] * a
    fr[y:y + hh, x:x + ww] = fr[y:y + hh, x:x + ww] * (1 - al) + L[..., :3] * 255 * al
def ease(v):
    v = min(max(v, 0.0), 1.0); return v * v * (3 - 2 * v)

# ---------------------------------------------------------------- the podcast logo (top right): re-laid on cropped shots
_c = cv2.VideoCapture(os.path.join(HERE, "raw", "f_1_3_1_1_1.mp4")); _c.set(cv2.CAP_PROP_POS_MSEC, 2000); _ok, _f = _c.read(); _c.release()
LX, LY = 1770, 0
_lum = cv2.cvtColor(_f[LY:LY + 132, LX:LX + 130], cv2.COLOR_BGR2GRAY).astype(np.float32)
LOGO_A = np.clip((np.percentile(_lum, 90) - _lum) / (np.percentile(_lum, 90) - 25), 0, 1)[..., None]
LOGO_A[LOGO_A < 0.08] = 0
_inmask = {}
def erase_logo(fr):                                         # paint the original logo out before cropping (it would peek in at the edge)
    h_, w_ = fr.shape[:2]
    if (h_, w_) not in _inmask:
        k = w_ / 1920; m = np.zeros((h_, w_), np.uint8)
        a = cv2.resize(LOGO_A[..., 0], (int(LOGO_A.shape[1] * k), int(LOGO_A.shape[0] * k)))
        m[int(LY * k):int(LY * k) + a.shape[0], int(LX * k):int(LX * k) + a.shape[1]] = (a > 0.05) * 255
        _inmask[(h_, w_)] = cv2.dilate(m, np.ones((5, 5), np.uint8), iterations=2)
    return cv2.inpaint(np.ascontiguousarray(fr), _inmask[(h_, w_)], 5, cv2.INPAINT_TELEA)
def relay_logo(o):
    roi = o[LY:LY + LOGO_A.shape[0], LX:LX + LOGO_A.shape[1]]
    roi[:] = roi * (1 - LOGO_A) + 12 * LOGO_A

# ---------------------------------------------------------------- transitions: overlap only over the breath
XF_MAX = 0.5
for i in range(len(plan) - 1):                              # overlap = outgoing tail breath + incoming lead, capped
    xf = min(XF_MAX, plan[i]["tail"] + plan[i + 1]["lead"] - 0.04)
    plan[i]["xf_out"] = max(4, int(round(max(0.17, xf) * FPS)))      # frames
starts, t = [], 0
for i, p in enumerate(plan):
    p["nf"] = int(round((p["e"] - p["s"]) * FPS)); starts.append(t)
    t += p["nf"] - (p.get("xf_out", 0))
NF = t
for i, p in enumerate(plan):
    p["t0"] = starts[i]
print("dissolves (s):", [round(p.get("xf_out", 0) / FPS, 2) for p in plan[:-1]], " total", round(NF / FPS, 2), "s")

# ---------------------------------------------------------------- audio: placed on the same timeline, tails fade under the next clip
def load(p):
    wv = os.path.join(TMP, "x.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{p['s']:.4f}", "-i", p["path"], "-t", f"{p['nf'] / FPS:.4f}",
                    "-ac", "2", "-ar", str(SR), wv], check=True)
    w_ = wave.open(wv); x = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32).reshape(-1, 2) / 32768
    return x * 10 ** (p["gain"] / 20)
mix = np.zeros((int(NF / FPS * SR) + SR, 2), np.float32)
for i, p in enumerate(plan):
    x = load(p); n = len(x)
    fi = int(0.06 * SR) if i else int(0.012 * SR)          # the incoming voice comes straight in
    x[:fi] *= np.linspace(0, 1, fi)[:, None]
    if i < len(plan) - 1:
        fo = min(n, int(plan[i]["xf_out"] / FPS * SR))      # the outgoing breath fades out under the next clip
        x[n - fo:] *= (np.cos(np.linspace(0, np.pi / 2, fo)) ** 2)[:, None]
    else:
        fo = int(0.012 * SR); x[n - fo:] *= np.linspace(1, 0, fo)[:, None]
    i0 = int(round(p["t0"] / FPS * SR)); mix[i0:i0 + n] += x[:len(mix) - i0]
mix = mix[:int(NF / FPS * SR)]
raw_mix = os.path.join(TMP, "mix.wav")
with wave.open(raw_mix, "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
VOICE = ("highpass=f=75,afftdn=nr=10:nf=-42,equalizer=f=200:t=q:w=1:g=-1.5,equalizer=f=3000:t=q:w=1.2:g=2,"
         "highshelf=f=9500:g=1.5,deesser=i=0.25,acompressor=threshold=0.1:ratio=2.3:attack=8:release=160:makeup=1.3")
voice = os.path.join(TMP, "voice.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw_mix, "-af", VOICE, "-c:a", "pcm_s16le", voice], check=True)
lu = subprocess.run(["ffmpeg", "-hide_banner", "-i", voice, "-af", "loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
j = json.loads(lu[lu.rindex("{"):lu.rindex("}") + 1])
LN = (f"loudnorm=I=-14:TP=-1:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")

# ---------------------------------------------------------------- video: pass 2, frame by frame
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", voice, "-map", "0:v", "-map", "1:a", "-af", LN, "-ar", "48000", "-c:v", "libx264", "-preset", "slow",
                        *(["-crf", "10"] if os.environ.get("HQ") else ["-crf", "18", "-maxrate", "4.2M", "-bufsize", "9M"]), "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
def process(p, k, fr):
    cr = int(p["crop"][min(k, p["n"] - 1)])
    if cr:
        fr = erase_logo(fr)
        ph = p["h"] - cr; pw = int(round(ph * 16 / 9))
        fr = fr[:ph, (p["w"] - pw) // 2:(p["w"] - pw) // 2 + pw]
    if fr.shape[:2] != (H, W):
        o = cv2.resize(fr, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        o = o * 1.25 - cv2.GaussianBlur(o, (0, 0), 1.6) * 0.25          # offset the upscale softness
    else:
        o = fr.astype(np.float32)
    if cr: relay_logo(o)                                       # the crop trimmed the logo off: put it back
    t = k / FPS
    if p["name"] == NAMES_CLIP and t < TAGS_T[1]:
        a = ease(t / 0.35) * (1 - ease((t - (TAGS_T[1] - 0.3)) / 0.3))
        put(o, TAG_L, 60, 870, a); put(o, TAG_R, W - 60 - TAG_R.shape[1], 870, a)
    return o
L_DIS = 12                                                  # every picture dissolve lasts 0.5 s (12 frames)
def first_frame(p):
    for fr in read_all(p): return process(p, 0, fr)
for i in range(len(plan) - 1):                              # dissolve window around each join: [pre | overlap | post]
    xf = plan[i]["xf_out"]; extra = max(0, L_DIS - xf)
    plan[i]["pre"] = extra // 2; plan[i + 1]["post"] = extra - extra // 2
    plan[i]["L"] = xf + extra
written, held, last_out = 0, [], None
for i, p in enumerate(plan):
    xf_in = plan[i - 1]["xf_out"] if i else 0
    xf_out, pre, post = p.get("xf_out", 0), p.get("pre", 0), p.get("post", 0)
    nxt_first = first_frame(plan[i + 1]) if i < len(plan) - 1 else None
    Lin = plan[i - 1]["L"] if i else 0; pre_in = plan[i - 1]["pre"] if i else 0
    Lout = p.get("L", 0)
    held_next = []; k = 0; o = None
    def blend(a_, b_, j, L):                               # j-th frame of an L-frame dissolve from a_ to b_
        u = ease((j + 1) / (L + 1)); return a_ * (1 - u) + b_ * u
    for fr in read_all(p):
        if k >= p["nf"]: break
        o = process(p, k, fr); out = o
        if i and k < xf_in and held:                       # overlap with the outgoing clip
            out = blend(held[k], o, pre_in + k, Lin)
        elif i and k < xf_in + post and last_out is not None:   # after the overlap: the outgoing last frame, fading away
            out = blend(last_out, o, pre_in + k, Lin)
        if xf_out and k >= p["nf"] - xf_out:
            held_next.append(o); k += 1; continue
        if xf_out and k >= p["nf"] - xf_out - pre:         # before the overlap: the incoming first frame, fading in
            out = blend(out, nxt_first, k - (p["nf"] - xf_out - pre), Lout)
        enc.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes()); written += 1; k += 1
    while k < p["nf"]:                                      # decoder came up short: repeat the last frame
        if xf_out and k >= p["nf"] - xf_out: held_next.append(o)
        else: enc.stdin.write(np.clip(o, 0, 255).astype(np.uint8).tobytes()); written += 1
        k += 1
    held = held_next; last_out = held_next[-1] if held_next else o
print("frames written", written, "planned", NF)
enc.stdin.close(); enc.wait()
print("wrote", OUT)
