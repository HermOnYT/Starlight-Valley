"""Hair strand atlas and coat pattern maps."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'common'))
import numpy as np
from img import save_png, fbm, cells, normal_from_height
OUT = os.path.join(HERE, '..', '..', 'assets', 'textures', 'horse'); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(5)

# ---- hair: four locks side by side, root at the top row, pointed ends at the bottom
H, W = 1024, 1024; cov = np.zeros((H, W)); lum = np.full((H, W), .5); hgt = np.zeros((H, W)); ident = np.full((H, W), .5)
x = np.arange(W // 4)
for c in range(4):
    for k in range(150):
        t_end = rng.uniform(.62, 1.) ** .8 if k > 40 else rng.uniform(.88, 1.); u0 = rng.uniform(.05, .95); conv = rng.uniform(.25, .8)
        a, b, ph = rng.uniform(.004, .022), rng.uniform(1, 3), rng.uniform(0, 6); wd = rng.uniform(1.2, 4.2); l0 = rng.uniform(.15, .95); ii = rng.random()
        t = np.arange(H) / H; u = .5 + (u0 - .5) * (1 - conv * np.clip(t * 1.1 - .15, 0, 1) ** 1.6) + a * np.sin(t * b * 6.28 + ph) * t
        w = wd * np.clip((t_end - t) / .35, 0, 1) ** .7 * (.7 + .3 * np.clip(t * 8, 0, 1))
        rows = np.nonzero(w > .15)[0]
        for r in rows:
            cx = u[r] * (W // 4); i0, i1 = max(int(cx - w[r] - 1), 0), min(int(cx + w[r] + 2), W // 4)
            if i1 <= i0: continue
            d = np.abs(np.arange(i0, i1) - cx) / w[r]; al = np.clip((1 - d) * w[r], 0, 1); h = np.sqrt(np.clip(1 - d * d, 0, 1)); s = slice(c * W // 4 + i0, c * W // 4 + i1)
            lum[r, s] = lum[r, s] * (1 - al) + (l0 * (.6 + .4 * h)) * al; hgt[r, s] = hgt[r, s] * (1 - al) + (h * .6 + .4 * ii) * al; ident[r, s] = ident[r, s] * (1 - al) + ii * al
            cov[r, s] = np.maximum(cov[r, s], al)
save_png(os.path.join(OUT, 'hair_strands.png'), np.stack([lum, ident, hgt, cov], -1))

# ---- coat patterns (tileable): R fur streaks, G dapples, B large patch noise, A leopard/roan ticking
n = 1024
fur = fbm(n, .55, 1, 6, 420, (1, .16)) * .6 + fbm(n, .3, 2, 40, 500, (1, .22)) * .5
f1, f2, idd = cells(n, 144, 3, .95); f1 = f1 + fbm(n, 1.5, 4, 5) * .05; rr = np.random.default_rng(12).uniform(.26, .44, 144)[idd]; dap = np.exp(-np.clip(f1 / rr, 0, 9) ** 2.4)
patch = fbm(n, 1.9, 6, 1, 60); patch = .5 + patch * .17
f1, _, idm = cells(n, 256, 7, 1.); r = np.random.default_rng(8).random(256) ** 1.6 * .34 + .06; keep = np.random.default_rng(9).random(256) < .8
warp = fbm(n, 1.4, 10, 4) * .05; spots = np.clip((r[idm] - f1 + warp) / .05, 0, 1) * keep[idm]
tick = np.clip(fbm(n, .25, 11, 60, 480, (1, .4)) * .35 + .5, 0, 1)
save_png(os.path.join(OUT, 'coat_maps.png'), np.stack([np.clip(.5 + fur * .16, 0, 1), dap, np.clip(patch, 0, 1), spots], -1))
save_png(os.path.join(OUT, 'coat_ticking.png'), tick)
save_png(os.path.join(OUT, 'fur_normal.png'), normal_from_height(fur, .55))
# ---- quilted saddle pad / leather / woven strap normals
y, xx = np.meshgrid(np.arange(512) / 512, np.arange(512) / 512, indexing='ij')
q = np.abs(np.sin((xx + y) * math.pi * 6)) * np.abs(np.sin((xx - y) * math.pi * 6)); save_png(os.path.join(OUT, 'quilt_normal.png'), normal_from_height(q ** .5 * 9 + fbm(512, .4, 3, 30) * .18, .6))
f1, f2, _ = cells(512, 2500, 4); le = np.clip((f2 - f1) * 3, 0, 1); save_png(os.path.join(OUT, 'leather_normal.png'), normal_from_height(le + fbm(512, 1., 6, 3) * .3, .8))
