"""One-shot sound effects -> assets/audio/sfx/*.wav.   blender -b -P sfx.py [-- name-prefix]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *
from instruments import harp, celesta, guitar, frame_drum, section, hz

ONLY = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else ""
JOBS = []


def sfx(names, target, **kw):
    def deco(fn):
        for i, nm in enumerate(names):
            JOBS.append((nm, fn, i, target, kw))
        return fn
    return deco


def var(prefix, n):
    return [f"{prefix}_{i+1}" for i in range(n)]


def crumbs(r, sec, count, f_lo, f_hi, spread, tau=(.0008, .003)):
    """Cloud of tiny damped clicks: grass blades, grit, straw, bristles."""
    y = np.zeros(n_(sec))
    for t in r.exponential(spread, count) % (2.6 * spread):
        f, tu = np.exp(r.uniform(np.log(f_lo), np.log(f_hi))), r.uniform(*tau)
        g = np.arange(n_(tu * 6)) / SR
        add(y, np.sin(TAU * f * g + r.uniform(0, 6)) * np.exp(-g / tu) * np.minimum(1, g * f), t, r.uniform(.2, 1) ** 2)
    return y


# ---------------------------------------------------------------- hooves
def hoof(surface, r, s=.34):
    """Heel strikes a few ms before the toe; the pair is what reads as 'hoof' rather than 'drum'."""
    y = np.zeros(n_(s))
    w = r.uniform(.92, 1.08)
    flam = r.uniform(.010, .019)
    for t0, g in ((.0, r.uniform(.35, .6)), (flam, 1.)):
        if surface == "grass":
            h = thump(.26, 150 * w, 78 * w, .036) + .75 * burst(r, .26, .002, .022, bp(230 * w, .8), lp(700)) * 2.2
            h += .30 * burst(r, .26, .004, .030, bp(900, .6))
        elif surface == "dirt":
            h = .9 * thump(.26, 190 * w, 92 * w, .034) + 1.9 * burst(r, .26, .0012, .020, bp(330 * w, .8)) + .5 * burst(r, .26, .0008, .012, bp(1300 * w, .7))
        elif surface == "stone":
            fs = np.array([415, 690, 1080, 1520, 2050, 2900]) * w * r.uniform(.97, 1.03, 6)
            h = modes(.26, fs, [.016, .021, .017, .012, .009, .006], [.45, 1., .85, .55, .4, .25], r, .0007)
            h += .11 * modes(.26, np.array([3650, 5230, 6890, 9100]) * r.uniform(.97, 1.03, 4), [.030, .024, .018, .01], [1, .8, .6, .4], r, .0002)
            h += .5 * burst(r, .26, .0003, .0035, bp(2300 * w, .5)) + .35 * thump(.26, 200, 125, .018)
        elif surface == "wood":
            fs = np.array([118, 176, 262, 395, 560, 830, 1270]) * w * r.uniform(.96, 1.04, 7)
            h = modes(.33, fs, [.060, .055, .045, .034, .024, .015, .009], [.7, 1, .9, .7, .5, .35, .22], r, .0014)
            h += .45 * burst(r, .33, .0005, .006, bp(900 * w, .6)) + .4 * thump(.33, 150, 88, .06)
        elif surface == "sand":
            h = .55 * thump(.26, 120 * w, 68 * w, .030) + 1.5 * burst(r, .26, .006, .030, bp(190 * w, .7), lp(600)) + .30 * burst(r, .26, .010, .045, bp(2100, .5), lp(4200))
        else:
            h = .35 * thump(.3, 170, 85, .035) + .9 * burst(r, .3, .003, .028, bp(700 * w, .5)) + .75 * burst(r, .3, .006, .050, bp(2800, .5))
        add(y, h, t0, g)
    y /= np.abs(y).max()
    c = lambda n, lo, hi, sp, g, t=(.0008, .003): g * crumbs(r, s, n, lo, hi, sp, t)
    if surface == "grass":
        y += c(150, 2200, 7500, .045, .10) + .10 * burst(r, s, .012, .045, bp(4200, .7))
        y = fades(y, .0008, .06)
    elif surface == "dirt":
        y += c(45, 900, 4500, .040, .12)
    elif surface == "stone":
        y += c(8, 2500, 6000, .04, .05)
        for d, g in ((.021, .12), (.034, .08), (.052, .05)):      # faint yard reflections
            y[n_(d):] += g * filt(y, lp(2600))[:-n_(d)]
    elif surface == "sand":
        y += c(220, 1500, 6000, .055, .05)
        y = fades(y, .002, .08)
    elif surface == "water":
        for _ in range(26):
            add(y, bubble(np.exp(r.uniform(np.log(500), np.log(3200))), r.uniform(.003, .010), r.uniform(.01, .10)), .015 + r.exponential(.06) % .17, r.uniform(.05, .26))
        y = fades(y, .001, .08)
    return y


for _s in ("grass", "dirt", "stone", "wood", "sand", "water"):
    sfx(var("hoof_" + _s, 4), -17)(lambda r, i, s=_s: hoof(s, r, .42 if s == "water" else .32))


@sfx(var("step_grass", 3), -23)
def _(r, i):
    y = np.zeros(n_(.36))
    add(y, .5 * thump(.2, 120, 80, .022) + .8 * burst(r, .2, .006, .022, bp(320, .7)), 0)
    add(y, .45 * burst(r, .2, .012, .03, bp(700, .7)), r.uniform(.07, .1))
    return y / abs(y).max() + .16 * crumbs(r, .36, 190, 2000, 7000, .07) + .14 * burst(r, .36, .03, .07, bp(3800, .8))


@sfx(var("step_hard", 3), -23)
def _(r, i):
    y, w = np.zeros(n_(.32)), r.uniform(.93, 1.07)
    add(y, modes(.2, np.array([190, 340, 610, 1150]) * w, [.018, .014, .010, .006], [1, .8, .5, .3], r, .0016) + .5 * burst(r, .2, .0006, .006, bp(1500 * w, .6)), 0)
    add(y, .4 * burst(r, .2, .004, .016, bp(750 * w, .6)) + .25 * modes(.2, np.array([230, 420]) * w, [.012, .01], [1, .6], r, .003), r.uniform(.075, .1))
    return y / abs(y).max() + .05 * crumbs(r, .32, 25, 1800, 5000, .05)


# ---------------------------------------------------------------- horse voice
def flutter(r, n, rate, depth, sharp=2.):
    """Irregular pulsing (nostril / lip flutter): 1 at pulse peaks, 1-depth between."""
    ph = np.cumsum(rate * (1 + .13 * smooth_noise(r, n, 9))) / SR
    return 1 - depth * (.5 + .5 * np.cos(TAU * ph)) ** (1 / sharp)


def snort(r, s=.75, soft=False):
    n = n_(s)
    fl = flutter(r, n, curve([(0, 31), (.4, 25), (1, 17)], n), curve([(0, .25), (.2, .8), (1, .92)], n))
    env = curve([(0, 0), (.05, 1), (.22, .75), (.55, .42), (1, 0)], n)
    x = r.normal(size=n)
    p = r.uniform(.94, 1.06)
    air = tvfilt(x, lambda t, f: formants([420 * p, 1150 * p, 2300 * p, 3900], [260, 500, 900, 1700], [1, .8, .5, .26])(f) * (f > 90))
    low = filt(x, bp(130, 1.2), lp(420)) * fl ** 3 * .9            # lips flapping, felt more than heard
    y = (air * fl + low) * env
    return filt(y, lp(1500)) if soft else y


sfx(var("horse_snort", 2), -18, a=.004, b=.05)(lambda r, i: snort(r, (.72, .95)[i]))


@sfx(var("horse_breath", 3), -24, a=.004, b=.05)
def breath(r, i):
    n = n_(r.uniform(.27, .34))
    p = r.uniform(.9, 1.1)
    y = tvfilt(r.normal(size=n), lambda t, f: formants([(480 - 300 * t) * p, 1050 * p, 2100 * p, 3300], [330, 500, 900, 1500], [1, .75, .32, .12])(f) * (f > 120))
    return y * curve([(0, 0), (.16, 1), (.4, .6), (1, 0)], n) * (1 - .12 * np.sin(TAU * 34 * np.arange(n) / SR))


def voice(r, f0, tilt, jitter=.006, rough=None):
    """Additive glottal source; `rough` 0..1 adds period-doubling, the rasp in a real whinny."""
    n = len(f0)
    f = f0 * (1 + jitter * smooth_noise(r, n, 70) + .008 * smooth_noise(r, n, 14))
    ph = TAU * np.cumsum(f) / SR
    y = np.zeros(n)
    for k in range(1, int(11000 / f0.min()) + 1):
        y += k ** -tilt * np.clip((11500 - k * f) / 2000, 0, 1) * np.sin(k * ph + .3 * k * k)
    if rough is not None:
        y *= 1 + rough * np.sin(ph / 2 + .4)
    return y


def nicker(r, i):
    s = (1.05, 1.2)[i]
    n = n_(s)
    u = np.linspace(0, 1, n)
    base = curve([(0, 118), (.25, 150), (.6, 132), (1, 92)], n) * (1, .9)[i]
    fl = flutter(r, n, curve([(0, 15), (.5, 12.5), (1, 10)], n), curve([(0, .55), (.2, .93), (1, .97)], n), 1.3)
    env = curve([(0, 0), (.09, .7), (.35, 1), (.7, .6), (1, 0)], n)
    x = voice(r, base * (.9 + .16 * fl), 1.05, .014, .35 * np.ones(n))
    x = x + .55 * r.normal(size=n) * (.3 + fl)
    y = tvfilt(x, lambda t, f: formants([260 + 60 * np.sin(3 * t), 620, 1180, 2250], [110, 180, 300, 600], [1, .7, .34, .10])(f))
    return filt(y * env * fl ** 1.5, hp(90), lp(3200))


sfx(var("horse_nicker", 2), -20, a=.004, b=.06)(nicker)


@sfx(var("horse_whinny", 3), -16, a=.004, b=.08)
def whinny(r, i):
    s = (1.9, 2.25, 1.6)[i]
    n = n_(s)
    top = (930, 860, 1010)[i]
    # squeal up, hold and waver, then tumble down in separate pulses to a throaty finish
    base = top * curve(([(0, .52), (.07, .93), (.17, 1.), (.36, .90), (.52, .80), (.60, .64), (.80, .53), (1, .36)],
                        [(0, .60), (.05, .80), (.12, .78), (.24, 1.), (.44, .92), (.56, .68), (.74, .60), (1, .38)],
                        [(0, .45), (.10, 1.), (.30, .94), (.42, .70), (.62, .62), (.80, .50), (1, .40)])[i], n)
    rate = curve([(0, 13.5), (.4, 12), (1, 8.2)], n) * (1 + .22 * smooth_noise(r, n, 7))
    ph = TAU * np.cumsum(rate) / SR
    trem = .5 + .5 * np.sin(ph)                                    # 1 = open, 0 = pinched
    on = curve([(0, 0), (.12, .10), (.28, .55), (.55, .9), (1, 1)], n)
    f0 = base * (1 + on * (.17 + .06 * smooth_noise(r, n, 6)) * (trem - .55)) * (1 + .02 * smooth_noise(r, n, 4))
    rough = curve([(0, .10), (.3, .16), (.6, .55), (1, .85)], n)
    src = voice(r, f0, .72, .007, rough)
    g0 = voice(r, f0 * 1.0 * curve([(0, 1.52), (.5, 1.61), (1, 1.70)], n), 1.3, .006) * curve([(0, .2), (.12, .75), (.6, .5), (1, .1)], n)  # second, unrelated voice: whinnies are biphonic
    amp = curve([(0, 0), (.035, .55), (.13, 1), (.5, .85), (.8, .5), (.95, .22), (1, 0)], n) * (1 - on * .88 * (1 - trem) ** 1.2) * (1 + on * .22 * smooth_noise(r, n, 9))
    air = r.normal(size=n) * curve([(0, .8), (.1, .40), (.5, .8), (1, 2.0)], n)
    x = src + g0 + air
    P = lambda t, pts: np.interp(np.clip(t / s, 0, 1), *zip(*pts))
    p = r.uniform(.95, 1.05)

    def mouth(t, f):
        c = [P(t, [(0, 620), (.15, 1020), (.5, 880), (1, 520)]) * p, P(t, [(0, 1350), (.15, 1900), (.5, 1650), (1, 1180)]) * p, 2850 * p, 4100 * p, 6200]
        return formants(c, [190, 260, 420, 700, 1500], [1, .85, .5, .24, .07])(f) + .03
    y = tvfilt(x, mouth) * amp
    y = filt(y, hp(230), eq(3000, 2, 1), lp(8500))
    out = np.concatenate([y, np.zeros(n_(.25))])
    for d, g in ((.047, .10), (.081, .07), (.133, .05)):           # open-air slap
        out[n_(d):] += g * filt(out, lp(2000))[:-n_(d)]
    return out


# ---------------------------------------------------------------- horse care and tack
@sfx(["horse_chew"], -22, a=.004, b=.05)
def _(r, i):
    y = np.zeros(n_(2.0))
    for k in range(4):
        t0, m = .05 + k * .46 + r.normal(0, .015), n_(.30)
        g = filt(r.normal(size=m), bp(620, .7)) * .5 + filt(r.normal(size=m), bp(1700, .8)) * .35
        g = g * (.25 + .75 * np.abs(smooth_noise(r, m, 38))) * curve([(0, 0), (.3, 1), (.7, .6), (1, 0)], m)
        add(y, g * .5, t0)
        add(y, crumbs(r, .32, 60, 600, 2600, .09, (.0015, .005)), t0 + .03, .30)
        add(y, burst(r, .1, .003, .014, bp(300, 1)), t0 + .27, .45)                      # teeth meet
    return y


@sfx(var("tack_creak", 3), -26, a=.003, b=.03)
def creak(r, i, s=None, fs=(470, 880, 1420, 2350)):
    n = n_(s or r.uniform(.30, .5))
    rate = curve([(0, r.uniform(45, 70)), (.5, r.uniform(80, 130)), (1, r.uniform(40, 60))], n) * (1 + .1 * smooth_noise(r, n, 25))
    ph = np.cumsum(rate) / SR
    x = np.zeros(n)
    k = np.nonzero(np.diff(np.floor(ph)))[0]                       # stick-slip: one tiny release per cycle
    x[k] = r.uniform(.4, 1, len(k))
    x = x + .012 * r.normal(size=n)
    w = r.uniform(.9, 1.12)
    y = sum(filt(x, bp(f * w, q)) * g for f, q, g in zip(fs, (7, 8, 7, 5), (1, .9, .55, .3)))
    return y * curve([(0, 0), (.3, 1), (.7, .8), (1, 0)], n)


def ring(r, base, s=.35):
    fs = base * np.array([1, 1.47, 2.09, 2.56, 3.1]) * r.uniform(.985, 1.015, 5)
    return modes(s, fs[fs < 15000], np.array([.09, .07, .045, .035, .02])[fs < 15000], np.array([1, .8, .6, .4, .25])[fs < 15000], r, .0001)


@sfx(var("tack_jingle", 2), -25)
def jingle(r, i):
    y = np.zeros(n_(.75))
    for k in range((5, 7)[i]):
        add(y, ring(r, r.choice([3150, 3720, 4400, 5100])), k * .055 + abs(r.normal(0, .02)), r.uniform(.3, 1) * .85 ** k)
    return y + .05 * burst(r, .75, .001, .02, bp(1200, 1))


@sfx(var("brush", 3), -25, a=.005, b=.05)
def _(r, i):
    s = r.uniform(.42, .56)
    n = n_(s)
    env = curve([(0, 0), (.18, 1), (.6, .75), (1, 0)], n)
    g = .55 + .45 * np.abs(smooth_noise(r, n, 160))
    y = tvfilt(r.normal(size=n), lambda t, f: formants([1500 + 1500 * np.sin(np.pi * min(1, t / s)), 5200], [2200, 4200], [1, .45])(f) * (f > 500)) * g
    return y * env + .05 * filt(r.normal(size=n), bp(260, 1)) * env


@sfx(var("hoofpick", 2), -23, a=.002, b=.03)
def _(r, i):
    y = np.zeros(n_(.62))
    n = n_(.30)
    scr = filt(r.normal(size=n), bp(2600, 1.3), hp(900)) + .7 * filt(r.normal(size=n), bp(950, 2))
    add(y, scr * (.2 + np.abs(smooth_noise(r, n, 90))) * curve([(0, 0), (.25, .7), (.8, 1), (1, 0)], n), .02, .5)
    add(y, .35 * ring(r, 3900, .2) + modes(.2, [720, 1240, 2100], [.012, .009, .006], [1, .7, .4], r, .0006), .0, .5)
    add(y, modes(.2, [640, 1130, 1900], [.013, .009, .006], [1, .7, .4], r, .0008), .31 + .03 * i, .7)
    add(y, crumbs(r, .3, 40, 900, 4000, .06), .33, .35)
    return y


def bubbles(r, sec, density, lo, hi, gain=lambda u: 1.):
    y = np.zeros(n_(sec))
    for _ in range(int(sec * density)):
        t = r.uniform(0, sec)
        f = np.exp(r.uniform(np.log(lo), np.log(hi)))
        add(y, bubble(f, r.uniform(3, 9) / f + .002, r.uniform(0, .12)), t, r.uniform(.1, 1) ** 2 * (lo / f) ** .35 * gain(t / sec))
    return y


@sfx(["water_pour"], -21, a=.01, b=.12)
def _(r, i):
    s = 2.4
    n = n_(s)
    env = curve([(0, 0), (.06, .8), (.8, 1), (.92, .3), (1, 0)], n)
    x = tvfilt(r.normal(size=n), lambda t, f: formants([500 + 330 * t, 1600 + 300 * t, 4500], [300, 1500, 4000], [1, .35, .12])(f))  # bucket fills, pitch rises
    return (.35 * x / x.std() * .3 + bubbles(r, s, 260, 380, 2600) * .30) * env + .25 * bubbles(r, s, 14, 400, 1100, lambda u: float(u > .75))


@sfx(var("eat_crunch", 2), -20)
def _(r, i):
    y = np.zeros(n_(.62))
    for t0, g in ((0, 1), (.055 + .02 * i, .6), (.24, .5), (.36, .35)):
        add(y, crumbs(r, .25, 90, 900, 5200, .016, (.0008, .004)), t0, .5 * g)
        add(y, burst(r, .25, .0006, .010, bp(1500, .6)) + .6 * burst(r, .25, .001, .014, bp(480, 1)), t0, .55 * g)
    return y


@sfx(["splash_big"], -16, a=.002, b=.15)
def _(r, i):
    s = 1.7
    y = np.zeros(n_(s))
    add(y, thump(.4, 150, 55, .07), 0, .8)
    add(y, burst(r, s, .006, .10, bp(650, .5)), 0, 1.5)
    add(y, burst(r, s, .035, .26, bp(2300, .4)), .02, 1.0)
    add(y, burst(r, s, .16, .32, bp(4200, .6)), .08, .35)          # spray falling back
    return y + bubbles(r, s, 230, 300, 3000, lambda u: np.exp(-u * 2.6)) * .35


@sfx(["jump_takeoff"], -18, b=.1)
def _(r, i):
    y = np.zeros(n_(.75))
    add(y, hoof("dirt", r), 0, .8)
    add(y, hoof("grass", r), .045, 1.)
    n = n_(.55)
    y2 = tvfilt(r.normal(size=n), lambda t, f: formants([350 + 1300 * t, 1400], [500, 1600], [1, .3])(f)) * curve([(0, 0), (.45, 1), (1, 0)], n)
    add(y, y2 / abs(y2).max(), .10, .30)
    add(y, creak(r, 0, .25), .05, 1.2)
    return y


@sfx(["jump_land"], -15, b=.08)
def _(r, i):
    y = np.zeros(n_(.75))
    for t0, g in ((0, .9), (.055, 1), (.19, .6), (.235, .65)):     # fores, then hinds
        add(y, hoof("dirt", r), t0, g)
        add(y, thump(.3, 120, 58, .06), t0, .6 * g)
    add(y, jingle(r, 0), .03, .05)
    return y + .10 * crumbs(r, .75, 90, 1500, 6000, .12)


def pole_hit(r, w=1., s=.45):
    fs = np.array([230, 470, 742, 1105, 1580, 2210]) * w * r.uniform(.98, 1.02, 6)
    return modes(s, fs, [.075, .06, .042, .028, .016, .01], [.55, 1, .9, .6, .4, .25], r, .0009) + .3 * burst(r, s, .0004, .004, bp(1900, .6))


@sfx(["pole_knock"], -17, b=.05)
def _(r, i):
    y = np.zeros(n_(1.15))
    for t0, g, w in ((0, 1, 1), (.115, .5, 1.06), (.20, .34, .97), (.262, .22, 1.05), (.305, .14, 1), (.56, .55, .8), (.655, .25, .84), (.72, .12, .82)):
        add(y, pole_hit(r, w), t0 + r.normal(0, .004), g)
    add(y, thump(.3, 130, 75, .05), .56, .4)
    return y


@sfx(["gate_open"], -20, a=.002, b=.08)
def _(r, i):
    y = np.zeros(n_(1.75))
    add(y, modes(.5, [612, 1130, 1985, 3110, 4720], [.05, .06, .045, .03, .02], [.7, 1, .8, .5, .3], r, .0004), .0, .5)
    add(y, modes(.5, [540, 1010, 2150], [.03, .04, .03], [1, .8, .5], r, .0006), .10, .45)
    c = creak(r, 0, 1.15, (640, 1180, 1960, 3050))
    add(y, c / abs(c).max(), .24, .42)
    add(y, pole_hit(r, .62), 1.40, .8)
    add(y, modes(.3, [890, 1720], [.03, .02], [1, .6], r, .0005), 1.43, .12)
    return y


# ---------------------------------------------------------------- UI and rewards
IR = reverb_ir(1.5, rng_for("uiroom"), 6000)


def wet(y, g=.25, tail=1.2):
    y = np.concatenate([y, np.zeros(n_(tail))])
    return pan(y, 0) * 1.414 + g * convolve(y, IR)[:len(y)]


def play(notes, sec):
    y = np.zeros(n_(sec))
    for inst, t, m, v in notes:
        add(y, inst(m, v), t)
    return fades(y, .0001, .4 * sec)        # tails still ringing at the end must not be chopped


@sfx(["ui_hover"], -34, b=.04)
def _(r, i):
    return modes(.12, [1180, 2360], [.016, .008], [1, .2], r, .0005)


@sfx(["ui_click"], -27, b=.04)
def _(r, i):
    return modes(.18, [587, 1174, 2420], [.026, .014, .006], [1, .45, .2], r, .0007) + .12 * burst(r, .18, .0005, .004, bp(1800, .8))


@sfx(["ui_open"], -26, b=.2)
def _(r, i):
    return wet(play([(harp, 0, 69, 5), (harp, .055, 74, 5), (harp, .11, 78, 6)], .7) + .02 * burst(r, .7, .05, .08, bp(2500, .7)), .22, .5)


@sfx(["ui_close"], -26, b=.2)
def _(r, i):
    return wet(play([(harp, 0, 78, 5), (harp, .055, 74, 5), (harp, .11, 69, 4)], .7) + .02 * burst(r, .7, .03, .06, bp(1700, .7)), .22, .5)


@sfx(["ui_error"], -25, b=.05)
def _(r, i):
    y = np.zeros(n_(.55))
    for t0, f, g in ((0, 233, 1), (.13, 196, .9)):
        add(y, modes(.4, [f, f * 2.0, f * 3.9], [.07, .035, .012], [1, .35, .15], r, .003), t0, g)
    return y


@sfx(["coin"], -22, b=.1)
def _(r, i):
    y = np.zeros(n_(.75))
    for t0, f, g in ((0, 2093, .6), (.07, 2794, 1)):
        add(y, modes(.65, np.array([1, 1.004, 2.41, 3.87]) * f, [.15, .13, .05, .025], [.7, .5, .35, .2], r, .0001), t0, g)
    add(y, ring(r, 5200, .2), .0, .12)
    return y


@sfx(["quest_new"], -21, b=.3)
def _(r, i):                                                        # opening leap of the main theme: D-A, G-F#
    n = [(harp, 0, 50, 7), (harp, .02, 57, 6), (harp, .0, 62, 7), (celesta, .0, 74, 6), (harp, .22, 69, 8), (celesta, .22, 81, 8), (harp, .24, 66, 5),
         (celesta, .62, 79, 5), (celesta, .80, 78, 6), (harp, .80, 66, 6), (harp, .82, 57, 5)]
    return wet(play(n, 2.2), .35)


@sfx(["quest_complete"], -20, b=.4)
def _(r, i):
    n = [(harp, 0, 55, 7), (harp, 0, 71, 6), (celesta, 0, 79, 6), (harp, .16, 59, 6), (celesta, .16, 83, 6), (harp, .32, 62, 7), (celesta, .32, 86, 7),
         (harp, .64, 50, 8), (harp, .66, 57, 7), (harp, .68, 62, 7), (harp, .70, 66, 7), (harp, .72, 69, 8), (harp, .74, 74, 8), (celesta, .72, 86, 9), (celesta, .9, 90, 6), (celesta, 1.05, 93, 5)]
    y = wet(play(n, 3.0), .4)
    for m in (50, 57, 62, 66, 74):
        s = section(m, 1.1, 5, r, .25, 1.0) * .5
        y[n_(.6):n_(.6) + len(s)] += s
    return y


@sfx(["level_up"], -19, b=.4)
def _(r, i):
    run = [62, 66, 69, 74, 78, 81, 86]
    n = [(harp, k * .07, m, 6 + k // 3) for k, m in enumerate(run)] + [(celesta, .28 + k * .09, m, 7) for k, m in enumerate([86, 90, 93, 98])]
    n += [(harp, .56, m, 8) for m in (43, 50, 59, 62, 67)] + [(harp, 1.0, m, 8) for m in (38, 50, 57, 62, 66, 74)] + [(celesta, 1.0, 98, 9), (celesta, 1.0, 90, 7)]
    y = wet(play(n, 3.4), .4)
    for ms, t0, d in (((50, 59, 62, 67), .5, .45), ((50, 57, 62, 66, 74), .95, 1.2)):
        for m in ms:
            s = section(m, d, 6, r, .16, .9) * .6
            y[n_(t0):n_(t0) + len(s)] += s
    d = pan(frame_drum(8), 0)
    y[n_(1.0):n_(1.0) + len(d)] += d * .7
    return y


@sfx(["discover"], -22, b=.5)
def _(r, i):                                                        # lydian harp glissando up into slow celesta sparkle
    gl = [55, 59, 62, 66, 67, 69, 71, 74, 78, 79, 81, 83, 86]
    n = [(harp, .055 * k * (1 + .02 * k), m, min(8, 4 + k // 3)) for k, m in enumerate(gl)]
    n += [(celesta, .75 + t, m, v) for t, m, v in ((0, 91, 7), (.17, 97, 5), (.31, 98, 6), (.52, 102, 4), (.78, 98, 4), (1.15, 103, 3))]
    y = wet(play(n, 3.6), .55, 1.6)
    for m in (55, 62, 66, 73):
        s = section(m, 1.6, 4, r, .7, 1.3) * .35
        y[n_(.3):n_(.3) + len(s)] += s
    return y


@sfx(["bond_up"], -21, b=.5)
def _(r, i):                                                        # warm: guitar IV-I with an answering celesta third
    n = [(guitar, 0, 43, 7), (guitar, .03, 59, 6), (guitar, .06, 62, 6), (guitar, .10, 67, 6), (celesta, .12, 83, 5), (guitar, .55, 45, 5), (guitar, .56, 61, 5), (celesta, .55, 85, 5),
         (guitar, .95, 38, 7), (guitar, .98, 57, 6), (guitar, 1.01, 62, 6), (guitar, 1.05, 66, 7), (guitar, 1.05, 69, 6), (celesta, .97, 86, 7), (celesta, 1.2, 90, 5)]
    y = wet(play(n, 3.2), .35)
    for m, t0, d in ((55, .0, .9), (59, .0, .9), (62, 0, 2.0), (57, .95, 1.1), (66, .95, 1.1)):
        s = section(m, d, 4, r, .4, .9) * .5
        y[n_(t0):n_(t0) + len(s)] += s
    return y


@sfx(["countdown_tick"], -22, b=.05)
def _(r, i):
    return modes(.3, [784, 1568, 2950], [.045, .02, .007], [1, .3, .2], r, .001) + .1 * burst(r, .3, .0004, .004, bp(1500, .7))


@sfx(["countdown_go"], -18, b=.3)
def _(r, i):
    y = play([(harp, .0, m, 9) for m in (50, 62, 69, 74, 78)] + [(celesta, 0, 86, 9), (celesta, .02, 93, 7)], 1.5)
    y += modes(1.5, [1174.7, 2349, 3900], [.16, .07, .02], [1, .3, .15], r, .001) * .5
    add(y, frame_drum(9), 0, .8)
    return wet(y, .3, .8)


@sfx(["crowd_applause"], -20, a=.02, b=.7)
def _(r, i):
    s = 3.6
    y = np.zeros((n_(s), 2))
    for c in range(85):
        rate, f = r.uniform(3.2, 5.2), np.exp(r.normal(np.log(1150), .28))
        far = r.uniform(.15, 1) ** 1.5
        cl = [burst(r, .06, .0006, r.uniform(.004, .009), bp(f * r.uniform(.93, 1.07), 1.6), lp(2500 + 7000 * far)) for _ in range(4)]
        p, t = r.uniform(-.9, .9), r.uniform(0, .45)
        stop = r.uniform(2.3, 3.5)
        while t < stop:
            x = pan(cl[r.integers(4)], p) * far * r.uniform(.6, 1)
            k = n_(t)
            m = min(len(x), len(y) - k)
            y[k:k + m] += x[:m]
            t += 1 / rate * (1 + r.normal(0, .07))
    y += .9 * convolve(y.mean(1), reverb_ir(.9, r, 3500))[:len(y)]
    return y * curve([(0, .1), (.12, 1), (.6, .9), (1, 0)], len(y))[:, None]


@sfx(["bell"], -17, b=.6)
def _(r, i):                                                        # hum, prime, tierce, quint, nominal...
    p = 523.25
    fs = p * np.array([.5, .5012, 1, 1.0015, 1.2, 1.5, 2, 2.003, 2.52, 2.67, 3.01, 4.17, 5.43])
    return modes(3.6, fs, [1.5, 1.4, .9, .85, .75, .45, .5, .45, .25, .2, .17, .09, .05], [.5, .3, .6, .5, .6, .3, .8, .5, .35, .3, .3, .25, .18], r, .0004)


if __name__ == "__main__":
    fams = {}
    for j in JOBS:
        if j[0].startswith(ONLY):
            fams.setdefault("hoof" if j[0].startswith("hoof_") else re.sub(r"_\d$", "", j[0]), []).append(j)
    for fam, js in fams.items():
        save_family(fam, [(nm, fn(rng_for(nm), i), kw) for nm, fn, i, _, kw in js], js[0][3])
