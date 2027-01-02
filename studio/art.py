"""Scene artwork for the Shorts, drawn from scratch with Pillow (no stock images, no AI).

    python studio/art.py <spec.json> <out-dir>

spec.json: {"look": "kael"|"tech", "palette": n, "font": "path.ttf",
            "scenes": [{"show": "...", "say": "...", "art": {...}}, ...]}
Draws at 2160x3840 and writes scene-<i>.png at 1620x2880 (1.5x the video, room for the camera to push in)
and particles.png (1080x3840, a seamless loop of floating embers or light dots).

Kael art:  {"set": "mountain|court|tavern|forest|cliff|village|camp",
            "kael": "center|left|right|sit|far|none", "aura": "blue|red|gold",
            "prop": "cup|cards|handle|candles|none", "champion": true|false}
Tech art:  {"icon": "phone|chip|chat|sparkle|lock|camera|bolt|battery|wifi|eye|globe|search|warning|question|keyboard"}
"""
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 2160, 3840


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def vgrad(top, bottom, size=(W, H)):
    w, h = size
    col = Image.new('RGB', (1, 256))
    for y in range(256):
        col.putpixel((0, y), mix(top, bottom, y / 255))
    return col.resize((w, h), Image.BILINEAR).convert('RGBA')


def layer():
    return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def blur(img, r):
    return fastblur(img, r)


def paste(base, top):
    base.alpha_composite(top)


