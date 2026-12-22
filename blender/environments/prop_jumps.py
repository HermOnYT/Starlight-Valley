"""Show-jumping and cross-country fences -> assets/models/jumps. Horse travels along Y, 3.6 m between wings."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bld_lib import *
from prop_props import boards, rails, nails, leafy, flower, barrel, straws, GREEN, GREEN2, C_, S_
GOLD = 'sv_painted_white__f2d68c'; HEDGE = ['plain_576b3e_r90_m0', 'plain_6a8150_r88_m0', 'plain_7e9260_r88_m0']

def jump_wing(b):
    """upright at the origin (poles meet it on +X side), decorative crescent wing sweeps to -X. Rotate 180 deg for the other side"""
    b.box((0, 0, .86), (.10, .10, 1.72), WHITE, .014, 'z'); b.ball((0, 0, 1.78), .062, BRASS, 12, 8); b.box((0, 0, 1.735), (.13, .13, .03), LAV, .008); b.box((-.78, 0, .52), (.08, .08, 1.04), WHITE, .012, 'z'); b.ball((-.78, 0, 1.08), .042, BRASS, 10, 6)
    for x in (0, -.78): b.box((x, 0, .045), (.11, .92, .09), WHITE, .02, 'y'); [b.beam((x, sg * .36, .08), (x, sg * .045, .42), .05, .05, WHITE, .01, up=(1, 0, 0)) for sg in (-1, 1)]
    top = lambda t: 1.62 - .62 * t - .22 * S_(math.pi * t)
    b.sweep([(-.05 - .69 * t, 0, top(t)) for t in np.linspace(0, 1, 10)], .06, .07, LAV, bev=.014); b.box((-.39, 0, .22), (.70, .055, .08), LAV, .012, 'x'); b.box((-.39, 0, .70), (.70, .05, .06), LAV, .01, 'x')
    for i in range(6): t = (i + .7) / 6.4; z = top(t) - .03; b.box((-.05 - .69 * t, 0, (z + .25) / 2), (.062, .022, z - .25), WHITE if i % 2 else GOLD, .006, 'z')
    for y, n in ((-.028, 'y-'), (.028, 'y+')): b.star((-.39, y, .70), .20, BRASS, n, t=.03)
    b.box((.055, 0, .95), (.012, .04, 1.4), IRON, .003); [b.box((.063, 0, .30 + .1 * i), (.006, .014, .014), DARK, 0) for i in range(14)]
    b.cbox((0, 0, .9), (.12, .3, 1.8)); b.cbox((-.42, 0, .55), (.8, .2, 1.1))
def pole(b, L, m0, m1, r=.05, n=7):
    e = [-L / 2 + L * i / n for i in range(n + 1)]
    for i in range(n): b.tube([(e[i], 0, 0), (e[i + 1], 0, 0)], r, m1 if i % 2 else m0, 14, caps=False)
    for sg in (-1, 1):
        with b.push((sg * L / 2, 0, 0), ry=sg * math.pi / 2): b.lathe([(r, 0), (r * .8, .012), (0, .014)], m0, seg=14)
def jump_pole(b): pole(b, 3.5, LAV, WHITE)
def jump_plank(b):
    n = 5
    for i in range(n): w = 3.42 / n; b.box((-1.71 + w * (i + .5), 0, 0), (w, .032, .28), WHITE if i % 2 else BLUE, .004, 'x')
    for sg in (-1, 1): b.box((sg * 1.70, 0, .10), (.10, .042, .06), IRON, .006)
    for y, k in ((-.016, 'y-'), (.016, 'y+')): b.star((0, y, 0), .115, BRASS, k, t=.012)
    for z in (-.146, .146): b.box((0, 0, z), (3.42, .042, .018), GOLD, .005, 'x')
def jump_wall(b):
    H, z = .9, 0; r = b.r
    for j in range(5):       # painted block courses, staggered
        h = .155; x = -1.75; k = 0
        while x < 1.749:
            w = min(.35 if (j % 2 and x == -1.75) else .5, 1.75 - x); w = 1.75 - x if 1.75 - x - w < .1 else w; b.box((x + w / 2, r.uniform(-.004, .004), z + h / 2), (w - .008, .34, h - .008), [WHITE, 'sv_painted_white__e9ddc8', 'sv_painted_white__dfe3e6'][r.randrange(3)] if (k + j) % 5 else BLUE, .014, 'x'); x += w; k += 1
        z += h
    b.box((0, 0, .39), (3.46, .30, .76), 'plain_8d8779_r90_m0', 0)
    for i in range(7): w = 3.5 / 7; b.prism([(.2 * C_(a), .775 + .125 * S_(a)) for a in np.linspace(0, math.pi, 9)], w - .008, LAV if i % 2 == 0 else WHITE, 'yz', at=-1.75 + w * (i + .5), bev=.01, grain=(1, 0, 0))
    for sg in (-1, 1): b.box((sg * 1.70, 0, .44), (.16, .44, .88), WHITE, .02, 'z'); b.box((sg * 1.70, 0, .895), (.21, .50, .04), BLUE, .012); [b.star((sg * 1.70, y, .62), .06, BRASS, k, t=.012) for y, k in ((-.22, 'y-'), (.22, 'y+'))]
    b.cbox((0, 0, .45), (3.5, .36, .9))
def jump_brush(b):
    for sg in (-1, 1): rails(b, 0, sg * .20, .03, .42, 3.4, .03, WHITE, 2); b.box((0, sg * .222, .225), (3.4, .012, .05), LAV, .004, 'x')
    for sg in (-1, 1): b.box((sg * 1.70, 0, .23), (.06, .46, .46), WHITE, .012, 'z')
    b.box((0, 0, .36), (3.34, .37, .04), 'plain_4a3626_r95_m0', 0); r = b.r; b.box((0, 0, .52), (3.3, .26, .36), HEDGE[0], .06, 'x')
    for _ in range(620):     # upright birch-brush sprigs
        x, y = r.uniform(-1.66, 1.66), r.uniform(-.17, .17); h = r.uniform(.34, .48); a = r.uniform(0, 3.14); w = V(C_(a), S_(a), 0) * r.uniform(.02, .035); l = V(r.uniform(-.05, .05), r.uniform(-.05, .05) + y * .25, h); p = V(x, y, .40); v = [p - w * .4, p + w * .4, p + l * .6 + w, p + l, p + l * .6 - w]; b.poly(v, [[0, 1, 2, 3, 4], [4, 3, 2, 1, 0]], r.choice(HEDGE))
    b.cbox((0, 0, .3), (3.4, .44, .6))
def flag(b, m):
    b.cyl((0, 0, -.3), (0, 0, 1.5), .016, WHITE, 8); b.ball((0, 0, 1.52), .028, BRASS, 8, 6); f = lambda u, v: (.016 + .34 * u, .035 * S_(u * 4.5) * u, 1.46 - .24 * v + (.0 - .06 * u) - .02 * S_(u * 5) + (.12 * u * (.5 - v)) * -1); b.grid(f, 8, 4, m, (.34, .24), two=True)
def jump_flag_red(b): flag(b, 'sv_fabric_canvas__d0503f')
def jump_flag_white(b): flag(b, 'sv_fabric_canvas__ffffff')

# ---- cross-country
BARK = 'sv_bark_oak'; END = 'sv_beam__fff0d8'
def log(b, p0, p1, r, m=BARK, seg=14, end=True, wob=.03):
    p0, p1 = V(*p0), V(*p1); n = 9; d = unit(p1 - p0); s1 = unit(np.cross(d, V(0, 0, 1) if abs(d[2]) < .9 else V(1, 0, 0))); up = np.cross(s1, d); ph = b.r.uniform(0, 6); ts = np.linspace(0, 1, n)
    b.tube([p0 + (p1 - p0) * t + s1 * wob * r * S_(t * 5 + ph) + up * wob * r * C_(t * 4 + ph) for t in ts], [r * (1 + .05 * S_(t * 9 + ph) + .03 * S_(t * 23)) * (.97 if i in (0, n - 1) else 1) for i, t in enumerate(ts)], m, seg, caps=False)
    for t, sg in ((0, -1), (1, 1)):
        c = p0 + (p1 - p0) * t + s1 * wob * r * S_(t * 5 + ph) + up * wob * r * C_(t * 4 + ph); R = r * (1 + .05 * S_(t * 9 + ph) + .03 * S_(t * 23)) * .97; e = d * sg
        ring = lambda q, o: [c + e * o + (s1 * C_(TAU * k / seg) + up * S_(TAU * k / seg)) * q for k in range(seg)]
        v = ring(R, 0) + ring(R * .90, .012) + ring(R * .90, .006)
        f = [[j * seg + k, j * seg + (k + 1) % seg, (j + 1) * seg + (k + 1) % seg, (j + 1) * seg + k] for j in (0, 1) for k in range(seg)]; f = f if sg > 0 else [q[::-1] for q in f]
        b.poly(v, f, 'plain_4b3a2c_r95_m0', smooth=40); q = ring(R * .90, .006); b.poly(q if sg > 0 else q[::-1], [list(range(seg))], END, grain=tuple(up))
def xc_base(b, w, d, n=5):
    for i in range(n): x = b.r.uniform(-w / 2, w / 2); leafy(b, (x, b.r.choice([-1, 1]) * (d / 2 + .06), .05), (.4, .22, .22), 14, [GREEN, GREEN2], .13, core=False)
def xc_log(b):
    log(b, (-1.8, 0, .42), (1.8, .02, .40), .40, seg=20, wob=.05)
    for x in (-1.1, 1.15): [log(b, (x, sg * .62, .02), (x + .05, sg * .30, .10), .11, seg=8) for sg in (-1, 1)]
    for x, a in ((-.55, 1.1), (.8, 1.9)): log(b, (x, .34 * C_(a), .42 + .34 * S_(a)), (x + .08, .50 * C_(a), .42 + .47 * S_(a)), .06, seg=8)
    xc_base(b, 3.4, .8, 6); b.push((0, 0, .41), ry=math.pi / 2); b.ccyl((0, 0, -1.8), .39, 3.6, 10); b.pop()
def xc_logpile(b):
    for y, z in ((-.44, .20), (0, .21), (.44, .20), (-.22, .56), (.22, .56), (0, .86)): log(b, (-1.75 + b.r.uniform(-.06, .06), y, z), (1.75 + b.r.uniform(-.06, .06), y, z), .20 if z < .8 else .17, seg=14)
    for x in (-1.45, 1.45): [b.beam((x, sg * .74, -.1), (x, sg * .70, .72), .10, .10, BEAM_D, .02, up=(1, 0, 0)) for sg in (-1, 1)]
    xc_base(b, 3.4, 1.4); b.cmesh([(x, y, z) for x in (-1.75, 1.75) for y, z in ((-.64, 0), (.64, 0), (.15, 1.0), (-.15, 1.0))], [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
def xc_coop(b):
    H = 1.0
    for sg in (-1, 1):
        for i in range(6): t0 = i / 6; t = t0 + 1 / 12; z = .02 + (H - .06) * t; y = sg * (.60 - .52 * t); b.box((0, y, z), (3.5, .035, .178), BEAM_L if i % 2 else 'sv_beam__f4dcb4', .010, 'x', rx=sg * .505)
    for x in (-1.735, 0, 1.735):
        for sg in (-1, 1): b.beam((x, sg * .645, 0), (x, sg * .07, H + .0), .10, .05, SAGE, .01, up=(0, sg, .6))
    b.box((0, 0, H), (3.62, .20, .06), SAGE, .016, 'x')
    for sg in (-1, 1): b.prism([(-.56, .02), (.56, .02), (.05, H - .03), (-.05, H - .03)], .03, SAGE, 'yz', at=sg * 1.70); [b.star((sg * 1.70 + sg * .015, 0, .42), .14, BRASS, 'x+' if sg > 0 else 'x-', t=.02)]
    b.cmesh([(x, y, z) for x in (-1.78, 1.78) for y, z in ((-.64, 0), (.64, 0), (.1, 1.03), (-.1, 1.03))], [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
def xc_hedge(b):
    for sg in (-1, 1):
        log(b, (-1.78, sg * .36, .13), (1.78, sg * .36, .13), .12, seg=12); [b.box((x, sg * .50, .10), (.09, .09, .40), BEAM_D, .015, 'z') for x in (-1.5, 0, 1.5)]
    for i in range(6): b.rock((-1.46 + .584 * i, 0, .48), (.72, .60, .86), HEDGE[0], 2, .10)
    r = b.r
    for _ in range(1000):
        q = V(r.uniform(-1.76, 1.76), 0, 0); a = r.uniform(-.35, math.pi + .35); e = 1.0 if abs(q[0]) < 1.6 else .85; c, s_ = C_(a), S_(a); y = .36 * math.copysign(abs(c) ** .6, c) * e; z = .52 + .44 * math.copysign(abs(s_) ** .6, s_) * e; p = V(q[0], y, z) + V(*[r.uniform(-.03, .03) for _ in range(3)]); n = unit(V(r.uniform(-.5, .5), c + r.uniform(-.4, .4), s_ + r.uniform(-.4, .4))); u = unit(np.cross(n, V(r.uniform(-1, 1), r.uniform(-1, 1), .4))); w = np.cross(n, u); l = r.uniform(.08, .14); b.poly([p - u * l * .5, p - w * l * .3 + n * l * .12, p + u * l * .5, p + w * l * .3 + n * l * .12], [[0, 1, 2, 3]], r.choice(HEDGE))
    b.cbox((0, 0, .38), (3.55, .74, .76))
def xc_stone_wall(b):
    r = b.r; z = -.08
    for j, h in enumerate((.32, .28, .26)):
        x = -1.78; w = .66 - .05 * j
        while x < 1.779: L = r.uniform(.34, .62); L = 1.78 - x if 1.78 - x - L < .3 else L; b.rock((x + L / 2, r.uniform(-.015, .015), z + h / 2), (L * 1.03, w, h * 1.09), r.choice(['sv_rock_mossy', 'sv_rock_mossy__f2e6d2', 'sv_rock_mossy__f2e6d2']), 2, .09); x += L
        z += h
    x = -1.80
    while x < 1.799: L = min(r.uniform(.5, .8), 1.8 - x); L = 1.8 - x if 1.8 - x - L < .3 else L; b.box((x + L / 2, 0, z + .055), (L - .012, .66, .13), 'sv_flagstone__f0e8dc', .03, 'x', rz=r.uniform(-.008, .008)); x += L
    xc_base(b, 3.4, .7, 6); b.cbox((0, 0, .44), (3.58, .62, .92))
def xc_barrels(b):
    b.q = .5
    for i in range(4):
        with b.push((-1.35 + .9 * i, 0, .33), ry=math.pi / 2): b.push((0, 0, -.44)); barrel(b, False, True, [BEAM, BEAM_L, BEAM, BEAM_L][i]); b.pop()
    for sg in (-1, 1): log(b, (-1.85, sg * .34, .09), (1.85, sg * .34, .09), .085, seg=10)
    for i in range(3):
        with b.push((-.9 + .9 * i, 0, .80), ry=math.pi / 2): b.push((0, 0, -.40), scale=.9); barrel(b, False, True, BEAM_L); b.pop()
    b.cbox((0, 0, .32), (3.6, .60, .64)); b.cbox((0, 0, .8), (2.7, .5, .55))
def xc_table(b):
    H = .98
    for i in range(6): b.box((0, -.50 + .2 * i, H - .03 + .012 * i), (3.6, .19, .06), BEAM_L, .014, 'x')
    for x in (-1.55, 0, 1.55): [b.box((x, sg * .42, (H - .1) / 2), (.16, .16, H - .08), BEAM, .02, 'z') for sg in (-1, 1)]; b.box((x, 0, H - .12), (.12, 1.1, .12), BEAM, .014, 'y')
    rails(b, 0, -.51, .06, .78, 3.4, .035, SAGE, 4); b.star((0, -.53, .43), .16, BRASS, t=.025); rails(b, 0, .51, .30, .78, 3.4, .035, SAGE, 2)
    b.cbox((0, 0, H / 2 + .015), (3.6, 1.16, H + .03))
JUMPS = {f.__name__: f for f in (jump_wing, jump_pole, jump_plank, jump_wall, jump_brush, jump_flag_red, jump_flag_white, xc_log, xc_logpile, xc_coop, xc_hedge, xc_stone_wall, xc_barrels, xc_table)}
if __name__ == '__main__': run(JUMPS, 'jumps', 'prop_jumps.blend')
