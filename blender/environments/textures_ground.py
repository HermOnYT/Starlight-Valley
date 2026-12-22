"""Seamless 1024 px ground / rock / bark sets.  blender -b -P textures_ground.py -- [names...]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from textures_common import *

# leaf outlines: half width as a function of position along the blade
grass_p = lambda u, v: np.clip((1 - u) * 3, 0, 1) ** .7 * (.55 + .45 * np.clip(u * 4, 0, 1))
ovate = lambda u, v: np.sin(np.pi * np.clip(u, 0, 1) ** .75) ** .85
oakp = lambda u, v: np.sin(np.pi * u ** 1.05) ** .55 * (.58 + .42 * np.abs(np.sin(np.pi * (3.6 * (u - .18 * v)))) ** .7)
needle = lambda u, v: np.ones_like(u)


def strokes(cv, r, n, L, W, cols, z, dz, flow, spread=.7, bend=.35, root=.55):
    """Lots of curved grass strokes following a smooth direction field."""
    cols = [np.asarray(c) for c in cols]
    for _ in range(n):
        x, y = r.random(2) * N
        c = cols[r.integers(len(cols))] * r.uniform(.82, 1.18) * (1 + r.normal(0, .035, 3))
        l = r.uniform(*L)
        cv.leaf(x, y, flow[int(y), int(x)] + r.normal(0, spread), l, r.uniform(*W), grass_p,
                lambda u, v: c * (root + (1.12 - root) * np.clip(u * 1.3, 0, 1) + .1 * (np.abs(v) < .25))[..., None],
                bend=r.normal(0, bend), z=r.uniform(*z), dz=dz * r.uniform(.6, 1.4), shadow=0)


def grass_ground():
    r = np.random.default_rng(11)
    flow = noise(1, 3, 9, .6) * 1.5
    pal = [col(c) for c in ("6b7a3c", "788644", "5f703a", "868f50", "6f8046")]
    soil = mix(col("38381f"), col("4c4a2c"), step(-1, 1, noise(5, 8, 300, .6)))
    cv = Canvas(True, h=noise(2, 4, 60) * 2)
    cv.rgb = soil.astype(np.float32)
    strokes(cv, r, 9000, (40, 80), (4, 7), [c * .62 for c in pal], (0, 8), 6, flow, 1.3)
    strokes(cv, r, 14000, (55, 110), (4, 7.5), [c * .86 for c in pal], (6, 16), 12, flow, 1.)
    for _ in range(420):                                       # clover / little broad leaves
        x, y = r.random(2) * N
        c, a, z = pal[2] * r.uniform(.8, 1.1), r.random() * TAU, r.uniform(16, 24)
        R = r.uniform(12, 20)
        for k in range(3):
            cv.leaf(x, y, a + k * TAU / 3, R, R * .5, lambda u, v: np.sin(np.pi * np.clip(u, 0, 1) ** 1.5) ** .6,
                    lambda u, v: c * (.75 + .35 * u + .12 * (np.abs(u - .6) < .07))[..., None], z=z, dz=3, shadow=0)
    strokes(cv, r, 11000, (70, 140), (4, 8), pal, (13, 26), 14, flow, .9)
    strokes(cv, r, 700, (60, 120), (3, 6), [col("a8a066"), col("958c54")], (18, 28), 12, flow, 1.2)
    v = noise(9, 5, 14, .4)
    rgb = cv.rgb * (1 + .03 * v)[..., None]
    save_set("grass_ground", rgb, cv.h, .86, .28, 1., .55)


def meadow_dry():
    r = np.random.default_rng(12)
    flow = noise(21, 3, 8, .7) * 1.4
    straw = [col(c) for c in ("a2935a", "93854f", "ae9f69", "857a48")]
    green = [col(c) for c in ("73773f", "7f824a", "666c3a")]
    cv = Canvas(True, h=noise(22, 4, 60) * 3)
    cv.rgb = mix(col("3d3523"), col("55492f"), step(-1, 1, noise(25, 8, 300, .6))).astype(np.float32)
    strokes(cv, r, 9000, (50, 100), (3.5, 6), [c * .68 for c in straw + green], (0, 8), 6, flow, 1.4)
    strokes(cv, r, 12000, (70, 140), (3.5, 6.5), [c * .9 for c in straw + green], (6, 16), 12, flow, .9)
    patch = noise(26, 3, 12, .8)
    k = 0
    while k < 3800:                                            # heather tufts: beads of purple and dark green
        x, y = r.random(2) * N
        if patch[int(y), int(x)] < .75: continue
        k += 1
        a, z = r.random() * TAU, r.uniform(16, 26)
        c = [col("7d5a74"), col("8f6a86"), col("565c35"), col("4b5230")][r.integers(4)] * r.uniform(.8, 1.2)
        for q in range(5):
            cv.stone(x + np.cos(a) * q * 8, y + np.sin(a) * q * 8, r.uniform(4, 7.5), r, c * (.8 + .08 * q), z + q, 1, .2)
    strokes(cv, r, 9000, (80, 170), (3, 6), straw + green[:2], (12, 25), 14, flow, .8, .45)
    save_set("meadow_dry", cv.rgb * (1 + .06 * noise(29, 5, 14, .4))[..., None], cv.h, .9, .28, 1., .55)


def moss(cv, r, mask, n, pal, z=4, size=(5, 11)):
    k = 0
    while k < n:
        x, y = r.random(2) * N
        m = mask[int(y), int(x)]
        if r.random() > m: continue
        k += 1
        c = pal[r.integers(len(pal))] * r.uniform(.75, 1.2)
        zz = cv.h[int(y), int(x)] * .5 + z * m + r.uniform(0, 5)
        a, s = r.random() * TAU, r.uniform(*size)
        for q in range(4):
            cv.leaf(x, y, a + q * 1.6 + r.normal(0, .3), s * 1.8, s * .45, ovate, lambda u, v: c * (.68 + .5 * u)[..., None], z=zz, dz=4, shadow=0)


def forest_floor():
    r = np.random.default_rng(13)
    h = noise(31, 3, 80, 1.1) * 4
    cv = Canvas(True, h=h)
    cv.rgb = mix(col("33271a"), col("4d3b28"), step(-1.3, 1.3, noise(32, 10, 500, .5))).astype(np.float32)
    for _ in range(4500):                                      # crumbs and needles
        x, y = r.random(2) * N
        c = [col("5e4830"), col("3c2c1c"), col("755a3a"), col("4a3a26")][r.integers(4)] * r.uniform(.8, 1.2)
        cv.leaf(x, y, r.random() * TAU, r.uniform(25, 70), r.uniform(1.8, 3.5), needle, c, bend=r.normal(0, .1), z=r.uniform(2, 14), dz=2, shadow=0)
    pal = [col(c) for c in ("7d5d3c", "8a6a45", "664a31", "9a7f57", "70563e", "573f2a", "857650", "6b5536")]
    for i in range(1500):
        x, y = r.random(2) * N
        lay = i / 1500
        c = pal[r.integers(len(pal))] * r.uniform(.78, 1.1) * (.62 + .42 * lay)
        L = r.uniform(85, 165) * (.8 + .2 * lay)
        ok = r.random() < .5
        spot = r.random() * 9
        cv.leaf(x, y, r.random() * TAU, L, L * (.32 if ok else .27), oakp if ok else ovate,
                lambda u, v: c * (1.04 - .16 * np.abs(v) + .1 * np.sin(u * 9 + spot) * np.cos(v * 5 + spot))[..., None],
                bend=r.normal(0, .14), z=6 + 26 * lay + r.uniform(-3, 3), dz=r.uniform(2, 11), vein=(7, .16), shadow=0)
    m = step(.1, 2.3, noise(34, 3, 60, .7)) ** 1.5
    moss(cv, r, m, 8000, [col(c) for c in ("535c2e", "616a36", "454e28", "6f7540")], 30)
    for _ in range(46):                                        # twigs
        x, y, a = *(r.random(2) * N), r.random() * TAU
        n, w = r.integers(4, 9), r.uniform(9, 17)
        pts = [(x, y)]
        for q in range(n):
            a += r.normal(0, .22)
            pts.append((pts[-1][0] + np.cos(a) * 46, pts[-1][1] + np.sin(a) * 46))
            if r.random() < .3:
                b = a + r.choice([-.8, .8])
                e = pts[-1]
                cv.stem([e, (e[0] + np.cos(b) * 45, e[1] + np.sin(b) * 45), (e[0] + np.cos(b + .2) * 80, e[1] + np.sin(b + .2) * 80)], w * .5, 3, col("5c4934"), z=33)
        cv.stem(pts, w, w * .4, [col("6a5640"), col("564431"), col("7d6d58")][r.integers(3)] * r.uniform(.8, 1.1), z=36)
    save_set("forest_floor", cv.rgb, cv.h + noise(35, 100, 900, .2) * .6, .88, .3, 1.1, .6)


def pebbles(cv, r, n, rad, pal, z=(0, 0), power=3, **k):
    for _ in range(n):
        x, y = r.random(2) * N
        R = rad[0] + (rad[1] - rad[0]) * r.random() ** power
        c = pal[r.integers(len(pal))] * r.uniform(.82, 1.15)
        cv.stone(x, y, R, r, c, cv.h[int(y), int(x)] - R * .45 + r.uniform(*z), .8, r.uniform(.2, .8), r.uniform(.6, .95), **k)


def dirt(seed, dark, light):
    big, med, fine = noise(seed, 3, 14, .8), noise(seed + 1, 10, 90, .8), noise(seed + 2, 120, 900, .1)
    h = big * 5 + med * 2.6 + fine * .9
    # trampled clods: soft cell relief that only shows in places
    e, *_ = voronoi(seed + 3, 34, 34, .9, noise(seed + 4, 6, 60) * .006, noise(seed + 5, 6, 60) * .006)
    h += np.minimum(e * 5, 1) * 3.2 * step(-.6, 1.2, noise(seed + 6, 3, 10))
    t = np.clip(.5 + .11 * big + .17 * med + .07 * fine, 0, 1)
    return h, mix(col(dark), col(light), t)


def dirt_path():
    r = np.random.default_rng(14)
    h, rgb = dirt(40, "6b5238", "a68a64")
    y, x = np.mgrid[0:N, 0:N]
    for _ in range(9):                                         # faint hoof scuffs (horseshoe arcs)
        cx, cy, a, R = *(r.random(2) * N), r.random() * TAU, r.uniform(105, 125)
        dx, dy = (x - cx + N / 2) % N - N / 2, (y - cy + N / 2) % N - N / 2
        u, v = dx * np.cos(a) + dy * np.sin(a), (-dx * np.sin(a) + dy * np.cos(a)) * 1.12
        d = np.hypot(u, v) / R + .06 * noise(41, 8, 40)
        shoe = np.exp(-((d - .8) / .13) ** 2) * step(-.75, -.3, u / R)
        rim = np.exp(-((d - 1.08) / .09) ** 2) * step(-.7, 0, u / R)
        dish = np.exp(-(d / .8) ** 4)
        amt = r.uniform(.5, 1)
        h += amt * (-9 * shoe + 4 * rim - 2.5 * dish)
        rgb = rgb * (1 - amt * (.2 * shoe + .04 * dish - .07 * rim))[..., None]
    cv = Canvas(True, h=h); cv.rgb = rgb.astype(np.float32)
    pal = [col(c) for c in ("a3927a", "8b7a63", "b5a68e", "77695a", "9c8464")]
    pebbles(cv, r, 5200, (4, 11), pal, (-2, 2))
    pebbles(cv, r, 520, (10, 42), pal, (-4, 2), 3)
    for _ in range(420):                                       # straw and root bits
        q = r.random(2) * N
        cv.leaf(*q, r.random() * TAU, r.uniform(30, 90), r.uniform(1.6, 3), needle, col("bba272") * r.uniform(.6, 1.05), bend=r.normal(0, .15), z=cv.h[int(q[1]), int(q[0])] + 3, dz=3, shadow=0)
    save_set("dirt_path", cv.rgb, cv.h + noise(48, 200, 1000, 0) * .5, .93, .3, 1., .5)


def gravel():
    r = np.random.default_rng(15)
    h, rgb = dirt(50, "4e4538", "75685a")
    cv = Canvas(True, h=h * .5); cv.rgb = rgb.astype(np.float32)
    pal = [col(c) for c in ("a39c90", "8a8379", "b8b0a2", "77716a", "9d8c76", "b09c82", "6c6966", "c2bbb0")]
    for i in range(9000):
        lay = i / 9000
        R = r.uniform(12, 24) + 26 * r.random() ** 5
        cv.stone(*(r.random(2) * N), R, r, pal[r.integers(len(pal))] * r.uniform(.8, 1.1) * (.72 + .3 * lay), lay * 26 - 6, .75, r.uniform(.1, .8), r.uniform(.6, .95))
    g = noise(55, 60, 700, .4)
    save_set("gravel", cv.rgb * (1 + .05 * g)[..., None], cv.h + g * .7, .88, .3, 1.2, .6)


def cobble():
    r = np.random.default_rng(16)
    wx, wy = noise(60, 4, 40, 1.) * .0055, noise(61, 4, 40, 1.) * .0055
    e, f1, cid, ox, oy = voronoi(62, 7, 7, .62, wx, wy)
    n = cid.max() + 1
    gap = .085 + .02 * noise(63, 6, 60)
    m = step(0, .035, e - gap)
    dome = np.clip((e - gap) / .3, 0, 1)
    dome = (1 - (1 - dome) ** 3.2)
    tx, ty, off = r.normal(0, 9, n)[cid], r.normal(0, 9, n)[cid], r.uniform(-5, 7, n)[cid]
    grain, chips = noise(64, 60, 900, .4), noise(65, 8, 120, 1.1)
    stone_h = 34 * dome + tx * ox + ty * oy + off + 2.6 * chips + .9 * grain
    pal = np.array([col(c) for c in ("a49b8c", "8f8a80", "b0a590", "7f7d78", "9b8d78", "a59f97")])
    rgb = pal[r.integers(len(pal), size=n)][cid] * (r.uniform(.88, 1.1, n)[cid] * (1 + .055 * chips + .05 * grain))[..., None]
    rgb *= (.8 + .2 * step(0, .16, e - gap))[..., None]
    pits = step(1.7, 2.3, noise(66, 50, 200, .3))
    rgb *= (1 - .2 * pits)[..., None]; stone_h -= 2.5 * pits
    dh, drgb = dirt(67, "4f4232", "78674c")
    cv = Canvas(True, h=np.where(m > .5, stone_h, dh * .6 + 1)); cv.rgb = mix(drgb, rgb, m).astype(np.float32)
    joints = np.argwhere(m < .3)
    P = [col(c) for c in ("8d8068", "776a56", "a09279")]
    for y, x in joints[r.integers(len(joints), size=2600)]:
        cv.stone(x, y, r.uniform(4, 12), r, P[r.integers(3)], cv.h[y, x] - 2, .7, .4)
    mk = noise(68, 3, 12)
    G = [col(c) for c in ("66733a", "77844a", "545f30")]
    for y, x in joints[r.integers(len(joints), size=5200)]:    # moss and tiny grass in the joints
        if mk[y, x] < .1: continue
        cv.leaf(x, y, r.random() * TAU, r.uniform(16, 34), r.uniform(3, 6), grass_p, G[r.integers(3)] * r.uniform(.8, 1.15), bend=r.normal(0, .3), z=cv.h[y, x] + r.uniform(3, 10), dz=6, shadow=0)
    save_set("cobble", cv.rgb, cv.h, np.where(m > .5, .74, .93), .24, 1., .5)


def sand():
    y = np.mgrid[0:N, 0:N][0] / N
    w = noise(70, 2, 6, 1.2) * .022 + noise(71, 7, 26, 1) * .005
    amp = .55 + .45 * step(-1.2, 1, noise(72, 2, 8))
    ph = ((y + w) * 15) % 1
    rip = np.where(ph < .68, step(0, .68, ph), 1 - step(.68, 1, ph))
    g, f = noise(73, 250, 1000, 0), noise(74, 20, 160, .7)
    h = rip * amp * 24 + f * 1.6 + g * .9 + noise(75, 2, 8) * 5
    t = np.clip(.4 + .22 * rip * amp + .05 * f + .07 * noise(76, 2, 9), 0, 1)
    rgb = mix(col("b99c70"), col("e0c99f"), t) * (1 + .045 * g)[..., None]
    r = np.random.default_rng(17)
    cv = Canvas(True, h=h); cv.rgb = rgb.astype(np.float32)
    pebbles(cv, r, 2600, (2.5, 5), [col(c) for c in ("8f7858", "f0e2c4", "7a6a58", "c9a988")], (0, 1))
    pebbles(cv, r, 60, (7, 17), [col(c) for c in ("e9dcc4", "a59683", "c7a78c")], (0, 1))
    save_set("sand", cv.rgb, cv.h, .92, .3, .8, .3)


def arena_sand():
    y, x = np.mgrid[0:N, 0:N] / N
    w = noise(80, 2, 5, 1.3) * .008 + noise(81, 20, 120, .6) * .0009
    ph = ((x + w) * 22) % 1
    pass_ = ((x + w) * 2) % 1                                  # overlapping harrow passes
    groove = np.cos(ph * TAU)
    amp = .6 + .4 * step(-1, 1, noise(82, 3, 14, .8, sy=3))
    clod, g = noise(83, 40, 300, .4), noise(84, 250, 1000, 0)
    ridge = np.exp(-((np.minimum(pass_, 1 - pass_)) / .03) ** 2)
    h = groove * 7.5 * amp + ridge * 9 + clod * 2.4 + g * 1.1 + noise(85, 3, 12) * 3
    t = np.clip(.45 + .12 * groove * amp + .06 * clod + .05 * noise(86, 2, 9), 0, 1)
    rgb = mix(col("a4875f"), col("d3b98d"), t) * (1 + .05 * g)[..., None]
    r = np.random.default_rng(18)
    cv = Canvas(True, h=h); cv.rgb = rgb.astype(np.float32)
    pebbles(cv, r, 7000, (4, 13), [col(c) for c in ("c4a87e", "b0946a", "cfb48a", "98805c")], (-2, 1), 2)
    save_set("arena_sand", cv.rgb, cv.h, .94, .3, .9, .4)


def facets(seed, gx, gy, tilt, wx=0, wy=0):
    """Chiselled planes: every cell is a randomly tilted, offset plane."""
    e, f1, cid, ox, oy = voronoi(seed, gx, gy, .95, wx, wy)
    r = np.random.default_rng(seed + 1)
    n = cid.max() + 1
    return e, r.uniform(-1, 1, n)[cid] + r.normal(0, tilt, n)[cid] * ox + r.normal(0, tilt, n)[cid] * oy, r.random(n)[cid]


def painted_light(h, k):
    """Soft sky-from-above tint baked in the albedo: upper lips catch light, undersides fall off."""
    gy = blur((np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2, 2.5)
    return 1 + k * np.tanh(gy * 1.3)


def rock_cliff():
    y = np.mgrid[0:N, 0:N][0] / N
    wy = noise(100, 2, 6, 1.2) * .017 + noise(101, 6, 40, 1.) * .004
    wx = noise(102, 3, 30, 1.) * .007
    r = np.random.default_rng(103)
    h, tone = 0, 0
    # two generations of beds; each bed is a ledge that leans out towards its top lip
    for nb, a, sd in ((5, 34, 0), (13, 13, 1)):
        w = wy * (1 if nb == 5 else 1.25)
        beds = np.cumsum(r.uniform(.5, 1.6, nb)); beds /= beds[-1]
        yy = (y + w) % 1
        b = np.searchsorted(beds, yy).clip(0, nb - 1)
        lo = np.concatenate([[0], beds])[b]
        t = (yy - lo) / (beds[b] - lo)
        h = h + a * (step(0, .09, t) * (1 - .8 * t)) + r.uniform(-.4, .4, nb)[b] * a
        tone = tone + r.uniform(-.35, .35, nb)[b]
    # vertical joints split the beds in blocks, then chisel marks at smaller scales
    for k, (gx, gy, a, tl) in enumerate(((4, 6, 26, 1.5), (9, 12, 13, 1.7), (22, 26, 6, 1.8), (50, 60, 2.4, 1.8))):
        e, pl, cr = facets(110 + k * 3, gx, gy, tl, wx * 1.5, wy)
        crack = (1 - step(0, .035 + .02 * k, e)) * step(-.3, .8, noise(130 + k, 3, 20))
        h = h + a * pl - crack * a * .35
        tone = tone + (cr - .5) * (.45, .4, .3, .2)[k] - crack * (.5, .3, .15, 0)[k]
    lam = sample(noise(120, 4, 220, .5, sx=7), 0, wy * N)     # fine sedimentary lamination
    f, g = noise(121, 20, 300, .8), noise(122, 200, 1000, .1)
    h += lam * 1.7 + f * 1.6 + g * .6
    rgb = mix(col("766e64"), col("aea494"), np.clip(.5 + .28 * tone + .06 * f + .07 * lam, 0, 1))
    rgb = mix(rgb, rgb * np.array([1.08, .98, .85]), step(-.4, 2., noise(123, 3, 60, .7)) * .7)
    rgb = mix(rgb, rgb * np.array([.92, .98, 1.02]), step(-.2, 2., noise(124, 3, 60, .7)) * .7)
    lich = step(1.2, 1.8, noise(125, 8, 90, .9) + .3 * g)
    rgb = mix(rgb, col("a7a583"), lich * .35)
    rgb = rgb * painted_light(h, .2)[..., None] * (1 + .03 * g)[..., None]
    save_set("rock_cliff", rgb, h, .87, .2, 1.1, .5)


def rock_mossy():
    r = np.random.default_rng(19)
    wx, wy = noise(130, 3, 40, 1.) * .012, noise(131, 3, 40, 1.) * .012
    h, tone = noise(132, 2, 10, 1.2) * 9, 0
    for k, (n, a) in enumerate(((4, 24), (10, 12), (24, 5), (55, 2.2))):
        e, pl, cr = facets(140 + 3 * k, n, n, 1.6, wx, wy)
        crack = (1 - step(0, .05, e)) * step(0, 1, noise(145 + k, 3, 20))
        h = h + a * pl - crack * a * .3
        tone = tone + (cr - .5) * (.4, .35, .3, .2)[k] - crack * (.35, .2, .1, 0)[k]
    f, g = noise(133, 12, 300, .9), noise(134, 200, 1000, .1)
    h += f * 2.6 + g * .8
    pits = step(1.5, 2.2, noise(135, 40, 160, .4)); h -= pits * 4
    rgb = mix(col("6d6a63"), col("a8a398"), np.clip(.5 + .3 * tone + .1 * f, 0, 1)) * (1 - .2 * pits)[..., None]
    rgb = mix(rgb, rgb * np.array([1.08, .98, .87]), step(-.4, 2, noise(136, 3, 60, .7)) * .8)
    lich = step(1.05, 1.5, noise(137, 9, 120, .8)); rgb = mix(rgb, col("b3b196"), lich * .4)
    rgb = rgb * painted_light(h, .16)[..., None]
    cv = Canvas(True, h=h); cv.rgb = rgb.astype(np.float32)
    m = step(.5, 2.6, noise(138, 3, 70, .8) + .2 * f - .5 * np.tanh((h - blur(h, 20)) / 12))
    cv.rgb = mix(cv.rgb.astype(float), col("55593a"), np.clip(m * 1.2, 0, .6)).astype(np.float32)
    moss(cv, r, m ** 1.3, 11000, [col(c) for c in ("616a3a", "6d7542", "535c34", "7b8250")], 9, (4, 8))
    save_set("rock_mossy", cv.rgb * (1 + .03 * g)[..., None], cv.h, np.clip(.85 + .08 * m, 0, 1), .2, 1., .5)


def bark_oak():
    wx = noise(150, 2, 16, 1.1, sy=1.5) * .012 + noise(151, 14, 70, .9) * .003
    wy = noise(152, 3, 20, 1.) * .02
    e, f1, cid, ox, oy = voronoi(153, 19, 4, .95, wx, wy)
    e2, _, cid2, *_ = voronoi(154, 34, 11, .95, wx * 1.5, wy)
    r = np.random.default_rng(155)
    ridge = 1 - (1 - np.clip(e / .33, 0, 1)) ** 2.2
    sub = np.clip(e2 / .16, 0, 1)
    fib = noise(156, 14, 500, .5, sy=9)
    f, g = noise(157, 20, 300, .8), noise(158, 200, 1000, .1)
    h = ridge * 40 + (1 - (1 - sub) ** 2) * 8 * ridge + fib * 2.6 + f * 1.6 + g * .7 + r.uniform(-5, 5, cid.max() + 1)[cid] * ridge
    t = np.clip(.08 + .6 * ridge + .14 * sub * ridge + .08 * fib + .05 * f + (r.random(cid2.max() + 1)[cid2] - .5) * .16, 0, 1)
    rgb = mix(col("3c3127"), col("958672"), t)
    rgb = mix(rgb, rgb * np.array([1.05, .97, .87]), step(-.5, 1.5, noise(159, 3, 40)) * .5)
    ms = step(.7, 1.9, noise(160, 2, 30, .9) + .3 * f) * (.4 + .6 * ridge)
    rgb = mix(rgb, col("767857"), ms * .4)
    save_set("bark_oak", rgb * (1 + .04 * g)[..., None], h, .92, .22, 1., .45)


def bark_pine():
    wx, wy = noise(170, 3, 60, .8) * .009, noise(171, 3, 60, .8) * .016
    r = np.random.default_rng(172)
    f, g = noise(176, 16, 250, .8), noise(177, 200, 1000, .1)
    fib = noise(175, 10, 400, .6, sy=4)
    h, tone, gap = 0, 0, 0
    # long plates split by winding furrows, covered by two finer generations of overlapping flakes
    for k, (gx, gy, a, w) in enumerate(((9, 2, 30, .3), (16, 7, 13, .2), (30, 17, 6, .16))):
        e, pl, cr = facets(173 + 4 * k, gx, gy, .8, wx * (1 + .3 * k), wy)
        w = w * (.65 + .35 * np.clip(noise(190 + k, 3, 20), -1, 1.5))
        up = np.clip(e / w, 0, 1) ** .6
        h = h + a * up + a * .45 * pl * up
        gap = gap + (1 - up) * (1., .5, .28)[k]
        tone = tone + (cr - .5) * (.3, .5, .5)[k]
    h += fib * 1.8 + f * 1.6 + g * .6
    t = np.clip(.62 + .4 * tone - .6 * gap + .07 * fib + .06 * f, 0, 1)
    rgb = mix(col("3b2a21"), mix(col("84694e"), col("ad957a"), t), step(-.05, .5, t))
    rgb = mix(rgb, rgb * np.array([.93, 1., 1.08]), step(-.6, 1.4, noise(178, 3, 40, .8)) * .8)
    rgb = rgb * painted_light(h, .13)[..., None]
    save_set("bark_pine", rgb * (1 + .04 * g)[..., None], h, .9, .22, 1., .45)


def bark_birch():
    r = np.random.default_rng(180)
    f, g = noise(181, 8, 120, .9, sx=3), noise(182, 200, 1000, .1)
    band = noise(183, 2, 40, .8, sx=5)
    rgb = mix(col("cbc3b4"), col("ece6da"), np.clip(.6 + .16 * f + .14 * band, 0, 1))
    rgb = mix(rgb, col("d9b99a"), step(.6, 2, noise(184, 3, 24, .9, sx=3)) * .55)
    h = band * 2.4 + f * 1.4 + g * .3
    wy = noise(185, 3, 30, 1.) * 6
    cv = Canvas(True, h=h + 20); cv.rgb = rgb.astype(np.float32)
    lens = lambda u, v: np.sin(np.pi * np.clip(u, 0, 1)) ** .6
    for _ in range(620):                                       # lenticels
        L = 14 + 130 * r.random() ** 3
        x, y = r.random(2) * N
        cv.leaf(x, y, r.normal(0, .05), L, r.uniform(2.2, 5.5), lens, col("6e5f52") * r.uniform(.75, 1.35), bend=r.normal(0, .03), z=40, dz=.01, shadow=0)
    lentic = cv.h > 39
    h = np.where(lentic, h - 1.5, h)
    rgb = cv.rgb.astype(float)
    curl = np.full((N, N), -9.)
    y, x = np.mgrid[0:N, 0:N]
    for _ in range(9):                                        # dark diamond scars and rough patches
        cx, cy, a, b = *(r.random(2) * N), r.uniform(60, 200), r.uniform(25, 60)
        dx, dy = ((x - cx + N / 2) % N - N / 2) / a, ((y - cy + N / 2) % N - N / 2) / b
        curl = np.maximum(curl, 1 - (np.abs(dx) ** 1.2 + np.abs(dy) ** 1.1))
    d = step(.0, .3, curl + .13 * noise(186, 8, 200, .8) * (curl > -.5))
    crk = noise(187, 12, 200, .6)
    rgb = mix(rgb, mix(col("2b2622"), col("5f564c"), step(-.6, 1.4, crk)), d)
    h = h + d * (crk * 5 - 2)
    # peeling paper edges
    e = noise(188, 2, 60, 1., sx=5); p = np.abs(e - .7)
    lip = np.exp(-(p / .035) ** 2) * (1 - d) * step(.2, 1.1, noise(189, 3, 14))
    rgb = mix(rgb, col("a98a6e"), lip * .6); h += step(.68, .74, e) * 5
    save_set("bark_birch", rgb * (1 + .02 * g)[..., None], h, .72, .3, .8, .4)


ALL = [grass_ground, meadow_dry, forest_floor, dirt_path, rock_cliff, sand, cobble, gravel, bark_oak, bark_pine, bark_birch, rock_mossy, arena_sand]
if __name__ == "__main__":
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for f in ALL:
        if not want or f.__name__ in want:
            f()
