"""Shared numpy painting helpers for the ground textures and foliage cards (seamless noise, stamps, png io)."""
import struct, zlib
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "assets/textures"
SS = 2            # everything is painted at 2048 and box-filtered down to 1024
N = 1024 * SS
TAU = 2 * np.pi


def write_png(path, a):
    a = np.clip(np.asarray(a) * 255 + .5, 0, 255).astype(np.uint8)
    h, w, c = a.shape
    f = a.copy()
    f[1:] -= a[:-1]                       # PNG "up" filter
    raw = np.concatenate([np.full((h, 1), 2, np.uint8), f.reshape(h, -1)], 1).tobytes()
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw, 7)) + chunk(b"IEND", b""))


def read_png(path):
    """Reads files made by write_png."""
    d = Path(path).read_bytes()
    w, h, _, ct = struct.unpack(">IIBB", d[16:26])
    c = {2: 3, 6: 4}[ct]
    i, z = 33, b""
    while i < len(d):
        n = struct.unpack(">I", d[i:i + 4])[0]
        if d[i + 4:i + 8] == b"IDAT":
            z += d[i + 8:i + 8 + n]
        i += n + 12
    f = np.frombuffer(zlib.decompress(z), np.uint8).reshape(h, -1)[:, 1:]
    return np.add.accumulate(f, 0, dtype=np.uint8).reshape(h, w, c) / 255.


