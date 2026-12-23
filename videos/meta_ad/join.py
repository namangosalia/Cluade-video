"""Black-and-white trailer -> 1 s of black -> main ad (all 1080x1920 HLG HEVC, 30 fps): hard cuts, so the black reads as a beat."""
import os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "trailer", "output", "trailer_9x16.mp4")
B = os.path.join(HERE, "output", "main_9x16.mp4")
OUT = os.path.join(HERE, "output", "anginax_meta_ad_9x16.mp4")
BLACK = 1.0
dur = lambda p: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                     capture_output=True, text=True).stdout)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A, "-i", B,
                "-f", "lavfi", "-t", str(BLACK), "-i", "color=black:s=1080x1920:r=30",
                "-f", "lavfi", "-t", str(BLACK), "-i", "anullsrc=r=48000:cl=stereo", "-filter_complex",
                "[0:v]fps=30,setsar=1,format=yuv420p10le[a];[2:v]setsar=1,format=yuv420p10le[k];[1:v]fps=30,setsar=1,format=yuv420p10le[b];"
                "[0:a]aresample=48000,aformat=channel_layouts=stereo[aa];[3:a]aformat=channel_layouts=stereo[ka];"
                "[1:a]aresample=48000,aformat=channel_layouts=stereo[ba];"
                "[a][aa][k][ka][b][ba]concat=n=3:v=1:a=1[v][au]",
                "-map", "[v]", "-map", "[au]", "-c:v", "libx265", "-preset", "medium", "-crf", "16", "-tag:v", "hvc1",
                "-x265-params", "log-level=error:colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc:range=limited",
                "-pix_fmt", "yuv420p10le", "-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
print("wrote", OUT, round(dur(OUT), 2), "s")
