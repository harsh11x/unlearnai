#!/usr/bin/env python3
"""Unlearn Studio — investor pitch film. Every frame is a pure function of time."""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 60
DUR = 22.0
N = int(round(DUR * FPS))

BG_TOP = (13, 13, 15)
BG_BOT = (8, 8, 9)
INK = (244, 241, 234)
GREY = (150, 150, 158)
MUTE = (138, 138, 146)
LIME = (228, 255, 63)
RED = (255, 90, 71)
PANEL = (20, 20, 22)
MX = 160
RIGHT = W - MX

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)

SFP = "/System/Library/Fonts/SFNS.ttf"
MONOF = "/System/Library/Fonts/Menlo.ttc"

_fonts = {}
_cache = {}
BG = None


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


def C(rgb, a=1.0):
    return (rgb[0], rgb[1], rgb[2], max(0, min(255, int(round(255 * a)))))


def ent(lt, start, dur=0.45, dy=16):
    p = ease_out(clamp((lt - start) / dur))
    return dy * (1 - p), p


def htext(d, xy, s, size, weight="Semibold", fill=(255, 255, 255), a=1.0, track=None):
    """Display type with optical tracking; kerning kept inside words."""
    font = sf(size, weight)
    tr = (-0.009 * size) if track is None else track
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=font, fill=C(fill, a), anchor="ls")
        x += font.getlength(ch) + tr
    return x


def htext_w(s, size, weight="Semibold", track=None):
    font = sf(size, weight)
    tr = (-0.009 * size) if track is None else track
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


def chip(d, x, y, w, h, label, a=1.0, font=None, dot=False, dashed=False, fg=INK):
    font = font or mono(18)
    if dashed:
        rrect(d, (x, y, x + w, y + h), 7, fill=C(PANEL, 0.55 * a), border=C(INK, 0.22 * a))
        step = 9
        for i in range(x + 5, x + w - 5, step * 2):
            d.line([(i, y), (min(i + step, x + w - 5), y)], fill=C(BG_BOT, a), width=2)
            d.line([(i, y + h), (min(i + step, x + w - 5), y + h)], fill=C(BG_BOT, a), width=2)
    else:
        rrect(d, (x, y, x + w, y + h), 7, fill=C(PANEL, a), border=C(INK, 0.16 * a))
    tx = x + 20
    if dot and not dashed:
        d.ellipse([tx, y + h / 2 - 4, tx + 8, y + h / 2 + 4], fill=C(LIME, a))
        tx += 20
    d.text((tx, y + h / 2 + 6), label, font=font,
           fill=C(fg, (0.93 if not dashed else 0.42) * a), anchor="ls")


def background():
    top = np.array(BG_TOP, dtype=np.float32)
    bot = np.array(BG_BOT, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    arr = np.repeat(top * (1 - ys) + bot * ys, W, axis=1)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.5, H * 0.46
    r = np.sqrt(((xx - cx) / (W * 0.78)) ** 2 + ((yy - cy) / (H * 0.78)) ** 2)
    arr = arr * np.clip(1.0 - 0.14 * np.clip(r, 0, 1.4) ** 2, 0, 1)[..., None]

    rng = np.random.default_rng(7)
    grain = rng.normal(0, 2.4, (H, W, 1)).astype(np.float32)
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


def scene_rails(d, idx, total, a=1.0):
    hairline(d, MX, 96, RIGHT, 96, 0.10 * a)
    tracked(d, (MX, 118), "UNLEARN STUDIO", mono(17), C(INK, 0.55 * a), 2.4)
    right = "REMAP STUDIOS  ·  RESEARCH BUILD"
    tracked(d, (RIGHT - tracked_w(right, mono(17), 2.4), 118), right, mono(17),
            C(INK, 0.34 * a), 2.4)

    hairline(d, MX, 1004, RIGHT, 1004, 0.08 * a)
    tracked(d, (MX, 1042), "%02d / %02d" % (idx, total), mono(16), C(INK, 0.36 * a), 2.2)
    word = "UNLEARN STUDIO"
    tracked(d, (RIGHT - tracked_w(word, mono(16), 2.2), 1042), word, mono(16),
            C(INK, 0.22 * a), 2.2)


# ---------------------------------------------------------------- scenes

def scene_hook(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.24, H * 0.50, 820, 0.34))

    o, a = ent(lt, 0.0, 0.6, 26)
    htext(d, (MX, 508 + o), "Your model knows too much.", 104, "Semibold", INK, a)

    o, a = ent(lt, 0.72, 0.55, 22)
    htext(d, (MX, 626 + o), "Remove what it doesn't need.", 104, "Semibold", GREY, a)

    p = ease_out(clamp((lt - 1.35) / 0.8))
    if p > 0:
        hairline(d, MX, 692, MX + (RIGHT - MX) * p, 692, 0.22)

    o, a = ent(lt, 1.9, 0.5, 10)
    d.text((MX, 754 + o), "Unlearn a capability, relearn the one you need, measure both.",
           font=sf(28), fill=C(MUTE, 0.95 * a), anchor="ls")

    scene_rails(d, 1, 5, clamp(lt / 0.5))
    return lay


