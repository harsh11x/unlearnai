#!/usr/bin/env python3
"""Remap Studios — 30s cinematic launch. Every frame is a pure function of time."""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 60
DUR = 30.0
N = int(round(DUR * FPS))
WIPE = 0.5

BG_TOP = (13, 13, 15)
BG_BOT = (8, 8, 9)
INK = (244, 241, 234)
GREY = (150, 150, 158)
MUTE = (138, 138, 146)
LIME = (228, 255, 63)
RED = (255, 90, 71)
PANEL = (20, 20, 22)
MX = 140
RIGHT = W - MX

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)

SFP = "/System/Library/Fonts/SFNS.ttf"
MONOF = "/System/Library/Fonts/Menlo.ttc"

_fonts = {}
_cache = {}
BG = None

# Pillow's draw replaces alpha instead of blending, so a fully transparent glyph
# would punch a hole in the glow beneath it. Skip text that is not yet visible.
_orig_text = ImageDraw.ImageDraw.text


def _guarded_text(self, xy, text, *args, **kw):
    fill = kw.get("fill", args[0] if args else None)
    if isinstance(fill, tuple) and len(fill) == 4 and fill[3] < 6:
        return
    return _orig_text(self, xy, text, *args, **kw)


ImageDraw.ImageDraw.text = _guarded_text


# ---------------------------------------------------------------- helpers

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


def ent(lt, start, dur=0.45, dy=16):
    p = ease_out(clamp((lt - start) / dur))
    return dy * (1 - p), p


def htext(d, xy, s, size, weight="Semibold", fill=(255, 255, 255), a=1.0, track=None):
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
    d.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill,
                        outline=border, width=bw)


def chip(d, x, y, w, h, label, a=1.0, font=None, dot=False, dashed=False, fg=INK, fill=PANEL):
    font = font or mono(18)
    rrect(d, (x, y, x + w, y + h), 7,
          fill=C(fill, (0.85 if not dashed else 0.35) * a), border=C(INK, (0.16 if not dashed else 0.26) * a))
    tx = x + 18
    if dot:
        d.ellipse([tx, y + h / 2 - 4, tx + 8, y + h / 2 + 4], fill=C(LIME, a))
        tx += 20
    d.text((tx, y + h / 2 + 5), label, font=font,
           fill=C(fg, (0.92 if not dashed else 0.5) * a), anchor="ls")


