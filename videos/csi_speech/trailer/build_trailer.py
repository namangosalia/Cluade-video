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
SEQ = [
    # Opening (existing promotional trailer): 2027 ... heart attacks.
    ("clip", f"{IN}/csi_trailer_captions_9x16.mp4", 0.16, 7.24, 0.70, 0.45),
    # 01 The Human Reality
    ("clip", C("1_2"), 0.00, 6.10, 0.40, 0.00),
    ("clip", C("1_1"), 0.00, 3.90, 0.00, 0.90),        # "... age 35."  then a breath, slow fade to black
    ("black", 0.30),
    ("card", "better", 3.6),
    # 02 The Human Impact  (audience cutaway on "...contributing towards the economic growth of our nation", speaker audio continues)
    ("clip", f"{OUTD}/csi_section_careers_9x16.mp4", 0.00, 15.88, 0.50, 0.00, [(6.50, AUDIENCE, 0.00, 2.62, 0.35)]),
    # 03 The Scientific Challenge
    ("clip", C("1_6"), 0.00, 7.90, 0.00, 0.90),        # the question settles, fade to black
    ("black", 0.30),
    ("card", "challenge", 3.9),
    ("clip", C("1_4"), 0.00, 1.40, 0.45, 0.00),        # Something has to change.
    # 04 The Vision
    ("clip", f"{OUTD}/csi_section_imagine_9x16.mp4", 0.00, 8.80, 0.00, 1.00),
    ("black", 0.30),
    ("card", "nations", 3.8),
    # 05 The Purpose
    ("clip", C("1_8_1"), 0.00, 7.78, 0.50, 0.90),
    ("black", 0.30),
    ("card", "heartpass", 3.9),
    # 06 The Legacy
    ("clip", C("1_9_1"), 0.00, 5.40, 0.50, 0.00),
    ("clip", C("2_1"), 0.00, 10.00, 0.00, 1.00),      # ... save a billion lives.   (cut before "Thank you")
    ("black", 0.40),
    ("card", "generations", 3.8),
    ("black", 0.90),                                   # brief cinematic pause
    ("card", "final", 8.6),                            # ~4.5 s full hold, then fade to black
    ("black", 0.60),
]
AUD_TAIL = {C("2_1"): 9.86, C("1_1"): 3.30, C("1_6"): 7.30, C("1_8_1"): 7.20, f"{IN}/csi_trailer_captions_9x16.mp4": 7.20}   # audio ends here (before the next word)

def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)

# ---------------------------------------------------------------- typography
WHITE = (255, 255, 255)
def L(text, fnt, track=0, col=WHITE, alpha=1.0):   # one line; fnt = (path, size, weight)
    return dict(text=text, f=fnt, track=track, col=col, alpha=alpha)
SPEC = lambda path, size, wght=None: (path, size, wght)
YELLOW = (255, 221, 0)                                 # same bright yellow as the HEART / ATTACKS highlight
F_BAR, F_INB = "../fonts/BarlowSemiCondensed-ExtraBold.ttf", "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
WL = lambda t: L(t, SPEC(F_INB, 66), 0)                                  # white lead-in line (caption style)
YL = lambda t, sz=150: L(t, SPEC(F_BAR, sz), 3, col=YELLOW)              # big yellow caps highlight
CARDS = {   # (line, start delay, gap above)
    "challenge": [(WL("A Man Challenging"), 0.25, 0),
                  (YL("DECADES OF", 140), 0.75, 26), (YL("CONVENTIONAL", 140), 1.05, -6), (YL("THINKING.", 140), 1.35, -6)],
    "better": [(WL("There Had to Be"), 0.25, 0), (YL("A BETTER WAY."), 0.80, 26)],
    "nations": [(WL("From Individual Hearts."), 0.25, 0),
                (YL("TO THE HEALTH"), 0.80, 26), (YL("OF NATIONS."), 1.15, -6)],
    "heartpass": [(YL("EVERY HEART"), 0.25, 0), (YL("MATTERS."), 0.55, -6),
                  (L("HeartPass. For Life.", SPEC(F_INB, 60), 1), 1.35, 40)],
    "generations": [(WL("For the Generations"), 0.25, 0), (YL("THAT FOLLOW."), 0.80, 26)],
    "final": [(L("LET'S SAVE A", SPEC(F_BAR, 130), 3), 0.35, 0),
              (YL("BILLION LIVES.", 170), 0.95, -4),
              (L("AnginaX", SPEC(F_INB, 64), 2), 2.20, 130),
              (L("anginax.ai", SPEC(F_INTER, 38), 7, alpha=0.72), 2.70, 18)],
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

def render_card(layers, u, D):
    img = np.zeros((H, W, 3), np.float32)
    fo = 1 - ease((u - (D - 0.7)) / 0.7)               # everything fades out together
    sc = 1.0 + 0.012 * u / D                           # barely perceptible drift toward the viewer
    for m, x, y, t, col in layers:
        p = ease((u - t) / 0.85)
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
                          "-vf", f"fps={FPS}," + (f"scale={W}:{H}:flags=lanczos" if fit_h(f) else f"scale={W}:-2:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black"), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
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
            env[-240:] *= np.linspace(1, 0, 240)
            audio.append(au * env[:, None])
            if not preview:
                for i, fr in enumerate(read_frames(f, a, b)):
                    u = i / FPS; g = 1.0
                    for t0, ofr, od, xf in ovr:            # cutaway: picture only, speaker audio keeps running
                        if t0 <= u < t0 + od:
                            j = min(int((u - t0) * FPS), len(ofr) - 1); k = min(1.0, (u - t0) / xf, (t0 + od - u) / xf)
                            fr = (fr.astype(np.float32) * (1 - k) + ofr[j].astype(np.float32) * k).astype(np.uint8)
                    if fi: g *= ease(u / fi)
                    if fo: g *= 1 - max(0.0, min(1.0, (u - (D - fo)) / fo))
                    enc.stdin.write((fr.astype(np.float32) * g).astype(np.uint8).tobytes() if g < 0.999 else fr.tobytes())
            print(f"{t:7.2f}  clip {os.path.basename(f)} {a:.2f}-{b:.2f}", file=sys.stderr)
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
        t += ev[3] - ev[2] if ev[0] == "clip" else (ev[1] if ev[0] == "black" else ev[2])
    if preview: return
    enc.stdin.close(); enc.wait()
    np.concatenate(audio).astype(np.float32).tofile("../.tmp/trailer_a.f32")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "../.tmp/trailer_a.f32",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "../.tmp/trailer_a.wav"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "../.tmp/trailer_v.mp4", "-i", "../.tmp/trailer_a.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest",
                    f"{OUTD}/csi_trailer_cinematic_9x16.mp4"], check=True)
    print("total", round(t, 2))

if __name__ == "__main__":
    main()
