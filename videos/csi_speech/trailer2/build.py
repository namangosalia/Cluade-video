#!/usr/bin/env python3
"""Inspirational trailer from Naman's finalized edit (trailer2/in.mp4).
Spoken content untouched: the edit is only split at its own silent joins to place black title screens.
Ivory (#F2EFE6) serif typography on pure black, gentle camera drift on the speaker footage."""
import os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
W, H, FPS, SR = 1080, 1920, 30, 48000
SRC = "in2.mp4"                                         # finalized edit v2 (no "Imagine a nation", no fades)
TMP = "../.tmp/t2"; os.makedirs(TMP, exist_ok=True)
F_CORM, F_CINZEL = "../fonts/Cormorant.ttf", "../fonts/Cinzel.ttf"
F_SANS = "../fonts/Unbounded.ttf"                       # wide, heavy display sans (stand-in for Druk Wide / Monument Extended)
IVORY = np.array([0xFA, 0xF7, 0xF5], np.float32) / 255          # Ice white #F5F7FA (BGR)

def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

# ------------------------------------------------------------------ timeline
# ("card", name, dur) | ("black", dur) | ("video", a, b, fade_in, pause, fade_out, audio_until)
#   video: plays source a..b; then holds the last frame for pause+fade_out while fading to black;
#   audio_until lets the speech run on under the held/fading frame (else silence after b).
AGE = "age.mp4"                                         # complete "one third ... below age 50 ... age 35" clip
SEQ = [   # every message: 2 s in total (words fade up, then slowly grow toward you, then fade back to the speaker)
    ("card", "leading", 2.0),
    ("card", "how", 2.0),
    # ("video", src, a, b, fade_in, pause, fade_out, audio_until, dissolve_from_previous)
    ("video", SRC, 0.00, 6.43, 0.45, 0.00, 0.00, None, False),     # But these are not numbers ... our communities.
    ("video", AGE, 0.00, 7.04, 0.00, 0.00, 0.00, None, True),      # One third ... below age 50. Many had not even reached to age 35.
    ("video", SRC, 9.43, 26.03, 0.00, 0.00, 0.45, None, True),     # At the age ... without realizing it.
    ("card", "heart", 2.0),
    ("video", SRC, 26.03, 34.27, 0.45, 0.25, 0.45, None, False),   # Something has to change ... assess it episodically?
    ("card", "question1", 2.0),
    ("card", "question2", 2.0),
    ("video", SRC, 34.27, 61.45, 0.45, 1.00, 1.20, 63.20, False),  # India has ... save a billion lives. (pause on his face, Thank you.)
    ("black", 0.30),
    ("card", "history", 2.0),
    ("card", "billion", 2.0),
    ("card", "brand", 2.6),
    ("black", 0.50),
]
DISSOLVE = [27.27, 39.57, 47.17]                # clip joins inside the edit -> soft dissolve instead of a hard cut
DISS_D = 0.40

# ------------------------------------------------------------------ camera: a distinct move on every shot
# (start, end, zoom0, zoom1, x0, x1)  x = horizontal offset of the framing centre, fraction of frame width
SHOTS = [(0.00, 6.43, 1.04, 1.16, 0.000, 0.020),      # push in, drifting right
         (9.43, 26.03, 1.05, 1.21, 0.025, -0.020),    # long slow push in, drifting left
         (26.03, 27.27, 1.12, 1.17, 0.000, 0.010),
         (27.27, 34.27, 1.21, 1.06, 0.000, 0.000),    # the question: pull back to reveal
         (34.27, 39.57, 1.05, 1.15, -0.022, 0.022),   # push in, drifting right
         (39.57, 47.17, 1.11, 1.17, 0.025, -0.025),   # lateral glide
         (47.17, 63.50, 1.04, 1.25, 0.000, 0.000)]    # climax: long building push toward his face