def background():
    top = np.array(BG_TOP, dtype=np.float32)
    bot = np.array(BG_BOT, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    arr = np.repeat(top * (1 - ys) + bot * ys, W, axis=1)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.5, H * 0.44
    r = np.sqrt(((xx - cx) / (W * 0.80)) ** 2 + ((yy - cy) / (H * 0.80)) ** 2)
    arr = arr * np.clip(1.0 - 0.16 * np.clip(r, 0, 1.4) ** 2, 0, 1)[..., None]

    rng = np.random.default_rng(7)
    grain = rng.normal(0, 2.3, (H, W, 1)).astype(np.float32)
    arr = arr + np.repeat(grain, 3, axis=2)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def glow(cx, cy, r, a=0.3, col=(206, 222, 255)):
    key = ("glow", cx, cy, r)
    g = _cache.get(key)
    if g is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
        f = np.clip(1 - dist, 0, 1) ** 2.8
        arr = np.zeros((H, W, 4), dtype=np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = col
        arr[..., 3] = (f * 255).astype(np.uint8)
        g = Image.fromarray(arr).filter(ImageFilter.GaussianBlur(40))
        _cache[key] = g
    if a >= 0.999:
        return g
    out = g.copy()
    out.putalpha(g.split()[3].point(lambda v: int(v * a)))
    return out


def sweep_layer(pos, width=260, a=0.10):
    """Diagonal light band, cached per quantised position."""
    key = ("sweep", int(pos / 8) * 8)
    g = _cache.get(key)
    if g is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = (xx * 0.85 + yy * 0.55) / 1200.0
        centre = (int(pos / 8) * 8) / 1200.0
        f = np.clip(1 - np.abs(d - centre) / (width / 1200.0), 0, 1) ** 2.2
        arr = np.zeros((H, W, 4), dtype=np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = 226, 236, 255
        arr[..., 3] = (f * 255).astype(np.uint8)
        g = Image.fromarray(arr).filter(ImageFilter.GaussianBlur(18))
        _cache[key] = g
    out = g.copy()
    out.putalpha(g.split()[3].point(lambda v: int(v * a)))
    return out


def grid_floor(d, lt, a=1.0):
    """Perspective floor: horizon at 760, lines converge on a vanishing point."""
    vpx, vpy = W * 0.5, 700
    for i in range(-8, 9):
        x = W * 0.5 + i * 260
        hairline(d, vpx, vpy, x, 1080, 0.055 * a)
    off = (lt * 0.35) % 1.0
    for k in range(9):
        p = (k + off) / 9.0
        y = vpy + (1080 - vpy) * (p ** 2.1)
        hairline(d, 0, y, W, y, 0.05 * a * p)


def scene_rails(d, idx, total, a=1.0):
    hairline(d, MX, 96, RIGHT, 96, 0.09 * a)
    tracked(d, (MX, 118), "REMAP STUDIOS", mono(16), C(INK, 0.50 * a), 2.4)
    right = "UNLEARN STUDIO  ·  V1"
    tracked(d, (RIGHT - tracked_w(right, mono(16), 2.4), 118), right, mono(16),
            C(INK, 0.32 * a), 2.4)
    hairline(d, MX, 1004, RIGHT, 1004, 0.07 * a)
    tracked(d, (MX, 1042), "%02d / %02d" % (idx, total), mono(15), C(INK, 0.34 * a), 2.2)
    word = "REMAPSTUDIOS.COM"
    tracked(d, (RIGHT - tracked_w(word, mono(15), 2.2), 1042), word, mono(15),
            C(INK, 0.22 * a), 2.2)


def chapter(d, a, label):
    tracked(d, (MX, 176), label, mono(14), C(LIME, 0.80 * a), 2.6)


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


def probe_grid(d, x0, y0, reveal, cell=26, gap=8, a=1.0):
    """89 probes, 15 per row, lit in category order."""
    n, cols = 89, 15
    for i in range(n):
        r, c = divmod(i, cols)
        x = x0 + c * (cell + gap)
        y = y0 + r * (cell + gap)
        p = ease_out(clamp((reveal - i * 0.006) / 0.22))
        if p <= 0:
            rrect(d, (x, y, x + cell, y + cell), 3, fill=C(INK, 0.05 * a))
            continue
        tone = 0.30 if (i % 7 == 0) else 0.85
        rrect(d, (x, y, x + cell * p, y + cell * p), 3, fill=C(LIME, tone * p * a))
    return x0 + cols * (cell + gap) - gap


# ---------------------------------------------------------------- scenes

def scene_hook(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.28, H * 0.50, 940, 0.30), (0, 0))
    d = ImageDraw.Draw(lay)

    grid_floor(d, lt, clamp((lt - 1.6) / 1.2))
    scene_rails(d, 1, 6, clamp(lt / 0.5))

    o, a = ent(lt, 0.0, 0.7, 30)
    htext(d, (MX, 424 + o), "Your AI model", 118, "Semibold", INK, a)

    o, a = ent(lt, 0.22, 0.7, 30)
    htext(d, (MX, 552 + o), "knows too much.", 118, "Semibold", INK, a)

    o, a = ent(lt, 1.05, 0.7, 26)
    htext(d, (MX, 666 + o), "Delete what it doesn't need.", 86, "Semibold", GREY, a)

    o, a = ent(lt, 1.7, 0.5, 10)
    tracked(d, (MX, 756 + o), "UNLEARN STUDIO  ·  MACHINE UNLEARNING  ·  DESKTOP",
            mono(14), C(LIME, 0.75 * a), 2.6)

    p = ease_out(clamp((lt - 1.45) / 1.0))
    if p > 0:
        hairline(d, MX, 704, MX + 560 * p, 704, 0.20)

    # light sweep across the title
    s = (lt - 1.15) / 1.5
    if 0 <= s <= 1:
        lay.alpha_composite(sweep_layer(300 + s * 2100, 340, 0.16 * (1 - abs(s - 0.5) * 1.4)))
        d = ImageDraw.Draw(lay)
    return lay


def scene_instrument(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.22, H * 0.62, 820, 0.20), (0, 0))
    d = ImageDraw.Draw(lay)
    scene_rails(d, 2, 6, 1.0)

    o, a = ent(lt, 0.0, 0.45, 12)
    chapter(d, a, "01  /  THE INSTRUMENT")

    o, a = ent(lt, 0.08, 0.55, 20)
    htext(d, (MX, 288 + o), "Capability is measured,", 76, "Semibold", INK, a)
    o, a = ent(lt, 0.24, 0.55, 20)
    htext(d, (MX, 372 + o), "not assumed.", 76, "Semibold", GREY, a)

    probe_grid(d, MX, 486, lt - 0.6)

    d.text((MX, 742), "89 probes. 20 Python areas, 5 protected capabilities.",
           font=mono(15), fill=C(INK, 0.55), anchor="ls")

    stats = [(89, "PROBES"), (24, "CATEGORIES"), (5, "PROBE VARIANTS"), (110, "TORCH-FREE TESTS")]
    x = 900
    for i, (num, label) in enumerate(stats):
        y = 470 + i * 92
        o, a = ent(lt, 0.5 + i * 0.11, 0.5, 14)
        hairline(d, x, y + 14, RIGHT, y + 14, 0.10 * a)
        p = ease_out(clamp((lt - (0.55 + i * 0.11)) / 0.7))
        d.text((x, y + 74 + o), str(int(round(num * p))), font=sf(60, "Semibold"),
               fill=C(INK, a), anchor="ls")
        tracked(d, (x + 190, y + 68 + o), label, mono(14), C(LIME if i == 0 else INK, 0.55 * a), 2.2)

    o, a = ent(lt, 1.9, 0.5, 10)
    d.text((MX, 906 + o), "Same suite before and after. Target, retention and collateral from one instrument.",
           font=sf(24), fill=C(MUTE, 0.95 * a), anchor="ls")
    return lay


ROWS = [
    ("python", "TARGET", 50.0),
    ("javascript", "", 50.0),
    ("typescript", "", 100.0),
    ("c++", "", 75.0),
    ("general programming", "", 16.7),
]


def scene_failure(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    scene_rails(d, 3, 6, 1.0)

    o, a = ent(lt, 0.0, 0.45, 12)
    chapter(d, a, "02  /  THE RESULT")

    o, a = ent(lt, 0.06, 0.5, 18)
    tracked(d, (MX, 216 + o), "CODEGEN-350M  ·  304M PARAMETERS  ·  5 STEPS ON CPU",
            mono(14), C(LIME, 0.80 * a), 2.4)

    o, a = ent(lt, 0.12, 0.55, 20)
    htext(d, (MX, 300 + o), "Our first selective edit", 78, "Semibold", INK, a)
    o, a = ent(lt, 0.28, 0.55, 20)
    htext(d, (MX, 388 + o), "wasn't selective.", 78, "Semibold", GREY, a)

    x0, bw = 720, 620
    ytop, step = 470, 78

    oh, ah = ent(lt, 0.42, 0.4, 8)
    tracked(d, (MX, ytop + oh), "CAPABILITY", mono(13), C(INK, 0.45 * ah), 2.2)
    tracked(d, (x0, ytop + oh), "BEFORE  →  AFTER", mono(13), C(INK, 0.45 * ah), 2.2)
    hd = "CHANGE"
    tracked(d, (RIGHT - tracked_w(hd, mono(13), 2.2), ytop + oh), hd, mono(13),
            C(INK, 0.45 * ah), 2.2)

    for i, (name, tag, before) in enumerate(ROWS):
        y = ytop + 52 + i * step
        o, a = ent(lt, 0.5 + i * 0.085, 0.45, 18)
        yy = y + o
        is_target = tag == "TARGET"
        d.text((MX, yy + 7), name, font=sf(26, "Semibold" if is_target else "Medium"),
               fill=C(LIME if is_target else INK, a), anchor="ls")

        hairline(d, x0, yy, x0 + bw, yy, 0.08 * a)
        full = bw * before / 100.0
        p = ease_out(clamp((lt - (0.9 + i * 0.1)) / 0.7))
        lost = full * p
        if full > 0.5:
            d.rounded_rectangle([x0, yy - 6, x0 + full, yy + 6], 3, fill=C(INK, 0.16 * a))
        if lost > 0.5:
            d.rounded_rectangle([x0, yy - 6, x0 + max(3, lost), yy + 6], 3, fill=C(RED, 0.72 * a))

        num = "%g → 0" % before
        d.text((x0 + bw + 40, yy + 7), num, font=mono(19), fill=C(INK, 0.75 * a), anchor="ls")

        va = clamp((lt - (1.25 + i * 0.1)) / 0.32) * a
        txt = "%+.1f" % -before
        tracked(d, (RIGHT - tracked_w(txt, mono(19, True), 1.0), yy + 7), txt,
                mono(19, True), C(RED, 0.95 * va), 1.0)

    o, a = ent(lt, 2.4, 0.5, 10)
    d.text((MX, 900 + o), "Five capabilities in, zero left. We published it anyway.",
           font=sf(25), fill=C(MUTE, 0.96 * a), anchor="ls")
    o, a = ent(lt, 2.6, 0.5, 10)
    tracked(d, (MX, 944 + o), "THE NEGATIVE RESULT IS WHY THE ARCHITECTURE CHANGED",
            mono(13), C(INK, 0.52 * a), 2.4)
    return lay


MODULE_POS = [(760, 500), (1030, 468), (1300, 500), (880, 660), (1150, 660)]


def scene_modules(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.34, H * 0.55, 860, 0.20), (0, 0))
    d = ImageDraw.Draw(lay)
    scene_rails(d, 4, 6, 1.0)

    o, a = ent(lt, 0.0, 0.45, 12)
    chapter(d, a, "03  /  THE ARCHITECTURE")

    o, a = ent(lt, 0.06, 0.5, 18)
    htext(d, (MX, 292 + o), "One frozen base.", 82, "Semibold", INK, a)
    o, a = ent(lt, 0.22, 0.5, 18)
    htext(d, (MX, 380 + o), "Detachable capabilities.", 82, "Semibold", GREY, a)

    # base model block
    o, a = ent(lt, 0.4, 0.55, 22)
    bx0, by0, bx1, by1 = MX, 470 + o, MX + 340, 760 + o
    rrect(d, (bx0, by0, bx1, by1), 10, fill=C(INK, 0.045 * a), border=C(INK, 0.20 * a))
    tracked(d, (bx0 + 30, by0 + 44), "BASE MODEL", mono(13), C(INK, 0.55 * a), 2.4)
    htext(d, (bx0 + 30, by0 + 128), "Frozen", 44, "Semibold", INK, a)
    d.text((bx0 + 30, by0 + 168), "never overwritten", font=sf(19), fill=C(MUTE, a), anchor="ls")
    hairline(d, bx0 + 30, by0 + 208, bx1 - 30, by0 + 208, 0.12 * a)
    tracked(d, (bx0 + 30, by0 + 244), "SHARED WEIGHTS", mono(12), C(INK, 0.38 * a), 2.0)

    labels = ["python", "javascript", "typescript", "c++", "general"]
    cw, ch = 230, 78
    anchor = (bx1, 615 + o)

    for i, lab in enumerate(labels):
        x, y = MODULE_POS[i]
        y = y + o
        p = ease_out(clamp((lt - (0.55 + i * 0.1)) / 0.55))
        if p <= 0:
            continue
        pts = link(d, anchor, (x, y + ch / 2), 42, 0.30 * p, LIME if i == 0 else INK, 2)
        d.ellipse([x - 4, y + ch / 2 - 4, x + 4, y + ch / 2 + 4], fill=C(INK, 0.45 * p))
        oo, aa = ent(lt, 0.6 + i * 0.1, 0.45, 14)
        if i == 0:
            q = ease_in_out(clamp((lt - 2.15) / 0.75))
            yy = y + 30 * q
            al = aa * (1.0 - 0.55 * q)
            rrect(d, (x, yy, x + cw, yy + ch), 7, fill=C(PANEL, 0.3 * al), border=C(INK, 0.34 * al))
            d.text((x + 20, yy + ch / 2 + 6), lab, font=mono(21), fill=C(INK, 0.70 * al), anchor="ls")
            if q > 0.1:
                hairline(d, x + 18, yy + ch / 2, x + 18 + 108 * q, yy + ch / 2, 0.5 * al,
                         RED if q > 0.5 else INK, 2)
            tracked(d, (x, yy + ch + 28), "DETACHED", mono(13), C(RED, 0.92 * aa * q), 1.8)
        else:
            chip(d, x, y + oo, cw, ch, lab, aa, font=mono(21), dot=True)

    o, a = ent(lt, 1.5, 0.5, 10)
    tracked(d, (MX, 832 + o), "ATTACH  ·  DETACH  ·  COMPOSE  ·  FUSE BEHIND A FIDELITY GATE",
            mono(15), C(INK, 0.55 * a), 2.2)

    o, a = ent(lt, 1.95, 0.5, 10)
    tracked(d, (MX, 884 + o), "PASS  \u226530PP FORGET  ·  \u226410PP RETAIN LOSS  ·  \u226415PP COLLATERAL",
            mono(14), C(LIME, 0.55 * a), 2.2)

    o, a = ent(lt, 2.2, 0.5, 10)
    d.text((MX, 936 + o), "Interference is computed, not assumed. Unmeasured capabilities fail the gate.",
           font=sf(24), fill=C(MUTE, 0.95 * a), anchor="ls")
    return lay


def scene_workbench(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.62, H * 0.34, 780, 0.13), (0, 0))
    d = ImageDraw.Draw(lay)
    scene_rails(d, 5, 6, 1.0)

    o, a = ent(lt, 0.0, 0.45, 12)
    chapter(d, a, "04  /  THE WORKBENCH")

    o, a = ent(lt, 0.06, 0.5, 16)
    htext(d, (MX, 268 + o), "Every edit leaves a receipt.", 74, "Semibold", INK, a)

    o, a = ent(lt, 0.3, 0.6, 26)
    ax0, ay0, ax1, ay1 = MX, 340 + o, RIGHT, 926 + o
    rrect(d, (ax0, ay0, ax1, ay1), 12, fill=C(PANEL, 0.94 * a), border=C(INK, 0.15 * a))
    hairline(d, ax0, ay0 + 44, ax1, ay0 + 44, 0.12 * a)
    for i in range(3):
        d.ellipse([ax0 + 24 + i * 20, ay0 + 17, ax0 + 36 + i * 20, ay0 + 29], fill=C(INK, 0.18 * a))
    d.text((ax0 + 104, ay0 + 30), "unlearn-studio  —  run report", font=mono(14),
           fill=C(INK, 0.55 * a), anchor="ls")

    # sidebar
    hairline(d, ax0 + 300, ay0 + 44, ax0 + 300, ay1, 0.10 * a)
    items = [("MODEL", "codegen-350M"), ("PROBES", "89 / 24"), ("TENSORS", "291"), ("REPORT", "unsigned")]
    for i, (k, v) in enumerate(items):
        y = ay0 + 90 + i * 108
        oo, aa = ent(lt, 0.75 + i * 0.1, 0.45, 12)
        if i == 0:
            rrect(d, (ax0 + 16, y - 30, ax0 + 22, y + 44), 3, fill=C(LIME, 0.75 * aa))
        tracked(d, (ax0 + 44, y + oo), k, mono(12), C(INK, 0.42 * aa), 2.2)
        d.text((ax0 + 44, y + 30 + oo), v, font=mono(17), fill=C(INK, 0.80 * aa), anchor="ls")

    # panels
    px0 = ax0 + 336
    pw = (ax1 - 28 - px0 - 24) / 2
    panels = [(px0, ay0 + 78), (px0 + pw + 24, ay0 + 78),
              (px0, ay0 + 300), (px0 + pw + 24, ay0 + 300)]
    ph = 196
    for i, (px, py) in enumerate(panels):
        oo, aa = ent(lt, 0.9 + i * 0.09, 0.45, 10)
        rrect(d, (px, py + oo, px + pw, py + ph + oo), 8, fill=C(INK, 0.03 * aa), border=C(INK, 0.10 * aa))

    # panel 1: probes
    px, py = panels[0]
    tracked(d, (px + 22, py + 34), "PROBES  ·  89", mono(12), C(INK, 0.45), 2.2)
    probe_grid(d, px + 22, py + 58, lt - 1.0, cell=15, gap=6)

    # panel 2: tensors
    px, py = panels[1]
    tracked(d, (px + 22, py + 34), "TENSORS  ·  GGUF Q4_K_M", mono(12), C(INK, 0.45), 2.2)
    cnt = int(round(291 * ease_out(clamp((lt - 1.0) / 0.9))))
    d.text((px + 22, py + 118), str(cnt), font=sf(54, "Semibold"), fill=C(INK, 0.92), anchor="ls")
    d.text((px + 130, py + 114), "tensors dequantized\non a 0.5B model", font=sf(17),
           fill=C(MUTE, 0.9), anchor="ls", spacing=6)
    for k in range(22):
        bh = 10 + (k * 37 % 60)
        hairline(d, px + pw - 40 - k * 8, py + ph - 26, px + pw - 40 - k * 8,
                 py + ph - 26 - bh * clamp((lt - 1.1) / 0.6), 0.28, INK, 3)

    # panel 3: tests
    px, py = panels[2]
    tracked(d, (px + 22, py + 34), "TESTS  ·  TORCH-FREE", mono(12), C(INK, 0.45), 2.2)
    cnt = int(round(110 * ease_out(clamp((lt - 1.15) / 0.9))))
    d.text((px + 22, py + 118), str(cnt), font=sf(54, "Semibold"), fill=C(LIME, 0.92), anchor="ls")
    d.text((px + 130, py + 114), "passing on the paths\nthat need no GPU", font=sf(17),
           fill=C(MUTE, 0.9), anchor="ls", spacing=6)
    for k in range(24):
        p = clamp((lt - 1.2 - k * 0.03) / 0.3)
        hairline(d, px + 22 + k * 15, py + ph - 26, px + 22 + k * 15, py + ph - 26 - 22 * p,
                 0.30, LIME, 4)

    # panel 4: gate
    px, py = panels[3]
    tracked(d, (px + 22, py + 34), "PASS GATE", mono(12), C(INK, 0.45), 2.2)
    for i, (k, v) in enumerate([("FORGET", "\u226530pp"), ("RETAIN LOSS", "\u226410pp"),
                                ("COLLATERAL", "\u226415pp")]):
        y = py + 74 + i * 38
        oo, aa = ent(lt, 1.3 + i * 0.09, 0.4, 8)
        d.text((px + 22, y + oo), k, font=mono(13), fill=C(INK, 0.55 * aa), anchor="ls")
        d.text((px + pw - 24, y + oo), v, font=mono(15, True), fill=C(LIME, 0.85 * aa), anchor="rs")

    # scanning highlight
    sp = clamp((lt - 1.4) / 2.0)
    if 0 < sp < 1:
        sy = ay0 + 50 + sp * (ay1 - ay0 - 60)
        d.line([(ax0 + 2, sy), (ax1 - 2, sy)], fill=C(LIME, 0.22), width=2)
        for j in range(3):
            d.line([(ax0 + 2, sy + 3 + j * 3), (ax1 - 2, sy + 3 + j * 3)],
                   fill=C(LIME, 0.05 - j * 0.012), width=2)

    o, a = ent(lt, 2.3, 0.5, 10)
    d.text((MX, 966 + o), "Local-first. Exact edits, originals retained, export verified.",
           font=sf(24), fill=C(MUTE, 0.95 * a), anchor="ls")
    return lay


