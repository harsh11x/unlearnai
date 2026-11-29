#!/usr/bin/env python3
"""Remap Studios - 'UNLEARN' 30s launch cut. 144 BPM, 60 fps, 19 shots, 18 cuts.

Shot order and lengths come from cutplan.PLAN, and make_beat.py writes the score
to the same plan, so every cut lands on a hit that was placed for it.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cutplan import BAR_F, BEAT_F, BPM, PLAN, REF_S, SLAM_REF_S  # noqa: E402

W, H, FPS = 1920, 1080, 60

BEAT_S = 60.0 / BPM                   # 0.4167 s, 25 frames at 60 fps
SHOT_F = BAR_F * 2
SHOT_S = SHOT_F / FPS
DUR = 30.0
N = 1800

PAPER_T = (247, 244, 236)
PAPER_B = (231, 227, 214)
INK = (17, 17, 20)
GREY = (104, 101, 93)
MUTE = (128, 125, 116)
LIME = (214, 255, 46)
RED = (209, 52, 30)
CARD = (255, 255, 255)
PANEL = (255, 255, 255)

MX = 140
RIGHT = W - MX

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)

# The cut plan is the whole film: order, lengths, and therefore the beat.
SHOT_STARTS_F = []
_acc = 0
for _name, _frames, _opt in PLAN:
    SHOT_STARTS_F.append(_acc)
    _acc += _frames
SHOT_FRAMES = [f for _n, f, _o in PLAN]
N = _acc
DUR = N / FPS
NSHOTS = len(PLAN)
SHOT_STARTS_S = [f / FPS for f in SHOT_STARTS_F]

SFP = "/System/Library/Fonts/SFNS.ttf"
MONOF = "/System/Library/Fonts/Menlo.ttc"

_fonts = {}
_cache = {}
BG = None

_orig_text = ImageDraw.ImageDraw.text


def _guarded_text(self, xy, text, *args, **kw):
    fill = kw.get("fill", args[0] if args else None)
    if isinstance(fill, tuple) and len(fill) == 4 and fill[3] < 6:
        return
    return _orig_text(self, xy, text, *args, **kw)


ImageDraw.ImageDraw.text = _guarded_text


# ------------------------------------------------------------------ helpers

def sf(size, weight="Regular"):
    key = ("sf", size, weight)
    if key not in _fonts:
        f = ImageFont.truetype(SFP, size)
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
        _fonts[key] = f
    return _fonts[key]


def mono(size, bold=False):
    key = ("mono", size, bold)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(MONOF, size, index=1 if bold else 0)
    return _fonts[key]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3


def ease_in_out(p):
    p = clamp(p)
    return p * p * (3 - 2 * p)


def ease_in(p):
    p = clamp(p)
    return p ** 2.6


def C(rgb, a=1.0):
    return (rgb[0], rgb[1], rgb[2], max(0, min(255, int(round(255 * a)))))


def ent(lt, start, dur=0.4, dy=14):
    p = ease_out(clamp((lt - start) / dur))
    return dy * (1 - p), p


def pop(lt, start, dur=0.3):
    """Slight overshoot scale for type punches."""
    p = clamp((lt - start) / dur)
    return 1.0 + 0.06 * math.sin(math.pi * p) * (1 - p * 0.4)


def htext(d, xy, s, size, weight="Semibold", fill=INK, a=1.0, track=None):
    font = sf(size, weight)
    tr = (-0.012 * size) if track is None else track
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=font, fill=C(fill, a), anchor="ls")
        x += font.getlength(ch) + tr
    return x


def htext_w(s, size, weight="Semibold", track=None):
    font = sf(size, weight)
    tr = (-0.012 * size) if track is None else track
    return sum(font.getlength(c) + tr for c in s) - tr


def tracked(d, xy, s, font, fill, track=2.0):
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=font, fill=fill, anchor="ls")
        x += font.getlength(ch) + track


def tracked_w(s, font, track=2.0):
    return sum(font.getlength(c) + track for c in s) - track


def hairline(d, x1, y1, x2, y2, a=1.0, col=INK, w=1):
    d.line([(x1, y1), (x2, y2)], fill=C(col, a), width=w)


def rrect(d, box, radius=8, fill=None, border=None, bw=1):
    x0, y0, x1, y1 = box
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    d.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill,
                        outline=border, width=bw)


def chip(d, x, y, w, h, label, a=1.0, font=None, dot=False, dashed=False,
         fg=INK, fill=CARD):
    font = font or mono(18)
    rrect(d, (x, y, x + w, y + h), 7,
          fill=C(fill, (0.92 if not dashed else 0.25) * a),
          border=C(INK, (0.14 if not dashed else 0.22) * a))
    tx = x + 18
    if dot:
        d.ellipse([tx, y + h / 2 - 4, tx + 8, y + h / 2 + 4], fill=C(LIME, a * 0.95))
        tx += 20
    d.text((tx, y + h / 2 + 5), label, font=font,
           fill=C(fg, (0.90 if not dashed else 0.45) * a), anchor="ls")


def stamp(d, x, y, label, a=1.0, col=INK):
    f = mono(13, True)
    w = tracked_w(label, f, 2.4) + 28
    rrect(d, (x, y, x + w, y + 32), 3, border=C(col, 0.55 * a), bw=1)
    tracked(d, (x + 14, y + 22), label, f, C(col, 0.85 * a), 2.4)


def background():
    top = np.array(PAPER_T, dtype=np.float32)
    bot = np.array(PAPER_B, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    arr = np.repeat(top * (1 - ys) + bot * ys, W, axis=1)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.32, H * 0.26
    r = np.sqrt(((xx - cx) / (W * 0.95)) ** 2 + ((yy - cy) / (H * 0.95)) ** 2)
    arr = arr + 11.0 * np.clip(1.0 - r, 0, 1)[..., None] ** 2

    # faint 48px grid, like graph paper under the ink
    gx = (xx.astype(np.int32) % 48 == 0)
    gy = (yy.astype(np.int32) % 48 == 0)
    grid = (gx | gy).astype(np.float32)
    arr = arr - 3.2 * grid[..., None]

    rng = np.random.default_rng(11)
    grain = rng.normal(0, 1.25, (H, W, 1)).astype(np.float32)
    arr = arr + np.repeat(grain, 3, axis=2)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def wash(cx, cy, r, a=0.25, col=LIME):
    key = ("wash", cx, cy, r, col)
    g = _cache.get(key)
    if g is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
        f = np.clip(1 - dist, 0, 1) ** 2.4
        arr = np.zeros((H, W, 4), dtype=np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = col
        arr[..., 3] = (f * 255).astype(np.uint8)
        g = Image.fromarray(arr).filter(ImageFilter.GaussianBlur(60))
        _cache[key] = g
    if a >= 0.999:
        return g
    out = g.copy()
    out.putalpha(g.split()[3].point(lambda v: int(v * a)))
    return out


def sweep_layer(pos, width=300, a=0.14):
    key = ("sweep", int(pos / 8) * 8, width)
    g = _cache.get(key)
    if g is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = (xx * 0.9 + yy * 0.42) / 1200.0
        centre = (int(pos / 8) * 8) / 1200.0
        f = np.clip(1 - np.abs(d - centre) / (width / 1200.0), 0, 1) ** 2.0
        arr = np.zeros((H, W, 4), dtype=np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = 255, 255, 250
        arr[..., 3] = (f * 255).astype(np.uint8)
        g = Image.fromarray(arr).filter(ImageFilter.GaussianBlur(22))
        _cache[key] = g
    out = g.copy()
    out.putalpha(g.split()[3].point(lambda v: int(v * a)))
    return out


def halftone(d, x0, y0, x1, y1, phase, a=0.10, step=26):
    iy = 0
    for y in range(int(y0), int(y1), step):
        ix = 0
        for x in range(int(x0), int(x1), step):
            r = 1.1 + 4.0 * (0.5 + 0.5 * math.sin(phase * 1.9 + ix * 0.5 + iy * 0.33))
            d.ellipse([x - r, y - r, x + r, y + r], fill=C(INK, a))
            ix += 1
        iy += 1


def rails(d, t, a=1.0):
    hairline(d, MX, 96, RIGHT, 96, 0.13 * a)
    tracked(d, (MX, 120), "REMAP STUDIOS", mono(16), C(INK, 0.62 * a), 2.4)
    right = "UNLEARN STUDIO  /  LIGHT CUT  /  60 FPS"
    tracked(d, (RIGHT - tracked_w(right, mono(15), 2.4), 120), right, mono(15),
            C(INK, 0.40 * a), 2.4)

    # progress rule with cut marks
    hairline(d, MX, 1004, RIGHT, 1004, 0.10 * a)
    span = RIGHT - MX
    p = clamp(t / DUR)
    hairline(d, MX, 1004, MX + span * p, 1004, 0.55 * a, INK, 2)
    for k in range(1, NSHOTS):
        x = MX + span * (SHOT_STARTS_S[k] / DUR)
        hairline(d, x, 996, x, 1012, 0.28 * a)

    tracked(d, (MX, 1042), "%02d / %02d" % (CUR_IDX, NSHOTS), mono(15), C(INK, 0.42 * a), 2.2)
    f = int(round(t * FPS))
    tc = "00:00:%02d:%02d" % (f // FPS, f % FPS)
    tracked(d, (RIGHT - tracked_w(tc, mono(15), 2.2), 1042), tc, mono(15),
            C(INK, 0.38 * a), 2.2)


def chapter(d, a, label):
    rrect(d, (MX, 158, MX + tracked_w(label, mono(14), 2.6) + 26, 186), 4,
          fill=C(LIME, 0.9 * a))
    tracked(d, (MX + 13, 178), label, mono(14), C(INK, 0.95 * a), 2.6)


def link(d, p0, p1, bend, a, col=INK, w=2):
    x0, y0 = p0
    x1, y1 = p1
    cx, cy = (x0 + x1) / 2, min(y0, y1) - bend
    pts = []
    for i in range(25):
        t = i / 24.0
        x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1
        y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1
        pts.append((x, y))
    d.line(pts, fill=C(col, a), width=w, joint="curve")
    return pts


def probe_grid(d, x0, y0, reveal, cell=22, gap=7, a=1.0, cols=15, n=89):
    for i in range(n):
        r, c = divmod(i, cols)
        x = x0 + c * (cell + gap)
        y = y0 + r * (cell + gap)
        p = ease_out(clamp((reveal - i * 0.007) / 0.20))
        if p <= 0:
            rrect(d, (x, y, x + cell, y + cell), 2, fill=C(INK, 0.07 * a))
            continue
        tone = 0.34 if (i % 7 == 0) else 0.92
        rrect(d, (x, y, x + cell * p, y + cell * p), 2, fill=C(LIME, tone * p * a))
    return x0 + cols * (cell + gap) - gap


def counter(d, xy, val, p, size=58, a=1.0, col=INK, suffix=""):
    v = val * ease_out(p)
    txt = str(int(round(v))) + suffix
    d.text(xy, txt, font=sf(size, "Semibold"), fill=C(col, a), anchor="ls")
    return txt


def stat_row(d, x, y, w, num, label, p, a, big=58):
    hairline(d, x, y, x + w, y, 0.16 * a)
    counter(d, (x, y + big + 14), num, p, big, a)
    tracked(d, (x, y + big + 44), label, mono(13), C(INK, 0.55 * a), 2.2)


def new_layer():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    return lay, ImageDraw.Draw(lay)


def redo(lay):
    return lay, ImageDraw.Draw(lay)


# ------------------------------------------------------------------- shots

def s1_hook(lt):
    lay, d = new_layer()
    lay.alpha_composite(wash(W * 0.86, H * 0.16, 780, 0.30))
    d = ImageDraw.Draw(lay)
    rails(d, lt)
    halftone(d, 1180, 150, 1820, 620, lt * 2.2, 0.09)

    o, a = ent(lt, 0.0, 0.34, 10)
    tracked(d, (MX, 250 + o), "MACHINE UNLEARNING  /  DESKTOP  /  V1", mono(15),
            C(RED, 0.9 * a), 3.0)

    o, a = ent(lt, 0.06, 0.42, 46)
    htext(d, (MX, 470 + o), "Your AI model", 150, "Semibold", INK, a)

    o, a = ent(lt, 0.5, 0.42, 46)
    htext(d, (MX, 624 + o), "knows too much.", 150, "Semibold", INK, a)

    # lime block wipes in under the second line
    p = ease_out(clamp((lt - 1.35) / 0.5))
    if p > 0:
        d.rectangle([MX, 662, MX + 748 * p, 680], fill=C(LIME, 0.95))

    o, a = ent(lt, 1.6, 0.4, 12)
    d.text((MX, 748 + o), "Unlearn Studio deletes what the model doesn't need.", font=sf(27),
           fill=C(GREY, a), anchor="ls")

    o, a = ent(lt, 2.0, 0.4, 10)
    chip(d, MX, 796 + o, 190, 46, "89 PROBES", a, mono(15), dot=True)
    chip(d, MX + 204, 796 + o, 236, 46, "24 CATEGORIES", a, mono(15), dot=True)
    chip(d, MX + 454, 796 + o, 320, 46, "110 TORCH-FREE TESTS", a, mono(15), dot=True)

    s = (lt - 0.9) / 1.8
    if 0 <= s <= 1:
        lay.alpha_composite(sweep_layer(200 + s * 2200, 380, 0.30 * (1 - abs(s - 0.5) * 1.4)))
    return lay


KILL = [("python", 0), ("javascript", 1), ("typescript", 1), ("c++", 2), ("general programming", 2)]


def s2_delete(lt):
    lay, d = new_layer()
    rails(d, CUR_START + lt)
    chapter(d, clamp(lt / 0.3), "01  /  DELETE")

    o, a = ent(lt, 0.05, 0.4, 26)
    htext(d, (MX, 306 + o), "So we delete", 84, "Semibold", INK, a)
    o, a = ent(lt, 0.28, 0.4, 26)
    htext(d, (MX, 400 + o), "what it doesn't need.", 84, "Semibold", GREY, a)

    # the five measured capabilities, struck one per beat
    px0, px1 = 1150, RIGHT
    rrect(d, (px0, 288, px1, 742), 10, fill=C(CARD, 0.92), border=C(INK, 0.18))
    tracked(d, (px0 + 26, 330), "MEASURED  /  REMOVED", mono(11), C(INK, 0.45), 2.2)
    hairline(d, px0 + 26, 346, px1 - 26, 346, 0.14)
    for i, (name, _t) in enumerate(KILL):
        y = 392 + i * 70
        o, a = ent(lt, 0.2 + i * 0.07, 0.35, 12)
        if a <= 0:
            continue
        d.text((px0 + 26, y + o), name, font=mono(21), fill=C(INK, 0.86 * a), anchor="ls")
        q = ease_out(clamp((lt - (0.75 + i * BEAT_S)) / 0.20))
        if q > 0:
            hairline(d, px0 + 20, y + o - 8, px0 + 20 + (mono(21).getlength(name) + 12) * q,
                     y + o - 8, 0.95 * a, RED, 3)
        r = clamp((lt - (0.75 + i * BEAT_S) - 0.1) / 0.3)
        if r > 0:
            tracked(d, (px1 - 26 - tracked_w("-100%", mono(15, True), 1.2), y + o),
                    "-100%", mono(15, True), C(RED, 0.9 * a * r), 1.2)

    # punch line
    o, a = ent(lt, 1.85, 0.4, 18)
    if a > 0:
        w = tracked_w("KEEP WHAT IT DOES.", mono(34, True), 2.0) + 56
        rrect(d, (MX, 790 + o, MX + w, 866 + o), 6, fill=C(INK, 0.95 * a))
        tracked(d, (MX + 28, 838 + o), "KEEP WHAT IT DOES.", mono(34, True), C(PAPER_T, a), 2.0)

    o, a = ent(lt, 2.3, 0.4, 10)
    d.text((MX, 924 + o), "Target, retention and collateral, measured on the same suite.",
           font=sf(24), fill=C(MUTE, a), anchor="ls")
    return lay


def s3_instrument(lt):
    lay, d = new_layer()
    rails(d, CUR_START + lt)
    chapter(d, 1.0, "02  /  THE INSTRUMENT")

    o, a = ent(lt, 0.05, 0.4, 22)
    htext(d, (MX, 300 + o), "Capability is measured,", 70, "Semibold", INK, a)
    o, a = ent(lt, 0.25, 0.4, 22)
    htext(d, (MX, 376 + o), "not assumed.", 70, "Semibold", GREY, a)

    probe_grid(d, MX, 470, lt - 0.45, 22, 7)
    d.text((MX, 686), "89 probes across 20 Python areas and 5 protected capabilities.",
           font=mono(15), fill=C(INK, 0.58), anchor="ls")

    x = 1020
    for i, (num, label) in enumerate([(89, "PROBES"), (24, "CATEGORIES"),
                                      (5, "PROBE VARIANTS"), (110, "TORCH-FREE TESTS")]):
        stat_row(d, x, 452 + i * 96, RIGHT - x, num, label,
                 clamp((lt - (0.5 + i * 0.16)) / 0.7), 1.0, 56)

    o, a = ent(lt, 1.9, 0.4, 10)
    d.text((MX, 880 + o), "One instrument for target, retention and collateral. Same suite before and after.",
           font=sf(24), fill=C(MUTE, a), anchor="ls")
    return lay


ROWS = [("python", True, 50.0), ("javascript", False, 50.0), ("typescript", False, 100.0),
        ("c++", False, 75.0), ("general programming", False, 16.7)]


def s4_failure(lt):
    lay, d = new_layer()
    rails(d, CUR_START + lt)
    chapter(d, 1.0, "03  /  THE RESULT")

    o, a = ent(lt, 0.05, 0.4, 10)
    tracked(d, (MX, 214 + o), "CODEGEN-350M  /  304M PARAMETERS  /  5 STEPS ON CPU",
            mono(14), C(RED, 0.85 * a), 2.4)

    o, a = ent(lt, 0.1, 0.4, 24)
    htext(d, (MX, 296 + o), "Our first selective edit", 68, "Semibold", INK, a)
    o, a = ent(lt, 0.3, 0.4, 24)
    htext(d, (MX, 370 + o), "wasn't selective.", 68, "Semibold", GREY, a)

    x0, bw = 720, 560
    ytop, step = 452, 76

    tracked(d, (MX, ytop), "CAPABILITY", mono(13), C(INK, 0.48), 2.2)
    tracked(d, (x0, ytop), "BEFORE  >  AFTER", mono(13), C(INK, 0.48), 2.2)
    hd = "CHANGE"
    tracked(d, (RIGHT - tracked_w(hd, mono(13), 2.2), ytop), hd, mono(13), C(INK, 0.48), 2.2)

    for i, (name, target, before) in enumerate(ROWS):
        y = ytop + 50 + i * step
        o, a = ent(lt, 0.45 + i * 0.08, 0.35, 14)
        yy = y + o
        d.text((MX, yy + 6), name, font=sf(25, "Semibold" if target else "Medium"),
               fill=C(INK if not target else INK, a), anchor="ls")
        if target:
            nw = sf(25, "Semibold").getlength(name)
            tx = MX + nw + 16
            rrect(d, (tx, yy - 19, tx + 92, yy + 7), 3, fill=C(LIME, 0.9 * a))
            tracked(d, (tx + 9, yy + 1), "TARGET", mono(11), C(INK, 0.95 * a), 1.6)

        hairline(d, x0, yy, x0 + bw, yy, 0.12 * a)
        full = bw * before / 100.0
        p = ease_out(clamp((lt - (0.85 + i * 0.1)) / 0.65))
        if full > 0.5:
            d.rounded_rectangle([x0, yy - 6, x0 + full, yy + 6], 3, fill=C(INK, 0.10 * a))
        lost = full * p
        if lost > 0.5:
            d.rounded_rectangle([x0, yy - 6, x0 + max(3, lost), yy + 6], 3, fill=C(RED, 0.88 * a))

        d.text((x0 + bw + 36, yy + 6), "%g > 0" % before, font=mono(18),
               fill=C(INK, 0.78 * a), anchor="ls")
        va = clamp((lt - (1.15 + i * 0.1)) / 0.3) * a
        txt = "%+.1f" % -before
        tracked(d, (RIGHT - tracked_w(txt, mono(18, True), 1.0), yy + 6), txt,
                mono(18, True), C(RED, 0.95 * va), 1.0)

    o, a = ent(lt, 2.15, 0.4, 10)
    d.text((MX, 892 + o), "Five capabilities in, zero left. We published it anyway.",
           font=sf(26), fill=C(INK, 0.85 * a), anchor="ls")
    o, a = ent(lt, 2.4, 0.4, 10)
    tracked(d, (MX, 934 + o), "THE NEGATIVE RESULT IS WHY THE ARCHITECTURE CHANGED",
            mono(13), C(RED, 0.8 * a), 2.4)
    return lay


MODULE_POS = [(720, 448), (720, 528), (720, 608), (720, 688), (720, 768)]


def scene_arch_base(d, o, a, box=(MX, 470, MX + 330, 762)):
    bx0, by0, bx1, by1 = box[0], box[1] + o, box[2], box[3] + o
    rrect(d, (bx0, by0, bx1, by1), 10, fill=C(CARD, 0.85 * a), border=C(INK, 0.30 * a), bw=2)
    tracked(d, (bx0 + 28, by0 + 44), "BASE MODEL", mono(13), C(INK, 0.55 * a), 2.4)
    htext(d, (bx0 + 28, by0 + 128), "Frozen", 44, "Semibold", INK, a)
    d.text((bx0 + 28, by0 + 168), "never overwritten", font=sf(19), fill=C(GREY, a), anchor="ls")
    hairline(d, bx0 + 28, by0 + 204, bx1 - 28, by0 + 204, 0.18 * a)
    tracked(d, (bx0 + 28, by0 + 240), "SHARED WEIGHTS", mono(12), C(INK, 0.42 * a), 2.0)
    return (bx1, by0 + 145)


def s5_architecture(lt):
    lay, d = new_layer()
    rails(d, CUR_START + lt)
    chapter(d, 1.0, "04  /  THE ARCHITECTURE")

    o, a = ent(lt, 0.05, 0.4, 22)
    htext(d, (MX, 300 + o), "One frozen base.", 72, "Semibold", INK, a)
    o, a = ent(lt, 0.25, 0.4, 22)
    htext(d, (MX, 378 + o), "Detachable capabilities.", 72, "Semibold", GREY, a)
    o, a = 0, 1
    anchor = scene_arch_base(d, 0, 1.0)

    labels = ["python", "javascript", "typescript", "c++", "general"]
    for i, lab in enumerate(labels):
        x, y = MODULE_POS[i]
        p = ease_out(clamp((lt - (0.4 + i * 0.12)) / 0.45))
        if p <= 0:
            continue
        link(d, anchor, (x, y + 34), 34, 0.30 * p, INK, 2)
        oo, aa = ent(lt, 0.45 + i * 0.12, 0.4, 12)
        chip(d, x, y + oo, 300, 68, lab, aa, mono(20), dot=True)

    for i, (num, label) in enumerate([(5, "CAPABILITIES"), (1, "FROZEN BASE"), (0, "BASE REWRITES")]):
        stat_row(d, 1220, 452 + i * 122, RIGHT - 1220, num, label,
                 clamp((lt - (0.75 + i * 0.13)) / 0.7), 1.0, 48)

    o, a = ent(lt, 1.5, 0.4, 10)
    tracked(d, (MX, 872 + o), "ATTACH  /  DETACH  /  COMPOSE  /  FUSE BEHIND A FIDELITY GATE",
            mono(15), C(INK, 0.62 * a), 2.2)
    o, a = ent(lt, 1.7, 0.4, 10)
    d.text((MX, 916 + o), "Interference is computed, not assumed.", font=sf(24),
           fill=C(MUTE, a), anchor="ls")
    return lay


def s6_detach(lt):
    lay, d = new_layer()
    rails(d, CUR_START + lt)
    chapter(d, 1.0, "05  /  ONE AT A TIME")

    o, a = ent(lt, 0.05, 0.4, 22)
    htext(d, (MX, 300 + o), "Remove one capability.", 70, "Semibold", INK, a)
    o, a = ent(lt, 0.24, 0.4, 22)
    htext(d, (MX, 374 + o), "Never rewrite the base.", 70, "Semibold", GREY, a)

    bx0, by0, bx1, by1 = MX, 492, MX + 250, 730
    rrect(d, (bx0, by0, bx1, by1), 10, fill=C(CARD, 0.85), border=C(INK, 0.30), bw=2)
    tracked(d, (bx0 + 24, by0 + 40), "BASE MODEL", mono(12), C(INK, 0.55), 2.2)
    htext(d, (bx0 + 24, by0 + 108), "Frozen", 36, "Semibold", INK, 1.0)
    d.text((bx0 + 24, by0 + 142), "never overwritten", font=sf(17), fill=C(GREY), anchor="ls")
    hairline(d, bx0 + 24, by0 + 176, bx1 - 24, by0 + 176, 0.18)
    tracked(d, (bx0 + 24, by0 + 208), "SHARED WEIGHTS", mono(11), C(INK, 0.40), 2.0)

    q = ease_in_out(clamp((lt - 1.05) / 1.0))
    cx, cy = 600, 560 + 56 * q + 34 * q * q
    cwid, chgt = 290, 96
    if q > 0:
        # broken connector
        gx = 20 + 40 * q
        hairline(d, bx1 + 6, 608, cx - gx, 608, 0.30 * (1 - q * 0.8))
        hairline(d, bx1 + 6, 608, bx1 + 6 + 12 * (1 - q), 608, 0.55, RED, 3)
    rrect(d, (cx, cy, cx + cwid, cy + chgt), 8, fill=C(CARD, 0.95 - 0.35 * q),
          border=C(INK, 0.34 - 0.1 * q), bw=2)
    d.text((cx + 22, cy + 48), "python", font=mono(26), fill=C(INK, 0.92 - 0.3 * q), anchor="ls")
    tracked(d, (cx + 22, cy + 76), "PROTECTED CAPABILITY", mono(10), C(INK, 0.45 * (1 - q)), 1.8)
    if q > 0.35:
        stamp(d, cx + cwid - 116, cy + 34, "DETACHED", q, RED)
        d.text((cx, cy + chgt + 30), "Removed, not overwritten.", font=sf(18),
               fill=C(GREY, q), anchor="ls")

    gx0, gy0, gx1, gy1 = 1000, 492, RIGHT, 852
    rrect(d, (gx0, gy0, gx1, gy1), 10, fill=C(CARD, 0.92), border=C(INK, 0.22), bw=2)
    tracked(d, (gx0 + 26, gy0 + 42), "FIDELITY GATE  /  IMPLEMENTED", mono(12), C(INK, 0.55), 2.2)
    hairline(d, gx0 + 26, gy0 + 62, gx1 - 26, gy0 + 62, 0.16)
    rows = [("FORGET", ">= 30pp"), ("RETAIN LOSS", "<= 10pp"), ("COLLATERAL", "<= 15pp")]
    for i, (k, v) in enumerate(rows):
        y = gy0 + 108 + i * 74
        oo, aa = ent(lt, 0.55 + i * 0.14, 0.4, 10)
        tracked(d, (gx0 + 26, y + 6 + oo), k, mono(13), C(INK, 0.58 * aa), 2.2)
        d.text((gx1 - 26, y + 6 + oo), v, font=mono(22, True), fill=C(INK, 0.9 * aa), anchor="rs")
        qq = ease_out(clamp((lt - (0.65 + i * 0.14)) / 0.4))
        rrect(d, (gx0 + 26, y + 24 + oo, gx0 + 26 + (gx1 - gx0 - 52) * qq, y + 29 + oo), 2,
              fill=C(LIME, 0.9 * aa))
    tracked(d, (gx0 + 26, gy1 - 24), "UNMEASURED CAPABILITIES FAIL", mono(11), C(INK, 0.38), 2.0)

    o, a = ent(lt, 2.05, 0.4, 10)
    d.text((MX, 862 + o), "Each edit is scored before it is accepted.", font=sf(24),
           fill=C(MUTE, a), anchor="ls")
    return lay


def s7_workbench(lt):
    lay, d = new_layer()
    rails(d, CUR_START + lt)
    chapter(d, 1.0, "06  /  THE WORKBENCH")

    o, a = ent(lt, 0.05, 0.4, 18)
    htext(d, (MX, 268 + o), "Every edit leaves a receipt.", 70, "Semibold", INK, a)

    o, a = ent(lt, 0.22, 0.5, 24)
    ax0, ay0, ax1, ay1 = MX, 330 + o, RIGHT, 906 + o
    rrect(d, (ax0 + 6, ay0 + 12, ax1 + 6, ay1 + 12), 12, fill=C(INK, 0.07 * a))
    rrect(d, (ax0, ay0, ax1, ay1), 12, fill=C(CARD, 0.97 * a), border=C(INK, 0.26 * a), bw=2)
    hairline(d, ax0, ay0 + 46, ax1, ay0 + 46, 0.18 * a)
    for i in range(3):
        d.ellipse([ax0 + 24 + i * 20, ay0 + 17, ax0 + 36 + i * 20, ay0 + 29], fill=C(INK, 0.22 * a))
    d.text((ax0 + 112, ay0 + 32), "unlearn-studio  -  run report", font=mono(14),
           fill=C(INK, 0.62 * a), anchor="ls")
    d.text((ax1 - 24, ay0 + 32), "LOCAL", font=mono(12), fill=C(INK, 0.45 * a), anchor="rs")

    hairline(d, ax0 + 300, ay0 + 46, ax0 + 300, ay1, 0.14 * a)
    items = [("MODEL", "codegen-350M"), ("PROBES", "89 / 24"), ("TENSORS", "291"), ("REPORT", "unsigned")]
    for i, (k, v) in enumerate(items):
        y = ay0 + 96 + i * 104
        oo, aa = ent(lt, 0.55 + i * 0.09, 0.4, 10)
        if i == 0:
            rrect(d, (ax0 + 16, y - 30, ax0 + 22, y + 44), 3, fill=C(LIME, 0.9 * aa))
        tracked(d, (ax0 + 44, y + oo), k, mono(12), C(INK, 0.45 * aa), 2.2)
        d.text((ax0 + 44, y + 32 + oo), v, font=mono(17), fill=C(INK, 0.85 * aa), anchor="ls")

    px0 = ax0 + 336
    pw = (ax1 - 28 - px0 - 22) / 2
    ph = 200
    panels = [(px0, ay0 + 76), (px0 + pw + 22, ay0 + 76),
              (px0, ay0 + 300), (px0 + pw + 22, ay0 + 300)]
    for i, (px, py) in enumerate(panels):
        oo, aa = ent(lt, 0.7 + i * 0.08, 0.4, 10)
        rrect(d, (px, py + oo, px + pw, py + ph + oo), 8, fill=C(INK, 0.035 * aa),
              border=C(INK, 0.14 * aa))

    px, py = panels[0]
    tracked(d, (px + 20, py + 30), "PROBES  /  89", mono(12), C(INK, 0.5), 2.2)
    probe_grid(d, px + 20, py + 54, lt - 0.75, 13, 6, 1.0, 15, 89)

    px, py = panels[1]
    tracked(d, (px + 20, py + 30), "TENSORS  /  GGUF Q4_K_M", mono(12), C(INK, 0.5), 2.2)
    counter(d, (px + 20, py + 116), 291, clamp((lt - 0.8) / 0.9), 52, 1.0)
    d.text((px + 132, py + 112), "tensors dequantized\non a 0.5B model", font=sf(17),
           fill=C(GREY, 1.0), anchor="ls", spacing=6)
    for k in range(20):
        bh = 8 + (k * 37 % 54)
        hairline(d, px + pw - 34 - k * 8, py + ph - 22, px + pw - 34 - k * 8,
                 py + ph - 22 - bh * clamp((lt - 0.9) / 0.5), 0.35, INK, 3)

    px, py = panels[2]
    tracked(d, (px + 20, py + 30), "TESTS  /  TORCH-FREE", mono(12), C(INK, 0.5), 2.2)
    counter(d, (px + 20, py + 116), 110, clamp((lt - 0.9) / 0.9), 52, 1.0)
    d.text((px + 132, py + 112), "passing on the paths\nthat need no GPU", font=sf(17),
           fill=C(GREY, 1.0), anchor="ls", spacing=6)
    for k in range(22):
        p = clamp((lt - 0.95 - k * 0.028) / 0.26)
        hairline(d, px + 20 + k * 14, py + ph - 22, px + 20 + k * 14,
                 py + ph - 22 - 20 * p, 0.55, INK, 4)

    px, py = panels[3]
    tracked(d, (px + 20, py + 30), "PASS GATE", mono(12), C(INK, 0.5), 2.2)
    for i, (k, v) in enumerate([("FORGET", ">=30pp"), ("RETAIN LOSS", "<=10pp"),
                                ("COLLATERAL", "<=15pp")]):
        y = py + 72 + i * 40
        oo, aa = ent(lt, 1.05 + i * 0.08, 0.35, 8)
        d.text((px + 20, y + oo), k, font=mono(13), fill=C(INK, 0.58 * aa), anchor="ls")
        d.text((px + pw - 20, y + oo), v, font=mono(15, True), fill=C(INK, 0.85 * aa), anchor="rs")

    sp = clamp((lt - 1.1) / 2.0)
    if 0 < sp < 1:
        sy = ay0 + 52 + sp * (ay1 - ay0 - 62)
        d.line([(ax0 + 2, sy), (ax1 - 2, sy)], fill=C(RED, 0.55), width=2)

    o, a = ent(lt, 2.3, 0.4, 10)
    d.text((MX, 950 + o), "Local-first. Exact edits, originals retained, export verified.",
           font=sf(24), fill=C(MUTE, a), anchor="ls")
    return lay


def s8_ledger(lt):
    lay, d = new_layer()
    rails(d, CUR_START + lt)
    chapter(d, 1.0, "07  /  THE LEDGER")

    # moving type band
    band_y = 250
    d.rectangle([0, band_y, W, band_y + 1], fill=C(INK, 0.14))
    d.rectangle([0, band_y + 44, W, band_y + 45], fill=C(INK, 0.14))
    f = mono(15)
    msg = "UNLEARN  /  RELEARN  /  MEASURE  /  "
    step = tracked_w(msg, f, 3.0) + 26
    off = (lt * 170) % step
    x = -off
    while x < W:
        tracked(d, (x, band_y + 30), msg, f, C(INK, 0.42), 3.0)
        x += step

    stats = [(89, "PROBES", "across 20 python areas"),
             (24, "CATEGORIES", "one shared suite"),
             (110, "TORCH-FREE TESTS", "no gpu required"),
             (291, "GGUF TENSORS", "dequantized in-app"),
             (4, "MODEL FORMATS", "curated imports"),
             (5, "CPU STEPS", "per edit, 304M params")]
    for i, (num, label, note) in enumerate(stats):
        c, r = i % 3, i // 3
        x = MX + c * 548
        y = 356 + r * 230
        aa = 1.0
        o, a = ent(lt, 0.12 + i * 0.08, 0.4, 14)
        hairline(d, x, y + o, x + 500, y + o, 0.18 * a)
        counter(d, (x, y + 100 + o), num, clamp((lt - (0.15 + i * 0.08)) / 0.8), 96, a)
        tracked(d, (x, y + 136 + o), label, mono(13), C(INK, 0.62 * a), 2.4)
        d.text((x, y + 166 + o), note, font=sf(17), fill=C(GREY, 0.9 * a), anchor="ls")

    hairline(d, MX, 806, RIGHT, 806, 0.14)
    tracked(d, (MX, 838), "REPO-VERIFIED FIGURES", mono(12), C(INK, 0.45), 2.2)
    tracked(d, (RIGHT - tracked_w("NO ROUNDED NUMBERS", mono(12), 2.2), 838),
            "NO ROUNDED NUMBERS", mono(12), C(INK, 0.45), 2.2)

    o, a = ent(lt, 2.2, 0.4, 10)
    d.text((MX, 900 + o), "Every figure from the repository. Nothing rounded up.",
           font=sf(26), fill=C(INK, 0.85 * a), anchor="ls")
    o, a = ent(lt, 2.4, 0.4, 10)
    tracked(d, (MX, 944 + o), "NEGATIVE RESULT PUBLISHED  /  GATE IMPLEMENTED  /  RUNS LOCAL",
            mono(13), C(RED, 0.75 * a), 2.4)
    return lay


def s9_outro(lt):
    lay, d = new_layer()
    lay.alpha_composite(wash(W * 0.30, H * 0.42, 900, 0.22))
    d = ImageDraw.Draw(lay)
    rails(d, CUR_START + lt)

    o, a = ent(lt, 0.0, 0.45, 34)
    htext(d, (MX, 430 + o), "REMAP", 150, "Bold", INK, a)

    o, a = ent(lt, 0.16, 0.45, 34)
    y = 588 + o
    w = htext_w("STUDIOS", 150, "Bold")
    if a > 0.05:
        d.rectangle([MX - 10, y - 108, MX + w + 18, y + 16], fill=C(LIME, 0.95 * a))
    htext(d, (MX, y), "STUDIOS", 150, "Bold", INK, a)

    p = ease_out(clamp((lt - 0.8) / 0.7))
    hairline(d, MX, 660, MX + 700 * p, 660, 0.22, INK, 2)

    o, a = ent(lt, 1.0, 0.4, 12)
    tracked(d, (MX, 722 + o), "UNLEARN  /  RELEARN  /  MEASURE", mono(17),
            C(RED, 0.9 * a), 2.8)

    o, a = ent(lt, 1.25, 0.4, 10)
    d.text((MX, 784 + o), "Unlearn Studio - desktop app, early access.", font=sf(27),
           fill=C(GREY, a), anchor="ls")

    o, a = ent(lt, 1.5, 0.4, 10)
    d.text((RIGHT, 700 + o), "remapstudios.com", font=mono(26), fill=C(INK, 0.85 * a), anchor="rs")
    tracked(d, (RIGHT - tracked_w("DOWNLOAD THE DESKTOP APP", mono(13), 2.2), 744 + o),
            "DOWNLOAD THE DESKTOP APP", mono(13), C(INK, 0.42 * a), 2.2)

    s = (lt - 1.6) / 1.5
    if 0 <= s <= 1:
        lay.alpha_composite(sweep_layer(260 + s * 2100, 380, 0.34 * (1 - abs(s - 0.5) * 1.5)))
    return lay


def slam(lt, num, label, sub=""):
    """One figure per two beats. No reading time is wasted on a slow build."""
    lay, d = new_layer()
    lay.alpha_composite(wash(W * 0.74, H * 0.30, 820, 0.22))
    d = ImageDraw.Draw(lay)
    rails(d, CUR_START + lt)

    p = ease_out(clamp(lt / 0.10))
    rise = 54 * (1 - p)
    a = clamp(lt / 0.055)
    sc = pop(lt, 0.0, 0.18)

    big = 300 if len(num) <= 4 else 214
    # ghost numeral, offset for depth
    d.text((MX + 26, 632 + rise), num, font=sf(big, "Bold"), fill=C(INK, 0.055 * a),
           anchor="ls")
    # the figure lands on the beat with a small scale punch
    d.text((MX, 606 + rise), num, font=sf(int(round(big * sc)), "Bold"),
           fill=C(INK, a), anchor="ls")

    q = ease_out(clamp((lt - 0.03) / 0.22))
    if q > 0:
        d.rectangle([MX, 638, MX + (RIGHT - MX) * 0.72 * q, 656], fill=C(LIME, 0.95 * a))

    o, al = ent(lt, 0.03, 0.22, 22)
    tracked(d, (MX, 722 + o), label, mono(30, True), C(INK, 0.92 * al), 2.6)

    o, al = ent(lt, 0.09, 0.22, 16)
    d.text((MX, 786 + o), sub, font=sf(26), fill=C(GREY, al), anchor="ls")

    o, al = ent(lt, 0.02, 0.25, 8)
    tracked(d, (MX, 214 + o), "REPOSITORY FIGURE  /  %02d OF %02d" % (CUR_IDX, NSHOTS),
            mono(13), C(RED, 0.80 * al), 2.4)

    # slow vertical travel so the card is never dead inside its two beats
    sy = 200 + 700 * clamp(lt / SLAM_REF_S)
    d.line([(RIGHT - 4, sy - 96), (RIGHT - 4, sy)], fill=C(INK, 0.16), width=2)
    return lay


SCENES = {"hook": s1_hook, "delete": s2_delete, "instrument": s3_instrument,
          "failure": s4_failure, "architecture": s5_architecture,
          "detach": s6_detach, "workbench": s7_workbench, "outro": s9_outro}

CUR_START = 0.0
CUR_IDX = 1
CUR_NAME = "hook"


def scene_at(idx, t):
    global CUR_START, CUR_IDX, CUR_NAME
    name, frames, opt = PLAN[idx]
    CUR_START = SHOT_STARTS_S[idx]
    CUR_IDX = idx + 1
    CUR_NAME = name
    dur_s = frames / FPS
    lt = t - CUR_START
    if name == "slam":
        lay = slam(lt * (SLAM_REF_S / dur_s), opt["num"], opt["label"], opt.get("sub", ""))
    else:
        # thesis scenes are authored for a 200-frame shot, so a one-bar slot
        # plays the whole internal arc at double speed instead of trailing off
        lay = SCENES[name](lt * (REF_S / dur_s))
    return Image.alpha_composite(BG.convert("RGBA"), lay).convert("RGB")


def frame(t):
    f = min(int(round(t * FPS)), N - 1)
    idx = 0
    for i, s in enumerate(SHOT_STARTS_F):
        if f >= s:
            idx = i
    lt = t - SHOT_STARTS_S[idx]
    img = scene_at(idx, t)

    # punch-in on every cut: the grid lands with the kick
    if lt < 0.07:
        z = 1.0 + 0.032 * (1 - lt / 0.07)
        big = img.resize((int(W * z), int(H * z)), Image.BILINEAR)
        ox = (big.width - W) // 2
        oy = (big.height - H) // 2
        img = big.crop((ox, oy, ox + W, oy + H))

    if idx == NSHOTS - 1:
        f = clamp((DUR - t) / 0.6)
        if f < 1:
            img = Image.blend(Image.new("RGB", (W, H), PAPER_T), img, f)
    return img


def main():
    global BG
    BG = background()
    os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)

    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        times = [float(x) for x in sys.argv[2:]] or [1.6, 4.6, 8.4, 11.6, 14.2, 17.9, 22.4, 25.2, 28.6]
        for tt in times:
            path = os.path.join(HERE, "stills", "t%05.2f.png" % tt)
            frame(tt).save(path)
            print("wrote", path)
        return

    wav = os.path.join(HERE, "music.wav")
    out = os.path.join(OUT, "brag.mp4")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
           "-r", str(FPS), "-i", "-"]
    if not os.path.exists(wav):
        raise SystemExit("missing %s - run make_beat.py first" % wav)
    cmd += ["-i", wav, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", "-shortest", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    frame(1.9).save(os.path.join(OUT, "brag.jpg"), quality=94)

    for i in range(N):
        proc.stdin.write(frame(i / FPS).tobytes())
        if i % 300 == 0:
            print("frame %d/%d" % (i, N), flush=True)
    proc.stdin.close()
    proc.wait()
    print("render exit", proc.returncode, "->", out)


if __name__ == "__main__":
    main()
