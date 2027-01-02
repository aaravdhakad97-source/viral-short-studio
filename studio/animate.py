"""Turn one realistic picture into moving footage with plain code (OpenCV + FFmpeg, no AI service).

  python3 studio/animate.py IN.png OUT.mp4 SECONDS '{"move":"push","weather":"snow","mist":0.5,"wind":0.6}' [DEPTH.png]

move: push | pull | left | right | rise      weather: snow | embers | rain | dust | none
crop: [x, y, size] cuts a closer shot, all 0 to 1: [0.5, 0.2, 0.5] is half the picture centred near the top
mist: 0 to 1, drifts behind the subject      wind: 0 to 1, moves dark red cloth (Kael's scarf)
DEPTH.png (white = near, from paint.py depth) gives real 3D camera movement; without it a centred figure is assumed.
"""
import json, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image

W, H, FPS = 720, 1280, 30


def fit(img):
    s = max(W / img.width, H / img.height)
    img = img.resize((max(W, round(img.width * s)), max(H, round(img.height * s))), Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x, y, x + W, y + H))


def cut(img, crop):
    """The part of a picture (any size) that a closer shot shows."""
    if not crop:
        return img
    cx, cy, size = (float(v) for v in crop)
    size = min(1.0, max(.3, size))
    w, h = img.width * size, img.height * size
    x, y = min(max(cx * img.width - w / 2, 0), img.width - w), min(max(cy * img.height - h / 2, 0), img.height - h)
    return img.crop((round(x), round(y), round(x + w), round(y + h)))


def cut_map(a, crop):
    return np.asarray(cut(Image.fromarray(a), crop).resize((W, H), Image.BICUBIC), np.float32)


def blur(a, r):
    return cv2.GaussianBlur(a.astype(np.float32), (0, 0), r)


