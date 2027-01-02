#!/usr/bin/env python3
"""CSI inspirational trailer: Naman's original clips (untouched picture & voice) + black title cards.
Cards sit right after the named dialogue. No music, no added footage."""
import os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
W, H, FPS, SR = 1080, 1920, 50, 48000
IN, OUTD = "in", "../output"
F_CINZEL, F_CORM, F_INTER = "../fonts/Cinzel.ttf", "../fonts/Cormorant.ttf", "/usr/share/fonts/opentype/inter/Inter-Light.otf"

def font(path, size, wght=None):
    f = ImageFont.truetype(path, size)
    if wght: f.set_variation_by_axes([wght])
    return f

# ---------------------------------------------------------------- timeline
# clip: ("clip", file, a, b, fade_in, fade_out)   b beyond file end -> last frame held
# card: ("card", name, duration)
C = lambda f: f"{IN}/csi_speech_cinematic_9x16_{f}.mp4"
AUDIENCE = os.environ.get("AUDIENCE", f"{IN}/audience.mp4")                 # supplied audience video (2 s), when provided
# Speaker-only frames rendered by the film pipeline from the sharpest sources (.tmp/spk.mp4 = film time 26.0 s onward)
SPK, K = "../.tmp/spk.mp4", 26.0
F = lambda a, b, fi=0.0, fo=0.0: ("clip", SPK, round(a - K, 3), round(b - K, 3), fi, fo)
SEQ = [
    # 01 The Human Reality (no text, no cutaways)
    F(32.64, 38.52, fi=1.0),                           # These are not numbers. These are families ... our communities.
    F(26.24, 29.52),                                   # Many had not even reached to age 35.
    F(39.86, 55.74, fo=1.0),                           # At the age ... without realizing it.
    # 02 The Challenge
    ("clip", C("1_6"), 0.00, 7.40, 0.90, 0.00),        # the question (kept as it is)
    ("clip", AUDIENCE, 0.00, 2.00, 0.00, 1.00),        # audience absorbs the question, fades to black
    ("black", 0.40),
    ("card", "challenge", 3.6),
    ("black", 0.30),
    # 03 The Vision (no text)
    F(38.52, 39.86, fi=1.0),                           # Something has to change.
    ("freeze", 0.45),                                  # brief natural pause
    F(98.12, 106.84),                                  # Imagine a nation ... years after years.
    # 04 The Purpose
    F(119.42, 127.10, fo=1.3),                         # And our people require your help ... because it does.
    ("black", 0.40),
    ("card", "heartpass", 3.2),
    ("black", 0.30),
    # 05 The Legacy
    F(129.70, 144.69, fi=1.0, fo=1.5),                 # Ten years after this ... save a billion lives.
    ("black", 1.00),                                   # brief cinematic pause
    ("card", "final", 8.6),                            # ~4.5 s full hold, then fade to black
    ("black", 0.60),
]
AUD_TAIL = {C("1_6"): 7.30, f"{IN}/csi_trailer_captions_9x16.mp4": 7.20}   # audio ends here (before the next word)

def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)

# ---------------------------------------------------------------- typography
WHITE = (255, 255, 255)
def L(text, fnt, track=0, col=WHITE, alpha=1.0):   # one line; fnt = (path, size, weight)
    return dict(text=text, f=fnt, track=track, col=col, alpha=alpha)
SPEC = lambda path, size, wght=None: (path, size, wght)
YELLOW, CHAMP = (255, 221, 0), (216, 199, 174)       # bright yellow highlight; Muted Champagne #D8C7AE
F_BAR = "../fonts/BarlowSemiCondensed-ExtraBold.ttf"    # one typeface for every line (the promo trailer's caps)
WL = lambda t, sz=74: L(t, SPEC(F_BAR, sz), 4)                           # white lead-in line
YL = lambda t, sz=150: L(t, SPEC(F_BAR, sz), 3, col=YELLOW)              # big yellow highlight
CARDS = {   # (line, start delay, gap above)
    "challenge": [(WL("A MAN CHALLENGING"), 0.30, 0),
                  (YL("DECADES OF", 140), 0.85, 30), (YL("CONVENTIONAL", 140), 1.15, -6), (YL("THINKING.", 140), 1.45, -6)],
    "heartpass": [(L("EVERY HEART", SPEC(F_BAR, 150), 3, col=CHAMP), 0.40, 0),
                  (L("MATTERS.", SPEC(F_BAR, 150), 3, col=CHAMP), 0.80, -6)],
    "final": [(WL("LET'S SAVE A", 130), 0.40, 0),
              (YL("BILLION LIVES.", 170), 1.00, -4),
              (WL("AnginaX", 84), 2.25, 130),
              (L("anginax.ai", SPEC(F_BAR, 46), 6, alpha=0.70), 2.75, 18)],
}