def glow_blob(base, xy, r, color, alpha=160, soft=None):
    """A soft round light, blurred on a small patch (fast)."""
    soft = soft or r * 0.6
    pad = int(r + soft * 2.5)
    x, y = xy
    patch = Image.new('RGBA', (pad * 2, pad * 2), color + (0,))
    ImageDraw.Draw(patch).ellipse((pad - r, pad - r, pad + r, pad + r), fill=color + (alpha,))
    small = patch.resize((max(1, pad // 4), max(1, pad // 4)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(soft / 8))
    patch = small.resize((pad * 2, pad * 2), Image.BILINEAR)
    base.alpha_composite(patch, (int(x - pad), int(y - pad))) if 0 <= x - pad and 0 <= y - pad and x + pad <= W and y + pad <= H else _paste_clip(base, patch, int(x - pad), int(y - pad))


def _paste_clip(base, patch, ox, oy):
    l = layer()
    l.paste(patch, (ox, oy), patch)
    paste(base, l)


def fastblur(img, r):
    """Blur by shrinking, blurring and growing back: close to a big Gaussian, many times faster."""
    f = 4 if r > 24 else 1
    if f == 1:
        return img.filter(ImageFilter.GaussianBlur(r))
    small = img.resize((img.width // f, img.height // f), Image.BILINEAR).filter(ImageFilter.GaussianBlur(r / f))
    return small.resize(img.size, Image.BILINEAR)


def fog(base, y, height, alpha=60, color=(190, 205, 220)):
    l = layer()
    ImageDraw.Draw(l).rectangle((-200, y, W + 200, y + height), fill=color + (alpha,))
    paste(base, blur(l, height * 0.45))


def ridge(base, rng, base_y, amp, color, peaks=6):
    pts = [(-50, H)]
    n = peaks * 2
    for i in range(n + 1):
        x = W * i / n
        up = amp * rng.uniform(0.55, 1.0) if i % 2 else amp * rng.uniform(0.0, 0.3)
        pts.append((x, base_y - up))
    rough = [pts[0]]
    for (x1, y1), (x2, y2) in zip(pts[1:], pts[2:]):
        rough.append((x1, y1))
        for k in range(1, 4):
            t = k / 4
            rough.append((x1 + (x2 - x1) * t, y1 + (y2 - y1) * t + rng.uniform(-amp, amp) * 0.06))
    rough += [pts[-1], (W + 50, H)]
    l = layer()
    ImageDraw.Draw(l).polygon(rough, fill=color + (255,))
    paste(base, l)


def stars(base, rng, count, top, bottom):
    l = layer()
    d = ImageDraw.Draw(l)
    for _ in range(count):
        x, y, r = rng.uniform(0, W), rng.uniform(top, bottom), rng.uniform(1.5, 4)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(230, 235, 255, rng.randint(80, 220)))
    paste(base, l)


def moon(base, x, y, r):
    glow_blob(base, (x, y), r * 3.2, (150, 175, 220), 70)
    glow_blob(base, (x, y), r * 1.6, (210, 220, 240), 110)
    l = layer()
    ImageDraw.Draw(l).ellipse((x - r, y - r, x + r, y + r), fill=(235, 238, 245, 255))
    paste(base, l)


# ---------- figures (drawn in units: 100 = full height, x centred on 0) ----------

COAT = [(-5.5, 13), (-9.5, 15.8), (-12.2, 18.5), (-12.6, 27), (-11.4, 41), (-11.8, 44), (-13.6, 58),
        (-16.2, 76), (-19.5, 95), (-15.5, 93), (-12, 96.5), (-8, 93.5), (-4, 96.5), (0, 93), (4, 96), (9, 92),
        (15, 95.5), (21, 91), (28, 93.5), (25, 84), (20.5, 72), (16.5, 58), (13.2, 44), (12.6, 41),
        (13, 27), (12.6, 18.5), (10, 15.8), (5.5, 13)]
SLEEVES = [[(-12.2, 19), (-14.6, 26), (-15.4, 46), (-14, 56), (-11.5, 55), (-11.6, 44)],
           [(12.6, 19), (15, 26), (15.8, 46), (14.4, 56), (11.9, 55), (12, 44)]]
HAIR = [(-5.9, 6), (-6.1, 2.5), (-4, 0.4), (-1, -0.7), (2.5, -0.4), (5, 1.1), (6.1, 4), (5.6, 6.6),
        (3.6, 4.4), (2, 6.3), (0.5, 4.5), (-1.5, 6.6), (-3, 4.7), (-4.5, 6.9)]
SCARF_FACE = [(-5.9, 8.6), (5.9, 8.6), (6.4, 11), (7.1, 14.6), (-7.1, 14.6), (-6.4, 11)]
SCARF_TAIL = [(5, 12), (14, 11), (24, 13.5), (31, 12.5), (27, 16), (18, 17.5), (8, 16.6)]
AURA = {'blue': (80, 145, 255), 'red': (235, 60, 50), 'gold': (255, 190, 80)}


def figure_pts(pts, cx, top, h, flip=False):
    u = h / 100
    return [(cx + (-x if flip else x) * u, top + y * u) for x, y in pts]


def draw_kael(base, cx, top, h, aura='blue', rim=(170, 200, 255), flip=False):
    u = h / 100
    fig, mask = layer(), Image.new('L', (W, H), 0)
    df, dm = ImageDraw.Draw(fig), ImageDraw.Draw(mask)
    body = (10, 11, 14, 255)
    P = lambda pts: figure_pts(pts, cx, top, h, flip)
    # sword handle over the shoulder, behind the body
    a, b = P([(5, 21), (-10, -5)])
    df.line([a, b], fill=(74, 50, 30, 255), width=max(3, int(2.6 * u)))
    dm.line([a, b], fill=255, width=max(3, int(2.6 * u)))
    g1, g2 = P([(-0.5, 19), (6, 13.5)])
    df.line([g1, g2], fill=(95, 95, 102, 255), width=max(2, int(1.4 * u)))
    for shape in [COAT, HAIR] + SLEEVES:
        df.polygon(P(shape), fill=body)
        dm.polygon(P(shape), fill=255)
    hx, hy = P([(0, 7.2)])[0]
    df.ellipse((hx - 5.6 * u, hy - 5.6 * u, hx + 5.6 * u, hy + 5.6 * u), fill=body)
    dm.ellipse((hx - 5.6 * u, hy - 5.6 * u, hx + 5.6 * u, hy + 5.6 * u), fill=255)
    for bx in ((-8.2, -2.6), (3, 8.6)):
        (x1, y1), (x2, y2) = P([(bx[0], 95), (bx[1], 100)])
        df.rectangle((min(x1, x2), y1, max(x1, x2), y2), fill=body)
        dm.rectangle((min(x1, x2), y1, max(x1, x2), y2), fill=255)
    # aura behind him
    soft = fastblur(mask, h * 0.05).point(lambda v: min(255, v * 2))
    wide = fastblur(mask, h * 0.14).point(lambda v: min(255, int(v * 1.6)))
    col = AURA.get(aura, AURA['blue'])
    for m, strength in ((wide, 0.55), (soft, 0.9)):
        l = Image.new('RGBA', (W, H), col + (0,))
        l.putalpha(m.point(lambda v: int(v * strength)))
        paste(base, l)
    paste(base, fig)
    # rim light on the lit side
    k = max(2, int(h * 0.006))
    edge = ImageChops.subtract(mask, ImageChops.offset(mask, k if flip else -k, 0))
    rl = Image.new('RGBA', (W, H), rim + (0,))
    rl.putalpha(edge.filter(ImageFilter.GaussianBlur(k * 0.8)))
    paste(base, rl)
    # scarf, then the calm glowing eyes
    sc = layer()
    ds = ImageDraw.Draw(sc)
    ds.polygon(P(SCARF_FACE), fill=(118, 18, 24, 255))
    ds.polygon(P(SCARF_TAIL), fill=(104, 14, 20, 255))
    paste(base, sc)
    eyes = layer()
    de = ImageDraw.Draw(eyes)
    for ex in ((-3.6, -1.4), (1.4, 3.6)):
        (x1, y1), (x2, y2) = P([(ex[0], 6.7), (ex[1], 7.5)])
        de.rectangle((min(x1, x2), y1, max(x1, x2), y2), fill=(205, 225, 255, 255))
    paste(base, blur(eyes, u * 1.2))
    paste(base, eyes)


def draw_champion(base, cx, top, h):
    u = h / 100
    l = layer()
    d = ImageDraw.Draw(l)
    body = (16, 13, 13, 255)
    P = lambda pts: figure_pts(pts, cx, top, h)
    for shape in ([(-12, 16), (12, 16), (10, 50), (-10, 50)], [(-11, 50), (11, 50), (13, 62), (-13, 62)],
                  [(-10, 62), (-3, 62), (-4, 97), (-11, 97)], [(3, 62), (10, 62), (12, 97), (5, 97)],
                  [(-1.5, 2), (1.5, 2), (0, -5)]):
        d.polygon(P(shape), fill=body)
    for (x, y, r) in ((0, 8, 6.2), (-12, 18.5, 5), (12, 18.5, 5)):
        (px, py), = P([(x, y)])
        d.ellipse((px - r * u, py - r * u, px + r * u, py + r * u), fill=body)
    a, b = P([(10, 19), (21, -1)])
    d.line([a, b], fill=body, width=int(5 * u))
    paste(base, l)
    blade = layer()
    s1, s2 = P([(21, -1), (44, -40)])
    ImageDraw.Draw(blade).line([s1, s2], fill=(190, 200, 215, 255), width=max(3, int(2.4 * u)))
    paste(base, blur(blade, u * 1.5))
    paste(base, blade)
    g = layer()
    ImageDraw.Draw(g).line(P([(17, 0.5), (25, -4)]), fill=(120, 100, 60, 255), width=max(2, int(1.6 * u)))
    paste(base, g)


# ---------- props ----------

def table(base, y):
    l = layer()
    d = ImageDraw.Draw(l)
    d.polygon([(-100, y + 40), (W + 100, y + 40), (W + 100, H), (-100, H)], fill=(34, 22, 14, 255))
    d.polygon([(-100, y), (W + 100, y), (W + 100, y + 60), (-100, y + 60)], fill=(58, 38, 22, 255))
    d.line([(-100, y), (W + 100, y)], fill=(150, 100, 55, 255), width=6)
    paste(base, l)


def cup(base, x, y, s=1.0):
    l = layer()
    d = ImageDraw.Draw(l)
    w, h = 170 * s, 150 * s
    d.polygon([(x - w / 2, y - h), (x + w / 2, y - h), (x + w * 0.38, y), (x - w * 0.38, y)], fill=(210, 198, 180, 255))
    d.polygon([(x - w / 2, y - h), (x - w * 0.1, y - h), (x - w * 0.02, y), (x - w * 0.38, y)], fill=(235, 226, 210, 255))
    d.ellipse((x - w / 2, y - h - 18 * s, x + w / 2, y - h + 18 * s), fill=(120, 80, 40, 255), outline=(225, 215, 200, 255), width=int(6 * s))
    d.ellipse((x - w * 0.55, y - 14 * s, x + w * 0.55, y + 18 * s), fill=(190, 180, 165, 255))
    paste(base, l)
    st = layer()
    ds = ImageDraw.Draw(st)
    for k in (-1, 0, 1):
        pts = [(x + k * 40 * s + 22 * s * math.sin(t / 7), y - h - 30 * s - t * 9 * s) for t in range(40)]
        ds.line(pts, fill=(255, 255, 255, 120), width=int(10 * s))
    paste(base, blur(st, 14 * s))


def candles(base, x, y, n=3):
    for i in range(n):
        cx, hgt = x + i * 110, 180 + (i % 2) * 80
        l = layer()
        d = ImageDraw.Draw(l)
        d.rectangle((cx - 26, y - hgt, cx + 26, y), fill=(225, 210, 180, 255))
        paste(base, l)
        glow_blob(base, (cx, y - hgt - 40), 260, (255, 160, 70), 110)
        f = layer()
        ImageDraw.Draw(f).ellipse((cx - 16, y - hgt - 80, cx + 16, y - hgt - 4), fill=(255, 220, 140, 255))
        paste(base, f)


def cards(base, x, y):
    for i in range(5):
        c = Image.new('RGBA', (300, 440), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, 299, 439), 26, fill=(236, 226, 205, 255), outline=(90, 70, 50, 255), width=5)
        red = i % 2 == 0
        col = (170, 30, 35, 255) if red else (25, 25, 30, 255)
        d.polygon([(150, 150), (200, 220), (150, 290), (100, 220)], fill=col)
        c = c.rotate(-40 + i * 20, expand=True, resample=Image.BICUBIC)
        base.alpha_composite(c, (int(x - c.width / 2 + (i - 2) * 95), int(y - c.height / 2 - abs(i - 2) * -20)))


def handle(base):
    l = layer()
    d = ImageDraw.Draw(l)
    a, b = (420, 3300), (1800, 900)
    d.line([a, b], fill=(92, 62, 36, 255), width=230)
    d.line([(a[0] + 60, a[1] - 40), (b[0] + 60, b[1] - 40)], fill=(130, 90, 52, 255), width=40)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    nx, ny = -math.sin(ang), math.cos(ang)
    for t in [i / 26 for i in range(2, 25)]:
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        d.line([(px - nx * 80, py - ny * 80), (px + nx * 80, py + ny * 80)], fill=(48, 30, 16, 255), width=9)
    paste(base, blur(l, 2))
    paste(base, l)


# ---------- Kael sets ----------

def set_sky(base, rng, top=(8, 12, 26), bottom=(44, 58, 78), moon_at=(1560, 820, 150)):
    paste(base, vgrad(top, bottom))
    stars(base, rng, 160, 0, 1900)
    if moon_at:
        moon(base, *moon_at)


def kael_scene(spec, idx, rng):
    art = spec.get('art') or {}
    sets = ['mountain', 'court', 'tavern', 'forest', 'cliff', 'village', 'camp']
    name = art.get('set') or sets[idx % len(sets)]
    pose = art.get('kael', 'center')
    aura = art.get('aura', 'blue')
    prop = art.get('prop', 'none')
    base = layer()
    rim = (170, 200, 255)
    fg = []
    if name == 'court':
        paste(base, vgrad((14, 12, 16), (46, 36, 32)))
        for x in (260, 760, 1400, 1900):
            glow_blob(base, (x, 900), 220, (150, 185, 235), 60)
            l = layer()
            ImageDraw.Draw(l).polygon([(x - 90, 500), (x + 90, 500), (x + 420, 3000), (x - 240, 3000)], fill=(160, 190, 235, 28))
            paste(base, blur(l, 50))
        l = layer()
        d = ImageDraw.Draw(l)
        for x in (120, 620, 1540, 2040):
            d.rectangle((x - 110, 300, x + 110, 3300), fill=(28, 24, 26, 255))
            d.rectangle((x - 150, 260, x + 150, 340), fill=(36, 31, 32, 255))
        d.polygon([(880, 2300), (1280, 2300), (1240, 1500), (1080, 1380), (920, 1500)], fill=(24, 18, 18, 255))
        d.rectangle((-50, 3150, W + 50, H), fill=(30, 25, 24, 255))
        paste(base, l)
        for x in (420, 1740):
            glow_blob(base, (x, 1500), 300, (255, 150, 60), 120)
        rim = (255, 180, 110)
    elif name == 'tavern':
        paste(base, vgrad((26, 17, 12), (62, 40, 24)))
        l = layer()
        d = ImageDraw.Draw(l)
        for y in range(0, H, 190):
            d.line([(0, y), (W, y)], fill=(20, 12, 8, 255), width=8)
        d.rectangle((1380, 700, 1900, 1400), fill=(40, 60, 90, 255))
        d.line([(1640, 700), (1640, 1400)], fill=(20, 12, 8, 255), width=22)
        d.line([(1380, 1050), (1900, 1050)], fill=(20, 12, 8, 255), width=22)
        paste(base, l)
        glow_blob(base, (1640, 1050), 420, (120, 150, 210), 60)
        glow_blob(base, (400, 2000), 700, (255, 150, 60), 70)
        rim = (255, 175, 100)
    elif name == 'forest':
        set_sky(base, rng, (6, 12, 18), (28, 44, 48), (1100, 700, 120))
        for depth, col in ((0.35, (26, 38, 42)), (0.6, (16, 24, 28)), (1.0, (8, 12, 14))):
            l = layer()
            d = ImageDraw.Draw(l)
            for _ in range(7):
                x = rng.uniform(-100, W + 100)
                w = rng.uniform(60, 180) * depth
                d.rectangle((x - w / 2, 0, x + w / 2, H), fill=col + (255,))
            paste(base, l)
            fog(base, 2700 - depth * 500, 500, 45)
    elif name == 'cliff':
        set_sky(base, rng)
        ridge(base, rng, 2100, 350, (32, 42, 56), 5)
        fog(base, 2000, 700, 70)
        l = layer()
        d = ImageDraw.Draw(l)
        d.polygon([(-100, 2500), (700, 2460), (820, 2600), (760, H), (-100, H)], fill=(12, 16, 22, 255))
        d.polygon([(1400, 2250), (W + 100, 2200), (W + 100, H), (1340, H), (1300, 2500)], fill=(12, 16, 22, 255))
        paste(base, l)
        fog(base, 3100, 800, 110)
        if pose == 'center':
            pose = 'cliff'
    elif name == 'village':
        set_sky(base, rng, (18, 18, 34), (86, 62, 64), (560, 760, 120))
        l = layer()
        d = ImageDraw.Draw(l)
        d.rectangle((960, 1700, 1200, 3200), fill=(14, 12, 14, 255))
        for _ in range(60):
            x, y, r = rng.uniform(300, 1860), rng.uniform(900, 1900), rng.uniform(140, 300)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(16, 14, 16, 255))
        for hx in (120, 1700):
            d.rectangle((hx, 2700, hx + 380, 3200), fill=(20, 16, 18, 255))
            d.polygon([(hx - 40, 2700), (hx + 190, 2480), (hx + 420, 2700)], fill=(20, 16, 18, 255))
        d.rectangle((-50, 3150, W + 50, H), fill=(14, 12, 14, 255))
        paste(base, l)
        for hx in (230, 1810):
            glow_blob(base, (hx + 60, 2900), 90, (255, 180, 90), 200, 40)
    elif name == 'camp':
        set_sky(base, rng, (6, 10, 16), (24, 30, 36), (1700, 600, 100))
        ridge(base, rng, 2500, 500, (14, 18, 22), 4)
        glow_blob(base, (1080, 3400), 900, (255, 120, 40), 110)
        glow_blob(base, (1080, 3450), 260, (255, 200, 110), 200)
        rim = (255, 160, 90)
    else:  # mountain
        set_sky(base, rng)
        ridge(base, rng, 2000, 700, (36, 48, 64), 5)
        fog(base, 1900, 500, 60)
        ridge(base, rng, 2500, 500, (22, 30, 42), 6)
        fog(base, 2450, 500, 70)
        ridge(base, rng, 3000, 300, (12, 17, 26), 7)

    if art.get('champion'):
        draw_champion(base, 620, 1500, 1900)
        if pose == 'center':
            pose = 'right'
    if pose == 'center':
        draw_kael(base, 1080, 1520, 2000, aura, rim)
    elif pose in ('left', 'right'):
        draw_kael(base, 700 if pose == 'left' else 1500, 1560, 1950, aura, rim, flip=pose == 'right')
    elif pose == 'sit':
        draw_kael(base, 1080, 1450, 1900, aura, rim)
        table(base, 2400)
    elif pose == 'far':
        draw_kael(base, 1080, 2000, 700, aura, rim)
    elif pose == 'cliff':
        draw_kael(base, 1750, 1650, 600, aura, rim)

    if prop == 'cup':
        if pose != 'sit':
            table(base, 2900)
        cup(base, 1500, 2700 if pose == 'sit' else 3200, 1.6)
    elif prop == 'cards':
        if pose != 'sit':
            table(base, 2900)
        cards(base, 1080, 3200)
    elif prop == 'candles':
        candles(base, 250, 2560 if pose == 'sit' else 3000)
    elif prop == 'handle':
        handle(base)
    if name in ('mountain', 'forest', 'cliff'):
        fog(base, 3300, 700, 90)
    return base


# ---------- tech look ----------

NEON = [(0, 229, 255), (255, 64, 160), (255, 214, 0), (60, 255, 140), (150, 110, 255), (255, 120, 40)]
KEYWORDS = [
    ('phone', 'iphone android phone screen app tap'), ('chat', 'chatgpt chat message gemini claude assistant reply'),
    ('lock', 'password privacy hack secure scam safe protect'), ('camera', 'photo camera picture scan image selfie'),
    ('battery', 'battery charge charging'), ('wifi', 'wifi internet signal network'),
    ('search', 'search google find look up'), ('warning', 'mistake stop never danger wrong fail'),
    ('bolt', 'fast speed power instant quick'), ('eye', 'see watch look spot notice'),
    ('globe', 'world country everyone global'), ('keyboard', 'type typing keyboard letters word space trackpad cursor'),
    ('chip', 'chip computer laptop processor pc model'), ('question', 'why how what ?'),
    ('sparkle', 'ai smart new feature secret hidden'),
]


def pick_icon(scene, previous=None):
    """The icon for a scene: words in the on-screen text first, then the narration; never the previous scene's icon."""
    found = []
    for text in (scene.get('show', ''), scene.get('say', '')):
        text = ' ' + text.lower()
        for icon, words in KEYWORDS:
            if icon not in found and any((' ' + w) in text for w in words.split()):
                found.append(icon)
    for icon in found + ['sparkle', 'bolt', 'eye', 'question']:
        if icon != previous:
            return icon


def draw_icon(d, name, cx, cy, s, col, lw, font):
    c = col + (255,)
    R = lambda x1, y1, x2, y2, r=0.08: d.rounded_rectangle((cx + x1 * s, cy + y1 * s, cx + x2 * s, cy + y2 * s), r * s, outline=c, width=lw)
    C = lambda x, y, r, **k: d.ellipse((cx + (x - r) * s, cy + (y - r) * s, cx + (x + r) * s, cy + (y + r) * s), outline=c, width=lw, **k)
    L = lambda *pts: d.line([(cx + x * s, cy + y * s) for x, y in pts], fill=c, width=lw, joint='curve')
    A = lambda x, y, r, a1, a2: d.arc((cx + (x - r) * s, cy + (y - r) * s, cx + (x + r) * s, cy + (y + r) * s), a1, a2, fill=c, width=lw)
    if name == 'phone':
        R(-0.28, -0.5, 0.28, 0.5, 0.09); L((-0.08, -0.4), (0.08, -0.4)); C(0, 0.38, 0.045)
    elif name == 'chip':
        R(-0.3, -0.3, 0.3, 0.3, 0.05); R(-0.14, -0.14, 0.14, 0.14, 0.02)
        for k in (-0.18, 0, 0.18):
            L((k, -0.3), (k, -0.45)); L((k, 0.3), (k, 0.45)); L((-0.3, k), (-0.45, k)); L((0.3, k), (0.45, k))
    elif name == 'chat':
        R(-0.45, -0.32, 0.45, 0.22, 0.12); L((-0.2, 0.22), (-0.3, 0.42), (0.0, 0.22))
        for k in (-0.2, 0, 0.2):
            d.ellipse((cx + (k - 0.045) * s, cy - 0.095 * s, cx + (k + 0.045) * s, cy - 0.005 * s), fill=c)
    elif name == 'lock':
        R(-0.32, -0.05, 0.32, 0.45, 0.07); A(0, -0.05, 0.22, 180, 360); L((-0.22, -0.05), (-0.22, 0.0)); L((0.22, -0.05), (0.22, 0.0))
        C(0, 0.16, 0.05); L((0, 0.2), (0, 0.3))
    elif name == 'camera':
        R(-0.45, -0.25, 0.45, 0.32, 0.08); C(0, 0.04, 0.18); L((-0.16, -0.25), (-0.1, -0.36), (0.1, -0.36), (0.16, -0.25))
    elif name == 'bolt':
        L((0.08, -0.5), (-0.22, 0.05), (0.02, 0.05), (-0.08, 0.5), (0.24, -0.08), (0.0, -0.08), (0.08, -0.5))
    elif name == 'battery':
        R(-0.42, -0.22, 0.36, 0.22, 0.05); L((0.42, -0.08), (0.42, 0.08))
        for k in range(3):
            d.rectangle((cx + (-0.32 + k * 0.22) * s, cy - 0.12 * s, cx + (-0.16 + k * 0.22) * s, cy + 0.12 * s), fill=c)
    elif name == 'wifi':
        for r in (0.45, 0.3, 0.15):
            A(0, 0.3, r, 225, 315)
        d.ellipse((cx - 0.05 * s, cy + 0.25 * s, cx + 0.05 * s, cy + 0.35 * s), fill=c)
    elif name == 'eye':
        A(0, 0.35, 0.55, 218, 322); A(0, -0.35, 0.55, 38, 142); C(0, 0, 0.13)
    elif name == 'globe':
        C(0, 0, 0.42)
        d.ellipse((cx - 0.18 * s, cy - 0.42 * s, cx + 0.18 * s, cy + 0.42 * s), outline=c, width=lw)
        L((-0.42, 0), (0.42, 0)); L((-0.36, -0.2), (0.36, -0.2)); L((-0.36, 0.2), (0.36, 0.2))
    elif name == 'search':
        C(-0.08, -0.08, 0.28); L((0.13, 0.13), (0.4, 0.4))
    elif name == 'warning':
        L((0, -0.45), (0.46, 0.38), (-0.46, 0.38), (0, -0.45)); L((0, -0.15), (0, 0.12))
        d.ellipse((cx - 0.04 * s, cy + 0.2 * s, cx + 0.04 * s, cy + 0.28 * s), fill=c)
    elif name == 'keyboard':
        R(-0.48, -0.25, 0.48, 0.25, 0.05)
        for row in range(3):
            for k in range(7 - (row == 2) * 4):
                x = -0.38 + k * 0.127 + (row == 2) * 0.19
                y = -0.14 + row * 0.13
                d.rectangle((cx + x * s, cy + y * s, cx + (x + 0.07) * s, cy + (y + 0.06) * s), fill=c)
    elif name == 'question':
        f = ImageFont.truetype(font, int(s * 0.95))
        d.text((cx, cy), '?', font=f, fill=c, anchor='mm')
    else:  # sparkle
        def star(x, y, r):
            pts = []
            for k in range(8):
                rr = r if k % 2 == 0 else r * 0.28
                a = math.pi / 4 * k - math.pi / 2
                pts.append((cx + (x + rr * math.cos(a)) * s, cy + (y + rr * math.sin(a)) * s))
            d.polygon(pts, fill=c)
        star(-0.05, 0.02, 0.42); star(0.3, -0.3, 0.14); star(0.3, 0.32, 0.09)


def tech_scene(spec, idx, rng, palette, font, previous=None):
    art = spec.get('art') or {}
    icon = art.get('icon') or pick_icon(spec, previous)
    spec['_icon'] = icon
    col = NEON[(palette + idx) % len(NEON)]
    base = vgrad(mix((8, 6, 24), col, 0.18), (4, 4, 10))
    glow_blob(base, (1080, 1900), 900, col, 70)
    # perspective neon floor
    g = layer()
    d = ImageDraw.Draw(g)
    hz, vp = 2600, (1080, 2600)
    for k in range(-14, 15):
        d.line([vp, (1080 + k * 420, H + 200)], fill=col + (150,), width=5)
    y, step = hz, 20
    while y < H:
        d.line([(0, y), (W, y)], fill=col + (150,), width=5)
        step *= 1.35
        y += step
    fade = Image.new('L', (W, H), 0)
    ImageDraw.Draw(fade).rectangle((0, hz, W, H), fill=255)
    fade = fastblur(fade, 200)
    g.putalpha(ImageChops.multiply(g.getchannel('A'), fade))
    paste(base, blur(g, 10))
    paste(base, g)
    # floating rings and dots
    r = layer()
    dr = ImageDraw.Draw(r)
    for _ in range(14):
        x, y, rad = rng.uniform(0, W), rng.uniform(0, 2500), rng.uniform(20, 90)
        dr.ellipse((x - rad, y - rad, x + rad, y + rad), outline=col + (rng.randint(40, 110),), width=6)
    for rad in (560, 700):
        dr.ellipse((1080 - rad, 1900 - rad, 1080 + rad, 1900 + rad), outline=col + (60,), width=8)
    paste(base, r)
    # the big glowing icon
    ic = layer()
    draw_icon(ImageDraw.Draw(ic), icon, 1080, 1900, 900, col, 44, font)
    paste(base, blur(ic, 60))
    paste(base, blur(ic, 18))
    white = layer()
    draw_icon(ImageDraw.Draw(white), icon, 1080, 1900, 900, mix(col, (255, 255, 255), 0.65), 22, font)
    paste(base, ic)
    paste(base, white)
    return base


def vignette(img, strength=0.6):
    """Darken the edges so the eye goes to the middle."""
    m = Image.new('L', (270, 480), 0)
    ImageDraw.Draw(m).ellipse((-40, 20, 310, 460), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(70)).resize((W, H), Image.BILINEAR)
    dark = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dark.putalpha(m.point(lambda v: int((255 - v) * strength)))
    img.alpha_composite(dark)
    return img


def particles(look, rng):
    half = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(half)
    colors = [(255, 170, 80), (255, 120, 50), (200, 220, 255)] if look == 'kael' else [(120, 230, 255), (255, 255, 255)]
    for _ in range(70):
        x, y, r = rng.uniform(0, 1080), rng.uniform(0, 1920), rng.uniform(1.5, 5)
        d.ellipse((x - r, y - r, x + r, y + r), fill=rng.choice(colors) + (rng.randint(120, 255),))
    half = Image.alpha_composite(blur(half, 3), half)
    out = Image.new('RGBA', (1080, 3840), (0, 0, 0, 0))
    out.alpha_composite(half, (0, 0))
    out.alpha_composite(half, (0, 1920))
    return out


def main():
    spec = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    look = spec.get('look', 'tech')
    for i, scene in enumerate(spec['scenes']):
        if scene.get('skip'):  # this scene has real footage
            continue
        rng = random.Random(f"{scene.get('show', '')}-{i}")
        previous = spec['scenes'][i - 1].get('_icon') if i else None
        img = kael_scene(scene, i, rng) if look == 'kael' else tech_scene(scene, i, rng, spec.get('palette', 0), spec['font'], previous)
        vignette(img).convert('RGB').resize((1620, 2880), Image.LANCZOS).save(out / f'scene-{i}.png', compress_level=1)
    particles(look, random.Random(7)).save(out / 'particles.png', compress_level=1)


if __name__ == '__main__':
    main()