FACE_Y = 0.34                                          # his face/upper chest sits here in the source frame
SHOTS_BY = {AGE: [(0.00, 7.10, 1.15, 1.03, -0.015, 0.010)]}    # age clip: pull back
def cam_at(s, src=SRC):
    for s0, s1, z0, z1, x0, x1 in SHOTS_BY.get(src, SHOTS):
        if s0 <= s < s1 or (s1 == SHOTS[-1][1] and s >= s0):
            u = min(1.0, max(0.0, (s - s0) / (s1 - s0))); e = 0.45 * u + 0.55 * smooth(u)   # steady glide, soft ends
            return z0 + (z1 - z0) * e, x0 + (x1 - x0) * e
    return 1.05, 0.0
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((_xx - W / 2) / (W / 2)) ** 2 * 0.9 + ((_yy - H / 2) / (H / 2)) ** 2)
VIGNETTE = (1 - 0.30 * np.clip(_r / 1.25, 0, 1) ** 2.4)[..., None].astype(np.float32)   # subtle cinema vignette

def camera(fr, s, src=SRC):
    h, w = fr.shape[:2]; z, xo = cam_at(s, src); sc = W / w * z
    px, py = (0.5 + xo) * w, FACE_Y * h                 # source point that lands at the output anchor
    ox, oy = W * 0.5, H * FACE_Y
    px = min(max(px, ox / sc), w - (W - ox) / sc); py = min(max(py, oy / sc), h - (H - oy) / sc)   # never show an edge
    M = np.float32([[sc, 0, ox - sc * px], [0, sc, oy - sc * py]])
    o = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    return (o.astype(np.float32) * VIGNETTE).astype(np.uint8)

# ------------------------------------------------------------------ typography
def font(path, size, wght=None):
    f = ImageFont.truetype(path, size)
    if wght: f.set_variation_by_axes([wght])
    return f
def CZ(t, sz=150, w=900): return dict(t=t.upper(), f=(F_SANS, sz, w), tr=-0.01 * sz)   # ALL CAPS, heavy, tracking -1%
CARDS = {   # lines: (line, reveal start, gap above); every line of a screen is set at one common size
    "leading": [(CZ("A Man"), 0.0, 0), (CZ("Leading"), 0.0, 8), (CZ("the Change"), 0.0, 8)],
    "how": [(CZ("In How"), 0.0, 0), (CZ("the World"), 0.0, 8), (CZ("Prevents"), 0.0, 8), (CZ("Heart"), 0.0, 8), (CZ("Attacks."), 0.0, 8)],
    "heart": [(CZ("Every"), 0.0, 0), (CZ("Heart"), 0.0, 8), (CZ("Matters."), 0.0, 8)],
    "question1": [(CZ("One"), 0.0, 0), (CZ("Question."), 0.0, 8)],
    "question2": [(CZ("Challenging"), 0.0, 0), (CZ("Decades of"), 0.0, 8), (CZ("Conventional"), 0.0, 8), (CZ("Thinking."), 0.0, 8)],
    "history": [(CZ("History"), 0.0, 0), (CZ("Is Ours"), 0.0, 8), (CZ("to Change."), 0.0, 8)],
    "billion": [(CZ("Let's Save"), 0.0, 0), (CZ("a Billion"), 0.0, 8), (CZ("Lives."), 0.0, 8)],
    "brand": [(CZ("AnginaX", 170), 0.0, 0)],
}
SLOW = {"brand": 0.8}
FADE_IN, FADE_OUT = 0.50, 0.40

# key-word captions: (source, start, end, text) in source time
CAPS = [(AGE, 2.24, 3.75, "< Age\n^50"), (AGE, 5.78, 7.00, "Age\n^35"),
        (SRC, 2.32, 3.38, "*Families"), (SRC, 3.42, 3.96, "Brothers"), (SRC, 3.98, 4.62, "Sisters"),
        (SRC, 4.66, 5.02, "Friends"), (SRC, 5.04, 5.40, "Colleagues"), (SRC, 5.42, 6.35, "Communities"),
        (SRC, 12.04, 13.00, "Careers"), (SRC, 15.04, 16.25, "*Families"), (SRC, 17.92, 20.10, "Economic\nGrowth"),
        (SRC, 23.68, 25.95, "Without\nRealizing It"), (SRC, 33.00, 34.25, "Episodically?"),
        (SRC, 34.58, 37.40, "*India"), (SRC, 39.60, 41.10, "*Our People"), (SRC, 41.94, 42.90, "Work\nTogether"), (SRC, 44.16, 45.45, "Our Future"),
        (SRC, 52.38, 54.10, "**2027"), (SRC, 60.52, 62.10, "A Billion\nLives")]
