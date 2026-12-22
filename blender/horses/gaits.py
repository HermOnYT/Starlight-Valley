"""Horse animation clips. Locomotion clips are one stride in exactly 1 s so the game can phase-lock and time-scale them."""
import math
import numpy as np

TAU = math.tau
N = 31  # frames per stride clip incl. the repeated end frame at 30 fps

#        stride m, duty, lift, footfalls (LH, LF, RH, RF)
GAITS = {'walk': (1.75, .62, .085, dict(HL=.0, FL=.25, HR=.5, FR=.75)),
         'trot': (2.75, .42, .165, dict(HL=.0, FR=.0, HR=.5, FL=.5)),
         'canter': (3.70, .36, .200, dict(HR=.0, HL=.28, FR=.30, FL=.52)),
         'gallop': (5.40, .235, .255, dict(HR=.0, HL=.13, FR=.40, FL=.53))}


def smooth(x):
    x = min(max(x, 0.), 1.); return x * x * (3 - 2 * x)


def foot(ph, stride, duty, lift, fore, reach=0.0, fold=1.0):
    """Hoof offset for one leg at phase ph (0 = strike)."""
    ph %= 1.0
    sw = stride * duty
    if ph < duty:
        t = ph / duty
        x = sw * (.5 - t) + reach
        hp = .10 * (1 - t / .12) if t < .12 else (-.75 * ((t - .80) / .20) ** 1.6 if t > .80 else 0.)
        pp = -.16 * math.sin(math.pi * min(t / .8, 1.)) * min(1., .5 + stride * .12)   # fetlock sinks under load
        return x, 0., hp, pp
    t = (ph - duty) / (1 - duty)
    # hermite with matching ground speed at both ends -> no skating at strike and lift-off
    v = -sw * (1 - duty) / duty
    h00, h10, h01, h11 = 2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2
    x = -sw / 2 * h00 + v * h10 + sw / 2 * h01 + v * .55 * h11 + reach
    pk = .40 if fore else .36
    z = lift * (math.sin(math.pi * (t ** (math.log(.5) / math.log(pk)))) ** 1.25)
    curl = -.75 * (1 - smooth(t / .15)) - (1.25 if fore else .95) * fold * math.sin(math.pi * min(t / .82, 1.)) ** 1.2
    hp = curl + .10 * smooth((t - .85) / .15)
    pp = (-.55 * fold) * math.sin(math.pi * min(t / .85, 1.))
    return x, z, hp, pp


def tail(t, lift=0., swing=.05, f=1, base=0.):
    return dict(tail=[-lift * w for w in (.9, .5, 0., -.45, -.4, -.3)], tail_yaw=[base + swing * math.sin(TAU * f * t - i * .7) * (.4 + .25 * i) for i in range(6)])


def locomotion(rig, kind, sign=1):
    stride, duty, lift, fall = GAITS[kind]
    a = rig.a; k = a.leg_top / .93
    ll = a.leg_top; stride = stride * ll / .93
    c = lambda p, f=1: math.cos(TAU * (f * p)); s = lambda p, f=1: math.sin(TAU * (f * p))
    out = []
    ts = a.p['tail_set']
    for i in range(N):
        p = i / (N - 1)
        q = {}
        rf = dict(walk=(-.03, .02), trot=(-.07, .05), canter=(-.07, .08), gallop=(-.08, .10))[kind]
        for l, st in fall.items():
            fore = l[0] == 'F'
            q[l] = foot((p - st) * sign if sign > 0 else (st - p), stride, duty, lift * (1. if fore else .8), fore, rf[0] if fore else rf[1], dict(walk=.55, trot=.85, canter=.95, gallop=1.1)[kind])
        if kind == 'walk':
            q.update(dz=-.018 + .009 * c(p - .05, 2), pitch=.012 * s(p, 2), roll=.018 * s(p - .1), side=.012 * s(p - .1), loin=.015 * s(p + .1, 2),
                     neck=[-.03 + .035 * s(p - .06, 2), .02 * s(p - .06, 2), .02 * s(p - .1, 2), .015 * s(p - .1, 2)], head=-.05 * s(p - .14, 2) + .03, **tail(p, .10 + .25 * ts, .055))
        elif kind == 'trot':
            q.update(dz=-.048 - .030 * c(p - .20, 2), pitch=.010 * s(p, 2), loin=-.02 + .012 * s(p, 2), neck=[.05, .03 + .010 * s(p - .1, 2), .01, .0], head=-.10 + .02 * s(p - .2, 2),
                     roll=.010 * s(p), **tail(p, .32 + .45 * ts, .05))
        elif kind == 'canter':
            q.update(dz=-.045 - .045 * c(p - .33), pitch=.075 * s(p + .16), loin=-.03 - .10 * s(p + .10), neck=[.02 - .060 * s(p + .10), -.045 * s(p + .08), -.02 * s(p + .05), 0.], head=-.06 + .10 * s(p + .06),
                     **tail(p, .42 + .5 * ts, .05))
        else:
            q.update(dz=-.080 - .035 * c(p - .33), dx=.02 * s(p), pitch=.055 * s(p + .16), loin=-.05 - .20 * s(p + .08), neck=[-.17 - .075 * s(p + .10), -.10 - .05 * s(p + .08), -.03, .02], head=.22 + .11 * s(p + .06),
                     ear_pitch=(-.35, -.35), **tail(p, .62 + .5 * ts, .06))
        out.append(q)
    return out


