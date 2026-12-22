"""Mane, forelock, tail and feathering as layered, curved hair ribbons that ride on the skeleton."""
import math
import numpy as np
from mathutils import Vector
import skeleton, studio


class Ribbons:
    def __init__(s): s.v, s.f, s.uv, s.col, s.w, s.n = [], [], [], [], [], []

    def add(s, pts, side, width, weights, seed, tint, normal=None, taper=.55, stiff=.0, bow=.0):
        """pts Nx3 path; side = unit vector across; weights fn(i)->{bone:w}"""
        o = len(s.v); n = len(pts)
        tan = np.gradient(pts, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None] + 1e-9
        for i in range(n):
            t = i / (n - 1)
            sd = side - tan[i] * (side @ tan[i]); sd /= np.linalg.norm(sd) + 1e-9
            nn = np.cross(tan[i], sd)
            w = width * (min(1, .72 + t * 1.2)) * (1 - (1 - taper) * t ** 1.8)
            for k, u in enumerate((-1, 0, 1)):
                s.v.append(pts[i] + sd * u * w * .5 + nn * (bow * w * (1 - u * u)))
                s.uv.append(((u * .5 + .5) * .25 + (seed % 4) * .25, 1 - t)); s.col.append((t * (1 - stiff), (seed * .137) % 1., tint, 1.)); s.w.append(weights(i))
                s.n.append(normal[i] if normal is not None else nn)
        for i in range(n - 1):
            for k in (0, 1):
                q = o + i * 3 + k; s.f.append((q, q + 1, q + 4, q + 3))

    def object(s, name, ctx, mat):
        ob = studio.new_mesh(name, np.array(s.v), s.f); me = ob.data
        li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
        u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.array(s.uv)[li].ravel())
        ctx['set_color'](me, np.array(s.col))
        n = np.array(s.n); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        me.normals_split_custom_set_from_vertices([tuple(q) for q in n])
        me.materials.append(ctx['material'](mat, (.02, .015, .012), .5))
        names = sorted({b for w in s.w for b in w}); W = np.zeros((len(s.v), len(names)))
        for i, w in enumerate(s.w):
            for b, x in w.items(): W[i, names.index(b)] = x
        W /= W.sum(1, keepdims=True); ctx['skin'](ob, ctx['arm'], W, names)
        return ob


