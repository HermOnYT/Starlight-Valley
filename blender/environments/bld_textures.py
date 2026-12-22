"""Tileable architecture texture sets (numpy only). bl -b -P bld_textures.py [-- set ...]
1 tile = 2 m. Heights are in metres so normals are physically scaled. OpenGL normals (+Y up)."""
import numpy as np, zlib, struct, sys, os
N = 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'textures')
PX = 2.0 / N
J, I = np.meshgrid(np.arange(N), np.arange(N))          # J = x, I = y (up)
X, Y = J * PX, I * PX                                    # metres
_k = np.fft.fftfreq(N) * N
KX, KY = np.meshgrid(_k, _k)

def spec(seed, lo, hi, beta=1.0, ax=1.0, ay=1.0):
    """seamless band-limited noise, zero mean unit std; ax/ay >1 = finer along that axis"""
    r = np.random.default_rng(seed)
    k = np.sqrt((KX / ax) ** 2 + (KY / ay) ** 2) + 1e-6
    a = k ** -beta * (1 - np.exp(-(k / lo) ** 4)) * np.exp(-(k / hi) ** 4)
    a[0, 0] = 0
    n = np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * a).real
    return n / n.std()

def blur(h, px):
    f = np.exp(-2 * (np.pi * px / N) ** 2 * (KX ** 2 + KY ** 2))
    if h.ndim == 3:
        return np.stack([blur(h[..., i], px) for i in range(h.shape[2])], -1)
    return np.fft.ifft2(np.fft.fft2(h) * f).real

def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def mix(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a + (b - a) * (t[..., None] if np.ndim(t) == 2 else t)

def wrapd(d, p=2.0): return (d + p / 2) % p - p / 2

def table(seed, n=4096, lo=8, hi=400):
    r = np.random.default_rng(seed); k = np.abs(np.fft.fftfreq(n) * n) + 1e-6
    a = k ** -0.7 * (k > lo) * np.exp(-(k / hi) ** 2)
    t = np.fft.ifft(np.fft.fft(r.standard_normal(n)) * a).real
    return t / t.std()

def look(tab, x):
    n = len(tab); x = x * n; i = np.floor(x).astype(int); f = x - i
    return tab[i % n] * (1 - f) + tab[(i + 1) % n] * f

def png(path, a):
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)[::-1]
    raw = np.concatenate([np.zeros((a.shape[0], 1), np.uint8), a.reshape(a.shape[0], -1)], 1).tobytes()
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', a.shape[1], a.shape[0], 8, 2, 0, 0, 0))
                           + ch(b'IDAT', zlib.compress(raw, 7)) + ch(b'IEND', b''))

