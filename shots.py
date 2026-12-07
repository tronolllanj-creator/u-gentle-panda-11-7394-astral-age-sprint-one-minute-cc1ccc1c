"""Astral Age shots: 8 shots x 7.5 s, 720x1280, built on sky.py helpers."""
import math
import random
from PIL import Image, ImageDraw
from sky import (PALETTES, nebula, draw_stars, glow_spot, draw_traveller,
                 draw_sigil, chrome_ball, chrome_pyramid, title_text,
                 add_vignette, add_grain, to_arr, to_pil, hex2rgb)

W, H = 720, 1280
FPS = 24
SHOT_FRAMES = 180
PALETTE_NAMES = ["A", "B", "C"]
_BASES = {}


def _stars(img, seed, n=300):
    rng = random.Random(seed)
    dr = ImageDraw.Draw(img)
    for _ in range(n):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        b = rng.randint(130, 255)
        if rng.random() < 0.08:
            dr.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(b, b, b))
        else:
            dr.point((x, y), fill=(b, b, b))
    return img


def _sky_base(pal, seed):
    img = Image.new("RGB", (W, H), hex2rgb(pal["bg"]))
    img = nebula(img, pal, seed=seed)
    arr = to_arr(img)
    arr *= 0.72
    img = to_pil(arr)
    img = _stars(img, seed + 1)
    img = draw_stars(img, count=26, seed=seed + 2)
    return img


def _ridge(y_base, amp, freq, phase):
    pts = [(0, H)]
    for x in range(0, W + 10, 10):
        pts.append((x, y_base + int(amp * math.sin(freq * x + phase))))
    pts.append((W, H))
    return pts


def _planet(img, cx, cy, r, pal):
    dr = ImageDraw.Draw(img)
    ring = [cx - int(r * 1.9), cy - 26, cx + int(r * 1.9), cy + 26]
    dr.arc(ring, 180, 360, fill=(200, 210, 230), width=5)
    img = chrome_ball(img, cx, cy, r, pal)
    dr = ImageDraw.Draw(img)
    dr.arc(ring, 0, 180, fill=(235, 242, 255), width=5)
    return img


def _traveller(img, x, feet_y, s, pal, facing=0):
    y = feet_y - int(60 * s)
    return draw_traveller(img, x, y, s, pal, facing=facing)


def _ground(img, y_top, colour):
    dr = ImageDraw.Draw(img)
    dr.polygon([(0, H), (W, H), (W, y_top), (0, y_top)], fill=colour)
    return img


