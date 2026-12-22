"""Props -> assets/models/props. bl -b -P prop_props.py [-- name ...]. Part functions are reused by the stable interior."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bld_lib import *
S_, C_ = math.sin, math.cos
GREEN = 'plain_5f7440_r85_m0'; GREEN2 = 'plain_7c8c50_r85_m0'

# ------------------------------------------------ helpers
def boards(b, x0, x1, y, z, d, t, m, n, gap=.006, bev=.007, jit=.004, ends=True):
    """row of n vertical boards filling x0..x1 (d = height); ends=False when the ends are hidden"""
    w = (x1 - x0) / n
    for i in range(n): b.box((x0 + w * (i + .5), y + b.r.uniform(-jit, jit), z), (w - gap, t, d), m, bev, 'z', faces='xXyYzZ' if ends else 'xXyY')
def rails(b, x, y, z0, z1, L, t, m, n, gap=.008, bev=.008, ends=True):
    h = (z1 - z0) / n
    for i in range(n): b.box((x, y + b.r.uniform(-.002, .002), z0 + h * (i + .5)), (L, t, h - gap), m, bev, 'x', faces='xXyYzZ' if ends else 'yYzZ')
def nails(b, pts, r=.008, m=IRON, ax='y-'):
    for p in pts: b.box(p, (r * 2,) * 3, m, r * .5)
def leaf(b, p, a, tilt, L, m, w=.4):
    """single diamond leaf, faces up"""
    d = V(C_(a) * C_(tilt), S_(a) * C_(tilt), S_(tilt)); x = V(-S_(a), C_(a), 0) * L * w / 2; p = np.asarray(p, float); mid = p + d * L * .5 + V(0, 0, L * .06)
    b.poly([p, mid - x, p + d * L, mid + x], [[0, 1, 2], [0, 2, 3]], m)
    b.poly([p, mid - x, p + d * L, mid + x], [[2, 1, 0], [3, 2, 0]], m)
def flower(b, p, r, m, n=5, mc='plain_e8c25a_r80_m0'):
    p = np.asarray(p, float); a0 = b.r.random() * 6; tx, ty = b.r.uniform(-.5, .5), b.r.uniform(-.5, .5); v = [p]; f = []
    for k in range(n * 2): a = a0 + TAU * k / (n * 2); q = r * (1 if k % 2 else .45); e = V(q * C_(a), q * S_(a), 0); e[2] = .28 * q + tx * e[0] + ty * e[1]; v.append(p + e)
    for k in range(n * 2): f.append([0, k + 1, (k + 1) % (n * 2) + 1])
    b.poly(v, f, m); b.poly(v, [q[::-1] for q in f], m); b.ball(p + V(0, 0, r * .12), r * .24, mc, 5, 3)
def leafy(b, c, d, n, mats, L=.09, core=True, rough=.18):
    """trimmed-foliage blob: lumpy core with outward leaves"""
    c, d = np.asarray(c, float), np.asarray(d, float)
    if core: b.rock(c, d * .84, 'plain_4c5e36_r92_m0', 2, rough)
    for _ in range(int(n * (2.2 if core else 1))):
        q = unit([b.r.gauss(0, 1) for _ in range(3)]); e = np.sign(q) * np.abs(q) ** .62; e = e / max(abs(e)) * .5 * .5 + q * .25; p = c + e * d * b.r.uniform(.93, 1.06)
        if q[2] < -.6: continue
        nrm = unit(q + V(*[b.r.uniform(-.45, .45) for _ in range(3)])); u = unit(np.cross(nrm, V(b.r.uniform(-1, 1), b.r.uniform(-1, 1), .3))); w = np.cross(nrm, u); l = L * b.r.uniform(.7, 1.3)
        b.poly([p - u * l * .5, p - w * l * .28 + nrm * l * .10, p + u * l * .5, p + w * l * .28 + nrm * l * .10], [[0, 1, 2, 3]], b.r.choice(mats))
def straws(b, x0, x1, y0, y1, z, n, m=STRAW, fz=None):
    for _ in range(round(n * b.q)):
        x, y, a, L = b.r.uniform(x0, x1), b.r.uniform(y0, y1), b.r.uniform(0, 6.28), b.r.uniform(.08, .22); d = V(C_(a), S_(a), 0) * L / 2; w = V(-S_(a), C_(a), 0) * .0035; zz = (fz(x, y) if fz else z) + .006
        p = V(x, y, zz); k = V(0, 0, b.r.uniform(.004, .03)); b.poly([p - d - w, p - d + w, p + w + k * .7, p - w + k * .7, p + d + w + k, p + d - w + k], [[0, 3, 2, 1], [3, 5, 4, 2]], m)
def wheel(b, c, r, m=BEAM, spokes=10, w=.055, axis='x', hub=.075, tyre=IRON):
    with b.push(c, rz=0 if axis == 'x' else math.pi / 2):
        ring = lambda q, n=24: [(0, q * C_(TAU * i / n), q * S_(TAU * i / n)) for i in range(n)]
        b.sweep(ring(r - .045), .07, w, m, up=(1, 0, 0), closed=True, bev=.008); b.sweep(ring(r - .005), .012, w + .008, tyre, up=(1, 0, 0), closed=True, bev=.003)
        for i in range(spokes): a = TAU * i / spokes; b.sweep([(0, hub * .8 * C_(a), hub * .8 * S_(a)), (0, (r - .07) * C_(a), (r - .07) * S_(a))], .032, .026, m, up=(1, 0, 0), bev=.008)
        b.lathe([(0, -.10), (.035, -.10), (.045, -.085), (hub, -.05), (hub, .05), (.045, .085), (.035, .10), (0, .10)], m, axis='x', seg=12); b.lathe([(0, -.125), (.03, -.12), (.034, -.095)], BRASS, axis='x', seg=10); b.lathe([(.034, .095), (.03, .12), (0, .125)], BRASS, axis='x', seg=10)

# ------------------------------------------------ stable kit
def bucket(b, m='sv_painted_white__8fa08a', fill=None, r=.155, h=.30, handle_up=True):
    N = round(16 * b.q)
    b.lathe([(0, .012), (r * .78, .012), (r * .78, 0), (r * .80, 0), (r, h), (r - .012, h), (r * .80 - .012, .03), (0, .03)], m, seg=16)
    for z in (.07, h - .05): q = r * (.80 + .20 * z / h); b.lathe([(q + .001, z - .014), (q + .007, z - .012), (q + .007, z + .012), (q + .001, z + .014)], IRON, seg=16)
    b.tube([(r * 1.0 * C_(TAU * k / 16), r * S_(TAU * k / 16), h) for k in np.arange(N) * 16 / N], .008, IRON, 5, closed=True)
    H = .20 if handle_up else .05; b.tube([(r * C_(a), 0 if handle_up else -r * .92 * S_(a), h - .02 + H * S_(a)) for a in np.linspace(0, math.pi, N // 2 + 3)], .006, IRON, 5)
    if handle_up: b.cyl((-.05, 0, h - .02 + H), (.05, 0, h - .02 + H), .013, BEAM_L, 8)
    if fill: b.lathe([(r * .96, h * .86), (0, h * .87)], fill, seg=16)
def bucket_a(b): bucket(b)
def hay_bale(b, col=True):
    with b.push((0, 0, .23)):
        r = b.r; nx, nz = 9, 4; L, W, H = 1.0, .48, .46
        b.box((0, 0, 0), (L, W, H), HAY, .045, 'z')
        for x in (-.24, .24):
            for sg in (1,): b.sweep([(x, -W / 2 - .003, -H / 2 + .02), (x, -W / 2 - .003, H / 2 - .02), (x, -W / 2 + .03, H / 2 + .003), (x, W / 2 - .03, H / 2 + .003), (x, W / 2 + .003, H / 2 - .02), (x, W / 2 + .003, -H / 2 + .02), (x, W / 2 - .03, -H / 2 - .002), (x, -W / 2 + .03, -H / 2 - .002)], .012, .010, 'plain_c0563a_r80_m0', up=(1, 0, 0), closed=True, bev=.003)
        for _ in range(round(110 * b.q ** 3)):       # loose stalks breaking the silhouette
            f = r.choice([(0, 0, 1), (0, 0, 1), (0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0)]); n = V(*f); t = V(r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)); t = unit(t - n * (t @ n)); p = V(r.uniform(-1, 1) * L / 2, r.uniform(-1, 1) * W / 2, r.uniform(-1, 1) * H / 2) * .97
            for i in range(3):
                if f[i]: p[i] = f[i] * (L, W, H)[i] / 2
            w = np.cross(n, t) * .004; l = r.uniform(.05, .13); q = p + t * l + n * r.uniform(.008, .05); b.poly([p - w, p + w, q + w * .5, q - w * .5], [[0, 1, 2, 3], [3, 2, 1, 0]], STRAW)
    if col: b.cbox((0, 0, .23), (1.0, .48, .46))
def hay_round(b):
    with b.push((0, 0, .62)):
        b.lathe([(0, -.60), (.18, -.605), (.20, -.59), (.40, -.60), (.42, -.585), (.57, -.585), (.62, -.54), (.635, -.3), (.63, 0), (.635, .3), (.62, .54), (.57, .585), (.42, .585), (.40, .60), (.20, .59), (.18, .605), (0, .60)], HAY, seg=26, axis='x', smooth=50)
        for x in (-.4, -.14, .12, .4): b.tube([(x, .638 * C_(TAU * k / 26), .638 * S_(TAU * k / 26)) for k in range(26)], .007, ROPE, 4, closed=True)
        for sg in (-1, 1): b.tube([(sg * .598, (.1 + .021 * k) * C_(k * .55), (.1 + .021 * k) * S_(k * .55)) for k in range(22)], .012, STRAW, 4)
        r = b.r
        for _ in range(110):
            a = r.uniform(0, TAU); x = r.uniform(-.55, .55); n = V(0, C_(a), S_(a)); t = unit(V(r.uniform(-1, 1), -S_(a) * r.uniform(-1, 1), C_(a) * r.uniform(-1, 1))); p = V(x, 0, 0) + n * .63; w = unit(np.cross(n, t)) * .004; q = p + t * r.uniform(.06, .14) + n * r.uniform(.01, .05); b.poly([p - w, p + w, q + w * .5, q - w * .5], [[0, 1, 2, 3], [3, 2, 1, 0]], STRAW)
    straws(b, -.8, .8, -.8, .8, .0, 40); b.cbox((0, 0, .6), (1.18, .95, 1.2))
def barrel(b, col=True, lid=True, m=BEAM):
    pr = [(.24, 0), (.275, .16), (.295, .36), (.30, .45), (.295, .54), (.275, .74), (.24, .9)]; n = round(16 * b.q)
    for k in range(n):       # real staves
        a0, a1 = TAU * k / n + .008, TAU * (k + 1) / n - .008; am = (a0 + a1) / 2; v = []; dr = b.r.uniform(-.003, .003)
        for rr, z in pr: v += [((rr + dr) * C_(a0), (rr + dr) * S_(a0), z), ((rr + dr + .006) * C_(am), (rr + dr + .006) * S_(am), z), ((rr + dr) * C_(a1), (rr + dr) * S_(a1), z)]
        b.poly(v, [[j * 3 + i, j * 3 + i + 1, j * 3 + i + 4, j * 3 + i + 3] for j in range(6) for i in range(2)], b.r.choice([m, m, BEAM_L, BEAM_D]), smooth=40)
    b.lathe([(.236, .001), (.27, .16), (.29, .36), (.295, .45), (.29, .54), (.27, .74), (.236, .899)], DARK, seg=16)
    for z, r in ((.04, .252), (.20, .284), (.70, .284), (.86, .252)): b.lathe([(r, z - .022), (r + .013, z - .02), (r + .013, z + .02), (r, z + .022)], IRON, seg=round(2 * n / b.q))       # hoop vertices line up with stave edges and crowns
    if lid:
        b.lathe([(.243, .885), (.243, .9), (.218, .9), (.218, .872), (0, .872)], m, seg=16)
        for i in range(5): y = -.176 + .088 * i; b.box((0, y, .875), (2 * math.sqrt(max(.214 ** 2 - max(abs(y - .04), abs(y + .04)) ** 2, .002)), .084, .02), BEAM_L, .004, 'x')
    if col: b.ccyl((0, 0, 0), .28, .9)
def crate(b, w=.62, d=.46, h=.42, col=True, bev=.006):
    for z in np.linspace(.09, h - .06, 3):
        for sg in (-1, 1): b.box((0, sg * (d / 2 - .01), z), (w, .02, .105), 'sv_beam__f4dcb4', bev, 'x'); b.box((sg * (w / 2 - .01), 0, z), (.02, d - .042, .105), 'sv_beam__f4dcb4', bev, 'y')
    for x in (-1, 1):
        for y in (-1, 1): b.box((x * (w / 2 - .045), y * (d / 2 - .045), h / 2 + .01), (.045, .045, h), BEAM, bev)
    for i in range(5): b.box((0, -d / 2 + d * (i + .5) / 5, .035), (w - .04, d / 5 - .01, .018), 'sv_beam__f4dcb4', 0, 'x')
    if col: b.cbox((0, 0, h / 2), (w, d, h))
def saddle(b, m=LEATHER, pad='sv_fabric_canvas__7f93ab'):
    """saddle draped over a pole running along x at the origin (pommel toward -x)"""
    def surf(off, k, z0=0):
        def f(u, v):
            q = (v * 2 - 1); L = (.20 + .30 * math.exp(-((u - .42) / .27) ** 4)) * k; d = abs(q) * L; x = (u - .5) * .52 * (1.0 + (k - 1) * .6); up = .085 * max(0, 1 - u * 4) ** 1.5 + .12 * max(0, (u - .62) / .38) ** 1.6 + .02; r = .105 + off; a = min(d / r, 1.25)
            y = r * S_(a); z = r * C_(a) + up * math.exp(-(d / .13) ** 2)
            if d > 1.25 * r: e = d - 1.25 * r; y += e * .40; z -= e * .92
            return (x, math.copysign(y, q), z + z0)
        return f
    b.grid(surf(.0, 1.12), 8, 16, pad, two=True); b.grid(surf(.022, 1), 12, 18, m); b.grid(surf(.012, 1), 12, 18, m, flip=True)
    for sg in (-1, 1): b.sweep([(-.03, sg * .17, .06), (-.04, sg * .215, -.06), (-.045, sg * .265, -.18), (-.045, sg * .30, -.27)], .008, .035, 'plain_54301b_r55_m0', up=(1, 0, 0), bev=.002); b.tube([(-.045 + .055 * C_(a), sg * .305, -.33 + .06 * S_(a)) for a in np.arange(10) * TAU / 10], .007, 'plain_b9bcc0_r35_m90', 5, closed=True)
def saddle_rack(b):
    for x in (-.34, .34):
        b.beam((x, -.24, 0), (x, -.03, 1.0), .055, .055, BEAM, .008, up=(1, 0, 0)); b.beam((x, .24, 0), (x, .03, 1.0), .055, .055, BEAM, .008, up=(1, 0, 0)); b.box((x, 0, .34), (.035, .36, .06), BEAM_L, .008)
        for y in (-1, 1): b.box((x, y * .235, .02), (.075, .09, .04), IRON, .008)
    b.box((0, 0, .34), (.70, .05, .06), BEAM_L, .008, 'x'); b.box((0, 0, .98), (.98, .12, .06), BEAM_L, .015, 'x')
    for y in (-.05, .05): b.box((0, y * 1.6, .375), (.72, .07, .018), BEAM_L, .005, 'x')
    with b.push((0, 0, .925)): saddle(b)
    b.cbox((0, 0, .6), (.9, .5, 1.2))
def tack_box(b, col=True):
    w, d, h = .85, .46, .44; b.box((0, 0, .03), (w + .03, d + .03, .06), BEAM_D, .008)
    rails(b, 0, -d / 2 + .012, .06, h, w, .024, SAGE, 3); rails(b, 0, d / 2 - .012, .06, h, w, .024, SAGE, 3)
    for sg in (-1, 1):
        with b.push((sg * (w / 2 - .012), 0, 0), rz=math.pi / 2): rails(b, 0, 0, .06, h, d - .05, .024, SAGE, 3)
        b.tube([(sg * (w / 2 + .005), -.09, .30), (sg * (w / 2 + .035), -.08, .285), (sg * (w / 2 + .035), .08, .285), (sg * (w / 2 + .005), .09, .30)], .009, ROPE, 6)
        for y in (-1, 1): b.box((sg * (w / 2 - .02), y * (d / 2 - .02), .25), (.055, .055, .39), IRON, .006)
        b.box((sg * .25, -d / 2 - .002, .40), (.04, .01, .12), BRASS, .003); b.box((sg * .25, 0, h + .062), (.045, d + .05, .008), IRON, .002)
    b.box((0, 0, h + .03), (w + .04, d + .04, .055), 'sv_beam__f4dcb4', .014, 'x'); b.star((0, -d / 2 - .001, .25), .075, BRASS, t=.012)
    if col: b.cbox((0, 0, .25), (w, d, .5))
def stick(b, L, m=BEAM_L, r=.014): b.tube([(0, 0, z) for z in np.linspace(0, L, 3)], [r, r * 1.1, r], m, 8)
def muck_fork(b):
    """leaning tool, tines at the bottom, standing along z"""
    with b.push((0, 0, .32)): stick(b, 1.15); b.box((0, 0, 1.16), (.12, .03, .03), BEAM_L, .01); b.lathe([(.016, -.02), (.02, 0), (.018, .12), (.015, .13)], IRON, seg=8)
    b.sweep([(-.13, 0, .27), (0, 0, .315), (.13, 0, .27)], .02, .022, IRON, up=(0, 0, 1), bev=.004)
    for i in range(9): x = -.13 + .26 * i / 8; b.tube([(x, 0, .285 - .1 * abs(x)), (x, -.015, .16), (x, -.05, .0)], [.006, .006, .003], IRON, 5)
def broom(b):
    with b.push((0, 0, .26)): stick(b, 1.15, r=.013)
    b.lathe([(.0, .22), (.028, .22), (.03, .30), (.014, .34)], IRON, seg=8)
    for i in range(round(46 * b.q)):
        a = b.r.uniform(0, TAU); q = math.sqrt(b.r.random()); d = V(C_(a) * 1.5, S_(a) * .55, 0) * q; b.tube([d * .018 + V(0, 0, .26), d * .05 + V(0, 0, .14), d * .085 + V(0, 0, b.r.uniform(0, .02))], [.006, .007, .004], b.r.choice(['plain_b08a4e_r90_m0', 'plain_9a7540_r90_m0', 'plain_c49c5c_r90_m0']), 4, caps=False)
    for z in (.20, .16): b.tube([(.052 * C_(a) * (1.25 - z), .024 * S_(a), z) for a in np.arange(12) * TAU / 12], .004, 'plain_8a3f2c_r80_m0', 4, closed=True)
def grooming_kit(b):
    w, d = .42, .24; b.box((0, 0, .012), (w, d, .02), BEAM, .005, 'x')
    for sg in (-1, 1): b.box((0, sg * (d / 2 - .008), .075), (w, .016, .12), SAGE, .005, 'x'); b.prism([(-d / 2 + .02, 0), (d / 2 - .02, 0), (d / 2 - .02, .12), (.03, .25), (-.03, .25), (-d / 2 + .02, .12)], .018, SAGE, 'yz', at=sg * (w / 2 - .009), bev=.004) 
    b.cyl((-w / 2 - .01, 0, .225), (w / 2 + .01, 0, .225), .014, BEAM_L, 8)
    for x, m, z in ((-.12, BEAM_L, .13), (.0, 'plain_7a4b2c_r60_m0', .125)):     # brushes
        with b.push((x, -.05, z), rz=.2 + x, rx=.25): b.box((0, 0, .012), (.10, .055, .026), m, .010); b.box((0, 0, -.018), (.088, .046, .036), 'plain_3b2c22_r95_m0', .004)
    with b.push((.12, -.03, .13), rx=.6): b.lathe([(.03, -.01), (.042, -.01), (.042, .01), (.03, .01)], IRON, seg=14); b.lathe([(.016, -.01), (.024, -.01), (.024, .01), (.016, .01)], IRON, seg=12)
    with b.push((-.1, .06, .10)): b.lathe([(0, 0), (.035, 0), (.035, .09), (.012, .11), (.012, .135), (0, .135)], 'plain_a9743a_r30_m0', seg=10)
    b.box((.06, .06, .12), (.15, .06, .09), 'sv_fabric_canvas__a99bc4', .02)
def apple(b, p, r=.036, m=None):
    m = m or b.r.choice(['plain_b8352b_r45_m0', 'plain_c4502f_r45_m0', 'plain_a62c2a_r45_m0', 'plain_c9a03e_r45_m0'])
    with b.push(p, rz=b.r.uniform(0, 6), rx=b.r.uniform(-.7, .7)): b.lathe([(0, -.80 * r), (.5 * r, -.92 * r), (.92 * r, -.35 * r), (r, .15 * r), (.72 * r, .80 * r), (.3 * r, .88 * r), (0, .62 * r)], m, seg=7, smooth=80); b.cyl((0, 0, .6 * r), (.2 * r, 0, 1.25 * r), .07 * r, 'plain_4a3320_r90_m0', 3)
def basket(b, r=.2, h=.17):
    n = 2 * round(10 * b.q)
    for j in range(5):
        z = .015 + h * j / 5; q = r * (.78 + .22 * (j / 4)); b.tube([((q + (.007 if (k + j) % 2 else -.004)) * C_(TAU * k / n), (q + (.007 if (k + j) % 2 else -.004)) * S_(TAU * k / n), z + h / 10) for k in range(n)], h / 10.2, 'plain_b98d54_r85_m0' if j % 2 else 'plain_a67b45_r85_m0', 5, closed=True)
    b.lathe([(r * .7, .02), (0, .02)], 'plain_8a6436_r90_m0', seg=12); b.tube([(r * 1.0 * C_(TAU * k / 24), r * S_(TAU * k / 24), h + .02) for k in range(24)], .016, 'plain_c79c62_r85_m0', 6, closed=True)
    b.tube([(r * C_(a), 0, h + .01 + r * 1.05 * S_(a)) for a in np.linspace(0, math.pi, 13)], .012, 'plain_b98d54_r85_m0', 6)
def apple_basket(b):
    basket(b)
    for i in range(26 if b.q == 1 else 14): a = i * 2.4; q = .036 * math.sqrt(i) * .88; apple(b, (q * C_(a), q * S_(a), .17 + .045 * (1 - (q / .17) ** 2) + b.r.uniform(-.008, .008)))
def carrot(b, p, a, L=.2, top=5):
    with b.push(p, rz=a, ry=math.pi / 2 + .06):
        b.lathe([(0, 0), (.006, .02), (.013, L * .45), (.019, L * .85), (.017, L * .97), (0, L)], b.r.choice(['plain_d9772e_r60_m0', 'plain_cc6a28_r60_m0', 'plain_e08a3c_r60_m0']), seg=7, smooth=70)
        for i in range(top): t = i * 1.3; b.tube([(0, 0, L), (.02 * C_(t), .02 * S_(t), L + .06), (.05 * C_(t), .05 * S_(t), L + .13 + .02 * (i % 2))], [.004, .003, .002], GREEN, 4, caps=False); [leaf(b, (.02 * k * C_(t), .02 * k * S_(t), L + .035 * k + .02), t + .9 * (-1) ** k, .3, .05, GREEN2) for k in range(1, 4)]
def carrot_bunch(b):
    for i, (y, z) in enumerate([(-.045, .02), (-.015, .018), (.018, .02), (.05, .019), (-.028, .052), (.004, .054), (.034, .051)]): carrot(b, (.1, y, z), math.pi + (y * 2.2), .2 + .02 * (i % 3))
    b.tube([(-.095, .058 * C_(a) + .002, .036 + .040 * S_(a)) for a in np.arange(14) * TAU / 14], .006, ROPE, 5, closed=True)
def trough_water(b):
    L, W, H = 1.7, .62, .56
    for sg in (-1, 1): rails(b, 0, sg * (W / 2 - .025), .08, H, L, .05, BEAM, 3, bev=.012)
    for sg in (-1, 1):
        with b.push((sg * (L / 2 - .025), 0, 0), rz=math.pi / 2): rails(b, 0, 0, .08, H, W - .10, .05, BEAM, 3, bev=.012)
        b.box((sg * .55, 0, .04), (.14, W + .12, .09), BEAM_D, .012, 'y')
        for y in (-1, 1): b.box((sg * .55, y * (W / 2 + .012), .30), (.06, .012, .50), IRON, .004); nails(b, [(sg * .55, y * (W / 2 + .02), z) for z in (.14, .32, .5)], .011, BRASS)
    b.quad([(-L / 2 + .05, -W / 2 + .05, H - .10), (L / 2 - .05, -W / 2 + .05, H - .10), (L / 2 - .05, W / 2 - .05, H - .10), (-L / 2 + .05, W / 2 - .05, H - .10)], 'plain_3b5259_r8_m0'); b.cbox((0, 0, H / 2), (L, W, H))
def wheelbarrow(b):
    v = lambda x, y, z: (x, y, z); T = [(-.36, -.42, .62), (.36, -.42, .62), (.36, .40, .66), (-.36, .40, .66)]; Q = [(-.24, -.28, .34), (.24, -.28, .34), (.24, .24, .34), (-.24, .24, .34)]
    for i in range(4):
        a, c, d, e = Q[i], Q[(i + 1) % 4], T[(i + 1) % 4], T[i]; b.poly([a, c, d, e], [[0, 1, 2, 3]], SAGE); b.poly([a, c, d, e], [[3, 2, 1, 0]], BEAM)
    b.quad(Q, BEAM); b.quad(Q[::-1], SAGE); b.sweep(T, .04, .04, IRON, closed=True, bev=.008)
    for sg in (-1, 1): b.sweep([(sg * .06, -.62, .23), (sg * .23, -.25, .315), (sg * .27, .25, .325), (sg * .29, .62, .50), (sg * .29, .82, .56)], .045, .045, BEAM_L, bev=.01); b.cyl((sg * .29, .70, .525), (sg * .29, .86, .575), .026, LEATHER, 8); b.sweep([(sg * .25, .28, .33), (sg * .29, .36, .02)], .04, .04, BEAM, up=(1, 0, 0)); b.box((sg * .29, .36, .015), (.06, .10, .03), IRON, .006)
    wheel(b, (0, -.62, .21), .21, BEAM, 8, .045, hub=.045); b.cyl((-.13, -.62, .21), (.13, -.62, .21), .014, IRON, 8)
    with b.push((0, 0, .55)): b.grid(lambda u, w: ((u - .5) * .64, (w - .5) * .72 - .01, .06 + .16 * S_(math.pi * u) * S_(math.pi * w) + .02 * S_(u * 17 + w * 9)), 8, 8, STRAW)
    straws(b, -.3, .3, -.3, .3, .72, 30); b.cbox((0, 0, .4), (.7, .9, .55))
def mounting_block(b):
    for i, (y, h) in enumerate([(-.42, .25), (-.10, .50), (.28, .75)]):
        d = .32 if i < 2 else .44; b.box((0, y, h - .025), (.72, d + .03, .05), BEAM_L, .012, 'x')
        for sg in (-1, 1): b.box((sg * .32, y, (h - .05) / 2), (.05, d - .03, h - .05), SAGE, .01, 'z')
        b.box((0, y - d / 2 + .02, h - .16), (.6, .03, .19), SAGE, .008, 'x')
    for sg in (-1, 1): b.box((sg * .352, -.05, .07), (.03, .98, .09), BEAM, .008)
    b.star((0, .28 - .22 - .0, .62), .06, BRASS, t=.012); b.cbox((0, -.42, .125), (.72, .34, .25)); b.cbox((0, -.10, .25), (.72, .34, .5)); b.cbox((0, .28, .375), (.72, .46, .75))

# ------------------------------------------------ yard + village
def post(b, x, y, h, w=.13, m=BEAM, bury=.45, top='pyr'):
    b.box((x, y, (h - bury) / 2 - .02), (w, w, h + bury - .04), m, w * .16, 'z', rz=b.r.uniform(-.04, .04)); q = w * .34
    if top == 'pyr': z = h - .045; k = w / 2 - w * .16; b.poly([(x - k, y - k, z), (x + k, y - k, z), (x + k, y + k, z), (x - k, y + k, z), (x, y, h + .01)], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], m)
def fence_rail(b):
    r = b.r
    for x in (-1.5, 1.5): post(b, x, 0, 1.3, .15, BEAM_D)
    for z, sg in ((.42, 1), (.80, 1), (1.13, 1)):
        n = 7; ph = r.uniform(0, 6); a = r.uniform(-.018, .018); b.sweep([(x, -.075 + .012 * S_(x * 1.7 + ph), z + a * x + .012 * S_(x * 2.1 + ph * 2)) for x in np.linspace(-1.56, 1.56, n)], .055, .125, r.choice([BEAM, BEAM_D, BEAM]), bev=.018, taper=[r.uniform(.92, 1.06) for _ in range(n)])
        nails(b, [(sx * 1.5 + .0, -.108, z + e) for sx in (-1, 1) for e in (-.03, .03)], .008)
    b.cbox((0, 0, .45), (3.1, .16, 1.7))
def fence_paddock_white(b):
    for x in (-1.5, 1.5): b.box((x, 0, .4), (.12, .12, 1.7), WHITE, .012, 'z'); b.box((x, 0, 1.265), (.16, .16, .035), WHITE, .01); b.poly([(x - .06, -.06, 1.28), (x + .06, -.06, 1.28), (x + .06, .06, 1.28), (x - .06, .06, 1.28), (x, 0, 1.33)], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], WHITE)
    b.box((0, 0, .4), (.10, .08, 1.62), WHITE, .01, 'z')
    for z in (.36, .74, 1.12): b.box((0, -.075, z), (3.0, .032, .14), WHITE, .009, 'x'); nails(b, [(x + e, -.092, z) for x in (-1.5, 0, 1.5) for e in (-.03, .03) if abs(x + e) < 1.49], .006)
    b.cbox((0, 0, .4), (3.0, .14, 1.8))
def gate_wood(b):
    """3 m field gate, closed; posts at +-1.5. The leaf is a separate object `leaf` with its origin on the hinge"""
    for x in (-1.5, 1.5): post(b, x, 0, 1.45, .19, BEAM_D, .5)
    b.obj('leaf', (-1.38, 0, 0)); x0, x1 = -1.36, 1.36
    for x in (x0 + .045, x1 - .045): b.box((x, 0, .70), (.09, .07, 1.12), BEAM, .012)
    for z in (.22, .46, .70, .94, 1.19): b.box((0, 0, z), (x1 - x0 - .16, .035, .10 if z < 1.1 else .11), BEAM_L if z < 1.1 else BEAM, .01, 'x')
    b.beam((x0 + .1, -.035, .22), (x1 - .1, -.035, 1.17), .035, .09, BEAM, .008, up=(0, 1, 0)); b.box((0, .035, .70), (.09, .03, 1.02), BEAM, .008)
    for z in (.30, 1.10): b.box((x0 + .22, -.042 if z < .5 else -.024, z), (.52, .012, .05), IRON, .004); b.cyl((x0 - .02, -.03, z - .05), (x0 - .02, -.03, z + .05), .018, IRON, 8)
    b.tube([(x1 - .02, -.05, 1.00), (x1 + .05, -.06, 1.04), (x1 + .10, -.08, 1.0)], .010, IRON, 6); b.ball((x1 - .08, -.05, 1.0), .022, BRASS, 8, 5); b.obj(None); b.cbox((0, 0, .7), (2.8, .1, 1.3)); [b.cbox((x, 0, .5), (.2, .2, 1.9)) for x in (-1.5, 1.5)]
def fence_stone(b):
    r = b.r
    for z, h in ((-.12, .36), (.20, .30), (.48, .28), (.74, .24)):
        w = .56 - .14 * (z + .12); x = -1.5
        while x < 1.499:
            L = r.uniform(.32, .60); L = 1.5 - x if 1.5 - x - L < .28 else L; b.rock((x + L / 2, r.uniform(-.015, .015), z + h / 2), (L * 1.03, w * r.uniform(.94, 1.06), h * 1.08), 'sv_rock_mossy' if r.random() < .3 else 'sv_rock_mossy__f2e6d2', 2, .10); x += L
    x = -1.5
    while x < 1.499:       # upright coping stones
        L = min(r.uniform(.15, .24), 1.5 - x); L = 1.5 - x if 1.5 - x - L < .1 else L; b.rock((x + L / 2, 0, 1.06), (L * 1.02, .46, r.uniform(.24, .32)), 'sv_rock_mossy__e6ddd0', 1, .08); x += L
    b.cbox((0, 0, .4), (3.0, .5, 1.5))
def bench(b):
    for x in (-.68, .68):
        b.sweep([(x, .10, 0), (x, .06, .20), (x, .10, .42), (x, .20, .66), (x, .27, .90)], .055, .06, IRON, up=(1, 0, 0)); b.sweep([(x, -.36, 0), (x, -.30, .2), (x, -.32, .41)], .055, .06, IRON, up=(1, 0, 0)); b.box((x, -.12, .40), (.055, .46, .045), IRON, .008)
        b.sweep([(x, .17, .64), (x, -.02, .67), (x, -.22, .66), (x, -.34, .60), (x, -.33, .42)], .045, .035, IRON, up=(1, 0, 0)); b.box((x, -.08, .69), (.07, .40, .028), BEAM_L, .01, 'y'); b.ball((x, .275, .925), .032, BRASS, 8, 6)
    for i in range(4): b.box((0, -.30 + .125 * i, .44), (1.55, .11, .035), BEAM_L, .01, 'x')
    for i in range(3): t = i / 2; b.box((0, .13 + .10 * t, .56 + .15 * t), (1.55, .03, .12), BEAM_L, .01, 'x', rx=-.42)
    b.star((0, .205, .785 - .075), .055, BRASS, t=.02); b.cbox((0, -.10, .23), (1.55, .46, .46)); b.cbox((0, .2, .65), (1.55, .1, .5))
def lantern_post(b):
    b.box((0, 0, .04), (.42, .42, .5), STONE, .03, 'z'); b.box((0, 0, .31), (.34, .34, .05), 'sv_flagstone', .015); post(b, 0, 0, 2.55, .13, BEAM, 0); b.box((0, 0, 2.535), (.11, .11, .035), BRASS, .008); b.ball((0, 0, 2.59), .045, BRASS, 10, 6)
    b.beam((-.02, -.1, 2.33), (-.02, -.62, 2.33), .07, .08, BEAM, .012); b.sweep([(-.02, -.06, 1.92), (-.02, -.20, 2.02), (-.02, -.33, 2.16), (-.02, -.40, 2.30)], .05, .05, BEAM_D, up=(1, 0, 0)); b.box((0, 0, 1.9), (.145, .145, .04), IRON, .006)
    b.lantern((-.02, -.52, 1.72), 1.25, hang=.10, name='light_0'); b.cbox((0, 0, 1.2), (.18, .18, 2.7)); b.cbox((0, 0, .1), (.42, .42, .45))
def signpost(b):
    post(b, 0, 0, 2.5, .13, BEAM_D, .5)
    for z, a, L, m in ((2.12, .15, .95, 'sv_beam__f4dcb4'), (1.80, math.pi - .35, .85, SAGE), (1.48, -.9, .78, 'sv_beam__f4dcb4')):
        with b.push((0, 0, z), rz=a):
            with b.push((0, -.088, 0)): b.prism([(-.18, -.115), (L - .14, -.12), (L, 0), (L - .14, .12), (-.18, .115), (-.13, 0)], .036, m, 'xz', bev=.008, grain=(1, 0, 0)); nails(b, [(e, -.022, f) for e in (-.03, .03) for f in (-.05, .05)], .010, BRASS)
    b.star((0, -.068, 2.34), .055, BRASS, t=.015); b.cbox((0, 0, 1.0), (.14, .14, 3.0)); leafy(b, (0, .02, .04), (.42, .4, .22), 50, [GREEN, GREEN2], .10, core=False)
    for i in range(3): a = i * 2.2 + .5; b.rock((.17 * C_(a), .17 * S_(a), .04), (.22, .18, .16), 'sv_rock_mossy', 1)
def notice_board(b):
    for x in (-.78, .78): post(b, x, 0, 2.0, .12, BEAM_D, .45, None)
    boards(b, -.71, .71, .01, 1.22, 1.0, .03, PLANK_L, 7); b.box((0, -.02, 1.74), (1.46, .07, .08), BEAM, .012); b.box((0, -.02, .70), (1.46, .07, .08), BEAM, .012)
    b.push((0, 0, 0), rz=math.pi / 2); b.gable_roof(.30, 2.02, 2.24, -1.02, 1.02, over=.12, t=.05, tails=0, slates=True); b.pop(); 
    for x, z, w, h, a, m in ((-.45, 1.40, .28, .36, .04, 'plain_efe6cf_r90_m0'), (-.08, 1.36, .24, .30, -.05, 'plain_f2ecd9_r90_m0'), (.34, 1.42, .36, .27, .03, 'plain_e6d7b4_r90_m0'), (.44, 1.03, .22, .28, -.04, 'plain_dfe2ea_r90_m0'), (-.36, .98, .32, .22, -.02, 'plain_efe6cf_r90_m0')):
        b.box((x, -.026, z), (w, .004, h), m, 0, ry=a); b.ball((x, -.035, z + h / 2 - .025), .012, BRASS, 6, 4)
        for k in range(4): b.box((x + (.0 if k else -.02), -.0295, z + h / 2 - .07 - k * .045), (w * (.7 if k != 3 else .4), .002, .010), 'plain_7d7263_r90_m0', 0, ry=a, faces='y')
    b.cbox((0, 0, 1.0), (1.7, .16, 2.4))
def table_legs(b, x, h, sp): 
    for sg in (-1, 1): b.beam((x, sg * sp, 0), (x, -sg * .10, h), .05, .10, BEAM, .01, up=(0, 1, 0))
def picnic_table(b):
    for i in range(5): b.box((0, -.32 + .16 * i, .76), (1.9, .148, .045), BEAM_L, .01, 'x')
    for sg in (-1, 1):
        for i in range(2): b.box((0, sg * (.64 + .14 * i), .45), (1.9, .13, .045), BEAM_L, .01, 'x')
        x = sg * .66; b.box((x, 0, .40), (.05, 1.56, .10), BEAM, .012); b.box((x, 0, .70), (.05, .74, .08), BEAM, .012)
        for q in (-1, 1): b.beam((x + sg * .05, q * .66, 0), (x + sg * .05, q * .22, .73), .10, .05, BEAM, .01, up=(1, 0, 0))
        b.beam((sg * .62, 0, .38), (sg * .12, 0, .72), .05, .06, BEAM, .008)
    b.cbox((0, 0, .39), (1.9, .8, .78)); [b.cbox((0, sg * .71, .23), (1.9, .30, .47)) for sg in (-1, 1)]
def planter_flowers(b):
    L, W, H = 1.1, .42, .40
    for sg in (-1, 1): rails(b, 0, sg * (W / 2), .06, H, L, .035, BEAM_L, 3)
    for sg in (-1, 1):
        with b.push((sg * (L / 2 - .02), 0, 0), rz=math.pi / 2): rails(b, 0, 0, .06, H, W - .03, .035, BEAM_L, 3)
        for y in (-1, 1): b.box((sg * (L / 2 - .03), y * (W / 2 - .0), .22), (.07, .07, .46), BEAM_D, .01)
    b.box((0, 0, H + .0), (L - .05, W - .04, .04), 'plain_4a3626_r95_m0', .01); leafy(b, (0, 0, H + .08), (L - .06, W + .02, .26), 170, [GREEN, GREEN2, 'plain_6b8048_r85_m0'], .11, rough=.3)
    for i in range(44):
        x, y = b.r.uniform(-.5, .5), b.r.uniform(-.2, .2); z = H + .13 + .11 * (1 - (y / .24) ** 2) * (1 - (x / .56) ** 4) + b.r.uniform(-.01, .06); m = b.r.choice(['plain_a48fcf_r80_m0', 'plain_b9a7dd_r80_m0', 'plain_f1ead8_r80_m0', 'plain_d98a96_r80_m0', 'plain_e6b84e_r80_m0']); flower(b, (x, y, z), b.r.uniform(.032, .05), m)
    b.cbox((0, 0, .22), (L, W, .44))
def flag_banner(b):
    b.lathe([(.22, -.25), (.22, .04), (.17, .09), (.06, .10)], 'sv_flagstone', seg=12); b.cyl((0, 0, 0), (0, 0, 4.0), .035, WHITE, 10); b.ball((0, 0, 4.05), .06, BRASS, 10, 6); b.cyl((-.03, 0, 3.78), (.88, 0, 3.78), .018, IRON, 8); b.ball((.9, 0, 3.78), .032, BRASS, 8, 5)
    f = lambda u, v: (.06 + .76 * u, .05 * S_(u * 5 + v * 4) * (.3 + v), 3.76 - 2.1 * v - (.28 * (1 - abs(2 * u - 1)) if v > .999 else 0)); g = 'sv_fabric_canvas__a99bc4'; b.grid(f, 10, 14, g, (.76, 2.1), two=True)
    for u0 in (0, .93): b.grid(lambda u, v: tuple(V(*f(u0 + .07 * u, v * .995)) + V(0, -.006, 0)), 1, 14, 'sv_fabric_canvas__f0d48a', (.05, 2.1), flip=True); b.grid(lambda u, v: tuple(V(*f(u0 + .07 * u, v * .995)) + V(0, .006, 0)), 1, 14, 'sv_fabric_canvas__f0d48a', (.05, 2.1))
    p = V(*f(.5, .42)); b.star(p + V(0, -.022, 0), .25, 'sv_fabric_canvas__f0d48a', t=.014); b.star(p + V(0, .022, 0), .25, 'sv_fabric_canvas__f0d48a', 'y+', t=.014)
    for x in (.12, .44, .78): b.tube([(x, .03 * C_(a), 3.77 + .03 * S_(a)) for a in np.arange(8) * TAU / 8], .006, BRASS, 4, closed=True)
    b.ccyl((0, 0, -.2), .2, .3); b.ccyl((0, 0, 0), .05, 4.0, 6)
def dressage_letter(b):
    b.box((0, 0, .42), (.46, .22, .74), WHITE, .018, 'z'); b.box((0, 0, .03), (.54, .30, .06), WHITE, .012); b.box((0, 0, .815), (.52, .28, .05), WHITE, .014); b.box((0, -.111, .16), (.40, .012, .05), 'sv_painted_white__7f93ab', .004)
    b.obj('face', (0, -.114, .48)); b.box((0, -.114, .48), (.38, .014, .50), 'sv_painted_white__fffaf0', .005); b.obj(None); b.cbox((0, 0, .42), (.5, .26, .84))
def arena_board(b):
    b.box((0, 0, .20), (3.98, .035, .20), WHITE, .008, 'x'); b.box((0, 0, .325), (3.98, .06, .035), WHITE, .008, 'x')
    for x in (-1.6, 0, 1.6): b.prism([(-.16, 0), (.16, 0), (.05, .30), (-.05, .30)], .04, WHITE, 'yz', at=x, bev=.006)
    b.cbox((0, 0, .17), (4.0, .08, .34))
def market_stall(b):
    W, D = 2.6, 1.5
    for x in (-1, 1): post(b, x * W / 2, -D / 2, 2.15, .09, BEAM, 0); post(b, x * W / 2, D / 2, 2.55, .09, BEAM, 0)
    b.box((0, -D / 2, 2.13), (W + .2, .07, .09), BEAM, .012); b.box((0, D / 2, 2.52), (W + .2, .07, .09), BEAM, .012); [b.beam((x * W / 2, -D / 2, 2.14), (x * W / 2, D / 2, 2.52), .06, .07, BEAM) for x in (-1, 1)]
    n = 9; w = (W + .3) / n
    for i in range(n):       # striped sagging awning with scalloped valance
        x0 = -(W + .3) / 2 + w * i; m = 'sv_fabric_canvas__a99bc4' if i % 2 else 'sv_fabric_canvas__fff6e0'; sag = lambda u, v: .05 * S_(math.pi * v) * (1 - .5 * abs((x0 + w * u) / 1.45))
        b.grid(lambda u, v: (x0 + w * u, -D / 2 - .35 + (D + .5) * v, 2.20 + .52 * v - sag(u, v)), 2, 8, m, (w, 2.1), two=True)
        b.grid(lambda u, v: (x0 + w * u, -D / 2 - .35 - .015 * v, 2.20 - v * (.13 + .09 * S_(math.pi * u))), 6, 1, m, (w, .2), two=True)
    boards(b, -W / 2 + .05, W / 2 - .05, -D / 2 - .02, .46, .82, .03, SAGE, 13); b.box((0, -D / 2 + .14, .90), (W + .12, .62, .05), BEAM_L, .014, 'x'); b.star((0, -D / 2 - .04, .5), .16, BRASS, t=.025)
    for i, x in enumerate((-.92, -.18, .60)):
        with b.push((x, -.62, .925), rx=.0):
            crate(b, .6, .42, .20, False, 0)
            for k in range(16): u, v = b.r.uniform(-.23, .23), b.r.uniform(-.14, .14); (apple(b, (u, v, .17 + b.r.uniform(0, .04)), .042, ['plain_b8352b_r45_m0', 'plain_c9a03e_r45_m0', 'plain_8fa04a_r45_m0'][i]) if i != 1 else carrot(b, (u * .4 + .1, v, .19 + b.r.uniform(0, .04)), math.pi + b.r.uniform(-.2, .2), .2, 1) if k < 10 else None)
    with b.push((1.15, -.62, .925)): b.lathe([(0, 0), (.08, 0), (.10, .14), (.075, .20), (.08, .22), (.06, .22), (0, .18)], 'plain_8d9a86_r40_m0', seg=12)
    b.push((-.95, .35, 0)); barrel(b, False); b.pop(); b.push((.75, .35, 0)); crate(b, col=False, bev=0); b.pop(); b.push((.72, .33, .43), rz=.3); crate(b, .5, .4, .32, False, 0); b.pop()
    b.cbox((0, -D / 2 + .14, .46), (W + .1, .62, .92)); [b.cbox((x * W / 2, y * D / 2, 1.15), (.1, .1, 2.3)) for x in (-1, 1) for y in (-1, 1)]
def cart(b):
    for i in range(6): b.box((-.55 + .22 * i, 0, .82), (.21, 1.9, .035), BEAM_L, .008, 'y')
    for sg in (-1, 1):
        b.beam((sg * .42, -2.6, .70), (sg * .50, .95, .76), .08, .10, BEAM, .014); b.box((sg * .66, 0, 1.02), (.03, 1.9, .16), SAGE, .008, 'y'); b.box((sg * .66, 0, 1.22), (.03, 1.9, .16), SAGE, .008, 'y')
        for y in (-.85, 0, .85): b.box((sg * .69, y, 1.04), (.05, .07, .60), BEAM, .010)
        wheel(b, (sg * .84, .15, .56), .56, BEAM, 12, .07); b.box((sg * .44, .15, .62), (.10, .18, .14), BEAM_D, .012)
    b.cyl((-.86, .15, .56), (.86, .15, .56), .035, IRON, 10); 
    for z in (1.02, 1.22): b.box((0, .955, z), (1.3, .03, .16), SAGE, .008, 'x'); b.box((0, -.955, z), (1.3, .03, .16), SAGE, .008, 'x') if z < 1.1 else None
    b.beam((.0, -1.0, .70), (0, -1.0, .02), .06, .06, BEAM, up=(0, 1, 0)); b.box((0, -.98, .73), (1.0, .10, .09), BEAM, .012); b.star((0, .972, 1.12), .10, BRASS, 'y+', t=.02)
    b.grid(lambda u, v: ((u - .5) * 1.26, (v - .5) * 1.86, .98 + .40 * (S_(math.pi * u) * S_(math.pi * v)) ** .6 + .03 * S_(u * 14 + v * 9) + .02 * S_(v * 23)), 10, 14, HAY); straws(b, -.55, .55, -.8, .8, 0, 90, fz=lambda x, y: 1.0 + .38 * (max(0, C_(math.pi * x / 1.26)) * max(0, C_(math.pi * y / 1.86))) ** .6)
    b.cbox((0, 0, .95), (1.4, 1.95, .8)); [b.cbox((sg * .84, .15, .56), (.1, 1.1, 1.1)) for sg in (-1, 1)]
def rowing_boat(b):
    L = 3.6; hw = lambda t: .64 * max(0, 1 - abs(2 * t - 1) ** 2.6) ** .62 * (1.0 if t < .5 else 1.0); keel = lambda t: .06 + .34 * abs(2 * t - 1) ** 3.2; shr = lambda t: .52 + .22 * (2 * t - 1) ** 2
    def hull(o):
        def f(u, v):
            t = .5 - .5 * C_(math.pi * u); q = 2 * v - 1; a = abs(q); w = max(hw(t) - o, .012); z = keel(t) + o + (shr(t) - keel(t) - o) * a ** 2.1; x = w * (1 - (1 - a) ** 1.9) ** .8; return (math.copysign(x, q), (t - .5) * L, z)
        return f
    b.grid(hull(0), 20, 14, BLUE, (L, 1.6)); b.grid(hull(.035), 20, 14, BEAM_L, (1.6, L), flip=True)
    for sg in (-1, 1): P = [(sg * (hw(t) + .012), (t - .5) * L, shr(t)) for t in .5 - .5 * np.cos(np.linspace(0, math.pi, 21))]; b.sweep(P, .055, .05, BEAM, bev=.012); b.sweep([hull(-.012)(u, .5 + sg * .5 * .86) for u in np.linspace(.06, .94, 19)], .03, .035, WHITE, bev=.006)
    b.sweep([(0, (t - .5) * L * 1.01, keel(t) - .015) for t in np.linspace(0, 1, 17)], .045, .06, BEAM_D, bev=.01); [b.sweep([(0, sg * L * .497, .34), (0, sg * L * .505, .86)], .07, .06, BEAM_D, up=(0, 1, 0)) for sg in (-1, 1)]
    for y in (-.95, 0, .85): t = y / L + .5; b.box((0, y, .40), (2 * hw(t) - .10, .24, .035), BEAM_L, .01, 'x')
    for i in range(3): b.box((-.17 + .17 * i, 0, .125), (.16, 2.2, .02), BEAM_L, .005, 'y')
    for sg in (-1, 1):
        b.tube([(sg * .66, .28, .52), (sg * .66, .28, .60)], .014, BRASS, 6)
        b.tube([(sg * .16, -1.25, .47), (sg * .26, .75, .46)], .021, BEAM_L, 8); b.sweep([(sg * .26, .74, .46), (sg * .275, 1.0, .46), (sg * .29, 1.32, .46)], .12, .018, BEAM_L, bev=.006, taper=[.35, 1, .95])
    [b.tube([(.10 * q * C_(a), -1.0 + .10 * q * S_(a), .425 + .022 * k) for a in np.arange(12) * TAU / 12], .014, ROPE, 5, closed=True) for k, q in enumerate((1, .92, .8))]; b.cbox((0, 0, .28), (1.1, 3.0, .5))
def campfire(b):
    r = b.r
    for k in range(11): a = TAU * k / 11; b.rock((.52 * C_(a), .52 * S_(a), .06), (.27, .22, r.uniform(.18, .25)), 'sv_rock_mossy__d8d0c8', 2, .14, rz=a + math.pi / 2)
    b.lathe([(.46, .012), (.25, .035), (0, .05)], 'plain_38312d_r98_m0', seg=14)
    for k in range(6): a = TAU * k / 6 + .3; c = .06; b.tube([(.40 * C_(a), .40 * S_(a), .05), (.2 * C_(a + .1), .2 * S_(a + .1), .20), (.02 * C_(a), .02 * S_(a), .36)], [.045, .042, .034], 'plain_4a372a_r95_m0' if k % 2 else BEAM_D, 8)
    for k in range(16): a, q = r.uniform(0, 6.3), r.uniform(0, .24); b.rock((q * C_(a), q * S_(a), .06), (.07, .06, .05), 'emit_ff7a2e' if k % 2 else 'plain_2a2422_r95_m0', 1)
    b.obj('flame')
    for x, y, h, w in ((0, 0, .52, .13), (.09, .04, .36, .09), (-.08, .05, .40, .10), (.01, -.09, .33, .09)): b.lathe([(w * .55, .07), (w, .07 + h * .2), (w * .62, .07 + h * .5), (w * .2, .07 + h * .82), (0, .07 + h)], 'emit_ffb050', (x, y, 0), 8, smooth=80)
    b.obj(None); b.ccyl((0, 0, 0), .6, .2, 10)
def well(b):
    n = 14; r = b.r
    for j in range(4):
        for k in range(n):
            a0 = TAU * (k + .5 * (j % 2)) / n; h = .205
            with b.push((.66 * C_(a0), .66 * S_(a0), -.12 + h * j + h / 2 + .02), rz=a0): b.box((r.uniform(-.01, .015), 0, 0), (.24, TAU * .74 / n * r.uniform(.94, .985), h * .96), r.choice([STONE, STONE, FLAG]), .028, 'z')
    b.lathe([(.555, .70), (.555, -.10)], DARK, seg=14); b.lathe([(.555, .25), (0, .25)], 'plain_24363c_r8_m0', seg=14)
    for k in range(n): a = TAU * k / n; b.push((.665 * C_(a), .665 * S_(a), .745), rz=a); b.box((0, 0, 0), (.32, TAU * .80 / n * .97, .08), 'sv_flagstone', .02, 'z'); b.pop()
    for sg in (-1, 1): b.box((sg * .68, 0, 1.28), (.12, .12, 1.10), BEAM, .015); b.beam((sg * .68, 0, 1.45), (sg * .68, -.36, 1.80), .06, .07, BEAM_D, up=(1, 0, 0)); b.beam((sg * .68, 0, 1.45), (sg * .68, .36, 1.80), .06, .07, BEAM_D, up=(1, 0, 0))
    b.push(rz=math.pi / 2); b.gable_roof(.55, 1.80, 2.32, -1.0, 1.0, over=.18, t=.06, tails=.5); b.pop(); b.cyl((-.80, 0, 1.38), (.80, 0, 1.38), .05, BEAM_L, 12); b.lathe([(.075, -.2), (.082, 0), (.075, .2)], ROPE, (0, 0, 1.38), 12, 'x', a0=0); b.tube([(.80, 0, 1.38), (.92, 0, 1.38), (.92, -.14, 1.22), (1.06, -.14, 1.22)], .016, IRON, 6)
    b.cyl((0, -.075, 1.38), (0, -.075, 1.12), .010, ROPE, 6); b.push((0, -.075, .67)); bucket(b, BEAM, 'plain_3b5259_r8_m0', r=.14, h=.25); b.pop(); b.ccyl((0, 0, -.1), .78, .88, 14); b.cbox((-.68, 0, 1.3), (.12, .12, 1.1)); b.cbox((.68, 0, 1.3), (.12, .12, 1.1))
def star_shrine(b):
    from mathutils import noise
    for k in range(9): a = TAU * k / 9 + b.r.uniform(-.1, .1); q = b.r.uniform(.60, .72); b.rock((q * C_(a), q * S_(a), .03), (.34, .27, b.r.uniform(.16, .26)), 'sv_rock_mossy', 2, .13, rz=a)
    b.lathe([(.60, -.2), (.60, .10), (.56, .14), (0, .14)], 'sv_flagstone', seg=8, smooth=20); b.lathe([(.44, .14), (.44, .24), (.40, .28), (0, .28)], 'sv_flagstone', seg=8, smooth=20)
    H = 1.55; W = lambda t: .33 * (1 - .22 * t) * (1 if t < .72 else math.sqrt(max(.0, 1 - ((t - .72) / .285) ** 2)) * .92 + .08); D = lambda t: .17 * (1 - .22 * t); vs = []; nu, nv = 20, 14        # carved round-topped standing stone
    for j in range(nv + 1):
        t = j / nv
        for i in range(nu):
            a = TAU * i / nu; c, s = C_(a), S_(a); x = W(t) * math.copysign(abs(c) ** .45, c); y = D(t) * math.copysign(abs(s) ** .45, s) * (1 if t < .9 else .8); n = noise.noise(Vector((x * 5, y * 5 + 3, t * 7))) * .022; vs.append((x * (1 + n * 2), y + n * np.sign(s) * .7, .27 + H * t))
    f = [[j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i] for j in range(nv) for i in range(nu)] + [[nv * nu + i for i in range(nu)]]; b.poly(vs, f, 'sv_rock_mossy__e8e2da', smooth=60)
    with b.push((0, -.175, 1.36), rx=math.pi / 2): b.lathe([(.23, -.02), (.23, .035), (.20, .045), (.185, .012), (.185, .0)], 'sv_flagstone', seg=24); b.lathe([(.186, .008), (0, .008)], 'emit_ffd98a', seg=24); b.lathe([(.19, .012), (.176, .016), (.172, .012), (.172, .006)], BRASS, seg=24)
    b.star((0, -.195, 1.36), .165, BRASS, t=.055)
    for z in (.62, .80): b.box((0, -.166 + (z - .5) * .03, z), (.36, .02, .025), BRASS, .006)
    b.star((0, -.158, .71), .05, BRASS, t=.02); leafy(b, (.30, .02, .34), (.30, .34, .30), 40, [GREEN, GREEN2], .10, core=False); leafy(b, (-.34, -.10, .22), (.34, .30, .20), 36, [GREEN, GREEN2], .10, core=False)
    for i in range(10): a = b.r.uniform(0, 6.3); flower(b, (.52 * C_(a), .52 * S_(a), .22 + b.r.uniform(0, .05)), .035, b.r.choice(['plain_a48fcf_r80_m0', 'plain_f1ead8_r80_m0']))
    b.empty('light_0', (0, -.4, 1.36)); b.ccyl((0, 0, 0), .6, .14, 8); b.cbox((0, 0, .95), (.62, .32, 1.7))
def water_pump(b):
    b.box((0, 0, -.02), (.8, .9, .20), 'sv_flagstone', .03); b.lathe([(.12, .08), (.12, .12), (.075, .15), (.065, .20), (.062, .85), (.08, .87), (.08, .91), (.07, .93), (.07, 1.16), (.085, 1.18), (.085, 1.22), (.045, 1.29), (.02, 1.31)], IRON, seg=14); b.ball((0, 0, 1.33), .035, BRASS, 10, 6)
    b.tube([(0, -.05, .98), (0, -.20, 1.0), (0, -.29, .96), (0, -.31, .86)], [.034, .032, .030, .034], IRON, 10); b.tube([(0, .02, 1.27), (0, .16, 1.31), (0, .34, 1.12), (0, .40, .72)], [.014, .016, .015, .018], IRON, 8); b.ball((0, .40, .70), .028, BRASS, 8, 6); b.box((0, .09, 1.2), (.03, .12, .05), IRON, .006); b.lathe([(.082, .87), (.086, .89), (.082, .91)], BRASS, seg=14)
    b.push((0, -.31, .08)); bucket(b, BEAM, 'plain_3b5259_r8_m0', handle_up=False); b.pop(); b.cbox((0, 0, .65), (.24, .24, 1.3)); b.cbox((0, 0, -.02), (.8, .9, .2))
def trophy_cup(b):
    b.lathe([(0, 0), (.075, 0), (.075, .05), (.066, .058), (.0, .058)], 'plain_4a2c1c_r45_m0', seg=8, smooth=20); b.box((0, -.071, .027), (.07, .004, .022), BRASS, .001)
    b.lathe([(.05, .058), (.05, .066), (.02, .08), (.013, .105), (.022, .118), (.013, .13), (.02, .145), (.055, .175), (.072, .22), (.078, .29), (.084, .298), (.078, .30), (.070, .285), (.062, .22), (.03, .18), (0, .175)], BRASS, seg=22, smooth=45)
    for sg in (-1, 1): b.tube([(sg * .074, 0, .27), (sg * .105, 0, .283), (sg * .122, 0, .25), (sg * .105, 0, .205), (sg * .066, 0, .195)], [.006, .007, .008, .007, .006], BRASS, 7)
    b.star((0, -.074, .235), .032, BRASS, t=.012)
def rosette(b):
    """0.24 m rosette facing -Y, hangs from the origin's top edge"""
    n = 28
    for r0, r1, y, m in ((.03, .088, 0, 'plain_8f7dbb_r75_m0'), (.02, .068, -.012, 'plain_efe6cf_r75_m0'), (.01, .050, -.022, 'plain_8f7dbb_r75_m0')):
        v = []
        for k in range(n * 2): a = TAU * k / (n * 2); d = .006 if k % 2 else -.006; v += [(r0 * C_(a), y, .20 + r0 * S_(a)), (r1 * C_(a), y + d, .20 + r1 * S_(a))]
        f = [[2 * k, 2 * k + 1, (2 * k + 3) % (4 * n), (2 * k + 2) % (4 * n)] for k in range(n * 2)]; b.poly(v, f, m); b.poly(v, [q[::-1] for q in f], m)
    with b.push((0, -.024, .20), rx=math.pi / 2): b.lathe([(.036, -.01), (.036, .006), (.030, .012), (0, .013)], 'sv_brass', seg=20)
    b.star((0, -.036, .20), .026, 'plain_efe6cf_r60_m0', t=.006)
    for sg, m in ((-1, 'plain_8f7dbb_r75_m0'), (1, 'plain_efe6cf_r75_m0'), (.0, 'plain_a48fcf_r75_m0')): b.poly([(-.018 + sg * .015, .004 + sg * .002, .16), (.018 + sg * .015, .004 + sg * .002, .16), (.024 + sg * .05, -.002, .02), (sg * .05, -.002, .036), (-.024 + sg * .05, -.002, .02)], [[0, 4, 3], [0, 3, 1], [1, 3, 2]], m); b.poly([(-.018 + sg * .015, .004 + sg * .002, .16), (.018 + sg * .015, .004 + sg * .002, .16), (.024 + sg * .05, -.002, .02), (sg * .05, -.002, .036), (-.024 + sg * .05, -.002, .02)], [[3, 4, 0], [1, 3, 0], [2, 3, 1]], m)

PROPS = dict(bucket=bucket_a, **{f.__name__: f for f in (fence_rail, fence_paddock_white, gate_wood, fence_stone, bench, lantern_post, signpost, notice_board, hay_bale, hay_round, trough_water, wheelbarrow, barrel, crate, saddle_rack, tack_box, mounting_block, market_stall, cart, planter_flowers, flag_banner, dressage_letter, arena_board, rowing_boat, campfire, picnic_table, well, star_shrine, water_pump, muck_fork, broom, grooming_kit, apple_basket, carrot_bunch, trophy_cup, rosette)})
if __name__ == '__main__': run(PROPS, 'props', 'prop_props.blend')
