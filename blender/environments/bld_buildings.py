"""All other buildings -> assets/models/buildings. bl -b -P bld_buildings.py [-- name ...]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bld_lib import *
from prop_props import boards, rails, nails, bucket, hay_bale, barrel, crate, leafy, flower, straws, rowing_boat, muck_fork, GREEN, GREEN2, C_, S_
WARM = 'sv_beam__f4dcb4'; IVY = [GREEN, 'plain_4f6638_r85_m0', GREEN2]; MOSS = 'sv_rock_mossy'; CAP = 'sv_flagstone'; DRESS = 'sv_plaster__cdc3b2'
def ring(n, r, z=0, a0=0): return [(r * C_(a0 + TAU * k / n), r * S_(a0 + TAU * k / n), z) for k in range(n)]
def ivy(b, fn, n, L=.17):
    """fn() -> (point, normal); overlapping leaves hugging a surface"""
    for _ in range(n):
        p, q = fn(); q = unit(q); nn = unit(q + V(*[b.r.uniform(-.45, .45) for _ in range(3)])); d = unit(V(b.r.uniform(-.6, .6), b.r.uniform(-.6, .6), -1)); d = unit(d - nn * (d @ nn)); w = np.cross(nn, d); l = L * b.r.uniform(.7, 1.3); p = np.asarray(p) + q * b.r.uniform(.03, .12)
        b.poly([p - d * l * .5, p - w * l * .42 + nn * l * .06, p + d * l * .55, p + w * l * .42 + nn * l * .06], [[0, 1, 2, 3]], b.r.choice(IVY))
def facade(b, p0, p1, z0, top, ops, m, t=.30, frame=WHITE, shut=None, lintel=BEAM, curtain='sv_fabric_canvas__f3ead8', dm=SAGE, sill=CAP, grain=None):
    """wall with real recessed openings. ops: ('w', u, z, w, h[, nx, ny]) | ('d', u, w, h)  (u = centre along the wall)"""
    d = unit(V(*p1) - V(*p0)); hs = [(o[1] - o[3] / 2, o[1] + o[3] / 2, o[2], o[2] + o[4]) if o[0] == 'w' else (o[1] - o[2] / 2, o[1] + o[2] / 2, max(z0, .12), o[3]) for o in ops]; e = t / 2      # run each wall past the corner so the outer faces meet
    b.wall(tuple(V(*p0) - d * e), tuple(V(*p1) + d * e), z0, top if np.isscalar(top) else [(u + e, z) for u, z in top], t, [(h[0] + e, h[1] + e, h[2], h[3]) for h in hs], m, m, grain=grain)
    n = V(d[1], -d[0])
    for o in ops:
        p = V(*p0) + d * o[1] + n * t / 2
        with b.push((p[0], p[1], o[2] if o[0] == 'w' else .12), rz=math.atan2(d[1], d[0])):
            if o[0] == 'w':
                w, h = o[3], o[4]; nx, ny = (o[5:7] if len(o) > 5 else (2, 3)); b.push((0, .11, 0)); b.window(w, h, frame, nx, ny, sill=False, curtain=curtain); b.pop(); b.box((0, -.02, -.035), (w + .20, .30, .07), sill, .014, 'x')
                if lintel: b.box((0, .0, h + .10), (w + .34, .14, .20), lintel, .016, 'x')
                if shut: [b.shutter((s * (w * .73 + .06), -.02, h / 2), w * .46, h, shut) for s in (-1, 1)]
            else: b.push((0, .10, 0)); b.door(o[2] - .28, o[3] - .30, dm, glass=o[4] if len(o) > 4 else False, step=False); b.pop(); b.box((0, -.32, -.08), (o[2] + .5, .85, .16), CAP, .025, 'x'); b.cbox((0, -.32, -.08), (o[2] + .5, .85, .16))
def chimney(b, x, y, z0, z1, w=.75, d=.6, pots=2, m=STONE):
    b.box((x, y, (z0 + z1) / 2), (w, d, z1 - z0), m, .03, 'z'); b.box((x, y, z1 - .12), (w + .14, d + .14, .10), CAP, .02); b.box((x, y, z1 + .04), (w + .20, d + .20, .10), CAP, .02)
    for i in range(pots): b.lathe([(.13, 0), (.15, .03), (.12, .10), (.115, .34), (.14, .36), (.14, .41), (.09, .41), (.09, .20)], 'plain_a9654a_r85_m0', (x - w * .23 * (pots - 1) + w * .46 * i, y, z1 + .08), 10)
def cone(b, r, z, h, seg=8, m=SLATE, c=(0, 0), flare=.12, under=BEAM_L, a=None):
    with b.push((c[0], c[1], z), rz=math.pi / seg if a is None else a): b.lathe([(r, 0), (r * .62, h * .34), (r * .30, h * .68), (0, h)] if flare else [(r, 0), (0, h)], m, seg=seg, smooth=1 if seg <= 8 else 70); b.poly(ring(seg, r)[::-1], [list(range(seg))], under); b.lathe([(r + .005, -.09), (r + .035, -.07), (r + .035, .02), (r - .02, .05)], under, seg=seg, smooth=1)
def steps(b, w, n, rise=.16, run=.32, y=0, m=CAP):
    for i in range(n): b.box((0, y - run * (n - i - .5), rise * (i + 1) / 2 - .1), (w + .25 * (n - 1 - i), run + .03, rise * (i + 1) + .2), m, .02, 'x'); b.cbox((0, y - run * (n - i - .5), rise * (i + 1) / 2 - .1), (w, run, rise * (i + 1) + .2))
def xroof(b, *a, **k):
    """gable roof with the ridge along X"""
    b.push(rz=math.pi / 2); b.gable_roof(*a, **k); b.pop()
def plinth(b, x0, x1, y0, y1, h=.5, out=.06, m=STONE, cap=True):
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        p, q = V(*p), V(*q); d = unit(q - p); n = V(d[1], -d[0]); p = p - d * (out + .15); q = q + d * (out + .15); b.wall(p, q, -.8, h, .30 + 2 * out, [], m); 
        if cap: c = (p + q) / 2 + n * .12; b.box((c[0], c[1], h + .02), tuple(np.abs(d) * (np.linalg.norm(q - p) + .36) + np.abs(n) * .16 + V(0, 0)) + (.06,), CAP, .014)
def bargestar(b, y, z, r=.22): b.star((0, y, z), r, BRASS, t=.04)

# ------------------------------------------------ estate
def manor_house(b):
    b.q = .6
    X, Y = 7.8, 4.7; E = 6.3; R = 10.2; plinth(b, -X, X, -Y, Y, .55); W = lambda u, z, h=1.65, w=1.15: ('w', u, z, w, h, 2, 4); o = dict(shut=SAGE, lintel=DRESS, sill=DRESS)
    facade(b, (-X, -Y), (X, -Y), .55, E, [W(1.65, 1.15), W(4.1, 1.15), W(11.5, 1.15), W(13.95, 1.15), W(1.65, 4.05, 1.45), W(4.1, 4.05, 1.45), W(11.5, 4.05, 1.45), W(13.95, 4.05, 1.45)], PLASTER, **o)
    facade(b, (X, Y), (-X, Y), .55, E, [W(2.2, 1.15), W(5.2, 1.15), W(10.4, 1.15), W(13.4, 1.15), W(2.2, 4.05, 1.45), W(5.2, 4.05, 1.45), W(7.8, 4.05, 1.45), W(10.4, 4.05, 1.45), W(13.4, 4.05, 1.45), ('d', 7.8, 1.3, 2.5)], PLASTER, **o)
    for p, q in (((X, -Y), (X, Y)), ((-X, Y), (-X, -Y))): facade(b, p, q, .55, [(0, E), (Y, R), (2 * Y, E)], [W(2.6, 1.15), W(6.8, 1.15), W(2.6, 4.05, 1.45), W(6.8, 4.05, 1.45), ('w', 4.7, 7.0, .8, 1.1, 2, 2)], PLASTER, lintel=DRESS, sill=DRESS)
    for sx in (-1, 1):
        for sy in (-1, 1): b.quoins(sx * (X + .15), sy * (Y + .15), .58, E - .1, DRESS, .52, sx=sx, sy=sy)
    b.box((0, -Y - .17, 3.55), (15.9, .10, .16), DRESS, .02, 'x'); b.box((0, Y + .17, 3.55), (15.9, .10, .16), DRESS, .02, 'x'); sl = (R - E) / Y
    xroof(b, Y + .15, E - .02, R, -X - .5, X + .5, over=.55, t=.16, tails=1.1)
    # projecting entrance bay with its own gable
    P = 1.5; w = 2.55; Fy = -Y - P; plinth(b, -w, w, Fy, -Y + .4, .55, cap=False); ez = 6.55; rz = 9.4
    facade(b, (-w, Fy), (w, Fy), .55, [(0, ez), (w, rz), (2 * w, ez)], [('d', w, 1.75, 2.95), ('w', w, 4.0, 2.0, 1.75, 4, 4), ('w', w, 7.0, .8, 1.0, 2, 2)], PLASTER, lintel=DRESS, sill=DRESS)
    facade(b, (w, Fy), (w, -Y + .3), .55, ez, [('w', .82, 4.1, .6, 1.4, 1, 3)], PLASTER, lintel=DRESS, sill=DRESS); facade(b, (-w, -Y + .3), (-w, Fy), .55, ez, [('w', .98, 4.1, .6, 1.4, 1, 3)], PLASTER, lintel=DRESS, sill=DRESS)
    for sx in (-1, 1): b.quoins(sx * (w + .15), Fy - .15, .58, ez - .1, DRESS, .48, sx=sx, sy=-1)
    b.gable_roof(w + .15, ez, rz, Fy - .5, -2.0, over=.45, t=.16, tails=.9, both=(1, 0)); bargestar(b, Fy - .17, 8.55, .24)
    # porch
    py = Fy - 2.0
    b.box((0, Fy - 1.05, -.02), (4.6, 2.3, .56), CAP, .03, 'x'); b.cbox((0, Fy - 1.05, -.02), (4.6, 2.3, .56)); steps(b, 2.4, 2, .13, .34, Fy - 2.2)
    for x in (-2.0, 2.0):
        for y in (py, Fy - .22): b.box((x, y, .45), (.34, .34, .42), CAP, .03); b.box((x, y, 1.65), (.20, .20, 2.2), BEAM, .025, 'z')
        b.sweep([(x, py + .1 + .5 * (1 - C_(t)), 2.15 + .5 * S_(t)) for t in np.linspace(0, math.pi / 2, 6)], .12, .10, BEAM_L, up=(1, 0, 0)); s = -1 if x > 0 else 1; b.sweep([(x + s * (.1 + .6 * (1 - C_(t))), py, 2.05 + .6 * S_(t)) for t in np.linspace(0, math.pi / 2, 6)], .12, .10, BEAM_L, up=(0, 1, 0)); b.box((x, (py + Fy) / 2, 2.80), (.18, 2.2, .20), BEAM, .02, 'y'); b.cbox((x, py, 1.4), (.24, .24, 2.8))
    b.box((0, py, 2.80), (4.5, .20, .22), BEAM, .02, 'x'); b.gable_roof(2.15, 2.88, 3.75, py - .3, Fy + .02, over=.32, t=.09, tails=.6, both=(1, 0)); b.wall((-2.1, py), (2.1, py), 2.86, [(0, 2.90), (2.1, 3.74), (4.2, 2.90)], .10, [], PLASTER); b.star((0, py - .07, 3.18), .20, BRASS, t=.035); b.lantern((0, Fy - 1.1, 2.12), 1.2, hang=.28, name='light_0')
    for x, y in ((-6.0, 0), (6.0, 0)): chimney(b, x, y, 8.4, 11.6, 1.5, .8, 3)
    for x in (-4.9, 4.9):       # dormers
        yb = -3.55; b.push((x, 0, 0)); zz = E + (Y - 3.55) * sl; b.wall((-.62, yb), (.62, yb), zz - .25, [(0, zz + 1.05), (.62, zz + 1.65), (1.24, zz + 1.05)], .10, [(.22, 1.02, zz + .12, zz + 1.0)], PLASTER); [b.quad([(s * .62, yb - .05, zz - .25), (s * .62, yb + 1.6, zz - .25 + 1.6 * sl), (s * .62, yb + 1.35, zz + 1.05), (s * .62, yb - .05, zz + 1.05)][::s], PLASTER) for s in (-1, 1)]
        b.push((0, yb + .0, zz + .12)); b.window(.80, .88, WHITE, 2, 2, sill=False); b.pop(); b.gable_roof(.62, zz + 1.03, zz + 1.63, yb - .25, yb + 2.2, over=.18, t=.09, tails=0, both=(1, 0)); b.pop()
    # planting along the front, ivy on the west corner
    for x in (-6.6, -5.1, -3.6, 3.6, 5.1, 6.6):
        leafy(b, (x, -Y - .75, .35), (1.45, .85, .85), 70, IVY, .16, rough=.22)
        for _ in range(9): u, v = b.r.uniform(-.55, .55), b.r.uniform(-.3, .2); flower(b, (x + u, -Y - .85 + v, .80 - .25 * abs(u) + .1 * v), .07, b.r.choice(['plain_a48fcf_r80_m0', 'plain_f1ead8_r80_m0', 'plain_b9a7dd_r80_m0']), 5)
    ivy(b, lambda: ((lambda q, h: (V(-X - .15, -Y + q, h), V(-1, 0, 0)))(4.4 * b.r.random() ** 1.6, .4 + b.r.random() * 4.6 * (b.r.random() ** .5))), 520, .22)
    b.cbox((0, 0, 3), (2 * X + .3, 2 * Y + .3, 7.6)); b.cbox((0, Fy + 1, 3), (2 * w + .3, 2.3, 7.6)); b.empty('door_front', (0, Fy - 1.2, .27))

def tack_shop(b):
    X, Y = 4.2, 3.8; E = 3.5; R = 6.6; plinth(b, -X, X, -Y, Y, .40, cap=True); g = [(0, E), (X, R), (2 * X, E)]
    facade(b, (-X, -Y), (X, -Y), .40, g, [('w', 1.65, .85, 2.2, 1.65, 4, 3), ('w', 6.75, .85, 2.2, 1.65, 4, 3), ('d', X, 1.45, 2.65, True), ('w', X, 4.15, 1.1, 1.15, 2, 2)], PLANK_L, dm=BLUE, lintel=None, sill=BEAM_L, curtain=None)
    facade(b, (X, Y), (-X, Y), .40, g, [('w', 2.2, 1.2, 1.0, 1.2, 2, 2), ('w', 6.2, 1.2, 1.0, 1.2, 2, 2)], PLANK_L); [facade(b, p, q, .40, E, [('w', 2.0, 1.2, 1.0, 1.2, 2, 2), ('w', 5.4, 1.2, 1.0, 1.2, 2, 2)], PLANK_L, shut=BLUE) for p, q in (((X, -Y), (X, Y)), ((-X, Y), (-X, -Y)))]
    for sx in (-1, 1):
        for sy in (-1, 1): b.box((sx * (X + .08), sy * (Y + .08), E / 2 + .2), (.24, .24, E - .4), BEAM, .025, 'z')
    b.gable_roof(X + .15, E - .02, R, -Y - .7, Y + .5, over=.5, t=.15, tails=.8); chimney(b, 2.2, 1.6, 4.2, 7.0, .7, .6, 1)
    # painted shop-front: pilasters, fascia, window displays
    f = -Y - .15; b.box((0, f - .07, 3.02), (8.2, .14, .42), BLUE, .02, 'x'); b.box((0, f - .10, 3.26), (8.4, .24, .07), WHITE, .015, 'x'); b.box((0, f - .09, 2.80), (8.3, .20, .05), WHITE, .012, 'x'); [b.star((x, f - .145, 3.02), .13, BRASS, t=.025) for x in (-3.3, 0, 3.3)]
    for x in (-3.95, -1.05, 1.05, 3.95): b.box((x, f - .05, 1.6), (.20, .12, 2.4), BLUE, .015, 'z')
    for x in (-2.5, 2.5): b.box((x, f - .04, .62), (2.6, .08, .40), BLUE, .012, 'x'); b.box((x, f - .085, .62), (2.2, .02, .24), WHITE, .006, 'x')
    n = 15; aw = 8.1 / n
    for i in range(n):
        x0 = -4.05 + aw * i; m = 'sv_fabric_canvas__7f93ab' if i % 2 else 'sv_fabric_canvas__fff6e0'; b.grid(lambda u, v: (x0 + aw * u, f - .05 - 1.35 * v, 2.86 - .55 * v - .05 * S_(math.pi * v)), 1, 5, m, (aw, 1.46), flip=True, two=True); b.grid(lambda u, v: (x0 + aw * u, f - 1.40, 2.31 - v * (.10 + .09 * S_(math.pi * u))), 5, 1, m, (aw, .2), flip=True, two=True)
    for x in (-4.0, 4.0): b.cyl((x, f - .02, 2.0), (x, f - 1.38, 2.30), .018, IRON, 6)
    # hanging sign: horseshoe-and-star silhouette
    b.sweep([(3.2, f - .05, 4.35), (3.2, f - .75, 4.40), (3.2, f - 1.35, 4.35)], .05, .05, IRON, up=(1, 0, 0)); b.sweep([(3.2, f - .05, 3.75), (3.2, f - .45, 3.9), (3.2, f - .75, 4.38)], .03, .035, IRON, up=(1, 0, 0)); [b.cyl((3.2, f - y, 4.06), (3.2, f - y, 4.36), .010, IRON, 5) for y in (.62, 1.18)]
    b.prism([(f - .9 + r_ * C_(a), 3.78 + r_ * S_(a)) for a, r_ in [(TAU * k / 20, .44) for k in range(20)]], .06, WHITE, 'yz', at=3.2, bev=.012)
    hs = [(3.2, f - .9 + (.30) * C_(a) * (1 if S_(a) > -.3 else .86), 3.78 + .31 * S_(a)) for a in np.linspace(-math.pi * .36, math.pi * 1.36, 15)]
    for dx, nn in ((.034, 'x+'), (-.034, 'x-')): b.sweep([(p[0] + dx, p[1], p[2]) for p in hs], .075, .016, BRASS, up=(1, 0, 0), bev=.004); b.star((3.2 + dx, f - .9, 3.80), .15, BRASS, nn, t=.018)
    b.push((-3.4, f - .75, 0)); barrel(b); b.pop(); b.push((3.3, f - .7, 0)); hay_bale(b); b.pop(); b.push((3.4, f - .7, .46), rz=.2); crate(b, .55, .40, .30, False); b.pop(); b.lantern((-1.25 + .02, f - .35, 2.02 + .25), .9, name='light_0', hang=.10)
    b.cbox((0, 0, 1.8), (2 * X + .35, 2 * Y + .35, 4.4)); b.empty('door_front', (0, f - .9, 0))

def halftimber(b, p0, p1, z0, z1, xs, braces=(), m=BEAM_D, t=.30):
    d = unit(V(*p1) - V(*p0)); n = V(d[1], -d[0]); L = np.linalg.norm(V(*p1) - V(*p0)); q = V(*p0) + n * (t / 2 + .015); P = lambda u, z: (q[0] + d[0] * u, q[1] + d[1] * u, z); N = (n[0], n[1], 0)
    for z in (z0, z1): b.beam(P(-.15, z), P(L + .15, z), .09, .18, m, .016) 
    for u in xs: b.beam(P(u, z0), P(u, z1), .16, .08, m, .016, up=N)
    for a, c, za, zb in braces: b.beam(P(a, za), P(c, zb), .14, .07, m, .014, up=N)
def cottage_a(b):
    X, Y = 3.9, 3.1; E = 2.9; R = 5.9; plinth(b, -X, X, -Y, Y, .55); k = dict(shut=SAGE, lintel=None, sill=BEAM_L)
    facade(b, (-X, -Y), (X, -Y), .55, E, [('w', 1.45, 1.15, .95, 1.15, 2, 2), ('d', 3.9, 1.35, 2.42), ('w', 6.35, 1.15, .95, 1.15, 2, 2)], PLASTER, **k); facade(b, (X, Y), (-X, Y), .55, E, [('w', 2.0, 1.15, .95, 1.15, 2, 2), ('w', 5.8, 1.15, .95, 1.15, 2, 2)], PLASTER, **k)
    for p, q in (((X, -Y), (X, Y)), ((-X, Y), (-X, -Y))): facade(b, p, q, .55, [(0, E), (Y, R), (2 * Y, E)], [('w', Y, 1.15, .95, 1.15, 2, 2), ('w', Y, 3.45, .85, 1.0, 2, 2)], PLASTER, lintel=None, sill=BEAM_L); halftimber(b, p, q, .66, E, [0.0, 1.9, 4.3, 2 * Y], [(.12, 1.75, .75, 2.75), (2 * Y - .12, 2 * Y - 1.75, .75, 2.75)]); halftimber(b, p, q, E + .01, E + .02, [], [(1.4, 1.4, E, 4.15), (2 * Y - 1.4, 2 * Y - 1.4, E, 4.15), (2.45, 2.45, 3.3, 5.1), (3.75, 3.75, 3.3, 5.1)])
    halftimber(b, (-X, -Y), (X, -Y), .66, E - .12, [0, .35, 2.55, 3.1, 4.7, 5.25, 7.45, 2 * X]); halftimber(b, (X, Y), (-X, Y), .66, E - .12, [0, .9, 3.1, 4.7, 6.9, 2 * X])
    xroof(b, Y + .15, E - .02, R, -X - .45, X + .45, over=.5, t=.17, tails=.8); chimney(b, X + .35, .0, -.6, 7.0, .8, 1.5, 2)
    b.push((0, -Y - .15, 0)); [b.sweep([(s * .95, -.05, 1.9), (s * .95, -.35, 2.05), (s * .95, -.75, 2.45)], .09, .10, BEAM, up=(1, 0, 0)) for s in (-1, 1)]; b.gable_roof(.95, 2.52, 3.05, -1.05, .0, over=.22, t=.09, tails=0, both=(1, 0)); [b.box((s * .95, -.5, 2.47), (.10, 1.0, .10), BEAM, .012, 'y') for s in (-1, 1)]; b.star((0, -.98, 2.72), .10, BRASS, t=.02); b.wall((-.95, -.92), (.95, -.92), 2.46, [(0, 2.52), (.95, 3.04), (1.9, 2.52)], .06, [], PLANK_L); b.lantern((.85, -.42, 2.1), .8, hang=.12, name='light_0'); b.pop()
    for x in (-2.45, 2.45):
        b.box((x, -Y - .38, .88), (1.15, .28, .24), BEAM, .015, 'x'); leafy(b, (x, -Y - .40, 1.05), (1.15, .34, .26), 46, IVY, .12)
        for i in range(12): flower(b, (x + b.r.uniform(-.5, .5), -Y - .42 + b.r.uniform(-.13, .1), 1.17 + b.r.uniform(-.02, .05)), .05, b.r.choice(['plain_d98a96_r80_m0', 'plain_f1ead8_r80_m0', 'plain_a48fcf_r80_m0']))
    ivy(b, lambda: ((lambda q, h: (V(-X + q, -Y - .15, h), V(0, -1, 0)))(.9 * b.r.random() ** 1.5, .2 + 2.6 * b.r.random())), 150, .18)
    b.cbox((0, 0, 1.6), (2 * X + .35, 2 * Y + .35, 4.2)); b.cbox((X + .35, 0, 3), (.8, 1.5, 7)); b.empty('door_front', (0, -Y - 1.0, 0))
def cottage_b(b):
    X, Y = 3.1, 4.2; E = 4.3; R = 7.2; k = dict(shut=BLUE, lintel=BEAM, sill=CAP); mz = 2.6; g = [(0, E), (X, R), (2 * X, E)]; plinth(b, -X, X, -Y, Y, .30, cap=False)
    G = {(-1, 0): [('w', 1.6, 1.05, 1.0, 1.15, 2, 2), ('d', 4.3, 1.35, 2.42)], (1, 0): [('w', 1.7, 1.05, 1.0, 1.15, 2, 2), ('w', 4.5, 1.05, 1.0, 1.15, 2, 2)], (0, 1): [('w', 2.2, 1.05, 1.0, 1.15, 2, 2), ('w', 6.2, 1.05, 1.0, 1.15, 2, 2)], (0, -1): [('w', 6.4, 1.05, 1.0, 1.15, 2, 2)]}
    U = {(-1, 0): [('w', X, 3.3, 1.3, 1.25, 3, 2), ('w', X, 5.35, .6, .75, 2, 2)], (1, 0): [('w', X, 3.3, 1.0, 1.15, 2, 2)], (0, 1): [('w', 2.2, 2.95, .95, .95, 2, 2), ('w', 6.2, 2.95, .95, .95, 2, 2)], (0, -1): [('w', 6.2, 2.95, .95, .95, 2, 2)]}
    for q, (p0, p1) in {(-1, 0): ((-X, -Y), (X, -Y)), (1, 0): ((X, Y), (-X, Y)), (0, 1): ((X, -Y), (X, Y)), (0, -1): ((-X, Y), (-X, -Y))}.items():
        facade(b, p0, p1, .30, mz, G[q], STONE, t=.36, **k); facade(b, p0, p1, mz, g if q[0] else E, U[q], PLANK_L, t=.30, shut=BLUE if not q[0] else None, lintel=BEAM_L, sill=BEAM_L); d = unit(V(*p1) - V(*p0)); n = V(d[1], -d[0]); c = (V(*p0) + V(*p1)) / 2 + n * .19; L = np.linalg.norm(V(*p1) - V(*p0)); b.box((c[0], c[1], mz + .02), tuple(np.abs(d) * (L + .46) + np.abs(n) * .12) + (.20,), BEAM, .018)
    for sx in (-1, 1):
        for sy in (-1, 1): b.quoins(sx * (X + .18), sy * (Y + .18), .0, mz - .1, DRESS, .44, sx=sx, sy=sy); b.box((sx * (X + .09), sy * (Y + .09), (mz + E) / 2 + .1), (.20, .20, E - mz - .1), BEAM, .02, 'z')
    b.gable_roof(X + .15, E - .02, R, -Y - .55, Y + .45, over=.5, t=.16, tails=.8); bargestar(b, -Y - .17, 6.42, .17); chimney(b, 1.3, 2.4, 5.3, 8.1, .8, .65, 2)
    # lean-to wing on the west side
    x0 = -X - 2.4; ys = (-.8, Y - .3); xt = -X - .1
    plinth(b, x0, xt - .3, *ys, .30, cap=False); facade(b, (x0, ys[1]), (x0, ys[0]), .30, 2.0, [('w', 2.35, .95, 1.3, .85, 3, 1)], STONE, lintel=BEAM); facade(b, (x0, ys[0]), (xt, ys[0]), .30, [(0, 2.0), (2.3, 3.05)], [('d', 1.15, 1.2, 2.15)], STONE, dm=BLUE); facade(b, (xt, ys[1]), (x0, ys[1]), .30, [(0, 3.05), (2.3, 2.0)], [], STONE)
    P = lambda x, o: (x, 0, 2.0 + (x - x0) * .457 + o); a, c = x0 - .45, xt + .02
    for o, m, fl in ((.14, SLATE, 1), (0, PLANK_D, -1)): b.poly([(a, ys[0] - .35, P(a, o)[2]), (c, ys[0] - .35, P(c, o)[2]), (c, ys[1] + .35, P(c, o)[2]), (a, ys[1] + .35, P(a, o)[2])], [[0, 1, 2, 3][::fl]], m, grain=(1, 0, .457))
    for y in (ys[0] - .37, ys[1] + .37): b.beam((a - .02, y, P(a, .06)[2]), (c, y, P(c, .06)[2]), .05, .18, BEAM_L, .01, up=(0, 0, 1))
    b.beam((a - .02, ys[0] - .38, P(a, .06)[2]), (a - .02, ys[1] + .38, P(a, .06)[2]), .05, .17, BEAM_L, .01)
    b.push((X + .75, -1.0, 0)); barrel(b, True, False); b.lathe([(.27, .80), (0, .80)], 'plain_3b5259_r8_m0', seg=16); b.pop(); [leafy(b, (x, -Y - .60, .22), (1.1, .65, .6), 44, IVY, .13, rough=.22) for x in (-2.2, 2.6)]; b.push((1.21, -Y - .18, 0)); b.lantern((-1.0 + .9, -.28, 2.05), .85, bracket=math.pi / 2, name='light_0'); b.pop()
    b.cbox((0, 0, 2.2), (2 * X + .4, 2 * Y + .4, 5.2)); b.cbox(((x0 + xt) / 2, sum(ys) / 2, 1.0), (xt - x0 + .3, ys[1] - ys[0] + .3, 2.8)); b.empty('door_front', (1.2, -Y - 1.0, 0))

# ------------------------------------------------ yard buildings
def frame_bay(b, X, E, R, y, m=BEAM, p=.20, z0=-.5, tie=None, king=True, brace=.9):
    sl = (R - E) / X; tie = tie or E - .1
    for s in (-1, 1): b.box((s * X, y, (E + z0) / 2), (p, p, E - z0), m, .022, 'z'); b.box((s * X, y, .06), (p + .12, p + .12, .36), CAP, .025); b.cbox((s * X, y, E / 2), (p, p, E)); b.beam((s * .02, y, R - .13), (s * (X + .15), y, E - .12 - .15 * sl), .13, .20, m, .016, up=(s * sl, 0, 1)); b.sweep([(s * (X - .06 - brace * (1 - C_(t))), y, tie - .08 - brace + brace * S_(t)) for t in np.linspace(0, math.pi / 2, 6)], .12, .11, BEAM_L, up=(0, 1, 0), bev=.014)
    b.box((0, y, tie), (2 * X + .3, .15, .22), m, .018, 'x')
    if king: b.box((0, y, (tie + R) / 2 - .1), (.15, .14, R - tie - .2), m, .016, 'z'); [b.beam((s * .05, y, tie + (R - tie) * .22), (s * X * .48, y, R - .48 * X * sl - .20), .10, .11, BEAM_L, .012, up=(0, 1, 0)) for s in (-1, 1)]
def barn_hay(b):
    b.q = .6
    X, Y = 4.4, 5.6; E = 4.2; R = 7.4; g = [(0, E), (X, R), (2 * X, E)]
    for p, q, tp in (((X, -Y), (X, Y), E), ((X, Y), (-X, Y), g), ((-X, Y), (-X, -Y), E)): b.wall(p, q, -.6, .7, .34, [], STONE, ends=True); b.wall(p, q, .7, tp, .14, [(X - .6, X + .6, 4.6, 5.8)] if tp is g else [], PLANK, PLANK_D, ends=True)
    b.push((0, Y + .07, 4.6), rz=math.pi); b.box((0, -.05, .6), (1.25, .06, 1.25), WHITE, .01); boards(b, -.56, .56, -.085, .6, 1.1, .02, SAGE, 5); b.pop(); b.quad([(-.62, Y - .075, 4.58), (.62, Y - .075, 4.58), (.62, Y - .075, 5.82), (-.62, Y - .075, 5.82)], PLANK)
    b.wall((-X, -Y), (X, -Y), 4.0, g, .14, [(X - .75, X + .75, 4.7, 5.9)], PLANK, PLANK_D)       # gable board over the open front
    b.box((0, -Y - .04, 4.02), (2 * X + .4, .24, .28), BEAM, .025, 'x'); b.box((0, -Y - .30, 6.35), (.16, 1.3, .16), BEAM, .02, 'y'); b.cyl((0, -Y - .82, 6.28), (0, -Y - .82, 5.45), .012, ROPE, 5); b.lathe([(0, -.03), (.10, -.03), (.12, 0), (.10, .03), (0, .03)], IRON, (0, -Y - .82, 6.12), 12, 'x'); b.tube([(0, -Y - .82, 5.45), (.06, -Y - .82, 5.36), (.02, -Y - .82, 5.28), (-.05, -Y - .82, 5.33)], .014, IRON, 6)
    b.box((0, -Y - .085, 5.3), (1.7, .05, .12), BEAM_L, .01); [b.box((s * .81, -Y - .085, 5.3), (.12, .06, 1.4), BEAM_L, .01) for s in (-1, 1)]; b.box((0, -Y - .085, 5.96), (1.75, .06, .13), BEAM_L, .01); b.box((0, -Y - .085, 4.64), (1.75, .06, .13), BEAM_L, .01)
    for y in (-Y + .08, -1.9, 1.9, Y - .16): frame_bay(b, X - .17, E, R, y, tie=4.02, king=abs(y) < 5, brace=.8)
    for s in (-1, 1): [b.box((s * X * f, 0, R - (R - E) * f - .22), (.13, 2 * Y - .2, .17), BEAM, .014, 'y') for f in (.5,)]; b.cbox((s * X, 0, 2), (.3, 2 * Y + .2, 5)); [b.box((s * (X + .09), y, 2.4), (.10, .16, 3.4), BEAM, .014, 'z') for y in (-Y + .05, -1.9, 1.9, Y - .05)]
    b.gable_roof(X + .07, E, R, -Y - .75, Y + .5, over=.55, t=.15, tails=.9); b.star((0, -Y - .09, 6.72), .24, BRASS, t=.04); b.cbox((0, Y, 2.5), (2 * X, .3, 6)); b.cbox((0, -Y, 5.2), (2 * X, .2, 2.2)); b.box((0, 0, -.18), (2 * X - .1, 2 * Y - .1, .40), 'sv_cobble', 0, 'y'); b.cbox((0, 0, -.18), (2 * X, 2 * Y, .40))
    b.q = .4; r = b.r
    for ix in range(4):      # stacked bales, stepped down to the front
        for iy in range(5):
            for iz in range(max(1, 6 - iy - (ix % 2) - (2 if ix == 3 else 0))):
                b.push((-3.4 + 1.06 * ix + r.uniform(-.03, .03), 4.9 - .54 * iy + r.uniform(-.03, .03), .02 + .455 * iz), rz=r.uniform(-.04, .04)); hay_bale(b, False); b.pop()
    for i in range(4): b.cbox((-1.8, 4.9 - .54 * i, (6 - i) * .23), (4.4, .54, (6 - i) * .455))
    for sg, x, y in ((1, 2.6, 2.6),): b.grid(lambda u, v: (x + (u - .5) * 3.0, y + (v - .5) * 4.6, .0 + 1.35 * (max(0, S_(math.pi * u)) * max(0, S_(math.pi * v))) ** .7 + .06 * S_(u * 15 + v * 11)), 18, 22, HAY); b.cmesh([(x - 1.3, y - 2, 0), (x + 1.3, y - 2, 0), (x + 1.3, y + 2, 0), (x - 1.3, y + 2, 0), (x, y, 1.3)], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
    straws(b, -3.5, 3.5, -5.2, 5, .02, 260); b.push((3.7, -1.5, .02), ry=.14, rz=.2); muck_fork(b); b.pop(); b.push((-3.6, -3.6, .02), rz=.4); hay_bale(b); b.pop(); b.push((3.5, -4.2, .02)); barrel(b); b.pop(); b.lantern((0, -1.9, 3.35), 1.2, hang=.18, name='light_0')
def grooming_shelter(b):
    X, Y = 2.6, 3.6; E = 2.95; R = 4.35
    for y in (-Y, 0, Y): frame_bay(b, X, E, R, y, king=True, brace=.6)
    for s in (-1, 1): b.box((s * X, 0, E - .05), (.16, 2 * Y + .5, .18), BEAM, .018, 'y')
    b.gable_roof(X, E + .10, R + .06, -Y - .6, Y + .6, over=.6, t=.13, tails=.7); b.box((0, 0, -.11), (2 * X + .5, 2 * Y + .5, .30), CAP, .02, 'y'); b.cbox((0, 0, -.11), (2 * X + .5, 2 * Y + .5, .30))
    # half-height boarded back + divider; wash bay north, grooming bay south
    b.push((X, 0, 0), rz=math.pi / 2); boards(b, -Y + .1, Y - .1, 0, .78, 1.36, .05, WARM, 32, bev=.007); b.box((0, 0, 1.48), (2 * Y - .2, .13, .07), BEAM_L, .014, 'x'); [b.box((0, -.045, z), (2 * Y - .2, .04, .12), BEAM, .01, 'x') for z in (.3, 1.15)]; b.cbox((0, 0, .75), (2 * Y, .12, 1.5)); b.pop()
    b.push((.95, 0, 0)); rails(b, 0, 0, .10, 1.3, 3.1, .06, WARM, 6); b.box((-1.55, 0, .75), (.14, .14, 1.55), BEAM, .02, 'z'); b.ball((-1.55, 0, 1.56), .06, BRASS, 10, 6); b.box((0, 0, 1.34), (3.1, .12, .05), BEAM_L, .012, 'x'); b.cbox((0, 0, .7), (3.2, .10, 1.4)); b.pop()
    b.box((.1, 1.8, .045), (.62, .62, .02), IRON, .006); [b.box((.1, 1.8 - .24 + .08 * i, .058), (.52, .03, .012), DARK, 0) for i in range(7)]        # drain
    # hose reel & pipe
    b.push((X - .10, 2.3, 1.0), rz=-math.pi / 2); b.lathe([(.05, -.12), (.24, -.12), (.24, -.10), (.09, -.09), (.09, .02), (.24, .03), (.24, .05), (0, .05)], IRON, (0, -.12, 0), 18, 'y'); [b.tube([((.125 + .018 * j) * C_(a), -.17 + .025 * i, (.125 + .018 * j) * S_(a)) for a in np.arange(16) * TAU / 16], .013, 'plain_54705a_r55_m0', 5, closed=True) for i in range(4) for j in range(2)]; b.pop()
    b.tube([(X - .07, 1.6, 0), (X - .07, 1.6, 2.2), (X - .25, 1.6, 2.35), (X - .7, 1.6, 2.3)], .02, BRASS, 8); b.lathe([(.02, .10), (.09, .02), (.09, 0), (0, 0)][::-1], BRASS, (X - .72, 1.6, 2.19), 14)
    for x, y in ((X, -2.6), (X, -1.2), (X, .9), (X, 2.9)): b.box((x - .10, y, 1.32), (.03, .10, .10), IRON, .006); b.tube([(x - .14 + .02 * S_(a), y + .055 * S_(a), 1.26 + .055 * C_(a)) for a in np.arange(12) * TAU / 12], .009, BRASS, 6, closed=True)
    b.push((X - .28, -1.9, 0), rz=-math.pi / 2); b.box((0, 0, .95), (1.5, .28, .04), BEAM_L, .01, 'x'); [b.beam((x, .15, .70), (x, -.08, .92), .04, .05, BEAM) for x in (-.6, .6)]; b.push((-.4, 0, .97)); bucket(b, BLUE, r=.10, h=.17); b.pop(); b.pop(); b.push((X - .5, -3.1, .04)); bucket(b, fill='plain_3b5259_r8_m0'); b.pop(); b.push((X - .5, 1.0, .04)); bucket(b, BLUE, handle_up=False); b.pop()
    b.lantern((0, 0, 2.28), 1.1, hang=.10, name='light_0'); b.star((0, -Y - .02 - .09, 3.35), .13, BRASS, t=.03); b.empty('groom_spot', (-.4, -1.8, .04)); b.empty('wash_spot', (-.4, 1.8, .04))
def covered_arena(b):
    X, Y = 14.8, 29.8; E = 5.2; R = 10.4; n = 10; sl = (R - E) / X; an = math.atan(sl); b.q = .8
    for i in range(n + 1):
        y = -Y + 2 * Y * i / n; e = i in (0, n)
        for s in (-1, 1):
            b.box((s * X, y, 2.3), (.30, .34, 5.8), BEAM, .03, 'z'); b.box((s * X, y, .05), (.56, .60, .60), CAP, .03); b.box((s * X, y, .40), (.33, .37, .10), IRON, .01); b.cbox((s * X, y, 2.6), (.34, .38, 5.4)); b.beam((0, y, R - .22), (s * (X + .5), y, E - .22 - .5 * sl), .20, .38, BEAM, .022, up=(s * sl, 0, 1))
            b.sweep([(s * (X - .1 - 3.0 * (1 - C_(t))), y, 3.1 + 2.95 * S_(t)) for t in np.linspace(0, math.pi / 2 * .86, 7)], .20, .18, BEAM_L, up=(0, 1, 0), bev=.02)
            b.beam((s * 8.6, y, 6.72), (s * 6.2, y, R - 6.2 * sl - .35), .16, .16, BEAM_L, .015, up=(0, 1, 0)); b.beam((s * 5.4, y, 6.72), (s * 2.8, y, R - 2.8 * sl - .35), .16, .16, BEAM_L, .015, up=(0, 1, 0))
        b.box((0, y, 6.62), (2 * 10.3, .18, .28), BEAM, .02, 'x'); b.box((0, y, 8.35), (.20, .20, 3.4), BEAM, .02, 'z')
        b.star((0, y - .12, 6.62), .24, BRASS, t=.04) if e else None
    for s in (-1, 1):
        for d in (.33, .66, .985): b.box((s * X * d, 0, R - X * d * sl - .16), (.14, 2 * Y + .6, .24), BEAM, .015, 'y')
        # kick boards with white cap
        b.push((s * X, 0, 0), rz=-s * math.pi / 2); rails(b, 0, -.24, .06, 1.20, 2 * Y - .3, .05, WARM, 4, bev=.010); b.box((0, -.22, 1.24), (2 * Y - .1, .16, .06), WHITE, .014, 'x'); b.cbox((0, -.2, .63), (2 * Y, .14, 1.26)); b.pop()
    b.box((0, 0, R - .15), (.2, 2 * Y + .6, .34), BEAM, .02, 'y'); b.push((0, Y, 0), rz=math.pi); rails(b, 0, 0, .06, 1.20, 2 * X - .3, .05, WARM, 4, bev=.010); b.box((0, .0, 1.24), (2 * X - .1, .16, .06), WHITE, .014, 'x'); b.cbox((0, 0, .63), (2 * X, .14, 1.26)); b.pop()
    for s in (-1, 1):       # entrance on -Y, 4.4 m clear
        c = s * (2.2 + X) / 2; L = X - 2.2; b.push((c, -Y, 0)); rails(b, 0, 0, .06, 1.20, L - .1, .05, WARM, 4, bev=.010); b.box((0, 0, 1.24), (L, .16, .06), WHITE, .014, 'x'); b.cbox((0, 0, .63), (L, .14, 1.26)); b.pop(); b.box((s * 2.25, -Y, .85), (.18, .18, 2.0), WHITE, .02, 'z'); b.ball((s * 2.25, -Y, 1.92), .10, BRASS, 12, 8)
    hs = [(s, y0 + .5, y0 + 5.46, 1.3, 3.9) for s in (-1, 1) for y0 in [-Y + 2 * Y * i / n for i in range(n)]]; b.gable_roof(X, E, R, -Y - .8, Y + .8, over=.9, t=.16, under='sv_planks__fff6e6', holes=hs, tails=1.5, slates=False)
    for s, y0, y1, d0, d1 in hs:
        P = lambda y, d, o: (s * (d * C_(an) + S_(an) * o), y, R - d * S_(an) + C_(an) * o); q = [P(y0, d0, .12), P(y1, d0, .12), P(y1, d1, .12), P(y0, d1, .12)]; b.quad(q[::s * -1], GLASS); b.quad(q[::s], GLASS); up = (s * S_(an), 0, C_(an)); [b.beam(P(y, d0, .13), P(y, d1, .13), .06, .08, IRON, 0, up=up) for y in np.linspace(y0, y1, 4)]
    for y in (-Y, Y): b.wall(*(((-6.2, y), (6.2, y)) if y < 0 else ((6.2, y), (-6.2, y))), 6.76, [(0, R - 6.2 * sl - .1), (6.2, R - .1), (12.4, R - 6.2 * sl - .1)], .08, [], PLANK_L)
    for i, y in enumerate(-Y + 2 * Y * k / n for k in (1, 3, 5, 7, 9)): b.lantern((0, y, 5.6), 2.0, hang=.10, name=f'light_{i}')
    for s in (-1, 1): b.cbeam((s * (X + .9), 0, E - .9 * sl + .08), (0, 0, R + .08), 2 * Y + 1.6, .14)

# ------------------------------------------------ mills, light
def tower_window(b, r, a, z, w=.7, h=1.0, tilt=0.0, m=WHITE):
    with b.push((r * C_(a), r * S_(a), z), rz=a + math.pi / 2, rx=-tilt): b.box((0, .0, h / 2), (w + .26, .24, h + .26), BEAM_L, .02, 'z'); b.push((0, -.16, 0)); b.quad([(-w / 2, .02, 0), (w / 2, .02, 0), (w / 2, .02, h), (-w / 2, .02, h)], DARK); b.window(w, h, m, 2, 2, back=False, sill=CAP); b.pop()
def windmill(b):
    n = 8; z0, z1 = 2.6, 9.4; r0, r1 = 2.75, 1.85; a8 = math.pi / 8
    b.push(rz=a8); b.lathe([(3.35, -.8), (3.25, 0), (3.02, z0)], STONE, seg=n, smooth=1); b.lathe([(3.12, z0 - .02), (3.16, z0 + .02), (3.16, z0 + .10), (2.6, z0 + .16)], CAP, seg=n, smooth=1); b.lathe([(r0, z0 + .1), (r1, z1)], PLANK_L, seg=n, smooth=1); 
    for k in range(n): a = TAU * k / n; b.beam((r0 * C_(a), r0 * S_(a), z0 + .1), (r1 * C_(a), r1 * S_(a), z1), .20, .16, WHITE, .02, up=(C_(a), S_(a), 0))
    for z in (4.9, 7.2): t = (z - z0) / (z1 - z0); r = r0 + (r1 - r0) * t; b.lathe([(r + .0, z - .10), (r + .06, z - .09), (r + .055, z + .09), (r - .02, z + .10)], WHITE, seg=n, smooth=1)
    # gallery on brackets
    G = 4.05; b.lathe([(2.6, 2.78), (G, 2.78), (G, 2.90), (2.6, 2.90)], BEAM_L, seg=n, smooth=1)
    for k in range(n):
        a = TAU * k / n; e = V(C_(a), S_(a), 0); b.beam(e * 3.05 + V(0, 0, 1.75), e * 3.85 + V(0, 0, 2.76), .13, .14, BEAM, .015, up=e); b.beam(e * 2.7 + V(0, 0, 2.70), e * 4.0 + V(0, 0, 2.70), .13, .15, BEAM, .015); b.box(tuple(e * 3.92 + V(0, 0, 3.42)), (.10, .10, 1.06), WHITE, .012, 'z'); a2 = TAU * (k + 1) / n; f = V(C_(a2), S_(a2), 0)
        [b.beam(e * 3.92 + V(0, 0, z), f * 3.92 + V(0, 0, z), .06, .08, WHITE, .01) for z in (3.40, 3.90)]; [b.beam(e * 3.92 + (f - e) * 3.92 * t + V(0, 0, 2.9), e * 3.92 + (f - e) * 3.92 * t + V(0, 0, 3.88), .04, .04, WHITE, 0) for t in np.arange(1, 8) / 8]
    b.pop()
    # boat-shaped slate cap
    b.push((0, 0, z1)); b.lathe([(r1 + .12, -.16), (r1 + .22, -.10), (r1 + .22, .08), (r1 + .05, .12)], WHITE, seg=16, smooth=30); hr = lambda t: math.sqrt(max(0, 1 - t * t)); K = [(2.02 * hr(t) ** .8, 1.75 * t) for t in (0, .22, .45, .66, .84, .95, 1)]; b.push(scale=(.92, 1.18, 1)); b.lathe([(r_, z + .10) for r_, z in K], SLATE, seg=16, smooth=60); b.pop(); b.ball((0, 0, 1.92), .12, BRASS, 10, 6)
    b.box((0, -2.05, .75), (.95, .9, .95), BEAM, .04); b.cyl((0, -1.9, .75), (0, -2.95, .75), .20, BEAM_D, 12, .02); b.pop()
    b.push((0, 1.5, z1 + .45)); [b.beam((x, .2, 0), (x * .4, 2.7, -2.0), .10, .12, BEAM_L, .012) for x in (-.6, .6)]; b.beam((0, .3, .2), (0, 3.3, -3.2), .12, .14, BEAM, .014); b.pop()
    hub = (0, -2.95, z1 + .75); b.obj('sails', hub); hx = V(*hub)
    b.lathe([(0, -.22), (.22, -.22), (.27, -.12), (.27, .14), (.22, .2), (0, .2)], BEAM_D, hub, 12, 'y'); b.lathe([(0, -.40), (.07, -.38), (.12, -.30), (.13, -.21)], BRASS, hub, 12, 'y')
    for k in range(4):
        with b.push(hub, ry=k * math.pi / 2 + .25):
            L = 5.6; b.beam((0, -.02, .1), (0, -.02, L), .16, .16, BEAM_L, .02, up=(0, 1, 0)); tw = lambda z: .22 - .035 * z; X0, X1 = .10, 1.25
            for z in np.linspace(1.2, L - .1, 9): b.beam((-.28, -.06 + .28 * tw(z), z), (X1, -.06 - X1 * tw(z), z), .05, .045, WHITE, .006, up=(0, 1, 0))
            for x in (-.26, .45, .85, 1.22): b.sweep([(x, -.06 - x * tw(z), z) for z in np.linspace(1.15, L - .05, 5)], .045, .045, WHITE, up=(0, 1, 0), bev=.006)
            b.grid(lambda u, v: (X0 + (X1 - X0) * u, -.16 - (X0 + (X1 - X0) * u) * tw(1.2 + 4.2 * v) + .05 * S_(math.pi * u) * S_(math.pi * ((v * 4) % 1)), 1.2 + 4.2 * v), 4, 12, CANVAS, (1.15, 4.2), two=True)
    b.obj(None); R = 3.13 * C_(a8)
    b.push((0, -R - .10, 0)); b.box((0, .1, 1.05), (1.7, .5, 2.9), STONE, .03, 'z') ; b.push((0, -.24, .1)); b.door(1.05, 2.05, BLUE); b.pop(); b.pop(); b.star((0, -2.18, 6.0), .30, BRASS, t=.05)
    for k, z in ((0, 3.9), (4, 3.9), (2, 5.6)): a = k * math.pi / 4; t = (z - z0) / (z1 - z0); tower_window(b, (r0 + (r1 - r0) * t) * C_(a8) - .10, a, z, .7, .95, .09)
    b.push((3.1, -2.2, 0), rz=.4); b.lathe([(0, 0), (.62, 0), (.64, .03), (.64, .17), (.62, .2), (.12, .2), (.12, .12)], CAP, seg=22); b.pop(); b.ccyl((0, 0, -.8), 3.3, 3.6, 8, 3.1); b.ccyl((0, 0, 2.78), 4.05, .12, 8); b.ccyl((0, 0, 2.6), 2.75, 8, 8, 1.8)
def lighthouse(b):
    T = 15.0; rad = lambda z: 2.35 - 1.0 * (z / T) ** .8; n = 28; Z = [0.7, 3.4, 5.6, 8.2, 10.4, 13.0, T]
    b.lathe([(3.1, -1.2), (3.05, .5), (2.95, .62)], STONE, seg=n); b.lathe([(3.05, .55), (3.1, .60), (3.1, .72), (2.2, .78)], CAP, seg=n)
    for i in range(6): zs = np.linspace(Z[i], Z[i + 1], 4); b.lathe([(rad(z), z) for z in zs], 'sv_plaster__fbfaf6' if i % 2 == 0 else 'sv_plaster__8a9cb8', seg=n, smooth=60)
    for z in Z[1:6]: b.lathe([(rad(z), z - .06), (rad(z) + .05, z - .05), (rad(z) + .05, z + .05), (rad(z), z + .06)], WHITE, seg=n)
    G = 2.25; b.lathe([(rad(T) - .02, T - .75), (rad(T) + .10, T - .55), (1.75, T - .18), (G, T - .02), (G + .05, T), (G + .05, T + .12), (G, T + .14), (0, T + .14)], CAP, seg=n, smooth=30)
    for k in range(14): a = TAU * k / 14; e = V(C_(a), S_(a), 0); b.box(tuple(e * 2.15 + V(0, 0, T + .66)), (.05, .05, 1.05), IRON, .006, 'z', rz=a); b.ball(tuple(e * 2.15 + V(0, 0, T + 1.22)), .042, BRASS, 8, 5); b.sweep([tuple(e * r_ + V(0, 0, T + z)) for r_, z in ((1.40, -.80), (1.52, -.50), (1.95, -.14))], .10, .14, IRON, up=(-S_(a), C_(a), 0), bev=.012)
    for z in (.50, .82, 1.15): b.tube(ring(28, 2.15, T + z), .022, IRON, 6, closed=True)
    b.lathe([(1.22, T + .12), (1.22, T + .75), (1.30, T + .78), (1.30, T + .86), (1.1, T + .9)], WHITE, seg=12, smooth=20); zt = T + 2.75
    for k in range(12): a = TAU * k / 12; e = V(C_(a), S_(a), 0); b.beam(e * 1.18 + V(0, 0, T + .85), e * 1.18 + V(0, 0, zt), .06, .07, IRON, .008, up=e)
    for z in (T + 1.8,): b.lathe([(1.17, z - .025), (1.21, z - .025), (1.21, z + .025), (1.17, z + .025)], IRON, seg=12, smooth=1)
    b.lathe([(1.15, T + .85), (1.15, zt)], GLASS, seg=12, smooth=1); b.lathe([(.12, T + .14), (.12, T + 1.15), (.32, T + 1.2), (.32, T + 1.28)], IRON, seg=10); b.lathe([(.20, T + 1.28), (.36, T + 1.5), (.40, T + 1.8), (.36, T + 2.1), (.20, T + 2.32), (0, T + 2.35)], 'emit_ffe2a0', seg=14, smooth=70); [b.lathe([(.41, T + z - .02), (.44, T + z), (.41, T + z + .02)], BRASS, seg=14) for z in (1.5, 1.8, 2.1)]
    b.lathe([(1.12, zt), (1.45, zt), (1.45, zt + .10), (1.35, zt + .14), (1.18, zt + .50), (.80, zt + .92), (.32, zt + 1.18), (.14, zt + 1.24)], 'sv_roof_slate', seg=12, smooth=40); b.lathe([(0, zt - .01), (1.13, zt - .01)][::-1], WHITE, seg=12); b.lathe([(.14, zt + 1.2), (.16, zt + 1.3), (.10, zt + 1.42), (.18, zt + 1.55), (.20, zt + 1.68), (.12, zt + 1.82), (.02, zt + 1.9), (.015, zt + 2.6), (0, zt + 2.6)], BRASS, seg=12); b.star((0, 0, zt + 2.45), .22, BRASS, t=.03); b.star((0, 0, zt + 2.45), .22, BRASS, 'y+', t=.03)
    b.push((0, -2.28, .62)); b.box((0, .12, 1.25), (1.75, .6, 2.6), 'sv_flagstone__f0e6d6', .04, 'z'); b.push((0, -.24, .1)); b.door(1.05, 2.05, BLUE); b.pop(); b.gable_roof(.95, 2.45, 3.0, -.55, .3, over=.12, t=.08, tails=0, both=(1, 0)); b.wall((-.9, -.18), (.9, -.18), 2.4, [(0, 2.45), (.9, 2.97), (1.8, 2.45)], .1, [], PLASTER); b.pop(); steps(b, 1.5, 4, .17, .34, -2.95)
    for a, z in ((-1.57, 6.4), (-1.57, 11.2), (0.4, 4.2), (2.7, 9.0), (1.4, 12.2), (3.6, 4.6)): tower_window(b, rad(z + .5) - .04, a, z, .5, .85, .065)
    # keeper's store hut on the east side
    with b.push((4.3, .4, 0)):
        plinth(b, -1.7, 1.7, -1.5, 1.5, .35, cap=False); facade(b, (-1.7, -1.5), (1.7, -1.5), .35, 2.4, [('w', 1.1, 1.05, .8, .9, 2, 2), ('d', 2.55, 1.05, 2.15)], 'sv_plaster__fbfaf6', dm=BLUE, shut=None); facade(b, (1.7, 1.5), (-1.7, 1.5), .35, 2.4, [], 'sv_plaster__fbfaf6'); [facade(b, p, q, .35, [(0, 2.4), (1.5, 3.75), (3.0, 2.4)], [('w', 1.5, 1.05, .8, .9, 2, 2)], 'sv_plaster__fbfaf6') for p, q in (((1.7, -1.5), (1.7, 1.5)), ((-1.7, 1.5), (-1.7, -1.5)))]; xroof(b, 1.65, 2.38, 3.75, -1.95, 2.05, over=.3, t=.13, tails=.7); b.cbox((0, 0, 1.4), (3.7, 3.3, 3.4))
    b.ccyl((0, 0, -1.2), 3.1, 1.95, 14); b.ccyl((0, 0, .7), 2.35, T - .7, 14, 1.35); b.ccyl((0, 0, T), 2.3, .14, 14); b.empty('light_0', (0, 0, T + 1.8)); b.empty('door_front', (0, -4.6, 0))
def watermill(b):
    b.q = .8
    X, Y = 3.4, 4.0; E = 5.0; R = 8.0; mz = 3.0; g = [(0, E), (X, R), (2 * X, E)]; W = lambda u, z, w=.95, h=1.15: ('w', u, z, w, h, 2, 2); plinth(b, -X, X, -Y, Y, .35, cap=False)
    F = [((-X, -Y), (X, -Y), [W(1.4, 1.1), ('d', 4.1, 1.45, 2.55)], [W(1.8, 3.6), W(5.0, 3.6), ('w', X, 5.7, .8, .95, 2, 2)], 1), ((X, -Y), (X, Y), [], [W(1.4, 3.5), W(6.6, 3.5)], 0), ((X, Y), (-X, Y), [W(1.7, 1.1), W(5.1, 1.1)], [W(3.4, 3.6)], 1), ((-X, Y), (-X, -Y), [W(2, 1.1), W(6, 1.1)], [W(2, 3.5), W(6, 3.5)], 0)]
    for p, q, lo, hi, gb in F:
        facade(b, p, q, .35, mz, lo, STONE, t=.38, lintel=BEAM); facade(b, p, q, mz, g if gb else E, hi, PLANK_L, t=.28, lintel=BEAM_L, sill=BEAM_L, shut=SAGE if not gb else None); d = unit(V(*q) - V(*p)); n = V(d[1], -d[0]); c = (V(*p) + V(*q)) / 2 + n * .19; b.box((c[0], c[1], mz + .02), tuple(np.abs(d) * (np.linalg.norm(V(*q) - V(*p)) + .5) + np.abs(n) * .14) + (.22,), BEAM, .02)
    for sx in (-1, 1):
        for sy in (-1, 1): b.quoins(sx * (X + .19), sy * (Y + .19), 0, mz - .1, DRESS, .46, sx=sx, sy=sy); b.box((sx * (X + .09), sy * (Y + .09), (mz + E) / 2 + .1), (.2, .2, E - mz - .1), BEAM, .02, 'z')
    b.gable_roof(X + .14, E - .02, R, -Y - .6, Y + .5, over=.5, t=.16, tails=.8); chimney(b, -1.6, 2.0, 5.8, 8.6, .75, .65, 2); bargestar(b, -Y - .16, 7.1, .18)
    # wheel on +X
    ax = (X + 1.05, .3, 1.75); r = 2.35; b.obj('wheel', ax); hw = .52; N = 20
    with b.push(ax):
        for s in (-1, 1):
            b.sweep([(s * hw, r * C_(TAU * k / N), r * S_(TAU * k / N)) for k in range(N)], .28, .07, BEAM, up=(1, 0, 0), closed=True, bev=.012); b.sweep([(s * (hw + .04), (r + .12) * C_(TAU * k / N), (r + .12) * S_(TAU * k / N)) for k in range(N)], .06, .012, IRON, up=(1, 0, 0), closed=True, bev=.003)
            for k in range(8): a = TAU * k / 8; b.beam((s * hw * .85, .15 * C_(a), .15 * S_(a)), (s * hw, (r - .1) * C_(a), (r - .1) * S_(a)), .13, .10, BEAM_L, .014, up=(1, 0, 0))
        for k in range(N): a = TAU * (k + .5) / N; b.push(rx=a); b.box((0, r - .02, -.02), (2 * hw, .42, .035), BEAM_L, .008, 'x', rx=.35); b.pop(); b.push(rx=a); b.box((0, r - .20, .16), (2 * hw, .035, .56), BEAM_D, .008, 'x'); b.pop()
        b.cyl((-.75, 0, 0), (.80, 0, 0), .16, BEAM_D, 14, .02); [b.lathe([(.165, x - .05), (.19, x - .04), (.19, x + .04), (.165, x + .05)], IRON, seg=14, axis='x') for x in (-.55, 0, .55)]; b.ball((.80, 0, 0), .09, BRASS, 10, 6)
    b.obj(None); xo = X + 1.95; b.box((xo, .3, .10), (.45, 1.0, 2.6), STONE, .04, 'z'); b.box((xo, .3, 1.46), (.55, 1.1, .12), CAP, .02); b.box((X + .24, .3, 1.75), (.20, .7, .7), BEAM, .03)
    # launder feeding the top of the wheel from the back
    zc = 4.42
    for s in (-1, 1): b.box((X + 1.05 + s * .42, 3.9, zc + .18), (.06, 7.0, .42), BEAM, .012, 'y')
    b.box((X + 1.05, 7.38, zc + .18), (.9, .06, .42), BEAM, .012, 'x'); b.box((X + 1.05, 3.9, zc), (.9, 7.0, .06), BEAM_D, .012, 'y'); b.quad([(X + .66, .42, zc + .26), (X + 1.44, .42, zc + .26), (X + 1.44, 7.4, zc + .26), (X + .66, 7.4, zc + .26)], 'plain_4c6a70_r8_m0')
    for y in (3.6, 5.4, 7.1): [b.beam((X + 1.05 + s * .75, y, -.8), (X + 1.05 + s * .40, y, zc - .02), .14, .14, BEAM, .018) for s in (-1, 1)]; b.box((X + 1.05, y, zc - .10), (1.2, .14, .16), BEAM, .016, 'x'); b.beam((X + .45, y, .5), (X + 1.62, y, 3.3), .09, .09, BEAM_L, .012, up=(0, 1, 0)); b.cbox((X + 1.05, y, 2), (1.3, .16, 5))
    b.push((-2.7, -Y - .75, 0)); barrel(b); b.pop()
    for x, y, a in ((-1.95, .55, .2), (-1.45, .62, -.3), (-1.85, 1.0, .7)):       # flour sacks
        with b.push((x, -Y - y, 0), rz=a): b.grid(lambda u, v: (.26 * C_(TAU * u) * (1 - .3 * v ** 4), .18 * S_(TAU * u) * (1 - .3 * v ** 4), .55 * v), 12, 5, 'sv_fabric_canvas__e2cfa8', (1.3, .55)); b.quad([(.182 * C_(TAU * k / 12), .126 * S_(TAU * k / 12), .55) for k in range(12)], 'sv_fabric_canvas__e2cfa8')
    ivy(b, lambda: ((lambda q, h: (V(-X - .19, Y - q, h), V(-1, 0, 0)))(2.6 * b.r.random() ** 1.6, 2.9 * b.r.random())), 230, .2)
    b.cbox((0, 0, 2.5), (2 * X + .4, 2 * Y + .4, 5.6)); b.cbox((X + 1.05, .3, 1.75), (1.3, 5.2, 5.2)); b.cbox((xo, .3, .1), (.45, 1, 2.6)); b.empty('door_front', (.7, -Y - 1.0, 0))

# ------------------------------------------------ landmarks
def ruin_tower(b):
    from mathutils import noise
    ro, ri = 3.3, 2.6; n = 56; gap = math.radians(15); a0 = -math.pi / 2 + gap; a1 = 1.5 * math.pi - gap; A = np.linspace(a0, a1, n + 1); r = b.r
    top = lambda a: max(1.7, 5.4 + 3.4 * C_(a - 2.0) + 1.3 * noise.noise(Vector((a * 1.7, 3.1, 0))) + .7 * noise.noise(Vector((a * 5, 7, 0)))); T = [round(top(a) / .28) * .28 for a in A]; Z = [-.8, 0] + [.7 * i for i in range(1, 16)]
    wins = [(12, 15, 2.8, 4.2), (30, 33, 3.5, 4.9), (41, 44, 2.8, 4.2)]; wins = [w for w in wins if min(T[w[0]:w[1]]) > w[3] + .5]
    for rr, sg in ((ro, 1), (ri, -1)):
        vs, fs, uv = [], [], []
        for i in range(n):
            for j in range(len(Z) - 1):
                za, zb, ta, tb = Z[j], Z[j + 1], T[i], T[i]
                if za >= max(ta, tb) - .01 or any(w[0] <= i < w[1] and w[2] - .05 < (za + zb) / 2 < w[3] for w in wins): continue
                wob = lambda a, z: rr * (1 - .012 * max(z, 0)) + .05 * noise.noise(Vector((a * 4, z * 1.1, rr))); q = [(A[i], za), (A[i + 1], min(za, tb)), (A[i + 1], min(zb, tb)), (A[i], min(zb, ta))]; k = len(vs); vs += [(wob(a, z) * C_(a), wob(a, z) * S_(a), z) for a, z in q]; f = [k, k + 1, k + 2, k + 3]; uu = [(a * rr / 2, z / 2) for a, z in q]
                if sg < 0: f = f[::-1]; uu = uu[::-1]
                fs.append(f); uv += uu
        b.poly(vs, fs, STONE, uvs=uv)       # flat facets of ~35 cm: reads as rough masonry
    P = lambda a, q, z: (q * (1 - .012 * max(z, 0)) * C_(a), q * (1 - .012 * max(z, 0)) * S_(a), z)
    for i in range(n): b.quad([P(A[i], ri - .02, T[i]), P(A[i], ro + .02, T[i]), P(A[i + 1], ro + .02, T[i]), P(A[i + 1], ri - .02, T[i])], MOSS)
    for i in range(n - 1):       # risers between the broken steps
        if abs(T[i] - T[i + 1]) > .01: lo, hi = sorted((T[i], T[i + 1])); b.quad([P(A[i + 1], ri, lo), P(A[i + 1], ro, lo), P(A[i + 1], ro, hi), P(A[i + 1], ri, hi)][::1 if T[i] < T[i + 1] else -1], STONE)
    for a, s in ((a0, -1), (a1, 1)): b.quad([P(a, ri, -.8), P(a, ro, -.8), P(a, ro, T[0 if s < 0 else n - 1]), P(a, ri, T[0 if s < 0 else n - 1])][::-s], STONE)
    for w0, w1, z0, z1 in wins:
        p, q = A[w0], A[w1]
        for f in ([P(p, ro, z0), P(p, ri, z0), P(p, ri, z1), P(p, ro, z1)], [P(q, ri, z0), P(q, ro, z0), P(q, ro, z1), P(q, ri, z1)], [P(p, ro, z0), P(q, ro, z0), P(q, ri, z0), P(p, ri, z0)], [P(p, ri, z1), P(q, ri, z1), P(q, ro, z1), P(p, ro, z1)]): b.quad(f, STONE)
        m = (p + q) / 2; b.push(P(m, (ro + ri) / 2, z0 - .02), rz=m + math.pi / 2); b.box((0, 0, 0), (1.25, .95, .14), CAP, .03, 'x'); b.box((0, 0, z1 - z0 + .10), (1.45, .92, .24), CAP, .035, 'x'); b.pop()
    for k in range(12): t = k / 11; a = math.pi * t; b.push((1.12 * C_(a), -(ro + ri) / 2 - .02, 1.75 + .95 * S_(a)), ry=-(a - math.pi / 2)); b.box((0, 0, 0), (.27, .92, .42), CAP, .03, 'z'); b.pop()        # surviving entrance arch
    for s in (-1, 1): [b.box((s * 1.12, -(ro + ri) / 2 - .02, -.2 + .36 * i), (.44 - .05 * (i % 2), .92, .34), CAP, .03, 'x') for i in range(6)]; b.cbox((s * 1.05, -2.95, .8), (.45, .9, 2.4))
    for i in range(0, n, 1):       # broken crown stones
        if r.random() < .75: b.rock(P((A[i] + A[i + 1]) / 2, (ro + ri) / 2 + r.uniform(-.12, .12), T[i] + .08), (r.uniform(.3, .55), r.uniform(.35, .6), r.uniform(.2, .36)), r.choice([MOSS, 'sv_rock_mossy__f2e6d2']), 1, .12, rz=A[i])
    for i in range(20): a = r.uniform(-1.6, 1.0) if i < 14 else r.uniform(0, 6.3); q = r.uniform(3.6, 5.4) if i < 15 else r.uniform(0, 2.0); s = r.uniform(.3, .75); b.rock((q * C_(a), q * S_(a), s * .22), (s, s * .8, s * .65), r.choice([MOSS, 'sv_rock_mossy__f2e6d2']), 2, .14, rz=r.uniform(0, 6))
    for i in range(10): a = 2.3 + i * .24; b.push((ri * .88 * C_(a), ri * .88 * S_(a), .16 + .30 * i), rz=a); b.box((0, 0, 0), (.85, .60, .20), CAP, .03, 'x'); b.cbox((0, 0, 0), (.85, .62, .2)); b.pop()     # stair stubs
    b.lathe([(ri + .1, .02), (0, .06)], 'sv_cobble', seg=24, smooth=80)
    def iv(c, w): return lambda: ((lambda a, h: (V(*P(a, ro + .02, h * T[int(np.clip(np.searchsorted(A, a), 0, n))])), V(C_(a), S_(a), .15)))(np.clip(c + r.gauss(0, w), a0, a1), r.random() ** .8 * 1.0))
    ivy(b, iv(1.9, .30), 1050, .26); ivy(b, iv(3.4, .22), 420, .24); ivy(b, iv(.1, .16), 200, .22); [leafy(b, (3.7 * C_(a), 3.7 * S_(a), .15), (1.0, .8, .6), 40, IVY, .18, core=False) for a in (.3, 1.6, 2.4, 3.6, 4.2)]
    b.box((.9, 1.2, .55), (.9, .55, .9), CAP, .05, rz=.4); b.star((.79, .93, .60), .2, BRASS, t=.04)
    for i in range(0, n, 4): m = (A[i] + A[i + 4]) / 2; h = min(T[i:i + 5]); b.cbox((2.95 * C_(m), 2.95 * S_(m), h / 2 - .2), (.75, 1.32 * 1.0, h + .4), rz=m)
def stone_circle(b):
    n = 9; R = 6.0; r = b.r
    for k in range(n):
        a = TAU * k / n + math.pi / 2; h = [3.1, 2.8, 2.5, 3.0, 2.4, 2.9, 2.6, 0, 2.9][k]; w = r.uniform(.95, 1.25); d = r.uniform(.5, .65); p = (R * C_(a), R * S_(a))
        if h == 0: b.push((p[0], p[1], .32), rz=a + .5, rx=math.pi / 2 - .08); b.rock((0, 0, 0), (1.15, .62, 2.7), MOSS, 3, .09); b.pop(); b.cbox((p[0], p[1], .3), (1.1, 2.6, .6), rz=a + .5); continue
        with b.push((p[0], p[1], h / 2 - .3), rz=a + math.pi / 2, rx=r.uniform(-.05, .05), ry=r.uniform(-.05, .05)):
            b.rock((0, 0, 0), (w, d, h + .6), r.choice([MOSS, 'sv_rock_mossy__f2e6d2', 'sv_rock_mossy__e4e6ea']), 3, .10); b.cbox((0, 0, 0), (w * .9, d * .9, h + .5))
        q = 1 - (d / 2 + .005) / R; b.star((p[0] * (q - .012), p[1] * (q - .012), h * .60), .17, BRASS, 'y-' if abs(p[1]) > abs(p[0]) and p[1] > 0 else 'y+' if abs(p[1]) > abs(p[0]) else 'x-' if p[0] > 0 else 'x+', t=.05) if k in (0,) else None
        leafy(b, (p[0], p[1], .08), (w + .6, d + .6, .35), 36, IVY, .15, core=False)
    p, q = [(R * C_(TAU * k / n + math.pi / 2), R * S_(TAU * k / n + math.pi / 2)) for k in (0, 1)]; m = (V(*p) + V(*q)) / 2; b.push((m[0], m[1], 3.02), rz=math.atan2(q[1] - p[1], q[0] - p[0]), ry=.07); b.rock((0, 0, .12), (5.3, .85, .55), MOSS, 3, .07); b.cbox((0, 0, .12), (5.1, .75, .5)); b.pop()
    # paved star at the centre
    b.lathe([(2.05, -.15), (2.05, .05), (2.0, .08), (0, .09)], CAP, seg=24); b.star((0, 0, .10), 1.55, 'sv_flagstone__f7e2b4', 'z+', t=.05); b.lathe([(1.70, .06), (1.72, .11), (1.80, .11), (1.82, .06)], BRASS, seg=32); b.rock((0, 0, .45), (.95, .95, .95), 'sv_rock_mossy__f2e6d2', 3, .07); b.lathe([(.32, .86), (.32, .93), (.28, .95), (0, .95)], CAP, seg=16); b.star((0, 0, .95), .26, BRASS, 'z+', t=.05); b.ccyl((0, 0, -.1), 2.05, .18, 12); b.cbox((0, 0, .45), (.8, .8, 1.0))
    for i in range(14): a, d = r.uniform(0, 6.3), r.uniform(2.4, 7.6); s = r.uniform(.2, .45); b.rock((d * C_(a), d * S_(a), s * .2), (s, s * .8, s * .6), MOSS, 2, .14)
def gazebo(b):
    n = 8; R = 2.5; a8 = math.pi / 8; b.push(rz=a8); b.lathe([(R + .30, -.6), (R + .30, .30), (R + .26, .34), (R + .22, .34)], STONE, seg=n, smooth=1); b.lathe([(R + .36, .27), (R + .38, .30), (R + .38, .37), (R + .34, .40), (0, .40)], CAP, seg=n, smooth=20); P = [V(R * C_(TAU * k / n), R * S_(TAU * k / n), 0) for k in range(n)]
    for k in range(n):
        p, q = P[k], P[(k + 1) % n]; e = unit(p); b.box(tuple(p + V(0, 0, 1.62)), (.16, .16, 2.5), WHITE, .018, 'z', rz=TAU * k / n); b.box(tuple(p + V(0, 0, .50)), (.22, .22, .22), WHITE, .015, rz=TAU * k / n); b.box(tuple(p + V(0, 0, 2.62)), (.21, .21, .06), BRASS, .01, rz=TAU * k / n); b.cbox(tuple(p + V(0, 0, 1.6)), (.18, .18, 2.6)); b.beam(p + V(0, 0, 2.82), q + V(0, 0, 2.82), .13, .18, WHITE, .015)
        t = unit(q - p); L = np.linalg.norm(q - p)
        for s, o in ((1, p), (-1, q)): b.sweep([o + t * s * (.08 + .5 * (1 - C_(x))) + V(0, 0, 2.22 + .5 * S_(x)) for x in np.linspace(0, math.pi / 2, 6)], .08, .07, WHITE, up=tuple(np.cross(t, V(0, 0, 1))), bev=.01)
        if k != 5:       # railing (side 5 faces -Y: entrance)
            [b.beam(p + V(0, 0, z), q + V(0, 0, z), .07, .07, WHITE, .01) for z in (.60, 1.25)]; [b.beam(p + (q - p) * x + V(0, 0, .60), p + (q - p) * x + V(0, 0, 1.25), .045, .035, LAV if j % 2 else WHITE, 0) for j, x in enumerate(np.linspace(.1, .9, 9))]; m = (p + q) / 2; b.cbox(tuple(m + V(0, 0, .8)), (L, .1, .9), rz=math.atan2(t[1], t[0]))
            b.beam(p * .86 + V(0, 0, .82), q * .86 + V(0, 0, .82), .36, .045, BEAM_L, .012); [b.beam(m * f + V(0, 0, .40), m * f + V(0, 0, .81), .30, .05, WHITE, .01, up=tuple(unit(m))) for f in (.87,)]
        b.beam(p * 1.18 + V(0, 0, 2.86), V(0, 0, 4.35), .08, .12, BEAM_L, .012)
    b.pop(); cone(b, R + .62, 2.92, 1.75, 8, under=WHITE); b.lathe([(.16, 4.55), (.20, 4.62), (.10, 4.75), (.05, 4.85), (.10, 4.93), (.10, 5.0), (.02, 5.08), (.015, 5.5), (0, 5.5)], BRASS, seg=12); [b.star((0, 0, 5.38), .2, BRASS, k, t=.03) for k in ('y-', 'y+')]; steps(b, 1.7, 2, .15, .34, -R * C_(a8) - .32)
    b.ccyl((0, 0, -.6), R + .34, 1.0, 8); b.lantern((0, 0, 2.55), 1.1, hang=.55, name='light_0')
    for k in (0, 3, 6): a = TAU * k / 8 + a8 * 2; leafy(b, (3.15 * C_(a), 3.15 * S_(a), .25), (1.0, 1.0, .75), 60, IVY, .14, rough=.22); [flower(b, (3.15 * C_(a) + b.r.uniform(-.4, .4), 3.15 * S_(a) + b.r.uniform(-.4, .4), .60 + b.r.uniform(-.05, .06)), .06, b.r.choice(['plain_a48fcf_r80_m0', 'plain_f1ead8_r80_m0'])) for _ in range(10)]

# ------------------------------------------------ water crossings
def deck_col(b, fn, L, w, n, th=.35):
    ys = np.linspace(-L / 2, L / 2, n + 1); v = [(x, y, fn(y) - o) for y in ys for x, o in ((-w / 2, 0), (w / 2, 0), (w / 2, th), (-w / 2, th))]; b.cmesh(v, [f for i in range(n) for k in [i * 4] for f in ([k, k + 1, k + 5, k + 4], [k + 2, k + 3, k + 7, k + 6], [k + 1, k + 2, k + 6, k + 5], [k + 3, k, k + 4, k + 7])] + [[3, 2, 1, 0], [n * 4, n * 4 + 1, n * 4 + 2, n * 4 + 3]])
def stone_bridge(b):
    """12 m span along Y, road 4 m clear; road surface at z=0 at both ends, 0.95 m at the crown. Abutments reach 2.6 m below."""
    H = 7.2; W = 2.0; Wt = 2.42; zd = lambda y: .95 * (C_(math.pi * min(1, abs(y) / H)) * .5 + .5); aw, ah = 4.3, 2.75; N = 28; ys = np.linspace(-H, H, N + 1); under = lambda y: -2.35 + ah * math.sqrt(max(0, 1 - (y / aw) ** 2)) if abs(y) < aw else -3.0
    Y = sorted({*ys.round(4), -aw, aw}); inn = [y for y in Y if abs(y) <= aw]
    for s in (-1, 1):       # spandrel faces
        vs, fs, uv = [], [], []
        for a, c in zip(Y, Y[1:]):
            m = (a + c) / 2; ua, uc = (under(a), under(c)) if abs(m) < aw else (-3.0, -3.0); ua = -2.35 if abs(abs(a) - aw) < 1e-6 and abs(m) < aw else ua; uc = -2.35 if abs(abs(c) - aw) < 1e-6 and abs(m) < aw else uc
            q = [(a, ua), (c, uc), (c, zd(c)), (a, zd(a))]; k = len(vs); vs += [(s * Wt, y, z) for y, z in q]; f = [k, k + 1, k + 2, k + 3]; u = [(y / 2, z / 2) for y, z in q]; f, u = (f, u) if s > 0 else (f[::-1], u[::-1]); fs.append(f); uv += u
        b.poly(vs, fs, STONE, uvs=uv)
        # voussoirs
        n = 21
        for k in range(n): t = math.pi * (k + .5) / n; y, z = aw * C_(t), -2.35 + ah * S_(t); nn = unit(V(C_(t) / aw, S_(t) / ah)); b.push((s * (Wt - .16), y + nn[0] * .20, z + nn[1] * .20), rx=math.atan2(nn[1], nn[0]) - math.pi / 2); b.box((0, 0, 0), (.46, .50, .46 if k != n // 2 else .60), 'sv_flagstone__f0e6d6', .03, 'z'); b.pop()
        # parapet: wall strip + coping
        T = .82; o = s * (W + .21)
        for xx, fl in ((o + .19, 1), (o - .19, -1)): vs = [(xx, y, z) for y in ys for z in (zd(y) - .02, zd(y) + T)]; b.poly(vs, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1][::fl] for i in range(N)], STONE, uvs=[(ys[j // 2] / 2, vs[j][2] / 2) for i in range(N) for j in [2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1][::fl]])
        nc = 22
        for k in range(nc): y0, y1 = -H + 2 * H * k / nc, -H + 2 * H * (k + 1) / nc; b.beam((o, y0 + .008, zd(y0) + T + .05), (o, y1 - .008, zd(y1) + T + .05), .50, .15, 'sv_flagstone__f0e6d6', .03)
        for y in (-H - .15, H + .15): b.box((o, y, -.88), (.62, .62, 4.26), STONE, .04, 'z'); b.box((o, y, 1.30), (.74, .74, .12), CAP, .03); b.poly([(o - .3, y - .3, 1.36), (o + .3, y - .3, 1.36), (o + .3, y + .3, 1.36), (o - .3, y + .3, 1.36), (o, y, 1.62)], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], CAP); b.cbox((o, y, .2), (.62, .62, 2.3))
        b.star((s * (Wt + .03), 0, .60), .17, BRASS, 'x+' if s > 0 else 'x-', t=.04)
        for i in range(10): b.cbeam((o, ys[0] + 2 * H * i / 10, zd(ys[0] + 2 * H * i / 10) + .45), (o, ys[0] + 2 * H * (i + 1) / 10, zd(ys[0] + 2 * H * (i + 1) / 10) + .45), .40, 1.0)
    vs = [(x, y, zd(y) + (.03 if x == 0 else 0)) for y in ys for x in (-W - .05, 0, W + .05)]; f = [[3 * i + k, 3 * i + k + 1, 3 * i + k + 4, 3 * i + k + 3] for i in range(N) for k in (0, 1)]; b.poly(vs, f, 'sv_cobble', smooth=60, off=(0, 0))
    ts = np.linspace(0, math.pi, 25); vs = [(x, aw * C_(t), -2.35 + ah * S_(t)) for t in ts for x in (-Wt, Wt)]; b.poly(vs, [[2 * i + 1, 2 * i, 2 * i + 2, 2 * i + 3][::-1] for i in range(24)], STONE, smooth=60, uvs=[(vs[j][0] / 2, (j // 2) / 24 * 5.6 / 2) for i in range(24) for j in [2 * i + 1, 2 * i, 2 * i + 2, 2 * i + 3][::-1]])
    for y, s in ((-aw, 1), (aw, -1)): b.quad([(-Wt, y, -3), (Wt, y, -3), (Wt, y, -2.35), (-Wt, y, -2.35)][::-s], STONE)
    for y, s in ((-H, -1), (H, 1)): b.quad([(-Wt, y, -3), (Wt, y, -3), (Wt, y, 0), (-Wt, y, 0)][::-s], STONE)
    deck_col(b, zd, 2 * H, 2 * Wt, 20, .6); [b.cbox((0, s * 5.8, -1.6), (2 * Wt, 2.8, 3.0)) for s in (-1, 1)]
    ivy(b, lambda: ((lambda s, q, h: (V(s * Wt, s * (5.0 + q), zd(5 + q) - .1 - h), V(s, 0, 0)))(b.r.choice([-1, 1]), b.r.gauss(0, .6), abs(b.r.gauss(0, .8)))), 260, .2)
def wood_bridge(b):
    """8 m span along Y, 3 m wide deck; deck flush with z=0 at the ends (0.05 m step), 0.35 m at mid"""
    L = 8.6; zd = lambda y: .02 + .36 * (1 - (2 * y / L) ** 2); n = 36; r = b.r
    for i in range(n): y = -L / 2 + L * (i + .5) / n; b.box((r.uniform(-.03, .03), y, zd(y) - .035), (3.05, L / n - .014, .07), r.choice([BEAM, BEAM_L, WARM]), .010, 'x', rx=math.atan(-.36 * 8 * y / L ** 2)) 
    for x in (-1.15, 0, 1.15): b.sweep([(x, y, zd(y) - .24) for y in np.linspace(-L / 2 + .05, L / 2 - .05, 11)], .20, .32, BEAM_D, bev=.02)
    for s in (-1, 1):
        for i, y in enumerate(np.linspace(-L / 2 + .2, L / 2 - .2, 6)): b.box((s * 1.50, y, zd(y) + .37), (.13, .13, 1.55), BEAM, .02, 'z'); b.box((s * 1.50, y, zd(y) + 1.165), (.17, .17, .05), BEAM_L, .012); (b.ball((s * 1.50, y, zd(y) + 1.23), .055, BRASS, 10, 6) if i in (0, 5) else None); nails(b, [(s * 1.575, y, zd(y) + z) for z in (-.12, -.26)], .014)
        for z, w, h, m in ((1.06, .11, .09, BEAM_L), (.62, .05, .12, BEAM), (.28, .05, .12, BEAM)): b.sweep([(s * (1.50 if z > 1 else 1.42), y, zd(y) + z) for y in np.linspace(-L / 2 + .1, L / 2 - .1, 11)], w, h, m, bev=.012)
        [b.cbeam((s * 1.5, -L / 2 + L * i / 4, zd(-L / 2 + L * i / 4) + .5), (s * 1.5, -L / 2 + L * (i + 1) / 4, zd(-L / 2 + L * (i + 1) / 4) + .5), .14, 1.2) for i in range(4)]
    for y in (-L / 2 + .25, L / 2 - .25): b.box((0, y, -.75), (3.4, .9, 1.1), STONE, .05, 'x')
    for y in (-1.5, 1.5): [b.beam((s * 1.45, y, -3.0), (s * 1.10, y, zd(y) - .40), .20, .20, BEAM_D, .025) for s in (-1, 1)]; b.box((0, y, zd(y) - .52), (3.0, .22, .24), BEAM_D, .02, 'x'); [b.beam((s * 1.35, y + .11, -2.2), (-s * 1.15, y + .11, -.45), .06, .14, BEAM, .012, up=(0, 1, 0)) for s in (1,)]
    deck_col(b, zd, L, 3.05, 8)
def boathouse_pier(b):
    """boathouse on the bank (+Y), 18 m pier running out along -Y; deck at z=0.55, piles reach z=-3.5"""
    b.q = .75
    Z = .55; r = b.r; n = 90
    for i in range(n): y = -18 + 18 * (i + .5) / n; b.box((r.uniform(-.03, .03), y, Z - .03), (2.2, .186, .06), r.choice([BEAM, BEAM_L, 'sv_beam__c9bfb2']), 0, 'x')
    for i in range(18): b.box((2.05 + r.uniform(-.02, .02), -17.9 + .2 * i, Z - .03), (1.95, .186, .06), r.choice([BEAM, BEAM_L, 'sv_beam__c9bfb2']), 0, 'x'); 
    for x in (-.85, .85, 2.85): L = 18 if x < 1 else 3.6; b.box((x, -18 + L / 2, Z - .17), (.16, L, .22), BEAM_D, .015, 'y')
    piles = [(s * 1.05, -.6 - 2.85 * i) for i in range(7) for s in (-1, 1)] + [(3.0, -17.7), (3.0, -14.6)]
    for x, y in piles: k = (y < -14 or int(-y) % 6 < 3); top = Z + (.95 if k else -.02); b.tube([(x, y, -3.5), (x, y, top - .03), (x, y, top)], [.135, .125, .10], 'sv_beam__8f8478', 10); (b.lathe([(.128, top - .10), (.14, top - .09), (.14, top - .05), (.128, top - .04)], IRON, (x, y, 0), 10), b.tube([(x + .145 * C_(a), y + .145 * S_(a), top - .30 + .035 * q) for q in range(3) for a in np.arange(8) * TAU / 8], .016, ROPE, 4)) if k else None
    for i in range(7): y = -.6 - 2.85 * i; b.box((0, y, Z - .36), (2.4, .16, .18), BEAM_D, .015, 'x')
    for s in (-1, 1):       # rope rail down the pier
        pts = [(x, y) for x, y in piles if x == s * 1.05 and (y < -14 or int(-y) % 6 < 3)]
        for (x, y0), (_, y1) in zip(pts, pts[1:]): b.tube([(x, y0 + (y1 - y0) * t, Z + .72 - .9 * t * (1 - t) * min(1, abs(y1 - y0) / 6)) for t in np.linspace(0, 1, 7)], .02, ROPE, 5)
    b.lantern((-1.05, -17.7 - .0, Z + 1.25), 1.0, name='light_1'); b.push((.55, -16.9, Z)); crate(b); b.pop(); b.push((.75, -12.0, Z)); barrel(b); b.pop()
    [b.tube([(-.6 + q * .22 * C_(a), -15.5 + q * .22 * S_(a), Z + .02 + .035 * k) for a in np.arange(14) * TAU / 14], .02, ROPE, 5, closed=True) for k, q in enumerate((1, .95, .9, .8))]
    b.push((-1.75, -10.5, -.32), rz=.06); rowing_boat(b); b.pop(); b.cols.pop()
    # boathouse
    X, Y0, Y1 = 2.9, .4, 7.0; E = 3.3; R = 5.7; k = dict(shut=WHITE, lintel=WHITE, sill=WHITE); m = 'sv_painted_white__7f93ab'; g = [(0, E), (X, R), (2 * X, E)]; plinth(b, -X, X, Y0, Y1, Z, cap=False); b.box((0, Y0 - .55, Z - .14), (6.4, 1.4, .28), CAP, .02, 'x')
    facade(b, (-X, Y0), (X, Y0), Z, g, [('w', X, 3.55, 1.0, 1.0, 2, 2)], m, t=.2, lintel=WHITE, sill=WHITE); b.push((0, Y0 - .10, Z)); [boards(b, s * .64 - .60, s * .64 + .60, -.05, 1.25, 2.45, .05, SAGE, 6) for s in (-1, 1)]; [b.box((s * .64, -.09, z), (1.2, .04, .16), WHITE, .01, 'x') for s in (-1, 1) for z in (.12, 1.2, 2.38)]; [b.beam((s * .10, -.095, .22), (s * 1.18, -.095, 1.12), .035, .14, WHITE, .008, up=(0, 0, 1)) for s in (-1, 1)]; [b.box((s * 1.36, -.05, 1.3), (.18, .14, 2.7), WHITE, .015, 'z') for s in (-1, 1)]; b.box((0, -.05, 2.62), (3.1, .18, .22), WHITE, .018, 'x'); [b.box((s * .10, -.13, 1.25), (.03, .04, .3), BRASS, .008) for s in (-1, 1)]; b.pop()
    facade(b, (X, Y1), (-X, Y1), Z, g, [('w', X, 1.2, 1.0, 1.1, 2, 2)], m, t=.2, **k); [facade(b, p, q, Z, E, [('w', 1.8, 1.3, .95, 1.05, 2, 2), ('w', 4.8, 1.3, .95, 1.05, 2, 2)], m, t=.2, **k) for p, q in (((X, Y0), (X, Y1)), ((-X, Y1), (-X, Y0)))]
    for sx in (-1, 1):
        for y in (Y0, Y1): b.box((sx * (X + .05), y + (-.05 if y == Y0 else .05), 1.9), (.18, .18, 2.8), WHITE, .015, 'z')
    b.gable_roof(X + .1, E - .02, R, Y0 - .8, Y1 + .4, over=.45, t=.14, tails=.8, trim=WHITE); bargestar(b, Y0 - .11, 5.02, .17); b.lantern((1.75, Y0 - .37, 2.55), .95, bracket=math.pi / 2, name='light_0')
    [b.beam((-2.2 + .30 * i, Y0 - .16, Z + .02), (-2.05 + .28 * i, Y0 - .13, Z + 2.2), .05, .03, BEAM_L, .008, up=(0, 1, 0)) for i in range(2)]; [b.beam((-2.2 + .30 * i, Y0 - .18, Z + .02), (-2.16 + .30 * i, Y0 - .17, Z + .62), .15, .022, WHITE, .008, up=(0, 1, 0)) for i in range(2)]
    b.cbox((0, (Y0 + Y1) / 2, 1.8), (2 * X + .3, Y1 - Y0 + .3, 4.4)); b.cbox((0, -9, Z - .15), (2.2, 18.2, .30)); b.cbox((2.05, -16.2, Z - .15), (1.95, 3.6, .30)); b.cbox((0, Y0 - .55, Z - .3), (6.4, 1.5, .6))

BUILD = {f.__name__: f for f in (manor_house, barn_hay, tack_shop, cottage_a, cottage_b, grooming_shelter, covered_arena, windmill, lighthouse, watermill, ruin_tower, stone_circle, boathouse_pier, stone_bridge, wood_bridge, gazebo)}
if __name__ == '__main__': run(BUILD, 'buildings', 'bld_buildings.blend')
