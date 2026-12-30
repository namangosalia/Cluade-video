"""My movie 66: clean-up pass, landscape kept exactly as Naman's edit (1280x720, no crop, no zoom), 24 fps.

- trailer: Payal's opening question ("I really want to understand why the young people nowadays are facing this problem
  of heart attack") in black & white, then a short dip through black into the conversation in colour
- fillers out: "uh" (x2), "you know" (x3), and the long pauses tightened to a natural breath
- her repeated lines cut: keeps "I am fine and mujhe kuch nahi hoga", drops "I am young to mujhe kuch nahi hoga, aisa ..."
- smooth joins: every cut is a 4-frame picture blend (frames borrowed from just past the cut, so no kept word is
  shortened) and the sound is cut inside the pause with 10 ms ramps
- studio voice chain, -14 LUFS
"""
import json, os, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "raw", "my_movie_66.mp4")
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
OUT = os.path.join(HERE, "output", "movie66_clean_16x9.mp4")
W, H, FPS, SR = 1280, 720, 24, 48000
TRAILER_END = 6.917                       # her opening question = the camera's first shot
DIP = (0.25, 0.40, 0.30)                  # trailer fade-out, black, fade-in into the conversation (s)
REMOVE = [                                # (start, end) in source seconds
    (5.30, 6.50),    # "of, uh, heart attack" -> "of heart attack"
    (7.57, 7.97),    # "I, uh, heard"
    (21.36, 22.76),  # "ki, you know, an actor"
    (25.56, 26.44),  # "got hired, you know, at the age"
    (49.70, 53.10),  # her repeat: "V. I am young to mujhe kuch nahi hoga. Aisa aap kya nahi chaarein."
    (75.30, 76.50),  # "Block. You know, they were"
]
GAP_MIN, GAP_KEEP = 0.40, 0.14            # pauses longer than GAP_MIN shrink to 2 x GAP_KEEP
XB = 2                                    # picture blend: 2 frames each side of a cut, borrowed from beyond it

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
rms = np.array([20 * np.log10(np.sqrt(np.mean(x[i:i + 320] ** 2)) + 1e-9) for i in range(0, len(x) - 320, 320)])
DUR = len(x) / 16000
SIL = float(np.percentile(rms, 90)) - 27

def keep_ranges(a, b):                    # [a,b) minus REMOVE
    out = [(a, b)]
    for r0, r1 in REMOVE:
        nxt = []
        for s, e in out:
            if r1 <= s or r0 >= e: nxt.append((s, e))
            else:
                if r0 > s: nxt.append((s, r0))
                if r1 < e: nxt.append((r1, e))
        out = nxt
    return out
def tighten(a, b):                        # split [a,b) around long pauses
    i0, i1 = int(a / 0.02), int(b / 0.02); q = rms[i0:i1] < SIL; res, t, s = [], a, None
    for k, v in enumerate(list(q) + [False]):
        if v and s is None: s = k
        if not v and s is not None:
            if (k - s) * 0.02 >= GAP_MIN and s > 0 and k < len(q):
                res.append((t, (i0 + s) * 0.02 + GAP_KEEP)); t = (i0 + k) * 0.02 - GAP_KEEP
            s = None
    res.append((t, b)); return res
fr_ = lambda t: round(t * FPS) / FPS
def plan(a, b):
    ps = []
    for s, e in keep_ranges(a, b):
        ps += tighten(s, e)
    return [(fr_(s), fr_(e)) for s, e in ps if e - s >= 4 / FPS]
TRAILER = plan(0.0, TRAILER_END)
MAIN = plan(TRAILER_END, DUR - 0.02)
print("trailer pieces", TRAILER, "\nmain pieces", len(MAIN))

# ---------------------------------------------------------------- audio
def load_audio():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768
A = load_audio()
def join_audio(pieces, _=None):
    out = []; r = int(0.010 * SR)
    for st, en in pieces:
        seg = A[int(round(st * SR)):int(round(st * SR)) + int(round((en - st) * SR))].copy()
        seg[:r] *= np.linspace(0, 1, r)[:, None]; seg[-r:] *= np.linspace(1, 0, r)[:, None]; out.append(seg)
    return np.concatenate(out)
