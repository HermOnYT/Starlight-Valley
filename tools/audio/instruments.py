"""Acoustic-style instruments. Plucked: Karplus-Strong solved in the frequency domain
(exact fractional tuning, arbitrary loss per partial). Bowed/blown: band-limited additive lines."""
import functools
import numpy as np
from dsp import *


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def _string(f0, t60, fdamp, bright, pos, r):
    n = n_(min(t60 * 1.15, 7))
    f = np.fft.rfftfreq(n, 1 / SR)
    N = SR / f0
    loss = 10 ** (-3 / f0 / (t60 / (1 + (f / fdamp) ** 1.6)))
    exc = lp(bright, .6)(f) * (1 - .92 * np.exp(-1j * TAU * f * pos / f0))
    exc *= np.exp(1j * np.cumsum(r.normal(size=len(f))) * .01)
    y = np.fft.irfft(exc / (1 - loss * np.exp(-1j * TAU * f * N / SR)), n)
    y = filt(y, hp(f0 * .7))
    return y / np.abs(y).max()


@functools.lru_cache(4096)
def harp(m, vel, rr=0):
    r = np.random.default_rng(m * 1000 + vel * 10 + rr)
    f0 = hz(m) * 2 ** (r.normal(0, 1.5) / 1200)
    y = _string(f0, 6.5 * 2 ** (-(m - 48) / 22), 4500, 900 + 330 * vel + f0, .32 + r.uniform(-.03, .03), r)
    t = np.arange(len(y)) / SR
    y = y + .05 * filt(r.normal(size=len(y)), bp(1100, .8)) * np.exp(-t / .008)
    y = filt(y, eq(210, 3, 1.2), eq(420, 2, 1.5), hishelf(5000, -5))
    return fades(y, .0012, .2) * (vel / 10) ** 1.4


@functools.lru_cache(4096)
def guitar(m, vel, rr=0):
    r = np.random.default_rng(m * 1000 + vel * 10 + rr + 7)
    f0 = hz(m) * 2 ** (r.normal(0, 2) / 1200)
    y = _string(f0, 4.8 * 2 ** (-(m - 45) / 24), 3400, 1200 + 420 * vel, .2 + r.uniform(-.04, .04), r)
    t = np.arange(len(y)) / SR
    y = y + .10 * filt(r.normal(size=len(y)), bp(2300, .7)) * np.exp(-t / .004)
    y = y + .07 * np.sin(TAU * 104 * t) * np.exp(-t / .05)
    y = filt(y, eq(108, 4, 2.5), eq(205, 4, 3), eq(410, 2, 2), eq(1500, -2, 1), hishelf(4500, -4))
    return fades(y, .0008, .2) * (vel / 10) ** 1.4


@functools.lru_cache(1024)
def pizz(m, vel, rr=0):
    r = np.random.default_rng(m * 1000 + vel * 10 + rr + 9)
    y = _string(hz(m), 1.5, 500, 500 + 60 * vel, .24, r)
    y = filt(y, eq(120, 3, 1), lp(2200))
    return fades(y, .002, .2) * (vel / 10) ** 1.4


@functools.lru_cache(1024)
def celesta(m, vel, rr=0):
    r = np.random.default_rng(m * 1000 + vel * 10 + rr + 11)
    f0 = hz(m)
    k = 2 ** (-(m - 72) / 30)
    y = modes(3.2 * k, [f0, f0 * 1.0012, f0 * 2.003, f0 * 4.02, f0 * 6.9], np.array([.8, .7, .3, .12, .035]) * k,
              [.6, .4, .10, .05 + .012 * vel, .008 * vel], r, .0008)
    y += .12 * burst(r, len(y) / SR, .0005, .006, bp(900, .8))[:len(y)]
    return fades(y, .001, .2) * (vel / 10) ** 1.4