def col(hexstr):
    return np.array([int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def down(a, k=SS):
    h, w = a.shape[:2]
    return a.reshape(h // k, k, w // k, k, -1).mean((1, 3)).squeeze()


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)
    return a + (b - a) * (t[..., None] if np.ndim(a) == 3 or np.ndim(b) == 3 or (np.ndim(a) == 1 and t.ndim == 2) else t)


def noise(seed, lo=1, hi=1e9, beta=1.0, sx=1., sy=1., n=N):
    """Seamless band-limited 1/f^beta noise, zero mean unit variance. sx/sy > 1 stretches features along x/y."""
    r = np.random.default_rng(seed)
    F = np.fft.rfft2(r.standard_normal((n, n)))
    fy, fx = np.fft.fftfreq(n, 1 / n)[:, None], np.fft.rfftfreq(n, 1 / n)[None]
    f = np.sqrt((fx * sx) ** 2 + (fy * sy) ** 2)
    f[0, 0] = 1
    amp = f ** -(beta + 1) * np.exp(-(lo / f) ** 4 * .7) * np.exp(-(f / hi) ** 2)
    amp[0, 0] = 0
    out = np.fft.irfft2(F * amp, (n, n))
    return out / out.std()


def blur(a, s, n=None):
    n = a.shape[0]
    fy, fx = np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]
    g = np.exp(-2 * (np.pi * s) ** 2 * (fx ** 2 + fy ** 2))
    if a.ndim == 3:
        return np.stack([blur(a[..., i], s) for i in range(a.shape[2])], -1)
    return np.fft.irfft2(np.fft.rfft2(a) * g, (n, n))


def sample(a, dx, dy):
    """Nearest lookup with a wrapped per-pixel offset (domain warp)."""
    n = a.shape[0]
    y, x = np.mgrid[0:n, 0:n]
    return a[np.round(y + dy).astype(int) % n, np.round(x + dx).astype(int) % n]


def voronoi(seed, gx, gy, jitter=.85, wx=0, wy=0, n=N):
    """Seamless cells. Returns distance to cell border (cell units), F1, cell id, offset from the cell centre."""
    r = np.random.default_rng(seed)
    px, py = r.random((gy, gx)) * jitter + (1 - jitter) / 2, r.random((gy, gx)) * jitter + (1 - jitter) / 2
    y, x = np.mgrid[0:n, 0:n] / n
    x, y = (x + wx) * gx, (y + wy) * gy
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    nb = [(i, j) for j in (-2, -1, 0, 1, 2) for i in (-2, -1, 0, 1, 2) if abs(i) + abs(j) < 4]
    D = lambda i, j: (ix + i + px[(iy + j) % gy, (ix + i) % gx] - x, iy + j + py[(iy + j) % gy, (ix + i) % gx] - y)
    f1 = np.full(x.shape, 9.)
    bx, by, cid = np.zeros_like(x), np.zeros_like(x), np.zeros(x.shape, int)
    for i, j in nb:
        dx, dy = D(i, j)
        d = dx * dx + dy * dy
        m = d < f1
        f1[m], bx[m], by[m] = d[m], dx[m], dy[m]
        cid[m] = (((iy + j) % gy) * gx + (ix + i) % gx)[m]
    edge = np.full(x.shape, 9.)
    for i, j in nb:
        dx, dy = D(i, j)
        ex, ey = dx - bx, dy - by
        l = np.sqrt(ex * ex + ey * ey)
        ok = l > 1e-6
        d = np.where(ok, ((bx + dx) * ex + (by + dy) * ey) / 2 / np.maximum(l, 1e-6), 9)
        edge = np.minimum(edge, d)
    return edge, np.sqrt(f1), cid, -bx, -by


class Canvas:
    """Painter surface; wrap=True is a seamless ground tile, wrap=False a transparent foliage card."""

    def __init__(s, wrap, base=(0, 0, 0), h=None):
        s.wrap = wrap
        s.rgb = np.ones((N, N, 3), np.float32) * np.asarray(base, np.float32)
        s.h = np.zeros((N, N), np.float32) if h is None else h.astype(np.float32)
        s.a = np.zeros((N, N), np.float32)
        s.nx, s.ny = np.zeros((N, N), np.float32), np.zeros((N, N), np.float32)

    def window(s, x0, x1, y0, y1):
        xs, ys = np.arange(int(x0), int(x1) + 1), np.arange(int(y0), int(y1) + 1)
        if not s.wrap:
            xs, ys = xs[(xs >= 0) & (xs < N)], ys[(ys >= 0) & (ys < N)]
        return xs, ys

    def leaf(s, x, y, ang, L, W, prof, color, bend=0., cup=.5, tilt=(0, 0), z=None, dz=0, vein=None, shadow=.3, ragged=None):
        """A blade/leaf/petal rooted at x,y growing along ang (radians, y down). prof(s, |t|) -> half width 0..1.
        color: rgb or fn(s, t)->rgb. z: height-buffered (ground) with dz rise to tip, None: painter's order."""
        c, sn = np.cos(ang), np.sin(ang)
        ex, ey = x + c * L, y + sn * L
        # bend is a sideways quadratic offset in units of L
        bx, by = -sn * bend * L, c * bend * L
        pad = W * 1.25 + 8
        X = [x, ex, ex + bx, x + bx * .3]; Y = [y, ey, ey + by, y + by * .3]
        xs, ys = s.window(min(X) - pad, max(X) + pad, min(Y) - pad, max(Y) + pad)
        if len(xs) == 0 or len(ys) == 0:
            return
        dx, dy = (xs - x)[None].astype(np.float32), (ys - y)[:, None].astype(np.float32)
        u = (dx * c + dy * sn) / L
        v = (-dx * sn + dy * c - bend * L * u * u) / W
        av = np.abs(v)
        p = np.where((u > 0) & (u < 1), prof(np.clip(u, 0, 1), av), 0)
        m = av < p
        ix = np.ix_(ys % N, xs % N)
        if z is not None:
            hh = z + dz * u + .15 * dz * (1 - av)
            m &= hh > s.h[ix]
        if shadow and z is None:
            o = 7 * SS / 2
            us = ((dx - o * .5) * c + (dy - o) * sn) / L
            vs = (-(dx - o * .5) * sn + (dy - o) * c - bend * L * us * us) / W
            ps = np.where((us > -.02) & (us < 1.03), prof(np.clip(us, 0, 1), np.abs(vs)) + .06, 0)
            k = 1 - shadow * step(0, .25, ps - np.abs(vs)) * ~m
            s.rgb[ix] *= k[..., None]
        if not m.any():
            return
        q = v / np.maximum(p, 1e-3)
        rgb = color(u, v) if callable(color) else np.asarray(color)[None, None]
        rgb = np.broadcast_to(rgb, m.shape + (3,)).copy()
        nt = cup * q
        if vein:
            k, amt = vein                                      # k side veins, amt colour lift
            ph = (u - .35 * av) * k
            line = np.exp(-(((ph % 1) - .5) / .13) ** 2) * (av > .06)
            rib = np.exp(-(v / .07) ** 2) * (u < .95)
            rgb *= (1 + amt * (.55 * line + 1.3 * rib))[..., None]
            nt = nt + .35 * np.cos(ph * TAU) * np.sign(v) * (1 - line) - np.sign(v) * rib * .5
        nu = tilt[0] + .5 * (u - .5) * cup
        nt = nt + tilt[1]
        w = np.nonzero(m)
        gy, gx = (ys % N)[w[0]], (xs % N)[w[1]]
        s.rgb[gy, gx] = rgb[w]
        s.a[gy, gx] = 1
        s.nx[gy, gx] = (nu * c - nt * sn)[w]
        s.ny[gy, gx] = (nu * sn + nt * c)[w]
        if z is not None:
            s.h[gy, gx] = hh[w]

    def stem(s, pts, w0, w1, color, z=None):
        """Tapered rounded polyline in canvas pixels."""
        pts = np.asarray(pts, float)
        n = len(pts) - 1
        for i in range(n):
            a, b = pts[i], pts[i + 1]
            L = np.hypot(*(b - a)) + 1e-6
            wa, wb = w0 + (w1 - w0) * i / n, w0 + (w1 - w0) * (i + 1) / n
            e = wa / 2 / L
            s.leaf(*(a - (b - a) * e), np.arctan2(b[1] - a[1], b[0] - a[0]), L * (1 + 2 * e), wa / 2,
                   lambda u, v: 1 + (wb / wa - 1) * u, lambda u, v: np.asarray(color) * (1.08 - .45 * np.clip(v, -1, 1) ** 2 - .12 * v)[..., None],
                   cup=.9, shadow=0, z=z, dz=0)

    def stone(s, x, y, r, rng, color, z=0, height=1., flat=.5, squash=.7):
        """Irregular rounded pebble, height buffered."""
        xs, ys = s.window(x - r * 1.3, x + r * 1.3, y - r * 1.3, y + r * 1.3)
        dx, dy = (xs - x)[None] / r, (ys - y)[:, None] / r
        a = rng.random() * TAU
        c, sn = np.cos(a), np.sin(a)
        u, v = dx * c + dy * sn, (-dx * sn + dy * c) / squash
        th = np.arctan2(v, u)
        rad = 1 + .1 * np.cos(2 * th + rng.random() * 6) + .08 * np.cos(3 * th + rng.random() * 6) + .05 * np.cos(5 * th + rng.random() * 6)
        d = np.sqrt(u * u + v * v) / rad
        hh = z + height * r * np.clip(1 - d ** (2 / (1 - flat * .7)), 0, 1) ** .5 * (1 + .15 * u)
        ix = np.ix_(ys % N, xs % N)
        m = (d < 1) & (hh > s.h[ix])
        w = np.nonzero(m)
        gy, gx = (ys % N)[w[0]], (xs % N)[w[1]]
        s.h[gy, gx] = hh[w]
        s.a[gy, gx] = 1
        s.rgb[gy, gx] = np.asarray(color) * (1.06 - .22 * d[w] ** 3)[:, None]


def ao_from_height(h, scales=((6, .5), (24, .5)), k=1.):
    o = 0
    for sg, wt in scales:
        d = blur(h, sg) - h
        o = o + wt * d / (np.abs(d).mean() * 3 + 1e-6)
    return np.clip(1 - k * .45 * np.clip(o, -.25, 3), .15, 1)


def save_set(name, rgb, h, rough, strength=1., ao_k=1., bake=.45, ao=None):
    """h in pixels of the painted canvas. bake = how much AO is painted into the albedo."""
    ao = ao_from_height(h, k=ao_k) if ao is None else ao
    rgb = np.clip(rgb, 0, 1) * (1 - bake + bake * np.minimum(ao * 1.12, 1.1))[..., None]
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * strength
    nrm = np.stack([-gx, gy, np.ones_like(gx)], -1)           # OpenGL (+Y up)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    nrm = down(nrm)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    write_png(TEX / f"{name}_albedo.png", down(rgb))
    write_png(TEX / f"{name}_normal.png", nrm * .5 + .5)
    rough = np.broadcast_to(rough, h.shape)
    write_png(TEX / f"{name}_orm.png", np.stack([down(ao), down(rough), np.zeros((1024, 1024))], -1))
    print("saved", name, "mean rgb", (down(rgb).mean((0, 1)) * 255).round())


def dilate(rgb, a, it=None):
    """Push-pull fill of the colour below transparent pixels so mips never pick up a halo."""
    lv, c, w = [], rgb * a[..., None], a.copy()
    while c.shape[0] > 1:
        lv.append((c, w))
        c, w = down(c).reshape(c.shape[0] // 2, -1, 3), np.asarray(down(w)).reshape(c.shape[0] // 2, -1)
    f = c / np.maximum(w, 1e-6)[..., None]
    for c, w in reversed(lv):
        f = f.repeat(2, 0).repeat(2, 1)
        k = np.clip(w * 4, 0, 1)[..., None]
        f = np.where(w[..., None] > 1e-4, c / np.maximum(w, 1e-6)[..., None], f) * k + f * (1 - k)
    return f


def save_card(cv, name, strength=1.):
    a = down(cv.a)
    rgb = down(np.clip(cv.rgb, 0, 1) * cv.a[..., None]) / np.maximum(a, 1e-4)[..., None]
    rgb = dilate(rgb, a)
    n = np.stack([cv.nx * strength * .6, -cv.ny * strength * .6, np.ones_like(cv.nx)], -1) * cv.a[..., None]
    n = down(n)
    n = dilate(n / np.maximum(a, 1e-4)[..., None], a)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-4)
    a2 = np.clip((a - .5) * 1.3 + .5, 0, 1)
    write_png(TEX / "foliage" / f"{name}.png", np.dstack([rgb, a2]))
    write_png(TEX / "foliage" / f"{name}_normal.png", n * .5 + .5)
    print("saved", name, "coverage", a2.mean().round(3), "mean", (rgb[a > .5].mean(0) * 255).round())