# ---------------------------------------------------------------- key-pose clips
def blend(a, b, t):
    """Linear mix of two pose dicts."""
    out = {}
    for k in set(a) | set(b):
        x, y = a.get(k), b.get(k)
        if isinstance(x, dict) or isinstance(y, dict):
            out[k] = blend(x or {}, y or {}, t); continue
        ref = x if x is not None else y
        if isinstance(ref, (tuple, list)):
            z = [0.] * len(ref); x = list(x) if x is not None else z; y = list(y) if y is not None else z
            out[k] = [u + (v - u) * t for u, v in zip(x, y)]
        else:
            out[k] = (x or 0.) + ((y or 0.) - (x or 0.)) * t
    return out


def keys(kf, life=None, fps=30):
    """kf: [(time, pose)], eased; life(t) -> additive pose for breathing, ears and tail."""
    n = int(round(kf[-1][0] * fps)) + 1; out = []
    for i in range(n):
        t = i / fps; j = 0
        while j < len(kf) - 2 and t > kf[j + 1][0]: j += 1
        (t0, p0), (t1, p1) = kf[j], kf[j + 1]
        out.append(add(blend(p0, p1, smooth((t - t0) / (t1 - t0))), life(t) if life else {}))
    return out


def add(a, b):
    out = dict(a)
    for k, v in b.items():
        if k not in out: out[k] = v
        elif isinstance(v, (tuple, list)): out[k] = [x + y for x, y in zip(out[k], v)]
        elif not isinstance(v, dict): out[k] = out[k] + v
    return out


def pulse(t, c, w):
    x = (t - c) / w; return math.cos(x * math.pi / 2) ** 2 if abs(x) < 1 else 0.


def alive(T, ts=0., flick=(1.3,), sw=(2.6,), amp=1.):
    def f(t):
        b = math.sin(TAU * t / T * max(1, round(T / 4)))
        e = sum(pulse(t, c, .22) for c in flick); e2 = sum(pulse(t, c + .9, .28) for c in flick)
        w = [amp * sum(pulse(t, c + i * .09, .55) * math.sin((t - c) * 5) for c in sw) * (.10 + .10 * i) for i in range(6)]
        return dict(dz=.004 * b, neck=[.010 * b, .006 * b, 0., 0.], head=-.012 * b, chest=.004 * b, ear_yaw=(.55 * e, -.5 * e2), ear_pitch=(-.3 * e, -.25 * e2), tail_yaw=w, tail=[-.3 * ts, -.2 * ts, 0, .2 * ts, .15 * ts, .1 * ts])
    return f


