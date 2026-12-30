"""Naman Gosalia full podcast ("final one"): the 11 clips joined into one continuous conversation, 1920x1080, 24 fps.

- order = the clip numbering (1_1_1, 1_1_2, 1_2_1, 1_2_2, 1_2_3_1, 1_2_3_2, 1_2_4, 1_3_1_1_1, 1_3_1_1_2, 1_3_3, 1_4)
- hard cuts, no fades on picture; 12 ms audio ramps only, so the joins don't click
- dead air at the head / tail of each clip trimmed to a natural breath, so the talk runs on without gaps
- the wide two-shot camera comes letterboxed (black bar along the bottom) in many clips: every such shot is cropped to
  the picture and scaled back to full frame, so the whole programme is full-frame 16:9. In the opening two-shot the
  podcast's name tags sat on that bar; they are redrawn as clean lower thirds (same names and titles)
- 720p clips upscaled (lanczos + light sharpening)
- each clip levelled to the same loudness first, then one studio voice chain and -14 LUFS over the whole programme
"""
import glob, json, os, subprocess, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
OUT = os.path.join(HERE, "output", "podcast_full_merged_16x9.mp4")
CLIPS = sorted(glob.glob(os.path.join(HERE, "raw", "*.mp4")))
W, H, FPS, SR = 1920, 1080, 24, 48000
HEAD_KEEP, TAIL_KEEP = 0.10, 0.22                            # breath kept before the first / after the last word
NAMES_CLIP, NAMES_UNTIL, NAMES_TOP = "01_1_1_1.mp4", 4.05, 893   # opening two-shot: crop above the burned-in name tags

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
    plan.append(dict(path=c, name=name, s=s, e=e, gain=gain, w=sw, h=sh))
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
_c = cv2.VideoCapture(os.path.join(HERE, "raw", "03_1_2_1.mp4")); _c.set(cv2.CAP_PROP_POS_MSEC, 3000); _ok, _f = _c.read(); _c.release()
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

# ---------------------------------------------------------------- audio
fc, ins = [], []
for i, p in enumerate(plan):
    ins += ["-i", p["path"]]
    d = p["e"] - p["s"]
    fc.append(f"[{i}:a]atrim=start={p['s']:.4f}:end={p['e']:.4f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
              f"volume={p['gain']:.2f}dB,afade=t=in:d=0.012,afade=t=out:st={d - 0.012:.4f}:d=0.012[a{i}]")
VOICE = ("highpass=f=75,afftdn=nr=10:nf=-42,equalizer=f=200:t=q:w=1:g=-1.5,equalizer=f=3000:t=q:w=1.2:g=2,"
         "highshelf=f=9500:g=1.5,deesser=i=0.25,acompressor=threshold=0.1:ratio=2.3:attack=8:release=160:makeup=1.3")
fc.append("".join(f"[a{i}]" for i in range(len(plan))) + f"concat=n={len(plan)}:v=0:a=1,{VOICE}[a]")
voice = os.path.join(TMP, "voice.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fc), "-map", "[a]", "-c:a", "pcm_s16le", voice], check=True)
lu = subprocess.run(["ffmpeg", "-hide_banner", "-i", voice, "-af", "loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
j = json.loads(lu[lu.rindex("{"):lu.rindex("}") + 1])
LN = (f"loudnorm=I=-14:TP=-1:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")

# ---------------------------------------------------------------- video: pass 2, frame by frame
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", voice, "-map", "0:v", "-map", "1:a", "-af", LN, "-ar", "48000", "-c:v", "libx264", "-preset", "slow",
                        "-crf", "18", "-maxrate", "4.6M", "-bufsize", "9M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
for p in plan:
    for k, fr in enumerate(read_all(p)):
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
            a = 1 - ease((t - (TAGS_T[1] - 0.3)) / 0.3)
            put(o, TAG_L, 60, 870, a); put(o, TAG_R, W - 60 - TAG_R.shape[1], 870, a)
        enc.stdin.write(np.clip(o, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print("wrote", OUT)
