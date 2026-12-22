"""Rocks, boulders, cliffs and a sea stack.  blender -b -P veg_rocks.py -- [names...]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from veg_common import *
import bmesh
from mathutils import noise as mn


def fbm(P, s, oct=4, seed=0.):
    return np.array([mn.fractal(Vector(p * s) + Vector((seed, seed * 1.7, -seed)), 1.0, 2.1, oct) for p in P])


def chisel(V, planes, soft):
    """Rounded intersection of half spaces, evaluated radially: gives bevelled facets."""
    D = unit(V); n, d = planes
    c = np.maximum(D @ n.T, 1e-3) / d                           # 1/distance along the ray to each plane
    return D / (np.log(np.exp(np.minimum(c, 40) * soft).sum(1)) / soft)[:, None]


def ico(sub):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    V = np.array([v.co[:] for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    return V, F


def mesh_obj(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(), [], F); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    return o


def modify(o, kind, **k):
    m = o.modifiers.new("m", kind)
    for a, v in k.items(): setattr(m, a, v)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); old = o.data
    o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old)


def verts(o):
    a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)


def normals(o):
    a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("normal", a); return a.reshape(-1, 3)


def setv(o, V):
    o.data.vertices.foreach_set("co", V.ravel()); o.data.update()


def finish(o, name, mat, target, col_tris, ao_dist, strata=False):
    """Decimate, box-project UVs (1 unit = 2 m), bake AO + smooth normals, add collision, export."""
    n = tris(o)
    if n > target: modify(o, "DECIMATE", ratio=target / n)
    me = o.data; me.name = name
    V = verts(o)
    N = np.zeros_like(V)                                        # area weighted normals: the big planes win, so bevels stay crisp
    for p in me.polygons:
        for v in p.vertices: N[v] += np.array(p.normal) * p.area ** 1.3
    N = unit(N)
    ao = mesh_ao(o, ao_dist)
    set_colour(me, np.column_stack([np.zeros(len(V)), np.zeros(len(V)), ao]))
    # one projection axis per smooth patch: majority vote over neighbours keeps the seams short
    fn = np.array([p.normal[:] for p in me.polygons]); w = np.abs(fn) * [1, 1, 1.15 if not strata else .8]
    nb = [[] for _ in me.vertices]
    for p in me.polygons:
        for v in p.vertices: nb[v].append(p.index)
    adj = [sorted({q for v in p.vertices for q in nb[v]}) for p in me.polygons]
    own = w.argmax(1)
    for _ in range(3): w = np.array([w[a].mean(0) for a in adj])
    ax = w.argmax(1)
    ax = np.where(np.abs(fn[np.arange(len(fn)), ax]) < .5, own, ax)  # never smear a face that is steep to its axis
    uv = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        a = ax[p.index]; s = np.sign(fn[p.index][a]) or 1
        for li in p.loop_indices:
            x, y, z = V[me.loops[li].vertex_index]
            uv.data[li].uv = ((y * s + .37, z) if a == 0 else (-x * s + .71, z) if a == 1 else (x, y * s))
            uv.data[li].uv *= .5 if V[:, 2].max() < 2.6 else .27    # big masses: 1 unit = 3.7 m hides the repeat
    me.materials.clear(); me.materials.append(material(mat))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.normals_split_custom_set_from_vertices(N.tolist())
    c = bpy.data.objects.new(name + "-colonly", me.copy()); bpy.context.collection.objects.link(c)
    c.data.materials.clear(); c.data.color_attributes.remove(c.data.color_attributes[0]); c.data.uv_layers.remove(c.data.uv_layers[0])
    modify(c, "DECIMATE", ratio=min(1, col_tris / tris(o)))
    export([o, c], "rocks", name)


def hull(r, base, size, cuts=7, soft=34, box=True):
    """Convex block: a slightly skewed box with random corners and edges knocked off by planes."""
    N, d = [], []
    if box:
        for ax in range(3):
            for sg in (-1, 1):
                n = np.zeros(3); n[ax] = sg; N.append(unit(n + r.normal(0, .1, 3))); d.append(r.uniform(.86, 1))
    for _ in range(cuts):
        n = unit(r.normal(0, 1, 3)); n = unit(np.sign(n) * np.abs(n) ** .6)
        N.append(n); d.append(np.abs(n).sum() * r.uniform(.62, .86))
    return chisel(base, (np.array(N), np.array(d)), soft) * np.asarray(size) / 2


def fuse(name, parts, F, vox):
    n = len(parts[0])
    o = mesh_obj(name, np.concatenate(parts), [[i + n * k for i in f] for k in range(len(parts)) for f in F])
    modify(o, "REMESH", mode="VOXEL", voxel_size=vox)
    return o


def rot(V, yaw, tx=0., ty=0.):
    ca, sa, = np.cos(yaw), np.sin(yaw)
    V = np.column_stack([V[:, 0], V[:, 1] * np.cos(tx) - V[:, 2] * np.sin(tx), V[:, 1] * np.sin(tx) + V[:, 2] * np.cos(tx)])
    V = np.column_stack([V[:, 0] * np.cos(ty) + V[:, 2] * np.sin(ty), V[:, 1], -V[:, 0] * np.sin(ty) + V[:, 2] * np.cos(ty)])
    return np.column_stack([V[:, 0] * ca - V[:, 1] * sa, V[:, 0] * sa + V[:, 1] * ca, V[:, 2]])


def rock(name, seed, size, target=700, parts=3, cuts=9, rough=1., sink=.2):
    """Chiselled boulder: one main hull with a few smaller ones fused on, weathered. size = visible x,y,z extents."""
    r = np.random.default_rng(seed); base, F = ico(5)
    size = np.array(size, float); s = size.mean(); full = size * [1, 1, 1 + sink]
    P = [rot(hull(r, base, full, cuts), 0, r.normal(0, .12), r.normal(0, .12))]
    for i in range(parts - 1):
        a = r.random() * TAU; k = r.uniform(.42, .66)
        P.append(rot(hull(r, base, full * k * [1, 1, .95], cuts), r.random() * 6, r.normal(0, .25), r.normal(0, .25)) + [np.cos(a) * size[0] * .33, np.sin(a) * size[1] * .33, -full[2] * r.uniform(.08, .24)])
    o = fuse(name, P, F, s * .026)
    V, N = verts(o), normals(o); q = V / s
    V = V + N * ((fbm(q, 1.6, 3, seed) * .03 + fbm(q, 5, 4, seed + 3) * .016 - np.maximum(0, .06 - np.abs(fbm(q, 1.3, 3, seed + 9))) * .35) * s * rough)[:, None]
    lo, hi = V.min(0), V.max(0)
    V = (V - (lo + hi) / 2) / (hi - lo) * full
    V[:, :2] *= (1 + .28 * np.clip(.2 - V[:, 2] / full[2], 0, .5))[:, None]     # broad seat on the ground
    V[:, 2] += full[2] / 2 - size[2] * sink
    setv(o, V)
    finish(o, name, "sv_rock_mossy", target, max(40, target // 9), s * .5)


def cliff(name, seed, layout, target=5600, vox=.11, rough=1., sink=1.2, col=520):
    """Crag made of angular jointed blocks, fused and weathered. layout(r) yields (centre, size, yaw)."""
    r = np.random.default_rng(seed); base, F = ico(5)
    P = [rot(hull(r, base, s, 7, 40), yaw, r.normal(0, .045), r.normal(0, .045)) + np.asarray(c) for c, s, yaw in layout(r)]
    o = fuse(name, P, F, vox)
    V, N = verts(o), normals(o); side = 1 - np.abs(N[:, 2]) ** 2
    bed = V[:, 2] * .8 + .35 * fbm(V, .25, 2, seed) + .06 * V[:, 0]
    groove = np.exp(-((bed % 1 - .5) / .07) ** 2) * side * np.clip(.5 + fbm(V, .5, 2, seed + 20), 0, 1)
    crack = np.maximum(0, .05 - np.abs(fbm(V * [1, 1, .2], .5, 3, seed + 13))) / .05 * side
    V = V + N * (rough * (fbm(V, .35, 2, seed) * .16 + fbm(V, 1.3, 3, seed + 5) * .1 + fbm(V, 4, 2, seed + 9) * .03 - groove * .14 - crack * .2))[:, None]
    V[:, 2] = np.maximum(V[:, 2], -sink)
    setv(o, V)
    finish(o, name, "sv_rock_cliff", target, col, 2.2, strata=True)


def wall(W, H, D, sky, lean=.16, butt=(), cw=(1.1, 2.7), rows=5):
    """Jointed columns side by side, each broken into stacked blocks; front (-Y) is craggy. sky(u) = skyline 0..1."""
    def f(r):
        x = -W / 2
        while x < W / 2 - .7:
            w = min(r.uniform(*cw), W / 2 - x + .5); cx = x + w / 2; u = cx / (W / 2)
            top = H * sky(u) * r.uniform(.86, 1.06); out = r.uniform(-.8, .8) + sum(b * np.exp(-((cx - c) / q) ** 2) for c, q, b in butt)
            z = -1.6; n = max(2, int(round(rows * top / H + r.uniform(-.6, .6)))); hs = r.uniform(.6, 1.5, n); hs *= (top - z) / hs.sum()
            for i, h in enumerate(hs):
                t = (z + h / 2) / H; d = D * (1 - .35 * t) + r.uniform(-.3, .3)
                front = -D / 2 - out * (1 - .5 * t) + lean * D * 1.6 * t + r.uniform(-.5, .5) + .5 * u * u
                yield (cx + r.normal(0, .12), front + d / 2, z + h / 2), (w * r.uniform(1.1, 1.35), d, h * r.uniform(1.12, 1.35)), r.normal(0, .1)
                if r.random() < .4:                             # ledge blocks and spalls
                    k = r.uniform(.3, .5)
                    yield (cx + r.uniform(-.5, .5) * w, front + r.uniform(-.1, .3), z + h * r.uniform(.05, .5)), (w * k * 1.6, 1.8, h * k * 1.3), r.normal(0, .35)
                z += h
            x += w * .92
        for _ in range(int(W * .7)):                            # talus at the foot
            k = r.uniform(.7, 1.9)
            yield (r.uniform(-.48, .48) * W, -D / 2 - r.uniform(-.2, .9), r.uniform(-.5, .1) * k), (k * 1.5, k * 1.2, k * 1.1), r.random() * 6
    return f


def stack(H, R):
    def f(r):
        c = np.zeros(2)
        for i in range(8):
            t = i / 7; rad = R * (1.15 - .62 * t + .1 * np.cos(t * 8)); c = c + r.normal(0, .13, 2)
            n = (4, 4, 4, 3, 3, 3, 2, 1)[i]; h = H / 6.6; a0 = r.random() * TAU
            for k in range(n):
                a = a0 + k / n * TAU; q = rad * (.4 if n > 1 else 0); hh = h * r.uniform(1.2, 1.9)
                yield (c[0] + np.cos(a) * q, c[1] + np.sin(a) * q, -.9 + t * (H - .9) + r.uniform(-.35, .25)), (rad * r.uniform(1.15, 1.45), rad * r.uniform(1., 1.35), hh), a + r.normal(0, .3)
        for k in range(9):
            a = k / 9 * TAU + r.normal(0, .2); s = r.uniform(1., 2.1)
            yield (np.cos(a) * R * 1.12, np.sin(a) * R * 1.12, r.uniform(-.7, .1)), (s * 1.3, s * 1.1, s * 1.2), r.random() * 6
    return f


ALL = dict(
    rock_a=lambda: rock("rock_a", 1, (1.6, 1.3, 1.05)), rock_b=lambda: rock("rock_b", 12, (2.5, 1.7, .85), 700, 4),
    rock_c=lambda: rock("rock_c", 23, (1.0, .85, .6), 420, 2), rock_d=lambda: rock("rock_d", 34, (3.0, 2.3, 1.9), 900, 4),
    rock_e=lambda: rock("rock_e", 45, (.6, .5, .36), 260, 2, 7), rock_f=lambda: rock("rock_f", 56, (1.4, 1.15, 2.1), 720, 3),
    boulder_a=lambda: rock("boulder_a", 67, (5.2, 4.3, 3.6), 2000, 5, 11, .8), boulder_b=lambda: rock("boulder_b", 78, (6.0, 4.2, 2.7), 2000, 5, 11, .8),
    cliff_a=lambda: cliff("cliff_a", 5, wall(13, 11, 4.6, lambda u: 1 - .28 * abs(u + .15) ** 2.2, butt=((-3.4, 1.7, 1.5), (3.2, 1.4, 1.1)))),
    cliff_b=lambda: cliff("cliff_b", 26, wall(10, 13.5, 4.6, lambda u: 1 - .26 * abs(u - .2) ** 2, .14, ((.8, 1.7, 1.5),), (1.0, 2.4), 6)),
    cliff_c=lambda: cliff("cliff_c", 37, wall(15, 8.4, 4.8, lambda u: .9 + .12 * np.sin(u * 4.2 + 1) - .2 * abs(u) ** 3, .2, ((-4.6, 1.5, 1.3), (.5, 1.6, 1.6), (5.2, 1.3, 1.)), (1.1, 2.8), 4)),
    sea_stack_a=lambda: cliff("sea_stack_a", 52, stack(13.5, 2.9), 4000))
if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    names, full = wanted(ALL)
    for n in names: ALL[n]()
    if full: save_blend("veg_rocks")
