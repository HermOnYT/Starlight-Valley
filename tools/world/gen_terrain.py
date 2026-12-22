"""Builds the height field, splat maps and plant scatter for the whole map (numpy only).
Run: blender -b --factory-startup -P tools/world/gen_terrain.py [-- preview.png]"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, 'blender', 'common')]
import numpy as np
import img, layout as L

N = L.SIZE + 1; OUT = os.path.join(ROOT, 'assets', 'world'); os.makedirs(OUT, exist_ok=True)
ax = np.arange(N) - L.SIZE / 2; X, Z = np.meshgrid(ax, ax)          # arrays are [z, x]
X = X.astype(np.float32); Z = Z.astype(np.float32)
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lerp = lambda a, b, t: a + (b - a) * t


def noise(cell, seed):
    """Smooth gradient noise, about -1..1, feature size `cell` metres."""
    n = int(L.SIZE / cell) + 3; a = np.random.default_rng(seed).uniform(0, math.tau, (n, n)); gx, gz = np.cos(a), np.sin(a)
    u = np.arange(N) / cell; i = u.astype(int); f = (u - i); w = f * f * f * (f * (f * 6 - 15) + 10); o = 0
    for dz in (0, 1):
        for dx in (0, 1):
            ii = np.ix_(i + dz, i + dx); o = o + (gx[ii] * (f[None] - dx) + gz[ii] * (f[:, None] - dz)) * (w[None] if dx else 1 - w[None]) * (w[:, None] if dz else 1 - w[:, None])
    return (o * 1.5).astype(np.float32)
def fbm(cell, seed, o=4, g=.5): return sum(noise(cell / 2 ** k, seed + k * 13) * g ** k for k in range(o))
def ridge(cell, seed, o=4):
    s, a = 0, 1.
    for k in range(o): s = s + (1 - np.abs(noise(cell / 2 ** k, seed + k * 7))) ** 2 * a; a *= .48
    return s / 1.9


def spline(pts, step=1.):
    P = np.array(pts, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]; n = max(2, int(np.linalg.norm((c - b)[:2]) / step)); t = np.linspace(0, 1, n, endpoint=False)[:, None]
        k = lambda p, q: max(np.linalg.norm((p - q)[:2]), 1e-6) ** .5       # centripetal: never loops at uneven spacing
        t0 = 0; t1 = k(a, b); t2 = t1 + k(b, c); t3 = t2 + k(c, d); u = t1 + (t2 - t1) * t
        A1 = (t1 - u) / t1 * a + u / t1 * b; A2 = (t2 - u) / (t2 - t1) * b + (u - t1) / (t2 - t1) * c; A3 = (t3 - u) / (t3 - t2) * c + (u - t2) / (t3 - t2) * d
        B1 = (t2 - u) / t2 * A1 + u / t2 * A2; B2 = (t3 - u) / (t3 - t1) * A2 + (u - t1) / (t3 - t1) * A3; o.append((t2 - u) / (t2 - t1) * B1 + (u - t1) / (t2 - t1) * B2)
    return np.vstack(o + [P[-2][None]])


def field(path, R):
    """distance to a polyline sampled at 1 m, and the index of its nearest sample"""
    D = np.full((N, N), 1e3, np.float32); I = np.zeros((N, N), np.int32)
    for i, p in enumerate(path):
        cx, cz = p[0] + L.SIZE / 2, p[1] + L.SIZE / 2; x0, x1, z0, z1 = max(0, int(cx) - R), min(N, int(cx) + R + 1), max(0, int(cz) - R), min(N, int(cz) + R + 1)
        if x0 >= x1 or z0 >= z1: continue
        d = np.hypot(ax[x0:x1][None] - p[0], ax[z0:z1][:, None] - p[1]); s = D[z0:z1, x0:x1]; m = d < s; s[m] = d[m]; I[z0:z1, x0:x1][m] = i
    return D, I
def gauss1(a, s):
    r = int(s * 3); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); return np.convolve(np.pad(a, r, 'edge'), k / k.sum(), 'valid')
def sample(H, x, z):
    u = np.clip(np.asarray(x) + L.SIZE / 2, 0, N - 1.001); v = np.clip(np.asarray(z) + L.SIZE / 2, 0, N - 1.001); i, j = u.astype(int), v.astype(int); f, g = u - i, v - j
    return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g


# ------------------------------------------------------------------ shape
hill = fbm(260, 1, 5); H = 19 + hill * 11 + fbm(70, 40, 3) * 1.6
forest = ss(-X + fbm(190, 5, 4) * 190, 290, 420) * ss(Z + fbm(170, 6, 3) * 150, -500, -380); H += forest * (8 + 14 * fbm(190, 8, 4) + ss(-X, 500, 900) * 16)
hi = ss(-Z + noise(300, 9) * 60, 360, 820); R = ridge(420, 21, 5); H += hi * (34 + 118 * R * ss(-Z, 380, 900)) + ss(-Z, 300, 520) * 8
H += 24 * np.exp(-(((X + 170) / 95) ** 2 + ((Z + 120) / 80) ** 2))                                   # windmill hill
H += ss(Z, 420, 800) * (10 + 16 * fbm(200, 31, 4))                                                         # southern downs
wr = fbm(210, 57, 4) * 150; rim = np.maximum.reduce([ss(-X + wr, 800, 1020), ss(-Z + wr, 850, 1030), ss(Z + wr, 780, 1015) * ss(-X, -760, -560)]); H += rim * (70 + 60 * ridge(170, 55, 4))
sh = np.array([L.shore(z) for z in ax], np.float32)[:, None]; dc = X - sh + noise(45, 71) * 7                                # + = out at sea
land = ss(-dc, 0, 170); low = 1.2 + np.clip(-dc, 0, 60) * .055; H = lerp(np.minimum(low, H), H, land)
head = ss(-dc + noise(30, 73) * 6, -4, 16) * np.exp(-(((X - 836) / 130) ** 2 + ((Z + 252) / 78) ** 2) ** 2); H = lerp(H, 30 + noise(60, 75) * 2, head)
H = np.where(dc > 0, np.maximum(-14, 1.2 * (1 - ss(dc, 0, 9)) - np.clip(dc, 0, 400) * .075), H) * (1 - head * (dc <= 12)) + H * head * (dc <= 12)
# river valley: ground eases down to just above the water
rv = spline(L.RIVER); rD, rI = field(rv[:, :2], 120); lvl = np.minimum.accumulate(gauss1(rv[:, 2], 8)); wid = rv[:, 3]; rl, rw = lvl[rI], wid[rI] + noise(23, 81) * .9 * (wid[rI] > 5.2)
H = np.where(rl > .3, lerp(rl + 2.2 + noise(37, 83) * .5, H, ss(rD, rw + 2, rw + 100)), H)
# level pads
mask_flat = np.zeros((N, N), np.float32); pads = []
for x, z, hx, hz, lv, fo in L.PADS:
    lv = float(sample(H, x, z)) if lv is None else lv; q = np.hypot(np.maximum(np.abs(X - x) - hx, 0), np.maximum(np.abs(Z - z) - hz, 0)); w = 1 - ss(q, 0, fo); H = lerp(H, lv, w); mask_flat = np.maximum(mask_flat, w); pads.append(lv)
# roads: level across, smooth along
rdD = np.full((N, N), 1e3, np.float32); dirt = np.zeros((N, N), np.float32); cobble = dirt.copy(); roads_out = {}; edge = noise(5, 91) * .55 + noise(2.2, 92) * .3
for name, (w, kind, pts) in L.ROADS.items():
    p = spline(pts); D, I = field(p, 22); hp = gauss1(sample(H, p[:, 0], p[:, 1]), 24)
    for b, bx, bz, _ in L.RIVER_BRIDGES:
        d = np.hypot(p[:, 0] - bx, p[:, 1] - bz); lb = float(lvl[np.argmin(np.hypot(rv[:, 0] - bx, rv[:, 1] - bz))]) + 2.0; hp = lerp(lb, hp, ss(d, 10, 45))
    H = lerp(hp[I], H, ss(D, w * .5 + .6, w * .5 + 9)); rdD = np.minimum(rdD, D - w / 2); m = 1 - ss(D + edge, w * .5 - .5, w * .5 + .6)
    if kind == 'cobble': cobble = np.maximum(cobble, m)
    else: dirt = np.maximum(dirt, m * (.82 + .18 * noise(9, 95)))
    roads_out[name] = [[round(float(a), 1), round(float(b), 1)] for a, b in p[::6]]
xp = spline(L.XC + [L.XC[0]]); xD, xI = field(xp, 14); H = lerp(gauss1(sample(H, xp[:, 0], xp[:, 1]), 9)[xI], H, ss(xD, 3, 11)); xc_mask = 1 - ss(xD + edge, 1.6, 3.2)
# channel
bed = rl - np.clip(1 - (rD / np.maximum(rw, .1)) ** 2, 0, 1) * np.minimum(1.35, .35 + rw * .16) - .15; bank = lerp(rl - .15, H, ss(rD, rw, rw + 3.4))
ch = rl > .05; H = np.where(ch & (rD < rw), np.minimum(bed, H), np.where(ch & (rD < rw + 3.4), np.minimum(bank, H), H))
mouth = (rl <= .05) & (rD < rw + 20); H = np.where(mouth, np.minimum(H, lerp(-1.4, np.maximum(H, 1), ss(rD, rw * .5, rw + 16))), H)
ponds = []; pondD = np.full((N, N), 1e3, np.float32)
for x, z, r, dep in L.PONDS:
    d = np.hypot(X - x, Z - z) + noise(14, 97) * 2.5; lv = float(sample(H, x, z)) - .1; H = lerp(lv + .25, H, ss(d, r, r + 16)); H = np.where(d < r, np.minimum(H, lv - dep * ss(-d, -r, -r + 6)), H); ponds.append([x, z, r + 5, round(lv - .02, 3)]); pondD = np.minimum(pondD, d - r)
H = H.astype(np.float32); gz, gx = np.gradient(H); slope = np.hypot(gx, gz); nrm = np.stack([-gx, np.ones_like(H), -gz], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)

# ------------------------------------------------------------------ splats
arena = np.zeros((N, N), np.float32)
for x, z, hx, hz, k in L.FLAT:
    q = np.maximum(np.abs(X - x) - hx, np.abs(Z - z) - hz) + (edge if k == 'cobble' else edge * .2); m = 1 - ss(q, -.4, .5)
    if k == 'arena': arena = np.maximum(arena, m)
    else: cobble = np.maximum(cobble, m)
sand = np.maximum(ss(-H + noise(25, 101) * 1.0, -4.6, -2.8) * ss(dc, -75, -45), (H < .6) * (dc > -90)); sand = np.maximum(sand, .8 * (1 - ss(rD, rw - .5, rw + 1.6)) * (rl < 40)); sand = np.maximum(sand, 1 - ss(pondD, -.5, 1.8)) * (1 - head * .8)
ff = forest * (.55 + .6 * ss(noise(32, 103) + .4 * noise(9, 104), -.5, .3)) * (1 - rim); dry = np.clip(ss(fbm(120, 105, 3), .1, .75) * .8 + hi * .45 + ss(-dc, 140, 20) * .5, 0, 1) * (1 - ff)
rock = np.clip(ss(slope + noise(12, 107) * .16, .62, .95) + hi * ss(noise(28, 109) + R - .5, .5, 1.) * .8, 0, 1) * (1 - mask_flat); road = np.maximum(dirt, cobble); rock *= (1 - road); rock = np.maximum(rock, (rl > 20) * (1 - ss(rD, rw + 1, rw + 4)) * .9)
wet = (H < .9) & (dc > -120); obj = np.zeros((N, N), np.float32); DIM = json.load(open(os.path.join(HERE, 'footprints.json')))
for a, x, z, yaw in [o[:4] for o in L.OBJECTS] + [tuple(b) for b in L.RIVER_BRIDGES]:
    if a not in DIM: continue
    x0, x1, z0, z1 = DIM[a]; c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); u = (X - x) * c - (Z - z) * s; v = (X - x) * s + (Z - z) * c; obj = np.maximum(obj, 1 - ss(np.maximum(np.maximum(x0 - u, u - x1), np.maximum(z0 - v, v - z1)), 0, .5))
grass = np.clip((1 - ss(road, .12, .55)) * (1 - ss(sand, .15, .5)) * (1 - ss(rock, .25, .65)) * (1 - arena) * (1 - obj) * (1 - ff * .75) * ss(H, .8, 2.) * (1 - ss(slope, .7, 1.)) * (1 - .8 * xc_mask), 0, 1) * (1 - .55 * mask_flat * (np.hypot((X + 35) / 150, (Z - 160) / 105) < 1.1))
b8 = lambda *a: np.round(np.clip(np.stack(a, -1), 0, 1) * 255).astype(np.uint8)[:-1, :-1]
A = b8(np.maximum(dirt, xc_mask * .35), cobble, sand, arena); B = b8(ff, dry, rock, grass); NR = b8(nrm[..., 0] * .5 + .5, nrm[..., 2] * .5 + .5, np.maximum(ff, 0), np.clip(1 - ss(rD, rw, rw + 7) * ss(pondD, 0, 5), 0, 1))
H.tofile(os.path.join(OUT, 'height.bin'))
for n, a in (('splat_a', A), ('splat_b', B), ('normal', NR)): a.tofile(os.path.join(OUT, n + '.bin'))

# ------------------------------------------------------------------ scatter
rng = np.random.default_rng(7); inst = {}
block = np.maximum.reduce([road > .1, arena > .1, obj > .05]).astype(np.float32)
def scatter(cell, dens, kinds, smin, smax, sink=0., clear=2.5, xc=3., tilt=0., yaw=None):
    n = int(L.SIZE / cell); jx = (np.arange(n)[None] + rng.random((n, n))) * cell - 1024; jz = (np.arange(n)[:, None] + rng.random((n, n))) * cell - 1024; x, z = jx.ravel(), jz.ravel()
    p = sample(dens, x, z) * (sample(rdD, x, z) > clear) * (sample(xD, x, z) > xc) * (np.abs(x) < 1012) * (np.abs(z) < 1012); 
    k = max(1., clear); 
    for ox, oz in ((0, 0), (k, 0), (-k, 0), (0, k), (0, -k)): p = p * (sample(block, x + ox, z + oz) < .1)
    m = rng.random(len(x)) < p; x, z = x[m], z[m]; w = np.array([k_[1] for k_ in kinds], float); t = rng.choice(len(kinds), len(x), p=w / w.sum()); s = rng.uniform(smin, smax, len(x)); y = sample(H, x, z) - sink * s; a = rng.uniform(0, math.tau, len(x)) if yaw is None else yaw(x, z)
    for i, (k_, _) in enumerate(kinds): q = t == i; inst.setdefault(k_, []).append(np.stack([x[q], y[q], z[q], a[q], s[q]], 1))
    return len(x)
FL = mask_flat < .5; est = 1 - np.clip(mask_flat, 0, 1) ** .5; dry_land = (H > 1.6) * (rD > rw + 3) * (pondD > 3) * (slope < .8); shr = noise(60, 201); C = {}
pine = ss(H + noise(110, 203) * 22, 34, 48)
C['forest'] = scatter(7.2, forest * dry_land * est * (.55 + .45 * ss(noise(40, 205), -.4, .2)) * (1 - pine * .8) * (1 - rim * .6), [('oak_a', 3), ('oak_b', 2), ('oak_c', 3), ('birch_a', 2.4), ('birch_b', 1.6), ('pine_a', 2), ('pine_b', 1.5), ('dead_tree_a', .25), ('sapling_a', 1)], .85, 1.3, .1, 3.2, 5)
C['pines'] = scatter(7.4, np.clip(forest * pine * .9 + hi * ss(noise(130, 207), .05, .45) * ss(-H, -118, -70) * .7 + rim * ss(-H, -130, -80) * .6, 0, 1) * dry_land * est, [('pine_a', 3), ('pine_b', 3), ('pine_c', 2), ('dead_tree_a', .15)], .8, 1.35, .1, 3.2, 5)
open_ = (1 - forest) * (1 - hi) * dry_land * est * (dc < -60)
C['copses'] = scatter(10, open_ * np.clip(ss(fbm(95, 209, 2), .28, .6) * .85 + .05, 0, 1), [('oak_a', 3), ('oak_b', 3), ('oak_c', 2), ('birch_a', 2), ('birch_b', 1.5), ('apple_blossom_a', .4), ('sapling_a', .5)], .85, 1.25, .1, 5, 9)
C['river'] = scatter(9, (rl < 30) * (rl > .3) * (rD > rw + 2.4) * (rD < rw + 13) * .30 * est, [('willow_a', 3), ('birch_a', 1), ('birch_b', 1)], .8, 1.1, .2, 5, 6)
C['coastpine'] = scatter(16, ss(-dc, 50, 80) * ss(dc, -190, -140) * .35 * dry_land * est * (1 - head), [('pine_c', 3), ('pine_a', 1)], .7, 1.0, .1, 5)
lav = (np.abs(X - 520) < 58) & (np.abs(Z - 566) < 38) & ((Z % 4.2) < 1.7); orch = np.array([(x, z) for x in range(380, 445, 9) for z in range(-190, -138, 9)], float); orch += rng.normal(0, .6, orch.shape); orch = orch[sample(block, orch[:, 0], orch[:, 1]) < .1]; orch = orch[sample(rdD, orch[:, 0], orch[:, 1]) > 2]
inst.setdefault('apple_blossom_a', []).append(np.stack([orch[:, 0], sample(H, orch[:, 0], orch[:, 1]) - .1, orch[:, 1], rng.uniform(0, 6.2, len(orch)), rng.uniform(.75, .95, len(orch))], 1))
for a, x, z, s in L.TREES: inst.setdefault(a, []).append(np.array([[x, sample(H, x, z) - .1, z, rng.uniform(0, 6.2), s]]))
C['bush'] = scatter(6, dry_land * est * np.clip(forest * .22 + open_ * ss(fbm(70, 211, 2), .3, .6) * .4 + open_ * .02, 0, 1), [('bush_a', 1), ('bush_b', 1), ('bush_c', 1)], .7, 1.25, .08, 1.8, 5)
C['fern'] = scatter(2.6, dry_land * forest * est * ss(noise(17, 213), -.1, .5) * .55 * (1 - rim), [('fern_a', 1)], .7, 1.4, .03, .6, 3)
fl = lambda s: ss(noise(26, s) + .5 * noise(9, s + 1), .35, .7)
C['flowers'] = scatter(1.9, open_ * (fl(221) * .55) * (grass > .5), [('flower_poppy', 2), ('flower_daisy', 3), ('flower_cornflower', 2)], .7, 1.2, .02, .8, 2.5) + scatter(2., np.clip(open_ + .4 * hi, 0, 1) * fl(223) * .55 * (grass > .5), [('flower_buttercup', 3), ('flower_daisy', 2)], .7, 1.2, .02, .8, 2.5)
C['lavender'] = scatter(.8, lav * .9, [('flower_lavender', 1)], .9, 1.25, .02, .5)
C['heather'] = scatter(2.4, hi * ss(noise(30, 225), .0, .5) * dry_land * .7 * (H < 150) * (1 - rock), [('heather_a', 1)], .8, 1.5, .03, .6)
C['reeds'] = scatter(1.5, ((np.abs(rD - rw) < 1.0) * (rl < 22) * (rl > .3) * ss(noise(20, 227), -.05, .3) + (np.abs(pondD) < 1.2) * ss(noise(9, 228), -.2, .3)) * (xD > 6), [('reeds_a', 1)], .7, 1.15, .1, 1.5, 6)
C['lily'] = scatter(4, ((pondD < -4) * (X < 0) * .5 + (rD < rw - 2.2) * (rl < 12) * (rl > 5) * ss(noise(30, 229), .2, .5) * .5), [('lily_pads_a', 1)], .7, 1.2, 0, 1)
C['beachgrass'] = scatter(2.2, ss(dc, -95, -60) * ss(-dc, 22, 38) * ss(noise(16, 231), -.1, .4) * .6 * (H > 1.3), [('beach_grass_a', 1)], .8, 1.4, .04, 1)
C['logs'] = scatter(34, forest * dry_land * est * .45, [('fallen_log_a', 2), ('stump_a', 2)], .8, 1.2, .08, 3, 6)
C['rocks'] = scatter(9, np.clip(hi * .12 + forest * .035 + open_ * .012 + (np.abs(rD - rw) < 2.2) * .30 + (rl > 18) * (rD < rw + 3) * .5 + (np.abs(dc) < 14) * .06 + head * (dc > -8) * .5, 0, 1) * (mask_flat < .3), [('rock_a', 1), ('rock_b', 1), ('rock_c', 1), ('rock_d', 1), ('rock_e', 1.4), ('rock_f', 1)], .6, 1.5, .18, 2.2, 5)
C['boulders'] = scatter(26, np.clip(hi * .28 + (np.abs(X - sh) < 26) * (np.abs(Z + 252) < 130) * .7, 0, 1) * (mask_flat < .3), [('boulder_a', 1), ('boulder_b', 1)], .55, 1.2, .5, 6)
dn = lambda x, z: np.arctan2(sample(-gx, x, z), sample(-gz, x, z))
C['cliffs'] = scatter(24, ss(slope, .95, 1.4) * .8 * (mask_flat < .3) * (np.maximum(np.abs(X), np.abs(Z)) < 960), [('cliff_a', 1), ('cliff_b', 1), ('cliff_c', 1)], 1.3, 2.3, 4.6, 14, yaw=dn)
inst['sea_stack_a'] = [np.array([[x, sample(H, x, z) - 2, z, a, s]]) for x, z, a, s in ((948, -215, .3, 1.1), (975, -300, 2., .8), (905, -120, 4., .7), (860, 480, 1., .9))]
idx = {}; buf = []; o = 0
for k, v in inst.items(): v = np.concatenate(v).astype(np.float32); idx[k] = [o, len(v)]; o += len(v); buf.append(v)
np.concatenate(buf).tofile(os.path.join(OUT, 'scatter.bin'))
xl = np.r_[0, np.cumsum(np.hypot(*np.diff(xp, axis=0).T))]; at = lambda t: [float(np.interp(t * xl[-1], xl, xp[:, i])) for i in (0, 1)]; xj = []
for a, t in L.XC_JUMPS: p, q = at(t), at(t + .003); xj.append([a, round(p[0], 2), round(p[1], 2), round(math.degrees(math.atan2(q[0] - p[0], q[1] - p[1])), 1)])
json.dump(dict(scatter=idx, ponds=ponds, river=[[round(float(v), 2) for v in (rv[i, 0], rv[i, 1], lvl[i], wid[i])] for i in range(0, len(rv), 5)], roads=roads_out, xc=[[round(float(v), 1) for v in p] for p in xp[::5]], xc_jumps=xj, objects=L.OBJECTS, bridges=[[a, x, z, y, round(float(lvl[np.argmin(np.hypot(rv[:, 0] - x, rv[:, 1] - z))]) + 2., 2)] for a, x, z, y in L.RIVER_BRIDGES],
               fences=L.FENCES, shrines=L.SHRINES, locations=[dict(zip(('id', 'name', 'x', 'z', 'r', 'region'), l)) for l in L.LOCATIONS]), open(os.path.join(ROOT, 'data', 'world.json'), 'w', newline='\n'))
print('GEN', H.min(), H.max(), C, o); print('GEN road slopes', {k: round(float(np.abs(np.diff(sample(H, *np.array(v).T))).max() / 6), 2) for k, v in roads_out.items()})
if '--' in sys.argv:
    col = np.array([.36, .46, .22])[None, None] * np.ones((N, N, 1)); mixc = lambda c, m: col * (1 - m[..., None]) + np.array(c) * m[..., None]
    col = mixc((.62, .58, .32), dry); col = mixc((.25, .30, .15), ff); col = mixc((.45, .44, .43), rock); col = mixc((.86, .78, .58), sand); col = mixc((.55, .42, .28), dirt); col = mixc((.6, .6, .62), cobble); col = mixc((.85, .72, .5), arena); col = mixc((.55, .3, .2), obj)
    col *= np.clip(.35 + .9 * (nrm @ np.array([-.55, .65, -.5])), .2, 1.5)[..., None]; w = (H < 0) | ((rD < rw) & (H < rl)) | (pondD < -.5); col[w] = (.2, .42, .5)
    for k in inst:
        if k.split('_')[0] in ('oak', 'birch', 'pine', 'willow', 'apple', 'dead'):
            for v in inst[k]:
                i = np.clip(np.round(v[:, [2, 0]] + 1024).astype(int), 1, N - 2)
                for a in (-1, 0, 1):
                    for b in (-1, 0, 1): col[i[:, 0] + a, i[:, 1] + b] = (.12, .24, .12) if k[0] == 'p' else ((.85, .7, .72) if k[0] == 'a' else (.2, .33, .12))
    img.save_png(sys.argv[-1], np.clip(col[:-1:2, :-1:2], 0, 1) ** .8)
