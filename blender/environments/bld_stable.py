"""stable_main: the walkable hero stable -> assets/models/buildings/stable_main.glb. Aisle along Y, stalls 0-3 on -X, 4-7 on +X (south to north)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bld_lib import *
from prop_props import boards, rails, nails, bucket, hay_bale, barrel, crate, saddle, saddle_rack, tack_box, grooming_kit, muck_fork, broom, wheelbarrow, straws, leafy, flower, GREEN, GREEN2, C_, S_
HX, HY = 7.2, 12.3          # wall centre lines
PX = 2.55                   # aisle post line / stall fronts
RZ, SL = 8.0, .653          # ridge underside, roof slope
FY = [-9.6, -4.8, 0, 4.8, 9.6]; WARM = 'sv_beam__f4dcb4'
roof = lambda x: RZ - SL * abs(x)
FZ = .03

def bars(b, x0, x1, z0, ztop, n, r=.011):
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n; b.cyl((x, 0, z0), (x, 0, ztop(x)), r, IRON, 6, caps=False)
def front(b, i):
    """stall front in local space: x along the front, -y = aisle, stall interior +y"""
    swoop = lambda x: 1.80 + .56 * abs((x + .80) / 1.47) ** 2.2        # dips so the horse can look out
    x0, x1 = -2.42, .66; L = x1 - x0; c = (x0 + x1) / 2
    b.box((c, 0, .08), (L, .09, .13), IRON, .010, 'x'); b.box((c, 0, 1.30), (L, .09, .07), IRON, .012, 'x'); rails(b, c, 0, .145, 1.262, L - .06, .055, WARM, 6, .007, .0125, ends=False)
    for x in (x0 + .03, x1 - .03): b.box((x, 0, .70), (.055, .085, 1.16), IRON, .008, 'z')
    for x in (x0 + L / 3, x0 + 2 * L / 3): b.box((x, -.036, .70), (.05, .014, 1.13), IRON, .004, 'z'); [b.ball((x, -.045, z), .013, BRASS, 6, 4) for z in (.24, .70, 1.16)]
    bars(b, x0 + .04, x1 - .04, 1.33, swoop, 24); b.sweep([(x, 0, swoop(x)) for x in np.linspace(x0 + .02, x1 - .02, 13)], .05, .05, IRON, bev=.012)
    b.sweep([(x, 0, 1.33 + (swoop(x) - 1.33) * .55) for x in np.linspace(x0 + .02, x1 - .02, 7)], .012, .022, IRON, bev=.003)
    r = .135; m = V(-.80, 0, 1.80 + .16); b.tube([m + V(r * C_(a), 0, r * S_(a)) for a in np.arange(12) * TAU / 12], .014, IRON, 6, closed=True); [b.star(m + V(0, y, 0), .115, BRASS, n, t=.02) for y, n in ((-.004, 'y-'), (.004, 'y+'))]
    # gate post pair with brass caps
    for x in (.73, 2.36): b.box((x, 0, 1.27), (.10, .10, 2.48), IRON, .0125, 'z'); b.box((x, 0, 2.52), (.13, .13, .03), IRON, .006); b.lathe([(.040, 2.535), (.03, 2.565), (.060, 2.605), (.060, 2.655), (.018, 2.70), (0, 2.735)], BRASS, (x, 0, 0), 13)
    # gate, hinged on the inner post, swung back against the fixed panel
    with b.push((.70, -.085, 0), rz=math.radians(9)):
        w = 1.46; g = lambda x: 1.98 + .26 * S_(math.pi * (-x) / w)
        for x in (-.03, -w + .03): b.box((x, 0, 1.06), (.055, .055, 1.86), IRON, .008, 'z')
        b.box((-w / 2, 0, .15), (w, .055, .07), IRON, .008, 'x'); b.box((-w / 2, 0, 1.24), (w, .055, .06), IRON, .008, 'x'); rails(b, -w / 2, 0, .185, 1.21, w - .11, .040, WARM, 5, .006, .0125, ends=False)
        bars(b, -w + .06, -.06, 1.27, g, 12); b.sweep([(-w * t, 0, g(-w * t)) for t in np.linspace(0, 1, 9)], .045, .045, IRON, bev=.010)
        for z in (.42, 1.02): b.box((-.22, -.030, z), (.44, .012, .05), IRON, .004, 'x'); b.ball((-.40, -.037, z), .012, BRASS, 6, 4)
        for z in (.35, 1.24, 1.85): b.cyl((.012, 0, z - .05), (.012, 0, z + .05), .022, BRASS, 8)
        b.box((-w / 2, -.028, .92), (.40, .012, .13), BRASS, .005, 'x'); b.box((-w / 2, -.0345, .92), (.36, .004, .095), 'plain_33302c_r60_m20', 0)       # blank name plate
        b.box((-w + .09, -.045, 1.10), (.14, .03, .05), IRON, .006); b.cyl((-w - .04, -.05, 1.10), (-w + .20, -.05, 1.10), .010, BRASS, 8); b.ball((-w + .12, -.075, 1.10), .018, BRASS, 8, 5)
        b.cbox((-w / 2, 0, 1.05), (w, .07, 2.0))
    b.cbox((c, 0, 1.0), (L, .10, 2.0)); [b.cbox((x, 0, 1.3), (.1, .1, 2.6)) for x in (.73, 2.36)]

def haynet(b, c, r=.23):
    b.push(c); prof = [(0, -.30), (.10, -.29), (.19, -.22), (.235, -.08), (.225, .05), (.16, .17), (.08, .25), (.035, .30)]
    b.lathe(prof, HAY, seg=14, smooth=80); P = np.array(prof); z = np.linspace(-.27, .30, 5); q = np.interp(z, P[:, 1], P[:, 0]) + .006
    for k in range(6):
        for sg in (-1, 1): b.tube([(q[j] * C_(TAU * k / 6 + sg * j * .62), q[j] * S_(TAU * k / 6 + sg * j * .62), z[j]) for j in range(5)], .0055, 'plain_7f93ab_r90_m0', 3, caps=False)
    b.tube([(0, 0, .28), (0, 0, .62)], .009, 'plain_7f93ab_r90_m0', 5); straws(b, -.2, .2, -.2, .2, 0, 26, HAY, fz=lambda x, y: .02 + .2 * (1 - (x * x + y * y) / .08)); b.pop()

def stall(b, i):
    D = HX - .1 - PX     # depth front -> back wall
    front(b, i); r = b.r; b.q = .5
    # straw bed: banked at the walls, thinner at the gateway
    def bed(u, v):
        x = -2.40 + 4.80 * u; y = -.02 + (D + .01) * v; e = min(x + 2.40, 2.40 - x, D - y); z = .055 + .10 * math.exp(-e / .30) + .022 * S_(x * 3.1 + i) * C_(y * 2.7 + i * 2) + .012 * S_(x * 9 + y * 7); k = min(1, max(0, y / .55)); return (x, y, FZ - .025 + (z - .005) * (.25 + .75 * k))
    b.grid(bed, 20, 20, STRAW, (4.8, 4.6)); f = lambda x, y: bed((x + 2.4) / 4.8, max(0, (y + .02) / D))[2]
    straws(b, -2.2, 2.2, .1, D - .15, 0, 42, fz=f); straws(b, -2.2, 2.2, -.55, .05, FZ, 26)
    # back-wall kick boards
    rails(b, 0, D - .035, .02, 1.45, 4.78, .05, WARM, 5, .008, .0125, ends=False); b.box((0, D - .045, 1.485), (4.78, .10, .05), BEAM_D, .012, 'x')
    # corner manger (left back), bucket, hay net, tie ring
    with b.push((-2.34, D - .06, 0)):
        b.lathe([(0, .50), (.20, .52), (.40, .64), (.52, .98), (.52, 1.02), (.475, 1.02), (.36, .74), (.0, .70)], WARM, seg=8, a0=-math.pi / 2, a1=0); b.tube([(.525 * C_(a), .525 * S_(a), 1.02) for a in np.linspace(-math.pi / 2, 0, 9)], .016, IRON, 6); b.tube([(.46 * C_(a), .46 * S_(a), .74) for a in np.linspace(-math.pi / 2, 0, 9)], .012, IRON, 5)
        b.lathe([(.45, .925), (.25, .955), (0, .97)], 'plain_c9a765_r95_m0', seg=8, a0=-math.pi / 2, a1=0); b.cbox((.22, -.22, .75), (.44, .44, .55))
    with b.push((2.20, D - .28, 1.02), rz=.2): b.push((-.02, 0, -.30)); bucket(b, BLUE, 'plain_3b5259_r8_m0', r=.17, h=.31); b.pop(); b.tube([(0, .22, .27), (0, .10, .28), (0, .0, .22), (0, -.03, .24)], .010, IRON, 5)
    haynet(b, (1.35, D - .30, 1.52)); b.tube([(1.35, D - .06, 2.16), (1.35, D - .22, 2.20), (1.35, D - .30, 2.12)], .013, IRON, 6)
    b.box((.2, D - .066, 1.25), (.08, .012, .08), IRON, .004); b.tube([(.2 + .045 * C_(a), D - .085, 1.20 + .045 * S_(a)) for a in np.arange(12) * TAU / 12], .008, BRASS, 5, closed=True); b.q = .62

def lantern_wall(b, x, y, z, k): b.lantern((x, y, z), 1.12, bracket=0 if x > 0 else math.pi, name=f'light_{k}')

def shell(b):
    zs = .95
    win = [(-7.2, 1.7), (-2.4, 1.7), (2.4, 1.7), (7.2, 1.7), (-11, 1.0), (11, 1.0)]
    for sg in (-1, 1):       # long walls: stone base, board upper, high windows
        E = HY + .1; p, q = ((sg * HX, -E * sg), (sg * HX, E * sg)); U = lambda y: (y * sg + E)
        b.wall((sg * (HX + .04), -(E + .08) * sg), (sg * (HX + .04), (E + .08) * sg), -.55, zs, .28, [], STONE, PLANK_D); hs = [tuple(sorted((U(y - w / 2), U(y + w / 2)))) + (2.02, 2.92) for y, w in win]; b.wall(p, q, zs, roof(HX - .1) + .02, .20, hs, PLANK, PLANK_L)
        b.box((sg * (HX + .12), 0, zs + .03), (.26, HY * 2 + .36, .07), 'sv_flagstone', .015, 'y', off=(.1, .2)); b.box((sg * (HX + .12), 0, 3.12), (.06, HY * 2 + .2, .16), BEAM_L, .012, 'y')
        for y, w in win:
            with b.push((sg * (HX + .10), y, 2.02), rz=sg * math.pi / 2): b.push((0, .06, 0)); b.window(w, .90, WHITE, 4 if w > 1.2 else 2, 2, back=False, sill=False); b.pop(); b.box((0, -.05, -.04), (w + .22, .20, .07), BEAM_L, .012, 'x'); b.box((0, -.015, .97), (w + .22, .10, .13), BEAM_L, 0, 'x'); [b.box((s * (w / 2 + .055), -.012, .45), (.11, .07, .92), BEAM_L, 0) for s in (-1, 1)]
            # interior trim
            with b.push((sg * (HX - .10), y, 2.02), rz=-sg * math.pi / 2): b.box((0, -.03, -.05), (w + .2, .12, .06), BEAM_L, 0, 'x'); b.box((0, -.012, .96), (w + .2, .05, .11), BEAM_L, 0, 'x'); [b.box((s * (w / 2 + .05), -.012, .45), (.10, .05, .92), BEAM_L, 0) for s in (-1, 1)]
        for y in [-HY] + FY + [HY]: b.box((sg * (HX + .10), y * (1 if abs(y) < 12 else .997), 2.10), (.12, .20, 2.2), BEAM, .015, 'z')      # expressed posts
        b.cbox((sg * HX, 0, 1.3), (.24, 2 * HY + .3, 4.0))
        b.box((sg * (HX - .16), 0, roof(HX - .1) - .06), (.14, 2 * HY - .2, .18), BEAM, .015, 'y')
    dw, dh = 2.2, 3.66
    for sg in (-1, 1):       # gables
        rz = 0 if sg < 0 else math.pi
        with b.push((0, 0, 0), rz=rz):
            X = HX + .1; Y = -HY
            for a, c in ((-X - .08, -dw - .14), (dw + .14, X + .08)): b.wall((a, Y - .04), (c, Y - .04), -.55, zs, .28, [], STONE, PLANK_D, ends=True); b.box(((a + c) / 2, Y - .12, zs + .03), (c - a + .1, .26, .07), 'sv_flagstone', .015, 'x')
            prof = [(0, roof(X)), (X, RZ), (2 * X, roof(X))]; holes = [(X - dw - .1, X + dw + .1, zs, dh + .1), (X - .75, X + .75, 4.95, 6.15), (X - 6.45, X - 5.25, 1.75, 2.75), (X + 5.25, X + 6.45, 1.75, 2.75)]
            b.wall((-X, Y), (X, Y), zs, [(u, z + .02) for u, z in prof], .20, holes, PLANK, PLANK_L)
            for x in (-5.85, 5.85):
                with b.push((x, Y - .10, 1.75)): b.push((0, .06, 0)); b.window(1.2, 1.0, WHITE, 3, 2, back=False, sill=False); b.pop(); b.box((0, -.05, -.04), (1.42, .20, .07), BEAM_L, .012, 'x'); b.box((0, -.015, 1.07), (1.42, .10, .13), BEAM_L, .012, 'x'); [b.box((s * .655, -.012, .5), (.11, .07, 1.02), BEAM_L, .010) for s in (-1, 1)]
                with b.push((x, Y + .10, 1.75), rz=math.pi): b.box((0, -.03, -.05), (1.4, .12, .06), BEAM_L, .012, 'x'); b.box((0, -.012, 1.06), (1.4, .05, .11), BEAM_L, .010, 'x'); [b.box((s * .65, -.012, .5), (.10, .05, 1.02), BEAM_L, .010) for s in (-1, 1)]
            with b.push((0, Y - .10, 4.95)): b.push((0, .06, 0)); b.window(1.5, 1.2, WHITE, 3, 3, back=False, sill=False); b.pop(); b.box((0, -.05, -.05), (1.8, .22, .09), BEAM_L, .014, 'x'); b.box((0, -.03, 1.28), (1.8, .14, .15), BEAM_L, .014, 'x'); [b.box((s * .82, -.02, .6), (.13, .09, 1.24), BEAM_L, .012) for s in (-1, 1)]
            with b.push((0, Y + .10, 4.95), rz=math.pi): b.box((0, -.03, -.05), (1.75, .12, .07), BEAM_L, .012, 'x'); b.box((0, -.02, 1.26), (1.75, .06, .12), BEAM_L, .010, 'x'); [b.box((s * .80, -.02, .6), (.11, .06, 1.24), BEAM_L, .010) for s in (-1, 1)]
            # frame timbers on the gable
            b.box((0, Y - .12, 4.42), (10.6, .09, .22), BEAM, .015, 'x')
            for x in (-X + .08, X - .08): b.box((x, Y - .11, 2.12), (.24, .12, 2.26), BEAM, .018, 'z')
            b.star((0, Y - .115, 6.98), .30, BRASS, t=.05); b.tube([(.37 * C_(a), Y - .13, 6.98 + .37 * S_(a)) for a in np.arange(28) * TAU / 28], .028, IRON, 7, closed=True)
            # doorway frame
            for s in (-1, 1): b.box((s * (dw + .10), Y, 1.80), (.22, .42, 3.72), BEAM, .025, 'z'); b.box((s * (dw + .10), Y, .10), (.32, .52, .42), 'sv_flagstone', .025, 'z')
            b.box((0, Y, dh + .15), (2 * dw + .9, .40, .32), BEAM, .025, 'x'); [b.sweep([(s * (dw + .0), Y, 2.75), (s * (dw - .10), Y, 3.10), (s * (dw - .32), Y, 3.42), (s * (dw - .70), Y, 3.62)], .14, .14, BEAM, up=(0, 1, 0), bev=.015) for s in (-1, 1)]
            # sliding doors on an iron rail
            b.box((0, Y - .30, 3.98), (9.7, .03, .10), IRON, .008, 'x'); [b.box((x, Y - .23, 3.98), (.06, .16, .07), IRON, .008) for x in (-4.7, -3.1, -1.55, 0, 1.55, 3.1, 4.7)]
            for s in (-1, 1):
                with b.push((s * 3.50, Y - .36, .07), scale=(s, 1, 1)):
                    W, H = 2.34, 3.66; boards(b, -W / 2, W / 2, .02, H / 2, H, .045, SAGE, 12, bev=.010, jit=.003, ends=False)
                    for f, k in ((-.042, 1),):       # back face sits against the wall
                        for z in (.13, 1.45, H - .13): b.box((0, f, z), (W, .045, .20), WHITE, .010, 'x')
                        for x in (-W / 2 + .09, W / 2 - .09): b.box((x, f - (.003 if k else -.003), H / 2), (.18, .045, H), WHITE, .010, 'z')
                        if k:
                            b.beam((-W / 2 + .2, f + .004, .25), (W / 2 - .2, f + .004, 1.33), .14, .038, WHITE, .008, up=(0, 1, 0)); b.beam((-W / 2 + .2, f + .008, 1.33), (W / 2 - .2, f + .008, .25), .14, .038, WHITE, .008, up=(0, 1, 0))
                    b.star((0, -.004, 2.50), .40, BRASS, t=.035); b.box((-W / 2 + .13, -.09, 1.42), (.035, .035, .46), IRON, .010); [b.box((-W / 2 + .13, -.072, z), (.05, .05, .04), IRON, .006) for z in (1.22, 1.62)]
                    for x in (-W * .32, W * .32): b.box((x, -.075, H + .02), (.07, .02, .50), IRON, .005, 'z'); b.lathe([(0, -.02), (.085, -.02), (.085, .02), (0, .02)], IRON, (x, .035, H + .36), 14, 'y'); b.ball((x, -.07, H + .36), .03, BRASS, 8, 5); b.box((x, -.02, H + .30), (.05, .13, .03), IRON, .005)
                    b.cbox((0, 0, H / 2), (W, .14, H))
            for a, c in ((-X, -dw - .05), (dw + .05, X)): b.cbox(((a + c) / 2, Y, 1.5), (c - a, .26, 4.2))
            b.cbox((0, Y, 4.8), (2 * X, .22, 2.1))
            for s in (-1, 1): b.lantern((s * 4.97, Y - .62, 2.35), 1.25, bracket=None, name=f'light_{8 + (0 if sg < 0 else 2) + (s > 0)}'); b.box((s * 4.97, Y - .11, 3.0), (.10, .03, .42), IRON, .006); b.sweep([(s * 4.97, Y - .12, 3.14), (s * 4.97, Y - .36, 3.14), (s * 4.97, Y - .58, 3.04), (s * 4.97, Y - .62, 2.84)], .028, .035, IRON, up=(1, 0, 0), bev=.006); b.sweep([(s * 4.97, Y - .12, 2.84), (s * 4.97, Y - .26, 2.92), (s * 4.97, Y - .38, 3.12)], .02, .025, IRON, up=(1, 0, 0), bev=.005)
            b.box((0, Y - .30, -.10), (4.7, 1.2, .24), 'sv_flagstone', .02, 'x')
            # flower tubs by the entrance
            for s in (-1, 1) if sg < 0 else ():
                with b.push((s * 5.75, Y - .62, 0)):
                    b.push(scale=(1.0, 1.0, .5)); barrel(b, True, False); b.pop(); b.lathe([(.25, .40), (0, .42)], 'plain_4a3626_r95_m0', seg=12); leafy(b, (0, 0, .52), (.62, .62, .36), 70, [GREEN, GREEN2], .12, rough=.25)
                    for _ in range(9): a, q = b.r.uniform(0, 6.3), .27 * math.sqrt(b.r.random()); flower(b, (q * C_(a), q * S_(a), .74 - q * .5), .045, b.r.choice(['plain_a48fcf_r80_m0', 'plain_f1ead8_r80_m0', 'plain_b9a7dd_r80_m0']))

def roof_and_frame(b):
    hs = [(s, y - .62, y + .62, 2.7, 4.7) for s in (-1, 1) for y in (-7.2, -2.4, 2.4, 7.2)]
    b.gable_roof(HX, roof(HX), RZ, -HY - .75, HY + .75, over=.75, t=.16, under='sv_planks__dcc4aa', holes=hs, tails=.82); an = math.atan(SL)
    for s, y0, y1, d0, d1 in hs:       # skylights
        P = lambda y, d, o: (s * (d * C_(an) + S_(an) * o), y, RZ - d * S_(an) + C_(an) * o); q = [P(y0, d0, .12), P(y1, d0, .12), P(y1, d1, .12), P(y0, d1, .12)]; b.quad(q[::-1] if s > 0 else q, GLASS); b.quad(q if s > 0 else q[::-1], GLASS); up = (s * S_(an), 0, C_(an))
        for a, c in (((y0, d0), (y1, d0)), ((y0, d1), (y1, d1)), ((y0, d0), (y0, d1)), ((y1, d0), (y1, d1)), (((y0 + y1) / 2, d0), ((y0 + y1) / 2, d1))): b.beam(P(*a, .14), P(*c, .14), .07, .12, IRON, 0, up=up)
    b.box((0, 0, RZ - .20), (.16, 2 * HY - .22, .26), BEAM, .02, 'y')
    # rafters & purlins
    n = 30
    for s in (-1, 1):
        for i in range(n + 1):
            y = -HY + .3 + (2 * HY - .6) * i / n
            if any(abs(y - f) < .22 for f in FY) or any(abs(y - c) < .60 for c in (-7.2, -2.4, 2.4, 7.2)): continue
            b.beam((s * .08, y, RZ - .13), (s * (HX - .1), y, roof(HX - .1) - .075), .085, .15, BEAM_L, .010, up=(s * S_(an), 0, C_(an)), faces='xXyY')
        for x in (PX, 4.95): b.box((s * x, 0, roof(x) - .24), (.15, 2 * HY - .22, .20), BEAM, .018, 'y')
        b.box((s * PX, 0, 2.86), (.17, 2 * HY - .22, .20), BEAM, .018, 'y')      # stall header plate
    for y in [-HY + .22] + FY + [HY - .22]:
        end = abs(y) > 12
        for s in (-1, 1):
            b.box((s * PX, y, 3.12), (.24, .24, 6.24), BEAM, .028, 'z'); b.cbox((s * PX, y, 2.0), (.24, .24, 4.0)); b.box((s * PX, y, .16), (.32, .32, .34), 'sv_flagstone', .025); b.box((s * PX, y, .36), (.262, .262, .05), IRON, .006); b.box((s * PX, y, 2.55), (.262, .262, .06), IRON, .006)
            for yy in (-1, 1): [b.ball((s * (PX - sx * .06), y + yy * .134, 2.55), .014, BRASS, 6, 4) for sx in (-1, 1)] if not end else None
            b.beam((s * .10, y, RZ - .22), (s * (HX - .1), y, roof(HX - .1) - .17), .15, .24, BEAM, .018, up=(s * S_(an), 0, C_(an)))
            if not end: b.box((s * (PX + HX) / 2, y, 3.10), (HX - PX - .1, .15, .20), BEAM, .018, 'x')
            if not end:      # curved braces, along aisle and across it
                arc = [(s * (PX - .10 - 1.18 * (1 - C_(t))), y, 2.62 + 1.18 * S_(t)) for t in np.linspace(0, math.pi / 2, 6)]; b.sweep(arc, .15, .13, BEAM_L, up=(0, 1, 0), bev=.016)
                for yy in (-1, 1): b.sweep([(s * PX, y + yy * (.10 + .75 * (1 - C_(t))), 5.32 + .75 * S_(t)) for t in np.linspace(0, math.pi / 2, 4)], .11, .10, BEAM_L, up=(1, 0, 0), bev=.012)
        b.box((0, y, 3.98), (2 * PX + .5, .18, .26), BEAM, .02, 'x'); b.box((0, y, 5.9), (.17, .17, 3.6), BEAM, .018, 'z')
        for s in (-1, 1): b.beam((s * .06, y, 4.75), (s * 1.55, y, roof(1.55) - .24), .11, .13, BEAM_L, .012, up=(1, 0, 0))
        if not end: b.box((0, y, 4.13), (.24, .22, .10), IRON, .008)
    # cupola with louvres, slate cap and star vane
    zc = RZ + .05
    b.box((0, 0, zc + .22), (1.72, 1.72, .75), PLANK_L, .015, 'z'); b.box((0, 0, zc + .62), (1.86, 1.86, .09), WHITE, .015)
    for x in (-1, 1):
        for y in (-1, 1): b.box((x * .74, y * .74, zc + 1.08), (.15, .15, .86), WHITE, .014, 'z')
    b.box((0, 0, zc + 1.08), (1.30, 1.30, .84), DARK, 0)
    for k in range(4):
        with b.push((0, 0, 0), rz=k * math.pi / 2): [b.box((0, -.72, zc + .74 + .125 * i), (1.34, .13, .022), SAGE, .005, 'x', rx=.62) for i in range(6)]
    b.box((0, 0, zc + 1.54), (1.92, 1.92, .10), WHITE, .018); zt = zc + 1.59; e = 1.16
    for k in range(4):
        with b.push((0, 0, 0), rz=k * math.pi / 2):
            pr = [(e, zt), (.60, zt + .42), (.22, zt + .92), (0, zt + 1.25)]
            for (a, z0), (c, z1) in zip(pr, pr[1:]): b.quad([(-a, -a, z0), (a, -a, z0), (c, -c, z1), (-c, -c, z1)] if c else [(-a, -a, z0), (a, -a, z0), (0, 0, z1)], SLATE)
            b.box((0, -e + .02, zt - .02), (2 * e, .05, .10), WHITE, .010, 'x')
            b.quad([(-e, -e, zt), (0, 0, zt), (e, -e, zt)], WHITE)
    b.lathe([(.10, zt + 1.12), (.11, zt + 1.20), (.05, zt + 1.28), (.02, zt + 1.32), (.018, zt + 2.15), (0, zt + 2.16)], IRON, seg=10); b.ball((0, 0, zt + 1.42), .075, BRASS, 12, 8)
    for a in (0, math.pi / 2): b.push((0, 0, zt + 1.72), rz=a); b.cyl((-.42, 0, 0), (.42, 0, 0), .012, IRON, 6); b.ball((.43, 0, 0), .03, BRASS, 8, 5); b.ball((-.43, 0, 0), .03, BRASS, 8, 5); b.pop()
    for y, n_ in ((-.0, 'y-'), (.0, 'y+')): b.star((0, y, zt + 2.28), .30, BRASS, n_, t=.03)
    # roof collision (camera/player): two sloped slabs
    for s in (-1, 1): b.cbeam((s * 8.0, 0, roof(8.0) + .08), (0, 0, RZ + .08), 2 * HY + 1.5, .14)

def floors(b):
    X = HX - .1; Y = HY - .0
    b.box((0, 0, FZ - .25), (2 * PX + .10, 2 * Y + .2, .5), FLAG, .0, 'y', faces='XxZyY', off=(.13, .27))
    for sg in (-1, 1):
        for x in (-1, 1): b.box((x * (PX + .05 + X) / 2, sg * (9.6 + Y - .02) / 2, FZ - .25), (X - PX - .05, Y - 9.6 - .02, .5), FLAG, 0, 'y', faces='xXyYZ', off=(.4, .7))
    b.cbox((0, 0, FZ - .28), (2 * X, 2 * Y + .3, .56)); b.cbox((0, 0, .02 - .2), (4.7, 2 * Y + 1.9, .4))
    r = b.r
    for k in range(9): x, y = r.uniform(-2.2, 2.2), r.uniform(-11, 11); straws(b, x - .4, x + .4, y - .5, y + .5, FZ, 12)

def partitions(b):
    for sg in (-1, 1):
        for y in FY:
            with b.push((sg * (PX + .12 + HX - .1) / 2, y, 0)):
                L = HX - .1 - PX - .12; end = abs(y) > 9
                if end:       # solid boarded end walls with a rail
                    boards(b, -L / 2, L / 2, 0, 1.24, 2.40, .07, WARM, 22, bev=.010, jit=.004, ends=False)
                    for z in (.10, 1.24, 2.40): [b.box((0, s * .055, z), (L, .04, .15), BEAM, .010, 'x') for s in (-1, 1)]
                    b.box((0, 0, 2.50), (L, .16, .06), BEAM_L, .014, 'x'); b.cbox((0, 0, 1.25), (L, .14, 2.5))
                else:
                    rails(b, 0, 0, .06, 1.42, L, .07, WARM, 6, .007, .0125, ends=False); b.box((0, 0, 1.46), (L, .10, .06), IRON, .010, 'x'); bars(b, -L / 2 + .02, L / 2 - .02, 1.49, lambda x: 2.32, 32); b.box((0, 0, 2.33), (L, .055, .05), IRON, .010, 'x'); b.box((0, 0, 1.92), (L, .012, .025), IRON, .003, 'x'); b.cbox((0, 0, 1.18), (L, .10, 2.36))
                    for x in (-L / 6, L / 6): [b.box((x, s * .042, .74), (.05, .014, 1.36), IRON, .004, 'z') for s in (-1, 1)]

def bays(b):
    """four open corner bays: tack (SW), feed (SE), hay (NE), grooming (NW)"""
    r = b.r; X = HX - .1
    # --- tack wall on the end partition facing -Y at y=-9.6, x<0
    with b.push((-4.8, -9.6 - .075, 0)):
        for k, x in enumerate((-1.55, -.55, .45)):
            b.box((x, -.02, 1.62), (.14, .04, .30), BEAM, .010); b.beam((x, -.02, 1.55), (x, -.60, 1.60), .07, .07, BEAM, .012); b.beam((x, -.03, 1.36), (x, -.34, 1.55), .04, .05, BEAM, .008); b.push((x, -.34, 1.545), rz=math.pi / 2); saddle(b, [LEATHER, 'plain_4a2a1a_r50_m0', 'plain_87522c_r55_m0'][k], ['sv_fabric_canvas__7f93ab', 'sv_fabric_canvas__a99bc4', 'sv_fabric_canvas__9fb096'][k]); b.pop()
        for k in range(4):       # bridles
            x = 1.05 + .30 * k; m = [LEATHER, 'plain_3a241a_r50_m0'][k % 2]; b.cyl((x, 0, 1.78), (x, -.09, 1.78), .05, BEAM_D, 12)
            b.tube([(x + .075 * S_(a) * (1 + .25 * C_(a)), -.07, 1.60 + .23 * C_(a)) for a in np.arange(16) * TAU / 16], .009, m, 5, closed=True); b.tube([(x - .06, -.075, 1.52), (x, -.10, 1.49), (x + .06, -.075, 1.52)], .009, m, 5); b.tube([(x + s * .055, -.075, 1.42 - .0) for s in (-1, 1)], .008, 'plain_b9bcc0_r35_m90', 5); b.tube([(x + .06, -.07, 1.44), (x + .09, -.08, 1.05), (x, -.085, .88), (x - .09, -.08, 1.05), (x - .06, -.07, 1.44)], .007, m, 5)
        b.box((.0, -.02, 1.98), (4.0, .035, .16), BEAM_L, .010, 'x'); b.star((-.05, -.036, 1.98), .07, BRASS, t=.014)
    b.push((-6.35, -11.7, FZ)); tack_box(b); b.pop(); b.push((-3.55, -11.75, FZ), rz=.0); saddle_rack(b); b.pop()
    b.push((-5.1, -11.85, FZ), rz=.06); b.box((0, 0, .44), (1.15, .34, .05), BEAM_L, .012, 'x'); [b.box((x, 0, .21), (.06, .28, .42), BEAM, .010) for x in (-.45, .45)]; b.push((-.1, 0, .465), rz=.2); grooming_kit(b); b.pop(); b.pop()
    # --- feed bay SE
    for x, y, a in ((3.35, -10.15, 0),): b.push((x, y, FZ), rz=a); barrel(b); b.pop()
    b.push((5.1, -10.15, FZ), rz=.05); crate(b); b.pop(); b.push((5.12, -10.13, FZ + .42), rz=-.12); crate(b, .56, .42, .34, False); b.pop()
    for x, y, a, h in ((6.5, -11.0, .1, .62), (6.55, -11.55, -.2, .58), (6.0, -11.75, .5, .55), (6.35, -10.4, .3, .60)):       # feed sacks
        def sack(u, v): t = u * TAU; q = 1 - .55 * max(0, (v - .80) / .2) ** 1.5; e = .96 + .04 * S_(v * 7 + x * 5) + .06 * S_(math.pi * v); return (.25 * q * e * math.copysign(abs(C_(t)) ** .7, C_(t)) + .015 * S_(t * 3 + v * 11), .17 * q * e * math.copysign(abs(S_(t)) ** .7, S_(t)), h * v * (1 + .03 * S_(t * 2 + x)))
        b.push((x, y, FZ), rz=a); b.grid(sack, 14, 8, 'sv_fabric_canvas__e2cfa8', (1.3, h)); b.quad([sack(k / 14, 1) for k in range(14)], 'sv_fabric_canvas__e2cfa8'); b.tube([(.13 * C_(t), .09 * S_(t), h * .95) for t in np.arange(10) * TAU / 10], .012, ROPE, 4, closed=True); b.star((0, -.165, h * .5), .07, 'plain_8f7dbb_r90_m0', t=.006); b.pop()
    b.cbox((6.35, -11.1, .35), (.8, 1.7, .7)); b.push((3.1, -11.85, FZ), rz=.4); bucket(b); b.pop()
    # shelf with tins
    b.push((X, -11.0, 0), rz=-math.pi / 2); [b.box((0, -.15, z), (1.9, .28, .035), BEAM_L, .010, 'x') for z in (1.35, 1.75)] ; [b.beam((x, -.03, z - .22), (x, -.25, z - .02), .035, .04, BEAM) for x in (-.8, .8) for z in (1.35, 1.75)]
    for k in range(7): x = -.78 + .26 * k; h = r.uniform(.14, .22); q = r.uniform(.055, .08); b.lathe([(0, 0), (q, 0), (q, h), (q * .8, h + .015), (q * .5, h + .02), (q * .5, h + .05), (0, h + .05)], r.choice(['plain_7f8f7a_r45_m20', 'plain_9b8fb4_r45_m20', 'plain_d8c7a0_r60_m0', 'plain_8a5a34_r35_m0', 'plain_6f7f92_r45_m20']), (x, -.15, 1.368 + (.40 if k % 2 else 0)), 12)
    b.pop()
    # --- hay bay NE
    b.q = .4
    for x, y, z, a in ((6.4, 11.55, 0, .02), (6.38, 10.98, 0, -.03), (6.4, 10.40, 0, .03), (5.30, 11.60, 0, -.02), (6.42, 11.3, .46, .05), (6.40, 10.72, .46, -.04)): b.push((x, y, FZ + z), rz=a); hay_bale(b); b.pop()
    b.q = .62
    straws(b, 4.0, 6.9, 9.9, 12, FZ, 90); b.push((3.55, 11.2, FZ), rz=2.6); wheelbarrow(b); b.pop()
    for (x, fn, l) in ((3.2, muck_fork, .16), (3.65, broom, .15)): b.push((x, 9.75 + .28, FZ + .01), rx=l * 1.0); fn(b); b.pop()
    # --- grooming bay NW
    for k in range(3): b.push((-X + .02, 10.3 + .55 * k, 0), rz=math.pi / 2); b.box((0, -.02, 1.75), (.10, .04, .12), IRON, .008); b.tube([(0, -.03, 1.74), (0, -.13, 1.71), (0, -.15, 1.77)], .012, IRON, 6); (b.grid(lambda u, v: ((u - .5) * (.30 + .10 * v) + .02 * S_(v * 7), -.12 - .035 * S_(u * 14) * (.3 + v), 1.74 - .85 * v), 14, 6, ['sv_fabric_canvas__a99bc4', 'sv_fabric_canvas__9fb096', 'sv_fabric_canvas__7f93ab'][k], (.6, .85), two=True)); b.pop()
    b.push((-3.4, 11.7, FZ), rz=math.pi); b.box((0, 0, .80), (1.5, .52, .06), BEAM_L, .014, 'x'); [b.box((x, y, .385), (.09, .09, .77), BEAM, .012) for x in (-.66, .66) for y in (-.19, .19)]; b.box((0, 0, .25), (1.36, .44, .035), BEAM_L, .008, 'x'); b.cbox((0, 0, .42), (1.5, .52, .84)); b.push((-.35, 0, .83)); grooming_kit(b); b.pop(); b.push((.4, .02, .27)); bucket(b, BLUE, handle_up=False); b.pop(); b.push((.42, 0, .83)); bucket(b, r=.10, h=.17); b.pop(); b.pop()
    b.push((-5.6, 10.0, FZ)); tack_box(b); b.pop()

def details(b):
    k = 0
    for y in (-9.6, 0, 9.6):
        for s in (-1, 1): lantern_wall(b, s * (PX - .12 - .27), y, 2.18, k); k += 1
    for y in (-4.8, 4.8): b.lantern((0, y, 3.10), 1.35, name=f'light_{k}', hang=.24); k += 1       # hang from the tie beams
    # horseshoe-free signature: small brass stars on the header plates between posts
    for s in (-1, 1):
        for y in (-7.2, -2.4, 2.4, 7.2): b.star((s * (PX - .088), y, 2.86), .075, BRASS, 'x-' if s > 0 else 'x+', t=.014)
    for y in (-12.3, 12.3): b.empty('door_front' if y < 0 else 'door_back', (0, y, FZ), 0 if y < 0 else math.pi)

def stable_main(b):
    b.q = .62
    shell(b); roof_and_frame(b); floors(b); partitions(b)
    for i in range(8):
        s = -1 if i < 4 else 1; y = -7.2 + 4.8 * (i % 4); mir = -1 if (i % 2 == 0) == (s < 0) else 1
        with b.push((s * PX, y, 0), rz=-s * math.pi / 2, scale=(mir, 1, 1)): stall(b, i)
        b.empty(f'stall_{i}', (s * (PX + 2.3), y, FZ + .05), -math.pi / 2 if s > 0 else math.pi / 2)     # empty's -Y (= Godot +Z) faces the aisle
    bays(b); details(b)

if __name__ == '__main__': run(dict(stable_main=stable_main), 'buildings', 'bld_stable.blend')
