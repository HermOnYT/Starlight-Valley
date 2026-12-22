"""Horse anatomy: landmarks and muscle volumes for every breed. All values in metres for a 1.60 m riding horse."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'common'))
import numpy as np
from sdf import Grid

DEFAULT = dict(H=1.0, leg=1.0, length=1.0, girth=1.0, chest=1.0, neck_len=1.0, neck_ang=0.0, neck=1.0, crest=0.0,
               head=1.0, profile=0.0, muzzle=1.0, bone=1.0, hoof=1.0, croup=0.0, hind=1.0, shoulder=1.0,
               feather=0.0, mane='long', mane_len=0.30, tail_len=1.0, tail_set=0.0, fat=0.0)

BREEDS = {
    'hanoverian': dict(H=1.05, neck_len=1.05, crest=0.15, hind=1.06, mane='pulled', mane_len=0.15),
    'arabian': dict(H=0.95, length=0.95, girth=0.94, neck_len=1.05, neck_ang=8, neck=0.88, crest=0.35, head=0.93, profile=-1.0,
                    muzzle=0.84, bone=0.90, hoof=0.92, croup=-0.7, hind=0.92, tail_set=1.0, mane='long', mane_len=0.30),
    'andalusian': dict(H=0.99, length=0.96, girth=1.05, neck_ang=10, neck=1.12, crest=0.9, profile=0.6, hind=1.05, croup=0.4,
                       mane='flowing', mane_len=0.52, tail_len=1.1),
    'friesian': dict(H=1.02, girth=1.08, neck_ang=14, neck=1.22, neck_len=1.06, crest=0.8, head=1.03, bone=1.18, hoof=1.18, feather=0.75,
                     mane='flowing', mane_len=0.58, tail_len=1.18, croup=0.3),
    'thoroughbred': dict(H=1.03, leg=1.05, length=1.03, girth=0.90, chest=0.88, neck_len=1.10, neck_ang=-4, neck=0.90, head=0.97, bone=0.92,
                         hoof=0.94, hind=0.98, mane='pulled', mane_len=0.13, tail_len=0.95),
    'quarter_horse': dict(H=0.955, leg=0.95, length=1.04, girth=1.08, chest=1.22, neck_ang=-7, neck=1.0, head=0.95, muzzle=0.95,
                          hind=1.18, shoulder=1.12, croup=0.25, mane='long', mane_len=0.24),
    'appaloosa': dict(H=0.965, length=1.01, girth=1.02, chest=1.04, neck_ang=-3, hind=1.07, mane='sparse', mane_len=0.16, tail_len=0.8),
    'icelandic': dict(H=0.86, leg=0.86, length=1.06, girth=1.16, chest=1.08, neck_len=0.90, neck=1.16, crest=0.3, head=1.07, bone=1.24,
                      hoof=1.10, fat=0.6, feather=0.25, mane='double', mane_len=0.46, tail_len=1.12, croup=0.4),
    'welsh_pony': dict(H=0.79, leg=0.90, length=1.02, girth=1.10, neck_ang=5, neck=1.16, crest=0.4, head=0.99, profile=-0.6, muzzle=0.88,
                       bone=1.04, hoof=0.98, fat=0.4, feather=0.15, mane='long', mane_len=0.34, tail_set=0.5),
    'clydesdale': dict(H=1.12, leg=0.99, length=1.05, girth=1.20, chest=1.32, neck=1.38, neck_ang=4, crest=0.5, head=1.06, profile=0.8,
                       muzzle=1.08, bone=1.55, hoof=1.55, hind=1.22, shoulder=1.25, feather=1.0, mane='long', mane_len=0.30, tail_len=0.85),
}


class Anatomy:
    """Resolved landmarks in sculpt space (f forward, z up)."""

    def __init__(s, breed):
        p = s.p = {**DEFAULT, **BREEDS[breed]}
        s.breed = breed
        s.belly_drop = 0.0
        s.leg_top = 0.93 * p['leg']            # elbow height
        s.lift = s.leg_top - 0.93              # everything above the elbow moves with leg length
        s.L = p['length']
        P = s.pt
        # neck: base -> poll curve, bent by crest and raised by neck_ang
        base = np.array([0.40, 1.20 + s.lift])
        base[0] *= s.L
        ang = np.radians(49 + p['neck_ang']); ln = 0.90 * p['neck_len']
        d = np.array([np.cos(ang), np.sin(ang)]); n = np.array([-d[1], d[0]])
        c = p['crest']
        s.neck = [base + d * ln * t + n * ln * a for t, a in
                  ((0, 0), (0.26, -0.035 + 0.01 * c), (0.55, -0.015 + 0.055 * c), (0.80, 0.02 + 0.075 * c), (1.0, 0.02 + 0.045 * c))]
        s.poll = s.neck[-1]
        s.head_ang = np.radians(-54 - 8 * max(c, 0) - 0.3 * p['neck_ang'])
        s.hl = 0.60 * p['head']
        s.hd = np.array([np.cos(s.head_ang), np.sin(s.head_ang)]); s.hn = np.array([-s.hd[1], s.hd[0]])
        b = p['bone']
        # leg joints (f, z, x)
        k = p['leg']; cx = 0.5 * (1 + p['chest'])
        s.scap_top = np.array([0.36 * s.L, 1.50 + s.lift, 0.09])
        s.shoulder = np.array([0.63 * s.L, 1.12 + s.lift, 0.130 * cx])
        s.elbow = np.array([0.43 * s.L, 0.945 + s.lift, 0.128 * cx])
        fx = 0.485 * s.L
        s.knee = np.array([fx, 0.495 * k, 0.122 * cx])
        s.ffet = np.array([fx, 0.200 * k ** .5, 0.118 * cx])
        s.hip = np.array([-0.52 * s.L, 1.27 + s.lift, 0.13])
        s.stifle = np.array([-0.40 * s.L, 0.975 + s.lift, 0.165])
        hx = -0.40 * s.L
        s.hock = np.array([hx - 0.375, 0.600 * k, 0.135])
        s.hfet = np.array([hx - 0.345, 0.215 * k ** .5, 0.128])

    def pt(s, f, z):
        return np.array([f * s.L, z + s.lift])

    def headpt(s, t, v=0.0):
        """Point on the head: t along the axis in head lengths, v dorsal offset in metres."""
        return s.poll + s.hd * (t * s.hl) + s.hn * v * s.p['head']


def sculpt(a, h=0.006):
    p = a.p; L = a.L; lift = a.lift
    top = a.poll[1] + 0.25
    g = Grid(-1.05 * L - 0.05, a.headpt(1.2)[0] + 0.15, -0.03, top, 0.44 * max(p['girth'], 1), h)
    G, C, HQ, SH, B = p['girth'], p['chest'], p['hind'], p['shoulder'], p['bone']
    fat = p['fat']; cr = p['croup']

    # --- trunk -----------------------------------------------------------
    tr = [  # f, half width, top z, bottom z, n_top, n_bottom   (loft runs backwards along a level axis)
        (0.715, .085 * C, 1.27, 1.03, 2.0, 2.0),
        (0.630, .150 * C, 1.37, .945, 2.0, 2.0),
        (0.520, .185 * C, 1.47, .875, 1.9, 2.0),
        (0.390, .205 * C, 1.575, .835, 1.5, 2.1),
        (0.230, .238 * G, 1.565, .822, 1.6, 2.1),
        (0.030, .272 * G, 1.505, .835 - .02 * fat, 1.95, 2.1),
        (-0.170, .278 * G, 1.505, .860 - .02 * fat, 2.0, 2.1),
        (-0.360, .245 * G, 1.553, .935 - .03 * fat, 1.95, 2.1),
        (-0.520, .205 * HQ, 1.560 - .015 * cr, 1.02, 1.95, 2.0),
        (-0.660, .155 * HQ, 1.505 - .045 * cr, 1.08, 1.9, 2.0),
        (-0.765, .075 * HQ, 1.425 - .070 * cr, 1.13, 1.8, 2.0)]
    ax = 1.19
    rows = [(f * L, ax + lift, 0.0, w, (ax - lo) * (0.55 + 0.45 * G), hi - ax, nd, nu) for f, w, hi, lo, nu, nd in tr]
    g.tube(rows, k=0.02, cap=(.6, .35))

    # --- neck ------------------------------------------------------------
    N = p['neck']; crest = p['crest']
    nk = [(.165 * C, .330, .300, 1.6, 2.1), (.138 * (N + C) / 2, .250 * N, .245 * N, 1.65, 2.1), (.102 * N, .182 * N + .015 * crest, .178 * N, 1.75, 2.1),
          (.081 * N, .138 * N + .012 * crest, .130 * N, 1.9, 2.1), (.068 * p['head'], .085, .095, 2.0, 2.0)]
    g.tube([(q[0], q[1], 0, w, u, d, nu, nd) for q, (w, u, d, nu, nd) in zip(a.neck, nk)], k=0.13, cap=(.5, .6))

    side = lambda x, q: (x, q[0], q[1])
    pt = a.pt
    # --- shoulder and foreleg musculature --------------------------------
    g.ellipsoid(side(.110 * C, pt(.470, 1.28)), (.060 * SH, .135, .250), .13, pitch=np.radians(-28), roll=.12)      # scapula
    g.ellipsoid(side(.140 * C, pt(.385, 1.060)), (.070 * SH, .135, .135), .10, pitch=np.radians(30))                # triceps
    g.ellipsoid(side(.118 * C, pt(.615, 1.110)), (.068 * SH, .085, .110), .09)                                      # point of shoulder
    g.ellipsoid(side(.062 * C, pt(.610, 1.010)), (.066 * C, .085, .110), .08, pitch=np.radians(25))                 # pectorals
    g.ellipsoid(side(.060, pt(.42, 1.44)), (.050, .17, .11), .09, pitch=np.radians(16))                             # trapezius
    # --- hindquarters ----------------------------------------------------
    g.ellipsoid(side(.112 * HQ, pt(-.470, 1.350)), (.110 * HQ, .235, .160 * (.6 + .4 * HQ)), .09, pitch=np.radians(14 + 5 * cr))
    g.ellipsoid(side(.120 * HQ, pt(-.640, 1.215)), (.088 * HQ, .145 * HQ, .215), .09, pitch=np.radians(4))           # biceps femoris
    g.ellipsoid(side(.080 * HQ, pt(-.730, 1.190)), (.058 * HQ, .085 * HQ, .165), .07, pitch=np.radians(14))          # semitendinosus
    g.ellipsoid(side(.105 * HQ, pt(-.665, 1.000)), (.055 * HQ, .070, .150), .10, pitch=np.radians(32))              # hamstring into gaskin
    g.ellipsoid(side(.168, pt(-.395, .985)), (.052, .060, .070), .06)                                               # stifle
    # flank hollow and the soft line behind the elbow
    g.ellipsoid(side(.315 * G, pt(-.345, 1.235)), (.050, .055, .12), .07, pitch=np.radians(-25), cut=True)
    g.ellipsoid(side(.285 * C, pt(.590, 1.230)), (.075, .020, .16), .07, pitch=np.radians(-26), cut=True)

    # --- legs ------------------------------------------------------------
    def mix(q, r, t):
        return q + (r - q) * t
    b, e, kn, ft = B, a.elbow, a.knee, a.ffet
    mus = .55 + .45 * b
    fl = [(e + [-.01, .13, 0], .062 * mus, .085, .095), (e + [.0, .03, 0], .074 * mus, .096, .100), (mix(e, kn, .16), .070 * mus, .086, .090), (mix(e, kn, .42), .058 * mus, .064 * mus, .064 * mus),
          (mix(e, kn, .72), .041 * b, .042 * b, .042 * b), (mix(e, kn, .88), .041 * b, .041 * b, .037 * b), (kn, .047 * b, .048 * b, .040 * b),
          (mix(kn, ft, .14), .039 * b, .037 * b, .040 * b), (mix(kn, ft, .30), .029 * b, .027 * b, .038 * b), (mix(kn, ft, .62), .027 * b, .026 * b, .036 * b),
          (mix(kn, ft, .85), .031 * b, .030 * b, .038 * b), (ft, .037 * b, .036 * b, .043 * b)]
    a.fcor = ft + [.062, -.118, .002]
    a.hcor = a.hfet + [.058, -.128, .002]
    past = lambda t0, cor: [(mix(t0, cor, .45), .031 * b, .030 * b, .032 * b), (mix(t0, cor, .85), .042 * p['hoof'] ** .7, .040 * p['hoof'] ** .7, .040 * p['hoof'] ** .7),
                            (cor, .049 * p['hoof'], .048 * p['hoof'], .046 * p['hoof'])]

    def leg(rows, k):
        # walks downwards: 'up' (left of travel) is the front of the leg
        g.tube([(q[0], q[1], q[2], w, fr, bk, 2.1, 2.1) for q, w, fr, bk in rows], k=k, cap=(.5, .4), n_samples=90)
    leg(fl + past(ft, a.fcor), .035)
    st, hk, hf = a.stifle, a.hock, a.hfet
    th = .4 + .6 * HQ
    hl = [(np.array([-.545 * L, 1.27 + lift, .110]), .100 * th, .180, .190 * th), (np.array([-.525 * L, 1.10 + lift, .128]), .105 * th, .190, .195 * th),
          (st + [-.095, -.005, -.018], .096 * th, .135, .185 * th), (mix(st, hk, .28), .084 * mus, .092, .140 * th), (mix(st, hk, .52), .066 * mus, .070 * mus, .094 * mus),
          (mix(st, hk, .78), .046 * b, .050 * b, .058 * b), (hk, .049 * b, .050 * b, .054 * b), (mix(hk, hf, .16), .042 * b, .043 * b, .049 * b),
          (mix(hk, hf, .36), .031 * b, .031 * b, .041 * b), (mix(hk, hf, .65), .029 * b, .028 * b, .038 * b), (mix(hk, hf, .87), .033 * b, .031 * b, .039 * b),
          (hf, .039 * b, .037 * b, .044 * b)]
    leg(hl + past(hf, a.hcor), .04)
    x = hk[2]
    g.capsule([(x, hk[0] - .058 * b, hk[1] + .040), (x, hk[0] - .040 * b, hk[1] - .055)], [.021 * b, .020 * b], .035)                 # point of hock
    g.capsule([(x, hk[0] - .058 * b, hk[1] + .040), (x, hk[0] + .130, hk[1] + .21)], [.015 * b, .030], .05)                      # achilles tendon
    g.ellipsoid((x + .034 * b, hk[0] - .012, hk[1] + .080), (.014, .04, .035), .03, cut=True)                                         # hollow over the hock
    g.ellipsoid((kn[2], kn[0] - .040 * b, kn[1] + .010), (.020 * b, .016 * b, .024), .02)                                             # accessory carpal
    for q, cf in ((ft, 1), (hf, 1)):
        g.ellipsoid((q[2], q[0] - .036 * b, q[1] - .012), (.024 * b, .018 * b, .022), .025)                                           # ergot
    # hooves
    for cor in (a.fcor, a.hcor):
        hoof(g, cor, p['hoof'], cor[1])

    head(g, a)
    g.blur(1)
    return g


def hoof(g, cor, s, zc):
    """Truncated cone with a sloping coronet; the wall leans about 52 degrees."""
    s_, X, Y, Z = g.box((cor[2] - .12 * s, cor[0] - .14 * s, -.03), (cor[2] + .12 * s, cor[0] + .18 * s, zc + .05))
    t = np.clip(Z / zc, 0, 1.2)
    cf = cor[0] + (1 - t) * .036 * s
    front = (.050 + (1 - t) * .028) * s; back = (.052 + (1 - t) * .004) * s; lat = (.050 + (1 - t) * .015) * s
    y = Y - cf
    e = np.sqrt(((X - cor[2]) / lat) ** 2 + (y / np.where(y > 0, front, back)) ** 2)
    d = (e - 1) * .05 * s
    toplim = Z - (zc - .004 + (Y - cor[0]) * -.10)
    d = np.maximum(np.maximum(d, toplim * .8), -Z * .9)
    g.union(s_, d.astype(np.float32), .006)


def head(g, a):
    p = a.p; hs = p['head']; prof = p['profile']; mz = p['muzzle']
    hp = lambda t, v=0., x=0.: (x * hs, *a.headpt(t, v))
    dish = lambda t: prof * .016 * np.sin(np.pi * np.clip((t - .25) / .65, 0, 1))
    rows = [  # t, lateral, dorsal, ventral, n_up, n_down
        (-.04, .060, .055, .090, 2.0, 2.0), (.08, .080, .072, .128, 2.2, 2.0), (.20, .094, .080, .158, 2.4, 2.0), (.31, .096, .077, .165, 2.5, 2.0),
        (.42, .080, .071, .148, 2.4, 2.0), (.54, .063, .064, .104, 2.3, 2.1), (.68, .053, .057, .074, 2.3, 2.2),
        (.82, .053 * mz, .055 * mz, .068 * mz, 2.3, 2.3), (.93, .052 * mz, .049 * mz, .066 * mz, 2.4, 2.4), (1.0, .043 * mz, .034 * mz, .052 * mz, 2.3, 2.3)]
    g.tube([(*a.headpt(t), 0, w * hs, (u + dish(t)) * hs, d * hs, nu, nd) for t, w, u, d, nu, nd in rows], k=.055, cap=(.6, .55))
    ha = a.head_ang
    E = lambda t, v, x, r, k, tilt=0., **kw: g.ellipsoid(hp(t, v, x), [q * hs for q in r], k, pitch=ha + tilt, **kw)
    E(.285, -.070, .052, (.040, .105, .098), .030)                       # masseter / jowl disc
    E(.30, .040, .070, (.030, .060, .026), .028)                          # orbital arch
    E(.44, -.004, .062, (.014, .115, .013), .024, tilt=-.10)              # facial crest
    E(.55, .040, .028, (.022, .150, .022), .030)                          # nasal bones
    E(.165, .030, .092, (.018, .045, .022), .045, cut=True)               # temporal hollow
    E(.60, -.018, .076, (.018, .110, .034), .035, cut=True)               # cheek hollow
    E(.13, -.055, .098, (.020, .030, .080), .040, cut=True)               # behind the jaw
    # eye socket + lids
    a.eye = np.array([.0850 * hs, *a.headpt(.300, .018)]); a.eye_r = .0310 * hs
    ey = a.eye
    E(.300, .018, .0855, (.028, .042, .037), .016)                        # lid mass
    E(.300, .017, .112, (.024, .0315, .0225), .006, cut=True)      # opening
    E(.292, .052, .089, (.010, .034, .008), .014)                         # brow fold
    E(.310, -.024, .091, (.007, .028, .005), .012)                        # lower lid fold
    # muzzle
    m = mz
    E(.865, .016 * m, .040 * m, (.024 * m, .042 * m, .032 * m), .022, tilt=.5)      # nostril wing
    E(.880, .015 * m, .062 * m, (.018 * m, .025 * m, .0125 * m), .010, tilt=.75, cut=True)
    E(.955, -.004, .018, (.032 * m, .030 * m, .034 * m), .022)            # upper lip
    E(.930, -.052 * m, .0, (.034 * m, .042 * m, .022 * m), .018)          # lower lip
    E(.870, -.064 * m, .0, (.026 * m, .032 * m, .020 * m), .020)          # chin
    # mouth line
    q = [hp(t, v * m, x * m) for t, v, x in ((1.02, -.034, .0), (.985, -.034, .034), (.93, -.033, .054), (.86, -.030, .060), (.80, -.024, .060))]
    g.capsule(q, [.0045 * hs, .0045 * hs, .0040 * hs, .0035 * hs, .003 * hs], .008, cut=True)
