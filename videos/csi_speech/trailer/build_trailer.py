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
    # Opening (existing): 2027 ... heart attacks.
    ("clip", f"{IN}/csi_trailer_captions_9x16.mp4", 0.16, 7.24, 0.70, 0.45),
    # 01 The Challenge: 35 -> the question -> something has to change
    ("clip", C("1_1"), 0.00, 3.20, 0.40, 0.00),
    ("clip", C("1_6"), 0.00, 7.40, 0.00, 0.00),
    ("clip", C("1_4"), 0.00, 1.40, 0.00, 0.00),
    ("clip", AUDIENCE, 0.00, 2.00, 0.00, 0.40),
    ("card", "challenge", 3.8),
    # 02 The Human Reality
    ("clip", C("1_2"), 0.00, 6.10, 0.40, 0.00),
    ("clip", f"{OUTD}/csi_section_careers_9x16.mp4", 0.00, 15.88, 0.00, 0.45),
    ("card", "better", 3.4),
    # 03 The Vision
    ("clip", C("1_5"), 0.00, 5.15, 0.40, 0.00),
    ("clip", f"{OUTD}/csi_section_imagine_9x16.mp4", 0.00, 8.80, 0.00, 0.45),
    ("card", "nations", 3.6),
    # 04 The Purpose
    ("clip", C("1_8_1"), 0.00, 7.40, 0.40, 0.45),
    ("card", "heartpass", 3.6),
    ("clip", AUDIENCE, 0.62, 2.62, 0.30, 0.30),
    # 05 The Legacy
    ("clip", C("1_9_1"), 0.00, 5.40, 0.30, 0.00),
    ("clip", C("2_1"), 0.00, 9.98, 0.00, 0.60),      # ... save a billion lives.   (cut before "Thank you")
    ("card", "generations", 3.6),
    ("card", "final", 7.0),
]
AUD_TAIL = {C("2_1"): 9.86, f"{IN}/csi_trailer_captions_9x16.mp4": 7.20}   # audio ends here (before the next word)

def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)

# ---------------------------------------------------------------- typography
WHITE = (255, 255, 255)
def L(text, fnt, track=0, col=WHITE, alpha=1.0):   # one line; fnt = (path, size, weight)
    return dict(text=text, f=fnt, track=track, col=col, alpha=alpha)
SPEC = lambda path, size, wght=None: (path, size, wght)
GLEAD = lambda t: L(t, SPEC(F_CINZEL, 66, 600), 6)                    # lead-in line
GBIG = lambda t, sz=118: L(t, SPEC(F_CINZEL, sz, 700), 8)             # emphasis line
CARDS = {   # (line, start delay, gap above)
    "challenge": [(GLEAD("A Man Challenging"), 0.20, 0),
                  (GBIG("DECADES OF", 104), 0.75, 34), (GBIG("CONVENTIONAL", 104), 1.05, 8), (GBIG("THINKING.", 104), 1.35, 8)],
    "better": [(GLEAD("There Had to Be"), 0.20, 0), (GBIG("A BETTER WAY."), 0.80, 34)],
    "nations": [(GLEAD("From Individual Hearts."), 0.20, 0),
                (GBIG("TO THE HEALTH"), 0.80, 34), (GBIG("OF NATIONS."), 1.10, 8)],
    "heartpass": [(GLEAD("Every Heart Matters."), 0.20, 0),
                  (GBIG("HEARTPASS."), 0.80, 34), (GBIG("FOR LIFE."), 1.10, 8)],
    "generations": [(GLEAD("For the Generations"), 0.20, 0), (GBIG("THAT FOLLOW."), 0.80, 34)],
    "final": [(GBIG("LET'S SAVE A", 112), 0.30, 0), (GBIG("BILLION LIVES.", 112), 0.85, 14),
              (L("AnginaX", SPEC(F_CINZEL, 70, 700), 6), 2.00, 130),
              (L("anginax.ai", SPEC(F_INTER, 38), 7, alpha=0.72), 2.45, 18)],
}
RNG = np.random.default_rng(7)

def line_img(ln):
    path, size, wght = ln["f"]; tr = ln["track"]; S = 2      # 2x supersample for crisp edges
    while True:                                          # shrink to fit inside the safe width
        f1 = font(path, size, wght)
        wds = sum(f1.getlength(c) for c in ln["text"]) + tr * (len(ln["text"]) - 1)
        if wds <= 940: break
        size -= 2
    fS = font(path, size * S, wght)
    bb = f1.getbbox("HÅ")
    im = Image.new("L", (int(wds * S) + 40 * S, (bb[3] - bb[1]) * S + 40 * S), 0); d = ImageDraw.Draw(im); x = 20 * S
    for c in ln["text"]:
        d.text((x, 20 * S - bb[1] * S), c, font=fS, fill=255); x += fS.getlength(c) + tr * S
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255 * ln["alpha"], bb[3] - bb[1], ln["f"][0] == F_INTER

