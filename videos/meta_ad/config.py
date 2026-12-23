"""AnginaX Meta ad (Gunjan Talks podcast, Naman_Video_7_1): "What does AnginaX do?" -> no one should reach the stage
of angina; ICU is for emergencies. Same house style as videos/blockages (9:16, word captions, statements, Learn More).
The word "death" is cut (with its "is happening," so the sentence still reads); the repeated, overlapping
"it hasn't reached that stage" exchange is cut. A black-and-white trailer (trailer/) and 1 s of black go in front (join.py).
"""
SOURCES = ["prepped/part1.mp4"]
WORDS = "words.json"
OUTPUT = "output/main_9x16.mp4"
ACCENT = "red"
END_CARD = "LEARN MORE"
LOGO = False

MIN_PAUSE = 0.18
PAUSE_KEEP, PAUSE_KEEP_LONG = 0.14, 0.26
CUT_TIMES = [(27.42, 30.02), (36.18, 36.68)]

FRAMES = [(1.00, 1.04), (1.10, 1.06), (1.04, 1.09), (1.12, 1.07), (1.06, 1.02)]
FOCUS = (0.5, 0.30)
SDR_WHITE = 0.45
SHARPEN = 0.2
CAPTION_BOTTOM = 1640
CAPTION_SHADOW = (14, 2.0, 0.7)
INTRO_LABEL = ("NAMAN GOSALIA", "Founder, AnginaX  ·  Gunjan Talks", 20, 32)

GROUPS = [
    # host
    (0, 5, "So, what does [ANGINAX] do?", "BL"),
    (5, 10, "How does it [PREVENT] it?", "BR"),
    (10, 15, "What exactly are you [DOING?]", "B"),
    (15, 20, "What [PROBLEM] are you solving?", "BL"),
    # Naman
    (20, 27, "I want to solve the problem of", "BR"),
    (27, 33, "no one should be feeling [ANGINA.]", "B"),
    (33, 41, "Okay. No one should be feeling [CHEST PAIN.]", "BL"),
    (41, 44, "And AnginaX [MEANS?]", "BR"),
    (48, 53, "No one has [CHEST PAIN.]", "B"),
    (53, 60, "We completely remove [ANGINA] from medical literature", "BL"),
    (60, 68, "that angina, no one should be [FEELING.]", "BR"),
    (68, 79, "Or no one should be reaching the [STAGE OF ANGINA.]", "B"),
    (100, 112, "If it doesn't reach, then at least", "BL"),
    (118, 128, "The instant [CARDIAC ARREST] is happening, it will stop.", "BR"),
    (128, 133, "Bypass, [SURGERIES] are not there,", "B"),
    (133, 137, "[ANGIOPLASTY] is not there,", "BL"),
    (137, 142, "how can we [PREVENT] that?", "BR"),
    (142, 156, "Of course, we are not saying you should stop your [ACUTE CARE] settings.", "B"),
    (156, 160, "That's for [EMERGENCY.] Right.", "BL"),
    (160, 165, "ICU is kept for [ACCIDENT.]", "BR"),
    (165, 171, "It should be for [EMERGENCY ONLY.]", "B"),
]

STATEMENTS = [
    (44, 48, [("ANGINA", "white", 44), ("X", "accent", 45), ("= NO CHEST PAIN.", "small", 46)], "plain"),
    (112, 118, [("50%", "num", 112), ("PEOPLE", "white", 114), ("WILL BE SAVED.", "accent", 115)], "plain"),
]
CUTAWAYS = []
