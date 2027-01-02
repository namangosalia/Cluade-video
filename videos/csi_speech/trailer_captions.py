#!/usr/bin/env python3
"""Caption overlay in the reference 'address' style - picture, framing, zoom and audio untouched.
Three treatments: bold white sans lines, gold italic serif emphasis, heavy gold caps punch line.
Karaoke reveal: upcoming words dimmed, each word lights up as it is spoken."""
import os, json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
IN = sys.argv[1] if len(sys.argv) > 1 else "raw/trailer_in.mp4"
OUT = sys.argv[2] if len(sys.argv) > 2 else "output/csi_trailer_captions_9x16.mp4"
W, H, FPS = 1080, 1920, 50
WHITE, GOLD = (255, 255, 255), (222, 184, 110)

def vfont(path, size, wght=None):
    f = ImageFont.truetype(path, size)
    if wght:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f
STY = {"white": (vfont("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 60), WHITE, 0),
       "ital": (vfont("fonts/PlayfairDisplay-Italic.ttf", 86, 700), GOLD, 0),
       "caps": (vfont("fonts/BarlowSemiCondensed-ExtraBold.ttf", 150), GOLD, 2),
       "hi":   (vfont("fonts/BarlowSemiCondensed-ExtraBold.ttf", 190), (255, 221, 0), 3)}   # the highlight: bright yellow
LOOK = os.environ.get("LOOK", "gold")
if LOOK == "blue":   # same small/big layout, in the blue look: tracked white caps + heavy bold blue
    BLUE = (70, 174, 240); MS = "fonts/Montserrat.ttf"
    STY = {"white": (vfont("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", 46), WHITE, 9),
           "ital": (vfont(MS, 90, 800), BLUE, -1),
           "caps": (vfont(MS, 110, 800), BLUE, -1),
           "hi":   (vfont(MS, 170, 800), BLUE, -2)}

def word_img(text, sty):
    if LOOK == "blue": text = text.upper()
    f, col, tr = STY[sty]; bb = f.getbbox(text); w = int(f.getlength(text) + tr * len(text)) + 60; asc, desc = f.getmetrics()
    im = Image.new("RGBA", (w, asc + desc + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 30
    for ch in text: d.text((x, 30), ch, font=f, fill=col + (255,)); x += f.getlength(ch) + tr
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.split()[3].point(lambda p: int(p * 0.85))); sh = sh.filter(ImageFilter.GaussianBlur(9))
    out = Image.alpha_composite(sh, im); return np.asarray(out).astype(np.float32) / 255, asc + desc

# groups: list of lines; a line = (style, [(word, start_time)])     times from the clip's own audio
G = [(0.18, 2.00, [("caps", [("2027,", 0.18)]), ("white", [("a", 1.24), ("year", 1.48)])]),
     (2.05, 3.66, [("white", [("where", 2.08)]), ("ital", [("India", 2.30), ("changed", 2.76)])]),
     (3.70, 7.05, [("white", [("the", 3.70), ("way", 4.06), ("world", 4.42), ("prevents", 5.14)]), ("hi", [("HEART", 5.80)]), ("hi", [("ATTACKS.", 6.34)])]),
     (7.28, 9.95, [("white", [("Let's", 7.30), ("together", 7.80)]), ("caps", [("SAVE", 8.14), ("A", 8.86), ("BILLION", 9.04)]), ("ital", [("lives.", 9.26)])]),
     (10.06, 11.40, [("white", [("Thank", 10.08), ("you.", 10.60)])])]
GAP = 16                                               # space between lines (glyph box to glyph box)
CY = 1150                                              # caption block centre (at his tie, below the face)
def gbox(sty, text):                                   # glyph top/bottom relative to the draw origin
    f = STY[sty][0]; bb = f.getbbox(text); return bb[1], bb[3]
LAY = []
for t0, t1, lines in G:
    rows, tot = [], 0
    for sty, words in lines:
        txt = " ".join(w for w, _ in words); top, bot = gbox(sty, "Hg" if sty not in ("caps", "hi") else "HB")
        if sty == "ital": top, bot = gbox(sty, "Hh")
        if LOOK == "blue": top, bot = gbox(sty, "HB")
        imgs = [(word_img(w, sty)[0], ts) for w, ts in words]
        sp = STY[sty][0].getlength(" ") * (0.9 if (sty != "caps" or LOOK == "blue") else 0.55) + (STY[sty][2] if LOOK == "blue" else 0)
        lw = sum(im.shape[1] - 60 for im, _ in imgs) + sp * (len(imgs) - 1)
        rows.append((imgs, lw, top, bot, sp)); tot += (bot - top)
    tot += GAP * (len(rows) - 1)
    placed, y = [], CY - tot / 2
    for imgs, lw, top, bot, sp in rows:
        x = W / 2 - lw / 2
        for im, ts in imgs:
            placed.append((im, int(x - 30), int(y - top - 30), ts)); x += im.shape[1] - 60 + sp
        y += (bot - top) + GAP
    LAY.append((t0, t1, placed))

def comp(fr, T):
    o = fr.astype(np.float32)
    for t0, t1, placed in LAY:
        if not (t0 - 0.02 <= T < t1 + 0.2): continue
        ga = min(1, (T - t0) / 0.15) * (1 - max(0, min(1, (T - t1) / 0.2)))
        for im, x, y, ts in placed:
            lit = 0.32 + 0.68 * max(0.0, min(1.0, (T - ts + 0.04) / 0.12))   # dim until spoken, then full
            a = im[..., 3:4] * ga * lit; h, w = im.shape[:2]
            xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
            sub = im[ya - y:yb - y, xa - x:xb - x]; al = a[ya - y:yb - y, xa - x:xb - x]
            o[ya:yb, xa:xb] = o[ya:yb, xa:xb] * (1 - al) + sub[..., :3][..., ::-1] * 255 * al
    return np.clip(o, 0, 255).astype(np.uint8)

if __name__ == "__main__":
    pv = os.environ.get("PREVIEW")
    if pv:
        for T in [float(x) for x in pv.split(",")]:
            b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T), "-i", IN, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
            import cv2; cv2.imwrite(f".tmp/tc_{T:05.2f}.png", comp(np.frombuffer(b, np.uint8).reshape(H, W, 3), T))
        sys.exit()
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", IN, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=10 ** 8)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", IN, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-profile:v", "high",
                            "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-c:a", "copy", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    n = 0
    while True:
        b = dec.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        enc.stdin.write(comp(np.frombuffer(b, np.uint8).reshape(H, W, 3), n / FPS).tobytes()); n += 1
    enc.stdin.close(); enc.wait(); print("wrote", OUT, n, "frames")
