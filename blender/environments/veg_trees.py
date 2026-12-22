"""Trees.  blender -b -P veg_trees.py -- [names...]   (no names = everything + veg_trees.blend)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from veg_common import *


def flare(r, n=5, amount=1.5, height=1.1, gnarl=.07, zs=None):
    """Root buttresses near the ground, melting into lumpy fluting higher up."""
    ph = r.random() * TAU; az = np.sort(r.random(n)) * .5 + np.arange(n) / n * TAU + ph
    st = r.uniform(.6, 1.25, n)
    def f(i, t):
        z = zs[i]
        k = np.exp(-max(z, 0) / height * 2.3)
        root = max(s * np.exp(-((((t - a + np.pi) % TAU) - np.pi) / .36) ** 2) for a, s in zip(az, st))
        return (1 + k * (.18 + amount * root) + gnarl * (np.sin(3 * t + ph + z * .9) + .7 * np.sin(5 * t - ph * 2 + z * 1.7))) * 1.
    return f


def trunk(m, r, mat, P, r0, r1, sides, sway, amount=1.3, height=1.1, gnarl=.06, roots=5, pw=1.):
    t = np.linspace(0, 1, len(P))
    R = r0 + (r1 - r0) * t ** pw
    ao = .55 + .45 * smooth(-.1, 1.2, P[:, 2])
    tube(m, mat, P, R, sides, sway, 0, ao, flare(r, roots, amount, height, gnarl, P[:, 2]))


def resample(P, dz):
    """Add tight rings near the ground so the flare has geometry to bend."""
    zs = np.unique(np.concatenate([np.array([-.35, 0, .16, .4, .8, 1.3]) * dz, P[1:, 2][P[1:, 2] > 1.5 * dz]]))
    return np.array([[np.interp(z, P[:, 2], P[:, 0]), np.interp(z, P[:, 2], P[:, 1]), z] for z in zs])


def broadleaf(name, seed, *, H, th, r0, fork, prim, plen, el, sec, slen, leaf, cs, cR, nc, crown_r, bark, wob=.13, up=.5, droop=0., droop_leaf=0., lean=.05,
              amount=1.3, gnarl=.06, sides=16, extra=0, tert=0, asp=1., top=1, lo=.36, twig=.028, roots=5, squash=.8, collide=True, cap=None):
    """Deliquescent tree: trunk -> primaries -> secondaries -> leafy clumps on every end."""
    r = np.random.default_rng(seed)
    m = Mesh()
    crown = np.array([0, 0, H * .62])
    rad = np.array([crown_r, crown_r, H * .4])
    sway = lambda p: float(np.clip(.22 * (p[2] / H) ** 2 + .36 * (np.hypot(p[0], p[1]) / crown_r) ** 1.5, 0, .58))
    ao = crown_ao(crown, rad, lo)
    Pt = path(r, [0, 0, -.35], [r.normal(0, lean), r.normal(0, lean), 1], th + .35, 8, wob * .5, .25)
    trunk(m, r, bark, resample(Pt, max(r0 * 1.6, .25)), r0, r0 * .62, sides, sway, amount, r0 * 2.1, gnarl, roots)
    ends = []

    def limb(P, a, b, sd, ph):
        R = a + (b - a) * np.linspace(0, 1, len(P)) ** .8
        R[0] *= 1.35
        tube(m, bark, P, R, sd, sway, ph, np.clip(ao(P) + .12, 0, 1))

    a0 = r.random() * TAU
    for i in range(prim):
        f = i / max(prim - 1, 1)
        t = fork + (1 - fork) * f
        p, _ = at(Pt, min(t, .985))
        lead = i >= prim - top
        e = el[0] + (el[1] - el[0]) * f + r.normal(0, .07)
        L = plen * r.uniform(.85, 1.12) * (1 if not lead else 1.05)
        ph = r.random()
        P = path(r, p, sph(a0 + i * 2.39996 + r.normal(0, .2), e if not lead else 1.25), L, 6, wob, up, droop)
        ra = r0 * (.5 - .14 * f) * (1.15 if lead else 1)
        limb(P, ra, twig * 2.2, 8, ph)
        ends.append((P[-1], ph))
        for j in range(sec):
            u = .3 + .62 * (j + r.random() * .6) / sec
            q, d = at(P, u)
            s = 1 if j % 2 else -1
            w = unit(np.cross(d, Z) * s * r.uniform(.7, 1.1) + d * .75 + Z * r.uniform(-.1, .65) + r.normal(0, .15, 3))
            S = path(r, q, w, slen * r.uniform(.75, 1.15) * (1.15 - .5 * u), 4, wob * 1.2, up * .6, droop * 1.2)
            limb(S, ra * (.62 - .3 * u), twig, 5, ph + .1 * j)
            ends.append((S[-1], ph + .1 * j))
            for k in range(tert):
                q2, d2 = at(S, r.uniform(.35, .85))
                w2 = unit(d2 + unit(r.normal(0, 1, 3)) * .9 + Z * .2)
                Q = path(r, q2, w2, slen * r.uniform(.4, .65), 3, wob * 1.3, up * .5, droop)
                limb(Q, twig * 1.3, twig * .35, 3, ph + .1 * j)
                ends.append((Q[-1], ph))
    if leaf:
        C = np.array([e[0] for e in ends])
        # drop clumps that sit on top of each other, then plug the largest holes of the crown shell
        keep = []
        for i in r.permutation(len(C)):
            if all(np.linalg.norm((C[i] - C[k]) * [1, 1, 1.2]) > cR * .78 for k in keep): keep.append(i)
        pts = [C[i] for i in keep]
        for _ in range(extra):
            cand = crown + unit(r.normal(0, 1, (200, 3))) * rad * r.uniform(.45, .84, (200, 1))
            cand = cand[cand[:, 2] > H * .36]
            d = np.array([min(np.linalg.norm(c - q) for q in pts) for c in cand])
            c = cand[d.argmax()]
            if d.max() < cR * 1.1: break
            near = C[np.linalg.norm(C - c, axis=1).argmin()]
            limb(np.array([near, (near + c) / 2 + r.normal(0, .12, 3), c]), twig * 1.2, twig * .5, 3, r.random())
            pts.append(c)
        for c in pts:
            k = r.uniform(.82, 1.18)
            clump(m, r, "leaf_" + leaf, c, cR * k, max(5, int(nc * k * k)), cs * r.uniform(.92, 1.08), crown, sway, ao, droop_leaf, asp, squash)
        print(name, "clumps", len(pts))
    o = m.obj(name)
    out = [o]
    if collide: out.append(cyl_col(name, r0 * 1.02, th, at_heights(Pt, [0, th * .5, th])))
    export(out, "vegetation", name)


def at_heights(P, zs):
    return np.array([[np.interp(z, P[:, 2], P[:, 0]), np.interp(z, P[:, 2], P[:, 1]), z] for z in zs])


def oak(n):
    return dict(
        oak_a=lambda: broadleaf("oak_a", 101, H=12.2, th=3.7, r0=.62, fork=.62, prim=8, plen=4.9, el=(.22, .95), sec=4, slen=2.9, leaf="oak_leaves", cs=1.6, cR=1.25, nc=15,
                                crown_r=6.4, bark="sv_bark_oak", wob=.17, up=.55, extra=40),
        oak_b=lambda: broadleaf("oak_b", 137, H=9.6, th=2.9, r0=.52, fork=.6, prim=7, plen=4.1, el=(.12, .85), sec=4, slen=2.5, leaf="oak_leaves", cs=1.5, cR=1.12, nc=15,
                                crown_r=5.6, bark="sv_bark_oak", wob=.2, up=.45, extra=34, lean=.12, gnarl=.08),
        oak_c=lambda: broadleaf("oak_c", 171, H=13.8, th=5.0, r0=.6, fork=.55, prim=9, plen=4.7, el=(.25, 1.05), sec=4, slen=2.7, leaf="oak_leaves", cs=1.6, cR=1.25, nc=15,
                                crown_r=5.9, bark="sv_bark_oak", wob=.15, up=.65, extra=42),
    )[n]()


def birch(name, seed, H, r0, r_c):
    """Slim excurrent tree: one leader, fine branches that rise then weep, small airy clumps."""
    r = np.random.default_rng(seed); m = Mesh()
    crown = np.array([0, 0, H * .62]); rad = np.array([r_c, r_c, H * .42])
    sway = lambda p: float(np.clip(.3 * (p[2] / H) ** 2 + .3 * (np.hypot(p[0], p[1]) / r_c) ** 1.4, 0, .58))
    ao = crown_ao(crown, rad, .45)
    Pt = path(r, [0, 0, -.3], [r.normal(0, .08), r.normal(0, .08), 1], H * .95, 12, .055, .5)
    trunk(m, r, "sv_bark_birch", resample(Pt, .28), r0, .035, 11, sway, .7, .4, .035, 5, .85)
    n = 34
    for i in range(n):
        f = i / (n - 1); t = .27 + .69 * f
        p, _ = at(Pt, t)
        L = r_c * (1.12 * np.sin(np.pi * min(1, .24 + .72 * f)) ** .8 + .1) * r.uniform(.8, 1.12)
        ph = r.random()
        P = path(r, p, sph(i * 2.39996 + r.normal(0, .25), .45 + .55 * f), L, 5, .1, .3, 1.15 - .5 * f)
        ra = max(.018, r0 * .3 * (1 - t) + .014)
        tube(m, "sv_bark_birch", P, np.linspace(ra, .012, 6), 5, sway, ph, .85)
        for u in np.linspace(.36, 1, 3 if L > 1.2 else 2):
            q, d = at(P, min(u, .999))
            c = q + r.normal(0, .16, 3) - Z * .12
            k = r.uniform(.8, 1.15) * (.8 + .2 * np.sin(np.pi * f))
            clump(m, r, "leaf_birch_leaves", c, .55 * k, 7, .98 * k, crown, sway, ao, .75, 1.25, 1.1, .1)
    clump(m, r, "leaf_birch_leaves", Pt[-1] + Z * .1, .45, 7, .95, crown, sway, ao, .1, 1.1)
    export([m.obj(name), cyl_col(name, r0 * 1.05, 3, at_heights(Pt, [0, 1.5, 3]))], "vegetation", name)


def pine(name, seed, H, r0, r_c, bare, sweep=.0, ragged=.12, whorl=.56):
    """Spruce-like conifer: whorls of boughs, each a spine with a roof of overlapping sprays."""
    r = np.random.default_rng(seed); m = Mesh()
    sway = lambda p: float(np.clip(.28 * (p[2] / H) ** 2 + .3 * (np.hypot(p[0], p[1]) / r_c) ** 1.4, 0, .58))
    Pt = path(r, [0, 0, -.3], [r.normal(0, .03), r.normal(0, .03), 1], H * .985 + .3, 12, .022, .4)
    trunk(m, r, "sv_bark_pine", resample(Pt, max(.3, r0 * 1.4)), r0, .03, 12, sway, .8, r0 * 2, .035, 6, .92)
    z, k = H * bare, 0
    while z < H * .975:
        f = (z / H - bare) / (1 - bare)
        env = r_c * ((1 - f) ** .95) * smooth(-.22, .12, f) + .16
        nb = int(np.clip(3 + env * 1.75, 4, 8))
        a0 = r.random() * TAU
        axis = at_heights(Pt, [z])[0]
        for i in range(nb):
            L = env * r.uniform(.8, 1.12) * (1 + ragged * r.normal())
            az = a0 + i / nb * TAU + r.normal(0, .16)
            e = -.22 + .85 * f ** 1.4 + r.normal(0, .07) - sweep
            ph = r.random(); p = axis + [0, 0, r.uniform(-.2, .2)]
            P = path(r, p, sph(az, e), L, 4, .035, .32, .12)
            if L > .8: tube(m, "sv_bark_pine", P, np.linspace(.018 + .017 * L, .008, 5), 3, sway, ph, .6, cap=False)
            out = unit([np.cos(az), np.sin(az), 0])
            cc = axis + [0, 0, -.4]
            nr = max(1, int(round(L / .72)))
            for j in range(nr):                                 # sprays from the outer end inwards
                u = 1 - (j + .25) / (nr + .35)
                q, d = at(P, max(u - .26 / max(L, .5), .02))
                s = (.5 + .75 * min(L, 1) + .18 * min(max(L - 1, 0), 1.6)) * (1.05 - .16 * j) * r.uniform(.88, 1.12)
                side = np.cross(d, Z)
                aof = lambda V, uu=u: np.clip(.34 + .66 * smooth(.12, 1.0, np.hypot(*(V[..., :2] - axis[:2]).transpose(2, 0, 1)) / max(env, .5)), 0, 1)
                pairs = ((0, .12), (-.62, -.55), (.62, .55)) if L > .75 else ((0, .3), (.5, -.6))
                for yaw, roll in pairs:
                    if yaw and j == 0 and L > 1.4: yaw *= .75
                    yaw += r.normal(0, .12); roll += r.normal(0, .14)
                    w = unit(d * np.cos(yaw) + side * np.sin(yaw) - Z * (.10 + .12 * abs(yaw)))
                    nn = unit(Z * np.cos(roll) + side * np.sin(roll) + d * .25)
                    card(m, "leaf_pine_branch", q - w * .12 * s, w, nn, s * 1.0, s * 1.1, axis - Z * 1.2, cc - Z * .5, sway(q), ph, aof, fold=.17, droop=.17, flip=r.random() < .5, sway1=.36)
        z += whorl * r.uniform(.85, 1.15) * (1 - .6 * f ** 1.5); k += 1
    tip = Pt[-1]                                                # leader
    for i in range(3):
        a = i * TAU / 3 + .4
        card(m, "leaf_pine_branch", tip - Z * .75, unit([np.cos(a) * .1, np.sin(a) * .1, 1]), sph(a, .1), .42, 1.3, tip - Z, tip - Z * 2, .5, .5, 1., fold=.1, droop=.02)
    export([m.obj(name), cyl_col(name, r0 * 1.05, 3.5, at_heights(Pt, [0, 1.7, 3.5]))], "vegetation", name)


def willow():
    r = np.random.default_rng(55); m = Mesh(); H, r_c = 9.6, 5.4
    crown = np.array([0, 0, H * .58]); rad = np.array([r_c, r_c, H * .46])
    sway = lambda p: float(np.clip(.2 * (p[2] / H) ** 2 + .22 * (np.hypot(p[0], p[1]) / r_c) ** 1.4, 0, .45))
    ao = crown_ao(crown, rad, .42)
    Pt = path(r, [0, 0, -.35], [.08, -.05, 1], 3.35, 7, .05, .3)
    trunk(m, r, "sv_bark_oak__e6dcc4", resample(Pt, .7), .56, .42, 16, sway, 1.2, 1.1, .08, 6)
    pts = []
    for i in range(10):
        f = i / 9; ph = r.random()
        p, _ = at(Pt, .72 + .27 * f)
        P = path(r, p, sph(i * 2.39996 + r.normal(0, .2), .62 + .75 * f), 5.6 * r.uniform(.88, 1.08), 8, .1, .5, 1.75 - .5 * f)
        tube(m, "sv_bark_oak__e6dcc4", P, np.linspace(.24 - .08 * f, .03, 9), 7, sway, ph, .75)
        for t in np.linspace(.42, 1, 6): pts.append((*at(P, min(t, .999)), ph))
        for j in range(5):
            q, d = at(P, .32 + .13 * j)
            w = unit(np.cross(d, Z) * (1 if j % 2 else -1) * r.uniform(.8, 1.2) + d * .6 + Z * .3)
            S = path(r, q, w, r.uniform(1.7, 2.8), 5, .12, .3, 1.7)
            tube(m, "sv_bark_oak__e6dcc4", S, np.linspace(.07, .015, 6), 4, sway, ph + .1 * j, .75, cap=False)
            for t in np.linspace(.35, 1, 3): pts.append((*at(S, min(t, .999)), ph + .1 * j))
    for p, d, ph in pts:                                        # curtains
        out = unit((p - crown) * [1, 1, 0] + r.normal(0, .3, 3) * [1, 1, 0] + 1e-6)
        edge = min(1, np.hypot(*p[:2]) / r_c)
        for k in range(2 if edge > .75 else 1):
            yaw = r.normal(0, .55); n = unit(out * np.cos(yaw) + np.cross(Z, out) * np.sin(yaw) + Z * .1)
            h = min((2.0 + 1.7 * edge) * r.uniform(.6, 1.2), p[2] - r.uniform(.4, 1.3)); w = r.uniform(1.6, 2.2)
            if h < .8: continue
            rows = 4
            top = p + r.normal(0, .18, 3) + Z * .1
            side = np.cross(n, Z); side = unit(side)
            G, UV, C = np.zeros((rows, 3, 3)), np.zeros((rows, 3, 2)), np.zeros((rows, 3, 3))
            sw = sway(p); u0, u1 = ((0, 1), (1, 0))[k]
            for a in range(rows):
                t = a / (rows - 1)
                for b, x in enumerate((-1, 0, 1)):
                    G[a, b] = top + side * x * w / 2 * (.22 + .85 * t ** .6) - Z * (h * t + (.1 - .3 * t) * w * x * x) + n * (.34 * np.sqrt(t) * (1 if k else .5) - .14 * x * x * w) + side * .1 * np.sin(t * 3 + ph * 9)
                    UV[a, b] = (u0 + (u1 - u0) * (x + 1) / 2, 1 - t); C[a, b] = (sw + (1 - sw) * t, ph % 1, 1)
            C[..., 2] = ao(G)
            m.grid("leaf_willow_strands", G[::-1], unit(unit(G[::-1] - crown) + n * .45 + Z * .25), UV[::-1], C[::-1])
    lob = r.random(3) * TAU
    for i in range(96):                                         # dome: every tuft arches out a little, then weeps straight down
        az = i * 2.39996; e = 1.45 - 1.5 * (i / 95) ** .8 + r.normal(0, .08); o = np.array([np.cos(az), np.sin(az), 0]); s = np.array([-o[1], o[0], 0])
        lump = 1 + .07 * np.sin(2 * az + lob[0]) + .07 * np.sin(3 * az + lob[1]) + .05 * np.sin(5 * az + lob[2])
        c = crown + sph(az, e) * rad * [1, 1, .84] * lump * r.uniform(.62, .84)
        h, hw, reach = r.uniform(1.5, 2.9), r.uniform(.75, 1.1), r.uniform(.5, 1.15); ph = r.random(); rows = 5
        yaw = r.normal(0, .5); s2 = s * np.cos(yaw) + o * np.sin(yaw)
        G, UV, C = np.zeros((rows, 3, 3)), np.zeros((rows, 3, 2)), np.zeros((rows, 3, 3))
        for a in range(rows):
            t = a / (rows - 1)
            for b, x in enumerate((-1, 0, 1)):
                G[a, b] = c + o * reach * (1 - np.exp(-3 * t)) * (1 - .2 * x * x) + s2 * x * hw * (.2 + .85 * t ** .6) + Z * (.22 * np.sin(np.pi * min(1, 2.4 * t)) - h * t ** 1.45 - .1 * x * x)
                UV[a, b] = ((x + 1) / 2, 1 - t); C[a, b] = (.3 + .6 * t, ph, 1)
        C[..., 2] = ao(G)
        m.grid("leaf_willow_strands", G[::-1], unit(unit(G[::-1] - crown) + o * .3 + Z * .35), UV[::-1], C[::-1])
    export([m.obj("willow_a"), cyl_col("willow_a", .56, 3, at_heights(Pt, [0, 1.5, 3]))], "vegetation", "willow_a")


ALL = dict(
    oak_a=lambda: oak("oak_a"), oak_b=lambda: oak("oak_b"), oak_c=lambda: oak("oak_c"),
    birch_a=lambda: birch("birch_a", 21, 12.4, .17, 2.3), birch_b=lambda: birch("birch_b", 34, 9.6, .13, 1.8),
    pine_a=lambda: pine("pine_a", 41, 14.5, .3, 2.9, .135), pine_b=lambda: pine("pine_b", 42, 18, .37, 3.2, .17, .05, .16),
    pine_c=lambda: pine("pine_c", 43, 10.4, .22, 2.4, .13, -.05, .1, .5),
    willow_a=willow,
    apple_blossom_a=lambda: broadleaf("apple_blossom_a", 61, H=5.4, th=1.55, r0=.21, fork=.6, prim=7, plen=2.15, el=(.3, 1.0), sec=3, slen=1.35, leaf="blossom", cs=1.05, cR=.68, nc=14,
                                      crown_r=2.7, bark="sv_bark_oak__d8ccc0", wob=.2, up=.55, extra=8, lean=.12, gnarl=.08, lo=.55, twig=.016, sides=12),
    dead_tree_a=lambda: broadleaf("dead_tree_a", 77, H=9.5, th=3.6, r0=.5, fork=.5, prim=7, plen=3.7, el=(.25, 1.1), sec=4, slen=2.0, leaf=None, cs=0, cR=0, nc=0, crown_r=4.4,
                                  bark="sv_bark_oak__d6d2ca", wob=.24, up=.5, tert=2, twig=.022, gnarl=.1, amount=1.6, lo=.7),
    sapling_a=lambda: broadleaf("sapling_a", 83, H=2.9, th=1.15, r0=.035, fork=.45, prim=7, plen=.95, el=(.45, 1.1), sec=2, slen=.5, leaf="oak_leaves", cs=.5, cR=.29, nc=8, crown_r=.95, extra=14,
                                bark="sv_bark_oak", wob=.1, up=.6, lo=.55, twig=.007, sides=6, amount=.3, collide=False),
)
if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    names, full = wanted(ALL)
    for n in names: ALL[n]()
    if full: save_blend("veg_trees")
