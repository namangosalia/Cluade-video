"""Join the black-and-white opener and the main reel with a soft crossfade (both 1080x1920 HLG HEVC)."""
import os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "trailer", "output", "trailer_9x16.mp4")
B = os.path.join(HERE, "output", "main_9x16.mp4")
OUT = os.path.join(HERE, "output", "blockages_9x16.mp4")
XF = 0.5
dur = lambda p: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                     capture_output=True, text=True).stdout)
da = dur(A)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A, "-i", B, "-filter_complex",
                f"[0:v]fps=30,settb=AVTB[a];[1:v]fps=30,settb=AVTB[b];[a][b]xfade=transition=fade:duration={XF}:offset={da - XF:.3f}[v];"
                f"[0:a][1:a]acrossfade=d={XF}:c1=tri:c2=tri[au]",
                "-map", "[v]", "-map", "[au]", "-c:v", "libx265", "-preset", "medium", "-crf", "16", "-tag:v", "hvc1",
                "-x265-params", "log-level=error:colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc:range=limited",
                "-pix_fmt", "yuv420p10le", "-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
print("wrote", OUT, round(dur(OUT), 2), "s")