def scene_outro(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.36, H * 0.52, 1040, 0.26), (0, 0))
    d = ImageDraw.Draw(lay)
    scene_rails(d, 6, 6, 1.0)

    o, a = ent(lt, 0.0, 0.7, 26)
    htext(d, (MX, 430 + o), "REMAP", 132, "Bold", INK, a)
    o, a = ent(lt, 0.22, 0.7, 26)
    htext(d, (MX, 566 + o), "STUDIOS", 132, "Bold", GREY, a)

    p = ease_out(clamp((lt - 0.9) / 0.9))
    if p > 0:
        hairline(d, MX, 668, MX + 760 * p, 668, 0.22)

    o, a = ent(lt, 1.2, 0.5, 14)
    tracked(d, (MX, 740 + o), "UNLEARN  ·  RELEARN  ·  MEASURE", mono(17),
            C(LIME, 0.92 * a), 2.8)

    o, a = ent(lt, 1.45, 0.5, 10)
    d.text((MX, 796 + o), "Unlearn Studio — desktop app, early access.", font=sf(28),
           fill=C(MUTE, 0.95 * a), anchor="ls")

    o, a = ent(lt, 1.7, 0.5, 10)
    d.text((RIGHT, 740 + o), "remapstudios.com", font=mono(24), fill=C(INK, 0.74 * a), anchor="rs")
    tracked(d, (RIGHT - tracked_w("DOWNLOAD THE DESKTOP APP", mono(13), 2.2), 792 + o),
            "DOWNLOAD THE DESKTOP APP", mono(13), C(INK, 0.34 * a), 2.2)

    s = (lt - 1.9) / 1.6
    if 0 <= s <= 1:
        lay.alpha_composite(sweep_layer(260 + s * 2000, 380, 0.13 * (1 - abs(s - 0.5) * 1.5)))
        d = ImageDraw.Draw(lay)

    # fade to black at the very end
    fade = clamp((DUR - 25.0 - lt) / 0.8)
    if fade < 1:
        black = Image.new("RGBA", (W, H), (7, 7, 8, int(255 * (1 - fade))))
        lay = Image.alpha_composite(lay, black)
    return lay


