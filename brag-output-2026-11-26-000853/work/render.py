#!/usr/bin/env python3
"""Remap Studios — startup launch film. Every frame is a pure function of time."""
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
    tracked(d, (MX, 118), "REMAP STUDIOS", mono(17), C(INK, 0.55 * a), 2.4)
    right = "UNLEARN STUDIO  ·  MACHINE UNLEARNING"
    tracked(d, (RIGHT - tracked_w(right, mono(17), 2.4), 118), right, mono(17),
            C(INK, 0.34 * a), 2.4)

    hairline(d, MX, 1004, RIGHT, 1004, 0.08 * a)
    tracked(d, (MX, 1042), "%02d / %02d" % (idx, total), mono(16), C(INK, 0.36 * a), 2.2)
    word = "REMAPSTUDIOS.COM"
    tracked(d, (RIGHT - tracked_w(word, mono(16), 2.2), 1042), word, mono(16),
            C(INK, 0.22 * a), 2.2)


# ---------------------------------------------------------------- scenes

def scene_hook(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.26, H * 0.54, 880, 0.33))
    scene_rails(d, 1, 5, clamp(lt / 0.45))

    o, a = ent(lt, 0.0, 0.55, 24)
    htext(d, (MX, 402 + o), "Your AI model", 96, "Semibold", INK, a)

    o, a = ent(lt, 0.2, 0.55, 24)
    htext(d, (MX, 510 + o), "knows too much.", 96, "Semibold", INK, a)

    o, a = ent(lt, 1.0, 0.6, 22)
    htext(d, (MX, 636 + o), "Delete what it doesn't need.", 96, "Semibold", GREY, a)

    p = ease_out(clamp((lt - 1.62) / 0.75))
    if p > 0:
        hairline(d, MX, 700, MX + (RIGHT - MX) * p, 700, 0.20)

    o, a = ent(lt, 1.95, 0.5, 10)
    d.text((MX, 762 + o), "The workbench for open-weight models: unlearn one capability, measure what survived.",
           font=sf(27), fill=C(MUTE, 0.95 * a), anchor="ls")

    return lay


ROWS = [
    ("python", "TARGET", 50.0, 0.0),
    ("javascript", "", 50.0, 0.0),
    ("typescript", "", 100.0, 0.0),
    ("c++", "", 75.0, 0.0),
    ("general programming", "", 16.7, 0.0),
]


