"""Writes an original film-style score for one Short: dark build-up, a breath of silence, then a heavy slowed-phonk drop on the reveal.

  python3 studio/compose.py OUT.wav SECONDS DROP_AT [SEED] [CUT,CUT,...]

Every sound is calculated here (no samples, loops or other people's music), so the music belongs to the channel.
DROP_AT: second where the reveal starts. SEED: picks melody, key and bass line, so each story gets its own. CUTs: scene changes (whooshes).
"""
import sys, wave
import numpy as np

SR, BPM = 44100, 84
BEAT = 60 / BPM
MELODIES = [  # (sixteenth in two bars, semitones above the key); our own lines in a dark minor/phrygian mood
    [(0, 12), (3, 12), (6, 15), (8, 13), (11, 12), (14, 8), (16, 12), (19, 12), (22, 17), (24, 15), (27, 13), (30, 7)],
    [(0, 7), (2, 12), (5, 13), (8, 12), (10, 8), (13, 7), (16, 7), (18, 12), (21, 15), (24, 13), (26, 12), (29, 5)],
    [(0, 12), (4, 19), (6, 18), (8, 15), (12, 13), (15, 12), (16, 12), (20, 15), (22, 13), (24, 12), (28, 8), (31, 7)],
]
BASS = [[(0, 0, 6), (6, 0, 4), (10, 3, 6), (16, 1, 7), (23, 1, 3), (26, -2, 6)],
        [(0, 0, 7), (7, 0, 3), (11, 1, 5), (16, 0, 6), (22, -4, 4), (26, -2, 6)]]


def hz(semi, key):
    return key * 2 ** (semi / 12)


def add(mix, at, sound, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= mix.shape[1] or i < 0:
        return
    n = min(len(sound), mix.shape[1] - i)
    mix[0, i:i + n] += sound[:n] * gain * min(1, 1 - pan)
    mix[1, i:i + n] += sound[:n] * gain * min(1, 1 + pan)


def secs(d):
    return np.arange(int(d * SR)) / SR


def band(x, lo, hi):
    f = np.fft.rfft(x)
    q = np.fft.rfftfreq(len(x), 1 / SR)
    f *= 1 / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4)
    return np.fft.irfft(f, len(x))


def space(stereo, rng, length, wet, dark):
    """A big stone hall: convolve with fading noise."""
    n = int(length * SR)
    size = 1 << int(np.ceil(np.log2(stereo.shape[1] + n)))
    out = np.empty_like(stereo)
    for c in (0, 1):
        ir = band(rng.normal(0, 1, n) * np.exp(-6.2 * np.arange(n) / n), 140, dark)
        ir /= np.sqrt((ir ** 2).sum())
        out[c] = np.fft.irfft(np.fft.rfft(stereo[c], size) * np.fft.rfft(ir, size), size)[:stereo.shape[1]]
    return stereo + wet * out


def kick():
    t = secs(.5)
    return np.tanh(3.2 * np.sin(2 * np.pi * (46 * t + 11 * (1 - np.exp(-26 * t)))) * np.exp(-6.5 * t)) * np.exp(-2 * t)


def sub(f0, f1, d):
    t = secs(d)
    f = f1 + (f0 - f1) * np.exp(-14 * t)  # each note slides in from the one before
    w = np.sin(2 * np.pi * np.cumsum(f) / SR)
    grit = band(np.tanh(9 * w + .6), 190, 1500)  # the part phone speakers can play
    return (.62 * np.tanh(3.6 * w + .25) + .85 * grit) * np.minimum(1, t * 300) * np.minimum(1, (d - t) * 40) * np.exp(-.5 * t)


def cowbell(f, d=.42):
    t = secs(d)
    w = np.sign(np.sin(2 * np.pi * f * t)) + .8 * np.sign(np.sin(2 * np.pi * f * 1.482 * t))
    return np.tanh(1.5 * band(w, f * .9, 5200)) * (np.exp(-26 * t) * .6 + np.exp(-7 * t) * .4)


def choir(freqs, d, rng):
    """Wordless dark voices: many slightly different saws through 'ah/oh' resonances."""
    t = secs(d)
    w = np.zeros_like(t)
    for f in freqs:
        for _ in range(5):
            wob = f * (1 + rng.normal(0, .0035) + .003 * np.sin(2 * np.pi * rng.uniform(4.3, 5.6) * t + rng.uniform(0, 6)))
            w += 2 * ((np.cumsum(wob) / SR + rng.random()) % 1) - 1
    out = band(w, 380, 640) + .6 * band(w, 850, 1150) + .16 * band(w, 2300, 2900)
    return out / (np.abs(out).max() + 1e-9) * np.minimum(1, t / (d * .25)) * np.minimum(1, (d - t) / (d * .25))


def hit(rng, d=2.6):
    t = secs(d)
    low = np.sin(2 * np.pi * (31 * t + 16 * (1 - np.exp(-7 * t)))) * np.exp(-1.7 * t)
    return np.tanh(2.6 * low + 1.1 * band(rng.normal(0, 1, len(t)), 60, 900) * np.exp(-9 * t))


def whoosh(rng, d=.7):
    t = secs(d) / d
    n = rng.normal(0, 1, len(t))
    return (band(n, 250, 1100) * (1 - t) + band(n, 900, 5200) * t) * t ** 2.6 * np.minimum(1, (1 - t) * 30)


def bell(f, d=3.2):
    t = secs(d)
    return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-k * t) for m, a, k in ((1, 1, 1.3), (2.01, .5, 2.2), (2.98, .28, 3.4), (5.4, .1, 6)))