def save(name, col, h, rough, metal=0.0, gain=1.0, ao=None, aok=1.0):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * PX) * gain
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * PX) * gain
    n = np.stack([-dx, -dy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    if ao is None:
        ao = 1.0
        for s, w in ((3, .5), (10, .5), (28, .4)):
            ao = ao - w * np.clip((blur(h, s) - h) / (s * PX) * 3.0 * aok, 0, .8)
    o = np.stack([np.clip(ao, .15, 1), np.clip(rough, .04, 1) * np.ones((N, N)), metal * np.ones((N, N))], -1)
    os.makedirs(OUT, exist_ok=True)
    for s, a in (('albedo', col), ('normal', n * .5 + .5), ('orm', o)):
        png(os.path.join(OUT, f'{name}_{s}.png'), a)
    print('TEX', name, 'mean', np.round(col.mean((0, 1)), 2), 'rough', round(float(o[..., 1].mean()), 2), flush=True)

# ---------------------------------------------------------------- wood
def wood(seed, bid, xl, bw, ring=.011, knots=1, straight=.5):
    """bid: board id map, xl: metres across from board centre, bw: board width. -> late(0-1 dark grain), fibre, knot mask"""
    r = np.random.default_rng(seed); nb = int(bid.max()) + 1
    R = lambda a, b: r.uniform(a, b, nb)[bid]
    roll = (r.integers(0, N, nb)[bid] + I) % N
    warp = spec(seed + 1, 1, 9, 1.6, 3, 1)[roll, J]
    warp2 = spec(seed + 2, 4, 60, 1.3, 6, 1)[roll, J]
    ph, ph2 = R(0, 6.28), R(0, 6.28)
    c = R(-.6, .6) * bw
    d = R(.02, .10) + R(.01, .07) * np.sin(np.pi * Y + ph) + .02 * np.sin(2 * np.pi * Y + ph2)
    cath = np.sqrt((xl - c) ** 2 + d ** 2)
    st = (r.uniform(0, 1, nb) < straight)[bid]
    g = np.where(st, xl * .8 + .01 * np.sin(np.pi * Y + ph), cath) + warp * .0055 + warp2 * .0011
    km = np.zeros((N, N)); 
    for b in range(nb):
        for _ in range(r.poisson(knots)):
            yk = r.uniform(0, 2); xk = r.uniform(-.28, .28) * (bw[bid == b].max() if (bid == b).any() else .1)
            s = r.uniform(.007, .017); m = bid == b
            dx, dy = xl - xk, wrapd(Y - yk)
            q = np.sqrt((dx / s) ** 2 + (dy / (s * 1.5)) ** 2)
            g = g + m * (s * 2.6) * np.exp(-(q / 2.0) ** 2) * r.choice([-1, 1])
            km = np.maximum(km, m * (1 - ss(.75, 1.25, q)))
    p = g / ring + R(0, 9) + look(table(seed + 5), g * 1.3 + R(0, 1)) * .55
    f = p - np.floor(p)
    late = ss(.25, .88, f) * (1 - ss(.9, 1.0, f))
    late *= .55 + .45 * np.clip(.5 + .5 * look(table(seed + 6), g * .9 + R(0, 1)), 0, 1)
    fib = spec(seed + 3, 14, 420, .55, 9, .22)
    return late, fib, km

def boards(seed, n, wmin=.7, wmax=1.35):
    r = np.random.default_rng(seed); w = r.uniform(wmin, wmax, n); w = w / w.sum() * 2
    e = np.concatenate([[0], np.cumsum(w)]); bid = np.clip(np.searchsorted(e, X, 'right') - 1, 0, n - 1)
    return bid, X - (e[bid] + w[bid] / 2), w[bid]

def planks():
    bid, xl, bw = boards(4, 11); r = np.random.default_rng(40); nb = 11
    late, fib, km = wood(11, bid, xl, bw, knots=.75)
    edge = bw / 2 - np.abs(xl) + spec(12, 1, 30, 1.2, 1, 1) * .0006
    gap = 1 - ss(.0022, .0042, edge)
    big = spec(13, 1, 7, 1.4, 1.6, 1)
    pal = np.array([[.80, .60, .385], [.745, .55, .345], [.835, .655, .45], [.70, .505, .32], [.78, .575, .35]])
    base = pal[r.integers(0, 5, nb)[bid]] * (1 + r.uniform(-.055, .055, nb)[bid])[..., None]
    c = mix(base, base * [.70, .59, .47], late * .62)
    c *= (1 + .035 * np.clip(fib, -2.5, 2.5) + .05 * big)[..., None]
    c = mix(c, [.30, .17, .095], km * .8)
    c = mix(c, c * [.66, .60, .56], ss(.8, 2.4, spec(14, 2, 40, 1.0, 5, .5)) * .42)     # grime runs
    c = mix(c, np.clip(c * 1.16, 0, 1), ss(.018, .005, edge) * (1 - gap) * .55)             # worn arris
    c = mix(c, [.13, .083, .055], gap * .93)
    h = -.0045 * gap - .0022 * (1 - ss(0, .013, edge)) - late * .00033 + fib * .00010 + r.uniform(-.001, .001, nb)[bid] - km * .0005
    nail = np.zeros((N, N))
    for b in range(nb):
        for yn in (.5, 1.5):
            m = bid == b; w = bw[m][0]
            for sx in (-1, 1):
                q = np.hypot(xl - sx * (w / 2 - .035), wrapd(Y - yn - r.uniform(-.012, .012))); nail = np.maximum(nail, m * (1 - ss(.0036, .0052, q)))
                st = m * np.exp(-((xl - sx * (w / 2 - .035)) / .004) ** 2) * ss(-.09, -.004, wrapd(Y - yn)) * (wrapd(Y - yn) < 0); c = mix(c, c * [.62, .56, .52], st * .4)
    c = mix(c, [.17, .15, .14], nail * .9); h = h + nail * .0006
    save('planks', c, h, .74 + .10 * late + .1 * gap - .04 * np.clip(big, -1, 1) - .2 * nail, gain=1.5, metal=nail * .4)

def beam():
    # wide continuous timber (no joints), gentle hewn facets and drying checks
    bid = np.zeros((N, N), int); r = np.random.default_rng(3)
    warp = spec(20, 1, 6, 1.6, 2.2, 1); w2 = spec(21, 4, 60, 1.3, 6, .5)
    g = .16 * np.sin(np.pi * X + .5) * .35 + .05 * np.sin(2 * np.pi * X + 2) + warp * .013 + w2 * .0006
    km = np.zeros((N, N))
    for _ in range(9):
        s = r.uniform(.008, .02); q = np.hypot(wrapd(X - r.uniform(0, 2)) / s, wrapd(Y - r.uniform(0, 2)) / (s * 1.6))
        g += s * 2.4 * np.exp(-(q / 2.1) ** 2); km = np.maximum(km, 1 - ss(.7, 1.25, q))
    p = g / .012 + look(table(22), g * 1.1) * .6; f = p - np.floor(p)
    late = ss(.25, .88, f) * (1 - ss(.9, 1, f))
    streak = spec(23, 5, 90, .8, 5, .16); fib = spec(24, 14, 420, .5, 9, .2)
    ck = spec(25, 6, 60, .8, 6, .085); check = ss(2.75, 3.5, np.abs(ck) * (1 + .15 * spec(26, 3, 20)))
    big = spec(27, 1, 6, 1.3); hew = spec(28, 5, 14, .8, .8, 1.4)
    c = mix([.715, .55, .385], [.55, .405, .27], np.clip(.5 + .32 * streak, 0, 1))
    c = mix(c, c * [.70, .60, .50], late * .5)
    c *= (1 + .045 * np.clip(fib, -2.5, 2.5) + .05 * big + .025 * hew)[..., None]
    c = mix(c, [.27, .17, .105], km * .75); c = mix(c, [.20, .13, .085], check * .75)
    h = -late * .0004 + fib * .00014 + hew * .0011 - check * .003 - km * .0004 + streak * .0002
    save('beam', c, h, .78 + .08 * late + .1 * check - .03 * big, gain=1.4)

def painted_white():
    bid, xl, bw = boards(4, 1)
    fib = spec(31, 10, 300, .7, 8, .16); streak = spec(32, 4, 60, .9, 6, .2); big = spec(33, 1, 8, 1.4)
    brush = spec(34, 20, 200, .4, 6, .1)
    ch = spec(35, 6, 160, 1.0, 2.4, .55) + .45 * streak + .5 * big; chip = ss(2.55, 2.75, ch)
    rim = ss(2.3, 2.55, ch) - chip
    c = mix([.90, .885, .845], [.83, .81, .76], np.clip(.4 + .3 * streak, 0, 1))
    c *= (1 + .012 * np.clip(brush, -2, 2) + .02 * big)[..., None]
    c = mix(c, c * [.86, .84, .79], ss(.6, 2.2, spec(36, 2, 30, 1.2, 2.5, .6)) * .7)
    wd = mix([.56, .46, .36], [.42, .33, .25], np.clip(.5 + .35 * fib, 0, 1))
    c = mix(c, c * .93, rim * .8); c = mix(c, wd, chip)
    h = brush * .00010 + fib * .00006 - chip * .0009 + .0002 * streak
    save('painted_white', c, h, .56 + .28 * chip + .05 * np.clip(big, -1, 1) + .05 * rim, gain=1.5)

# ---------------------------------------------------------------- slate
def roof_slate():
    r = np.random.default_rng(8); rows, cols = 10, 8; rh = 2 / rows
    v = Y / rh; row0 = np.floor(v).astype(int) % rows; fy = v - np.floor(v)           # fy 0 = bottom edge of course
    E = np.zeros((rows, cols + 1)); 
    for k in range(rows):
        w = r.uniform(.75, 1.3, cols); E[k, 1:] = np.cumsum(w / w.sum() * 2)
    off = (np.arange(rows) % 2) * .125 + r.uniform(-.03, .03, rows)
    lowx = spec(41, 2, 20, 1.2)
    def course(row, fyy):
        xx = (X - off[row]) % 2; e = E[row]                                              # N,N,cols+1
        i = np.clip((xx[..., None] >= e).sum(-1) - 1, 0, cols - 1)
        l = np.take_along_axis(e, i[..., None], -1)[..., 0]; rr = np.take_along_axis(e, i[..., None] + 1, -1)[..., 0]
        return row * cols + i, xx - (l + rr) / 2, rr - l
    ns = rows * cols
    drop = r.uniform(-.012, .016, ns); tone = r.uniform(0, 1, ns); hue = r.integers(0, 6, ns); tilt = r.uniform(-.0035, .0035, ns)
    chipn = spec(42, 6, 90, .9); 
    sid, xl, sw = course(row0, fy)
    # each slate's lower edge hangs below its course line by drop -> decide which course is visible
    edge = lambda s: -.004 + drop[s] + .0022 * chipn
    ym = fy * rh
    up = (row0 + 1) % rows; sidu, xlu, swu = course(up, fy)
    over = ym - rh > edge(sidu) - 0  # upper course already hangs down over this pixel
    under = ym < edge(sid)          # below own edge: previous course shows
    dn = (row0 - 1) % rows; sidd, xld, swd = course(dn, fy)
    pick = lambda a, b, c: np.where(over, b, np.where(under, c, a))
    S, XL, SW = pick(sid, sidu, sidd), pick(xl, xlu, xld), pick(sw, swu, swd)
    ly = np.where(over, ym - rh, np.where(under, ym + rh, ym)) - edge(S)                 # height above own lower edge
    side = SW / 2 - np.abs(XL) + .0008 * chipn; gap = 1 - ss(.0012, .0036, side)
    corner = ss(.0, .012, side + ly * .9)
    cleft = spec(43, 4, 120, 1.25, 1, 1.8); fine = spec(44, 30, 400, .5)
    pal = np.array([[.36, .42, .50], [.42, .47, .54], [.32, .385, .465], [.39, .43, .485], [.44, .475, .51], [.375, .40, .47]])
    c = pal[hue[S]] * (0.88 + .24 * tone[S])[..., None]
    c *= (1 + .055 * np.clip(cleft, -2, 2) + .02 * np.clip(fine, -2, 2) + .04 * lowx)[..., None]
    lich = ss(1.5, 2.6, spec(45, 5, 120, .9) + .5 * lowx); c = mix(c, [.56, .58, .53], lich * .32)
    c = mix(c, c * [1.12, 1.11, 1.08], (1 - ss(0, .010, ly)) * .8)                        # light worn lip
    shadow = ss(rh - .032, rh - .004, ly); c = mix(c, c * .52, shadow * .85)
    c = mix(c, [.12, .135, .16], gap * .9)
    h = .012 * (1 - ly / rh) + XL * tilt[S] * 4 + cleft * .0006 + fine * .00012 - gap * .007 - (1 - ss(0, .006, ly)) * .002 - (1 - corner) * .002
    save('roof_slate', c, h, .70 + .1 * lich + .04 * cleft - .05 * tone[S], gain=1.25)

# ---------------------------------------------------------------- plaster
def plaster():
    r = np.random.default_rng(5); h = spec(51, 2, 14, 1.4) * .0011; mk = np.zeros((N, N))
    lay = np.zeros((N, N))
    for k in range(170):                                                              # overlapping trowel strokes
        cx, cy, a = r.uniform(0, 2), r.uniform(0, 2), r.normal(.4, .6); L, W = r.uniform(.18, .42), r.uniform(.06, .11)
        dx, dy = wrapd(X - cx), wrapd(Y - cy); bend = r.uniform(-.6, .6)
        u = dx * np.cos(a) + dy * np.sin(a); w = -dx * np.sin(a) + dy * np.cos(a) + bend * u * u
        m = (1 - ss(L * .7, L, np.abs(u))) * (1 - ss(W * .82, W, np.abs(w)))
        t = r.uniform(-1, 1); m = m * .55; lay = lay * (1 - m) + (t + .6 * w / W) * m
    grain = spec(52, 40, 480, .35); big = spec(53, 1, 6, 1.4); md = spec(54, 4, 40, 1.1)
    cr = np.abs(spec(55, 2, 26, 1.5)); mask = ss(.9, 1.7, spec(56, 1, 5, 1.2)); crack = (1 - ss(.0, .016, cr)) * mask
    c = mix([.885, .83, .715], [.93, .885, .785], np.clip(.5 + .28 * lay + .16 * big, 0, 1))
    c = mix(c, [.80, .715, .575], ss(.2, 3.0, md + .6 * big) * .34)
    c = mix(c, [.78, .74, .67], ss(1.0, 2.6, spec(57, 2, 30, 1.2, 2.2, .5)) * .28)
    c *= (1 + .012 * np.clip(grain, -2, 2))[..., None]; c = mix(c, [.55, .48, .39], crack * .6)
    h = h + lay * .0006 + grain * .00012 + md * .0002 - crack * .001
    save('plaster', c, h, .88 - .05 * np.clip(lay, -1, 1), gain=1.4)

# ---------------------------------------------------------------- stone
def voronoi(seed, nx, ny, jit=.8, warp=.0):
    """periodic voronoi with true edge distance, cells stretched to nx * ny per tile"""
    r = np.random.default_rng(seed); px = r.uniform(.5 - jit / 2, .5 + jit / 2, (ny, nx)); py = r.uniform(.5 - jit / 2, .5 + jit / 2, (ny, nx))
    sh = (np.arange(ny) % 2) * .5
    u = (X / 2 + warp * spec(seed + 1, 2, 14, 1.3)) * nx; v = (Y / 2 + warp * spec(seed + 2, 2, 14, 1.3)) * ny
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int); asp = (2 / nx, 2 / ny)
    P = []
    for dj in (-2, -1, 0, 1, 2):
        for di in (-3, -2, -1, 0, 1, 2, 3):
            cu, cv = iu + di, iv + dj; a, b = cv % ny, cu % nx
            P.append(((cu + px[a, b] + sh[a] - u) * asp[0], (cv + py[a, b] - v) * asp[1], a * nx + b))
    D = np.stack([p[0] ** 2 + p[1] ** 2 for p in P]); k = D.argmin(0)
    PXs, PYs, ID = (np.stack([p[i] for p in P]) for i in range(3))
    g = lambda A: np.take_along_axis(A, k[None], 0)[0]
    bx, by, cid = g(PXs), g(PYs), g(ID)
    ex, ey = PXs - bx, PYs - by; ln = np.sqrt(ex ** 2 + ey ** 2) + 1e-9
    ed = (.5 * (PXs + bx) * ex + .5 * (PYs + by) * ey) / ln
    ed = np.where(ln < 1e-6, 9, ed)
    es = np.sort(ed, 0)[:2]; k2 = .012                                                  # smooth-min -> rounded corners
    hh = np.clip(k2 - (es[1] - es[0]), 0, None) / k2
    return cid, es[0] - hh * hh * k2 * .5, -bx, -by

def stone_wall():
    cid, e, lx, ly = voronoi(61, 7, 11, .62, .008); r = np.random.default_rng(62); n = 77
    e = e + .0018 * spec(63, 8, 60, 1)
    st = ss(.007, .017, e); md = spec(64, 4, 60, 1.2); fine = spec(65, 25, 420, .55); big = spec(66, 1, 5, 1.3)
    pal = np.array([[.60, .555, .48], [.545, .52, .475], [.655, .60, .505], [.50, .485, .46], [.62, .56, .46], [.575, .565, .53], [.545, .485, .41]])
    c = pal[r.integers(0, 7, n)[cid]] * (r.uniform(.86, 1.13, n)[cid])[..., None]
    sh = r.uniform(0, N, (n, 2)).astype(int); vein = spec(67, 3, 50, 1.1, 1, 2.2)[(I + sh[cid, 0]) % N, (J + sh[cid, 1]) % N]
    c *= (1 + .075 * np.clip(vein, -2, 2) + .03 * np.clip(fine, -2, 2) + .10 * np.clip(ly / .1, -1, 1))[..., None]
    c = mix(c, np.clip(c * 1.13, 0, 1), (1 - ss(.016, .034, e)) * st * .6)
    lich = ss(1.7, 2.1, spec(68, 6, 140, .85) + .3 * big) * st; c = mix(c, [.70, .69, .55], lich * .5)
    mort = mix([.66, .61, .52], [.56, .52, .44], np.clip(.5 + .3 * md, 0, 1)) * (1 + .05 * np.clip(fine, -2, 2))[..., None]
    c = mix(mort * .86, c, st); c = mix(c, c * [.80, .86, .70], ss(.6, 2, big + .5 * md) * (1 - st * .6) * .6)
    c = mix(c, c * .70, np.exp(-((e - .007) / .0035) ** 2) * .6)
    dome = np.sqrt(np.clip(e / .055, 0, 1))
    h = st * (.004 + .012 * dome + r.uniform(-.004, .005, n)[cid] + lx * r.uniform(-.06, .06, n)[cid] + ly * r.uniform(-.06, .06, n)[cid]) + st * (vein * .0009 + fine * .0004) + (1 - st) * (md * .0007 + fine * .0006)
    save('stone_wall', c, h, .86 + .03 * vein - .02 * lich, gain=1.15)

def flagstone():
    r = np.random.default_rng(9); hs = np.array([.46, .56, .42, .56]); ys = np.concatenate([[0], np.cumsum(hs)])
    wob = .0045 * spec(71, 1, 14, 1.4); wob2 = .0045 * spec(72, 1, 14, 1.4)
    yy = (Y + wob) % 2; xx0 = X + wob2; row = np.clip(np.searchsorted(ys, yy, 'right') - 1, 0, 3)
    sid = np.zeros((N, N), int); lx = np.zeros((N, N)); hw = np.zeros((N, N)); n = 0
    for k in range(4):
        m = 4 if k != 1 else 3; w = r.uniform(.72, 1.35, m); e = np.concatenate([[0], np.cumsum(w / w.sum() * 2)]); xx = (xx0 + r.uniform(0, 2)) % 2
        i = np.clip(np.searchsorted(e, xx, 'right') - 1, 0, m - 1); q = row == k
        sid[q] = (n + i)[q]; lx[q] = (xx - (e[i] + e[i + 1]) / 2)[q]; hw[q] = ((e[i + 1] - e[i]) / 2)[q]; n += m
    ly = yy - (ys[row] + ys[row + 1]) / 2; hh = hs[row] / 2; rad = r.uniform(.018, .045, n)[sid]
    ax, ay = np.abs(lx) - hw + rad + .008, np.abs(ly) - hh + rad + .008
    e = rad - np.hypot(np.maximum(ax, 0), np.maximum(ay, 0)) - np.minimum(np.maximum(ax, ay), 0) + .0016 * spec(73, 8, 70, 1)
    st = ss(0, .008, e); sh = r.integers(0, N, (n, 2)); ii, jj = (I + sh[sid, 0]) % N, (J + sh[sid, 1]) % N
    md = spec(74, 3, 60, 1.25)[ii, jj]; lay = spec(75, 2, 30, 1.4, 1, 2.0)[ii, jj]; fine = spec(76, 25, 420, .5); big = spec(77, 1, 5, 1.3)
    pal = np.array([[.53, .52, .495], [.475, .475, .47], [.575, .555, .515], [.505, .515, .525], [.55, .525, .48]])
    c = pal[r.integers(0, 5, n)[sid]] * (r.uniform(.91, 1.09, n)[sid])[..., None]
    c *= (1 + .06 * np.clip(md, -2, 2) + .045 * np.clip(lay, -2, 2) + .022 * np.clip(fine, -2, 2))[..., None]
    c = mix(c, np.clip(c * [1.13, 1.12, 1.09], 0, 1), (1 - ss(.006, .028, e)) * st * .7)
    pit = ss(1.9, 2.5, spec(78, 14, 140, .5)); c = mix(c, c * .72, pit * .55)
    c = mix(c, c * [1.0, .93, .80], ss(.2, 2, big + .4 * md) * .5)                        # warm trodden dust
    crk = np.zeros((N, N))
    for s in (2, 6, 11): crk = np.maximum(crk, (sid == s) * (1 - ss(.0008, .0028, np.abs(lx * .6 + ly * .5 * (-1) ** s + .012 * md + .02))))
    joint = mix([.33, .29, .225], [.40, .36, .27], np.clip(.5 + .4 * spec(79, 10, 120, .7), 0, 1))
    c = mix(joint, c, st); c = mix(c, c * .6, crk * st * .8); c = mix(c, c * .72, np.exp(-((e - .001) / .004) ** 2) * .6)
    h = st * (.007 + .0022 * ss(0, .05, e) + lx * r.uniform(-.008, .008, n)[sid] + ly * r.uniform(-.008, .008, n)[sid]) + st * (md * .0005 + lay * .0006 + fine * .00012 - pit * .0009 - crk * .002) + (1 - st) * fine * .0005
    save('flagstone', c, h, .80 - .05 * ss(0, .08, e) + .06 * np.clip(-md, -1, 1) + .08 * (1 - st), gain=1.3)

def straw():
    r = np.random.default_rng(10); h = np.zeros((N, N)); c = np.ones((N, N, 3)) * [.44, .325, .165]; id_ = np.zeros((N, N))
    pal = np.array([[.88, .71, .41], [.83, .645, .35], [.93, .79, .52], [.77, .575, .30], [.86, .71, .44], [.71, .54, .28], [.81, .69, .40]])
    n = 10500
    for k in range(n):
        t = k / n; L = r.uniform(26, 105); W = r.uniform(1.6, 3.3); a = r.uniform(0, np.pi); cx, cy = r.uniform(0, N, 2); bend = r.normal(0, .0022)
        R = int(L / 2 + 5); jj, ii = np.meshgrid(np.arange(-R, R + 1), np.arange(-R, R + 1))
        u = jj * np.cos(a) + ii * np.sin(a); sel = np.abs(u) < L / 2 + 1; w = (-jj * np.sin(a) + ii * np.cos(a) + bend * u * u) / W
        sel &= np.abs(w) < 1; u, w = u[sel], w[sel]; yi, xi = (ii[sel] + int(cy)) % N, (jj[sel] + int(cx)) % N
        lvl = .012 * t + r.uniform(0, .004) + u * r.normal(0, .00006); prof = np.sqrt(1 - w * w)
        z = lvl + prof * W * PX * .7; m = z > h[yi, xi] - .0012; yi, xi = yi[m], xi[m]
        col = pal[r.integers(7)] * r.uniform(.86, 1.08) * (.62 + .38 * t ** .7)
        sh = (.62 + .38 * prof[m]) * (1 + .10 * np.sin(u[m] * .22 + k)) * (1 - .12 * (np.abs(w[m]) < .16))
        c[yi, xi] = col * sh[:, None]; h[yi, xi] = z[m]
    big = spec(101, 1, 6, 1.3); occ = np.clip((blur(h, 7) - h) / .004, 0, 1); c = mix(c, c * [.70, .62, .52], occ * .7) * (1 + .05 * big)[..., None]
    save('straw', np.clip(c, 0, 1), h + .002 * big, .86, gain=.8, aok=.55)

# ---------------------------------------------------------------- metal, cloth
def iron():
    ham = spec(111, 14, 40, .3); fine = spec(112, 50, 480, .3); big = spec(113, 1, 9, 1.3); md = spec(114, 5, 60, 1)
    c = mix([.165, .17, .18], [.215, .22, .23], np.clip(.5 + .12 * md + .15 * big, 0, 1)) * (1 + .03 * np.clip(fine, -2, 2) + .05 * np.clip(ham, -2, 2))[..., None]
    rust = ss(2.0, 2.7, spec(115, 5, 160, .9) + .4 * big); c = mix(c, [.33, .22, .155], rust * .55)
    save('iron', c, ham * .00028 + fine * .00005 + md * .0001, .50 + .06 * md + .03 * fine + .3 * rust, .55 * (1 - rust * .8), gain=1.2)

def brass():
    fine = spec(121, 50, 480, .3, 3, .3); big = spec(122, 1, 9, 1.3); md = spec(123, 4, 60, 1.1); tar = ss(.0, 3.2, md + .6 * big)
    c = mix([.86, .67, .36], [.79, .585, .285], np.clip(.5 + .3 * md, 0, 1)) * (1 + .02 * np.clip(fine, -2, 2))[..., None]
    c = mix(c, [.56, .43, .24], tar * .55)
    save('brass', c, fine * .00003 + spec(124, 10, 40, .5) * .00012, .33 + .05 * md + .02 * fine + .22 * tar, .95 - .2 * tar, gain=1)

def fabric_canvas():
    n = 128; u, v = X / 2 * n * 2, Y / 2 * n * 2; iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    wu = np.sin(np.pi * (u % 1)); wv = np.sin(np.pi * (v % 1)); top = (iu + iv) % 2
    r = np.random.default_rng(12); ty, tx = r.normal(0, 1, 256), r.normal(0, 1, 256)
    hh = np.where(top, wu * (.55 + .45 * wv), wv * (.55 + .45 * wu)); th = np.where(top, tx[iu % 256], ty[iv % 256])
    big = spec(131, 1, 8, 1.4); fold = spec(132, 2, 10, 1.5, .7, 1); slub = spec(133, 20, 200, .5)
    c = np.array([.885, .85, .765]) * (.80 + .20 * hh + .022 * th + .03 * big + .012 * slub)[..., None]
    c = mix(c, c * [.88, .84, .76], ss(.8, 2.3, spec(134, 2, 30, 1.2) + .3 * big) * .5)
    save('fabric_canvas', c, hh * .0008 + th * .00008 + fold * .0016, .90, gain=.9, ao=.82 + .18 * hh)

ALL = [planks, beam, painted_white, roof_slate, plaster, stone_wall, flagstone, straw, iron, brass, fabric_canvas]
if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for f in ALL:
        if not want or f.__name__ in want: f()