CAP_Y = 0.66                                             # at his tie, below the face
_capc = {}
def cap_img(text):
    if text not in _capc:
        def row(t_):   # "*" bold, "^" big bold number, "**" biggest bold; plain = SemiBold
            if t_.startswith("**"): return line_mask(CZ(t_[2:], 230))[0]
            if t_.startswith("^"): return line_mask(CZ(t_[1:], 160))[0]
            if t_.startswith("*"): return line_mask(CZ(t_[1:], 92))[0]
            return line_mask(CZ(t_, 78))[0]
        rows = [row(t_) for t_ in text.split("\n")]
        w_ = max(r.shape[1] for r in rows); m = np.zeros((sum(r.shape[0] for r in rows) + 12 * (len(rows) - 1), w_), np.float32); y_ = 0
        for r in rows:
            x_ = (w_ - r.shape[1]) // 2; m[y_:y_ + r.shape[0], x_:x_ + r.shape[1]] = np.maximum(m[y_:y_ + r.shape[0], x_:x_ + r.shape[1]], r); y_ += r.shape[0] + 12
        sh = np.zeros_like(m)                              # no glow, shadow or outline
        _capc[text] = (m, sh)
    return _capc[text]
def draw_caption(o, src, s):
    for c_src, t0, t1, text in CAPS:
        if c_src == src and t0 - 0.02 <= s < t1 + 0.22:
            a = smooth((s - t0 + 0.02) / 0.22) * (1 - smooth((s - t1) / 0.22))
            m, sh = cap_img(text); h, w = m.shape
            sc = (1 + 0.05 * smooth((s - t0) / max(0.4, t1 - t0 + 0.2))) / 1.05   # subtle 100% -> 105%
            if sc < 0.999:
                m = cv2.resize(m, (int(w * sc), int(h * sc)), interpolation=cv2.INTER_AREA); sh = cv2.resize(sh, m.shape[::-1], interpolation=cv2.INTER_AREA); h, w = m.shape
            x, y = int(W / 2 - w / 2), int(H * CAP_Y - h / 2)
            reg = o[y:y + h, x:x + w].astype(np.float32)
            pass
            reg = reg * (1 - m[..., None] * a) + (m[..., None] * a) * IVORY * 255
            o[y:y + h, x:x + w] = np.clip(reg, 0, 255).astype(np.uint8)
    return o

def line_mask(ln):
    path, size, wght = ln["f"]; tr = ln["tr"]; S = 2
    while True:
        f1 = font(path, size, wght)
        wd = sum(f1.getlength(c) for c in ln["t"]) + tr * (len(ln["t"]) - 1)
        if wd <= 940: break
        size -= 2
    fS = font(path, size * S, wght); bb = f1.getbbox("HÅgy" if ln["t"] != ln["t"].upper() else "H")
    im = Image.new("L", (int(wd * S) + 40 * S, (bb[3] - bb[1]) * S + 40 * S), 0); d = ImageDraw.Draw(im); x = 20 * S
    for c in ln["t"]:
        d.text((x, 20 * S - bb[1] * S), c, font=fS, fill=255); x += fS.getlength(c) + tr * S
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255, bb[3] - bb[1]

def fit_size(ln, limit=930):
    path, size, wght = ln["f"]; f1 = font(path, 100, wght)
    wd = sum(f1.getlength(c) for c in ln["t"]) + ln["tr"] / size * 100 * (len(ln["t"]) - 1)
    return min(size, int(100 * limit / wd))
def build_card(name):
    sz = min(fit_size(ln) for ln, t, g in CARDS[name])      # one common size per screen: big, wide and even
    lines = [(dict(ln, f=(ln["f"][0], sz, ln["f"][2]), tr=-0.01 * sz), t, g) for ln, t, g in CARDS[name]]
    rows = [(line_mask(ln), t, int(0.24 * sz) if g else 0) for ln, t, g in lines]   # open leading for heavy caps
    tot = sum(h + g for (m, h), t, g in rows); y = H / 2 - tot / 2 - 20; out = []
    for (m, h), t, g in rows:
        y += g; out.append((m, int(W / 2 - m.shape[1] / 2), int(y - 20), t)); y += h
    return out

