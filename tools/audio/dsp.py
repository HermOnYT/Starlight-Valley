"""Shared DSP for Starlight Valley's offline audio synthesis (numpy only).
Filters are analog-prototype responses applied by FFT, so they are causal-sounding and,
with circ=True, periodic: a loop filtered that way stays seamless."""
import os, wave, zlib
import numpy as np

SR = 44100
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "audio"))
TAU = 2 * np.pi


def rng_for(name):
    return np.random.default_rng(zlib.crc32(name.encode()))


def db(x):
    return 10 ** (x / 20)


def n_(sec):
    return int(round(sec * SR))


def tt(sec):
    return np.arange(n_(sec)) / SR


# ---- filters: each returns a function of frequency
def lp(fc, q=.707): return lambda f: 1 / (1 - (f / fc) ** 2 + 1j * f / (fc * q))
def hp(fc, q=.707): return lambda f: -(f / fc) ** 2 / (1 - (f / fc) ** 2 + 1j * f / (fc * q))
def bp(fc, q=1.): return lambda f: (1j * f / (fc * q)) / (1 - (f / fc) ** 2 + 1j * f / (fc * q))


def eq(fc, gain_db, q=1.):
    g = db(gain_db)
    return lambda f: (1 - (f / fc) ** 2 + 1j * g * f / (fc * q)) / (1 - (f / fc) ** 2 + 1j * f / (fc * q))


def hishelf(fc, gain_db):
    g = db(gain_db)
    return lambda f: (1 + 1j * np.sqrt(g) * 1.414 * f / fc - g * (f / fc) ** 2) / (1 + 1.414j * f / fc - (f / fc) ** 2)


def filt(x, *hs, circ=False):
    n = x.shape[0]
    m = n if circ else n + SR // 4
    f = np.fft.rfftfreq(m, 1 / SR)
    H = np.ones(len(f), complex)
    for h in hs:
        H = H * h(f)
    X = np.fft.rfft(x, m, axis=0)
    return np.fft.irfft(X * (H[:, None] if x.ndim == 2 else H), m, axis=0)[:n]


def tvfilt(x, mag, nfft=1024):
    """Time-varying magnitude filter. mag(t_seconds, freqs) -> gains."""
    hop = nfft // 4
    pad = np.concatenate([np.zeros(nfft), x, np.zeros(nfft)])
    w = np.hanning(nfft + 1)[:-1]
    f = np.fft.rfftfreq(nfft, 1 / SR)
    out = np.zeros_like(pad)
    for i in range(0, len(pad) - nfft, hop):
        out[i:i + nfft] += w * np.fft.irfft(np.fft.rfft(pad[i:i + nfft] * w) * mag((i - nfft / 2) / SR, f))
    return out[nfft:nfft + len(x)] / 1.5


def formants(fs, bws, gs):
    return lambda f: sum(g / np.sqrt(1 + ((f - c) / (b / 2)) ** 2) for c, b, g in zip(fs, bws, gs))


# ---- building blocks
def curve(points, n):
    """Smooth breakpoint curve [(t01, value)...] over n samples."""
    p = np.array(points, float)
    u = np.linspace(0, 1, n)
    i = np.clip(np.searchsorted(p[:, 0], u, side="right") - 1, 0, len(p) - 2)
    a = np.clip((u - p[i, 0]) / np.maximum(p[i + 1, 0] - p[i, 0], 1e-9), 0, 1)
    a = a * a * (3 - 2 * a)
    return p[i, 1] * (1 - a) + p[i + 1, 1] * a


def smooth_noise(r, n, rate):
    """Random walk-ish control signal, about unit variance, bandlimited to `rate` Hz."""
    k = max(4, int(n / SR * rate * 2) + 4)
    return np.interp(np.linspace(0, k - 3, n), np.arange(k), r.normal(size=k)) * 1.2


