import zlib, struct
import numpy as np


def save_png(path, a):
    """a: HxWx(1,3,4) float 0..1, row 0 = top."""
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    if a.ndim == 2: a = a[..., None]
    h, w, c = a.shape; ct = {1: 0, 3: 2, 4: 6}[c]
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, ct, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 7)) + ch(b'IEND', b''))


def fbm(n, beta, seed, lo=1, hi=None, aniso=(1, 1)):
    """Seamless spectral noise, zero mean, unit variance."""
    rng = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n
    fy, fx = np.meshgrid(f * aniso[0], f * aniso[1], indexing='ij'); k = np.hypot(fx, fy); k[0, 0] = 1
    amp = k ** -beta; amp[k < lo] = 0
    if hi: amp *= np.exp(-(k / hi) ** 2)
    s = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * amp).real; s -= s.mean(); return s / s.std()


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength; dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * .5 + .5


def cells(n, count, seed, jitter=1.):
    """Seamless F1/F2 worley distances (in cells) and ids."""
    rng = np.random.default_rng(seed); g = int(count ** .5); p = (np.stack(np.meshgrid(np.arange(g), np.arange(g), indexing='ij'), -1) + .5 + (rng.random((g, g, 2)) - .5) * jitter)
    y, x = np.meshgrid(np.arange(n) * g / n, np.arange(n) * g / n, indexing='ij'); cy, cx = y.astype(int), x.astype(int)
    f1 = np.full((n, n), 9.); f2 = f1.copy(); idm = np.zeros((n, n), int)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            iy, ix = (cy + dy), (cx + dx); q = p[iy % g, ix % g]; py = q[..., 0] + (iy - iy % g); px = q[..., 1] + (ix - ix % g)
            d = np.hypot(py - y, px - x); m = d < f1; f2 = np.where(m, f1, np.minimum(f2, d)); idm = np.where(m, (iy % g) * g + ix % g, idm); f1 = np.minimum(f1, d)
    return f1, f2, idm