def scene_evidence(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    scene_rails(d, 2, 5, 1.0)

    o, a = ent(lt, 0.0, 0.45, 14)
    tracked(d, (MX, 200 + o), "MEASURED  ·  CODEGEN-350M  ·  304M PARAMETERS  ·  5 STEPS ON CPU",
            mono(17), C(LIME, 0.88 * a), 2.4)

    o, a = ent(lt, 0.1, 0.5, 16)
    htext(d, (MX, 284 + o), "Our first selective edit", 74, "Semibold", INK, a)
    o, a = ent(lt, 0.26, 0.5, 16)
    htext(d, (MX, 364 + o), "wasn't selective.", 74, "Semibold", GREY, a)

    x0, bw = 700, 520
    ytop, step = 456, 74

    oh, ah = ent(lt, 0.4, 0.4, 8)
    tracked(d, (MX, ytop + oh), "CAPABILITY", mono(14), C(INK, 0.48 * ah), 2.2)
    tracked(d, (x0, ytop + oh), "BEFORE  →  AFTER", mono(14), C(INK, 0.48 * ah), 2.2)
    hd = "CHANGE"
    tracked(d, (RIGHT - tracked_w(hd, mono(14), 2.2), ytop + oh), hd, mono(14),
            C(INK, 0.48 * ah), 2.2)

    for i, (name, tag, before, after) in enumerate(ROWS):
        y = ytop + 50 + i * step
        o, a = ent(lt, 0.5 + i * 0.09, 0.45, 16)
        yy = y + o
        is_target = tag == "TARGET"
        d.text((MX, yy + 6), name, font=sf(27, "Semibold" if is_target else "Medium"),
               fill=C(LIME if is_target else INK, a), anchor="ls")

        hairline(d, x0, yy, x0 + bw, yy, 0.08 * a)
        full = bw * before / 100.0
        p = ease_out(clamp((lt - (0.85 + i * 0.11)) / 0.62))
        lost = bw * (before - after) / 100.0 * p
        if full > 0.5:
            d.rounded_rectangle([x0, yy - 5, x0 + full, yy + 5], 3, fill=C(INK, 0.28 * a))
        if lost > 0.5:
            d.rounded_rectangle([x0, yy - 5, x0 + max(3, lost), yy + 5], 3, fill=C(RED, 0.70 * a))

        num = "%g → %g" % (before, after)
        d.text((x0 + bw + 36, yy + 7), num, font=mono(19), fill=C(INK, 0.78 * a), anchor="ls")

        va = clamp((lt - (1.2 + i * 0.11)) / 0.3) * a
        txt = "%+.1f" % (after - before)
        tracked(d, (RIGHT - tracked_w(txt, mono(19, True), 1.0), yy + 7), txt,
                mono(19, True), C(RED, 0.95 * va), 1.0)

    o, a = ent(lt, 2.3, 0.5, 10)
    d.text((MX, 908 + o), "We published it anyway. Collateral damage included.",
           font=sf(26), fill=C(MUTE, 0.95 * a), anchor="ls")

    o, a = ent(lt, 2.5, 0.5, 10)
    tracked(d, (MX, 954 + o), "THE NEGATIVE RESULT IS WHY THE ARCHITECTURE CHANGED",
            mono(14), C(INK, 0.40 * a), 2.4)
    return lay


def scene_modules(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.30, H * 0.60, 820, 0.22))
    scene_rails(d, 3, 5, 1.0)

    o, a = ent(lt, 0.0, 0.45, 14)
    tracked(d, (MX, 196 + o), "CAPABILITY MODULES  ·  ONE BASE, MANY EDITS",
            mono(17), C(LIME, 0.88 * a), 2.4)

    o, a = ent(lt, 0.1, 0.5, 16)
    htext(d, (MX, 278 + o), "A capability became", 74, "Semibold", INK, a)
    o, a = ent(lt, 0.24, 0.5, 16)
    htext(d, (MX, 358 + o), "a thing you can detach.", 74, "Semibold", GREY, a)

    o, a = ent(lt, 0.35, 0.5, 18)
    y0, y1 = 436 + o, 796 + o
    rrect(d, (MX, y0, RIGHT, y1), 10, fill=C(PANEL, 0.92 * a), border=C(INK, 0.13 * a))
    tracked(d, (MX + 44, y0 + 46), "LORA DELTA  +  ITS MEASURED EVIDENCE",
            mono(14), C(INK, 0.52 * a), 2.2)

    # frozen base
    bx0, bx1 = MX + 44, MX + 44 + 320
    rrect(d, (bx0, y0 + 92, bx1, y1 - 44), 8, fill=C(INK, 0.05 * a), border=C(INK, 0.16 * a))
    htext(d, (bx0 + 24, y0 + 160), "Base", 34, "Semibold", INK, a)
    d.text((bx0 + 24, y0 + 196), "frozen, never overwritten", font=sf(20),
           fill=C(MUTE, a), anchor="ls")
    tracked(d, (bx0 + 24, y0 + 230), "SHARED WEIGHTS", mono(12), C(INK, 0.38 * a), 2.0)

    labels = ["python", "javascript", "typescript", "c++", "general"]
    cw, gap, ch = 200, 22, 74
    cx0 = bx1 + 62
    for i, lab in enumerate(labels):
        x = cx0 + i * (cw + gap)
        oo, aa = ent(lt, 0.55 + i * 0.08, 0.45, 18)
        if i == 0:
            # the target module detaches, leaving a labelled empty slot behind
            p = ease_in_out(clamp((lt - 1.75) / 0.7))
            yy = y0 + 150 + oo + 26 * p
            al = aa * (1.0 - 0.45 * p)
            rrect(d, (x, yy, x + cw, yy + ch), 7,
                  fill=C(PANEL, 0.25 * al), border=C(INK, 0.30 * al))
            d.text((x + 20, yy + ch / 2 + 6), lab, font=mono(19),
                   fill=C(INK, 0.52 * al), anchor="ls")
            if p > 0.05:
                hairline(d, x + 18, yy + ch / 2 + 2, x + 18 + 92 * p, yy + ch / 2 + 2,
                         0.45 * al, RED if p > 0.5 else INK, 2)
            tracked(d, (x, y0 + 248 + oo), "DETACHED", mono(12),
                    C(RED, 0.75 * aa * p), 1.8)
        else:
            chip(d, x, y0 + 150 + oo, cw, ch, lab, aa, font=mono(19), dot=True)

    o, a = ent(lt, 1.4, 0.45, 10)
    d.text((cx0, y0 + 292 + o), "attach  ·  detach  ·  compose  ·  measure",
           font=mono(16), fill=C(INK, 0.55 * a), anchor="ls")

    o, a = ent(lt, 1.9, 0.5, 10)
    d.text((MX, 866 + o), "total_loss =  −forget_loss  +  retain_weight · retain_loss",
           font=mono(24), fill=C(INK, 0.78 * a), anchor="ls")

    o, a = ent(lt, 2.15, 0.5, 10)
    d.text((MX, 930 + o), "Attach and detach replace destructive edits. Interference is computed, not assumed.",
           font=sf(25), fill=C(MUTE, 0.95 * a), anchor="ls")
    return lay


