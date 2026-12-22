"""Bushes, ferns, flowers, reeds, grass, logs.  blender -b -P veg_plants.py -- [names...]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from veg_common import *


def finish(m, name, col=None):
    export([m.obj(name)] + ([col] if col else []), "vegetation", name)


def bush(name, seed, blobs, leaf="bush_leaves", size=.62, n=20, R=.5, tintk=1.):
    """blobs: (x, y, z, radius scale). Dense shrub built from overlapping puffs on a few woody stems."""
    r = np.random.default_rng(seed); m = Mesh()
    B = np.array(blobs, float)
    rad = np.array([np.abs(B[:, 0]).max() + R, np.abs(B[:, 1]).max() + R, B[:, 2].max() + R])
    crown = np.array([0, 0, .15])
    ao = lambda P: np.clip((.3 + .7 * smooth(.35, 1, np.linalg.norm((P - crown) / rad, axis=-1))) * (.55 + .45 * smooth(0, .6, P[..., 2])), 0, 1)
    sway = lambda p: float(np.clip(.38 * p[2] / rad[2], 0, .45))
    for x, y, z, k in blobs:
        c = np.array([x, y, z])
        if np.hypot(x, y) < rad[0] * .75:
            tube(m, "sv_bark_oak", path(r, [x * .15, y * .15, -.05], c + Z * .3, np.linalg.norm(c) * .95, 4, .1), np.linspace(.03, .01, 5), 4, sway, r.random(), .5, cap=False)
        clump(m, r, "leaf_" + leaf, c, R * k, int(n * k), size * k, crown, sway, ao, 0, 1., .9, .5)
    finish(m, name)


def tuft(m, r, mat, n, w, h, spread, lean, u=(0, 1), rows=3, droop=.12, lo=.45, r0=.0, fold=.06, taper=1., hv=.2):
    """Crossed, curved cards standing around a common root."""
    for i in range(n):
        a = i * 2.39996 + r.normal(0, .25)
        d = np.array([np.cos(a), np.sin(a), 0]); f = np.sqrt((i + .3) / n)
        yaw = a + r.uniform(-.7, .7)                            # cards do not all face the middle
        up = unit(Z + d * lean * f * r.uniform(.7, 1.2))
        k = r.uniform(1 - hv, 1 + hv * .6)
        card(m, mat, d * (r0 + spread * f) - Z * .015, up, np.array([np.cos(yaw), np.sin(yaw), .15]), w * k, h * k, np.array([0, 0, -h * .4]), np.array([0, 0, -h]), 0, r.random(),
             lambda P: np.clip(lo + (1 - lo) * smooth(0, h * .55, P[..., 2]), 0, 1), rows, fold, droop, u, r.random() < .5, 1., taper=taper)


def flower(name, i, n, h, seed, spread=.2):
    r = np.random.default_rng(seed); m = Mesh()
    tuft(m, r, "leaf_wildflowers", n, h * .27, h, spread, .32, (i / 5 + .004, i / 5 + .196), 4, .12, .5, .02)
    finish(m, name)


def fern_a():
    r = np.random.default_rng(3); m = Mesh()
    for i in range(13):
        inner = i >= 9
        a = i * 2.39996 + r.normal(0, .12); d = np.array([np.cos(a), np.sin(a), 0]); L = r.uniform(.8, 1.05) * (.72 if inner else 1)
        el = r.uniform(1.15, 1.35) if inner else r.uniform(.72, 1.0)
        side = np.cross(Z, d); p = d * .05; rows = 6
        G, N, UV, C = np.zeros((rows, 3, 3)), np.zeros((rows, 3, 3)), np.zeros((rows, 3, 2)), np.zeros((rows, 3, 3))
        ph = r.random(); w = L * .6; tw = r.normal(0, .12)
        for j in range(rows):
            t = j / (rows - 1); e = el - 1.55 * t ** 1.5
            fw = d * np.cos(e) + Z * np.sin(e); up = -d * np.sin(e) + Z * np.cos(e)
            for k, x in enumerate((-1, 0, 1)):
                G[j, k] = p + (side + up * tw) * x * w / 2 + up * abs(x) * w * .12
                N[j, k] = up + d * .3 + side * x * .35 + Z * .4
                UV[j, k] = ((x + 1) / 2, t); C[j, k] = (t ** 1.3, ph, .4 + .6 * smooth(.05, .5, t))
            p = p + fw * L / (rows - 1)
        m.grid("leaf_fern", G, N, UV, C)
    finish(m, "fern_a")


def grass(name, seed, n, h, lean, w=.0135):
    """Real-geometry tapered blades (two quads + tip = 5 tris), UVs on the opaque strip of leaf_grass_blades."""
    r = np.random.default_rng(seed); m = Mesh()
    for i in range(n):
        a = i * 2.39996 + r.normal(0, .5); d = np.array([np.cos(a), np.sin(a), 0]); f = np.sqrt((i + .5) / n)
        yaw = a + r.normal(0, .5); side = np.array([-np.sin(yaw), np.cos(yaw), 0])
        L = h * r.uniform(.68, 1.08); e = np.pi / 2 - lean * f * r.uniform(.3, 1); k = lean * r.uniform(.7, 1.6)
        p = d * .09 * f + r.normal(0, .015, 3) * [1, 1, 0] - Z * .02
        V, N, UV, C = [], [], [], []; ph = r.random(); ww = w * r.uniform(.8, 1.25)
        for j, (t, tw) in enumerate(((0, .8), (.42, 1), (.76, .66), (1, 0))):
            ee = e - k * t * t * .8
            up = unit(-d * np.sin(ee) + Z * np.cos(ee))
            nn = unit(d * .55 + Z * .75 + up * .2)
            for x in ((-1, 1) if tw else (0,)):
                V.append(p + side * x * ww * tw); N.append(nn + side * x * .35)
                UV.append((.031 + x * .024 * tw, .02 + .96 * t)); C.append((t ** 1.4, ph, .35 + .65 * smooth(0, .6, t)))
            nt = (.42, .76, 1, 1)[j]
            p = p + (d * np.cos(ee) + Z * np.sin(ee)) * L * (nt - t)
        m.add("leaf_grass_blades", V, N, UV, C, [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)])
    finish(m, name)


def lily_pads_a():
    r = np.random.default_rng(8); m = Mesh()
    P = []
    while len(P) < 11:
        s = r.uniform(.17, .34); q = r.uniform(-1, 1, 2) * .95
        if np.hypot(*q) < 1 and all(np.hypot(*(q - p[:2])) > (s + p[2]) * .88 for p in P): P.append((*q, s))
    for i, (x, y, s) in enumerate(P):
        a = r.random() * TAU; k = i % 3; ph = r.random()
        rot = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        g = np.linspace(-1, 1, 4); X, Y = np.meshgrid(g, g)
        q = np.stack([X, Y], -1) @ rot.T * s
        G = np.dstack([q + [x, y], .012 + .004 * (i % 4) + .018 * s / .3 * np.clip(X ** 2 + Y ** 2 - .8, 0, 1)])
        UV = np.dstack([(k % 2) * .5 + .002 + (X + 1) / 2 * .496, (.5 if k < 2 else 0) + .002 + (Y + 1) / 2 * .496])
        m.grid("leaf_lily", G, np.dstack([X * .12, Y * .12, X * 0 + 1]), UV, np.dstack([X * 0 + .06, X * 0 + ph, X * 0 + 1]))
    for x, y, s in ((-.32, .28, .3), (.5, -.35, .25)):          # flowers: crossed cards
        for i in range(3):
            a = i * TAU / 6 + x; n = np.array([np.cos(a), np.sin(a), .3])
            card(m, "leaf_lily", np.array([x, y, -.085 * s / .3]), Z, n, s, s, np.array([x, y, -.2]), np.array([x, y, -.4]), .03, .5, 1., 2, .0, 0, (.502, .998), sway1=.05)
            m.UV[-1] = m.UV[-1] * [1, .496]
    finish(m, "lily_pads_a")


def heartwood(m, c, ax, R, k, sway=0):
    """Pale sawn/broken end grain: alternating growth rings with a slightly dished centre."""
    a = unit(np.cross(ax, [.2, .3, 1])); b = np.cross(ax, a); n = 16
    th = np.arange(n + 1) / n * TAU
    ring = np.linspace(1, 0, 6)
    for j in range(5):
        mat = ("plain_a58258_r92", "plain_8c6b46_r92")[j % 2]
        G = np.array([[c + (np.cos(t) * a + np.sin(t) * b) * R * k(t) * q - ax * .05 * R * (1 - q ** 2) for t in th] for q in ring[j:j + 2]])
        m.grid(mat, G[::-1] if ax @ np.cross(a, b) > 0 else G, np.broadcast_to(ax, G.shape), np.zeros(G.shape[:2] + (2,)), np.dstack([np.zeros(G.shape[:2])] * 2 + [np.full(G.shape[:2], .8 + .2 * ring[j])]))


def fallen_log_a():
    r = np.random.default_rng(14); m = Mesh()
    P = path(r, [-1.75, 0, .24], [1, .05, .015], 3.5, 9, .03); P[:, 2] = np.linspace(.27, .22, 10) + r.normal(0, .012, 10)
    ph = r.random() * 6; k = lambda t: 1 + .06 * np.sin(3 * t + ph) + .04 * np.sin(5 * t + 2 * ph)
    ao = .75
    tube(m, "sv_bark_oak", P, np.linspace(.31, .25, 10) * (1 + r.normal(0, .025, 10)), 16, lambda p: 0, .3, ao, lambda i, t: k(t), cap=False)
    # reuse the tube's own end rings so the wood meets the bark exactly
    V = m.V[0].reshape(10, 17, 3)
    for ring, ax in ((V[0], unit(P[0] - P[1])), (V[-1], unit(P[-1] - P[-2]))):
        c = ring[:-1].mean(0); rr = np.linalg.norm(ring - c, axis=1)
        G0 = np.array([c + (ring - c) * q - ax * .06 * (1 - q) for q in (1, .8, .62, .42, .2, .02)])
        if ax[0] < 0: G0 = G0[:, ::-1]
        for j in range(5):
            m.grid(("plain_a58258_r92", "plain_8c6b46_r92")[j % 2], G0[j:j + 2], np.broadcast_to(ax, (2, 17, 3)), np.zeros((2, 17, 2)), np.dstack([np.zeros((2, 17))] * 2 + [np.full((2, 17), .95 - .08 * j)]))
    for t, az, L in ((.3, 1.2, .55), (.62, 2.3, .8), (.8, .7, .4)):  # broken limbs
        q, _ = at(P, t); d = unit([.45, np.cos(az), np.sin(az)])
        S = path(r, q + d * .12, d, L, 4, .12, .1); tube(m, "sv_bark_oak", S, np.linspace(.1, .045, 5), 7, lambda p: 0, t, .9)
    for t in (.15, .36, .5, .72):                               # moss cushions / ivy trailing over the top
        q, d = at(P, t); up = unit(r.normal(0, .5) * np.cross(d, Z) + Z); top = q + up * .27
        w = unit(np.cross(d, up) + d * r.normal(0, .5))
        G = np.array([[q + (np.cos(a) * up + np.sin(a) * np.cross(d, up)) * .335 + d * x * .3 for x in (-1, 0, 1)] for a in np.linspace(-1.2, 1.3, 6)])
        m.grid("leaf_ivy", G, G - q, np.array([[((x + 1) / 2, j / 5) for x in (-1, 0, 1)] for j in range(6)]), np.dstack([np.full((6, 3), .03), np.full((6, 3), t), np.full((6, 3), .95)]))
    for x, y in ((-1.2, .32), (.55, -.33), (1.5, .3)):          # ferns and grass sheltering against it
        for i in range(5):
            a = i * 2.4 + x; d = np.array([np.cos(a), np.sin(a), 0])
            card(m, "leaf_fern", np.array([x, y, -.02]), unit(d * .8 + Z), unit(Z - d * .6), .24, .46, np.array([x, y, -.2]), np.array([x, y, -.5]), 0, x, .85, 4, .05, .4, sway1=.7)
    c = cyl_col("fallen_log_a", .3, 3.5); c.data.transform(__import__("mathutils").Matrix(((0, 0, 1, -1.75), (0, 1, 0, 0), (-1, 0, 0, .25), (0, 0, 0, 1))))
    finish(m, "fallen_log_a", c)


def stump_a():
    r = np.random.default_rng(15); m = Mesh()
    zs = np.array([-.2, 0, .1, .24, .42, .6]); P = np.column_stack([zs * .04, zs * 0, zs])
    from veg_trees import flare
    f = flare(r, 6, 1.1, .5, .06, zs)
    tube(m, "sv_bark_oak", P, np.full(6, .34), 24, lambda p: 0, .1, .5 + .5 * smooth(-.1, .5, zs), f, cap=False)
    V = m.V[0].reshape(6, 25, 3)
    ring = V[-1].copy(); jag = np.abs(np.sin(np.arange(25) * 1.9)) * .05 + .05 * (np.cos(np.arange(25) / 24 * TAU) > .55); jag[-1] = jag[0]
    m.V[0].reshape(6, 25, 3)[-1, :, 2] += jag
    ring = m.V[0].reshape(6, 25, 3)[-1]; c = ring[:-1].mean(0) - Z * .03
    G = np.array([np.where([[1, 1, 0]], c + (ring - c) * q, 0) + Z * (c[2] + (ring[:, 2] - c[2]) * (q > .99))[:, None] for q in (1, .9, .78, .64, .48, .3, .02)])
    for j in range(6):
        m.grid(("plain_a58258_r92", "plain_8c6b46_r92")[j % 2], G[j:j + 2], np.broadcast_to(Z, (2, 25, 3)), np.zeros((2, 25, 2)), np.dstack([np.zeros((2, 25))] * 2 + [np.full((2, 25), .95 - .05 * j)]))
    for a in (0.4, 3.6):
        d = np.array([np.cos(a), np.sin(a), 0]); s = np.array([-d[1], d[0], 0])
        G = np.array([[d * (.5 - .16 * smooth(0, .5, z)) + s * x * .28 * (1 - .1 * z) - d * .06 * x * x + Z * z for x in (-1, 0, 1)] for z in np.linspace(-.02, .62, 5)])
        m.grid("leaf_ivy", G, np.broadcast_to(d + Z * .4, G.shape), np.array([[((x + 1) / 2, j / 4) for x in (-1, 0, 1)] for j in range(5)]), np.dstack([np.full((5, 3), .03), np.full((5, 3), a % 1), np.full((5, 3), .9)]))
    for i in range(6):
        a = i * 2.4; d = np.array([np.cos(a), np.sin(a), 0]); b = np.array([-.42, -.35, -.02])
        card(m, "leaf_fern", b, unit(d * .8 + Z), unit(Z - d * .6), .22, .42, b - Z * .2, b - Z * .5, 0, .3, .85, 4, .05, .4, sway1=.7)
    finish(m, "stump_a", cyl_col("stump_a", .38, .6))


def simple(name, mat, seed, *a, **k):
    m = Mesh(); tuft(m, np.random.default_rng(seed), mat, *a, **k); finish(m, name)


ALL = dict(
    bush_a=lambda: bush("bush_a", 1, [(0, 0, .75, 1.1), (.55, .15, .5, .95), (-.5, .25, .52, 1), (.1, -.5, .45, .95), (-.35, -.4, .38, .8), (.3, .55, .42, .85)]),
    bush_b=lambda: bush("bush_b", 2, [(0, 0, 1.35, 1.05), (.4, .2, .95, 1.1), (-.42, .1, .9, 1.1), (.05, -.45, .8, 1.05), (.5, -.3, .48, .95), (-.5, -.35, .45, .95), (-.1, .55, .55, 1.05), (.2, .1, 1.75, .75)], size=.66, R=.52),
    bush_c=lambda: bush("bush_c", 3, [(-.95, .1, .4, .85), (-.4, -.25, .55, 1), (.25, .1, .62, 1.1), (.85, -.15, .45, .95), (1.35, .15, .3, .7), (-.2, .45, .4, .9), (.6, .5, .38, .8)], size=.6, R=.48),
    fern_a=fern_a,
    flower_poppy=lambda: flower("flower_poppy", 0, 9, .58, 11), flower_lavender=lambda: flower("flower_lavender", 1, 13, .55, 12, .17),
    flower_daisy=lambda: flower("flower_daisy", 2, 10, .5, 13), flower_cornflower=lambda: flower("flower_cornflower", 3, 9, .6, 14), flower_buttercup=lambda: flower("flower_buttercup", 4, 9, .42, 15, .18),
    heather_a=lambda: simple("heather_a", "leaf_heather", 16, 13, .5, .44, .26, .5, rows=3, lo=.4),
    reeds_a=lambda: simple("reeds_a", "leaf_reeds", 17, 8, 1.05, 1.85, .34, .16, rows=4, lo=.45, droop=.05, fold=.04),
    beach_grass_a=lambda: simple("beach_grass_a", "leaf_beach_grass", 18, 9, .8, .8, .16, .5, rows=4, lo=.5, droop=.25),
    lily_pads_a=lily_pads_a, grass_clump_a=lambda: grass("grass_clump_a", 19, 23, .42, .6), grass_clump_b=lambda: grass("grass_clump_b", 20, 16, .52, .85, .012),
    fallen_log_a=fallen_log_a, stump_a=stump_a)
if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    names, full = wanted(ALL)
    for n in names: ALL[n]()
    if full: save_blend("veg_plants")