ROWS = [
    ("Python", "TARGET", 50.0, 0.0),
    ("JavaScript", "", 50.0, 0.0),
    ("TypeScript", "", 100.0, 0.0),
    ("C++", "", 75.0, 0.0),
    ("General programming", "", 16.7, 0.0),
]


def scene_evidence(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    scene_rails(d, 2, 5, 1.0)

    o, a = ent(lt, 0.0, 0.5, 14)
    tracked(d, (MX, 206 + o), "MEASURED  ·  CODEGEN-350M  ·  304M PARAMETERS  ·  5 STEPS, CPU",
            mono(18), C(LIME, 0.88 * a), 2.4)

    o, a = ent(lt, 0.12, 0.5, 16)
    htext(d, (MX, 300 + o), "We removed Python.", 86, "Semibold", INK, a)
    o, a = ent(lt, 0.28, 0.5, 16)
    htext(d, (MX, 380 + o), "It took four more languages with it.", 86, "Semibold", GREY, a)

    x0, bw = 600, 560
    ytop, step = 470, 88

    oh, ah = ent(lt, 0.4, 0.4, 8)
    tracked(d, (MX, ytop + oh), "CAPABILITY", mono(15), C(INK, 0.50 * ah), 2.2)
    tracked(d, (x0, ytop + oh), "BEFORE  →  AFTER", mono(15), C(INK, 0.50 * ah), 2.2)
    hd = "CHANGE"
    tracked(d, (RIGHT - tracked_w(hd, mono(15), 2.2), ytop + oh), hd, mono(15), C(INK, 0.50 * ah), 2.2)

    for i, (name, tag, before, after) in enumerate(ROWS):
        y = ytop + 58 + i * step
        o, a = ent(lt, 0.55 + i * 0.11, 0.45, 18)
        yy = y + o
        is_target = tag == "TARGET"
        d.text((MX, yy + 6), name, font=sf(30, "Semibold" if is_target else "Medium"),
               fill=C(LIME if is_target else INK, a), anchor="ls")
        if is_target:
            tracked(d, (MX, yy + 36), "TARGET", mono(13), C(LIME, 0.62 * a), 2.0)

        # track, full before bar, then the loss sweeping across it
        hairline(d, x0, yy, x0 + bw, yy, 0.08 * a)
        full = bw * before / 100.0
        p = ease_out(clamp((lt - (0.95 + i * 0.13)) / 0.62))
        lost = bw * (before - after) / 100.0 * p
        if full > 0.5:
            d.rounded_rectangle([x0, yy - 5, x0 + full, yy + 5], 3, fill=C(INK, 0.30 * a))
        if lost > 0.5:
            d.rounded_rectangle([x0, yy - 5, x0 + max(3, lost), yy + 5], 3, fill=C(RED, 0.72 * a))
        # the surviving part sits on top, right-aligned to the new value
        keep = full - lost
        if keep > 0.5:
            d.rounded_rectangle([x0 + lost, yy - 5, x0 + lost + keep, yy + 5], 3,
                                fill=C(INK, 0.88 * a))

        num = "%g → %g" % (before, after)
        d.text((x0 + bw + 40, yy + 7), num, font=mono(21), fill=C(INK, 0.80 * a), anchor="ls")

        # change value arrives with the settled bar, never mid-count
        va = clamp((lt - (1.35 + i * 0.13)) / 0.35) * a
        txt = "%+.1f" % (after - before)
        tracked(d, (RIGHT - tracked_w(txt, mono(21, True), 1.0), yy + 7), txt,
                mono(21, True), C(RED, 0.95 * va), 1.0)

    o, a = ent(lt, 2.1, 0.5, 10)
    d.text((MX, 952 + o), "Collateral damage is reported, not hidden.", font=sf(24),
           fill=C(MUTE, 0.95 * a), anchor="ls")
    return lay


OBJ_BARS = [("python", 150, "removed"), ("javascript", 112, "protected"),
            ("typescript", 134, "protected"), ("c++", 96, "protected"),
            ("general", 124, "protected")]


def scene_objective(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.20, H * 0.58, 800, 0.26))
    scene_rails(d, 3, 5, 1.0)

    o, a = ent(lt, 0.0, 0.5, 16)
    htext(d, (MX, 270 + o), "So unlearning has to be two-sided.", 80, "Semibold", INK, a)

    o, a = ent(lt, 0.24, 0.5, 14)
    d.text((MX, 330 + o), "Take out what isn't needed. Hold what still is.",
           font=sf(26), fill=C(MUTE, 0.95 * a), anchor="ls")

    o, a = ent(lt, 0.35, 0.5, 18)
    y0, y1 = 402 + o, 694 + o
    rrect(d, (MX, y0, RIGHT, y1), 10, fill=C(PANEL, 0.92 * a), border=C(INK, 0.13 * a))
    tracked(d, (MX + 44, y0 + 44), "RETAIN-AWARE UNLEARNING", mono(15), C(INK, 0.55 * a), 2.2)
    tag = "IMPLEMENTED"
    tracked(d, (RIGHT - 44 - tracked_w(tag, mono(14), 2.0), y0 + 44), tag, mono(14),
            C(LIME, 0.62 * a), 2.0)

    base = y1 - 62
    hairline(d, MX + 44, base, RIGHT - 44, base, 0.09 * a)
    for i, (name, h, state) in enumerate(OBJ_BARS):
        x = MX + 44 + i * 318
        bwid = 200
        ow, oa = ent(lt, 0.55 + i * 0.08, 0.4, 8)
        p = ease_out(clamp((lt - (0.95 + i * 0.10)) / 0.7))
        is_target = state == "removed"
        if is_target:
            hh = h * (1 - 0.95 * p)
            # what the bar used to occupy stays legible as an outline
            d.rounded_rectangle([x, base - h, x + bwid, base], 4,
                                outline=C(INK, 0.12 * a), width=1)
            d.rounded_rectangle([x, base - max(3, hh), x + bwid, base], 4,
                                fill=C(RED if p > 0.02 else INK, 0.66 * a))
        else:
            hh = h * (0.92 + 0.08 * p)
            d.rounded_rectangle([x, base - hh, x + bwid, base], 4, fill=C(LIME, 0.09 * a))
            d.rounded_rectangle([x, base - hh, x + bwid, base - hh + 3], 2,
                                fill=C(LIME, 0.60 * a))
        d.text((x, base + 34 + ow), name, font=mono(17),
               fill=C(INK, (0.86 if is_target else 0.60) * a), anchor="ls")
        sub = "REMOVED" if is_target else "PROTECTED"
        tracked(d, (x, base + 56 + ow), sub, mono(12),
                C(RED if is_target else LIME, (0.82 if is_target else 0.52) * a), 1.8)

    o, a = ent(lt, 1.85, 0.5, 12)
    seg = "total_loss =  "
    d.text((MX, 786 + o), seg, font=mono(26), fill=C(INK, 0.72 * a), anchor="ls")
    fx = MX + d.textlength(seg, font=mono(26))
    f = mono(26, True)
    d.text((fx, 786 + o), "-forget_loss", font=f, fill=C(RED, 0.92 * a), anchor="ls")
    fx += f.getlength("-forget_loss")
    d.text((fx, 786 + o), "  +  retain_weight \u00b7 retain_loss", font=mono(26),
           fill=C(LIME, 0.92 * a), anchor="ls")

    o, a = ent(lt, 2.1, 0.5, 10)
    tracked(d, (MX, 848 + o), "PASS  \u226530PP FORGET  \u00b7  \u226410PP RETAIN LOSS  \u00b7  \u226415PP COLLATERAL",
            mono(15), C(INK, 0.46 * a), 2.2)

    o, a = ent(lt, 2.35, 0.5, 10)
    d.text((MX, 926 + o), "The retention term is the difference between unlearning and damage.",
           font=sf(25), fill=C(MUTE, 0.95 * a), anchor="ls")
    return lay