def scene_workbench(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.66, H * 0.30, 800, 0.14))
    scene_rails(d, 4, 5, 1.0)

    o, a = ent(lt, 0.0, 0.45, 14)
    tracked(d, (MX, 200 + o), "UNLEARN STUDIO  ·  DESKTOP  ·  LOCAL-FIRST",
            mono(17), C(LIME, 0.88 * a), 2.4)

    o, a = ent(lt, 0.1, 0.5, 16)
    htext(d, (MX, 286 + o), "A workbench,", 74, "Semibold", INK, a)
    o, a = ent(lt, 0.24, 0.5, 16)
    htext(d, (MX, 366 + o), "not a black box.", 74, "Semibold", GREY, a)

    stats = [(89, "PROBES, 24 CATEGORIES"), (110, "TESTS ON TORCH-FREE PATHS")]
    for i, (num, label) in enumerate(stats):
        x = MX + i * 720
        o, a = ent(lt, 0.5 + i * 0.12, 0.5, 16)
        if i > 0:
            hairline(d, x - 90, 470, x - 90, 620, 0.10 * a)
        p = ease_out(clamp((lt - (0.55 + i * 0.12)) / 0.7))
        d.text((x, 578 + o), str(int(round(num * p))), font=sf(96, "Semibold"),
               fill=C(INK, a), anchor="ls")
        tracked(d, (x, 620 + o), label, mono(14), C(INK, 0.55 * a), 2.2)

    labels = ["SAFETENSORS", "PYTORCH", "GGUF", "MODEL FOLDERS"]
    cw, gap, ch = 268, 20, 66
    for i, lab in enumerate(labels):
        o, a = ent(lt, 1.05 + i * 0.1, 0.45, 18)
        chip(d, MX + i * (cw + gap), 716 + o, cw, ch, lab, a, font=mono(18), dot=True)
    o, a = ent(lt, 1.6, 0.45, 18)
    x = MX + len(labels) * (cw + gap)
    chip(d, x, 716 + o, RIGHT - x, ch, "LOCAL ONLY", a, font=mono(18), dashed=True)

    o, a = ent(lt, 1.95, 0.5, 10)
    d.text((MX, 892 + o), "Undo, verified export, and a registry that never calls an unmeasured score evidence.",
           font=sf(25), fill=C(MUTE, 0.95 * a), anchor="ls")
    return lay


def scene_outro(lt):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lay.alpha_composite(glow(W * 0.34, H * 0.52, 940, 0.26))
    scene_rails(d, 5, 5, 1.0)

    o, a = ent(lt, 0.0, 0.6, 22)
    htext(d, (MX, 452 + o), "REMAP", 112, "Bold", INK, a)
    o, a = ent(lt, 0.24, 0.6, 22)
    htext(d, (MX, 574 + o), "STUDIOS", 112, "Bold", GREY, a)

    p = ease_out(clamp((lt - 0.95) / 0.8))
    if p > 0:
        hairline(d, MX, 668, MX + 640 * p, 668, 0.22)

    o, a = ent(lt, 1.3, 0.5, 12)
    tracked(d, (MX, 736 + o), "UNLEARN  ·  RELEARN  ·  MEASURE", mono(17),
            C(LIME, 0.92 * a), 2.6)

    o, a = ent(lt, 1.5, 0.5, 10)
    d.text((MX, 790 + o), "Unlearn Studio — desktop app, early access.", font=sf(28),
           fill=C(MUTE, 0.95 * a), anchor="ls")

    o, a = ent(lt, 1.72, 0.5, 10)
    d.text((RIGHT, 736 + o), "remapstudios.com", font=mono(22),
           fill=C(INK, 0.70 * a), anchor="rs")

    o, a = ent(lt, 1.9, 0.5, 8)
    tracked(d, (RIGHT - tracked_w("DOWNLOAD THE DESKTOP APP", mono(13), 2.2), 790 + o),
            "DOWNLOAD THE DESKTOP APP", mono(13), C(INK, 0.34 * a), 2.2)
    return lay


SCENES = [(0.0, 3.5, scene_hook), (3.5, 8.5, scene_evidence), (8.5, 13.5, scene_modules),
          (13.5, 18.5, scene_workbench), (18.5, DUR, scene_outro)]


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
        times = [float(x) for x in sys.argv[2:]] or [2.6, 6.4, 11.4, 16.6, 21.2]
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

    poster = frame(6.4)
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