def clips(rig):
    a = rig.a; ts = a.p['tail_set']; k = a.leg_top / .93
    C = {g: locomotion(rig, g) for g in GAITS}
    # rein back: diagonal pairs, short steps
    st = .95 * k; out = []
    for i in range(N):
        p = i / (N - 1); q = {}
        for l, f0 in dict(HL=0., FR=.02, HR=.5, FL=.52).items():
            x, z, hp, pp = foot(-(p - f0) + .55, st, .55, .07, l[0] == 'F', 0., .4)
            q[l] = (x, z, hp * .35, pp * .5)
        q.update(dz=-.03 + .006 * math.cos(TAU * 2 * p), pitch=.02, loin=-.05, neck=[.06, .04, 0., -.02], head=-.16, ear_pitch=(-.15, -.15), **tail(p, .08 + .2 * ts, .05)); out.append(q)
    C['back'] = out
    # turn on the spot: feet step sideways, neck leads
    for sgn, nm in ((1, 'turn_l'), (-1, 'turn_r')):
        out = []
        for i in range(N):
            p = i / (N - 1); q = {'splay': {}}
            for l, f0 in dict(HL=0., FL=.25, HR=.5, FR=.75).items():
                ph = (p - f0) % 1.; du = .66
                lat = (.5 - ph / du) if ph < du else -.5 + smooth((ph - du) / (1 - du))
                z = 0. if ph < du else .07 * math.sin(math.pi * (ph - du) / (1 - du))
                q[l] = (0., z, -.5 * math.sin(math.pi * (ph - du) / (1 - du)) if ph >= du else 0., 0.)
                q['splay'][l] = lat * (.17 if l[0] == 'F' else -.13) * sgn
            q.update(dz=-.022, neck_yaw=[.10 * sgn] * 4, head_yaw=.08 * sgn, neck=[.02, .01, 0, 0], **tail(p, .06 + .2 * ts, .06)); out.append(q)
        C[nm] = out
    # --- standing life ---
    C['idle'] = keys([(0, {}), (2.2, dict(dz=-.004, side=.012, roll=.008)), (4.2, dict(neck=[-.05, -.03, -.02, 0], head=.04, neck_yaw=[.02] * 4)), (6, {})], alive(6, ts))
    C['look'] = keys([(0, {}), (1., dict(neck=[.10, .06, .03, 0], head=-.10, neck_yaw=[.10, .12, .14, .12], head_yaw=.18, ear_pitch=(.12, .12))), (2.4, dict(neck=[.10, .06, .03, 0], head=-.08, neck_yaw=[.11, .13, .14, .12], head_yaw=.22, ear_pitch=(.12, .12))),
                      (3.8, dict(neck=[.08, .05, .03, 0], head=-.10, neck_yaw=[-.10, -.12, -.12, -.10], head_yaw=-.18, ear_pitch=(.12, .12))), (5., dict(neck=[.08, .05, .03, 0], head=-.08, neck_yaw=[-.10, -.12, -.12, -.10], head_yaw=-.2)), (6, {})], alive(6, ts, (1.8, 4.1)))
    low = reach_down(rig, .05)
    trough = reach_down(rig, .62); hay = reach_down(rig, .80)
    step = dict(FL=(.16, 0, 0, 0), FR=(-.08, 0, 0, 0), dz=-.03)
    gz = add(low, step)
    chew = lambda f: (lambda t: dict(jaw=.05 + .05 * math.sin(TAU * f * t), head=.012 * math.sin(TAU * f * t)))
    def with_chew(T, f, tug=0., **kw):
        al = alive(T, ts, **kw); ch = chew(f)
        return lambda t: add(add(al(t), ch(t)), dict(head=tug * max(0, math.sin(TAU * t / 2.)) ** 6, neck=[tug * .3 * max(0, math.sin(TAU * t / 2.)) ** 6, 0, 0, 0]))
    C['graze'] = keys([(0, gz), (2., add(gz, dict(neck_yaw=[.03, .04, .05, .04], head_yaw=.05))), (4., add(gz, dict(neck_yaw=[-.03, -.04, -.04, -.04], head_yaw=-.05))), (6., add(gz, dict(neck=[.03, .02, 0, 0]))), (8., gz)], with_chew(8, 1.5, .10, flick=(2., 5.5), sw=(1.5, 5.)))
    C['drink'] = keys([(0, trough), (2., add(trough, dict(head=.02))), (4., trough)], lambda t: add(alive(4, ts, (1.2,), ())(t), dict(jaw=.02 + .025 * max(0, math.sin(TAU * 1. * t)), ear_pitch=(-.12 * max(0, math.sin(TAU * t)), -.12 * max(0, math.sin(TAU * t))))))
    C['eat'] = keys([(0, hay), (1.4, add(hay, dict(neck=[.06, .04, 0, 0]))), (4., add(hay, dict(neck=[.05, .04, .02, 0], head_yaw=.05))), (6., hay)], with_chew(6, 1.5, .05, flick=(2.4,), sw=(4.,)))
    # --- lying down / getting up ---
    L = -.760 * k - .02
    def lying(z=L, r=.12):
        return dict(dz=z, roll=r, pitch=.0, loin=.03, FL=(-.02 + .02, .055, -2.35, -.55), FR=(.05, .055, -2.2, -.5), HL=(.40, .045, -.55, -.2), HR=(.30, .035, -.5, -.2), foldL=1., foldR=1., splay=dict(HL=-.30, HR=.05, FL=-.10, FR=.02),
                    neck=[-.06, -.03, 0, 0], head=.02, tail=[-.10, -.25, -.45, -.30, -.10, .05], tail_yaw=[.1, .15, .2, .15, .1, .1])
    lie = lying(); rst = {}
    gather = dict(dz=-.09, FL=(-.10, 0, 0, 0), FR=(-.16, 0, 0, 0), HL=(.30, 0, 0, 0), HR=(.24, 0, 0, 0), loin=-.10, neck=[-.35, -.25, -.15, -.05], head=.15)
    kneel = dict(dz=-.42 * k, pitch=-.27, loin=-.10, FL=(-.18, .06, -1.9, -.5), FR=(-.12, .06, -1.8, -.5), HL=(.30, 0, 0, 0), HR=(.24, 0, 0, 0), foldL=.7, foldR=.7, neck=[.12, .05, 0, 0], head=-.1, tail=[-.1, -.1, -.05, 0, 0, 0])
    C['lie_down'] = keys([(0, rst), (.9, gather), (1.7, kneel), (2.7, lie), (3.3, lie)])
    C['lying'] = keys([(0, lie), (2.5, add(lie, dict(neck=[-.05, -.03, -.02, 0], neck_yaw=[.03] * 4))), (5, add(lie, dict(neck=[.03, .02, 0, 0], neck_yaw=[-.03] * 4))), (8, lie)], alive(8, 0., (2., 6.), ()))
    front_up = dict(dz=-.44 * k, pitch=.30, loin=-.02, FL=(.42, 0, 0, 0), FR=(.24, 0, 0, 0), HL=(.40, .03, -.35, 0), HR=(.32, .03, -.3, 0), splay=dict(HL=-.16), neck=[.12, .10, .05, 0], head=-.1)
    C['get_up'] = keys([(0, lie), (.5, add(lie, dict(neck=[.15, .10, .05, 0]))), (1.25, front_up), (1.9, dict(dz=-.10, FL=(.18, 0, 0, 0), FR=(.05, 0, 0, 0), HL=(.18, 0, 0, 0), HR=(.10, 0, 0, 0), neck=[-.18, -.1, 0, 0], head=.1)), (2.8, rst)])
    # --- jump: 0-.22 take-off, .22-.8 airborne, .8-1 landing; the game supplies the trajectory ---
    tk = lambda z, x=0., h=-1.9: (x, z, h, -.6)
    C['jump'] = keys([(0, dict(dz=-.09, pitch=.10, loin=-.18, FL=(.25, .05, -.3, 0), FR=(.05, 0, -.4, 0), HL=(.38, 0, 0, 0), HR=(.30, 0, 0, 0), neck=[.12, .08, 0, 0], head=-.15)),
                      (.20, dict(dz=.02, pitch=.36, loin=.02, FL=tk(.62, .10), FR=tk(.58, .06), HL=(-.30, -.03, -.55, 0), HR=(-.38, -.03, -.6, 0), neck=[-.10, -.05, 0, 0], head=-.05, tail=[-.5, -.4, 0, .2, .2, .2])),
                      (.48, dict(dz=.03, pitch=.05, loin=.10, FL=tk(.60, .22), FR=tk(.57, .18), HL=tk(.36, -.52, -1.3), HR=tk(.34, -.56, -1.3), neck=[-.30, -.20, -.08, 0], head=.15, tail=[-.6, -.5, 0, .2, .2, .2])),
                      (.74, dict(dz=.02, pitch=-.24, loin=.10, FL=(.36, .06, -.25, 0), FR=(.18, .14, -.5, 0), HL=tk(.52, -.40, -1.7), HR=tk(.50, -.44, -1.7), neck=[.02, .03, 0, 0], head=.05, tail=[-.5, -.4, 0, .2, .2, .2])),
                      (1.0, dict(dz=-.10, pitch=-.08, loin=-.12, FL=(-.10, 0, 0, 0), FR=(.16, 0, 0, 0), HL=(.18, .16, -.6, 0), HR=(.10, .12, -.6, 0), neck=[-.10, -.05, 0, 0], head=.08))])
    # --- character ---
    C['stop'] = keys([(0, dict(dz=-.05, pitch=.03)), (.25, dict(dz=-.12, pitch=.10, loin=-.16, FL=(.20, 0, 0, 0), FR=(.12, 0, 0, 0), HL=(.26, 0, 0, 0), HR=(.18, 0, 0, 0), neck=[.16, .10, .02, 0], head=-.16)), (.8, {})])
    C['start'] = keys([(0, {}), (.25, dict(dz=-.05, pitch=.02, loin=-.06, neck=[-.10, -.05, 0, 0], head=.05, HL=(-.05, 0, 0, 0))), (.6, dict(dz=-.02))])
    r = dict(dz=.17, dx=-.20, pitch=.66, loin=-.22, FL=(.02, .92, -1.7, -.5), FR=(.12, 1.02, -1.5, -.5), HL=(-.02, 0, 0, 0), HR=(.04, 0, 0, 0), neck=[-.10, -.12, -.10, -.05], head=-.28, tail=[-.3, -.1, .3, .3, .2, .1])
    r2 = add(r, dict(FL=(.08, .10, .3, 0), FR=(-.06, -.08, -.2, 0), pitch=.03))
    C['rear'] = keys([(0, {}), (.45, dict(dz=-.12, pitch=.05, loin=-.16, HL=(.12, 0, 0, 0), HR=(.12, 0, 0, 0), neck=[.12, .08, 0, 0], head=-.18)), (1.05, r), (1.35, r2), (1.7, r), (2.3, dict(dz=-.10, pitch=-.02, neck=[-.1, -.05, 0, 0])), (2.9, {})])
    bow = dict(dz=-.24 * k, pitch=-.26, loin=.02, FL=(.52, 0, .12, 0), FR=(-.22, .06, -1.7, -.4), foldR=.5, HL=(-.05, 0, 0, 0), HR=(.02, 0, 0, 0), neck=[-.38, -.26, -.14, -.05], head=.05)
    C['bow'] = keys([(0, {}), (1., bow), (2.2, add(bow, dict(head=.08))), (3.2, {})], alive(3.2, ts, (1.5,), ()))
    nz = dict(neck=[-.12, -.06, .02, .05], head=.12, neck_yaw=[.16, .20, .22, .18], head_yaw=.18)
    C['nuzzle'] = keys([(0, {}), (.8, nz), (1.3, add(nz, dict(neck=[.03, .03, 0, 0], head=.10))), (1.8, nz), (2.3, add(nz, dict(neck=[.03, .03, 0, 0], head=.10))), (3.2, {})], alive(3.2, ts, (1.,), ()))
    paw = lambda x, z, h: dict(FR=(x, z, h, -.2), neck=[-.10, -.08, 0, 0], head=.02, dz=-.01)
    C['paw'] = keys([(0, {}), (.35, paw(.30, .22, -.6)), (.65, paw(.24, .02, -.1)), (.95, paw(-.12, .02, -.5)), (1.3, paw(.30, .22, -.6)), (1.6, paw(.24, .02, -.1)), (1.9, paw(-.12, .02, -.5)), (2.4, {})])
    lift = dict(FL=(-.10, .34, -1.9, -.4), dz=-.012, side=-.02, roll=-.015, neck_yaw=[.05] * 4)
    C['hoof_up'] = keys([(0, lift), (2, add(lift, dict(neck=[.02, .02, 0, 0]))), (4, lift)], alive(4, ts))
    C['shake'] = keys([(0, {}), (.3, dict(neck=[-.12, -.1, 0, 0])), (1.3, dict(neck=[-.12, -.1, 0, 0])), (1.7, {})], lambda t: (lambda w: dict(head_roll=.35 * w * math.sin(t * 32), neck_yaw=[0, .05 * w * math.sin(t * 32), .08 * w * math.sin(t * 32), .1 * w * math.sin(t * 32)], ear_yaw=(.5 * w * math.sin(t * 32 - 1), .5 * w * math.sin(t * 32 - 1))))(smooth(t / .3) * (1 - smooth((t - 1.1) / .4))))
    return C


def reach_down(rig, z):
    """Curl the neck until the lips are z metres (in world height) off the ground."""
    a = rig.a; tgt = z / a.p['H']
    def mk(u):
        return dict(neck=[-.70 * u, -.48 * u, -.34 * u, -.20 * u], head=1.38 * u, pitch=-.05 * u, dz=-.02 * u)
    def lips(u):
        ang, _, _, off, *_ = rig.solve(mk(u)); q = rig.j('body') + off + rot(ang['body']) @ (rig.j('neck1') - rig.j('body'))
        for i in range(1, 5):
            n = f'neck{i}'; nx = rig.j(f'neck{i+1}') if i < 4 else rig.j('head')
            q = q + rot(ang[n]) @ (nx - rig.j(n))
        return (q + rot(ang['head']) @ (np.array(rig.lay['head'][2][1:]) - rig.j('head')))[1]
    lo, hi = 0., 1.25
    for _ in range(24):
        m = (lo + hi) / 2
        if lips(m) > tgt: lo = m
        else: hi = m
    return mk(lo)


def rot(t):
    return np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