def cloud(rng, w, h):
    """Soft fog texture that repeats sideways."""
    out = np.zeros((h, w), np.float32)
    for n, amp in ((3, 1.0), (6, .55), (12, .3), (24, .16)):
        g = rng.random((n * h // w + 2, n)).astype(np.float32)
        g = np.concatenate([g, g, g], 1)
        big = cv2.resize(g, (w * 3, h), interpolation=cv2.INTER_CUBIC)
        out += amp * big[:, w:2 * w]
    out = (out - out.min()) / (out.max() - out.min())
    return np.clip((out - .35) / .5, 0, 1)


WEATHER = {  # count, fall px/s, side px/s, size, streak, colour
    'snow': (150, 130, 70, (1.2, 4.2), 1, (235, 242, 255)),
    'embers': (70, -110, 40, (1.0, 3.2), 1, (255, 150, 60)),
    'rain': (220, 1500, 160, (.8, 1.5), 16, (190, 210, 235)),
    'dust': (80, -14, 22, (1.0, 2.6), 1, (255, 232, 195)),
}


def stamp(layer, x, y, r, power):
    n = int(r * 2.5) + 1
    x0, x1, y0, y1 = int(x) - n, int(x) + n + 1, int(y) - n, int(y) + n + 1
    h, w = layer.shape
    if x1 <= 0 or y1 <= 0 or x0 >= w or y0 >= h:
        return
    xs, ys = np.arange(max(x0, 0), min(x1, w)), np.arange(max(y0, 0), min(y1, h))
    layer[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] += power * np.exp(-((xs[None] - x) ** 2 + (ys[:, None] - y) ** 2) / (r * r))


def main(src, out, seconds, options='{}', depth_file=None):
    opt = {'move': 'push', 'weather': 'none', 'mist': .35, 'wind': .5, 'seed': 1, **json.loads(options)}
    rng = np.random.default_rng(int(opt['seed']))
    seconds = float(seconds)
    frames = int(np.ceil(seconds * FPS)) + 2
    rgb = np.asarray(fit(Image.open(src).convert('RGB')), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if depth_file and os.path.exists(depth_file):
        near = np.asarray(fit(Image.open(depth_file).convert('L')), np.float32) / 255
    else:
        body = np.clip(1.25 - np.hypot((xx - W / 2) / (W * .36), np.minimum(yy - H * .3, 0) / (H * .22)), 0, 1)
        near = np.maximum(np.clip(body * 2, 0, 1), np.clip((yy / H - .6) * 1.6, 0, 1))
    solid = blur(near, 2)
    near = blur(near, 7)

    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    red = ((r > 38) & (r > g * 1.75) & (r > b * 1.35)).astype(np.float32)
    cloth = blur(red, 9)
    rows = np.where(red.sum(1) > 12)[0]
    top = rows[0] if len(rows) else 0
    cloth = cloth * np.clip((yy - top - H * .1) / (H * .28), 0, 1) ** 1.2  # the tails move, the part on the face stays still

    Q = 4
    gx, gy = xx[Q // 2::Q, Q // 2::Q], yy[Q // 2::Q, Q // 2::Q]
    nearq, clothq = (cv2.resize(m, (W // Q, H // Q), interpolation=cv2.INTER_AREA) for m in (near, cloth))
    hw, hh = W // 2, H // 2
    if opt.get('crop'):
        whole = Image.open(src).convert('RGB')
        k = min(whole.width / W, whole.height / H)
        ox, oy = (whole.width - W * k) / 2, (whole.height - H * k) / 2
        whole = whole.crop((round(ox), round(oy), round(ox + W * k), round(oy + H * k)))
        rgb = np.asarray(cut(whole, opt['crop']).resize((W, H), Image.LANCZOS), np.float32)
        near, solid, cloth = (cut_map(m, opt['crop']) for m in (near, solid, cloth))
        nearq, clothq = (cv2.resize(m, (W // Q, H // Q), interpolation=cv2.INTER_AREA) for m in (near, cloth))
    pic = np.dstack([rgb, solid]).astype(np.float32)
    fog, fog2 = (np.concatenate([cloud(rng, hw, hh)] * 2, 1) for _ in range(2))
    sky = np.asarray(rgb[: H // 3].reshape(-1, 3).mean(0) * .5 + 105, np.float32)
    low = np.clip((yy[::2, ::2] / H - .25) * 1.5, .12, 1)
    vig = (1 - .42 * np.clip(np.hypot((xx - W / 2) / W, (yy - H / 2) / H) * 1.35 - .25, 0, 1) ** 1.3)[..., None]

    kind = WEATHER.get(opt['weather'])
    if kind:
        count, fall, side, size, streak, tint = kind
        px, py, pz = rng.random(count) * W, rng.random(count) * H, rng.random(count) ** 1.6
        phase = rng.random(count) * 6.28
        tint = np.asarray(tint, np.float32)

    enc = subprocess.Popen([os.environ.get('FFMPEG', 'ffmpeg'), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                            '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15',
                            '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    wind, mist = float(opt['wind']), float(opt['mist'])
    for k in range(frames):
        t = k / FPS
        p = min(1, t / max(seconds, .1))
        ease = p * .7 + .3 * p * p * (3 - 2 * p)
        z, sx, sy = 1.05, 0.0, 0.0
        if opt['move'] == 'push': z += .13 * ease
        elif opt['move'] == 'pull': z += .13 * (1 - ease)
        elif opt['move'] in ('left', 'right'): sx, z = (ease - .5) * (46 if opt['move'] == 'left' else -46), 1.09
        elif opt['move'] == 'rise': sy, z = (.5 - ease) * 56, 1.09
        sx += 2.2 * np.sin(t * 1.3) + 1.2 * np.sin(t * 2.9 + 1)  # held by hand, not on rails
        sy += 1.8 * np.sin(t * 1.7 + 2)
        # near things grow and slide more than far ones: this is what makes a flat picture look deep
        zoom = 1 + (z - 1) * (.5 + 1.0 * nearq)
        x = (gx - W / 2) / zoom + W / 2 + sx * (.15 + .85 * nearq)
        y = (gy - H * .42) / zoom + H * .42 + sy * (.15 + .85 * nearq)
        if wind:
            gust = .65 + .35 * np.sin(t * 1.1) * np.sin(t * .43 + 1)
            wave = np.sin(gy / 62 - t * 5.2) + .5 * np.sin(gy / 29 - t * 8.3 + gx / 60)
            x = x + clothq * wind * gust * (20 * wave + 26 * np.sin(t * 1.5))
            y = y + clothq * wind * gust * 8 * np.sin(gy / 48 - t * 4.4)
        y = y + nearq * 1.1 * np.sin(t * 1.9)  # breathing
        mx, my = (cv2.resize(m.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR) for m in (x, y))
        s = cv2.remap(pic, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        frame, front = s[..., :3], np.clip(s[::2, ::2, 3] * 1.25 - .12, 0, 1)
        if mist:
            o1, o2 = int(t * 17) % hw, int(t * 30 + 100) % hw
            f = fog[:, o1:o1 + hw] * .6 + fog2[:, o2:o2 + hw] * .4
            a = cv2.resize(f * low * mist * (1.25 - .95 * front), (W, H))[..., None]
            frame = frame * (1 - a) + sky * a
        if kind:
            back, fore = np.zeros((hh, hw), np.float32), np.zeros((hh, hw), np.float32)
            for i in range(count):
                v = .35 + pz[i]
                x1 = (px[i] + side * v * t + 16 * np.sin(t * 1.3 + phase[i])) % (W + 40) - 20
                y1 = (py[i] + fall * v * t) % (H + 40) - 20
                rad = size[0] + (size[1] - size[0]) * pz[i]
                glow = .75 if fall > 0 else .55 + .4 * np.sin(t * 7 + phase[i])
                for j in range(streak):
                    stamp(fore if pz[i] > .35 else back, (x1 - j * 1.6 * side / 300) / 2, (y1 - j * 2.4) / 2, max(rad / 2, .8), glow / streak ** .5 * .8)
            a = cv2.resize(np.clip(fore + back * (1 - front), 0, .9), (W, H))[..., None]
            frame = frame * (1 - a) + tint * a
        frame = frame * vig * (1 + .018 * np.sin(t * 2.3)) + rng.normal(0, 2.0, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1)
        enc.stdin.write(np.clip(frame, 0, 255).astype('uint8').tobytes())
    enc.stdin.close()
    if enc.wait():
        raise SystemExit('FFmpeg could not write ' + out)


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:6])