a_tr = join_audio(TRAILER); a_mn = join_audio(MAIN)
f_out = int(DIP[0] * SR); a_tr[-f_out:] *= np.linspace(1, 0, f_out)[:, None]
f_in = int(0.03 * SR); a_mn[:f_in] *= np.linspace(0, 1, f_in)[:, None]
blk = int(round(DIP[1] * FPS)) / FPS
mix = np.concatenate([a_tr, np.zeros((int(round(blk * SR)), 2), np.float32), a_mn])
wav = os.path.join(TMP, "mix.wav")
with wave.open(wav, "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
VOICE = ("highpass=f=75,afftdn=nr=10:nf=-42,equalizer=f=200:t=q:w=1:g=-1.5,equalizer=f=3000:t=q:w=1.2:g=2,"
         "highshelf=f=9500:g=1.5,deesser=i=0.25,acompressor=threshold=0.1:ratio=2.3:attack=8:release=160:makeup=1.3")
voice = os.path.join(TMP, "voice.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af", VOICE, voice], check=True)
lu = subprocess.run(["ffmpeg", "-hide_banner", "-i", voice, "-af", "loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
j = json.loads(lu[lu.rindex("{"):lu.rindex("}") + 1])
LN = (f"loudnorm=I=-14:TP=-1:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")

# ---------------------------------------------------------------- video
def frames(s, e, pad=0):                 # frames of [s,e) plus `pad` frames before and after
    s0 = max(0.0, s - pad / FPS); n = int(round((e - s0) * FPS)) + pad
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s0:.4f}", "-i", SRC, "-frames:v", str(n), "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    out, last = [], None
    for _ in range(n):
        b = dec.stdout.read(W * H * 3)
        last = np.frombuffer(b, np.uint8).reshape(H, W, 3) if len(b) == W * H * 3 else last
        out.append(last)
    dec.stdout.close(); dec.wait()
    pre = int(round((s - s0) * FPS)); return out[:pre], out[pre:pre + int(round((e - s) * FPS))], out[pre + int(round((e - s) * FPS)):]
def ease(v):
    v = min(max(v, 0.0), 1.0); return v * v * (3 - 2 * v)
def joined(pieces):                      # yields frames; a 4-frame blend centred on every cut, timeline unchanged
    data = [None] * len(pieces)
    def get(i):
        if data[i] is None: data[i] = frames(*pieces[i], pad=XB)
        return data[i]
    L = 2 * XB + 1
    for i in range(len(pieces)):
        pre, body, post = get(i)
        nxt = get(i + 1) if i + 1 < len(pieces) else None
        for k, f in enumerate(body):
            f = f.astype(np.float32)
            if i and k < XB and len(data[i - 1][2]) > k:          # start: the previous shot's continuation fading out
                u = ease((XB + k + 1) / L); f = data[i - 1][2][k].astype(np.float32) * (1 - u) + f * u
            j = len(body) - 1 - k
            if nxt is not None and j < XB and len(nxt[0]) >= XB:   # end: the next shot's lead-in fading up
                u = ease((XB - j) / L); f = f * (1 - u) + nxt[0][XB - 1 - j].astype(np.float32) * u
            yield f
        if i >= 1: data[i - 1] = None
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", voice, "-map", "0:v", "-map", "1:a", "-af", LN, "-ar", "48000", "-c:v", "libx264", "-preset", "slow",
                        "-crf", "16", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
put = lambda f: enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
tr = list(joined(TRAILER)); n = len(tr); nfo = int(round(DIP[0] * FPS))
for k, f in enumerate(tr):                # black & white trailer, gentle contrast, fades to black at the end
    g = f @ np.array([0.299, 0.587, 0.114], np.float32)
    g = np.clip((g - 128) * 1.08 + 128, 0, 255)
    a = 1 - ease((k - (n - nfo)) / nfo) if k >= n - nfo else 1.0
    put(np.repeat(g[..., None], 3, 2) * a)
for _ in range(int(round(DIP[1] * FPS))): put(np.zeros((H, W, 3), np.float32))
nfi = int(round(DIP[2] * FPS)); n_mn = 0
for k, f in enumerate(joined(MAIN)):
    put(f * ease((k + 1) / nfi) if k < nfi else f); n_mn += 1
enc.stdin.close(); enc.wait()
print("wrote", OUT, (len(tr) + n_mn + int(round(DIP[1] * FPS))) / FPS, "s")