def render_card(name, layers, u, D):
    img = np.zeros((H, W), np.float32)
    rv = SLOW.get(name, FADE_IN)
    fo = 1 - smooth((u - (D - FADE_OUT)) / FADE_OUT)
    for m, x, y, t in layers:
        p = smooth((u - t) / rv)
        if p <= 0: continue
        h, w = m.shape
        img[y:y + h, x:x + w] = np.maximum(img[y:y + h, x:x + w], m * p * fo)
    sc = 1.0 + 0.05 * (0.35 * (u / D) + 0.65 * smooth((u - 0.25) / (D - 0.25)))   # fade up first, then grow slowly
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, sc); img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC)
    return np.clip(img[..., None] * IVORY * 255, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ media
SIZE = {}
def src_size(src):
    if src not in SIZE:
        b_ = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
        im = cv2.imdecode(np.frombuffer(b_, np.uint8), cv2.IMREAD_COLOR); SIZE[src] = (im.shape[1], im.shape[0])
    return SIZE[src]
def frames(src, a, b):
    fw, fh = src_size(src)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", src, "-t", f"{b - a:.3f}", "-vf", f"fps={FPS}",
                         "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=10 ** 8)
    n, last = int(round((b - a) * FPS)), None
    for i in range(n):
        buf = p.stdout.read(fw * fh * 3)
        if len(buf) == fw * fh * 3: last = np.frombuffer(buf, np.uint8).reshape(fh, fw, 3)
        yield last
    p.kill()

_aud = {}
def audio(src, a, b):
    if src not in _aud:
        _aud[src] = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                                                 capture_output=True).stdout, np.float32).reshape(-1, 2)
    x = _aud[src][int(a * SR):int(b * SR)].copy(); n = int(round((b - a) * SR))
    y = np.zeros((n, 2), np.float32); y[:len(x)] = x[:n]
    k = 240; y[:k] *= np.linspace(0, 1, k)[:, None]; y[-k:] *= np.linspace(1, 0, k)[:, None]
    return y

def main():
    pv = os.environ.get("PREVIEW")
    enc = None if pv else subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", f"{TMP}/v.mp4"], stdin=subprocess.PIPE)
    out_a, t = [], 0.0; last_out = None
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
            _, src, a, b, fi, pause, fo, aud_until, link = ev; D = b - a; hold = pause + fo
            au = audio(src, a, aud_until if aud_until else b)
            tot = int(round((D + hold) * SR)); au2 = np.zeros((tot, 2), np.float32); au2[:min(tot, len(au))] = au[:tot]
            if aud_until:                                   # speech runs on under the fade; ease it out at the very end
                k = int(0.5 * SR); e = min(tot, int((aud_until - a) * SR)); au2[e - k:e] *= np.linspace(1, 0, k)[:, None]; au2[e:] = 0
            out_a.append(au2)
            if enc:
                last = None
                prev = None; held = {}
                for i, fr in enumerate(frames(src, a, b)):
                    s = a + i / FPS; g = smooth((i / FPS) / fi) if fi else 1.0
                    for c in DISSOLVE:                  # freeze the outgoing shot and melt it into the incoming one
                        if a < c < b and c <= s < c + DISS_D:
                            if c not in held: held[c] = prev
                            k = smooth((s - c) / DISS_D)
                            if held[c] is not None: fr = (held[c].astype(np.float32) * (1 - k) + fr.astype(np.float32) * k).astype(np.uint8)
                    if not any(c <= s < c + DISS_D for c in DISSOLVE): prev = fr
                    o = draw_caption(camera(fr, s, src), src, s); last = (fr, s)
                    if link and last_out is not None and i / FPS < DISS_D:     # dissolve from the previous clip
                        k = smooth((i / FPS) / DISS_D); o = (last_out.astype(np.float32) * (1 - k) + o.astype(np.float32) * k).astype(np.uint8)
                    if i / FPS >= DISS_D or not link: pass
                    o = (o.astype(np.float32) * g).astype(np.uint8) if g < 0.999 else o
                    enc.stdin.write(o.tobytes()); cur_out = o
                last_out = cur_out
                fr, s = last
                for i in range(int(round(hold * FPS))):       # hold on his face (camera keeps drifting), then fade
                    u = i / FPS; g = 1 - smooth((u - pause) / fo) if fo else 1.0; s2 = s + u
                    o = draw_caption(camera(fr, s2, src), src, s2)
                    enc.stdin.write((o.astype(np.float32) * g).astype(np.uint8).tobytes())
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