def line_img(ln):
    path, size, wght = ln["f"]; tr = ln["track"]; S = 2      # 2x supersample for crisp edges
    while True:                                          # shrink to fit inside the safe width
        f1 = font(path, size, wght)
        wds = sum(f1.getlength(c) for c in ln["text"]) + tr * (len(ln["text"]) - 1)
        if wds <= 940: break
        size -= 2
    fS = font(path, size * S, wght)
    bb = f1.getbbox("HÅgy" if ln["text"] != ln["text"].upper() else "HÅ")
    im = Image.new("L", (int(wds * S) + 40 * S, (bb[3] - bb[1]) * S + 40 * S), 0); d = ImageDraw.Draw(im); x = 20 * S
    for c in ln["text"]:
        d.text((x, 20 * S - bb[1] * S), c, font=fS, fill=255); x += fS.getlength(c) + tr * S
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255 * ln["alpha"], bb[3] - bb[1], ln["col"]

def build_card(name):
    rows = []
    for ln, t, gap in CARDS[name]:
        m, h, col = line_img(ln); rows.append((m, h, t, gap, col))
    tot = sum(h + g for _, h, _, g, _ in rows); y = H / 2 - tot / 2 - 20
    out = []
    for m, h, t, gap, col in rows:
        y += gap; out.append((m, int(W / 2 - m.shape[1] / 2), int(y - 20), t, np.array(col[::-1], np.float32) / 255)); y += h
    return out

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def render_card(layers, u, D):
    img = np.zeros((H, W, 3), np.float32)
    fo = 1 - smooth((u - (D - 0.9)) / 0.9)             # everything fades out together, gently
    sc = 1.0 + 0.012 * u / D                           # barely perceptible drift toward the viewer
    for m, x, y, t, col in layers:
        p = smooth((u - t) / 1.0)
        if p <= 0: continue
        mm = m
        bl = (1 - p) * 4
        if bl > 0.3: mm = cv2.GaussianBlur(m, (0, 0), bl)
        a = p * fo
        h, w = mm.shape; yy = y + int((1 - p) * 12)
        img[yy:yy + h, x:x + w] = np.maximum(img[yy:yy + h, x:x + w], (mm * a)[..., None] * col)
    if sc != 1.0:
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, sc); img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC)
    return np.clip(img * 255, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- clips
def fit_h(f):                                          # portrait sources fill the frame; landscape ones sit full-width on black
    wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", f],
                        capture_output=True, text=True).stdout.split(",")
    return int(wh[1]) > int(wh[0])

def read_frames(f, a, b):
    d = dur(f)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", f, "-t", f"{min(b, d) - a:.3f}",
                          "-vf", f"fps={FPS}," + (f"scale={W}:{H}:flags=lanczos" if fit_h(f) else f"scale=-2:{H}:flags=lanczos,crop={W}:{H}"), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE, bufsize=10 ** 8)
    n, last = int(round((b - a) * FPS)), None
    for i in range(n):
        buf = p.stdout.read(W * H * 3)
        if len(buf) == W * H * 3: last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        yield last
    p.kill()

def read_audio(f, a, b):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", f, "-t", f"{b - a:.3f}", "-ac", "2", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).copy() if raw else np.zeros((0, 2), np.float32)
    n = int(round((b - a) * SR)); y = np.zeros((n, 2), np.float32); y[:min(n, len(x))] = x[:n]
    return y

