"""Patient journey: one patient, many care settings, risk going down at every visit (vertical, 1080x1920).

Source: VID-20260310-WA0000 (AnginaX patient film, 478x850): onboarding, assessment, first doctor visit ("elevated risk"),
"3 months later" back with the same doctor ("progress remarkable"), national dashboard, logo.

Edit:
- the first doctor visit is labelled VISIT 1 · PRIVATE HOSPITAL and his heart risk pops up (78, high) on "elevated risk"
- the "3 months later" circle is replaced by a short animated journey: VISIT 2 diagnostic lab, VISIT 3 public health
  centre, VISIT 4 video consultation; each visit snaps in with its icon and the risk gauge drops (66 -> 51 -> 38)
- the follow-up is labelled VISIT 5 · 3-MONTH REVIEW and the risk lands at 22 (low) on "remarkable"
- music under the new part is taken from a speech-free stretch of the same track; everything else is untouched
"""
import json, os, subprocess, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
SRC = os.path.join(HERE, "raw", "part1.mp4")
OUT = os.path.join(HERE, "output", "patient_journey_9x16.mp4")
W, H, FPS, SR = 1080, 1920, 30, 48000
INTER = "/usr/share/fonts/opentype/inter/"
WHITE, RED, AMBER, BLUE = (255, 255, 255), (240, 72, 72), (245, 170, 60), (88, 170, 255)
def F(n, s): return ImageFont.truetype(INTER + n, s)
def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def back(x):
    x = min(max(x, 0.0), 1.0); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------------------------------------------------------------- timeline
CUT_A = 57.267                      # last frame of the first visit (the "3 months later" shot starts here)
RES_V, RES_A = 59.30, 59.05         # the follow-up resumes after the circle; audio 0.25 s earlier (J-cut)
INTRO, CARD = 1.1, 2.6
VISITS = [("VISIT 2", "Diagnostic lab", "lab", 66), ("VISIT 3", "Public health centre", "phc", 51),
          ("VISIT 4", "Video consultation", "video", 38)]
LM = INTRO + CARD * len(VISITS)
DUR = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", SRC],
                           capture_output=True, text=True).stdout)
T_M = CUT_A                         # montage start (output time)
T_B = CUT_A + LM                    # follow-up video resumes
TOTAL = T_B + (DUR - RES_V)
def src_t(tn):
    return tn if tn < T_M else RES_V + (tn - T_B)
print(f"montage {LM:.1f}s, total {TOTAL:.1f}s (was {DUR:.1f}s)")

