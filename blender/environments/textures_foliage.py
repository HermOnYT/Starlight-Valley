"""Hand-built RGBA foliage cards (1024 px + normals).  blender -b -P textures_foliage.py -- [names...]
Cards grow from the bottom centre upwards unless noted (willow hangs from the top edge)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from textures_common import *

UP = -np.pi / 2
ovate = lambda u, v: np.sin(np.pi * np.clip(u, 0, 1) ** .72) ** .9
lance = lambda u, v: np.sin(np.pi * np.clip(u, 0, 1) ** .6) ** 1.1
oval = lambda u, v: np.sin(np.pi * np.clip(u, 0, 1) ** .9) ** .6
serr = lambda u, v: np.sin(np.pi * np.clip(u, 0, 1) ** .62) ** .95 * (.9 + .1 * np.abs(((u * 11 - v * 1.2) % 1) * 2 - 1))
oakp = lambda u, v: np.sin(np.pi * np.clip(u, 0, 1) ** 1.12) ** .5 * (.6 + .4 * np.abs(np.sin(np.pi * (3.7 * (u - .16 * v)))) ** .65)
blade = lambda u, v: np.clip((1 - u) * 2.2, 0, 1) ** .8 * (.6 + .4 * np.clip(u * 5, 0, 1))
needle = lambda u, v: np.clip((1 - u) * 5, 0, 1) ** .6


def tint(c, r, dv=.12, dc=.04):
    return np.asarray(c) * r.uniform(1 - dv, 1 + dv) * (1 + r.normal(0, dc, 3))


def shade(c, tip=.14, edge=.1):
    return lambda u, v: c * (1 - tip * .6 + tip * u - edge * np.clip(np.abs(v), 0, 1) + .05 * np.sign(v))[..., None]


def curve(p, ang, L, n, bend, r, wob=.05):
    pts = [np.array(p, float)]
    for i in range(n):
        ang += bend / n + r.normal(0, wob)
        pts.append(pts[-1] + np.array([np.cos(ang), np.sin(ang)]) * L / n)
    return pts


def spray(cv, r, prof, L, wr, pal, vein, twig, shoots, reach=1780, per=15, fork=.62, lobes=5):
    """A leafy bough: shoots fan out from the bottom centre; back layers are darker and drawn first."""
    root = np.array([N / 2, N - 6.])
    ph = r.random() * 6
    for lay, dark in ((0, .6), (1, .8), (2, 1.)):
        jobs = []
        for a in np.linspace(-1, 1, shoots[lay]):
            a = a * 1.02 + r.normal(0, .1)
            ln = reach * (.94 - .30 * abs(a) ** 1.5) * (1 + .1 * np.sin(lobes * a + ph + lay)) * r.uniform(.72, 1) * (1, .95, .8)[lay]
            pts = curve(root, UP + a * .62, ln, 9, a * .75, r)
            cv.stem(pts, 17 - 3 * lay, 5, np.asarray(twig) * dark)
            for i in range(3, 10):
                t = i / 9
                d = pts[i] - pts[i - 1]; ang = np.arctan2(d[1], d[0])
                for sd in (-1, 1):
                    if r.random() < fork:
                        side = curve(pts[i], ang + sd * r.uniform(.5, .95), ln * r.uniform(.13, .25) * (1.25 - .5 * t), 4, -sd * .3, r)
                        cv.stem(side, 7, 3, np.asarray(twig) * dark)
                        jobs += [(q, np.arctan2(*(q - side[0])[::-1])) for q in side[1:]] * 2
                jobs.append((pts[i], ang))
        jobs = [jobs[i] for i in r.permutation(len(jobs))]
        for p, ang in jobs:
            for _ in range(max(1, int(round(per / 10)))):
                k = r.uniform(.75, 1.15)
                a = ang + r.normal(0, .75)
                e = (p + L * k * np.array([np.cos(a), np.sin(a)])) / N * 2 - 1
                if abs(e[0]) > .97 or abs(e[1]) > .98: continue
                # leaves towards the tips are younger: lighter and yellower
                rise = 1 - p[1] / N
                c = tint(pal[r.integers(len(pal))], r) * dark * (.84 + .24 * rise)
                cv.leaf(*p, a, L * k, L * k * wr * r.uniform(.7, 1.1), prof, shade(c), bend=r.normal(0, .12),
                        cup=r.uniform(.35, .7) * r.choice([-1, 1], p=[.25, .75]), tilt=r.normal(0, .35, 2), vein=vein, shadow=.3)


C = lambda *h: [col(x) for x in h]


def oak_leaves():
    cv, r = Canvas(False, col("4b5a2a")), np.random.default_rng(1)
    spray(cv, r, oakp, 205, .3, C("5d6f34", "687a3a", "536530", "74833f", "7d8743"), (6, .13), col("5a4a36"), (6, 5, 5), per=14, fork=.5)
    save_card(cv, "oak_leaves")


def birch_leaves():
    cv, r = Canvas(False, col("66763a")), np.random.default_rng(2)
    spray(cv, r, serr, 150, .36, C("7b8d42", "879849", "6d8039", "95a24f", "a3a653"), (6, .12), col("5b4638"), (6, 6, 6), per=12, fork=.62)
    save_card(cv, "birch_leaves")


def bush_leaves():
    cv, r = Canvas(False, col("41512a")), np.random.default_rng(3)
    spray(cv, r, oval, 150, .34, C("526637", "5e733c", "4a5d33", "6b7f43", "768649"), (5, .15), col("54432f"), (7, 7, 6), per=16, fork=.66)
    save_card(cv, "bush_leaves")


def blossom():
    cv, r = Canvas(False, col("d9b3b5")), np.random.default_rng(4)
    spray(cv, r, serr, 150, .36, C("73833f", "81914a", "677a3a"), (6, .12), col("5a4537"), (7, 6, 0), per=9, fork=.8)
    # flower trusses placed over the bough, each five cupped petals with a golden eye
    ys, xs = np.nonzero(blur(cv.a.astype(float), 40)[::16, ::16] > .3)
    pts = np.stack([xs, ys], 1) * 16.
    pts = pts[r.permutation(len(pts))]
    pts = pts[np.hypot(pts[:, 0] - N / 2, pts[:, 1] - N * .48) < N * .45]
    for i, p in enumerate(pts[:520]):
        lay = i / 520
        R, a0 = r.uniform(56, 86), r.random() * TAU
        sq = r.uniform(.6, 1)
        c = [col("ebc9cc"), col("f0dcd8"), col("e2b0b9"), col("d99cab")][r.integers(4)] * (.66 + .32 * lay) * r.uniform(.93, 1.03)
        for k in range(5):
            a = a0 + k * TAU / 5 + r.normal(0, .07)
            RR = R * (sq + (1 - sq) * abs(np.cos(a)))
            cv.leaf(*p, a, RR, RR * .47, lambda u, v: np.clip(np.sin(np.pi * np.clip(u, 0, 1) ** 1.7), 0, 1) ** .55 * (1 - .12 * (u > .9) * (v < .12)),
                    lambda u, v: mix(col("d98fa0") * .95, c, step(0, .5, u + .05 * np.cos(v * 9)))
                    * (1.03 - .1 * np.abs(v))[..., None], cup=.6, tilt=r.normal(0, .2, 2), shadow=.16)
        for k in range(9):
            a = r.random() * TAU; q = p + np.array([np.cos(a), np.sin(a)]) * R * r.uniform(.1, .34)
            cv.leaf(*q, a, 11, 5, oval, col("d9a94a") * r.uniform(.8, 1.1), shadow=0)
    save_card(cv, "blossom")


def pine_branch():
    cv, r = Canvas(False, col("34452c")), np.random.default_rng(5)
    pal = C("41552f", "4d6237", "384b2c", "5a6f3f", "657845")
    root = np.array([N / 2, N - 6.])

    def brush(pts, L, dark, dens=17):
        pts = np.asarray(pts)
        for i in range(len(pts) - 1):
            d = pts[i + 1] - pts[i]; ang = np.arctan2(d[1], d[0])
            for k in range(int(np.hypot(*d) / dens * 2)):
                p = pts[i] + d * r.random()
                sd = r.choice([-1, 1])
                c = tint(pal[r.integers(5)], r, .16) * dark
                cv.leaf(*p, ang + sd * r.uniform(.25, 1.05), L * r.uniform(.7, 1.1), r.uniform(5, 7.5), needle,
                        lambda u, v: c * (.72 + .45 * u + .16 * (np.abs(v) < .3))[..., None], bend=-sd * r.uniform(0, .2), shadow=.22, cup=.6)

    for dark, sc in ((.6, 1.), (.8, .95), (1.03, .84)):
        main = curve(root, UP + r.normal(0, .08), 1760 * sc, 10, r.normal(0, .15), r, .03)
        cv.stem(main, 28, 10, col("6b513a") * dark)
        for i in range(1, 11):
            t = i / 10
            d = main[i] - main[i - 1]; ang = np.arctan2(d[1], d[0])
            for sd in (-1, 1):
                ln = 1060 * sc * np.sin(np.pi * min(1, .13 + t * .82)) ** .8 * r.uniform(.72, 1.05) + 90
                tw = curve(main[i] - d * r.random(), ang + sd * r.uniform(.75, 1.05), ln, 7, -sd * .45, r)
                cv.stem(tw, 13, 5, col("6b513a") * dark)
                for j in range(2, 7):
                    if ln > 350 and r.random() < .75:
                        e = tw[j] - tw[j - 1]; q = curve(tw[j], np.arctan2(e[1], e[0]) + r.choice([-1, 1]) * r.uniform(.5, .8), ln * .3 * (1.2 - j / 9), 3, 0, r)
                        brush(q, 84, dark)
                brush(tw, 92, dark)
        brush(main[3:], 95, dark)
    save_card(cv, "pine_branch")


def willow_strands():
    cv, r = Canvas(False, col("6c7b3e")), np.random.default_rng(6)
    pal = C("74843f", "82914a", "68793b", "909d56", "9ba55f")
    n = 24
    order = r.permutation(n)
    for q, i in enumerate(order):
        dark = .62 + .42 * q / n
        x = N * (.07 + .86 * (i + r.uniform(.1, .9)) / n)
        ln = N * r.uniform(.62, .97) * (1 - .25 * abs(x / N - .5))
        pts = curve((x, -10), -UP + r.normal(0, .06), ln, 14, r.normal(0, .12), r, .04)
        cv.stem(pts, 9, 3, col("77703f") * dark)
        for j in range(14):
            d = pts[j + 1] - pts[j]; ang = np.arctan2(d[1], d[0])
            for k in range(5):
                sd = 1 if k % 2 else -1
                L = r.uniform(110, 175) * (1 - .35 * j / 14)
                c = tint(pal[r.integers(5)], r) * dark * (.88 + .2 * j / 14)
                cv.leaf(*(pts[j] + d * k / 5), ang + sd * r.uniform(.25, .7), L, L * .115, lance, shade(c), bend=-sd * r.uniform(0, .25), vein=(1, .12), shadow=.25, tilt=r.normal(0, .3, 2))
    save_card(cv, "willow_strands")


def fern():
    cv, r = Canvas(False, col("4e6530")), np.random.default_rng(7)
    main = curve((N / 2, N), UP, N * .97, 27, .0, r, .018)
    cv.stem(main, 22, 6, col("7a7445"))
    for i in range(3, 28):
        t = i / 27
        d = main[i] - main[i - 1]; ang = np.arctan2(d[1], d[0])
        ln = 1010 * min(1, (t / .3) ** .6) * (1 - t) ** 1.05 * r.uniform(.94, 1.04) + 22
        for sd in (-1, 1):
            c0 = tint(col("5f7836"), r, .08) * (.84 + .3 * t)
            m = max(3, int(ln / 40))
            pn = curve(main[i], ang + sd * (1.36 - .3 * t), ln, m, -sd * .28, r, .015)
            for j in range(m):                                  # pinnules
                e = pn[j + 1] - pn[j]; b = np.arctan2(e[1], e[0]); f = j / m
                for s2 in (-1, 1):
                    L = (76 * (1 - f) ** .7 + 14) * (.5 + .5 * (1 - t))
                    c = c0 * r.uniform(.9, 1.1) * (.9 + .2 * f)
                    cv.leaf(*(pn[j] + e * .5), b + s2 * r.uniform(.95, 1.15), L, L * .3, oval, shade(c), vein=(1, .1), shadow=.22, tilt=r.normal(0, .15, 2))
            cv.stem(pn, 7, 2, col("7f8a4b"))
    save_card(cv, "fern")


def fescue(cv, r, n, pal, H, W, spreadx=.42, lean=.35, x0=0, x1=N):
    for i in range(n):
        lay = i / n
        t = r.uniform(-1, 1)
        x = (x0 + x1) / 2 + t * (x1 - x0) * spreadx
        ln = r.uniform(*H) * (1 - .3 * t * t)
        c = tint(pal[r.integers(len(pal))], r, .1) * (.6 + .42 * lay)
        cv.leaf(x, N + 12, UP + t * lean * .5 + r.normal(0, .07), ln, r.uniform(*W), blade,
                lambda u, v: c * (.52 + .58 * u ** .7 + .13 * (np.abs(v) < .14) - .1 * np.abs(v))[..., None], bend=t * .12 + r.normal(0, .1), cup=.8, shadow=.18)


def grass_blades():
    """Left 64 px (u 0..0.0625) = one opaque blade surface for real-geometry blades (v = root..tip); the rest is a tuft card."""
    cv, r = Canvas(False, col("5f7136")), np.random.default_rng(8)
    pal = C("6b7d3a", "778842", "5f7236", "84914b", "91994f")
    fescue(cv, r, 130, pal, (900, 1900), (13, 24), .4, .5, 200, N)
    w = 64 * SS
    y, x = np.mgrid[0:N, 0:w]
    v, u = (x / w - .5) * 2, 1 - y / N
    fib = noise(81, 3, 400, .3, sy=40)[:, :w]
    lum = .46 + .62 * u ** .75 + .1 * np.exp(-(v / .13) ** 2) - .08 * np.abs(v) + .025 * fib
    c = mix(col("6b7d3a"), col("8c964b"), np.clip(u * 1.1 - .1, 0, 1))
    cv.rgb[:, :w], cv.a[:, :w], cv.nx[:, :w], cv.ny[:, :w] = c * lum[..., None], 1, .9 * v, 0
    cv.a[:, w:w + 40] = 0
    save_card(cv, "grass_blades")


def wildflowers():
    """Five equal columns, each a stem pair growing from the bottom edge: poppy, lavender, daisy, cornflower, buttercup."""
    cv, r = Canvas(False, col("5d6e36")), np.random.default_rng(9)
    W = N / 5
    green = C("5f7238", "6d7f42", "78874a")

    def stems(k, tops, leafy, w=9):
        out = []
        for x, y in tops:
            base = np.array([(k + .5) * W + (x - .5) * 60, N + 8]); top = np.array([(k + x) * W, y * N])
            pts = [base + (top - base) * t + np.array([np.sin(t * np.pi) * (x - .5) * -70, 0]) for t in np.linspace(0, 1, 12)]
            c = tint(green[1], r, .06)
            for i in range(11):
                cv.stem(pts[i:i + 2], w, w, c * (.55 + .5 * i / 11))
            for _ in range(leafy):
                i = r.integers(0, 7); sd = r.choice([-1, 1]); L = r.uniform(150, 260) * (1 - i * .06)
                a = UP + sd * r.uniform(.2, .5)
                if abs(pts[i][0] + np.cos(a) * L - (k + .5) * W) > W * .46: a = UP - sd * .25
                cv.leaf(*pts[i], a, L, r.uniform(11, 17), lance, shade(tint(green[r.integers(3)], r) * (.62 + .05 * i)), bend=sd * .1, vein=(1, .12))
            out.append(pts[-1])
        return out

    def tuft(k, n=10):
        for i in range(n):
            t = r.uniform(-1, 1)
            cv.leaf((k + .5 + t * .22) * W, N + 8, UP + t * .16, r.uniform(420, 900), r.uniform(9, 14), blade, shade(tint(green[r.integers(3)], r) * (.55 + .04 * i), .4), bend=t * .06, cup=.8)

    # poppy: big crinkled petals, dark heart
    tuft(0, 8)
    for (p, R) in zip(stems(0, [(.3, .42), (.62, .13)], 5), (120, 165)):
        for lay, (c, off) in enumerate((("a5322a", .4), ("c4443a", 0))):
            for a in np.arange(3 + lay * 2) * TAU / (3 + lay * 2) + off + r.random():
                cc = col(c) * r.uniform(.93, 1.07); e = .62 + .38 * abs(np.cos(a)); q = r.random() * 6
                cv.leaf(*p, a, R * e, R * .55, lambda u, v: np.sin(np.pi * np.clip(u, 0, 1) ** 2.1) ** .42 * (1 - .05 * np.sin(v * 13 + q)),
                        lambda u, v: mix(col("2a1518"), cc, step(.1, .38, u)) * (.86 + .22 * u + .06 * np.sin(v * 26 + q * u))[..., None], cup=.7, shadow=.25)
        for _ in range(40):
            a, d = r.random() * TAU, R * r.uniform(.1, .27)
            cv.leaf(p[0] + np.cos(a) * d, p[1] + np.sin(a) * d * .75, a, 10, 5, oval, col("2b2320") * r.uniform(.7, 1.7), shadow=0)
        cv.stone(*p, R * .13, r, col("8b935a"), z=9e3)
    # lavender: whorls of buds
    tuft(1, 7)
    for p in stems(1, [(.24, .2), (.5, .07), (.77, .24)], 4, 8):
        for i in range(17):
            y = p[1] + i * 32 - 8; w = 34 * np.sin(np.pi * min(1, .2 + i / 17 * .8)) + 12
            if i > 13 and i % 2: continue
            for x in np.linspace(-1, 1, 6):
                c = [col("8677ae"), col("9c8cc4"), col("75669c"), col("ac9dd0")][r.integers(4)] * r.uniform(.85, 1.1)
                cv.leaf(p[0] + x * w * .6 + r.normal(0, 3), y + 20 + r.normal(0, 4), UP + x * .9, r.uniform(36, 50), 13, oval, shade(c, .35), cup=.8, shadow=.25)
    # daisy: two rows of white rays
    tuft(2, 9)
    for p, R in zip(stems(2, [(.33, .36), (.6, .1)], 4), (125, 160)):
        for lay in (0, 1):
            for a in np.arange(17) * TAU / 17 + lay * .18:
                e = .72 + .28 * abs(np.cos(a)); c = col("f3efe4") * (.82 + .16 * lay) * r.uniform(.95, 1.03)
                cv.leaf(*p, a + r.normal(0, .04), R * e * r.uniform(.92, 1.04), R * .115, lambda u, v: oval(np.clip(u * .9 + .1, 0, 1), v), shade(c, .12), vein=(1, -.05), shadow=.14)
        cv.stone(*p, R * .3, r, col("d9a73c"), z=1e4, squash=.8)
        for _ in range(70):
            a, d = r.random() * TAU, R * .25 * r.random() ** .5
            cv.leaf(p[0] + np.cos(a) * d, p[1] + np.sin(a) * d * .8, a, 8, 4.5, oval, col("e3b548") * r.uniform(.78, 1.1), shadow=0)
    # cornflower: flared, notched florets
    tuft(3, 8)
    for p, R in zip(stems(3, [(.66, .33), (.4, .1)], 5), (115, 150)):
        cv.leaf(p[0], p[1] + R * .62, UP, R * .8, R * .24, oval, shade(col("69754a")), cup=.9)
        for lay, n in ((0, 11), (1, 8)):
            for a in np.arange(n) * TAU / n + r.random():
                e = (.7 + .3 * abs(np.cos(a))) * (1 - .35 * lay); c = [col("5b74bd"), col("6d86cb"), col("4c62a8")][r.integers(3)] * (.86 + .14 * lay)
                cv.leaf(*p, a + r.normal(0, .06), R * e, R * .27, lambda u, v: np.clip(u, 0, 1) ** 1.3 * (u < .78 + .2 * np.abs(np.cos(v * 5.5))), shade(c, .3), shadow=.2, cup=.5)
        for _ in range(26):
            a, d = r.random() * TAU, R * .28 * r.random() ** .5
            cv.leaf(p[0] + np.cos(a) * d, p[1] + np.sin(a) * d, a, 22, 5, oval, col("7a4f8f") * r.uniform(.75, 1.2), shadow=0)
    # buttercup: glossy cups
    tuft(4, 9)
    for p, R in zip(stems(4, [(.24, .32), (.52, .1), (.77, .26)], 4, 8), (78, 92, 74)):
        for lay in (0, 1):
            for a in np.arange(5) * TAU / 5 + lay * .6 + r.random() * .2:
                e = .72 + .28 * abs(np.cos(a)); c = col("e2b932") * (.85 + .15 * lay)
                cv.leaf(*p, a, R * e * (1 - .12 * lay), R * .46, lambda u, v: np.sin(np.pi * np.clip(u, 0, 1) ** 1.8) ** .5,
                        lambda u, v: mix(col("b98a22"), c, step(.05, .5, u)) * (.97 + .1 * u)[..., None], cup=.8, shadow=.2)
        for _ in range(22):
            a, d = r.random() * TAU, R * .24 * r.random() ** .5
            cv.leaf(p[0] + np.cos(a) * d, p[1] + np.sin(a) * d, a, 9, 4, oval, col("cf9f2c") * r.uniform(.8, 1.2), shadow=0)
    # keep a clean gutter between the columns
    x = np.arange(N) % W
    cv.a[:, (x < 8) | (x > W - 8)] = 0
    save_card(cv, "wildflowers")


def heather():
    cv, r = Canvas(False, col("6a5560")), np.random.default_rng(10)
    n = 34
    for i in range(n):
        lay = i / n; t = r.uniform(-1, 1)
        ln = N * r.uniform(.6, .93) * (1 - .32 * t * t)
        pts = curve((N / 2 + t * N * .24, N), UP + t * .38 + r.normal(0, .05), ln, 26, t * .22, r, .025)
        dk = .58 + .44 * lay
        cv.stem(pts, 11, 4, col("5d4a38") * dk)
        start = r.uniform(.35, .5)
        for j in range(3, 26):
            f = j / 26; d = pts[j + 1] - pts[j]; ang = np.arctan2(d[1], d[0])
            for k in range(7 if f > start else 5):
                p = pts[j] + d * r.random(); sd = r.choice([-1, 1])
                if f > start:
                    c = tint(C("a2769c", "b48bae", "8d6489", "c29dbb")[r.integers(4)], r, .1) * dk * 1.02
                    cv.leaf(*p, ang + sd * r.uniform(.4, 1.3), r.uniform(26, 40) * (1.25 - .5 * f), 11, oval, shade(c, .3), cup=.8, shadow=.2)
                else:
                    cv.leaf(*p, ang + sd * r.uniform(.3, .8), r.uniform(40, 66), 5.5, needle, shade(tint(col("5c683a"), r, .15) * dk, .3), shadow=.15)
    save_card(cv, "heather")


def reeds():
    cv, r = Canvas(False, col("6a7440")), np.random.default_rng(20)
    pal = C("6d7a40", "7c8748", "8d9152", "9d9759")
    fescue(cv, r, 26, pal, (1200, 1900), (17, 27), .34, .34)
    for x, h in ((.3, .22), (.47, .05), (.63, .14), (.76, .3)):
        base, top = np.array([N * (.5 + (x - .5) * .7), N + 5]), np.array([N * x, N * h])
        cv.stem([base, (base + top) / 2 + [r.normal(0, 14), 0], top], 14, 9, col("8d8a52"))
        cv.leaf(top[0], top[1] + 290, UP, 250, 31, lambda u, v: np.clip(np.sin(np.pi * np.clip(u, 0, 1)), 0, 1) ** .22,
                lambda u, v: col("70492f") * (1.12 - .4 * np.abs(v + .2) + .12 * np.sin(u * 160) * np.sin(v * 21))[..., None], cup=1., shadow=.3)
    fescue(cv, r, 17, pal, (900, 1750), (17, 27), .34, .4)
    save_card(cv, "reeds")


def beach_grass():
    cv, r = Canvas(False, col("9a9763")), np.random.default_rng(21)
    fescue(cv, r, 95, C("9da06a", "aba873", "8d945f", "bdb480", "c7b885"), (950, 1930), (9, 15), .3, .85)
    for _ in range(7):
        t = r.uniform(-1, 1); pts = curve((N / 2 + t * 400, N), UP + t * .22, N * r.uniform(.8, .92), 16, t * .14, r, .02)
        cv.stem(pts, 8, 5, col("b9a86c"))
        for j in range(11, 17):
            for sd in (-1, 1, -1, 1):
                d = pts[j] - pts[j - 1]
                cv.leaf(*(pts[j] - d * r.random()), np.arctan2(d[1], d[0]) + sd * r.uniform(.1, .4), 80, 10, lance, shade(col("cdb987") * r.uniform(.85, 1.05)), shadow=.2)
    save_card(cv, "beach_grass")


def ivy():
    cv, r = Canvas(False, col("3b4c2a")), np.random.default_rng(22)
    pal = C("475c33", "52683a", "3e5230", "5f7443")

    def lobed(p, a, L, c, tl):
        sh = lambda k: (lambda u, v: np.clip(np.sin(np.pi * np.clip(u, 0, 1) ** .62), 0, 1) ** 1.05)
        for da, k in ((-1.9, .5), (1.9, .5), (-.95, .74), (.95, .74), (0, 1.)):
            cv.leaf(*p, a + da, L * k, L * k * .36, sh(k), lambda u, v: c * (.98 + .1 * u + .22 * np.exp(-(v / .09) ** 2) - .06 * np.abs(v))[..., None], cup=.4, tilt=tl, shadow=.3 if k < .6 else .05)

    for lay, dark in ((0, .58), (1, .8), (2, 1.03)):
        for s in range(9):                                      # climbing stems
            x = N * (.1 + .1 * s)
            pts = curve((x, N), UP + r.normal(0, .15), N * r.uniform(.7, .98), 12, r.normal(0, .3), r, .13)
            cv.stem(pts, 15, 6, col("5b4a36") * dark)
        for _ in range((130, 125, 95)[lay]):
            p = r.uniform(.07, .93, 2) * N
            q = (p / N - .5) * 2
            if (np.abs(q) ** 3).sum() > .82 + .22 * np.sin(6 * np.arctan2(*q)): continue
            lobed(p, -UP + r.normal(0, .55), r.uniform(105, 165), tint(pal[r.integers(4)], r) * dark, r.normal(0, .3, 2))
    save_card(cv, "ivy")


def lily():
    """2x2 atlas: three pad variants (top-left, top-right, bottom-left) and a flower side view (bottom-right, grows from its bottom edge)."""
    cv, r = Canvas(False, col("56703c")), np.random.default_rng(23)
    q = N // 2
    for k, (gx, gy) in enumerate(((0, 0), (1, 0), (0, 1))):
        y, x = np.mgrid[0:q, 0:q] / q * 2 - 1
        a0 = (.5, 2.4, 4.4)[k]
        th = (np.arctan2(y, x) - a0 + np.pi) % TAU - np.pi
        d = np.hypot(x, y) / (.93 + .015 * np.cos(5 * th + k) + .01 * np.cos(9 * th))
        m = (d < 1) & (np.abs(th) > .16 * step(0, .5, d) + .02)
        nv = 17
        fr = (th / TAU * nv) % 1
        vein = np.exp(-((fr - .5) * d / .045) ** 2) * step(1.02, .7, d) + .5 * np.exp(-(((d * 4 + np.abs(fr - .5)) % 1 - .5) / .1) ** 2) * d * .5
        n1, n2 = noise(230 + k, 2, 30, 1, n=q), noise(240 + k, 20, 200, .6, n=q)
        c = mix(col("4c6636"), col("6f8a49"), np.clip(.45 + .2 * n1 + .25 * (1 - d) + .06 * n2, 0, 1))
        c = c * (1 + .16 * vein)[..., None]
        c = mix(c, col("8d6a45"), step(.93, 1., d) * .6 + step(1.7, 2.4, n1) * .5)
        s = np.s_[gy * q:gy * q + q, gx * q:gx * q + q]
        cv.rgb[s], cv.a[s] = c, m
        lip = step(.86, 1, d) * .7
        cv.nx[s], cv.ny[s] = -x * lip + .3 * vein * np.sin(th) * (fr - .5), -y * lip
    p = np.array([q * 1.5, N - 330.])
    for lay, (n, R, sp, dk) in enumerate(((9, 430, 1.32, .8), (8, 420, 1.0, .9), (7, 400, .66, .97), (5, 350, .34, 1.03))):
        for t in np.linspace(-1, 1, n):
            c = mix(col("e3a9ba"), col("f8ecea"), .25 + .22 * lay) * dk * r.uniform(.96, 1.03)
            cv.leaf(p[0] + t * 40, p[1] + 40 - lay * 6, UP + t * sp, R * (1 - .13 * abs(t)), R * .17, lambda u, v: np.sin(np.pi * np.clip(u, 0, 1) ** .95) ** .75,
                    lambda u, v: mix(c * np.array([.95, .8, .85]), c, step(0, .7, u)) * (1.02 - .1 * np.abs(v))[..., None], vein=(1, -.03), cup=.7, shadow=.16)
    for t in np.linspace(-1, 1, 17):
        cv.leaf(p[0] + t * 42, p[1] - 60, UP + t * .5, 120 * r.uniform(.8, 1.1), 8, oval, col("e0ad45") * r.uniform(.85, 1.1), shadow=.2)
    for t in np.linspace(-1, 1, 5):
        cv.leaf(p[0] + t * 60, p[1] + 60, UP + t * 1.35, 330, 48, lance, shade(col("66794a")), vein=(1, .1))
    cv.a[:q * 2, q - 6:q + 6] = 0
    save_card(cv, "lily")


ALL = [oak_leaves, birch_leaves, pine_branch, willow_strands, blossom, bush_leaves, fern, grass_blades, wildflowers, heather, reeds, beach_grass, ivy, lily]
if __name__ == "__main__":
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for f in ALL:
        if not want or f.__name__ in want:
            f()