def build_base(n, pal, rng):
    if n == 1:
        img = _sky_base(pal, 10)
        img = _planet(img, 540, 290, 150, pal)
        dr = ImageDraw.Draw(img)
        dr.polygon(_ridge(860, 26, 0.012, 0.7), fill=(42, 21, 72))
        dr.polygon(_ridge(960, 34, 0.010, 2.1), fill=(10, 6, 22))
        img = _traveller(img, 360, 965, 2.2, pal, facing=0)
        img = glow_spot(img, 400, 675, 60, pal["accent"], strength=0.8)
        img = title_text(img, "ASTRAL AGE", pal, y_offset=1088)
    elif n == 2:
        img = _sky_base(pal, 20)
        img = chrome_ball(img, 200, 240, 55, pal)
        img = chrome_ball(img, 470, 190, 38, pal)
        img = _ground(img, 1000, (12, 6, 24))
        dr = ImageDraw.Draw(img)
        neb_b = hex2rgb(pal["neb_b"])
        dark = (neb_b[0] // 2, neb_b[1] // 2, neb_b[2] // 2)
        for i, cx in enumerate([110, 250, 390, 530, 640]):
            h = 260 + (i % 3) * 70
            top = 1000 - h
            dr.polygon([(cx - 42, 1180), (cx, top), (cx + 42, 1180)], fill=dark)
            dr.polygon([(cx - 42, 1180), (cx, top), (cx, 1180)], fill=neb_b)
            dr.line([(cx, top), (cx + 42, 1180)], fill=(255, 255, 255), width=2)
        for i, cx in enumerate([110, 250, 390, 530, 640]):
            h = 260 + (i % 3) * 70
            img = glow_spot(img, cx, 1000 - h + 30, 46, pal["neb_b"], strength=0.5)
        img = _traveller(img, 430, 1120, 1.0, pal, facing=0)
        for fx in (350, 300, 250):
            img = glow_spot(img, fx, 1120, 8, pal["accent"], strength=0.6)
    elif n == 3:
        img = _sky_base(pal, 30)
        for _ in range(10):
            bx = rng.randint(60, W - 60)
            by = rng.randint(80, 900)
            br = rng.randint(40, 110)
            col = pal["accent"] if rng.random() < 0.5 else pal["neb_b"]
            img = glow_spot(img, bx, by, br, col, strength=0.35)
        img = _traveller(img, 360, 1060, 4.0, pal, facing=1)
        img = draw_sigil(img, 360, 545, 26, pal)
    elif n == 4:
        img = _sky_base(pal, 40)
        dr = ImageDraw.Draw(img)
        top_c = hex2rgb(pal["neb_a"])
        bot_c = hex2rgb(pal["gold"])
        for yy in range(480, 700):
            t = (yy - 480) / 220.0
            col = tuple(int(top_c[i] + (bot_c[i] - top_c[i]) * t) for i in range(3))
            dr.line([(0, yy), (W, yy)], fill=col)
        img = _ground(img, 700, (8, 2, 15))
        dr = ImageDraw.Draw(img)
        acc = hex2rgb(pal["accent"])
        for i in range(-5, 6):
            x_bot = W // 2 + i * 150
            dr.line([(W // 2, 700), (x_bot, H)], fill=acc, width=2)
        for j in range(6):
            yy = 700 + int((j ** 1.6) * 22)
            dr.line([(0, yy), (W, yy)], fill=acc, width=1)
        img = chrome_pyramid(img, 200, 420, 70, pal)
        img = chrome_pyramid(img, 500, 340, 90, pal)
        img = chrome_pyramid(img, 380, 520, 55, pal)
        img = chrome_ball(img, 150, 600, 45, pal)
        img = chrome_ball(img, 580, 580, 35, pal)
    elif n == 5:
        img = _sky_base(pal, 50)
        img = draw_sigil(img, 360, 560, 230, pal)
        dr = ImageDraw.Draw(img)
        dr.ellipse([100, 300, 620, 820], outline=hex2rgb(pal["accent"]), width=2)
        img = _ground(img, 1020, (5, 2, 10))
        img = _traveller(img, 360, 1060, 2.0, pal, facing=0)
        img = glow_spot(img, 360, 1010, 130, pal["accent"], strength=0.5)
    elif n == 6:
        img = _sky_base(pal, 60)
        dr = ImageDraw.Draw(img)
        na = hex2rgb(pal["neb_a"])
        nb = hex2rgb(pal["neb_b"])
        for i in range(12):
            r = 60 + i * 30
            col = na if i % 2 == 0 else nb
            dr.arc([360 - r, 420 - r, 360 + r, 420 + r], i * 30, i * 30 + 270,
                   fill=col, width=3)
        img = _ground(img, 1080, (10, 4, 18))
        img = _traveller(img, 360, 1100, 2.0, pal, facing=0)
        for k in range(8):
            t = k / 7.0
            bx = int(396 + (360 - 396) * t + 60 * math.sin(t * 9))
            by = int(836 + (150 - 836) * t)
            img = glow_spot(img, bx, by, 26 + int(34 * (1 - t)),
                             pal["accent"], strength=0.7)
    elif n == 7:
        img = _sky_base(pal, 70)
        img = _ground(img, 830, (4, 14, 20))
        dr = ImageDraw.Draw(img)
        for k, (x0, col, edge) in enumerate([
                (150, (20, 140, 96), (110, 255, 200)),
                (330, (60, 80, 190), (150, 160, 255)),
                (510, (20, 140, 96), (110, 255, 200))]):
            top_edge = [(x0 + int(22 * math.sin(y * 0.02 + k)), y)
                        for y in range(150, 830, 20)]
            bot_edge = [(x0 + 34 + int(22 * math.sin(y * 0.02 + k + 1)), y)
                        for y in range(830, 150, -20)]
            dr.polygon(top_edge + bot_edge, fill=col)
            dr.line(top_edge, fill=edge, width=2)
        for j in range(12):
            yy = 830 + j * 37
            t = j / 11.0
            col = (int(10 + 30 * t), int(40 + 30 * t), int(60 + 20 * t))
            dr.rectangle([0, yy, W, yy + 18], fill=col)
        acc = hex2rgb(pal["accent"])
        for x0 in (150, 330, 510):
            for j in range(4):
                yy = 870 + j * 90
                dr.line([(x0 - 40, yy), (x0 + 40, yy)], fill=acc, width=3)
        cx0, cy0 = 500, 300
        raw = [(500, 200), (460, 250), (540, 250), (420, 320), (580, 320),
               (500, 300), (500, 380), (470, 420), (530, 420)]
        stars = [(cx0 + int((x - 500) * 1.3), cy0 + int((y - 300) * 1.3))
                 for (x, y) in raw]
        for a, b in [(0, 1), (0, 2), (1, 3), (2, 4), (0, 5), (5, 6), (6, 7), (6, 8)]:
            dr.line([stars[a], stars[b]], fill=acc, width=2)
        for (sx, sy) in stars:
            dr.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(255, 255, 255))
        img = glow_spot(img, stars[0][0], stars[0][1], 46, pal["accent"], strength=0.7)
    elif n == 8:
        img = _sky_base(pal, 80)
        img = _planet(img, 540, 290, 150, pal)
        dr = ImageDraw.Draw(img)
        dr.polygon(_ridge(860, 26, 0.012, 0.7), fill=(42, 21, 72))
        dr.polygon(_ridge(960, 34, 0.010, 2.1), fill=(10, 6, 22))
        img = glow_spot(img, 360, 240, 110, pal["accent"], strength=1.0)
        dr = ImageDraw.Draw(img)
        dr.line([(320, 240), (400, 240)], fill=(255, 255, 255), width=2)
        dr.line([(360, 200), (360, 280)], fill=(255, 255, 255), width=2)
        img = _traveller(img, 360, 965, 2.2, pal, facing=1)
        img = glow_spot(img, 316, 679, 60, pal["accent"], strength=0.8)
        img = title_text(img, "ASTRAL AGE - EPISODE 1", pal, y_offset=1088)
        img = title_text(img, "THE FIRST STAR", pal, y_offset=1165)
    return img


def shot_1(base, t01, pal, rng):
    return apply_motion(base, t01, 0)


def shot_2(base, t01, pal, rng):
    return apply_motion(base, t01, 1)


def shot_3(base, t01, pal, rng):
    return apply_motion(base, t01, 2)


def shot_4(base, t01, pal, rng):
    return apply_motion(base, t01, 3)


def shot_5(base, t01, pal, rng):
    return apply_motion(base, t01, 4)


def shot_6(base, t01, pal, rng):
    return apply_motion(base, t01, 5)


def shot_7(base, t01, pal, rng):
    return apply_motion(base, t01, 6)


def shot_8(base, t01, pal, rng):
    return apply_motion(base, t01, 7)


SHOTS = [shot_1, shot_2, shot_3, shot_4, shot_5, shot_6, shot_7, shot_8]


def apply_motion(base, t01, index):
    w, h = base.size
    scale = 1.0 + 0.06 * t01
    dx = int(7 * math.sin(t01 * math.pi * 2 + index))
    dy = int(5 * math.cos(t01 * math.pi + index))
    nw, nh = int(w * scale), int(h * scale)
    resized = base.resize((nw, nh), Image.BICUBIC)
    left = max(0, min(nw - w, (nw - w) // 2 + dx))
    top = max(0, min(nh - h, (nh - h) // 2 + dy))
    return resized.crop((left, top, left + w, top + h))


def render_shot(n, t01, pal_name):
    key = (n, pal_name)
    if key not in _BASES:
        pal = PALETTES[pal_name]
        rng = random.Random(42 + n * 13)
        base = build_base(n, pal, rng)
        base = add_vignette(base, 0.35)
        base = add_grain(base, seed=n * 33, intensity=0.02)
        _BASES[key] = base
    base = _BASES[key]
    pal = PALETTES[pal_name]
    rng = random.Random(100 + int(t01 * 1000))
    return SHOTS[n - 1](base, t01, pal, rng)