@functools.lru_cache(256)
def frame_drum(vel, kind=0, rr=0):
    """kind 0: bass stroke near centre, 1: edge tap, 2: finger brush."""
    r = np.random.default_rng(vel * 100 + kind * 10 + rr)
    if kind == 2:
        return burst(r, .16, .008, .03, bp(3200, .7)) * .25 * (vel / 10)
    f0 = 82 if kind == 0 else 128
    fs = f0 * np.array([1, 1.59, 2.14, 2.30, 2.65, 2.92, 3.6])
    a = np.array([1, .45, .3, .2, .15, .1, .08]) if kind == 0 else np.array([.3, .6, .7, .6, .5, .4, .4])
    y = modes(.9, fs * r.uniform(.995, 1.005, 7), np.array([.2, .12, .09, .08, .06, .05, .04]) * (1 if kind == 0 else .7), a, r, .004 if kind == 0 else .0018)
    y += .35 * thump(.9, f0 * 1.5, f0, .12)
    y += (.10 if kind == 0 else .3) * burst(r, .9, .0008, .012, bp(1500, .6))
    return fades(y, .001, .1) * (vel / 10) ** 1.3 * .8


@functools.lru_cache(64)
def shaker(vel, rr=0):
    r = np.random.default_rng(vel * 100 + rr + 5)
    t = tt(.11)
    y = filt(r.normal(size=len(t)), bp(6200, .9), hp(2500))
    return y * np.sin(np.pi * np.clip(t / .09, 0, 1)) ** 2 * .3 * vel / 10


@functools.lru_cache(512)
def _saw_table(nh, tilt):
    k = np.arange(1, nh + 1)
    p = np.arange(4097) / 4096
    a = k ** -tilt
    y = np.zeros(4097)
    for i, g in zip(k, a):
        y += g * np.sin(TAU * i * p + .35 * i * i % TAU)
    return y / np.sqrt((y ** 2).mean())


def section(m, sec, vel, r, attack=.32, release=.55, players=6):
    """String section note, stereo: independent players with their own detune, vibrato and entry."""
    n = n_(sec + release)
    f0 = hz(m)
    tab = _saw_table(max(3, int(min(40, 9000 / f0))), round(1.45 - .03 * vel, 2))
    t = np.arange(n) / SR
    env = np.minimum(1, t / attack) ** 1.3 * np.clip((sec + release - t) / release, 0, 1) ** 1.5
    out = np.zeros((n, 2))
    for i in range(players):
        det = r.normal(0, 5) + 3 * smooth_noise(r, n, 1.2)
        vib = 7 * np.minimum(1, t / .8) * np.sin(TAU * r.uniform(4.9, 6.1) * t + r.uniform(0, TAU))
        ph = (np.cumsum(f0 * 2 ** ((det + vib) / 1200)) / SR + r.uniform()) % 1 * 4096
        j = ph.astype(int)
        y = tab[j] + (tab[j + 1] - tab[j]) * (ph - j)
        out += pan(y * (1 + .10 * smooth_noise(r, n, 5)), (i / (players - 1) * 2 - 1) * .75)
    return out * (env / players ** .5 * (vel / 10) ** 1.2 * .22)[:, None]


# harmonic levels in dB, dB lost per harmonic when quiet, pitch glide, amp smoothing, vibrato (cents, Hz, AM), breath
LINES = {
    "flute": ([0, -7, -14, -24, -30, -38, -44, -50], 1.6, .011, .026, (13, 5.0, .16), .035),
    "whistle": ([0, -14, -20, -32, -38, -46], 1.5, .009, .016, (9, 5.4, .08), .045),
    "horn": ([0, -1, -4, -8, -13, -18, -23, -28, -33, -38, -43], 3.4, .022, .055, (4, 4.6, .04), .004),
    "cello": ([-9 * np.log2(k) * .85 for k in range(1, 29)], .45, .020, .050, (17, 5.3, .05), .010),
    "fiddle": ([-9 * np.log2(k) * .80 for k in range(1, 25)], .4, .012, .022, (13, 5.7, .05), .012),
}


