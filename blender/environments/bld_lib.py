"""Shared mesh-building helpers for the architecture / prop generators.
Parts are accumulated as (verts, faces, per-loop uv + normal, material). UVs: 1 unit = 2 m, V along the grain."""
import bpy, os, sys, math, random
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TEX = os.path.join(ROOT, 'assets', 'textures'); MODELS = os.path.join(ROOT, 'assets', 'models')
TAU = math.tau
V = lambda *a: np.array(a, float)
def unit(v): v = np.asarray(v, float); n = np.linalg.norm(v); return v / n if n > 1e-12 else V(0, 0, 1)

# ---- palette (material names) ----
PLANK = 'sv_planks'; PLANK_D = 'sv_planks__c8ab8e'; PLANK_L = 'sv_planks__fff0d8'
BEAM = 'sv_beam'; BEAM_D = 'sv_beam__a89c8e'; BEAM_L = 'sv_beam__fff2dc'
SLATE = 'sv_roof_slate'; PLASTER = 'sv_plaster'; STONE = 'sv_stone_wall'; FLAG = 'sv_flagstone'; STRAW = 'sv_straw'; HAY = 'sv_straw__f0efcc'
IRON = 'sv_iron'; BRASS = 'sv_brass'; WHITE = 'sv_painted_white'; SAGE = 'sv_painted_white__8fa08a'; BLUE = 'sv_painted_white__7f93ab'; LAV = 'sv_painted_white__a99bc4'
CANVAS = 'sv_fabric_canvas'; GLASS = 'glass'; GLOW = 'emit_ffc47a'; DARK = 'plain_2b2521_r90_m0'; ROPE = 'plain_b79a6b_r90_m0'; LEATHER = 'plain_6b3f24_r55_m0'

def srgb(h): 
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]