def scene_scale(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.62, H * 0.16, 760, 0.13))
    scene_rails(d, 4, 5, 1.0)

    o, a = ent(lt, 0.0, 0.5, 16)
    htext(d, (MX, 282 + o), "Refine it to your use.", 84, "Semibold", INK, a)

    o, a = ent(lt, 0.2, 0.5, 14)
    d.text((MX, 338 + o), "Per capability, not a fresh retrain of the base for every variant.",
           font=sf(26), fill=C(MUTE, 0.95 * a), anchor="ls")

    stats = [(1, "BASE MODEL, FROZEN"), (6, "CAPABILITIES PROBED"), (89, "PROBES, 24 CATEGORIES")]
    cellw = (RIGHT - MX) / 3.0
    for i, (target, label) in enumerate(stats):
        x = MX + i * cellw
        o, a = ent(lt, 0.35 + i * 0.14, 0.5, 18)
        if i > 0:
            hairline(d, x, 400, x, 646, 0.10 * a)
        p = ease_out(clamp((lt - (0.4 + i * 0.14)) / 0.7))
        d.text((x + (0 if i == 0 else 40), 534), str(int(round(target * p))),
               font=sf(118, "Semibold"), fill=C(INK, a), anchor="ls")
        tracked(d, (x + (0 if i == 0 else 40), 584), label, mono(15), C(INK, 0.60 * a), 2.2)

    cy = 742
    labels = ["python", "javascript", "typescript", "c++", "algorithms", "general"]
    cw, gap, ch = 200, 18, 66
    for i, lab in enumerate(labels):
        o, a = ent(lt, 1.15 + i * 0.09, 0.45, 18)
        chip(d, MX + i * (cw + gap), cy + o, cw, ch, lab, a, font=mono(19), dot=True)
    o, a = ent(lt, 1.75, 0.45, 18)
    x = MX + len(labels) * (cw + gap)
    chip(d, x, cy + o, RIGHT - x, ch, "+  next capability", a, font=mono(19), dashed=True)

    o, a = ent(lt, 2.0, 0.5, 10)
    d.text((MX, 902 + o), "Remove one: detach it. Add one: fit it. Both are measured on the same probes.",
           font=sf(26), fill=C(MUTE, 0.95 * a), anchor="ls")
    return lay


