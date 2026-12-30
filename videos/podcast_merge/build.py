"""Naman Gosalia full podcast: merge the 10 clips (filename order) into one continuous 1920x1080 / 24 fps conversation.

- hard cuts only (no fades); dead air at the start / end of each clip trimmed to a natural breath so it flows
- each clip's loudness matched before the joins, then one studio voice chain over the whole thing and -14 LUFS
- 720p clips upscaled to 1080p (Lanczos + light sharpening)
"""
import json, os, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, ".tmp"); os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
OUT = os.path.join(HERE, "output", "podcast_merged_16x9.mp4")
MID = os.path.join(TMP, "merged_mid.mkv")                    # near-lossless intermediate before the bar fix
NAMES = ["1_1_1", "1_1_2", "1_2_1", "1_2_2", "1_2_3_1", "1_2_3_2", "1_2_4", "1_3_1_1_1", "1_3_1_1_2", "1_3_3"]
SR, FPS, LEAD, TAIL, TARGET = 48000, 24, 0.10, 0.30, -20.0

def load(path):
    p = os.path.join(TMP, "a.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ac", "2", "-ar", str(SR), p], check=True)
    w = wave.open(p); return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, 2) / 32768
def lufs(x):
    p = os.path.join(TMP, "m.wav")
    with wave.open(p, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(json.loads(e[e.rindex("{"):e.rindex("}") + 1])["input_i"])

clips, audio = [], []
for n in NAMES:
    src = os.path.join(HERE, "raw", n + ".mp4")
    a = load(src); dur = len(a) / SR
    env = np.array([np.sqrt(np.mean(a[i:i + 480] ** 2)) for i in range(0, len(a) - 480, 480)])   # 10 ms
    db = 20 * np.log10(env + 1e-9); thr = max(db.max() - 38, -50)
    on = np.where(db > thr)[0]
    s = max(0.0, on[0] * 0.01 - LEAD); e = min(dur, on[-1] * 0.01 + 0.01 + TAIL)
    s = round(s * FPS) / FPS; e = round(e * FPS) / FPS
    seg = a[int(s * SR):int(e * SR)].copy()
    seg *= 10 ** ((TARGET - lufs(seg)) / 20)
    f = int(0.006 * SR); seg[:f] *= np.linspace(0, 1, f)[:, None]; seg[-f:] *= np.linspace(1, 0, f)[:, None]   # de-click only
    clips.append((src, s, e)); audio.append(seg)
    print(f"{n}: {s:.2f} - {e:.2f} of {dur:.2f}s")
cut = os.path.join(TMP, "cut.wav")
x = np.concatenate(audio)
with wave.open(cut, "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
TOTAL = sum(e - s for _, s, e in clips)

VOICE = ("highpass=f=75,afftdn=nr=12:nf=-40,equalizer=f=200:t=q:w=1:g=-2,equalizer=f=450:t=q:w=1.4:g=-1.5,"
         "equalizer=f=3000:t=q:w=1.2:g=2.5,highshelf=f=9000:g=1.5,deesser=i=0.3,"
         "acompressor=threshold=0.09:ratio=2.8:attack=5:release=140:makeup=1.6,alimiter=limit=0.95")
vw = os.path.join(TMP, "voice.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", cut, "-af", VOICE, vw], check=True)
e = subprocess.run(["ffmpeg", "-hide_banner", "-i", vw, "-af", "loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
j = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
LN = (f"loudnorm=I=-14:TP=-1:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")

inputs, fc = [], ""
for i, (src, s, e_) in enumerate(clips):
    inputs += ["-i", src]
    wd = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", src],
                            capture_output=True, text=True).stdout)
    up = "" if wd >= 1920 else "scale=1920:1080:flags=lanczos,unsharp=5:5:0.35:5:5:0,"      # only the 720p clips
    fc += f"[{i}:v]trim=start={s:.4f}:end={e_:.4f},setpts=PTS-STARTPTS,fps={FPS},{up}setsar=1,format=yuv420p[v{i}];"
fc += "".join(f"[v{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[v]"
subprocess.run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-i", vw, "-filter_complex", fc, "-map", "[v]", "-map", f"{len(clips)}:a",
                "-af", LN, "-c:v", "libx264", "-preset", "fast", "-crf", "8", "-pix_fmt", "yuv420p",
                "-c:a", "pcm_s16le", "-ar", str(SR), "-t", f"{TOTAL:.3f}", MID], check=True)

# ---------------------------------------------------------------- the wide camera has a ~135 px black bar at the bottom:
# on those frames crop above it (same 16:9 shape, centred) and scale back to full frame
import cv2
W, H, BAR = 1920, 1080, 142
CH = H - BAR; CW = int(round(CH * 16 / 9)); X0 = (W - CW) // 2
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", MID, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", MID, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
n_fix = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    if f[H - 110:H - 20].max(2).mean() < 14 and f[H - 300:H - 200].max(2).mean() > 30:     # a letterboxed frame
        f = cv2.resize(f[:CH, X0:X0 + CW], (W, H), interpolation=cv2.INTER_LANCZOS4); n_fix += 1
    enc.stdin.write(np.ascontiguousarray(f).tobytes())
enc.stdin.close(); enc.wait(); dec.wait()
print("wrote", OUT, f"{TOTAL:.2f}s", f"({n_fix} letterboxed frames filled)")
# the full-quality file is over GitHub's 100 MB limit (kept out of git); the repo holds a 4.8 Mb/s two-pass copy
REPO = OUT.replace(".mp4", "_repo.mp4"); PL = os.path.join(TMP, "p2")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT, "-c:v", "libx264", "-preset", "slow", "-b:v", "4800k", "-pass", "1", "-passlogfile", PL, "-an", "-f", "null", "/dev/null"], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT, "-c:v", "libx264", "-preset", "slow", "-b:v", "4800k", "-pass", "2", "-passlogfile", PL, "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "copy", "-movflags", "+faststart", REPO], check=True)
