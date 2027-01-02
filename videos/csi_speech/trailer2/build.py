#!/usr/bin/env python3
"""Inspirational trailer from Naman's finalized edit (trailer2/in.mp4).
Spoken content untouched: the edit is only split at its own silent joins to place black title screens.
Ivory (#F2EFE6) serif typography on pure black, gentle camera drift on the speaker footage."""
import os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
W, H, FPS, SR = 1080, 1920, 30, 48000
SRC = "in.mp4"
TMP = "../.tmp/t2"; os.makedirs(TMP, exist_ok=True)
F_CORM, F_CINZEL = "../fonts/Cormorant.ttf", "../fonts/Cinzel.ttf"
IVORY = np.array([0xE6, 0xEF, 0xF2], np.float32) / 255          # #F2EFE6 in BGR

def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

# ------------------------------------------------------------------ timeline
# ("card", name, dur) | ("black", dur) | ("video", a, b, fade_in, pause, fade_out, audio_until)
#   video: plays source a..b; then holds the last frame for pause+fade_out while fading to black;
#   audio_until lets the speech run on under the held/fading frame (else silence after b).
SEQ = [
    ("black", 0.6),
    ("card", "leading", 3.2), ("black", 0.25),
    ("card", "how", 3.6), ("black", 0.35),
    ("video", 0.00, 26.06, 1.0, 0.00, 0.80, None),     # ... cardiovascular disease without realizing it.
    ("black", 0.35),
    ("card", "heart", 3.2), ("black", 0.35),
    ("video", 26.06, 34.31, 0.9, 0.55, 0.90, None),    # Something has to change ... assess it episodically?  (dramatic pause)
    ("black", 0.35),
    ("card", "question", 4.4), ("black", 0.35),
    ("video", 34.31, 70.90, 0.9, 0.00, 2.05, 72.90),   # Imagine a nation ... save a billion lives. Thank you.
    ("black", 0.9),
    ("card", "history", 3.6), ("black", 0.5),
    ("card", "billion", 3.8), ("black", 0.6),
    ("card", "brand", 4.6),
    ("black", 0.9),
]

# ------------------------------------------------------------------ camera drift (source time -> zoom)
BUILD0, BUILD1 = 56.7, 68.8                            # "Ten years after this" ... "heart attacks."
def zoom_at(s):
    z = 1.03 + 0.03 * np.sin(2 * np.pi * (s - 4.5) / 19.0)        # slow breathe between 1.00 and 1.06
    z += 0.055 * smooth((s - BUILD0) / (BUILD1 - BUILD0))          # gradual push-in toward the 2027 line
    return z
ANCHOR = (0.5, 0.36)                                   # zoom about his face / upper chest

def camera(fr, s):
    h, w = fr.shape[:2]; sc = W / w * zoom_at(s)
    ax, ay = ANCHOR[0] * w, ANCHOR[1] * h
    M = np.float32([[sc, 0, W * ANCHOR[0] - sc * ax], [0, sc, H * ANCHOR[1] - sc * ay]])
    return cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)

# ------------------------------------------------------------------ typography
def font(path, size, wght=None):
    f = ImageFont.truetype(path, size)
    if wght: f.set_variation_by_axes([wght])
    return f
def SER(t, sz=96, w=600, tr=1): return dict(t=t, f=(F_CORM, sz, w), tr=tr)      # elegant serif
def CAP(t, sz=96, w=600, tr=10): return dict(t=t, f=(F_CINZEL, sz, w), tr=tr)   # carved capitals
CARDS = {   # lines: (line, reveal start, gap above)
    "leading": [(SER("A Man Leading", 104), 0.35, 0), (SER("the Change", 104), 0.85, 14)],
    "how": [(SER("In How the World", 92), 0.35, 0), (SER("Prevents Heart Attacks.", 92), 0.85, 14)],
    "heart": [(SER("Every Heart Matters.", 110), 0.40, 0)],
    "question": [(SER("One Question.", 112, 600), 0.35, 0),
                 (SER("Challenging Decades of", 74, 500), 1.25, 44), (SER("Conventional Thinking.", 74, 500), 1.55, 10)],
    "history": [(CAP("HISTORY IS OURS", 88, 600, 12), 0.40, 0), (CAP("TO CHANGE.", 88, 600, 12), 0.95, 18)],
    "billion": [(CAP("LET'S SAVE A", 96, 700, 12), 0.40, 0), (CAP("BILLION LIVES.", 96, 700, 12), 0.95, 20)],
    "brand": [(SER("AnginaX", 150, 600, 6), 0.50, 0)],
}
SLOW = {"brand": 1.8}                                  # slower, more elegant reveal for the brand

def line_mask(ln):
    path, size, wght = ln["f"]; tr = ln["tr"]; S = 2
    while True:
        f1 = font(path, size, wght)
        wd = sum(f1.getlength(c) for c in ln["t"]) + tr * (len(ln["t"]) - 1)
        if wd <= 940: break
        size -= 2
    fS = font(path, size * S, wght); bb = f1.getbbox("HÅgy" if ln["t"] != ln["t"].upper() else "HÅ")
    im = Image.new("L", (int(wd * S) + 40 * S, (bb[3] - bb[1]) * S + 40 * S), 0); d = ImageDraw.Draw(im); x = 20 * S
    for c in ln["t"]:
        d.text((x, 20 * S - bb[1] * S), c, font=fS, fill=255); x += fS.getlength(c) + tr * S
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255, bb[3] - bb[1]

