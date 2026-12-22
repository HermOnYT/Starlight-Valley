"""Tack fitted to each horse by ray-casting onto its body: pad, saddle, girth, stirrups, bridle, halter, leg wraps. Also collects rider markers."""
import math
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
import studio


class Mesh:
    def __init__(s): s.v, s.f, s.uv, s.c, s.m = [], [], [], [], []

    def grid(s, P, UV, mat, col=(1, 1, 1, 1), close_u=False, flip=False):
        """P [nu][nv] points -> quads."""
        P = np.asarray(P, float); nu, nv = P.shape[:2]; o = len(s.v)
        C = np.broadcast_to(np.asarray(col, float), (nu, nv, 4))
        for i in range(nu):
            for j in range(nv): s.v.append(P[i, j]); s.uv.append(UV[i][j]); s.c.append(C[i, j])
        for i in range(nu if close_u else nu - 1):
            for j in range(nv - 1):
                a, b = o + i * nv + j, o + ((i + 1) % nu) * nv + j; q = (a, b, b + 1, a + 1)
                s.f.append(q[::-1] if flip else q); s.m.append(mat)

    def strap(s, pts, nrm, w, th, mat, closed=False, uvs=1.):
        """Bevelled leather strip along pts with outward normals."""
        pts, nrm = np.asarray(pts, float), np.asarray(nrm, float); n = len(pts)
        tan = np.roll(pts, -1, 0) - np.roll(pts, 1, 0) if closed else np.gradient(pts, axis=0)
        tan /= np.linalg.norm(tan, axis=1)[:, None] + 1e-9; sd = np.cross(tan, nrm); sd /= np.linalg.norm(sd, axis=1)[:, None] + 1e-9
        prof = [(-.5, -.3), (-.5, .55), (-.36, 1.), (.36, 1.), (.5, .55), (.5, -.3), (-.5, -.3)]
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        P = [[pts[i] + sd[i] * u * w + nrm[i] * v * th for u, v in prof] for i in range(n)]
        s.grid(P, [[(L[i] * uvs, k / 6 * .06) for k in range(7)] for i in range(n)], mat, close_u=closed)

    def torus(s, c, ax, r, tr, mat, n=20, m=8, sc=(1, 1), up=None):
        ax = np.asarray(ax, float); ax /= np.linalg.norm(ax); u = np.cross(ax, up if up is not None else [0, 0, 1.]); u /= np.linalg.norm(u); w = np.cross(ax, u)
        P = [[np.asarray(c) + (u * math.cos(a) * sc[0] + w * math.sin(a) * sc[1]) * (r + tr * math.cos(b)) + ax * tr * math.sin(b) for b in np.linspace(0, math.tau, m + 1)] for a in np.linspace(0, math.tau, n + 1)]
        s.grid(P, [[(i / n, j / m) for j in range(m + 1)] for i in range(n + 1)], mat)

    def tube(s, pts, r, mat, m=8):
        pts = np.asarray(pts, float); tan = np.gradient(pts, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]
        ref = np.array([.3, .2, 1.]); P = []
        for p, t in zip(pts, tan):
            u = np.cross(t, ref); u /= np.linalg.norm(u); w = np.cross(t, u); P.append([p + (u * math.cos(a) + w * math.sin(a)) * r for a in np.linspace(0, math.tau, m + 1)])
        s.grid(P, [[(i * .02, j / m) for j in range(m + 1)] for i in range(len(pts))], mat, flip=True)

    def object(s, name, ctx, weights, mats):
        import bpy, bmesh
        ob = studio.new_mesh(name, np.array(s.v), s.f); me = ob.data
        for m, (c, r) in mats.items(): me.materials.append(ctx['material'](m, c, r))
        names = list(mats); me.polygons.foreach_set('material_index', [names.index(m) for m in s.m])
        li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(s.uv, float)[li].ravel())
        ctx['set_color'](me, np.array(s.c))
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free()
        v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        W, nm = weights(v); ctx['skin'](ob, ctx['arm'], W, nm)
        return ob