def modes(sec, fs, taus, amps, r, contact=.0015):
    """Modal impact struck with a half-sine contact pulse, so there is a real transient, not a beep."""
    t = tt(sec)
    y = sum(a * np.sin(TAU * f * t + r.uniform(-.4, .4)) * np.exp(-t / tau) for f, tau, a in zip(fs, taus, amps))
    k = np.sin(np.pi * np.arange(1, max(4, n_(contact))) / max(4, n_(contact)))
    return np.convolve(y, k / k.sum())[:len(t)]


def burst(r, sec, attack, tau, *hs):
    t = tt(sec)
    return filt(r.normal(size=len(t)), *hs) * (1 - np.exp(-t / max(attack, 1e-4))) * np.exp(-t / tau)


def thump(sec, f0, f1, tau, drop=.02):
    t = tt(sec)
    f = f1 + (f0 - f1) * np.exp(-t / drop)
    return np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / tau) * (1 - np.exp(-t / .0015))


def bubble(f, tau, rise=.15):
    t = np.arange(n_(tau * 7)) / SR
    return np.sin(TAU * f * (t + rise * t * t / (2 * tau))) * np.exp(-t / tau) * np.minimum(1, t * f / 2)


def add(buf, x, t, g=1.):
    """Mix x into buf at time t, clipped to the buffer."""
    i = n_(t)
    if i < 0:
        x, i = x[-i:], 0
    m = min(len(x), len(buf) - i)
    if m > 0:
        buf[i:i + m] += g * x[:m]


def pan(x, p):
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1)


def add_loop(buf, x, t, g=1., p=0.):
    """Mix x (mono or stereo) into a periodic stereo buffer, wrapping past the end."""
    if x.ndim == 1:
        x = pan(x, p)
    n = len(buf)
    i = n_(t) % n
    while len(x):
        m = min(len(x), n - i)
        buf[i:i + m] += g * x[:m]
        x, i = x[m:], 0


def reverb_ir(sec, r, bright=5000, pre=.012, low=1.15):
    """Stereo IR: sparse early reflections into a diffuse tail whose highs decay faster."""
    n = n_(sec * 1.2)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for c in range(2):
        for f0, k in ((250, low), (1000, 1.), (3500, .7), (9000, .4)):
            out[:, c] += filt(r.normal(size=n), bp(f0, .6)) * np.exp(-6.9 * t / (sec * k)) * lp(bright)(np.array([f0]))[0].__abs__()
        out[:, c] *= 1 - np.exp(-t / .02)
        for _ in range(9):
            i = n_(r.uniform(.004, .06))
            out[i, c] += r.choice([-1, 1]) * r.uniform(.5, 1.5)
    out = np.concatenate([np.zeros((n_(pre), 2)), out])
    return out / np.sqrt((out ** 2).sum(0))


def convolve(x, ir, circ=False):
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    n = len(x)
    m = n if circ else n + len(ir)
    if circ and len(ir) > n:
        raise ValueError("loop shorter than reverb")
    return np.fft.irfft(np.fft.rfft(x, m, axis=0) * np.fft.rfft(ir, m, axis=0), m, axis=0)


# ---- level and output
def kweight(x, circ=False):
    return filt(x, hp(38, .5), hishelf(1500, 4), circ=circ)


def loud_short(x):
    """Peak 100 ms K-weighted level (dB): roughly how loud a one-shot is heard."""
    e = np.cumsum(np.concatenate([[0], np.pad(kweight(x if x.ndim == 1 else x.mean(1)), (0, 4410)) ** 2]))
    return 10 * np.log10((e[4410:] - e[:-4410]).max() / 4410 + 1e-12)