# ---------------------------------------------------------------- source frames
cap = cv2.VideoCapture(SRC); SFPS = cap.get(5); SN = int(cap.get(7)); _st = {"pos": 0, "cur": None}
def frame(t):
    k = min(int(round(t * SFPS)), SN - 1)
    if _st["pos"] != k: cap.set(cv2.CAP_PROP_POS_FRAMES, k)
    ok, f = cap.read(); _st["pos"] = k + 1
    if ok: _st["cur"] = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
    o = cv2.resize(_st["cur"], (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    return o * 1.3 - cv2.GaussianBlur(o, (0, 0), 1.8) * 0.3
VID_Y0, VID_Y1 = int(285 / 850 * H), int(565 / 850 * H)     # where the landscape shots sit inside the letterbox

# ---------------------------------------------------------------- drawing helpers
def put(fr, L, x, y, a=1.0):
    x, y = int(x), int(y)
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + L.shape[1]), min(H, y + L.shape[0])
    if x1 <= x0 or y1 <= y0 or a <= 0: return
    L = L[y0 - y:y1 - y, x0 - x:x1 - x]; al = L[..., 3:4] * a
    fr[y0:y1, x0:x1] = fr[y0:y1, x0:x1] * (1 - al) + L[..., :3] * 255 * al
dd = ImageDraw.Draw(Image.new("L", (1, 1)))
def text(t, f, col=WHITE, track=0):
    ws = [dd.textlength(ch, font=f) for ch in t]; tw = int(sum(ws) + track * (len(t) - 1)) + 8
    img = Image.new("RGBA", (tw, int(f.size * 1.35)), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = 4
    for ch, w_ in zip(t, ws):
        d.text((x, 2), ch, font=f, fill=col + (255,)); x += w_ + track
    return np.asarray(img).astype(np.float32) / 255
def chip(label, sub, col):
    f1, f2 = F("Inter-Bold.otf", 30), F("Inter-SemiBold.otf", 30)
    w1 = dd.textlength(label, font=f1); w2 = dd.textlength(sub, font=f2); tw = int(w1 + w2 + 92)
    img = Image.new("RGBA", (tw, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, tw - 1, 69), 35, fill=(10, 16, 30, 230))
    d.ellipse((24, 27, 40, 43), fill=col + (255,))
    d.text((54, 15), label, font=f1, fill=col + (255,)); d.text((54 + w1 + 16, 15), sub, font=f2, fill=WHITE + (255,))
    return np.asarray(img).astype(np.float32) / 255
def risk_col(v):
    return RED if v >= 65 else AMBER if v >= 40 else BLUE
def risk_word(v):
    return "HIGH" if v >= 65 else "MODERATE" if v >= 40 else "LOW"
F_RISK_N, F_RISK_L = F("Inter-Bold.otf", 64), F("Inter-SemiBold.otf", 26)
_risk_cache = {}
def risk_badge(v):                                          # pill: "HEART RISK  78  HIGH"
    v = int(round(v))
    if v in _risk_cache: return _risk_cache[v]
    col = risk_col(v); n = str(v); w_ = risk_word(v)
    wl = dd.textlength("HEART RISK", font=F_RISK_L); wn = dd.textlength(n, font=F_RISK_N); ww = dd.textlength(w_, font=F_RISK_L)
    tw = int(wl + wn + ww + 34 * 2 + 30 * 2)
    img = Image.new("RGBA", (tw, 104), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, tw - 1, 103), 52, fill=(10, 16, 30, 235), outline=col + (255,), width=3)
    x = 34; d.text((x, 34), "HEART RISK", font=F_RISK_L, fill=(200, 210, 225, 255)); x += wl + 30
    d.text((x, 12), n, font=F_RISK_N, fill=col + (255,)); x += wn + 30
    d.text((x, 34), w_, font=F_RISK_L, fill=col + (255,))
    _risk_cache[v] = np.asarray(img).astype(np.float32) / 255
    return _risk_cache[v]

# ---------------------------------------------------------------- overlays on the real visits
CHIP1 = chip("VISIT 1", "Private hospital", BLUE); CHIP5 = chip("VISIT 5", "3-month review", BLUE)
V1 = (39.95, CUT_A); V1_RISK = 51.6          # source times: doctor visit 1, "elevated risk"
V5 = (T_B, T_B + (65.6 - RES_V)); V5_RISK = T_B + (61.4 - RES_V)
CHIP_Y, RISK_Y = VID_Y0 - 110, VID_Y1 + 46
def overlay_visit(fr, tn, t0, t1, chipL, t_risk, v_from, v_to):
    if not (t0 <= tn < t1 + 0.3): return
    a = ease((tn - t0) / 0.3) * (1 - ease((tn - t1) / 0.3))
    put(fr, chipL, (W - chipL.shape[1]) / 2, CHIP_Y + 16 * (1 - ease((tn - t0) / 0.3)), a)
    if tn >= t_risk:
        u = (tn - t_risk); v = v_from + (v_to - v_from) * ease(u / 0.9)
        B = risk_badge(v); s = 0.8 + 0.2 * back(u / 0.3)
        Bs = cv2.resize(B, (int(B.shape[1] * s), int(B.shape[0] * s)), interpolation=cv2.INTER_AREA)
        put(fr, Bs, (W - Bs.shape[1]) / 2, RISK_Y + (B.shape[0] - Bs.shape[0]) / 2, a * min(1, u / 0.1))

# ---------------------------------------------------------------- the journey montage
def icon(kind, S=300, lw=10):
    k = 3; c = np.zeros((S * k, S * k, 3), np.uint8); L = lambda v: int(v * k)
    col = (255, 255, 255); t = lw * k
    def poly(pts, closed=True): cv2.polylines(c, [np.array([(L(x), L(y)) for x, y in pts], np.int32)], closed, col, t, cv2.LINE_AA)
    if kind == "lab":                                      # flask with liquid + bubbles, and a test tube
        poly([(118, 52), (118, 120), (62, 236), (70, 250), (190, 250), (198, 236), (142, 120), (142, 52)], True)
        cv2.line(c, (L(106), L(52)), (L(154), L(52)), col, t, cv2.LINE_AA)
        liquid = np.array([(L(x), L(y)) for x, y in [(86, 186), (174, 186), (196, 236), (190, 246), (70, 246), (64, 236)]], np.int32)
        cv2.fillPoly(c, [liquid], (88, 170, 255), cv2.LINE_AA)
        for (x, y, r) in [(112, 214, 9), (140, 200, 6), (150, 226, 7)]: cv2.circle(c, (L(x), L(y)), L(r), col, -1, cv2.LINE_AA)
        poly([(214, 70), (214, 220), (244, 220), (244, 70)], False)
        cv2.ellipse(c, (L(229), L(220)), (L(15), L(18)), 0, 0, 180, col, t, cv2.LINE_AA)
        cv2.line(c, (L(204), L(70)), (L(254), L(70)), col, t, cv2.LINE_AA)
        cv2.rectangle(c, (L(219), L(170)), (L(239), L(222)), (240, 72, 72), -1, cv2.LINE_AA)
    elif kind == "phc":                                    # public building: pediment, columns, steps, a cross on top
        poly([(40, 116), (150, 50), (260, 116)], True)
        for x in (70, 116, 184, 230): cv2.line(c, (L(x), L(132)), (L(x), L(226)), col, t, cv2.LINE_AA)
        cv2.line(c, (L(46), L(132)), (L(254), L(132)), col, t, cv2.LINE_AA)
        cv2.line(c, (L(40), L(238)), (L(260), L(238)), col, t, cv2.LINE_AA); cv2.line(c, (L(28), L(258)), (L(272), L(258)), col, t, cv2.LINE_AA)
        cv2.rectangle(c, (L(134), L(158)), (L(166), L(226)), (88, 170, 255), -1, cv2.LINE_AA)
        cv2.line(c, (L(150), L(66)), (L(150), L(104)), (240, 72, 72), t, cv2.LINE_AA); cv2.line(c, (L(131), L(85)), (L(169), L(85)), (240, 72, 72), t, cv2.LINE_AA)
    elif kind == "video":                                  # laptop with a doctor on screen
        cv2.rectangle(c, (L(54), L(64)), (L(246), L(194)), col, t, cv2.LINE_AA)
        poly([(28, 214), (272, 214), (256, 236), (44, 236)], True)
        cv2.circle(c, (L(150), L(112)), L(22), (88, 170, 255), -1, cv2.LINE_AA)
        cv2.ellipse(c, (L(150), L(176)), (L(46), L(34)), 0, 180, 360, (88, 170, 255), -1, cv2.LINE_AA)
        cv2.circle(c, (L(222), L(84)), L(8), (240, 72, 72), -1, cv2.LINE_AA)
    img = cv2.resize(c, (S, S), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return np.concatenate([img, img.max(2, keepdims=True)], 2)
ICONS = {v[2]: icon(v[2]) for v in VISITS}
F_HEAD_S, F_HEAD = F("Inter-SemiBold.otf", 30), F("Inter-Bold.otf", 70)
HEAD1 = text("THE NEXT 3 MONTHS", F_HEAD_S, (150, 190, 235), track=6); HEAD2 = text("Care, anywhere.", F_HEAD)
F_VIS, F_PLACE = F("Inter-Bold.otf", 34), F("Inter-Bold.otf", 76)
CARD_L = [(text(v, F_VIS, BLUE, track=5), text(p, F_PLACE)) for v, p, _, _ in VISITS]
F_GN, F_GL = F("Inter-Bold.otf", 120), F("Inter-SemiBold.otf", 28)
G_C, G_R = (W // 2, 1660), 210
def gauge(fr, v, a, drop=None):
    lay = np.zeros((H, W, 3), np.float32)
    for i in range(180):                                   # coloured arc: blue (low) -> amber -> red (high)
        u = i / 179; col = np.array(BLUE) * max(0, 1 - 2 * u) + np.array(AMBER) * (1 - abs(2 * u - 1)) + np.array(RED) * max(0, 2 * u - 1)
        cv2.ellipse(lay, G_C, (G_R, G_R), 0, 180 + i, 181 + i, tuple(float(x) for x in col), 22, cv2.LINE_AA)
    ang = np.pi + np.pi * v / 100
    tip = (int(G_C[0] + (G_R - 40) * np.cos(ang)), int(G_C[1] + (G_R - 40) * np.sin(ang)))
    cv2.line(lay, G_C, tip, (255, 255, 255), 8, cv2.LINE_AA); cv2.circle(lay, G_C, 16, (255, 255, 255), -1, cv2.LINE_AA)
    blend(fr, lay, a)
    n = text(str(int(round(v))), F_GN, risk_col(v)); put(fr, n, (W - n.shape[1]) / 2, G_C[1] - G_R - 190, a)
    l = text("HEART RISK  ·  " + risk_word(v), F_GL, (200, 210, 225), track=3); put(fr, l, (W - l.shape[1]) / 2, G_C[1] + 40, a)
def blend(fr, lay, a):                                     # draw an anti-aliased layer drawn on black over the frame
    m = np.clip(lay.max(2, keepdims=True) / 255, 0, 1)
    fr[:] = fr * (1 - m * a) + lay / np.maximum(m, 1e-3) * m * a
_bg = {}
def montage_bg():
    if "bg" not in _bg:                                    # his last frame, blurred and darkened, under a navy wash
        b = cv2.GaussianBlur(frame(CUT_A - 0.05), (0, 0), 40)
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        navy = np.array([8, 16, 34], np.float32) * (0.7 + 0.3 * yy)
        _bg["bg"] = b * 0.22 + navy * 0.78
    return _bg["bg"].copy()
DOTS_Y = 520
def draw_montage(u):
    fr = montage_bg()
    ha = ease(u / 0.35)
    put(fr, HEAD1, (W - HEAD1.shape[1]) / 2, 250 - 10 * (1 - ha), ha); put(fr, HEAD2, (W - HEAD2.shape[1]) / 2, 300 - 10 * (1 - ha), ha)
    vi = int((u - INTRO) // CARD) if u >= INTRO else -1; vi = min(vi, len(VISITS) - 1)
    lay = np.zeros_like(fr)                                # visit dots 1..5 along a line
    xs = [W / 2 + (i - 2) * 150 for i in range(5)]
    cv2.line(lay, (int(xs[0]), DOTS_Y), (int(xs[-1]), DOTS_Y), (90, 110, 140), 4, cv2.LINE_AA)
    for i, x in enumerate(xs):
        reached = i <= (vi + 1)
        cv2.circle(lay, (int(x), DOTS_Y), 20 if reached else 14, BLUE if reached else (90, 110, 140), -1 if reached else 4, cv2.LINE_AA)
    blend(fr, lay, ha)
    for i, x in enumerate(xs):
        l = text(str(i + 1), F("Inter-Bold.otf", 24), (10, 16, 30) if i <= vi + 1 else (150, 165, 185))
        put(fr, l, x - l.shape[1] / 2, DOTS_Y - 17, ha)
    # value on the gauge: 78 during the intro, then each visit drops it
    vals = [78] + [val for *_, val in VISITS]; v = 78.0
    for j in range(len(VISITS)):
        tj = INTRO + j * CARD + 0.35
        if u >= tj: v = vals[j] + (vals[j + 1] - vals[j]) * ease((u - tj) / 0.9)
    gauge(fr, v, ha)
    if vi >= 0:                                            # the visit card: icon in a ring + label, snaps in / slides out
        cu = u - INTRO - vi * CARD
        p_in = back(cu / 0.32); p_out = ease((cu - (CARD - 0.25)) / 0.25) if vi < len(VISITS) - 1 else 0.0
        dx = (1 - p_in) * 260 - p_out * 320; a = min(1, cu / 0.1) * (1 - p_out)
        ring = np.zeros_like(fr); cx, cy = int(W / 2 + dx), 760
        cv2.circle(ring, (cx, cy), 190, (88, 170, 255), 5, cv2.LINE_AA)
        glow = cv2.GaussianBlur(ring, (0, 0), 18)
        fr += (glow * 0.8 + ring) * a
        I = ICONS[VISITS[vi][2]]; put(fr, I, cx - I.shape[1] / 2, cy - I.shape[0] / 2, a)
        lv, lp = CARD_L[vi]
        put(fr, lv, (W - lv.shape[1]) / 2 + dx, 985, a); put(fr, lp, (W - lp.shape[1]) / 2 + dx * 1.1, 1035, a)
        if cu < 0.12: fr += 255 * 0.18 * (1 - cu / 0.12)  # a quick flash on the snap
    return fr

# ---------------------------------------------------------------- audio: original track, music filler under the montage
def load(path):
    p = os.path.join(TMP, "a.wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ac", "2", "-ar", str(SR), p], check=True)
    w = wave.open(p); return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, 2) / 32768
A = load(SRC)
out = np.zeros((int(TOTAL * SR) + SR, 2), np.float32)
XF = int(0.35 * SR)
def seg(s, e): return A[int(s * SR):int(e * SR)].copy()
def fade(x, fin=True, fout=True):
    r = np.linspace(0, 1, XF)[:, None]
    if fin: x[:XF] *= r
    if fout: x[-XF:] *= r[::-1]
    return x
a1 = seg(0, CUT_A + 0.35); a1 = fade(a1, fin=False)
out[:len(a1)] += a1
FILL_S = 37.0                                            # speech-free music (31.5 - 49.5 s in the source)
fill = fade(seg(FILL_S, FILL_S + LM + 0.35 + 0.6))
i0 = int((T_M - 0.0) * SR); out[i0:i0 + len(fill)] += fill[:len(out) - i0]
b = fade(seg(RES_A - 0.35, DUR), fout=False)
i0 = int((T_B - (RES_V - RES_A) - 0.35) * SR); out[i0:i0 + len(b)] += b[:len(out) - i0]
rng = np.random.default_rng(4)
def whoosh(t, amp=0.06, d=0.3):
    n = int(d * SR); x = rng.normal(0, 1, n).astype(np.float32)
    x = np.convolve(x, np.ones(18) / 18, mode="same") - np.convolve(x, np.ones(90) / 90, mode="same")
    i0 = int(t * SR); out[i0:i0 + n] += (x * np.sin(np.linspace(0, np.pi, n)) ** 2 * amp)[:, None]
def tick(t, amp=0.05):
    n = int(0.06 * SR); tt = np.arange(n) / SR; i0 = int(t * SR)
    out[i0:i0 + n] += (np.sin(2 * np.pi * 1200 * tt) * np.exp(-tt / 0.012) * amp)[:, None]
whoosh(T_M - 0.08)
for j in range(len(VISITS)): whoosh(T_M + INTRO + j * CARD - 0.08); tick(T_M + INTRO + j * CARD + 0.35)
tick(V1_RISK); tick(V5_RISK); whoosh(T_B - 0.1, 0.05)
mix = os.path.join(TMP, "mix.wav")
with wave.open(mix, "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(out, -1, 1) * 32767).astype("<i2").tobytes())
_m = subprocess.run(["ffmpeg", "-hide_banner", "-i", mix, "-af", "loudnorm=I=-14:TP=-1:LRA=9:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
_j = json.loads(_m[_m.rindex("{"):_m.rindex("}") + 1])
LN = (f"loudnorm=I=-14:TP=-1:LRA=9:measured_I={_j['input_i']}:measured_TP={_j['input_tp']}:measured_LRA={_j['input_lra']}:"
      f"measured_thresh={_j['input_thresh']}:offset={_j['target_offset']}:linear=true")

# ---------------------------------------------------------------- render
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", mix, "-map", "0:v", "-map", "1:a", "-af", LN, "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                        "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT], stdin=subprocess.PIPE)
for fi in range(int(round(TOTAL * FPS))):
    tn = fi / FPS
    if T_M <= tn < T_B:
        fr = draw_montage(tn - T_M)
    else:
        fr = frame(src_t(tn))
        if T_B <= tn < T_B + 0.12: fr = fr * (1 - 0.3 * (1 - (tn - T_B) / 0.12)) + 255 * 0.3 * (1 - (tn - T_B) / 0.12)
        overlay_visit(fr, tn, V1[0], V1[1], CHIP1, V1_RISK, 78, 78)
        overlay_visit(fr, tn, V5[0], V5[1], CHIP5, V5_RISK, 38, 22)
    enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print("wrote", OUT)
