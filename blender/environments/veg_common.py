"""Mesh building, tree growing, export and preview-material helpers for vegetation and rocks."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
TEX = ROOT / "assets/textures"
TAU = 2 * np.pi
Z = np.array([0, 0, 1.])


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def sph(az, el):
    return np.array([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)])


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def material(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_backface_culling = not name.startswith("leaf_")
    return m


class Mesh:
    def __init__(s):
        s.V, s.N, s.UV, s.C, s.F, s.M, s.n, s.mats = [], [], [], [], [], [], 0, []

    def add(s, mat, V, N, UV, C, F):
        V = np.asarray(V, float).reshape(-1, 3)
        if mat not in s.mats:
            s.mats.append(mat)
        s.V.append(V); s.N.append(np.asarray(N, float).reshape(-1, 3)); s.UV.append(np.asarray(UV, float).reshape(-1, 2))
        s.C.append(np.clip(np.asarray(C, float).reshape(-1, 3), 0, 1))
        s.F += [tuple(int(i) + s.n for i in f) for f in F]
        s.M += [s.mats.index(mat)] * len(F)
        s.n += len(V)

    def grid(s, mat, P, N, UV, C):
        """P: rows x cols x 3."""
        r, c = P.shape[:2]
        F = [(j * c + i, j * c + i + 1, (j + 1) * c + i + 1, (j + 1) * c + i) for j in range(r - 1) for i in range(c - 1)]
        s.add(mat, P, N, UV, C, F)

    def obj(s, name):
        me = bpy.data.meshes.new(name)
        V, N = np.concatenate(s.V), unit(np.concatenate(s.N))
        me.from_pydata(V.tolist(), [], s.F)
        for m in s.mats:
            me.materials.append(material(m))
        me.polygons.foreach_set("material_index", s.M)
        me.polygons.foreach_set("use_smooth", [True] * len(s.F))
        li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(s.UV)[li].ravel())
        set_colour(me, np.concatenate(s.C))
        me.normals_split_custom_set_from_vertices(N.tolist())
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o


def set_colour(me, C):
    a = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.column_stack([C, np.ones(len(C))]).astype(np.float32).ravel())
    me.color_attributes.active_color = a


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def export(objs, group, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    p = MODELS / group / f"{name}.glb"
    p.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(p), export_format="GLB", use_selection=True, export_apply=True, export_image_format="NONE",
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_tangents=False,
                              export_animations=False, export_lights=False, export_cameras=False)
    v = np.array([o.matrix_world @ Vector(c) for o in objs if "colonly" not in o.name for c in o.bound_box])
    print("built", name, "tris", sum(tris(o) for o in objs if "colonly" not in o.name), "size", (v.max(0) - v.min(0)).round(2), "zmin", v[:, 2].min().round(2))


# ------------------------------------------------------------------ growing wood
def path(r, p, d, L, n, wob=.12, up=0., droop=0.):
    """Gnarled polyline. up/droop bend it towards/away from the sky, droop increasing towards the tip."""
    p, d = np.array(p, float), unit(d)
    P = [p]
    for i in range(n):
        d = unit(d + r.normal(0, wob, 3) + Z * (up / n - droop * ((i + 1) / n) ** 1.5 / n * 2))
        p = p + d * L / n
        P.append(p)
    return np.array(P)


def at(P, t):
    f = t * (len(P) - 1); i = min(int(f), len(P) - 2)
    return P[i] + (P[i + 1] - P[i]) * (f - i), unit(P[i + 1] - P[i])


def tube(m, mat, P, R, sides, sway, phase=0., ao=1., lobes=None, cap=True):
    """Tapered tube with bark UVs that wrap a whole number of times. lobes(i, theta) multiplies the radius."""
    P, R = np.asarray(P, float), np.asarray(R, float)
    n = len(P)
    T = unit(np.gradient(P, axis=0))
    a = unit(np.cross(T[0], [.3, 1, .1]))
    th = np.arange(sides + 1) / sides * TAU
    wrap = max(1, round(R[:max(2, n // 2)].mean() * TAU / 2))
    dens = wrap / max(R[:max(2, n // 2)].mean() * TAU, .02)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    G, NN, UV = np.zeros((n, sides + 1, 3)), np.zeros((n, sides + 1, 3)), np.zeros((n, sides + 1, 2))
    off = phase * 7.3 % 1
    for i in range(n):
        a = unit(a - T[i] * (a @ T[i])); b = np.cross(T[i], a)
        k = np.array([lobes(i, t % TAU) if lobes else 1. for t in th])
        dirs = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b
        G[i] = P[i] + dirs * (R[i] * k)[:, None]
        NN[i] = dirs
        UV[i] = np.column_stack([th / TAU * wrap + off, np.full(sides + 1, L[i] * dens + off)])
    if lobes:                                                   # true normals for sculpted trunks
        du = np.roll(G[:, :-1], -1, 1) - np.roll(G[:, :-1], 1, 1); du = np.concatenate([du, du[:, :1]], 1)
        dv = np.gradient(G, axis=0)
        NN = unit(np.cross(du, dv) + 1e-9)
    sw = np.array([sway(p) for p in P])
    C = np.stack([np.repeat(sw[:, None], sides + 1, 1), np.full((n, sides + 1), phase % 1), np.broadcast_to(np.asarray(ao, float).reshape(-1, 1), (n, sides + 1))], -1)
    m.grid(mat, G, NN, UV, C)
    if cap:
        j = m.n - (sides + 1)
        m.add(mat, [P[-1] + T[-1] * R[-1]], [T[-1]], [UV[-1].mean(0)], [[sw[-1], phase % 1, 1]], [])
        for q in range(sides):
            m.F.append((j + q, j + q + 1, m.n - 1)); m.M.append(m.mats.index(mat))


def card(m, mat, base, up, n, w, h, centre, crown, sway0, phase, ao, rows=2, fold=.16, droop=.15, u=(0, 1), flip=False, sway1=.42, bend=.5, R=1., taper=1.):
    """Curved leaf card growing from `base` along `up`, facing n, with fluffy normals bent out from clump and crown centres."""
    up = unit(up); n = unit(n - up * (n @ up)); side = np.cross(up, n)
    P, UV, C = np.zeros((rows, 3, 3)), np.zeros((rows, 3, 2)), np.zeros((rows, 3, 3))
    for j in range(rows):
        t = j / (rows - 1)
        for i, x in enumerate((-1, 0, 1)):
            P[j, i] = base + side * x * w / 2 * (1 + (taper - 1) * t) + up * h * t * (1 - .1 * droop) - n * (fold * w * x * x + droop * h * t * t)
            UV[j, i] = (u[0] + (u[1] - u[0]) * ((x if not flip else -x) + 1) / 2, t)
            C[j, i] = (sway0 + sway1 * t, phase % 1, 1)
    N = unit(unit(P - centre) * bend + unit(P - crown) * (1 - bend) + n * .25 + Z * .18)
    C[..., 2] = ao(P) if callable(ao) else ao
    m.grid(mat, P, N, UV, C)


def clump(m, r, mat, c, R, n, size, crown, sway, ao, droop=0., asp=1., squash=.8, up_bias=.35, **k):
    """A puff of overlapping boughs around a branch end, shingled so every face looks outwards."""
    ph = r.random()
    out = unit((c - crown) * [1, 1, .7] + 1e-6)
    a0 = r.random() * TAU
    for i in range(n):
        z = 1 - 2 * (i + .5) / n                                # fibonacci sphere, jittered
        a = a0 + i * 2.39996 + r.normal(0, .3)
        d = unit([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z + r.normal(0, .12)])
        if d @ out < -.55 or (d[2] < -.75):
            d = unit(d + out * 1.3 + Z * .4)
        tan = unit(np.cross(d, r.normal(0, 1, 3)))
        stray = 1.5 if r.random() < .28 else 0                  # some sprigs poke out and break the puff outline
        u = unit(tan * .8 + d * (.55 + stray) + out * .35 + Z * (up_bias * r.random() - droop))
        s = size * r.uniform(.78, 1.2)
        p = c + d * R * [1, 1, squash] * r.uniform(.5, .85) - u * s * .42
        card(m, mat, p, u, d, s, s * asp, c, crown, sway(p), ph + r.random() * .12, ao, flip=r.random() < .5, R=R, **k)


def crown_ao(crown, rad, lo=.38):
    """Baked occlusion: dark in the heart and underside of the crown, open at its surface."""
    crown, rad = np.asarray(crown, float), np.asarray(rad, float)
    def f(P):
        q = (P - crown) / rad
        d = np.linalg.norm(q, axis=-1)
        return np.clip(lo + (1 - lo) * smooth(.35, 1.0, d) * (.72 + .28 * smooth(-1, .5, q[..., 2])), 0, 1)
    return f


def mesh_ao(o, dist=2., rays=28, ground=True, seed=0):
    """Ray traced AO per vertex for solid objects."""
    me = o.data
    bvh = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons])
    r = np.random.default_rng(seed)
    D = unit(r.normal(0, 1, (rays, 3)))
    out = np.ones(len(me.vertices))
    for i, v in enumerate(me.vertices):
        n = np.array(v.normal); o0 = v.co + v.normal * .02 * dist
        hit = w = 0
        for d in D:
            c = d @ n
            if c < 0: d, c = -d, -c
            w += c
            q = bvh.ray_cast(o0, Vector(d), dist)
            if q[0] is not None: hit += c * (1 - .5 * q[3] / dist)
            elif ground and o0.z + d[2] * dist < 0: hit += c * .6
        out[i] = 1 - hit / w
    return np.clip(out * 1.1, .12, 1)


def cyl_col(name, r, h, P=None, sides=8):
    """Simple -colonly prism following the first part of the trunk."""
    m = Mesh()
    P = np.array([[0, 0, 0], [0, 0, h]], float) if P is None else P
    th = np.arange(sides) / sides * TAU
    V = np.concatenate([p + np.column_stack([np.cos(th) * r, np.sin(th) * r, th * 0]) for p in P])
    k = len(P) - 1
    F = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(k) for i in range(sides)]
    F += [tuple(range(k * sides, k * sides + sides)), tuple(reversed(range(sides)))]
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F)
    o = bpy.data.objects.new(name + "-colonly", me); bpy.context.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ preview materials (also used by the .blend sources)
def img(path, data=False):
    i = bpy.data.images.load(str(path), check_existing=True)
    if data: i.colorspace_settings.name = "Non-Color"
    return i


def dress(m, flat=False):
    """Rebuild a contract-named material with its textures so files look right in Blender. flat = unlit for impostors."""
    n = m.name.split(".")[0]
    m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    new, link = t.nodes.new, t.links.new
    out, bs = new("ShaderNodeOutputMaterial"), new("ShaderNodeBsdfPrincipled")
    bs.inputs["Specular IOR Level"].default_value = .25
    link(bs.outputs[0], out.inputs[0])
    vc = new("ShaderNodeVertexColor"); vc.layer_name = "Color"
    sep = new("ShaderNodeSeparateColor"); link(vc.outputs[0], sep.inputs[0])
    rng = new("ShaderNodeMapRange"); link(sep.outputs["Blue"], rng.inputs["Value"]); rng.inputs["To Min"].default_value = .22 if not flat else .35
    mul = new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1
    link(rng.outputs[0], mul.inputs[7])
    def tex(p, data=False):
        x = new("ShaderNodeTexImage"); x.image = img(p, data); return x
    alpha = None
    lin = lambda h: [(((int(h[i:i + 2], 16) / 255) + .055) / 1.055) ** 2.4 for i in (0, 2, 4)] + [1]
    if n.startswith("sv_"):
        base, _, ti = n[3:].partition("__")
        a = tex(TEX / f"{base}_albedo.png")
        cm = new("ShaderNodeMix"); cm.data_type = "RGBA"; cm.blend_type = "MULTIPLY"; cm.inputs[0].default_value = 1
        cm.inputs[7].default_value = lin(ti) if ti else (1, 1, 1, 1)
        link(a.outputs[0], cm.inputs[6]); link(cm.outputs[2], mul.inputs[6])
        nm = tex(TEX / f"{base}_normal.png", True); orm = tex(TEX / f"{base}_orm.png", True)
        so = new("ShaderNodeSeparateColor"); link(orm.outputs[0], so.inputs[0]); link(so.outputs["Green"], bs.inputs["Roughness"])
    elif n.startswith("leaf_"):
        a = tex(TEX / "foliage" / f"{n[5:]}.png"); link(a.outputs[0], mul.inputs[6])
        nm = tex(TEX / "foliage" / f"{n[5:]}_normal.png", True)
        alpha = new("ShaderNodeMath"); alpha.operation = "GREATER_THAN"; alpha.inputs[1].default_value = .45
        link(a.outputs[1], alpha.inputs[0]); link(alpha.outputs[0], bs.inputs["Alpha"])
        bs.inputs["Roughness"].default_value = .8
    else:
        mul.inputs[6].default_value = lin(n.split("_")[1]); nm = None
        bs.inputs["Roughness"].default_value = .9
    if flat:
        em, tr, mx = new("ShaderNodeEmission"), new("ShaderNodeBsdfTransparent"), new("ShaderNodeMixShader")
        link(mul.outputs[2], em.inputs[0]); link(tr.outputs[0], mx.inputs[1]); link(em.outputs[0], mx.inputs[2])
        if alpha: link(alpha.outputs[0], mx.inputs[0])
        else: mx.inputs[0].default_value = 1
        link(mx.outputs[0], out.inputs[0])
        return
    link(mul.outputs[2], bs.inputs["Base Color"])
    if alpha:                                                   # keep the bent normals on card back faces (renderers flip them)
        ge, sc, ad2, vm = new("ShaderNodeNewGeometry"), new("ShaderNodeMath"), new("ShaderNodeMath"), new("ShaderNodeVectorMath")
        sc.operation = "MULTIPLY"; sc.inputs[1].default_value = -2; ad2.operation = "ADD"; ad2.inputs[1].default_value = 1; vm.operation = "SCALE"
        link(ge.outputs["Backfacing"], sc.inputs[0]); link(sc.outputs[0], ad2.inputs[0]); link(ge.outputs["Normal"], vm.inputs[0]); link(ad2.outputs[0], vm.inputs["Scale"])
        link(vm.outputs[0], bs.inputs["Normal"])
    elif nm:
        q = new("ShaderNodeNormalMap"); link(nm.outputs[0], q.inputs["Color"]); link(q.outputs[0], bs.inputs["Normal"])
    if alpha:                                                   # light bleeding through leaves
        tl, ad = new("ShaderNodeBsdfTranslucent"), new("ShaderNodeAddShader")
        ds = new("ShaderNodeMix"); ds.data_type = "RGBA"; ds.blend_type = "MULTIPLY"; ds.inputs[0].default_value = 1
        link(mul.outputs[2], ds.inputs[6]); ds.inputs[7].default_value = (.45, .5, .2, 1); link(ds.outputs[2], tl.inputs[0])
        link(bs.outputs[0], ad.inputs[0]); link(tl.outputs[0], ad.inputs[1])
        tr, mx = new("ShaderNodeBsdfTransparent"), new("ShaderNodeMixShader")
        link(alpha.outputs[0], mx.inputs[0]); link(tr.outputs[0], mx.inputs[1]); link(ad.outputs[0], mx.inputs[2]); link(mx.outputs[0], out.inputs[0])
        bs.inputs["Alpha"].default_value = 1
        for l in list(bs.inputs["Alpha"].links): t.links.remove(l)


def save_blend(name):
    """Lay the assets out in a row, dress them and write the editable source next to the generators."""
    for m in bpy.data.materials: dress(m)
    x = 0
    for o in [o for o in bpy.context.collection.objects if "colonly" not in o.name]:
        w = o.dimensions.x
        x += w / 2; o.location.x = x
        for c in bpy.context.collection.objects:
            if c.name.startswith(o.name + "-colonly"): c.location.x = x; c.display_type = "WIRE"
        x += w / 2 + .5
    f = Path(__file__).parent / f"{name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(f), compress=True, relative_remap=True)
    f.with_suffix(".blend1").unlink(missing_ok=True)


def wanted(allf):
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return [f for f in allf if not a or f in a], not a