def loud_int(x):
    """Integrated K-weighted loudness (LUFS-like, relative-gated)."""
    k = kweight(x, True)
    p = (k[:len(k) // 4410 * 4410] ** 2).sum(1).reshape(-1, 4410).mean(1)
    p = np.convolve(p, np.ones(4) / 4, "valid")
    p = p[p > p.mean() * .1]
    return -.69 + 10 * np.log10(p.mean() + 1e-15)


def limit(x, ceil_db=-3.0, circ=False, blk=32):
    """Smooth look-ahead peak limiter."""
    c = db(ceil_db)
    a = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    m = -(-len(a) // blk)
    pk = np.pad(a, (0, m * blk - len(a))).reshape(m, blk).max(1)
    g = np.minimum(1, c / np.maximum(pk, 1e-9))
    w = 4
    mode = "wrap" if circ else "edge"
    g = np.lib.stride_tricks.sliding_window_view(np.pad(g, 2 * w, mode=mode), 2 * w + 1).min(1)
    k = np.hanning(2 * w + 3)[1:-1]
    g = np.convolve(g, k / k.sum(), "valid")
    g = np.interp((np.arange(len(a)) + .5) / blk - .5, np.arange(m), g)
    y = x * (g if x.ndim == 1 else g[:, None])
    return np.clip(y, -c, c)


def fades(x, a=.0008, b=.012):
    x = x.copy()
    i, o = max(2, n_(a)), n_(b)
    fi, fo = np.linspace(0, 1, i), .5 + .5 * np.cos(np.linspace(0, np.pi, o))
    if x.ndim == 2:
        fi, fo = fi[:, None], fo[:, None]
    x[:i] *= fi
    x[-o:] *= fo
    return x


def save_family(fam, items, mix):
    """Variants share one loudness; the family's highest peak sits at -3 dB. `mix` is the intended
    in-game loudness, so the printed gain is the volume_db that restores a natural balance."""
    done = []
    for name, x, kw in items:
        a, b = kw.get("a", .0008), kw.get("b", .012)
        x = filt(x, hp(32))
        e = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
        last = np.nonzero(e > e.max() * 8e-4)[0][-1]                # ends 62 dB below its peak
        x = fades(x[:min(len(x), last + n_(b))], a, b)
        done.append((name, x * db(-20 - loud_short(x))))
    pk = [20 * np.log10(np.abs(x).max()) for _, x in done]
    g = -3 - np.sort(pk)[len(pk) // 2 if len(pk) > 1 else 0] - (1 if len(pk) > 1 else 0)  # spiky outliers get limited
    print(f"{fam:16s} volume_db {mix + 20 - g:+5.1f}   loud {g-20:5.1f}  peaks {min(pk)+g:5.1f}..{max(pk)+g:5.1f}", flush=True)
    for name, x in done:
        x = limit(x * db(g))
        r = np.random.default_rng(1)
        q = np.round(x * 32767 + r.uniform(-.5, .5, x.shape) * (x != 0)).astype("<i2")
        p = os.path.join(ROOT, "sfx", name + ".wav")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with wave.open(p, "wb") as w:
            w.setnchannels(1 if x.ndim == 1 else 2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(q.tobytes())


def save_loop(rel, x, target, kbps=160, rotate=False):
    import aud
    x = filt(x, hp(28), circ=True)
    if rotate:                                                      # put the seam in the calmest 50 ms, where codec error is smallest
        e = (np.diff(x, axis=0, append=x[:1]) ** 2).sum(1)
        c = np.cumsum(np.concatenate([e[-1102:], e, e[:1103]]))
        x = np.roll(x, -int((c[2205:2205 + len(x)] - c[:len(x)]).argmin()), 0)
    x = x * db(target - loud_int(x))
    pk = 20 * np.log10(np.abs(x).max())
    x = limit(x, -3.4, circ=True).astype(np.float32)
    p = os.path.join(ROOT, rel + ".ogg")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    aud.Sound.buffer(np.ascontiguousarray(x), SR).write(p, SR, 2, aud.FORMAT_S16, aud.CONTAINER_OGG, aud.CODEC_VORBIS, kbps * 1000)
    print(f"{rel:24s} {len(x)/SR:6.2f}s prelimit {pk:5.1f} dB lufs {loud_int(x):6.1f}", flush=True)