def line(kind, notes, total, r):
    """Continuous monophonic line. notes: (t0, t1, midi, vel 0..1). Touching notes are slurred:
    one unbroken phase with a short glide and bow/breath dip instead of a new sample per note."""
    levels, dull, glide, soft, (vc, vf, vam), breath = LINES[kind]
    hop = 32
    cr = SR / hop
    n = n_(total) // hop * hop
    m = n // hop
    pitch, amp, vib = np.zeros(m), np.zeros(m), np.zeros(m)
    prev = 0
    for i, (a, b, mi, v) in enumerate(notes):
        i0, i1 = int(a * cr), max(int(b * cr), int(a * cr) + 2)
        pitch[prev if i == 0 or a - notes[i - 1][1] > .03 else i0:] = mi
        u = np.linspace(0, 1, i1 - i0)
        amp[i0:i1] = v * (.82 + .25 * np.sin(np.pi * u ** .8) - .10 * u)
        ts = u * (b - a)
        vib[i0:i1] = np.clip((ts - .18) / .45, 0, 1)
        if i and a - notes[i - 1][1] < .03:
            d = int(.018 * cr)
            amp[i0:i0 + d] *= .45 if notes[i - 1][2] == mi else .80
        prev = i1

    def gs(x, s):
        k = np.exp(-.5 * (np.arange(-int(4 * s * cr), int(4 * s * cr) + 1) / (s * cr)) ** 2)
        return np.convolve(np.pad(x, len(k) // 2, mode="edge"), k / k.sum(), "valid")
    amp, pitch, vib = gs(amp, soft), gs(pitch, glide), gs(vib, .05)
    tc = np.arange(m) / cr
    ph = TAU * np.cumsum(vf * (1 + .05 * np.interp(tc, np.arange(0, total + 2, .7), r.normal(size=len(np.arange(0, total + 2, .7)))))) / cr
    drift = np.interp(tc, np.arange(0, total + 1, .3), r.normal(0, 2.5, len(np.arange(0, total + 1, .3))))
    f = hz(pitch + (vc * vib * np.sin(ph) + drift) / 100)
    amp = amp * (1 + vam * vib * np.sin(ph + .6))
    up = lambda x: np.interp(np.arange(n) / hop, np.arange(m), x)
    fs, am = up(f), up(amp)
    phase = TAU * np.cumsum(fs) / SR
    y = np.zeros(n)
    jit = [up(np.interp(tc, np.arange(0, total + 1, .04), r.normal(size=len(np.arange(0, total + 1, .04))))) for _ in range(3)]
    quiet = 1 - np.clip(am, 0, 1)
    on = am > 1e-4
    for k, l in enumerate(levels, 1):
        g = 10 ** ((l - dull * (k - 1) * quiet[on]) / 20) * np.clip((15000 - k * fs[on]) / 3000, 0, 1)
        y[on] += g * (1 + .07 * jit[k % 3][on]) * np.sin(k * phase[on] + k * k * .4)
    y *= am
    nz = r.normal(size=n)
    if kind in ("flute", "whistle"):
        near = filt(nz, lp(160)) * np.sin(phase) * 9        # breath coloured by the tube's own resonance
        edge = np.clip(np.gradient(am) * SR * .05, 0, 1)    # chiff on attacks
        y += breath * am ** .7 * (near + .55 * filt(nz, bp(2600, .5))) + .05 * edge * filt(nz, bp(1900, .8))
        return filt(y, hishelf(6000, -4)) * .5
    y += breath * am * filt(nz, bp(2200, .5)) * 1.5
    if kind == "horn":
        return filt(y, eq(420, 3, 1), lp(2600)) * .30
    if kind == "cello":
        return filt(y, eq(115, 2, 2), eq(230, 4, 2.5), eq(420, 3, 2.5), eq(900, -3, 1.2), eq(1450, 3, 2), lp(4200)) * .42
    return filt(y, eq(290, 3, 3), eq(480, 4, 3), eq(1000, -2, 1.5), eq(2400, 2, 1.2), lp(6500)) * .36