def build(ctx):
    a, H, rig, bvh = ctx['a'], ctx['H'], ctx['rig'], ctx['bvh']; p = a.p
    rng = np.random.default_rng(abs(hash(a.breed)) % 9999 if False else sum(map(ord, a.breed)))
    lay = rig.lay
    # ---- crest line: highest body point above the neck curve, from withers to poll ----
    nk = np.array(a.neck); T = np.r_[0, np.cumsum(np.hypot(*np.diff(nk, axis=0).T))]; T /= T[-1]
    crest = []
    for t in np.linspace(.20, 1.03, 60):
        q = np.array([np.interp(min(t, 1), T, nk[:, i]) for i in (0, 1)]); q2 = np.array([np.interp(min(t, .98) + .02, T, nk[:, i]) for i in (0, 1)]); q1 = np.array([np.interp(min(t, .98) - .02, T, nk[:, i]) for i in (0, 1)])
        d = q2 - q1; d /= np.linalg.norm(d); n = np.array([-d[1], d[0]])
        q = q + d * max(0, t - 1) * .9
        o = q + n * .6; hit = bvh.ray_cast(Vector((0, -o[0] * H, o[1] * H)), Vector((0, n[0], -n[1])), 2.)
        if hit[0] is None: continue
        crest.append((t, np.array(hit[0]), np.array([0, -d[0], d[1]]), np.array([0, -n[0], n[1]])))
    tc = np.array([c[0] for c in crest]); pc = np.array([c[1] for c in crest]); dc = np.array([c[2] for c in crest]); nc = np.array([c[3] for c in crest])
    sm = np.ones(7) / 7
    pc[3:-3] = np.stack([np.convolve(pc[:, i], sm, 'valid') for i in range(3)], 1)
    at = lambda t, A: np.array([np.interp(t, tc, A[:, i]) for i in range(3)])
    seg = np.array([.12, .36, .59, .81, .985])

    def nweights(t):
        ws = {}
        for i, b in enumerate(('chest', 'neck1', 'neck2', 'neck3', 'neck4', 'head')):
            c = (seg[i - 1] + seg[i]) / 2 if 0 < i < 5 else (.02 if i == 0 else 1.06); ws[b] = math.exp(-((t - c) / .115) ** 2)
        m = max(ws.values()); ws = {b: w for b, w in ws.items() if w > .08 * m}; s = sum(ws.values()); return {b: w / s for b, w in ws.items()}

    R = Ribbons(); L0 = p['mane_len']; style = p['mane']; k = 0
    layers = {'long': 3, 'flowing': 4, 'pulled': 2, 'sparse': 2, 'double': 4}[style]; per = {'sparse': 26, 'pulled': 44}.get(style, 40)
    def surface_out(q, sg, clear):
        """Keep a strand point outside the neck."""
        o = np.array([sg * .6 * H, q[1], q[2]]); hit = bvh.ray_cast(Vector(o), Vector((-sg, 0, 0)), 1.2)
        if hit[0] is not None and abs(q[0]) < abs(hit[0].x) + clear and hit[0].x * sg > 0:
            q = q.copy(); q[0] = hit[0].x + sg * clear
        return q
    for ly in range(layers):
        for j in range(per):
            t = .22 + (.99 - .22) * (j + rng.uniform(-.4, .4) + .5 * (ly % 2)) / per
            t = min(max(t, .20), .995)
            sg = -1 if style != 'double' or ly % 2 == 0 else 1                     # falls to the off side; Icelandics part both ways
            q0, d, n = at(t, pc), at(t, dc), at(t, nc); d /= np.linalg.norm(d); n /= np.linalg.norm(n)
            ln = L0 * H * (.55 + .45 * math.sin(math.pi * min(1, (t - .12) * 1.05))) * rng.uniform(.82, 1.12) * (1 - .08 * ly)
            if style in ('pulled', 'sparse'): ln = L0 * H * rng.uniform(.8, 1.1)
            M = 9; pts = [q0 - n * .012 * H + np.array([sg * .004 * ly * H, 0, 0])]
            lift = (.030 + .009 * ly) * H * rng.uniform(.7, 1.2)
            dirv = n * 1.0 + np.array([sg * .55, 0, 0]) - d * .12
            back = -d * rng.uniform(.02, .16) + np.array([0, .0, 0]); wav = rng.uniform(0, 6)
            for i in range(1, M):
                tt = i / (M - 1); g = min(1, tt * 3.4)
                v = dirv * (1 - g) * .9 + np.array([sg * .22 * (1 - tt), 0, -1.]) * g + back * g
                v /= np.linalg.norm(v); q = pts[-1] + v * ln / (M - 1)
                amp = {'flowing': .011, 'double': .008}.get(style, .005) * H
                q = q + d * amp * math.sin(tt * 7 + wav) * tt
                pts.append(surface_out(q, sg, (.007 + .0055 * ly + .006 * tt) * H))
            pts = np.array(pts); w0 = nweights(t)
            fall = [nweights(min(max(t - .0 * i, .1), 1.)) for i in range(M)]
            nrm = np.array([(n * (1 - min(1, i / 3)) + np.array([sg, 0, .25]) * min(1, i / 3)) for i in range(M)])
            R.add(pts, d, rng.uniform(.038, .058) * H * (1.25 if style in ('flowing', 'double', 'long') else 1.), lambda i, w0=w0: w0, k, rng.uniform(.0, 1.), nrm, taper=.42 if style != 'pulled' else .8, bow=.10, stiff=0. if style not in ('pulled', 'sparse') else .5); k += 1
    # upright root tufts hide the parting
    for j in range(46):
        t = .23 + .76 * (j + rng.uniform(-.3, .3)) / 46; q0, d, n = at(t, pc), at(t, dc), at(t, nc); sg = -1
        hh = min(1., .25 + (t - .23) * 2.5) * rng.uniform(.65, 1.); pts = np.array([q0 - n * .012 * H, q0 + n * .014 * hh * H + [sg * .006 * H, 0, 0], q0 + n * .021 * hh * H + [sg * .026 * H, 0, 0], q0 + n * .012 * hh * H + [sg * .052 * H, 0, 0], surface_out(q0 - n * .02 * H + [sg * .066 * H, 0, 0], sg, .014 * H)])
        w0 = nweights(t); R.add(pts, d, .055 * H, lambda i, w0=w0: w0, k, rng.uniform(0, 1), np.array([n, n, n + [sg, 0, 0], [sg, 0, .3], [sg, 0, 0]]), taper=.8, stiff=.7, bow=.05); k += 1
    # ---- forelock ----
    fl = {'pulled': .15, 'sparse': .13, 'long': .27, 'flowing': .36, 'double': .34}[style]
    top = np.array([0, -a.headpt(.02, .07)[0], a.headpt(.02, .07)[1]]) * H; hd = np.array([0, -a.hd[0], a.hd[1]]); hn = np.array([0, -a.hn[0], a.hn[1]])
    for j in range(22 if fl > .2 else 14):
        u = rng.uniform(-1, 1); ln = fl * H * rng.uniform(.75, 1.1) * (1 - .25 * abs(u)); M = 9
        q = top + np.array([u * .022 * H, 0, 0]) + hn * .010 * H; pts = [q - hn * .02 * H]
        for i in range(1, M):
            tt = i / (M - 1); v = hd * 1. + hn * (.75 * (1 - tt) ** 3) + np.array([u * .28 * (1 - .4 * tt), 0, 0]); v /= np.linalg.norm(v); q = pts[-1] + v * ln / (M - 1)
            o = q + hn * .3 * H; hit = bvh.ray_cast(Vector(o), Vector(-hn), .6 * H)
            if hit[0] is not None:
                h = np.array(hit[0]); need = (.010 + .010 * rng.random()) * H
                if (q - h) @ hn < need: q = h + hn * need
            pts.append(q)
        R.add(np.array(pts), np.array([1., 0, 0]), .034 * H, lambda i: {'head': 1.}, k, rng.uniform(0, 1), np.array([hn + [u * .5, 0, 0]] * M), taper=.35, bow=.12); k += 1
    R.object('Mane', ctx, 'horse_hair')

    # ---- tail ----
    R = Ribbons(); tc_ = [np.array([0, -q[0], q[1]]) * H for q in skeleton.tail_curve(a)]
    tp = np.array(tc_); Tt = np.r_[0, np.cumsum(np.linalg.norm(np.diff(tp, axis=0), axis=1))]; Lt = Tt[-1]; Tt /= Lt
    sp = lambda t: np.array([np.interp(t, Tt, tp[:, i]) for i in range(3)])
    # smooth the control polygon once
    fine = np.array([sp(t) for t in np.linspace(0, 1, 60)])
    for _ in range(25): fine[1:-1] = .5 * fine[1:-1] + .25 * (fine[:-2] + fine[2:])
    ft = np.linspace(0, 1, 60); sp = lambda t: np.array([np.interp(t, ft, fine[:, i]) for i in range(3)])
    def tw(t):
        x = np.interp(t, Tt, np.arange(7)); i = min(int(x), 5); fr = x - i
        w = {f'tail{i+1}': 1.}
        if fr > .5 and i < 5: w = {f'tail{i+1}': 1.5 - fr, f'tail{i+2}': fr - .5}
        elif fr < .5: w = {f'tail{i+1}': .5 + fr, (f'tail{i}' if i else 'pelvis'): .5 - fr}
        return w
    full = {'flowing': 1.18, 'double': 1.2, 'sparse': .7, 'pulled': .85}.get(style, 1.) * (1.15 if p['feather'] > .9 else 1.)
    for j in range(int(120 * min(full, 1.1))):
        t0 = rng.uniform(0, .30) ** 1.1; ph = rng.uniform(0, math.tau); rad = rng.uniform(.35, 1.) ** .6
        t1 = min(1.0, rng.uniform(.80, 1.02)) if j % 4 else rng.uniform(.5, .8); M = 13; pts = []
        for i in range(M):
            tt = i / (M - 1); t = t0 + (t1 - t0) * tt; c = sp(t)
            r = rad * full * H * (.020 + .058 * math.sin(math.pi * min(1, max(0, (t - .02)) ** .72 * .92)) ** 1.)
            r = r * min(1., .35 + tt * 3.)
            pts.append(c + np.array([math.cos(ph) * r * .85, math.sin(ph) * r * 1.0, 0]) + np.array([math.sin(tt * 6 + ph) * .006 * H * tt, 0, 0]))
        pts = np.array(pts); out = np.array([math.cos(ph), math.sin(ph), .15]); sd = np.array([-math.sin(ph), math.cos(ph), 0.])
        R.add(pts, sd, rng.uniform(.040, .062) * H * (.8 + .3 * full), lambda i, t0=t0, t1=t1: tw(t0 + (t1 - t0) * i / 12), k, rng.uniform(0, 1), np.array([out] * M), taper=.40, bow=.08); k += 1
    R.object('Tail', ctx, 'horse_hair')

    # ---- feathering on the lower legs ----
    fe = p['feather']
    if fe > 0:
        R = Ribbons()
        for sg, sd in ((1, 'L'), (-1, 'R')):
            for kn, ft_, cor, K in ((a.knee, a.ffet, a.fcor, 'F'), (a.hock, a.hfet, a.hcor, 'H')):
                n = int(70 * fe + 18)
                for j in range(n):
                    h = rng.uniform(0, 1) ** (1.2 if fe > .6 else 2.2); base_z = ft_[1] + (kn[1] - ft_[1]) * h * (.20 + .62 * fe) - .015
                    ph = math.pi + rng.uniform(-1.35, 1.35) if j % 4 else rng.uniform(0, math.tau)
                    if j % 4 == 0: base_z = ft_[1] - .02 + rng.uniform(-.02, .02)
                    c = np.array([np.interp(base_z, [cor[1], ft_[1], kn[1]], [q[i] for q in (cor, ft_, kn)]) for i in (0, 2)])
                    dv = np.array([math.sin(ph) , math.cos(ph)])                 # x, f
                    o = np.array([(c[1] * sg + dv[0] * .3) * H, -(c[0] + dv[1] * .3) * H, base_z * H]); hit = bvh.ray_cast(Vector(o), Vector((-dv[0], dv[1], 0)), .4 * H)
                    if hit[0] is None: continue
                    q = np.array(hit[0]); out = np.array([dv[0], -dv[1], 0.]); ln = H * (.05 + .125 * fe) * rng.uniform(.7, 1.15); M = 6; pts = [q - out * .006]
                    ln = min(ln, max(.03, q[2] - .012 * H))
                    for i in range(1, M):
                        tt = i / (M - 1); v = out * (.55 * (1 - tt) + .16) + np.array([0, 0, -1.]); v /= np.linalg.norm(v); pts.append(pts[-1] + v * ln / (M - 1))
                    b = 'cannon' + K + sd; b2 = 'pastern' + K + sd; low = q[2] / H < ft_[1] + .04
                    R.add(np.array(pts), np.array([dv[1], dv[0], 0.]), .030 * H * (.8 + .7 * fe), lambda i, low=low, b=b, b2=b2: ({b2: .3 + .1 * i, b: .7 - .1 * i} if low else {b: 1.}), k, rng.uniform(0, 1), np.array([out + [0, 0, .3]] * M), taper=.35, bow=.1, stiff=.6); k += 1
        R.object('Feather', ctx, 'horse_feather')