def gold_fill(m, plain):                               # warm metallic gold: vertical sheen + fine grain
    h, w = m.shape
    if plain: return np.dstack([np.full((h, w), c, np.float32) for c in (0.78, 0.84, 0.90)])   # soft grey-white for the URL
    yy = np.linspace(0, 1, h)[:, None]
    top, mid, bot = np.array([0.55, 0.86, 1.0]), np.array([0.26, 0.62, 0.90]), np.array([0.14, 0.40, 0.66])   # BGR
    g = np.where(yy[..., None] < 0.45, top + (mid - top) * (yy[..., None] / 0.45), mid + (bot - mid) * ((yy[..., None] - 0.45) / 0.55))
    g = np.broadcast_to(g, (h, w, 3)).copy()
    grain = cv2.GaussianBlur(RNG.random((h, w)).astype(np.float32), (0, 0), 0.8)
    return np.clip(g * (0.86 + 0.28 * grain[..., None]), 0, 1).astype(np.float32)

def build_card(name):
    rows = []
    for ln, t, gap in CARDS[name]:
        m, h, plain = line_img(ln); rows.append((m, h, t, gap, plain))
    tot = sum(h + g for _, h, _, g, _ in rows); y = H / 2 - tot / 2 - 20
    out = []
    for m, h, t, gap, plain in rows:
        y += gap
        hh, ww = m.shape
        noise = cv2.GaussianBlur(RNG.random((hh, ww)).astype(np.float32), (0, 0), 1.6); noise = (noise - noise.min()) / (np.ptp(noise) + 1e-6)
        ys, xs = np.nonzero(m > 0.5); k = RNG.choice(len(xs), min(len(xs), 2600), replace=False)
        parts = dict(x=xs[k].astype(np.float32), y=ys[k].astype(np.float32),
                     dx=RNG.normal(70, 45, len(k)).astype(np.float32), dy=RNG.normal(-34, 26, len(k)).astype(np.float32),
                     b=RNG.uniform(0.5, 1.0, len(k)).astype(np.float32))
        out.append(dict(m=m, col=gold_fill(m, plain), x=int(W / 2 - ww / 2), y=int(y - 20), t=t, noise=noise, parts=parts,
                        dur=0.75 + ww / 940 * 0.55))
        y += h
    return out

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

def render_card(layers, u, D):
    img = np.zeros((H, W, 3), np.float32)
    fo = 1 - ease((u - (D - 0.55)) / 0.55)             # everything fades out together
    sc = 1.0 + 0.025 * u / D                           # slow push toward the viewer
    for L_ in layers:
        m = L_["m"]; hh, ww = m.shape; band = 0.35 * ww
        p = (u - L_["t"]) / L_["dur"]
        if p <= 0: continue
        front = -band + min(p, 1.0) * (ww + 2 * band)  # dust front sweeps left -> right
        q = np.clip((front - np.arange(ww, dtype=np.float32)) / band, 0, 1)[None, :]
        a = m * np.clip((q * 1.25 - L_["noise"]) / 0.22, 0, 1)
        layer = L_["col"] * a[..., None]
        P = L_["parts"]; qp = np.clip((front - P["x"]) / band, 0, 1); live = (qp > 0) & (qp < 0.97)
        if live.any():                                 # drifting gold specks that settle into the letters
            r = 1 - qp[live]
            px = np.round(P["x"][live] + P["dx"][live] * r).astype(int); py = np.round(P["y"][live] + P["dy"][live] * r).astype(int)
            ok = (px >= 0) & (px < ww) & (py >= 0) & (py < hh)
            sp = np.zeros((hh, ww), np.float32)
            np.add.at(sp, (py[ok], px[ok]), (P["b"][live] * np.sin(np.pi * np.clip(qp[live], 0, 1)) * 1.4)[ok])
            sp = cv2.GaussianBlur(sp, (0, 0), 0.7)
            layer = np.maximum(layer, sp[..., None] * np.array([0.45, 0.80, 1.0], np.float32))
        glow = cv2.GaussianBlur(layer, (0, 0), 6) * 0.35
        layer = (layer + glow) * fo
        x, y = L_["x"], L_["y"]
        img[y:y + hh, x:x + ww] = np.maximum(img[y:y + hh, x:x + ww], layer)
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
            _, f, a, b, fi, fo = ev; D = b - a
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
                    if fi: g *= ease(u / fi)
                    if fo: g *= 1 - max(0.0, min(1.0, (u - (D - fo)) / fo))
                    enc.stdin.write((fr.astype(np.float32) * g).astype(np.uint8).tobytes() if g < 0.999 else fr.tobytes())
            print(f"{t:7.2f}  clip {os.path.basename(f)} {a:.2f}-{b:.2f}", file=sys.stderr)
        else:
            _, name, D = ev; layers = build_card(name)
            audio.append(np.zeros((int(round(D * SR)), 2), np.float32))
            if preview:
                for u in [float(x) for x in preview.split(",")]:
                    if u < D: cv2.imwrite(f"../.tmp/card_{name}_{u:.1f}.png", render_card(layers, u, D))
            else:
                for i in range(int(round(D * FPS))): enc.stdin.write(render_card(layers, i / FPS, D).tobytes())
            print(f"{t:7.2f}  card {name} {D}", file=sys.stderr)
        t += ev[3] - ev[2] if ev[0] == "clip" else ev[2]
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