def scene_outro(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.44, H * 0.50, 940, 0.28))
    scene_rails(d, 5, 5, 1.0)

    o, a = ent(lt, 0.0, 0.6, 20)
    htext(d, (MX, 460 + o), "Remove what isn't needed.", 96, "Semibold", INK, a)
    o, a = ent(lt, 0.45, 0.55, 20)
    htext(d, (MX, 570 + o), "Keep what is.", 96, "Semibold", GREY, a)

    p = ease_out(clamp((lt - 1.0) / 0.8))
    if p > 0:
        hairline(d, MX, 672, MX + 720 * p, 672, 0.24)

    o, a = ent(lt, 1.55, 0.55, 14)
    d.text((MX, 766 + o), "Unlearn Studio", font=sf(46, "Semibold"), fill=C(INK, a), anchor="ls")

    o, a = ent(lt, 1.75, 0.55, 12)
    tracked(d, (MX, 814 + o), "UNLEARN  \u00b7  RELEARN  \u00b7  MEASURE", mono(16), C(LIME, 0.9 * a), 2.4)

    o, a = ent(lt, 1.95, 0.55, 12)
    d.text((RIGHT, 814 + o), "github.com/harsh11x/unlearnai", font=mono(18),
           fill=C(INK, 0.5 * a), anchor="rs")
    return lay


SCENES = [(0.0, 3.5, scene_hook), (3.5, 8.5, scene_evidence), (8.5, 13.5, scene_objective),
          (13.5, 18.5, scene_scale), (18.5, DUR, scene_outro)]


def frame(t):
    img = BG.copy()
    for t0, t1, fn in SCENES:
        if t0 <= t < t1 or (fn is scene_outro and t >= t0):
            img = Image.alpha_composite(img.convert("RGBA"), fn(t - t0)).convert("RGB")
            break
    return img


def main():
    global BG
    BG = background()
    os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)

    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        times = [float(x) for x in sys.argv[2:]] or [1.2, 3.3, 5.2, 7.4, 9.6, 11.8, 14.6, 16.9, 19.4, 21.7]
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
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", "-shortest", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    poster = frame(7.4)
    poster.save(os.path.join(OUT, "brag.jpg"), quality=92)

    for i in range(N):
        img = poster if i == 0 else frame(i / FPS)
        proc.stdin.write(img.tobytes())
        if i % 180 == 0:
            print("frame %d/%d" % (i, N), flush=True)
    proc.stdin.close()
    proc.wait()
    print("render exit", proc.returncode, "->", out)


if __name__ == "__main__":
    main()
