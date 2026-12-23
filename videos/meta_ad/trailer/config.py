"""Black-and-white trailer for the AnginaX Meta ad: the host's line "we only see a cardiologist on the stretcher,
that line really hit me" (split-screen clip, stacked into 9:16: Naman on top, host below).
Joined in front of ../output/main_9x16.mp4, after one second of black, by ../join.py.
"""
SOURCES = ["prepped/part1.mp4"]
WORDS = "words.json"
OUTPUT = "output/trailer_9x16.mp4"
ACCENT = "red"
END_CARD = ""
LOGO = False
MIN_PAUSE = 0.18
PAUSE_KEEP, PAUSE_KEEP_LONG = 0.20, 0.40
FRAMES = [(1.00, 1.05)]
FOCUS = (0.5, 0.5)
SDR_WHITE = 0.45
SHARPEN = 0.2
# dark cinematic black & white (same look as the blockages opener)
SDR_FILTER = "hue=s=0,curves=all='0/0 0.25/0.12 0.5/0.40 0.8/0.78 1/0.94',vignette=PI/4.5,noise=alls=9:allf=t+u"
GROUPS = []
STATEMENTS = [
    (0, 11, [("WE ONLY SEE A", "white", 3), ("CARDIOLOGIST", "white", 7), ("ON THE STRETCHER.", "accent", 9)], "plain"),
    (11, 16, [("THAT LINE", "white", 11), ("REALLY HIT ME.", "accent", 13)], "plain"),
]
CUTAWAYS = []