def compose(out, seconds, drop, seed=1, cuts=()):
    rng = np.random.default_rng(seed)
    key = hz(int(rng.integers(-3, 3)), 41.2)  # near a low E
    tune, line = MELODIES[seed % len(MELODIES)], BASS[(seed // 3) % len(BASS)]
    n = int((seconds + .2) * SR)
    drop = max(2.0, min(drop, seconds - 2))
    six = BEAT / 4
    dry, wet = np.zeros((2, n)), np.zeros((2, n))

    # 1. Build-up: a drone that grows, far voices, a lonely bell, a heartbeat, then a riser.
    t = secs(drop)
    grow = .35 + .65 * (t / drop) ** 1.5
    drone = (np.sin(2 * np.pi * key * t) + .5 * np.sin(2 * np.pi * key * 1.5 * t) * np.sin(2 * np.pi * .11 * t)
             + .22 * band(np.tanh(4 * np.sin(2 * np.pi * key * 2 * t)), 60, 420))
    add(dry, 0, drone * grow * np.minimum(1, t * 3), .26)
    at, step = 0.0, 0
    chords = [(0, 7, 12, 15), (1, 8, 13, 17), (-2, 5, 10, 13), (0, 7, 12, 19)]
    while at < drop - .3:
        d = min(4 * BEAT + .6, drop - at)
        add(wet, at, choir([hz(s + 24, key) for s in chords[step % 4]], d, rng), .20 + .18 * at / drop, (-1) ** step * .2)
        at, step = at + 4 * BEAT, step + 1
    for i, (s, note) in enumerate(tune * 4):
        when = .25 + (i // len(tune)) * 32 * six * 2 + s * six * 2
        if i % 3 == 0 and when < drop - 1.2:
            add(wet, when, bell(hz(note + 36, key)), .15, .35 * (-1) ** i)
    for b in np.arange(0, drop - .9, 2 * BEAT):
        level = .25 + .5 * b / drop
        add(dry, b, kick(), level)
        add(dry, b + .24, kick(), level * .55)
    rise = min(3.2, drop * .5)
    r = secs(rise)
    add(wet, drop - rise - .32, band(rng.normal(0, 1, len(r)), 500, 7000) * (r / rise) ** 3, .16)
    add(wet, drop - rise - .32, np.sin(2 * np.pi * np.cumsum(180 + 520 * (r / rise) ** 2) / SR) * (r / rise) ** 2.5, .07)

    # 2. The drop: kick, sliding distorted bass, cowbell tune, clap, hats, voices on top.
    k, prev = kick(), 0
    add(dry, drop, hit(rng), .95)
    add(wet, drop, band(rng.normal(0, 1, int(2.2 * SR)), 2500, 11000) * np.exp(-2.6 * secs(2.2)), .10)
    bar2, loop = 32 * six, 0
    while drop + loop * bar2 < seconds:
        o = drop + loop * bar2
        for s in (0, 6, 10, 16, 19, 26):
            add(dry, o + s * six, k, .75)
        for s, note, long in line:
            add(dry, o + s * six, sub(hz(prev, key), hz(note, key), long * six), .40)
            prev = note
        for s in (8, 24):
            c = secs(.28)
            add(wet, o + s * six, band(rng.normal(0, 1, len(c)), 900, 5200) * (np.exp(-17 * c) + .5 * np.exp(-90 * np.abs(c - .018))), .62)
        for s in range(32):
            fast = 2 if s in (14, 15, 29, 30, 31) else 1
            for j in range(fast):
                h = secs(.05)
                add(dry, o + (s + j / fast) * six, band(rng.normal(0, 1, len(h)), 7000, 15000) * np.exp(-75 * h), .34 if s % 2 else .18, .25 * (-1) ** s)
        for s, note in tune:
            add(wet, o + s * six, cowbell(hz(note + 36, key)), .46, .12 * (-1) ** s)
        for b, chord in enumerate(chords[:2]):
            add(wet, o + b * 16 * six, choir([hz(s + 24, key) for s in chord], 16 * six, rng), .26)
        loop += 1
    for cut in cuts:
        if cut > .8 and abs(cut - drop) > .5:
            add(wet, cut - .62, whoosh(rng), .22)
            add(dry, cut, hit(rng, 1.4), .30)

    mix = dry + space(wet, rng, 2.4, .75, 4200)
    # a breath of silence right before the drop makes it hit harder
    a, b = int((drop - .30) * SR), int(drop * SR)
    mix[:, a:b] *= np.linspace(1, 0, b - a) ** 3
    before = mix[:, :b]
    before *= .42 / (np.sqrt((before ** 2).mean()) * 4 + 1e-9)
    after = mix[:, b:]
    after *= .85 / (np.sqrt((after ** 2).mean()) * 4 + 1e-9)
    mix = np.tanh(mix * 1.55) * .9
    end = secs(1.2)
    mix[:, -len(end):] *= 1 - end / 1.2
    with wave.open(str(out), 'wb') as f:
        f.setnchannels(2), f.setsampwidth(2), f.setframerate(SR)
        f.writeframes((np.clip(mix, -1, 1).T * 32000).astype('<i2').tobytes())


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    a = sys.argv[1:]
    compose(a[0], float(a[1]), float(a[2]), int(a[3]) if len(a) > 3 else 1, [float(c) for c in a[4].split(',') if c] if len(a) > 4 else ())
