"""Cut plan - the single source of truth for picture and score.

144 BPM at 60 fps: 1 beat = 25 frames, 1 bar = 100 frames, 18 bars = 30.000 s.
Every shot is a whole number of beats, so every cut sits on the grid the beat
is written to, and the score accents the exact frame of every cut.

Both render.py and make_beat.py import this file. Nothing here touches torch.
"""

BPM = 144.0
FPS = 60
BEAT_F = 25
BAR_F = 100                      # 4 beats
REF_S = 200 / 60.0               # the nine scene functions are authored for 200 frames
SLAM_REF_S = 50 / 60.0           # a slam card is authored for 2 beats

TOTAL_F = 1800                   # 30.000 s

# (scene, frames, options)
# hook holds two bars; the six thesis scenes take one bar each and are played at
# double speed; the drop is six bars of 2-beat stat slams; the outro holds four bars.
PLAN = [
    ("hook",         2 * BAR_F, {}),                                            # 0     bars 1-2
    ("delete",           BAR_F, {}),                                            # 200   bar 3
    ("instrument",       BAR_F, {}),                                            # 300   bar 4
    ("failure",          BAR_F, {}),                                            # 400   bar 5
    ("architecture",     BAR_F, {}),                                            # 500   bar 6
    ("detach",           BAR_F, {}),                                            # 600   bar 7
    ("workbench",        BAR_F, {}),                                            # 700   bar 8

    ("slam",       2 * BEAT_F, {"num": "304M", "label": "PARAMETERS",
                                "sub": "codegen-350m  /  5 cpu steps"}),        # 800   drop
    ("slam",       2 * BEAT_F, {"num": "89", "label": "PROBES",
                                "sub": "one shared suite"}),                    # 850
    ("slam",       2 * BEAT_F, {"num": "24", "label": "CATEGORIES",
                                "sub": "target / retention / collateral"}),      # 900
    ("slam",       2 * BEAT_F, {"num": "110", "label": "TORCH-FREE TESTS",
                                "sub": "no gpu required"}),                      # 950
    ("slam",       2 * BEAT_F, {"num": "291", "label": "GGUF TENSORS",
                                "sub": "dequantized in-app"}),                   # 1000
    ("slam",       2 * BEAT_F, {"num": "4", "label": "MODEL FORMATS",
                                "sub": "curated imports"}),                      # 1050
    ("slam",       2 * BEAT_F, {"num": "5", "label": "CPU STEPS PER EDIT",
                                "sub": "304m parameters"}),                      # 1100
    ("slam",       2 * BEAT_F, {"num": "0", "label": "BASE REWRITES",
                                "sub": "the base is never overwritten"}),        # 1150
    ("slam",       2 * BEAT_F, {"num": "1", "label": "FROZEN BASE",
                                "sub": "capabilities detach"}),                  # 1200
    ("slam",       2 * BEAT_F, {"num": ">=30pp", "label": "FORGET  /  PASS GATE",
                                "sub": "implemented, not claimed as a result"}), # 1250
    ("slam",       2 * BEAT_F, {"num": "<=10pp", "label": "RETAIN LOSS",
                                "sub": "implemented, not claimed as a result"}), # 1300
    ("slam",       2 * BEAT_F, {"num": "<=15pp", "label": "COLLATERAL",
                                "sub": "unmeasured capabilities fail"}),         # 1350

    ("outro",      4 * BAR_F, {}),                                              # 1400  bars 15-18
]


def starts():
    """Frame index where each shot begins."""
    out, acc = [], 0
    for _name, frames, _opt in PLAN:
        out.append(acc)
        acc += frames
    return out


def total():
    return sum(f for _n, f, _o in PLAN)


CUTS_F = starts()[1:]            # the frames where the picture cuts