LE = {'tack_leather': ((.09, .035, .015), .45), 'tack_metal': ((.8, .8, .82), .25), 'tack_accent': ((.7, .6, .3), .4)}


def build(ctx):
    a, H, bvh, arm = ctx['a'], ctx['H'], ctx['bvh'], ctx['arm']; p = a.p; L, lift = a.L, a.lift
    kd = KDTree(len(ctx['co']))
    for i, q in enumerate(ctx['co']): kd.insert(q, i)
    kd.balance()
    follow = lambda v: (np.array([sum(ctx['W'][i] / (d + 1e-4) for _, i, d in kd.find_n(q, 4)) for q in v]), ctx['names'])
    def norm_follow(only=None):
        def f(v):
            W, n = follow(v)
            if only:
                m = np.array([x in only for x in n]); W = W * m + 1e-6 * m
            return W / W.sum(1, keepdims=True), n
        return f
    rigid = lambda b: (lambda v: (np.ones((len(v), 1)), [b]))

    ax_z = (1.19 + lift) * H
    def around(f, th, off):
        """Point on the trunk at forward position f and angle th from the spine (positive = left)."""
        d = Vector((math.sin(th), 0, math.cos(th))); o = Vector((0, -f * L * H, ax_z))
        hit = bvh.ray_cast(o + d * 1.2, -d, 1.4)
        q, n = hit[0], hit[1]
        if n.dot(d) < 0: n = -n
        n = Vector((n.x, n.y * .4, n.z)).normalized()
        return np.array(q) + np.array(n) * off * H, np.array(n)

    r = math.radians
    # ---------------------------------------------------------------- pad
    M = Mesh(); nu, nv = 27, 41; fr, bk, low = .345, -.175, 63
    P = np.zeros((2, nu, nv, 3)); UV = [[None] * nv for _ in range(nu)]; col = np.ones((nu, nv, 4))
    for i in range(nu):
        s = i / (nu - 1)
        for j in range(nv):
            t = j / (nv - 1) * 2 - 1
            corner = max(0, abs(t) - .80) / .20; sq = 1 - .13 * corner ** 2.2                     # rounded lower corners
            f = (fr + bk) / 2 + (fr - bk) / 2 * (s * 2 - 1) * sq + .035 * abs(t) ** 2 * (1 if s > .3 else .4)
            th = t * r(low) * (1 - .05 * (abs(s * 2 - 1) ** 6))
            edge = min(1, min(i, nu - 1 - i, j, nv - 1 - j) / 1.)
            P[0, i, j], _ = around(f, th, .013 + .006 * edge); P[1, i, j], _ = around(f, th, .001)
            UV[i][j] = (s * (fr - bk) * L * H, t * .62 * H); col[i, j, 0] = 0. if min(i, nu - 1 - i, j, nv - 1 - j) < 2 else 1.
    M.grid(P[0], UV, 'tack_pad', col)
    rim = [(i, 0) for i in range(nu)] + [(nu - 1, j) for j in range(1, nv)] + [(i, nv - 1) for i in range(nu - 2, -1, -1)] + [(0, j) for j in range(nv - 2, -1, -1)]
    M.grid([[P[0, i, j], P[1, i, j]] for i, j in rim], [[(0, 0), (.01, 0)]] * len(rim), 'tack_pad', (0, 1, 1, 1), flip=True)
    M.object('Pad', ctx, norm_follow(('chest', 'loin', 'pelvis')), {'tack_pad': ((.12, .2, .42), .85)})

    # ---------------------------------------------------------------- saddle
    M = Mesh()
    top = lambda f, x: np.array(bvh.ray_cast(Vector((x * H, -f * L * H, 2.6 * H)), Vector((0, 0, -1)), 3.)[0])
    ns, nq = 25, 21; seat = np.zeros((ns, nq, 3)); uvs = [[None] * nq for _ in range(ns)]
    for i in range(ns):
        s = i / (ns - 1)                                     # 0 pommel .. 1 cantle
        f = .265 - .425 * s
        hgt = np.interp(s, [0, .06, .18, .5, .78, .93, 1.], [.060, .088, .078, .050, .078, .125, .110])
        hw = np.interp(s, [0, .08, .3, .55, .8, .95, 1.], [.050, .070, .092, .128, .172, .165, .135])
        base = max(top(f, 0)[2], top(f, .03)[2])
        for j in range(nq):
            u = j / (nq - 1) * 2 - 1; x = hw * u
            crown = (1 - abs(u) ** 2.6)
            dip = .012 * (1 - u * u) * math.sin(math.pi * s)
            z_body = top(f, x)[2] + .020 * H
            z = base + hgt * H * (.32 + .68 * crown) - dip * H - abs(u) ** 2 * (base - z_body) * .9
            if j in (0, nq - 1): z = z_body - .004 * H
            seat[i, j] = (x * H, -f * L * H + (.020 * H * (1 - u * u) if s > .85 else 0), max(z, z_body - .004 * H)); uvs[i][j] = (s * .45, u * .2)
    M.grid(seat, uvs, 'tack_leather')
    for i_, fl in ((0, False), (ns - 1, True)):             # close pommel and cantle
        c = seat[i_].mean(0) - [0, 0, .015 * H]; c[2] = top(.265 - .425 * i_ / (ns - 1), 0)[2] + .012 * H
        M.grid([seat[i_], np.repeat(c[None], nq, 0)], [[(0, 0)] * nq] * 2, 'tack_leather', flip=not fl)
    # flaps with knee rolls
    for sg in (1, -1):
        nu, nv = 17, 19; O = np.zeros((nu, nv, 3)); I = O.copy(); uv = [[None] * nv for _ in range(nu)]
        for i in range(nu):
            s = i / (nu - 1)
            for j in range(nv):
                t = j / (nv - 1); th = r(14 + 62 * t)
                hwid = .118 * (1 + .12 * math.sin(math.pi * t)) * (1 - max(0, t - .72) ** 2 * 7.0)
                ctr = .105 + .075 * math.sin(math.pi * min(t * .75, 1)) - .015 * t
                f = ctr + hwid * (1 - 2 * s)
                e = min(i, nu - 1 - i, nv - 1 - j) ; roll = .016 * math.exp(-((s - .17) / .09) ** 2) * math.sin(math.pi * min(1, t * 1.15)) 
                O[i, j], _ = around(f, th * sg, .027 + (.006 if e > 0 else 0) + roll); I[i, j], _ = around(f, th * sg, .018); uv[i][j] = (s * .3, t * .5)
        M.grid(O, uv, 'tack_leather', flip=sg < 0)
        rim = [(i, nv - 1) for i in range(nu)]; rim = [(0, j) for j in range(nv)] + rim[1:] + [(nu - 1, j) for j in range(nv - 2, -1, -1)]
        M.grid([[O[q], I[q]] for q in rim], [[(0, 0), (.01, 0)]] * len(rim), 'tack_leather', flip=sg > 0)
        # billets / girth
    P_ = []; N_ = []
    for th in np.linspace(r(66), r(294), 41):
        q, n = around(.155, th, .010); P_.append(q); N_.append(n)
    M.strap(P_, N_, .085 * H, .010 * H, 'tack_leather')
    ctx['stir'] = {}
    for sg, sd in ((1, 'L'), (-1, 'R')):
        pts, nn = [], []
        for th in np.linspace(24, 74, 9):
            q, n = around(.135, r(th) * sg, .046); pts.append(q); nn.append(n)
        # hang free below the widest part of the barrel
        k = int(np.argmax([abs(q[0]) for q in pts])); pts, nn = pts[:k + 1], nn[:k + 1]
        q = pts[-1].copy(); z_end = max((0.905 + lift) * H, float(seat[int(ns * .56), nq // 2][2]) - (.67 - .9 * max(0, abs(q[0]) - .31)))   # a rider's leg is only so long
        for z in np.linspace(q[2], z_end, 6)[1:]: pts.append(np.array([q[0] + sg * .004, q[1], z])); nn.append(np.array([sg, 0., 0.]))
        M.strap(pts, nn, .026 * H, .005 * H, 'tack_leather')
        c = pts[-1] - [0, 0, .070]; hh = .062
        arch = [c + np.array([sg * .0 + .055 * math.cos(t), 0, .070 * math.sin(t) ** .8 if math.sin(t) > 0 else 0]) for t in np.linspace(0, math.pi, 15)]
        arch = [c + [.055, 0, -.045]] + arch + [c + [-.055, 0, -.045]]
        M.tube(arch, .0055, 'tack_metal')
        tr = [[c + np.array([x, y, -.045 + zz]) for zz, y in ((-.005, -.022), (.005, -.022), (.005, .022), (-.005, .022), (-.005, -.022))] for x in np.linspace(-.060, .060, 5)]
        M.grid(tr, [[(0, 0)] * 5] * 5, 'tack_metal', flip=True)
        ctx['stir'][sd] = c + [0, 0, -.040]
    M.object('Saddle', ctx, rigid('chest'), LE)
    seat_pt = seat[int(ns * .56), nq // 2]

    # ---------------------------------------------------------------- head straps
    hd = np.array([0, -a.hd[0], a.hd[1]]); hn = np.array([0, -a.hn[0], a.hn[1]]); hs = p['head']
    def hring(t, ang, off, v0=-.030, dt=0.):
        """Surface point around the head axis; ang 0 = forehead, 90 deg = left cheek."""
        t2 = t + dt; fz = a.headpt(t2, v0); c = np.array([0, -fz[0], fz[1]]) * H
        d = hn * math.cos(ang) + np.array([1., 0, 0]) * math.sin(ang); hit = bvh.ray_cast(Vector(c), Vector(d), .5)
        lim = np.interp(t2, [0, .2, .31, .42, .54, .68, .82], [.115, .142, .150, .132, .088, .058, .052]) * hs * H
        lim = lim * abs(math.cos(ang)) + .095 * hs * H * abs(math.sin(ang))
        if math.cos(ang) < 0 and (hit[0] is None or hit[3] > lim * 1.25): return c + d * (lim + off * H), d
        if hit[0] is None: return c + d * .09 * H, d
        n = np.array(hit[1]); n = n * (.35 if n @ d > 0 else -.35) + d * .65; n /= np.linalg.norm(n)
        return np.array(hit[0]) + n * off * H, n
    def relax(P, it=12):
        P = np.array(P)
        for _ in range(it): P[1:-1] = .5 * P[1:-1] + .25 * (P[:-2] + P[2:])
        return P
    def ring(M, t, a0, a1, w, mat, off=.003, dt=lambda x: 0., closed=False, n=33, v0=-.030, th=.0045):
        pts, nn = zip(*[hring(t, x, off, v0, dt(x)) for x in (np.linspace(r(a0), r(a1), n) if not closed else np.linspace(0, math.tau, n, endpoint=False))])
        pts = np.array(pts) if closed else relax(pts); nn = relax(nn)
        M.strap(pts, nn, w * H, th * H, mat, closed=closed)
    def cheek(M, sg, t0, a0, t1, a1, w, mat, off=.003):
        pts, nn = zip(*[hring(t0 + (t1 - t0) * u, r(a0 + (a1 - a0) * u) * sg, off) for u in np.linspace(0, 1, 17)]); M.strap(relax(pts), relax(nn), w * H, .0045 * H, mat)
    bit = {}
    M = Mesh()
    ring(M, .50, 0, 360, .026, 'tack_leather', closed=True, n=40, dt=lambda x: .035 * (1 - math.cos(x)) * -.5)
    ring(M, .175, -88, 88, .022, 'tack_accent', off=.004)
    ring(M, .015, -92, 92, .026, 'tack_leather', off=.004, v0=-.03)
    ring(M, .10, 92, 268, .016, 'tack_leather', off=.003, dt=lambda x: .17 * max(0., math.sin((x - r(92)) / r(176) * math.pi)) ** .7)
    for sg, sd in ((1, 'L'), (-1, 'R')):
        cheek(M, sg, .015, 90, .175, 88, .022, 'tack_leather'); cheek(M, sg, .175, 88, .50, 97, .018, 'tack_leather'); cheek(M, sg, .50, 97, .80, 101, .018, 'tack_leather')
        q, n = hring(.815, r(101) * sg, .008); M.torus(q, [sg, 0, 0.], .030 * H, .0042 * H, 'tack_metal', up=hd); bit[sd] = q
        for t_, a_ in ((.175, 88), (.50, 97)):
            q2, n2 = hring(t_, r(a_) * sg, .008); M.torus(q2, n2, .010 * H, .003 * H, 'tack_metal', n=12, m=6)
    hw = lambda v: norm_follow(('head', 'neck4', 'jaw'))(v)
    M.object('Bridle', ctx, rigid('head'), LE)
    M = Mesh(); HA = {'tack_halter': ((.35, .06, .08), .8), 'tack_metal': LE['tack_metal']}
    ring(M, .52, 0, 360, .028, 'tack_halter', closed=True, n=40); ring(M, .015, -92, 92, .028, 'tack_halter', off=.004)
    ring(M, .20, 92, 268, .024, 'tack_halter', dt=lambda x: .12 * max(0., math.sin((x - r(92)) / r(176) * math.pi)) ** .7)
    for sg in (1, -1):
        cheek(M, sg, .015, 90, .20, 92, .026, 'tack_halter'); cheek(M, sg, .20, 92, .52, 99, .026, 'tack_halter')
        for t_, a_ in ((.20, 92), (.52, 99)):
            q2, n2 = hring(t_, r(a_) * sg, .007); M.torus(q2, n2, .017 * H, .0035 * H, 'tack_metal', n=14, m=6)
    q, n = hring(.52, math.pi, .018); M.torus(q, [1., 0, 0], .020 * H, .0038 * H, 'tack_metal', n=14, m=6)
    M.object('Halter', ctx, rigid('head'), HA)

    # ---------------------------------------------------------------- leg wraps
    M = Mesh()
    for sg in (1, -1):
        for kn, ft in ((a.knee, a.ffet), (a.hock, a.hfet)):
            n, m = 19, 18; P = []
            for i in range(n):
                t = i / (n - 1); z = (kn[1] - .075) + (ft[1] - .012 - kn[1] + .075) * t; c = [np.interp(z, [ft[1], kn[1]], [ft[k], kn[k]]) for k in (0, 2)]; row = []
                for j in range(m + 1):
                    an = math.tau * j / m; d = np.array([math.cos(an), math.sin(an), 0.]); o = np.array([sg * c[1] * H, -c[0] * H, z * H])
                    hit = bvh.ray_cast(Vector(o), Vector(d), .3); q = np.array(hit[0]) if hit[0] is not None else o + d * .035 * H
                    ov = ((t * 7 + j / m) % 1.); edge = 0 if i in (0, n - 1) else 1
                    row.append(q + d * H * (.004 + edge * (.006 + .0035 * ov)))
                P.append(row)
            M.grid(P, [[(j / m * .3, i * .02) for j in range(m + 1)] for i in range(n)], 'tack_wraps', flip=True)
    M.object('Wraps', ctx, norm_follow(), {'tack_wraps': ((.12, .2, .42), .9)})

    g = lambda q: [round(float(q[0]), 4), round(float(q[2]), 4), round(float(-q[1]), 4)]      # Blender -> glTF axes
    G = lambda f, z, x=0.: [round(float(x * H), 4), round(float(z * H), 4), round(float(f * H), 4)]
    e = a.headpt(1.02, -.02); w = max(abs(around(.13, r(t), 0)[0][0]) for t in (70, 80, 90))
    ctx['markers'] = dict(seat=g(seat_pt), stirrup_l=g(ctx['stir']['L']), stirrup_r=g(ctx['stir']['R']), bit_l=g(bit['L']), bit_r=g(bit['R']), mouth=G(e[0], e[1]), poll=G(*a.poll), withers=G(.40 * L, 1.575 + lift),
                          eye=G(a.eye[1], a.eye[2], a.eye[0]), barrel=round(float(w), 4), chest_f=round(.72 * L * H, 4), rump_f=round(.80 * L * H, 4), neck_mid=G(*a.neck[2]))
