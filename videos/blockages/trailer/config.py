"""Black-and-white opener for the blockages reel: "Can we survive with blockages? Yes." +
"Blockages ko identify karne ka tarika kya hai?" (cut from the podcast; word times set by hand from the waveform,
the Hindi line isn't transcribed reliably). Joined in front of ../output/main_9x16.mp4 by ../join.py.
"""
SOURCES = ["raw/part1.mp4"]
WORDS = "words.json"
OUTPUT = "output/trailer_9x16.mp4"
ACCENT = "red"
END_CARD = ""
MIN_PAUSE = 0.18
PAUSE_KEEP, PAUSE_KEEP_LONG = 0.20, 0.40
FRAMES = [(1.06, 1.12), (1.12, 1.18)]
FOCUS = (0.5, 0.30)
SDR_WHITE = 0.45
SHARPEN = 0.2
# dark cinematic black & white
SDR_FILTER = "hue=s=0,curves=all='0/0 0.25/0.12 0.5/0.40 0.8/0.78 1/0.94',vignette=PI/4.5,noise=alls=9:allf=t+u"
GROUPS = []
STATEMENTS = [
    (0, 6, [("CAN WE SURVIVE", "white", 0), ("WITH BLOCKAGES?", "white", 3), ("YES.", "accent", 5)], "plain"),
    (6, 14, [("BLOCKAGES KO IDENTIFY", "white", 6), ("KARNE KA TARIKA", "white", 9), ("KYA HAI?", "accent", 12)], "plain"),
]
CUTAWAYS = []