SCENES = [(0.0, 5.0, scene_hook), (5.0, 10.0, scene_instrument), (10.0, 15.0, scene_failure),
          (15.0, 20.0, scene_modules), (20.0, 25.0, scene_workbench), (25.0, DUR, scene_outro)]


def scene_at(i, t):
    """Full frame (background + scene layer) for scene i at absolute time t."""
    t0, t1, fn = SCENES[i]
    lay = fn(t - t0)
    return Image.alpha_composite(BG.copy().convert("RGBA"), lay).convert("RGB")


def frame(t):
    idx = 0
    for i, (t0, t1, fn) in enumerate(SCENES):
        if t0 <= t < t1 or (i == len(SCENES) - 1 and t >= t0):
            idx = i
            break

    t0 = SCENES[idx][0]
    lt = t - t0

    if idx > 0 and lt < WIPE:
        prev = scene_at(idx - 1, SCENES[idx - 1][1] - 1e-3)
        cur = scene_at(idx, t)
        p = ease_in_out(lt / WIPE)
        edge = -140 + p * (W + 280)
        mask = Image.new("L", (W, H), 0)
        if edge > 0:
            ImageDraw.Draw(mask).rectangle([0, 0, min(W, edge), H], fill=255)
        img = Image.composite(cur, prev, mask)
        d = ImageDraw.Draw(img)
        glow_a = 1 - abs(p - 0.5) * 1.6
        d.rectangle([edge - 3, 0, edge + 3, H],
                    fill=(int(228 * glow_a + 40), int(255 * glow_a + 40), int(63 * glow_a + 40)))
        d.rectangle([edge - 28, 0, edge - 5, H], fill=(44, 46, 30))
    else:
        img = scene_at(idx, t)

    if idx == 0:
        z = 1.0 + 0.035 * ease_out(clamp(t / DUR))
        if z > 1.0:
            big = img.resize((int(W * z), int(H * z)), Image.BILINEAR)
            ox = (big.width - W) // 2
            oy = int((big.height - H) * 0.35)
            img = big.crop((ox, oy, ox + W, oy + H))
    return img


def main():
    global BG
    BG = background()
    os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)

    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        times = [float(x) for x in sys.argv[2:]] or [2.5, 7.2, 8.5, 12.4, 14.2, 17.6, 19.2, 22.6, 24.4, 27.4, 29.2]
        for tt in times:
            path = os.path.join(HERE, "stills", "t%05.2f.png" % tt)
            frame(tt).save(path)
            print("wrote", path)
        return

    wav = os.path.join(HERE, "music.wav")
    out = os.path.join(OUT, "brag.mp4")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-"]
    if os.path.exists(wav):
        cmd += ["-i", wav, "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", "-shortest", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    poster = frame(7.2)
    poster.save(os.path.join(OUT, "brag.jpg"), quality=92)

    for i in range(N):
        img = poster if i == 0 else frame(i / FPS)
        proc.stdin.write(img.tobytes())
        if i % 300 == 0:
            print("frame %d/%d" % (i, N), flush=True)
    proc.stdin.close()
    proc.wait()
    print("render exit", proc.returncode, "->", out)


if __name__ == "__main__":
    main()