def main():
    preview = os.environ.get("PREVIEW")
    enc = None if preview else subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-profile:v", "high", "-pix_fmt", "yuv420p",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "../.tmp/trailer_v.mp4"], stdin=subprocess.PIPE)
    audio, t = [], 0.0
    for ev in SEQ:
        if ev[0] == "clip":
            _, f, a, b, fi, fo = ev[:6]; D = b - a; ovs = ev[6] if len(ev) > 6 else []
            ovr = [(t0, list(read_frames(of, oa, oa + od)), od, xf) for t0, of, oa, od, xf in ovs] if not preview else []
            au = read_audio(f, a, b); n = len(au)
            tail = AUD_TAIL.get(f)
            env = np.ones(n, np.float32)
            if tail is not None:
                k = int((tail - a) * SR); env[k:] = 0; env[max(0, k - 2400):k] *= np.linspace(1, 0, min(k, 2400))
            if fi: k = int(min(fi, 0.12) * SR); env[:k] *= np.linspace(0, 1, k)
            else: env[:240] *= np.linspace(0, 1, 240)
            if fo: k = int(min(fo, 0.35) * SR); env[-k:] *= np.linspace(1, 0, k) ** 2
            env[-240:] *= np.linspace(1, 0, 240)
            audio.append(au * env[:, None])
            if not preview:
                for i, fr in enumerate(read_frames(f, a, b)):
                    u = i / FPS; g = 1.0
                    for t0, ofr, od, xf in ovr:            # cutaway: picture only, speaker audio keeps running
                        if t0 <= u < t0 + od:
                            j = min(int((u - t0) * FPS), len(ofr) - 1); k = min(1.0, (u - t0) / xf, (t0 + od - u) / xf)
                            fr = (fr.astype(np.float32) * (1 - k) + ofr[j].astype(np.float32) * k).astype(np.uint8)
                    if fi: g *= smooth(u / fi)
                    if fo: g *= 1 - smooth((u - (D - fo)) / fo)
                    fr = (fr.astype(np.float32) * g).astype(np.uint8) if g < 0.999 else fr
                    enc.stdin.write(fr.tobytes()); last_fr = fr
            print(f"{t:7.2f}  clip {os.path.basename(f)} {a:.2f}-{b:.2f}", file=sys.stderr)
        elif ev[0] == "freeze":
            D = ev[1]; audio.append(np.zeros((int(round(D * SR)), 2), np.float32))
            if not preview:
                for i in range(int(round(D * FPS))): enc.stdin.write(last_fr.tobytes())
        elif ev[0] == "black":
            D = ev[1]; audio.append(np.zeros((int(round(D * SR)), 2), np.float32))
            if not preview:
                z = np.zeros((H, W, 3), np.uint8).tobytes()
                for i in range(int(round(D * FPS))): enc.stdin.write(z)
        else:
            _, name, D = ev; layers = build_card(name)
            audio.append(np.zeros((int(round(D * SR)), 2), np.float32))
            if preview:
                for u in [float(x) for x in preview.split(",")]:
                    if u < D: cv2.imwrite(f"../.tmp/card_{name}_{u:.1f}.png", render_card(layers, u, D))
            else:
                for i in range(int(round(D * FPS))): enc.stdin.write(render_card(layers, i / FPS, D).tobytes())
            print(f"{t:7.2f}  card {name} {D}", file=sys.stderr)
        t += ev[3] - ev[2] if ev[0] == "clip" else (ev[1] if ev[0] in ("black", "freeze") else ev[2])
    if preview: return
    enc.stdin.close(); enc.wait()
    np.concatenate(audio).astype(np.float32).tofile("../.tmp/trailer_a.f32")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "../.tmp/trailer_a.f32",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "../.tmp/trailer_a0.wav"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "../.tmp/trailer_a0.wav",         # second pass: land on -14 LUFS
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "../.tmp/trailer_a.wav"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "../.tmp/trailer_v.mp4", "-i", "../.tmp/trailer_a.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest",
                    f"{OUTD}/csi_trailer_cinematic_9x16.mp4"], check=True)
    print("total", round(t, 2))

if __name__ == "__main__":
    main()
