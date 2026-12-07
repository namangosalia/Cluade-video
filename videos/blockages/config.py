"""Blockages (Gunjan Talks podcast, clips 1_3_1..3) -> AnginaX reel in the house style of
'anginax_why_prevention' (word-by-word captions with Anton keywords, full-screen statements, logo, Learn More),
with blockage animations made from Naman's coronary-calcium image instead of the illustrated 'flow' shots.

Sources are 16:9 multi-camera podcast clips; prep.py makes 9:16 versions with a window per camera shot that follows
the speaker and stops above the podcast's question subtitles. Order kept: host's question, then Naman's answer.
A black-and-white opener (trailer/, built separately) goes in front of this reel.
"""
SOURCES = ["prepped/part1.mp4", "prepped/part2.mp4", "prepped/part3.mp4"]
WORDS = "words.json"
OUTPUT = "output/main_9x16.mp4"
ACCENT = "red"
END_CARD = "LEARN MORE"

MIN_PAUSE = 0.18
PAUSE_KEEP, PAUSE_KEEP_LONG = 0.14, 0.26

FRAMES = [(1.00, 1.04), (1.10, 1.06), (1.04, 1.09), (1.12, 1.07), (1.06, 1.02)]
FOCUS = (0.5, 0.30)
SDR_WHITE = 0.45
SHARPEN = 0.2
CAPTION_BOTTOM = 1640
CAPTION_SHADOW = (14, 2.0, 0.7)
INTRO_LABEL = ("NAMAN GOSALIA", "Founder, AnginaX  ·  Gunjan Talks", 28, 37)

GROUPS = [
    # host
    (0, 6, "One is like [BLOCKAGES] in arteries.", "BL"),
    (6, 10, "Blood vessels get [CLOGGED.]", "BR"),
    (10, 18, "That's why blood supply doesn't reach [THE HEART,]", "B"),
    (18, 22, "and it gets [ARRESTED.]", "BL"),
    (22, 28, "Is there anything [ELSE] to it?", "BR"),
    # Naman
    (28, 37, "This is called blockages; in the medical term, [PLAQUE.]", "B"),
    (37, 45, "So plaque is nothing but little [FATTY ACIDS]", "BL"),
    (45, 55, "and some [CALCIUM] substance, and all of that gets [ACCUMULATED.]", "BR"),
    (55, 62, "It's a process called [FOAM CELL FORMATION.]", "B"),
    (85, 93, "You can live [LONGER] as well with blockages.", "BL"),
    (93, 102, "You should just know what is your [BLOOD FLOW.]", "BR"),
    (102, 111, "Right? And what kind of [LIFESTYLE] you have,", "B"),
    (111, 118, "how do you not [RUPTURE] that plaque?", "BL"),
    (119, 135, "So if you find out that you have [80%] blockage, then you'll die tomorrow? [NO.]", "BR"),
    (135, 148, "You need to be aware of not to add [MORE BLOCKAGES] to it.", "B"),
    (148, 157, "There is one [HARD PLAQUE] and one [SOFT PLAQUE.]", "BL"),
    # host / Naman
    (162, 168, "Because it can [EASILY RUPTURE.] Correct.", "BR"),
    (168, 179, "And once the blockage gets ruptured, it becomes a [CLOT.]", "B"),
    (179, 189, "And then it interferes with the [BLOOD FLOW.] Exactly.", "BL"),
    (189, 195, "All these [MACROPHAGES] cause white blood,", "BR"),
    (195, 209, "and that's when they [OXIDISE] in the plaque, and then it creates [RUPTURE.]", "B"),
    (209, 222, "And then you get [ANGINA,] or chest pain, or any kind of symptom.", "BL"),
    (222, 234, "So let's go step by step. First of all, let's discuss [BLOCKAGES.]", "BR"),
]

STATEMENTS = [
    (62, 68, [("CAN WE SURVIVE", "white", 62), ("WITH BLOCKAGES?", "white", 65), ("YES.", "accent", 67)], "plain"),
    (68, 85, [("80%", "num", 71), ("BLOCKAGE", "white", 73), ("DOESN'T MEAN", "small", 76), ("DEATH TOMORROW.", "accent", 79)], "plain"),
    (157, 162, [("SOFT PLAQUE", "white", 157), ("IS MORE DANGEROUS.", "accent", 159)], "plain"),
    (234, 241, [("BLOCKAGES KO IDENTIFY", "white", 234), ("KARNE KA TARIKA KYA HAI?", "accent", 238)], "plain"),
]

CUTAWAYS = [
    {"type": "clip", "file": "broll/plaque.mp4", "from_word": 37, "to_word": 55, "clip_start": 0.0},
    {"type": "clip", "file": "broll/rupture.mp4", "from_word": 168, "to_word": 188, "clip_start": 0.0},
    {"type": "clip", "file": "broll/cac.mp4", "from_word": 222, "to_word": 234, "clip_start": 0.0},
]