def mat(name):
    """preview material that mirrors the in-game import rules of docs/ASSET_CONTRACT.md"""
    m = bpy.data.materials.get(name)
    if m and m.get('sv'): return m
    m = m or bpy.data.materials.new(name); m['sv'] = 1; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); L(b.outputs[0], out.inputs[0]); m.use_backface_culling = True
    if name.startswith('sv_'):
        s, _, tint = name[3:].partition('__')
        def tex(k, cs):
            p = os.path.join(TEX, f'{s}_{k}.png'); n = nt.nodes.new('ShaderNodeTexImage')
            if os.path.exists(p): n.image = bpy.data.images.load(p, check_existing=True); n.image.colorspace_settings.name = cs
            return n
        a, n, o = tex('albedo', 'sRGB'), tex('normal', 'Non-Color'), tex('orm', 'Non-Color')
        sep = nt.nodes.new('ShaderNodeSeparateColor'); L(o.outputs[0], sep.inputs[0]); L(sep.outputs[1], b.inputs['Roughness']); L(sep.outputs[2], b.inputs['Metallic'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); L(n.outputs[0], nm.inputs['Color']); L(nm.outputs[0], b.inputs['Normal'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        mx.inputs[7].default_value = (*(srgb(tint) if tint else (1, 1, 1)), 1); L(a.outputs[0], mx.inputs[6])
        m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = .6; L(mx.outputs[2], m2.inputs[6]); L(sep.outputs[0], m2.inputs[7]); L(m2.outputs[2], b.inputs['Base Color'])
    elif name.startswith('plain_'):
        q = name.split('_'); b.inputs['Base Color'].default_value = (*srgb(q[1]), 1); b.inputs['Roughness'].default_value = .8
        for t in q[2:]:
            if t[0] == 'r': b.inputs['Roughness'].default_value = int(t[1:]) / 100
            if t[0] == 'm': b.inputs['Metallic'].default_value = int(t[1:]) / 100
    elif name.startswith('emit_'):
        c = (*srgb(name[5:11]), 1); b.inputs['Base Color'].default_value = c; b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = 5
    elif name == 'glass':
        b.inputs['Base Color'].default_value = (.55, .68, .72, 1); b.inputs['Roughness'].default_value = .08; b.inputs['Alpha'].default_value = .28; m.surface_render_method = 'BLENDED'
    return m

class B:
    """mesh accumulator with a transform stack"""
    def __init__(s, name, seed=1):
        s.name = name; s.parts = {None: []}; s.cur = None; s.M = [Matrix()]; s.r = random.Random(seed); s.cols = []; s.empties = []; s.origins = {}; s.q = 1.0      # q < 1: cheaper round parts and no micro-bevels (dense interiors)
    # transforms
    def push(s, loc=(0, 0, 0), rz=0, rx=0, ry=0, scale=1):
        S = Matrix.Diagonal((*(scale if hasattr(scale, '__len__') else (scale,) * 3), 1))
        s.M.append(s.M[-1] @ Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ S); return s
    def pop(s): s.M.pop()
    def __enter__(s): return s
    def __exit__(s, *a): s.pop()
    def obj(s, name, origin=(0, 0, 0)):
        """direct following geometry into a separate object (None = main)"""
        s.cur = name; s.parts.setdefault(name, []); s.origins.setdefault(name, origin)
    def empty(s, name, loc, rz=0):
        s.empties.append((name, s.M[-1] @ Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, 'Z')))
    # raw
    def add(s, v, faces, m, uv, nrm):
        """v Nx3, faces lists of idx, uv/nrm per loop (flattened order)"""
        M = np.array(s.M[-1]); v = np.asarray(v, float) @ M[:3, :3].T + M[:3, 3]; R = M[:3, :3]
        nr = np.asarray(nrm, float) @ np.linalg.inv(R); nr /= np.linalg.norm(nr, axis=1, keepdims=True) + 1e-12
        if np.linalg.det(R) < 0:
            i = 0; uv = np.array(uv, float); f2 = []
            for f in faces: k = len(f); uv[i:i + k] = uv[i:i + k][::-1]; nr[i:i + k] = nr[i:i + k][::-1]; f2.append(list(f)[::-1]); i += k
            faces = f2
        s.parts[s.cur].append((v, faces, m, np.asarray(uv, float), nr))
    def poly(s, v, faces, m, smooth=None, grain=None, uvs=None, off=None):
        """generic mesh: box-projected UVs; smooth = angle (deg) for smoothed normals"""
        v = np.asarray(v, float); fn = []; 
        for f in faces:
            p = v[list(f)]; n = np.zeros(3)
            for i in range(len(p)): n += np.cross(p[i] - p[0], p[(i + 1) % len(p)] - p[0])
            fn.append(n)
        fnu = [unit(n) for n in fn]; nr = []
        if smooth:
            inc = {}
            for i, f in enumerate(faces):
                for a in f: inc.setdefault(a, []).append(i)
            c = math.cos(math.radians(smooth))
            for i, f in enumerate(faces):
                for a in f: nr.append(unit(sum(fn[j] for j in inc[a] if fnu[j] @ fnu[i] >= c - 1e-6)))
        else:
            for i, f in enumerate(faces): nr += [fnu[i]] * len(f)
        if uvs is None:
            o = off if off is not None else (s.r.random(), s.r.random()); uvs = []
            for i, f in enumerate(faces):
                U, W = s.axes(fnu[i], grain)
                for a in f: uvs.append((v[a] @ U / 2 + o[0], v[a] @ W / 2 + o[1]))
        s.add(v, faces, m, uvs, nr)
    @staticmethod
    def axes(n, grain=None):
        """tangent axes (U, V) on a face with normal n; V follows grain when possible, else world up"""
        g = np.asarray(grain, float) if grain is not None else V(0, 0, 1)
        w = g - n * (g @ n)
        if np.linalg.norm(w) < .3:
            alt = V(0, 1, 0) if abs(n[1]) < .8 else V(1, 0, 0); w = alt - n * (alt @ n)
        w = unit(w); return np.cross(w, n), w
    # ---- primitives
    def box(s, c, d, m, bev=.012, grain=None, rz=0, rx=0, ry=0, faces='xXyYzZ', off=None):
        """chamfered box, centre c, size d; chamfer shares the main-face normals (weighted-normal look). bev 0 = plain"""
        d = np.asarray(d, float); h = d / 2; ax = int(np.argmax(d)) if grain is None else 'xyz'.index(grain); G = np.eye(3)[ax]
        b = min(bev, *(h * .45)); b = 0 if s.q < 1 and bev < .0121 else b; o = off if off is not None else (s.r.random(), s.r.random())
        if rz or rx or ry: s.push(c, rz, rx, ry); c = (0, 0, 0)
        c = np.asarray(c, float); vs, fs, uv, nr = [], [], [], []; idx = {}
        fl = {(0, -1): 'x', (0, 1): 'X', (1, -1): 'y', (1, 1): 'Y', (2, -1): 'z', (2, 1): 'Z'}
        def vert(a, sg, corner):
            k = (a, sg, corner)
            if k not in idx:
                p = np.array(corner) * (h - b); p[a] = sg * h[a]; idx[k] = len(vs); vs.append(p + c)
            return idx[k]
        def emit(ks, pn):
            U, W = s.axes(pn, G); f = [vert(*k) for k in ks]; p = [vs[i] for i in f]
            if np.cross(p[1] - p[0], p[2] - p[0]) @ (pn if b == 0 else sum(np.eye(3)[k[0]] * k[1] for k in ks)) < 0: ks = ks[::-1]; f = f[::-1]
            fs.append(f)
            for k, i in zip(ks, f): uv.append(((vs[i] - c) @ U / 2 + o[0], (vs[i] - c) @ W / 2 + o[1])); nr.append(np.eye(3)[k[0]] * k[1])
        for a in range(3):
            e, g = [i for i in range(3) if i != a]
            for sg in (-1, 1):
                if fl[(a, sg)] not in faces: continue
                cs = []
                for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)): t = [0, 0, 0]; t[a] = sg; t[e] = p; t[g] = q; cs.append((a, sg, tuple(t)))
                emit(cs, np.eye(3)[a] * sg)
        if b > 0:
            for a in range(3):                       # edges parallel to axis a
                e, g = [i for i in range(3) if i != a]
                for p in (-1, 1):
                    for q in (-1, 1):
                        if fl[(e, p)] not in faces or fl[(g, q)] not in faces: continue
                        t = [0, 0, 0]; t[e] = p; t[g] = q; lo, hi = list(t), list(t); lo[a] = -1; hi[a] = 1
                        emit([(e, p, tuple(lo)), (e, p, tuple(hi)), (g, q, tuple(hi)), (g, q, tuple(lo))], np.eye(3)[e] * p)
            for t in ((x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)):
                if all(fl[(a, t[a])] in faces for a in range(3)): emit([(a, t[a], t) for a in range(3)], np.eye(3)[2] * t[2])
        s.add(vs, fs, m, uv, nr)
        if rz or rx or ry: s.pop()
    def beam(s, p0, p1, w, h, m, bev=.012, up=(0, 0, 1), faces='xXyYzZ'):
        """box running p0 -> p1 (local x = side width w, local y = height h)"""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float); z = unit(p1 - p0); u = np.asarray(up, float)
        if abs(z @ unit(u)) > .98: u = V(0, 1, 0)
        x = unit(np.cross(u, z)); y = np.cross(z, x); L = np.linalg.norm(p1 - p0)
        s.M.append(s.M[-1] @ Matrix(np.vstack([np.column_stack([x, y, z, (p0 + p1) / 2]), [0, 0, 0, 1]]).tolist()))
        s.box((0, 0, 0), (w, h, L), m, bev, 'z', faces=faces); s.pop()
    def tube(s, pts, r, m, seg=8, caps=True, closed=False, uvr=None, sx=1.0):
        """swept circle along pts (r scalar or per-point), smooth"""
        seg = max(min(seg, 4), round(seg * s.q)); P = np.asarray(pts, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), (n,))
        T = np.array([unit((P[(i + 1) % n] if (closed or i < n - 1) else P[i]) - (P[i - 1] if (closed or i > 0) else P[i])) for i in range(n)])
        x = unit(np.cross(T[0], V(0, 0, 1) if abs(T[0][2]) < .9 else V(1, 0, 0))); vs, ns = [], []
        ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); X = []
        for i in range(n): x = unit(x - T[i] * (x @ T[i])); X.append(x)
        for i in range(n):
            y = np.cross(T[i], X[i])
            for k in range(seg): a = TAU * k / seg; q = X[i] * math.cos(a) * sx + y * math.sin(a); vs.append(P[i] + q * r[i]); ns.append(X[i] * math.cos(a) + y * math.sin(a) * sx)
        fs, uv, nr = [], [], []; o = (s.r.random(), s.r.random()); ur = max(float(r.max()), .001) * TAU / 2
        for i in range(n if closed else n - 1):
            i2 = (i + 1) % n; l0 = ln[i]; l1 = ln[i + 1] if i + 1 < n else ln[i] + np.linalg.norm(P[0] - P[i])
            for k in range(seg):
                k2 = (k + 1) % seg; f = [i * seg + k, i * seg + k2, i2 * seg + k2, i2 * seg + k]; fs.append(f); nr += [ns[j] for j in f]
                uv += [(o[0] + ur * a / seg, o[1] + b / 2) for a, b in ((k, l0), (k + 1, l0), (k + 1, l1), (k, l1))]
        if caps and not closed:
            for i, sg in ((0, -1), (n - 1, 1)):
                f = [i * seg + k for k in range(seg)]; f = f if sg > 0 else f[::-1]
                if r[i] < 1e-4: continue
                fs.append(f); nr += [T[i] * sg] * seg; y = np.cross(T[i], X[i]); uv += [(o[0] + (vs[j] - P[i]) @ X[i] / 2, o[1] + (vs[j] - P[i]) @ y / 2) for j in f]
        s.add(vs, fs, m, uv, nr)
    def sweep(s, pts, w, h, m, up=(0, 0, 1), bev=.012, closed=False, taper=None):
        """rectangular timber swept along a path; w = across (perpendicular to up), h = along up"""
        P = np.asarray(pts, float); n = len(P); vs = []; b = min(bev, w * .4, h * .4); a, c = w / 2, h / 2; u0 = np.asarray(up, float)
        S = [(-a + b, -c), (a - b, -c), (a, -c + b), (a, c - b), (a - b, c), (-a + b, c), (-a, c - b), (-a, -c + b)]; k = 8
        if s.q < 1 and max(w, h) < .06: S, k = [(-a, -c), (a, -c), (a, c), (-a, c)], 4
        ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); per = [0]
        for i in range(k): per.append(per[-1] + math.dist(S[i], S[(i + 1) % k]))
        for i in range(n):
            t = unit((P[(i + 1) % n] if (closed or i < n - 1) else P[i]) - (P[i - 1] if (closed or i > 0) else P[i])); x = unit(np.cross(t, u0)); y = np.cross(x, t); q = 1 if taper is None else taper[i]
            vs += [P[i] + x * e * q + y * g * q for e, g in S]
        f, uv = [], []; o = (s.r.random(), s.r.random())
        for i in range(n if closed else n - 1):
            j = (i + 1) % n; l1 = ln[i + 1] if i + 1 < n else ln[i] + np.linalg.norm(P[0] - P[i])
            for e in range(k): g = (e + 1) % k; f.append([i * k + e, j * k + e, j * k + g, i * k + g][::-1]); uv += [(o[0] + A / 2, o[1] + C / 2) for A, C in ((per[e], ln[i]), (per[e], l1), (per[e + 1], l1), (per[e + 1], ln[i]))][::-1]
        if not closed:
            for i, r in ((0, 1), (n - 1, -1)): q = [i * k + e for e in range(k)][::r]; f.append(q[::-1]); uv += [(o[0] + S[a_ % k][0] / 2, o[1] + S[a_ % k][1] / 2) for a_ in q[::-1]]
        s.poly(vs, f, m, smooth=50, uvs=uv)
    def cyl(s, p0, p1, r, m, seg=12, bev=0, caps=True):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        if bev:
            t = unit(p1 - p0) * bev; q = r - bev * .8; s.tube([p0, p0 + t, p1 - t, p1], [q, r, r, q], m, seg)
        else: s.tube([p0, p1], r, m, seg, caps)
    def lathe(s, prof, m, c=(0, 0, 0), seg=16, axis='z', smooth=35, a0=0, a1=TAU):
        """profile [(r, z)...] bottom->top on the outside; hard edges beyond `smooth` deg"""
        seg = max(4, round(seg * s.q)) if seg > 4 else seg; P = np.asarray(prof, float); n = len(P); full = abs(a1 - a0 - TAU) < 1e-6; vs, fs, uv, nr = [], [], [], []
        A = lambda r_, z, a: V(r_ * math.cos(a), r_ * math.sin(a), z); d = np.diff(P, axis=0); segn = [unit((q[1], -q[0])) for q in d]; o = (s.r.random(), s.r.random())
        ln = np.concatenate([[0], np.cumsum(np.linalg.norm(d, axis=1))]); rm = P[:, 0].max(); cs = math.cos(math.radians(smooth))
        for i in range(n - 1):
            n0 = n1 = segn[i]
            if i > 0 and segn[i - 1] @ segn[i] > cs: n0 = unit(segn[i - 1] + segn[i])
            if i < n - 2 and segn[i + 1] @ segn[i] > cs: n1 = unit(segn[i + 1] + segn[i])
            for k in range(seg):
                b0, b1 = a0 + (a1 - a0) * k / seg, a0 + (a1 - a0) * (k + 1) / seg; q = []
                for (rr, z), a, nn, l in ((P[i], b0, n0, ln[i]), (P[i], b1, n0, ln[i]), (P[i + 1], b1, n1, ln[i + 1]), (P[i + 1], b0, n1, ln[i + 1])):
                    if rr < 1e-5 and len(q) and any(np.allclose(A(rr, z, a), w[0]) for w in q): continue
                    q.append((A(rr, z, a), A(nn[0], nn[1], a if rr > 1e-5 else (b0 + b1) / 2), (o[0] + a * rm / 2, o[1] + l / 2)))
                fs.append(list(range(len(vs), len(vs) + len(q))))
                for p, nn, t in q: vs.append(p); nr.append(nn); uv.append(t)
        rot = {'z': Matrix(), 'x': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'y': Matrix.Rotation(-math.pi / 2, 4, 'X')}[axis]
        s.M.append(s.M[-1] @ Matrix.Translation(c) @ rot); s.add(vs, fs, m, uv, nr); s.pop()
    def ball(s, c, r, m, seg=10, rings=6, sz=1.0):
        rings = max(3, round(rings * s.q))
        s.lathe([(r * math.sin(math.pi * i / rings), -r * sz * math.cos(math.pi * i / rings)) for i in range(rings + 1)], m, c, seg, smooth=70)
    def quad(s, p, m, grain=None, off=None): s.poly(p, [list(range(len(p)))], m, grain=grain, off=off)
    def prism(s, poly2, t, m, plane='xz', at=0, bev=0, grain=None, off=None):
        """extrude 2D CCW polygon: plane 'xz' extrudes along y centred at `at`; convex or star-shaped about centroid"""
        P = [np.asarray(p, float) for p in poly2]; n = len(P)
        if sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)) < 0: P = P[::-1]
        C = sum(P) / n; I = [C + (p - C) * (1 - bev / max(np.linalg.norm(p - C), 1e-6)) for p in P]
        mp = {'xz': lambda p, h: (p[0], -h, p[1]), 'xy': lambda p, h: (p[0], p[1], h), 'yz': lambda p, h: (h, p[0], p[1])}[plane]; sg = -at if plane == 'xz' else at
        rings = ([(I, -t / 2)] if bev else []) + [(P, -t / 2 + bev), (P, t / 2 - bev)] + ([(I, t / 2)] if bev else [])
        v = [mp(p, h + sg) for R, h in rings for p in R]; k = len(rings); f = []
        for j in range(k - 1):
            for i in range(n): i2 = (i + 1) % n; f.append([j * n + i, j * n + i2, (j + 1) * n + i2, (j + 1) * n + i])
        cv = all(np.cross(P[(i + 1) % n] - P[i], P[(i + 2) % n] - P[(i + 1) % n]) > -1e-9 for i in range(n))
        if cv: f += [list(range(n))[::-1], [(k - 1) * n + i for i in range(n)]]
        else:
            v += [mp(C, -t / 2 + sg), mp(C, t / 2 + sg)]; a, b = k * n, k * n + 1
            for i in range(n): i2 = (i + 1) % n; f += [[a, i2, i], [b, (k - 1) * n + i, (k - 1) * n + i2]]
        s.poly(v, f, m, grain=grain, off=off)
    def star(s, c, r, m, normal='y-', t=.02, rot=0):
        """signature eight-point star, faceted relief facing `normal`"""
        with s.push(c, rx=math.pi / 2 if normal[0] == 'y' else 0, rz={'y-': 0, 'y+': math.pi, 'x+': math.pi / 2, 'x-': -math.pi / 2, 'z+': 0}[normal]):
            if normal[0] == 'x': s.M[-1] = s.M[-1] @ Matrix.Rotation(math.pi / 2, 4, 'X')
            P = [];
            for k in range(16): a = rot + TAU * k / 16 + math.pi / 2; q = r * (1 if k % 4 == 0 else .68 if k % 4 == 2 else .30); P.append((q * math.cos(a), q * math.sin(a), 0))
            v = P + [(0, 0, t)] + [(p[0], p[1], -.01) for p in P]; f = [[k, (k + 1) % 16, 16] for k in range(16)] + ([] if s.q < 1 and r < .2 else [[17 + k, 17 + (k + 1) % 16, (k + 1) % 16, k] for k in range(16)])
            s.poly(v, f, m)
    def grid(s, fn, nu, nv, m, uvm=None, two=False, smooth=60, flip=False):
        """surface fn(u, v) in 0..1; uvm = (metres u, metres v)"""
        nu, nv = (max(min(k, 5), round(k * s.q)) for k in (nu, nv)); v = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]; f = [[j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i] for j in range(nv) for i in range(nu)]
        if flip: f = [q[::-1] for q in f]
        uv = None
        if uvm: o = (s.r.random(), s.r.random()); uv = [(o[0] + (a % (nu + 1)) / nu * uvm[0] / 2, o[1] + (a // (nu + 1)) / nv * uvm[1] / 2) for q in f for a in q]
        s.poly(v, f, m, smooth, uvs=uv)
        if two: s.poly(v, [q[::-1] for q in f], m, smooth, uvs=None if uv is None else [uv[i * 4 + 3 - j] for i in range(len(f)) for j in range(4)])
    def rock(s, c, d, m, sub=2, rough=.12, seed=None, rz=0):
        """lumpy displaced icosphere, size d"""
        import bmesh; from mathutils import noise
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=.5); o = Vector((s.r.uniform(-99, 99),) * 3) if seed is None else Vector((seed,) * 3)
        for v in bm.verts:
            p = v.co.normalized(); q = Vector([math.copysign(abs(a) ** .62, a) for a in p]); q = q * (.5 / max(abs(x) for x in q)) * .5 + v.co * .5
            v.co = q * (1 + rough * (noise.noise(p * 1.3 + o) * 1.4 + noise.noise(p * 3.1 + o) * .6))
        bm.verts.index_update()
        with s.push(c, rz=rz, scale=d): s.poly([tuple(v.co) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], m, smooth=50, uvs=None)
        bm.free()
        # box-projected UVs were taken before scaling: rescale to metres
        v, f, mm, uv, nr = s.parts[s.cur][-1]; i = 0
        for q in f:
            n = unit(np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])); U, W = s.axes(n)
            for a in q: uv[i] = (v[a] @ U / 2, v[a] @ W / 2); i += 1
    # ---- architecture
    def wall(s, p0, p1, z0, top, t, holes, mo, mi=None, ends=False, grain=None):
        """wall p0->p1 (xy), outside is on the right-hand side of travel; top = height or [(u, z)...] profile.
        holes [(u0, u1, z0, z1)] get reveals. Grid-split so no T-junctions."""
        p0, p1 = V(*p0, 0), V(*p1, 0); L = np.linalg.norm(p1 - p0); d = (p1 - p0) / L; n = V(d[1], -d[0], 0); mi = mi or mo
        prof = [(0, top), (L, top)] if np.isscalar(top) else top; us = np.interp; pu, pz = [a for a, _ in prof], [b for _, b in prof]
        zmax = max(pz); U = sorted({0, L, *pu, *(h[0] for h in holes), *(h[1] for h in holes)}); Z = sorted({z0, zmax, *(h[2] for h in holes), *(h[3] for h in holes)} | ({min(pz)} if min(pz) > z0 else set()))
        off = (s.r.random(), 0)
        for o, m, sg in ((t / 2, mo, 1), (-t / 2, mi, -1)):
            vs, fs, ix = [], [], {}
            for i in range(len(U) - 1):
                for j in range(len(Z) - 1):
                    um, zm = (U[i] + U[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2
                    if any(h[0] < um < h[1] and h[2] < zm < h[3] for h in holes): continue
                    q = [(U[i], Z[j]), (U[i + 1], Z[j]), (U[i + 1], Z[j + 1]), (U[i], Z[j + 1])]; a, b = us(U[i] + 1e-7, pu, pz), us(U[i + 1] - 1e-7, pu, pz); D = lambda p: a + (b - a) * (p[0] - U[i]) / (U[i + 1] - U[i]) - p[1]
                    out = []
                    for k in range(4):
                        A, C = q[k], q[(k + 1) % 4]; da, dc = D(A), D(C)
                        if da >= -1e-6: out.append(A)
                        if (da > 1e-6 and dc < -1e-6) or (da < -1e-6 and dc > 1e-6): w = da / (da - dc); out.append((A[0] + w * (C[0] - A[0]), A[1] + w * (C[1] - A[1])))
                    if len(out) < 3: continue
                    f = []
                    for p in out: k = (round(p[0], 5), round(p[1], 5)); f.append(ix.setdefault(k, len(ix))); (len(vs) < len(ix)) and vs.append(p0 + d * p[0] + n * o + V(0, 0, p[1]))
                    fs.append(f if sg > 0 else f[::-1])
            s.poly(vs, fs, m, grain=grain, off=off)
        w3 = lambda u, z, o: p0 + d * u + n * o + V(0, 0, z); a, b = t / 2, -t / 2
        for u0, u1, h0, h1 in holes:
            for q in ([w3(u0, h0, a), w3(u0, h0, b), w3(u0, h1, b), w3(u0, h1, a)], [w3(u1, h0, b), w3(u1, h0, a), w3(u1, h1, a), w3(u1, h1, b)], [w3(u0, h1, a), w3(u0, h1, b), w3(u1, h1, b), w3(u1, h1, a)], [w3(u0, h0, b), w3(u0, h0, a), w3(u1, h0, a), w3(u1, h0, b)]): s.quad([p for p in q][::-1], mo)
        if ends: s.quad([w3(0, z0, b), w3(0, z0, a), w3(0, us(0, pu, pz), a), w3(0, us(0, pu, pz), b)], mo); s.quad([w3(L, z0, a), w3(L, z0, b), w3(L, us(L, pu, pz), b), w3(L, us(L, pu, pz), a)], mo)
    def frame(s, p, rz):
        """push a frame on a wall face: local x along wall, local -y outward"""
        return s.push(p, rz)
    def window(s, w, h, mf=WHITE, nx=2, ny=3, back=True, sill=True, lintel=None, shutters=None, curtain=None, arch=False, depth=.10, fw=.07):
        """window centred on origin (bottom at z=0), face at y=0, looking -y, glass recessed by depth. For solid buildings back=True adds dark room"""
        F = lambda x, z, a, b, y=0, d=.07: s.box((x, y, z), (a, d, b), mf, .008)
        F(-w / 2 + fw / 2, h / 2, fw, h); F(w / 2 - fw / 2, h / 2, fw, h); F(0, fw / 2, w - 2 * fw, fw); F(0, h - fw / 2, w - 2 * fw, fw)
        iw, ih = w - 2 * fw, h - 2 * fw
        for i in range(1, nx): s.box((-iw / 2 + iw * i / nx, .012, h / 2), (.028, .035, ih), mf, .006, faces='xXyY')
        for j in range(1, ny): s.box((0, .014, fw + ih * j / ny), (iw, .032, .028), mf, .006, faces='zZyY')
        s.quad([(-iw / 2, .022, fw), (iw / 2, .022, fw), (iw / 2, .022, h - fw), (-iw / 2, .022, h - fw)], GLASS)
        if back:
            s.quad([(-iw / 2, .10, fw), (iw / 2, .10, fw), (iw / 2, .10, h - fw), (-iw / 2, .10, h - fw)], DARK)
            if curtain:
                for sg in (-1, 1): s.grid(lambda u, v: (sg * (iw / 2 - (u if sg < 0 else 1 - u) * iw * (.24 + .10 * v ** 2)) * 1.0, .07 + .012 * math.sin(u * 19), fw + ih * v), 6, 3, curtain, flip=False)
        else: s.quad([(iw / 2, .026, fw), (-iw / 2, .026, fw), (-iw / 2, .026, h - fw), (iw / 2, .026, h - fw)], GLASS)
        if sill: s.box((0, -.05, -.035), (w + .16, .22, .07), sill if isinstance(sill, str) else BEAM_L, .012)
        if lintel: s.box((0, -.02, h + .09), (w + .30, .16, .18), lintel, .015)
        if shutters:
            sw = w * .5
            for sg in (-1, 1): s.shutter((sg * (w / 2 + sw / 2 + .02), -.05, h / 2), sw, h, shutters)
    def shutter(s, c, w, h, m):
        x, y, z = c; k = 3
        for i in range(k): s.box((x - w / 2 + w * (i + .5) / k, y, z), (w / k - .006, .03, h), m, .006)
        for q in (-.32, .32): s.box((x, y - .026, z + q * h), (w * .92, .024, .09), m, .006); 
        s.star((x, y - .018, z), min(w, .4) * .22, BRASS, t=.012)
    def door(s, w, h, m=SAGE, mf=BEAM_L, glass=False, step=True, y=0):
        """closed plank door, face at y looking -y"""
        for sg in (-1, 1): s.box((sg * (w / 2 + .07), y, h / 2), (.14, .16, h), mf, .012)
        s.box((0, y - .01, h + .08), (w + .34, .20, .17), mf, .015); k = max(4, round(w / .19))
        for i in range(k): s.box((-w / 2 + w * (i + .5) / k, y + .04, h / 2), (w / k - .005, .05, h - .02), m, .007, 'z')
        for z in (.18, .5, .82): s.box((0, y + .004, z * h), (w - .10, .03, .15), m, .008); 
        for z in (.18, .82): s.box((-w * .14, y - .017, z * h), (w * .68, .012, .055), IRON, .004); s.cyl((-w / 2 + .03, y - .012, z * h - .06), (-w / 2 + .03, y - .012, z * h + .06), .018, IRON, 8)
        s.ball((w / 2 - .12, y - .045, h * .46), .034, BRASS, 10, 6)
        s.cyl((w / 2 - .12, y + .02, h * .46), (w / 2 - .12, y - .03, h * .46), .014, BRASS, 8)
        if glass:
            with s.push((0, y - .02, h * .56)): s.window(w * .62, h * .34, m, 2, 2, sill=False, fw=.05)
        else: s.star((0, y - .018, h * .66), .10, BRASS, t=.016)
        if step: s.box((0, y - .28, .0), (w + .5, .62, .30), 'sv_flagstone', .025)
    def lantern(s, c, sc=1.0, bracket=None, name=None, hang=0):
        """charcoal lantern with brass cap, c = centre of glass. bracket = angle of the wall direction it mounts to (rad), hang = chain length"""
        with s.push(c, scale=sc):
            q = .085
            s.box((0, 0, -.15), (.23, .23, .03), IRON, .008); s.box((0, 0, -.175), (.12, .12, .03), BRASS, .008)
            for x in (-1, 1):
                for y in (-1, 1): s.box((x * .095, y * .095, 0), (.018, .018, .28), IRON, .003, faces='xXyY')
            for a in range(4):
                with s.push(rz=a * math.pi / 2): s.quad([(-q, -.088, -.135), (q, -.088, -.135), (q, -.088, .135), (-q, -.088, .135)], GLASS); s.box((0, -.095, .02), (.19, .010, .012), IRON, 0, faces='yzZ')
            s.lathe([(.030, -.135), (.034, -.125), (.034, -.03), (.026, -.015)], 'plain_efe3c6_r70_m0', (0, 0, 0), 8); s.lathe([(0, -.03), (.024, -.005), (.030, .025), (.016, .065), (0, .105)], GLOW, (0, 0, 0), 8, smooth=80)
            s.box((0, 0, .15), (.24, .24, .022), IRON, .006)
            pr = [(.155, .158), (.13, .185), (.07, .235), (.055, .245), (.055, .27)]
            with s.push(rz=math.pi / 4): s.lathe(pr, IRON, (0, 0, 0), 4, smooth=1); s.quad([(-.155, 0, .158), (0, .155, .158), (.155, 0, .158), (0, -.155, .158)], IRON)
            s.lathe([(.06, .262), (.068, .272), (.05, .295), (.022, .31), (.026, .325), (0, .345)], BRASS, (0, 0, 0), 10)
            s.tube([(.032 * math.cos(a), 0, .365 + .032 * math.sin(a)) for a in np.arange(8) * TAU / 8], .006, IRON, 5, closed=True)
            if hang: s.cyl((0, 0, .39), (0, 0, .39 + hang / sc), .008, IRON, 5)
            if bracket is not None:
                with s.push(rz=bracket):       # wall lies toward local +x at distance .24
                    s.box((.232, 0, .28), (.02, .09, .34), IRON, .006); s.tube([(.225, 0, .16), (.20, 0, .30), (.12, 0, .40), (.02, 0, .425), (-.0, 0, .40)], .011, IRON, 6); s.tube([(.225, 0, .40), (.10, 0, .43), (.0, 0, .425)], .010, IRON, 6)
                    for z in (.16, .40): s.ball((.218, 0, z), .013, BRASS, 6, 4)
        if name: s.empty(name, c)
    def gable_roof(s, hw, ez, rz, y0, y1, over=.45, m=SLATE, t=.14, under=PLANK_D, holes=(), trim=BEAM_L, ridge=True, tails=.6, slates=True, both=(1, 1)):
        """gable roof, ridge along Y. hw = half width at wall where roof underside height is ez; rz = ridge underside height.
        holes [(side, y0, y1, d0, d1)]: d = distance down-slope from the ridge"""
        sl = (rz - ez) / hw; an = math.atan(sl); ln = math.hypot(hw + over, (hw + over) * sl); ny = V(math.sin(an), 0, math.cos(an))
        for sg in (-1, 1):
            hs = [h[1:] for h in holes if h[0] == sg]; Y = sorted({y0, y1, *(h[0] for h in hs), *(h[1] for h in hs)}); D = sorted({0, ln, *(h[2] for h in hs), *(h[3] for h in hs)})
            P = lambda y, d, o: (sg * (d * math.cos(an) + ny[0] * o), y, rz - d * math.sin(an) + ny[2] * o)
            for o, mm in ((t, m), (0, under)):
                v = [P(y, d, o) for d in D for y in Y]; f = []; k = len(Y); uv = []
                for j in range(len(D) - 1):
                    for i in range(k - 1):
                        ym, dm = (Y[i] + Y[i + 1]) / 2, (D[j] + D[j + 1]) / 2
                        if any(h[0] < ym < h[1] and h[2] < dm < h[3] for h in hs): continue
                        q = [j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i]; q = q[::-1] if (sg > 0) == (o > 0) else q; f.append(q)
                        for a in q: uv.append((Y[a % k] / 2 * sg, (-D[a // k] + ln) / 2) if o else (Y[a % k] / 2, D[a // k] / 2))
                s.poly(v, f, mm, uvs=uv)
            for h in hs:
                a, b, c, e = h; cor = [(a, c), (b, c), (b, e), (a, e)]
                for i in range(4):
                    A, C = cor[i], cor[(i + 1) % 4]; q = [P(*A, 0), P(*C, 0), P(*C, t), P(*A, t)]; s.quad(q if sg > 0 else q[::-1], trim)
            # ridge gap, eave edge + fascia
            q = [P(y0, ln, 0), P(y1, ln, 0), P(y1, ln, t), P(y0, ln, t)]; s.quad(q if sg > 0 else q[::-1], trim)
            s.beam(P(y0, ln + .012, t * .35), P(y1, ln + .012, t * .35), .03, t * 1.15, trim, .008, up=ny * V(sg, 1, 1))
            for y, on, dr in ((y0, both[0], -1), (y1, both[1], 1)):
                q = [P(y, 0, 0), P(y, ln, 0), P(y, ln, t), P(y, 0, t)]; s.quad(q if sg * dr < 0 else q[::-1], trim)
                if on: H = t * 1.5 + .06; s.beam(P(y + dr * .02, -.02, t + .01 - H / 2), P(y + dr * .02, ln + .05, t + .01 - H / 2), .045, H, trim, .01, up=ny * V(sg, 1, 1)); s.beam(P(y + dr * .015, 0, t + .022), P(y + dr * .015, ln + .06, t + .022), .13, .022, SLATE, .006, up=ny * V(sg, 1, 1))
            if slates:      # individual slates along the eave give a real broken silhouette
                y = y0 + .02
                while y < y1 - .05:
                    w = min(s.r.uniform(.18, .32), y1 - y); a = s.r.uniform(-.012, .03); L_ = .30; c = np.mean([P(y + w / 2, ln - L_ / 2 + .055 + a, t + .016)], 0)
                    s.M.append(s.M[-1] @ Matrix(((sg * math.cos(an), 0, ny[0] * sg, c[0]), (0, sg * 1.0, 0, c[1]), (-math.sin(an), 0, ny[2], c[2]), (0, 0, 0, 1)))) ; s.box((0, 0, 0), (L_, w - .008, .016), SLATE, 0, faces='XyYZ', grain='x'); s.pop(); y += w
            if tails:
                n = max(2, round((y1 - y0) / tails))
                for i in range(n):
                    y = y0 + .1 + (y1 - y0 - .2) * (i + .5) / n; s.beam(P(y, ln - over / math.cos(an) - .08, -.05), P(y, ln - .06, -.05), .07, .10, BEAM_D, 0, up=ny * V(sg, 1, 1))
        if ridge:
            n = max(1, round((y1 - y0 + .1) / .42)); w = .2
            for i in range(n):
                a = y0 - .05 + (y1 - y0 + .1) * i / n; b = y0 - .05 + (y1 - y0 + .1) * (i + 1) / n - .008; z = rz + t / math.cos(an) + .012; e = s.r.uniform(-.004, .004)
                v = [(sg * w * math.cos(an), y, z + .015 + e - w * math.sin(an) - (.02 if lo else 0)) if sg else (0, y, z + .03 + e - (.02 if lo else 0)) for y in (a, b) for sg, lo in ((-1, 1), (-1, 0), (0, 0), (1, 0), (1, 1))]
                s.poly(v, [[k, k + 1, k + 6, k + 5][::1] for k in range(4)] + [[4, 3, 2, 1, 0], [5, 6, 7, 8, 9]], 'sv_roof_slate__c4c8d0')
    def quoins(s, x, y, z0, z1, m=STONE, w=.5, out=.03, sx=1, sy=1):
        """alternating corner stones; corner at x,y, building interior towards -sx,-sy"""
        z = z0; i = 0
        while z < z1 - .1:
            h = min(s.r.uniform(.24, .34), z1 - z); a, b = (w, w * .6) if i % 2 else (w * .6, w); a *= s.r.uniform(.9, 1.08); b *= s.r.uniform(.9, 1.08)
            s.box((x + sx * (out - a / 2), y + sy * (out - b / 2), z + h / 2), (a, b, h - .012), m, .018, 'z', faces='zZ' + ('X' if sx > 0 else 'x') + ('Y' if sy > 0 else 'y')); z += h; i += 1
    # ---- collision
    def cbox(s, c, d, rz=0, rx=0, ry=0):
        M = s.M[-1] @ Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X'); h = np.asarray(d) / 2
        v = [M @ Vector((x * h[0], y * h[1], z * h[2])) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        s.cols.append(([tuple(p) for p in v], [q[::-1] for q in f] if M.determinant() < 0 else f))
    def cbeam(s, p0, p1, w, h):
        p0, p1 = V(*p0), V(*p1); d = p1 - p0; L = np.linalg.norm(d); s.cbox((p0 + p1) / 2, (L, w, h), rz=math.atan2(d[1], d[0]), ry=-math.asin(d[2] / L))
    def ccyl(s, c, r, h, seg=10, r1=None):
        """c = base centre"""
        r1 = r if r1 is None else r1; M = s.M[-1]; v = [tuple(M @ Vector((c[0] + q * math.cos(TAU * k / seg), c[1] + q * math.sin(TAU * k / seg), c[2] + z))) for q, z in ((r, 0), (r1, h)) for k in range(seg)]
        s.cols.append((v, [list(range(seg))[::-1], [seg + k for k in range(seg)]] + [[k, (k + 1) % seg, seg + (k + 1) % seg, seg + k] for k in range(seg)]))
    def cmesh(s, v, f): s.cols.append(([tuple(s.M[-1] @ Vector(p)) for p in v], f))
    # ---- output
    def tris(s): return sum(len(f) - 2 for p in s.parts.values() for q in p for f in q[1])
    def build(s, group, export=True):
        col = bpy.data.collections.new(s.name); bpy.context.scene.collection.children.link(col); obs = []
        for key, parts in s.parts.items():
            if not parts: continue
            org = np.array(s.origins.get(key, (0, 0, 0)), float); vs = np.concatenate([p[0] for p in parts]) - org; fs, mi, mats, uv, nr = [], [], [], [], []; o = 0
            for v, f, m, u, n in parts:
                if m not in mats: mats.append(m)
                fs += [[i + o for i in q] for q in f]; mi += [mats.index(m)] * len(f); uv.append(u); nr.append(n); o += len(v)
            nm = key or s.name; me = bpy.data.meshes.new(nm); me.from_pydata(vs.tolist(), [], fs); assert len(me.polygons) == len(fs), nm
            for m in mats: me.materials.append(mat(m))
            me.polygons.foreach_set('material_index', mi); me.polygons.foreach_set('use_smooth', [True] * len(fs)); ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', np.concatenate(uv).ravel()); me.update()
            me.normals_split_custom_set(np.concatenate(nr).tolist()); ob = bpy.data.objects.new(nm, me); ob.location = org; col.objects.link(ob); obs.append(ob)
        if s.cols:
            v, f, o = [], [], 0
            for a, b in s.cols: v += a; f += [[i + o for i in q] for q in b]; o += len(a)
            me = bpy.data.meshes.new(s.name + '-colonly'); me.from_pydata(v, [], f); me.update(); ob = bpy.data.objects.new(s.name + '-colonly', me); ob.display_type = 'WIRE'; ob.hide_render = True; col.objects.link(ob); obs.append(ob)
        for n, M in s.empties: e = bpy.data.objects.new(n, None); e.empty_display_size = .3; e.matrix_world = M; col.objects.link(e); obs.append(e)
        if export:
            p = os.path.join(MODELS, group, s.name + '.glb'); os.makedirs(os.path.dirname(p), exist_ok=True); bpy.context.view_layer.update()
            for x in bpy.context.selected_objects: x.select_set(False)
            for x in obs: x.select_set(True)
            bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_image_format='NONE', export_apply=True, export_lights=False, export_cameras=False, export_animations=False)
        a = np.concatenate([p[0] for q in s.parts.values() for p in q]); sz = a.max(0) - a.min(0)
        print(f'ASSET {group}/{s.name} tris={s.tris()} size={sz[0]:.2f}x{sz[1]:.2f}x{sz[2]:.2f} zmin={a.min(0)[2]:.2f} mats={len({q[2] for p in s.parts.values() for q in p})} empties={len(s.empties)}', flush=True)
        # exported object names must survive the next asset: free the plain names, park the source away from the origin
        k = len(bpy.data.collections); off = Vector(((k % 8) * 34 - 120, (k // 8) * 40, 0)) if group == 'buildings' else Vector(((k % 10) * 5, (k // 10) * 5, 0))
        for x in obs: x.location += off; x.name = s.name + '.' + x.name if x.name != s.name else x.name
        return obs

def run(table, group, blend):
    """table {name: fn(B)}; args after -- select a subset (no .blend saved then)"""
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n, fn in table.items():
        if want and n not in want: continue
        b = B(n, sum(map(ord, n))); fn(b); b.build(group)
    if not want:
        p = os.path.join(HERE, blend); bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
        if os.path.exists(p + '1'): os.remove(p + '1')
