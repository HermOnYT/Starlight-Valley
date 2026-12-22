"""Seamless stereo ambience loops -> assets/audio/amb/*.ogg.   blender -b -P amb.py [-- name]
Everything is mixed into a periodic buffer (noise, modulation, filters, reverb all wrap)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *
from sfx import snort, crumbs, bubble, creak, hoof


def pnoise(r, n, *hs, width=.8):
    """Periodic stereo noise; width 0 = mono, 1 = fully decorrelated."""
    a = r.normal(size=(n, 2))
    a = a * width ** .5 + r.normal(size=(n, 1)) * (1 - width) ** .5
    return filt(a, *hs, circ=True)


def swell(r, n, slow, fast, lo, hi, shape=1.5):
    """Periodic random modulation between lo and hi from `slow`..`fast` second periods."""
    T = n / SR
    t = np.arange(0, n, 64) / n
    y = np.zeros(len(t))
    for k in range(max(1, int(T / slow)), int(T / fast) + 1):
        y += r.normal() / k ** .5 * np.cos(TAU * (k * t + r.uniform()))
    y = (y - y.min()) / np.ptp(y)
    return np.interp(np.arange(n), np.arange(0, n + 64, 64), np.append(y, y[0])) ** shape * (hi - lo) + lo


def sweep_noise(r, n, bands, slow=9, fast=1.8, shape=1.5):
    """Wind/leaves: several noise bands, each gusting partly on its own and partly together."""
    common = swell(r, n, slow, fast, 0, 1, shape)
    out = np.zeros((n, 2))
    for fc, q, g, lo in bands:
        m = lo + (1 - lo) * (.65 * common + .35 * swell(r, n, slow * .6, fast * .6, 0, 1, shape))
        x = pnoise(r, n, bp(fc, q))
        out += g * x / x.std() * m[:, None]
    return out


# ---- birds: (seconds, [(u, Hz)...], level, warble Hz, warble depth)
def syl(s, pts, g=1., wr=0., wd=0., h2=.06):
    n = n_(s)
    f = curve(pts, n) * (1 + wd * np.sin(TAU * wr * np.arange(n) / SR))
    ph = TAU * np.cumsum(f) / SR
    return g * (np.sin(ph) + h2 * np.sin(2 * ph)) * np.sin(np.pi * np.linspace(0, 1, n)) ** .7


def seq(parts):
    """parts: [(gap_before, samples)]"""
    y = []
    for gap, x in parts:
        y += [np.zeros(n_(max(gap, 0))), x]
    return np.concatenate(y)


def chaffinch(r):
    p, out = r.uniform(.95, 1.05), []
    for k in range(6): out.append((.035, syl(.085 - .004 * k, [(0, 5200 * p), (.4, 3700 * p), (1, 3000 * p)], .5 + .06 * k)))
    for k in range(5): out.append((.025, syl(.062, [(0, 4300 * p), (1, 2600 * p)], .85)))
    out += [(.02, syl(.05, [(0, 3100 * p), (1, 5100 * p)], .9)), (.01, syl(.13, [(0, 5300 * p), (.3, 3200 * p), (1, 2700 * p)], 1.))]
    return seq(out)


def great_tit(r):
    p = r.uniform(.95, 1.05)
    return seq([(.05, syl(.11 if k % 2 == 0 else .15, [(0, (4850 if k % 2 == 0 else 3750) * p), (1, (4750 if k % 2 == 0 else 3680) * p)], .8)) for k in range(2 * r.integers(3, 5))])


def warbler(r):
    """Robin-like silvery phrase of varied quick syllables."""
    out, f = [], r.uniform(3000, 4200)
    for _ in range(r.integers(7, 13)):
        f = np.clip(f * np.exp(r.normal(0, .22)), 2200, 6200)
        out.append((r.uniform(.01, .07), syl(r.uniform(.04, .16), [(0, f), (r.uniform(.3, .6), f * r.uniform(.8, 1.25)), (1, f * r.uniform(.75, 1.1))], r.uniform(.4, 1), r.uniform(28, 45), r.choice([0, 0, .04]))))
    return seq(out)


def thrush(r):
    """Song thrush: every motif is said two to four times."""
    out = []
    for _ in range(r.integers(2, 4)):
        f = r.uniform(1900, 3100)
        motif = [(r.uniform(.02, .05), r.uniform(.06, .18), [(0, f * a), (.5, f * b), (1, f * c)]) for a, b, c in r.uniform(.8, 1.3, (r.integers(2, 4), 3))]
        for _ in range(r.integers(2, 5)):
            out += [(g + (.13 if i == 0 else 0), syl(s, p, .9, h2=.12)) for i, (g, s, p) in enumerate(motif)]
        out.append((r.uniform(.25, .5), np.zeros(1)))
    return seq(out)


def skylark(r, s=7.):
    out, t = [], 0
    while t < s:
        f, reps, d = r.uniform(2700, 5600), r.integers(3, 9), r.uniform(.03, .08)
        a, b = r.uniform(.8, 1.25, 2)
        out += [(.018, syl(d, [(0, f), (.5, f * a), (1, f * b)], r.uniform(.5, .9))) for _ in range(reps)]
        t += reps * (d + .018)
    y = seq(out)
    return y * curve([(0, 0), (.2, 1), (.8, 1), (1, 0)], len(y))


def woodpecker(r):
    y, t = np.zeros(n_(1.)), 0
    for k in range(17):
        add(y, modes(.12, [820, 1240, 1990], [.017, .012, .006], [1, .7, .3], r, .0007), t, .55 + .45 * np.sin(np.pi * k / 16) - .02 * k)
        t += .052 - .0009 * k
    return y


def tawny(r):
    h = lambda s, g, wd=0: syl(s, [(0, 740), (.2, 830), (1, 790)], g, 9.5, wd, .10)
    y = seq([(0, h(.75, .9)), (2.1, h(.16, .5)), (.22, h(.95, 1., .030))])
    return y


def place(dry, wetb, x, t, dist, p):
    """Distance = quieter, duller, wetter."""
    x = filt(np.concatenate([x, np.zeros(400)]), lp(16000 / (1 + 2.2 * dist)))
    add_loop(dry, x, t, 1 / (1 + 2.5 * dist) ** 1.2, p)
    add_loop(wetb, x, t, .35 / (1 + 1.2 * dist) ** 1.0, p * .6)


def spread(r, T, count, jitter=.35):
    return (np.arange(count) + .5 + r.uniform(-jitter, jitter, count)) * T / count


def finish(r, bed, dry, wetb, sec=1.8, bright=4500):
    return bed + dry + convolve(wetb, reverb_ir(sec, r, bright, .03), True)


def meadow_day(r):
    T = 44; n = T * SR
    bed = .0085 * sweep_noise(r, n, [(260, .5, .9, .25), (900, .5, .5, .15), (3300, .6, .42, .10), (6500, .8, .15, .05)])
    dry, wetb = np.zeros((n, 2)), np.zeros((n, 2))
    for t in spread(r, T, 5): place(dry, wetb, chaffinch(r) * .16, t, r.uniform(.6, 1.6), -.55)
    for t in spread(r, T, 3) + 3: place(dry, wetb, great_tit(r) * .13, t, r.uniform(1, 2), .6)
    for t in spread(r, T, 6) + 1.5: place(dry, wetb, warbler(r) * .15, t, r.uniform(.8, 2.4), r.uniform(-.2, .8))
    place(dry, wetb, skylark(r, 8) * .09, 24, 1.6, .1)
    for t in spread(r, T, 9):                                     # grasshoppers
        s, m = r.uniform(.5, 1.6), 0
        m = n_(s)
        x = filt(r.normal(size=m), bp(7300 * r.uniform(.9, 1.1), 4)) * (.5 + .5 * np.sin(TAU * r.uniform(32, 46) * np.arange(m) / SR)) ** 2 * curve([(0, 0), (.3, 1), (.8, 1), (1, 0)], m)
        add_loop(dry, x, t, .035 * r.uniform(.4, 1), r.uniform(-.9, .9))
    for t0, d in ((11, 1), (34, -1)):                             # a bee passes
        m = n_(4.5)
        u = np.linspace(-1, 1, m)
        ph = TAU * np.cumsum(196 * (1 - .035 * np.tanh(u * 3)) * (1 + .02 * smooth_noise(r, m, 5))) / SR
        x = sum(np.sin(k * ph + k) / k ** .8 for k in range(1, 14)) * np.exp(-(u * 2.6) ** 2)
        a = (np.clip(u * 1.4 * d, -1, 1) + 1) * np.pi / 4
        add_loop(dry, np.stack([x * np.cos(a), x * np.sin(a)], 1), t0, .0032)
    return finish(r, bed, dry, wetb)


def night_crickets(r):
    T = 40; n = T * SR
    bed = .0055 * sweep_noise(r, n, [(220, .5, 1., .5), (700, .6, .4, .3)])
    dry, wetb = np.zeros((n, 2)), np.zeros((n, 2))
    for c in range(8):                                            # field crickets: 3-4 pulses a chirp
        f, per, pulses = r.uniform(4100, 5000), r.uniform(.36, .62), r.integers(3, 5)
        per = T / round(T / per)
        chirp = seq([(.014, syl(.019, [(0, f * 1.01), (1, f * .985)], (.6, .85, 1, .9)[k], h2=.05)) for k in range(pulses)])
        dist, p, off = r.uniform(.4, 3), r.uniform(-.95, .95), r.uniform(0, per)
        rest = swell(r, n, 14, 6, 0, 1, 1)
        for k in range(round(T / per)):
            t = off + k * per + r.normal(0, .008)
            if rest[n_(t) % n] > .27:
                place(dry, wetb, chirp * .05 * r.uniform(.8, 1), t, dist, p)
    for f, p in ((3050, -.7), (3270, .75)):                       # tree-cricket trills, far off
        rate = round(41 * T) / T
        t = np.arange(n) / SR
        fc = round(f * T) / T
        x = np.sin(TAU * fc * t + .8 * np.sin(TAU * rate * t)) * (.5 + .5 * np.sin(TAU * rate * t)) ** 2 * swell(r, n, 12, 5, 0, 1, 1.3)
        dry += pan(x, p) * .0028
    place(dry, wetb, tawny(r) * .15, 7, 2.2, -.5)
    place(dry, wetb, tawny(r) * .11, 27.5, 3.2, .55)
    return finish(r, bed, dry, wetb, 2.2, 3500)


def forest(r):
    T = 44; n = T * SR
    bed = .011 * sweep_noise(r, n, [(320, .5, .8, .25), (1400, .5, .50, .12), (3700, .5, .60, .08), (7500, .8, .16, .04)], 11, 1.6, 1.8)
    x = crumbs(r, 1.2, 90, 2500, 8000, .35, (.001, .004))
    for t in spread(r, T, 26): add_loop(bed, np.roll(x, r.integers(len(x))) * np.hanning(len(x)), t, .012 * r.uniform(.2, 1), r.uniform(-.9, .9))
    dry, wetb = np.zeros((n, 2)), np.zeros((n, 2))
    for t in spread(r, T, 5): place(dry, wetb, thrush(r) * .17, t, 1.2, .4)
    for t in spread(r, T, 4) + 4: place(dry, wetb, warbler(r) * .11, t, r.uniform(1.5, 3), r.uniform(-.9, -.2))
    for t, d in ((9.3, 3.6), (31.7, 4.2)): place(dry, wetb, woodpecker(r) * .60, t, d, -.65)
    for t in (18.2, 40.5): place(dry, wetb, great_tit(r) * .09, t, 3, .8)
    return finish(r, bed, dry, wetb, 2.6, 3500)


def wind_highland(r):
    T = 40; n = T * SR
    y = .05 * sweep_noise(r, n, [(110, .6, .9, .25), (330, .5, 1., .15), (1000, .5, .40, .06), (3200, .5, .16, .02)], 13, 2.2, 1.7)
    # the wind's voice: a noise resonance whose pitch rises with the gust (cross-faded narrow bands)
    for c, (lo, hi) in enumerate(((290, 620), (430, 840))):
        g = swell(r, n, 10, 2.5, 0, 1, 1.3)
        cs = np.geomspace(lo, hi, 7)
        for i, fc in enumerate(cs):
            w = np.clip(1 - np.abs(g * 6 - i), 0, 1) * (.15 + .85 * g ** 1.5)
            x = pnoise(r, n, bp(fc, 9), width=.5)
            y += x / x.std() * w[:, None] * .024 * np.array([1.2, .7] if c else [.7, 1.2])
    for t in spread(r, T, 14):                                    # dry grass hiss under gusts
        m = n_(r.uniform(1, 2.4))
        add_loop(y, filt(r.normal(size=m), bp(5200, .8)) * np.hanning(m) ** 1.5, t, .010 * r.uniform(.3, 1), r.uniform(-.8, .8))
    return y


def ocean_waves(r):
    T = 45; n = T * SR
    y = .035 * sweep_noise(r, n, [(90, .6, 1., .5), (260, .5, .5, .5), (800, .5, .10, .5)], 15, 5, 1)
    for k, t0 in enumerate((0.5, 9.8, 18.2, 28.1, 36.7)):
        size = (1., .75, .9, .65, .85)[k]
        m = n_(12)
        p0, p1 = r.uniform(-.6, .6, 2)
        a = (np.linspace(p0, p1, m) + 1) * np.pi / 4
        side = np.stack([np.cos(a), np.sin(a)], 1) * .6 + .4
        nz = lambda *h: (lambda x: x / x.std())(filt(r.normal(size=(m, 2)) * .8 + r.normal(size=(m, 1)) * .6, *h))
        roll = nz(bp(140, .6)) * curve([(0, 0), (.24, .6), (.33, 1), (.5, .35), (1, 0)], m)[:, None]
        crash = nz(bp(620, .4)) * curve([(0, 0), (.20, .12), (.33, 1), (.42, .55), (.62, .16), (1, 0)], m)[:, None]
        foam = nz(bp(3600, .45)) * curve([(0, 0), (.26, .05), (.37, .75), (.50, .52), (.75, .16), (1, 0)], m)[:, None]
        fizz = nz(bp(7000, .8)) * (curve([(0, 0), (.4, 0), (.58, .30), (.8, .12), (1, 0)], m) * (.7 + .3 * np.abs(smooth_noise(r, m, 30))))[:, None]
        add_loop(y, (roll * .12 + crash * .10 + foam * .050 + fizz * .022) * side, t0, size)
    return y


def stream(r):
    T = 36; n = T * SR
    y = .0055 * sweep_noise(r, n, [(420, .5, .8, .6), (1300, .5, .6, .6), (3500, .5, .28, .5)], 6, .7, 1)
    spots = [(-.7, 420, 1.), (-.1, 700, .8), (.35, 520, .9), (.85, 950, .7)]       # each little fall has its own pitch and place
    for p, f0, g in spots:
        act = swell(r, n, 5, .5, .15, 1, 1.2)
        b = np.zeros((n, 2))
        for t in r.uniform(0, T, 2600):
            if r.uniform() < act[int(t * SR) % n]:
                f = f0 * np.exp(abs(r.normal(0, .65)))
                add_loop(b, bubble(f, r.uniform(3, 10) / f + .001, r.uniform(-.02, .10)), t, r.uniform(.15, 1) ** 2.2 * (f0 / f) ** .4, p + r.uniform(-.15, .15))
        y += b * .055 * g
    return y + convolve(y, reverb_ir(.5, r, 5000), True) * .25


def stable_interior(r):
    T = 42; n = T * SR
    y = .008 * sweep_noise(r, n, [(120, .6, 1., .7), (400, .5, .5, .6), (1500, .5, .14, .5)], 12, 4, 1)
    dry, wetb = np.zeros((n, 2)), np.zeros((n, 2))

    def put(x, t, g, p):
        add_loop(dry, x, t, g, p)
        add_loop(wetb, x, t, g * .5, p * .5)
    for t in spread(r, T, 10):                                    # straw
        s = r.uniform(.5, 1.3)
        x = crumbs(r, s, int(260 * s), 1400, 6500, s, (.0008, .0035)) * np.hanning(n_(s)) * (.4 + .6 * np.abs(smooth_noise(r, n_(s), 7)))
        put(x + .15 * filt(r.normal(size=len(x)), bp(3000, .7)) * np.hanning(len(x)) ** 2, t, .034 * r.uniform(.4, 1), r.uniform(-.8, .8))
    for t, p in ((13.5, -.5), (33, .6)): put(snort(r, .8, True), t, .10, p)
    for t, p in ((6, .5), (6.45, .5), (25.2, -.6), (38.4, .2)): put(filt(hoof("sand", r), lp(900)), t, .10, p)
    for t0, p in ((17, .55), (28.5, -.4)):                        # unhurried hay chewing
        for k in range(7):
            m = n_(.32)
            put(filt(r.normal(size=m), bp(900, .8)) * (.3 + np.abs(smooth_noise(r, m, 35))) * np.hanning(m), t0 + k * .62 + r.normal(0, .03), .016, p)
    put(creak(r, 0, .9, (210, 390, 640, 1100)), 21.5, .16, -.8)
    put(creak(r, 0, .6, (260, 450, 720, 1300)), 40, .11, .8)
    return y + dry + convolve(wetb, reverb_ir(.55, r, 3000, .006), True)


# all matched at -20 LUFS on disk; the mix gains belong to the game
LOOPS = {f.__name__: f for f in (meadow_day, night_crickets, forest, wind_highland, ocean_waves, stream, stable_interior)}

if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else LOOPS
    for k in only:
        save_loop("amb/" + k, LOOPS[k](rng_for(k)), -20, 144, rotate=True)