def build_card(name):
    rows = [(line_mask(ln), t, g) for ln, t, g in CARDS[name]]
    tot = sum(h + g for (m, h), t, g in rows); y = H / 2 - tot / 2 - 20; out = []
    for (m, h), t, g in rows:
        y += g; out.append((m, int(W / 2 - m.shape[1] / 2), int(y - 20), t)); y += h
    return out

def render_card(name, layers, u, D):
    img = np.zeros((H, W), np.float32)
    rv = SLOW.get(name, 1.1)
    fo = 1 - smooth((u - (D - 0.9)) / 0.9)
    for m, x, y, t in layers:
        p = smooth((u - t) / rv)
        if p <= 0: continue
        mm = cv2.GaussianBlur(m, (0, 0), (1 - p) * 3.0) if p < 0.9 else m
        h, w = mm.shape; yy = y + int(round((1 - p) * 10))
        img[yy:yy + h, x:x + w] = np.maximum(img[yy:yy + h, x:x + w], mm * p * fo)
    sc = 1.0 + (0.035 if name == "brand" else 0.02) * u / D      # subtle text scaling
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, sc); img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC)
    return np.clip(img[..., None] * IVORY * 255, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ media
def frames(a, b):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", SRC, "-t", f"{b - a:.3f}", "-vf", f"fps={FPS}",
                         "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=10 ** 8)
    n, last, fw, fh = int(round((b - a) * FPS)), None, 720, 1280
    for i in range(n):
        buf = p.stdout.read(fw * fh * 3)
        if len(buf) == fw * fh * 3: last = np.frombuffer(buf, np.uint8).reshape(fh, fw, 3)
        yield last
    p.kill()

AUDIO = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                                     capture_output=True).stdout, np.float32).reshape(-1, 2)
def audio(a, b):
    x = AUDIO[int(a * SR):int(b * SR)].copy(); n = int(round((b - a) * SR))
    y = np.zeros((n, 2), np.float32); y[:len(x)] = x[:n]
    k = 240; y[:k] *= np.linspace(0, 1, k)[:, None]; y[-k:] *= np.linspace(1, 0, k)[:, None]
    return y

def main():
    pv = os.environ.get("PREVIEW")
    enc = None if pv else subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", f"{TMP}/v.mp4"], stdin=subprocess.PIPE)
    out_a, t = [], 0.0
    for ev in SEQ:
        if ev[0] == "black":
            D = ev[1]; out_a.append(np.zeros((int(round(D * SR)), 2), np.float32))
            if enc:
                z = np.zeros((H, W, 3), np.uint8).tobytes()
                for i in range(int(round(D * FPS))): enc.stdin.write(z)
        elif ev[0] == "card":
            _, name, D = ev; L = build_card(name); out_a.append(np.zeros((int(round(D * SR)), 2), np.float32))
            if pv:
                for u in [float(x) for x in pv.split(",")]:
                    if u < D: cv2.imwrite(f"{TMP}/card_{name}_{u:.1f}.png", render_card(name, L, u, D))
            else:
                for i in range(int(round(D * FPS))): enc.stdin.write(render_card(name, L, i / FPS, D).tobytes())
        else:
            _, a, b, fi, pause, fo, aud_until = ev; D = b - a; hold = pause + fo
            au = audio(a, aud_until if aud_until else b)
            tot = int(round((D + hold) * SR)); au2 = np.zeros((tot, 2), np.float32); au2[:min(tot, len(au))] = au[:tot]
            if aud_until:                                   # speech runs on under the fade; ease it out at the very end
                k = int(0.5 * SR); e = min(tot, int((aud_until - a) * SR)); au2[e - k:e] *= np.linspace(1, 0, k)[:, None]; au2[e:] = 0
            out_a.append(au2)
            if enc:
                last = None
                for i, fr in enumerate(frames(a, b)):
                    s = a + i / FPS; g = smooth((i / FPS) / fi) if fi else 1.0
                    o = camera(fr, s); last = (fr, s)
                    enc.stdin.write((o.astype(np.float32) * g).astype(np.uint8).tobytes() if g < 0.999 else o.tobytes())
                fr, s = last
                for i in range(int(round(hold * FPS))):       # hold the last frame (camera keeps drifting), then fade
                    u = i / FPS; g = 1 - smooth((u - pause) / fo); s2 = s + u
                    enc.stdin.write((camera(fr, s2).astype(np.float32) * g).astype(np.uint8).tobytes())
            D = D + hold
        t += D if ev[0] == "video" else ev[-1] if ev[0] == "black" else ev[2]
        print(f"{t:7.2f}  {ev[0]} {ev[1]}", file=sys.stderr)
    if pv: return
    enc.stdin.close(); enc.wait()
    np.concatenate(out_a).astype(np.float32).tofile(f"{TMP}/a.f32")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", f"{TMP}/a.f32",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", f"{TMP}/a1.wav"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{TMP}/a1.wav",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", f"{TMP}/a.wav"], check=True)
    print("total", round(t, 2))

if __name__ == "__main__":
    main()
