"""Rider / villager: SDF-sculpted head, hands and garments on one shared skeleton, hair cards, and all human clips.
Every garment is its own mesh so the game can mix outfits. Usage: blender -b -P build_rider.py -- [preview]"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, 'blender', 'common'), os.path.join(ROOT, 'blender', 'horses')]
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from sdf import Grid
import studio, hair

TAU = math.tau
sstep = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
# joints as (x, f, z)
J = dict(hips=(0, 0, .93), spine=(0, .005, 1.04), chest=(0, -.005, 1.19), neck=(0, -.015, 1.435), head=(0, .008, 1.515), top=(0, .01, 1.72),
         clav=(.03, .0, 1.41), sho=(.146, -.012, 1.398), elb=(.292, -.030, 1.170), wri=(.402, .005, .965), fin=(.440, .022, .885), tip=(.466, .030, .815),
         hip=(.088, .0, .905), kne=(.098, .012, .495), ank=(.102, -.022, .085), ball=(.108, .105, .022), toe=(.110, .175, .018))
P = {k: np.array(v, float) for k, v in J.items()}
LAY = {'root': (None, (0, 0, 0), (0, .2, 0)), 'hips': ('root', P['hips'], P['spine']), 'spine': ('hips', P['spine'], P['chest']), 'chest': ('spine', P['chest'], P['neck']),
       'neck': ('chest', P['neck'], P['head']), 'head': ('neck', P['head'], P['top'])}
for s, sg in (('L', 1), ('R', -1)):
    m = np.array([sg, 1, 1])
    for n, p, a, b in (('clavicle', 'chest', 'clav', 'sho'), ('upperarm', 'clavicle', 'sho', 'elb'), ('forearm', 'upperarm', 'elb', 'wri'), ('hand', 'forearm', 'wri', 'fin'), ('fingers', 'hand', 'fin', 'tip'),
                       ('thigh', 'hips', 'hip', 'kne'), ('shin', 'thigh', 'kne', 'ank'), ('foot', 'shin', 'ank', 'ball'), ('toes', 'foot', 'ball', 'toe')):
        LAY[n + s] = (p + (s if p in ('clavicle', 'upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot') else ''), P[a] * m, P[b] * m)
mix = lambda a, b, t: a + (b - a) * t


# ---------------------------------------------------------------- sculpts
def torso(g, o=0., k=.05, hem=.93, loose=0.):
    E = g.ellipsoid
    g.tube([(-.002, z, 0, w + o + loose * lw, fr + o + loose * .6 * lw, bk + o + loose * .5 * lw, 2.2, 2.2) for z, w, fr, bk, lw in
            ((hem, .150, .098, .108, 1.), (.99, .146, .092, .098, 1.), (1.06, .122, .084, .078, .9), (1.12, .120, .086, .074, .8), (1.20, .134, .098, .082, .5), (1.29, .146, .102, .092, .2), (1.37, .138, .078, .088, .1), (1.42, .095, .050, .062, .0))][::-1], k=k, cap=(.5, .12))
    E((.052, .062, 1.275), (.050 + o, .044 + o, .050 + o), .045); E((.075, -.060, 1.30), (.062 + o, .035 + o, .09 + o), .05)
    E((.112, -.012, 1.385), (.050 + o, .046 + o, .040 + o), .06); E((.062, -.022, 1.418), (.062 + o * .6, .032 + o * .6, .024 + o * .6), .05, roll=.42)


def arm(g, o=0., t1=1., k=.03, loose=0.):
    a, b, c = P['sho'], P['elb'], P['wri']; pts = [a, mix(a, b, .35), mix(a, b, .8), b, mix(b, c, .3), mix(b, c, .75), c]; r = [.042, .041, .036, .035, .037, .029, .0245]
    n = max(2, int(round(t1 * 6)) + 1); g.capsule(pts[:n], [q + o + loose * (.3 + .1 * i) for i, q in enumerate(r[:n])], k)


def leg(g, o=0., z_end=.09, k=.03, loose=0.):
    h, kn, an = P['hip'], P['kne'], P['ank']
    st = [(h + [.002, -.002, .02], .083, .088, .098), (mix(h, kn, .22), .080, .086, .086), (mix(h, kn, .55), .066, .072, .066), (mix(h, kn, .88), .050, .054, .049), (kn, .047, .052, .046), (mix(kn, an, .14), .047, .044, .054),
          (mix(kn, an, .32), .050, .040, .062), (mix(kn, an, .6), .040, .034, .046), (mix(kn, an, .86), .031, .031, .034), (an, .031, .033, .035)]
    st = [q for q in st if q[0][2] >= z_end - .06]
    g.tube([(q[1], q[2], q[0], w + o + loose * .3, f + o + loose * .3, b + o + loose * .5, 2.1, 2.1) for q, w, f, b in st], k=k, cap=(.6, .2))


def head(g):
    E = g.ellipsoid
    E((0, -.004, 1.635), (.0735, .092, .083), .02); E((0, .022, 1.590), (.059, .070, .074), .04); E((0, .042, 1.545), (.040, .046, .042), .035)
    E((0, .0745, 1.5185), (.020, .014, .0145), .024); E((.043, .045, 1.578), (.024, .028, .022), .03)                  # chin, cheeks
    E((.030, .012, 1.540), (.018, .046, .016), .03, pitch=-.35); E((.0305, .0880, 1.6192), (.0150, .0080, .0036), .007)                                                       # jaw line
    E((.026, .079, 1.6285), (.026, .012, .0075), .018, yaw=.25)                                                        # brow
    E((.0305, .0905, 1.6100), (.0150, .0140, .0098), .012, cut=True, yaw=.18)                                          # socket
    g.capsule([(0, .083, 1.618), (0, .0975, 1.592), (0, .1075, 1.5785)], [.0062, .0072, .0088], .014); E((.0088, .0955, 1.5755), (.0066, .0085, .0062), .008)
    E((.0050, .1000, 1.5705), (.0030, .0045, .0030), .004, cut=True)
    E((0, .0850, 1.5545), (.0240, .0125, .0050), .009); E((0, .0835, 1.5455), (.0205, .0125, .0058), .008); g.capsule([(0, .0985, 1.5500), (.012, .0945, 1.5498), (.0225, .085, 1.5522)], [.0012, .0011, .0008], .004, cut=True)
    E((0, .0800, 1.5350), (.013, .010, .004), .012, cut=True)
    E((.0755, -.006, 1.592), (.0075, .0170, .0270), .008, pitch=-.15); E((.0820, -.001, 1.594), (.0045, .0095, .0170), .005, cut=True)
    g.tube([(-.020, 1.40, 0, .058, .050, .058, 2, 2), (-.012, 1.45, 0, .044, .045, .048, 2, 2), (-.004, 1.50, 0, .044, .047, .050, 2, 2), (.0, 1.55, 0, .046, .045, .055, 2, 2)][::-1], k=.03, cap=(.3, .2))


def hand(g, o=0.):
    w, f, t = P['wri'], P['fin'], P['tip']; d = (t - w) / np.linalg.norm(t - w); fr = np.array([-.10, 1., .12]); fr -= d * (fr @ d); fr /= np.linalg.norm(fr)
    g.capsule([mix(P['elb'], w, .80), w], [.0275 + o, .0225 + o], .01)
    for i in range(4):
        q = (1.5 - i) * .0155; L = (.92, 1.05, 1., .82)[i]; a = w + d * .012 + fr * q * .7; b = f + fr * q; g.capsule([a, b], [.0155 + o, .0125 + o], .010)
        e = b + d * .072 * L; g.capsule([b, mix(b, e, .5) + [-.003, 0, 0], e + [-.010, 0, 0]], [.0100 + o, .0092 + o, .0078 + o], .0035)
    b = w + d * .025 + fr * .022; g.capsule([b, b + d * .030 + fr * .020 - np.array([.006, 0, 0]), b + d * .058 + fr * .026 - np.array([.012, 0, 0])], [.0130 + o, .0105 + o, .0085 + o], .008)


def part(name, fn, box, h, tris, mat, rough=.7, clip=None, col=(.5, .5, .5), it=6, thick=None):
    fmin, fmax, zmin, zmax, xmax = box
    g = Grid(fmin, fmax, zmin, zmax, xmax, h); fn(g); g.blur(1)
    if clip is not None:
        X, F, Z = np.meshgrid(g.x, g.f, g.z, indexing='ij'); g.d = np.maximum(g.d, clip(X, F, Z).astype(np.float32)); g.blur(1)
    v, q = g.mesh(); v = v.astype(float); q = q.astype(int)
    ob = studio.new_mesh(name, v, q); vn = np.empty(len(v) * 3); ob.data.vertices.foreach_get('normal', vn); vn = vn.reshape(-1, 3)
    c = v - v.mean(0)
    vol = np.einsum('ij,ij->', v[q[:, 0]], np.cross(v[q[:, 1]] - v[q[:, 0]], v[q[:, 2]] - v[q[:, 0]]))
    if vol < 0: vn = -vn
    m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = min(1., tris / (2 * len(q))); m.use_symmetry = True; m.symmetry_axis = 'X'
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='d')
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    kd = KDTree(len(v)); [kd.insert(p, i) for i, p in enumerate(v)]; kd.balance()
    ob.data.normals_split_custom_set_from_vertices([tuple(vn[kd.find(p.co)[1]]) for p in ob.data.vertices])
    finish(ob, mat, col, rough); return ob


def material(name, col, rough=.6):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); b = m.node_tree.nodes['Principled BSDF'] if m.node_tree else None
    if b is None: m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; return m


def coords(ob):
    a = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)


def finish(ob, mat, col, rough, bones=None):
    me = ob.data; co = coords(ob); x, f, z = co[:, 0], -co[:, 1], co[:, 2]
    li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.stack([x, z], 1)[li].ravel()); me.uv_layers.new(name='UVRest').data.foreach_set('uv', np.stack([f, z * 0], 1)[li].ravel())
    me.materials.append(material(mat, col, rough))
    names = [n for n in LAY if n != 'root'] if bones is None else bones
    D = []
    q = np.stack([x, f, z], 1)
    for n in names:
        _, h, t = LAY[n]; ab = t - h; u = np.clip(((q - h) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(q - h - u[:, None] * ab, axis=1)
        r = {'hips': .10, 'spine': .10, 'chest': .10, 'neck': .05, 'head': .09, 'thigh': .07, 'shin': .045, 'upperarm': .04, 'forearm': .03, 'clavicle': .03, 'foot': .03, 'toes': .03}.get(n.rstrip('LR'), .015); d = d - r
        if n[-1] in 'LR' and n not in ('hips',):
            d = d + np.clip(-x * (1 if n[-1] == 'L' else -1) + .004, 0, None) * 9
            if n[:-1] == 'thigh': d = d + np.clip(z - .93, 0, None) * 2.5
            if n[:-1] == 'upperarm': d = d + np.clip(.150 - np.abs(x), 0, None) * 2.
        if n == 'head': d = np.where(z > 1.535, d - .2, d + .03)
        D.append(d)
    D = np.array(D).T; W = np.exp(-(D - D.min(1, keepdims=True)) / .017)
    # soften through the mesh
    e = np.array([ed.vertices for ed in me.edges]); e = np.concatenate([e, e[:, ::-1]]); deg = np.maximum(np.bincount(e[:, 0], minlength=len(co)), 1)[:, None]; W /= W.sum(1, keepdims=True)
    body_z = (np.abs(x) < .24) & (z > .75) & (z < 1.45)
    for i in range(10):
        M = np.stack([np.bincount(e[:, 0], W[e[:, 1], c], len(co)) for c in range(W.shape[1])], 1) / deg; W += (M - W) * np.where(body_z | (i < 3), .5, 0)[:, None]
    o = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, o, 0, 1); W[W < .02] = 0; W /= W.sum(1, keepdims=True)
    skin(ob, ARM, W, names)


def skin(ob, arm, W, names):
    for j, n in enumerate(names):
        vg = ob.vertex_groups.new(name=n)
        for i in np.nonzero(W[:, j] > 0)[0]: vg.add([int(i)], float(W[i, j]), 'REPLACE')
    ob.parent = arm; ob.modifiers.new('Armature', 'ARMATURE').object = arm


def set_color(me, arr):
    c = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.asarray(arr, np.float32).ravel()); me.color_attributes.active_color = c


def armature():
    arm = bpy.data.armatures.new('RiderRig'); ob = bpy.data.objects.new('RiderRig', arm); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    for n, (p, h, t) in LAY.items():
        e = arm.edit_bones.new(n); e.head = (h[0], -h[1], h[2]); e.tail = (t[0], -t[1], t[2]); e.align_roll((1, 0, 0) if abs(t[0] - h[0]) < .05 else (0, -1, 0))
        if p: e.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); return ob


# ---------------------------------------------------------------- geometry
def boxf(x0, x1, f0, f1, z0, z1):
    return lambda X, F, Z: np.maximum.reduce([x0 - X, X - x1, f0 - F, F - f1, z0 - Z, Z - z1])


def geometry():
    part('Head', head, (-.13, .14, 1.38, 1.74, .11), .0024, 9000, 'skin', col=(.75, .5, .4), clip=lambda X, F, Z: 1.405 - Z)
    part('Hands', hand, (-.06, .11, .78, 1.02, .50), .0024, 6000, 'skin', col=(.75, .5, .4))
    part('Forearms', lambda g: arm(g, 0.), (-.1, .08, .9, 1.45, .46), .005, 1600, 'skin', col=(.75, .5, .4), clip=lambda X, F, Z: np.maximum(Z - 1.24, .955 - Z))
    part('Gloves', lambda g: hand(g, .0022), (-.06, .11, .78, 1.03, .50), .0026, 5000, 'cloth_gloves', clip=lambda X, F, Z: Z - 1.0)
    # --- breeches & jeans
    def br(o, z, lo=0., folds=0.):
        def f(g):
            leg(g, o, z, loose=lo); g.tube([(-.004, zz, 0, w + o, fr + o, bk + o, 2.2, 2.2) for zz, w, fr, bk in ((1.045, .128, .086, .082), (.99, .147, .094, .102), (.93, .152, .098, .114), (.87, .135, .090, .108))], k=.05, cap=(.15, .4))
            g.ellipsoid((.062, -.062, .915), (.070 + o, .060 + o, .075 + o), .05)
            X, F, Z = np.meshgrid(g.x, g.f, g.z, indexing='ij'); g.d += (folds * np.sin(Z * 95 + X * 40 + 2 * np.sin(F * 30)) * (np.exp(-((Z - .50) / .07) ** 2) + np.exp(-((Z - .16) / .07) ** 2) + .5 * np.exp(-((Z - .86) / .05) ** 2))).astype(np.float32)
        return f
    part('Breeches', br(.004, .09, 0, .0022), (-.16, .15, .10, 1.08, .24), .005, 7000, 'cloth_bottom', clip=lambda X, F, Z: Z - 1.045)
    part('Jeans', br(.007, .06, .022, .0035), (-.17, .16, .05, 1.08, .25), .005, 7000, 'cloth_bottom', clip=lambda X, F, Z: np.maximum(Z - 1.045, .075 - Z))
    # --- tops
    def folds(g, a, hem):
        X, F, Z = np.meshgrid(g.x, g.f, g.z, indexing='ij'); body = X < .15; g.d += (a * (np.sin(Z * 70 + np.sin(X * 45 + F * 25) * 1.6) * np.exp(-((Z - hem - .10) / .07) ** 2) * body + np.sin((Z * .9 - X * .5) * 150 + F * 40) * np.exp(-(np.hypot(X - .292, Z - 1.17) / .06) ** 2) * 1.2)).astype(np.float32)
    def collar(g, h=.012, r=.060):
        g.tube([(-.016 + .010 * t, 1.418 + .030 * t, 0, r - .006 * t, r - .006 * t, r + .002, 2, 2) for t in (0, .5, 1)], k=.012, cap=(.2, .2))
    def polo(g): torso(g, .010, hem=.975, loose=.008); arm(g, .010, .40, loose=.012); collar(g); folds(g, .0022, .96)
    def jumper(g): torso(g, .016, hem=.950, loose=.016); arm(g, .013, 1., loose=.006); collar(g, r=.064); folds(g, .0040, .94)
    def jacket(g):
        torso(g, .018, hem=.850, loose=.020); arm(g, .015, 1., loose=.003); collar(g, r=.066); folds(g, .0020, .96)
        g.capsule([(.030, .116, 1.27), (.058, .072, 1.40), (.052, -.01, 1.445), (0, -.072, 1.452)], [.010, .012, .011, .011], .010)       # lapel roll
        g.capsule([(.0, .150, 1.24), (.0, .152, 1.0)], [.004, .004], .006, cut=True)
    neck = lambda X, F, Z: .0520 - np.sqrt(X * X + (F + .006) ** 2) - np.clip(1.435 - Z, 0, 1) * 1.6
    part('Polo', polo, (-.18, .18, .92, 1.48, .36), .0045, 6000, 'cloth_top', clip=lambda X, F, Z: np.maximum(np.maximum(neck(X, F, Z), .960 - Z), np.minimum(X * .5 - Z * .866 + .866 * 1.235 - .13, X - .165)))
    part('Jumper', jumper, (-.20, .20, .90, 1.50, .46), .005, 7500, 'cloth_top', clip=lambda X, F, Z: np.maximum(neck(X, F, Z), .935 - Z))
    part('Jacket', jacket, (-.22, .22, .80, 1.50, .46), .005, 9000, 'cloth_top', clip=lambda X, F, Z: np.maximum.reduce([neck(X, F, Z), .845 - Z, np.minimum(np.minimum(.006 + .12 * (.98 - Z) - X, F + .02), .99 - Z)]))
    def vest(g): torso(g, .024, hem=.960, loose=.014); collar(g, r=.068)
    def vest2(g):
        vest(g); X, F, Z = np.meshgrid(g.x, g.f, g.z, indexing='ij'); g.d += (.0045 * np.abs(np.sin(Z * 62)) ** .5 * -1 + .0045).astype(np.float32)
    part('Vest', vest2, (-.21, .21, .90, 1.50, .24), .005, 6000, 'cloth_vest', clip=lambda X, F, Z: np.maximum.reduce([neck(X, F, Z), .950 - Z, .062 - np.hypot(X - .185, Z - 1.395), X - .172]))
    # --- boots
    def foot(g, o=0., heel=True):
        a = P['ank']; g.tube([(-.055, .042, .102, .030 + o, .034, .040, 2.4, 3), (.0, .046, .103, .034 + o, .042, .044, 2.4, 3), (.060, .040, .106, .039 + o, .034, .038, 2.4, 3), (.115, .033, .109, .040 + o, .024, .031, 2.4, 3), (.165, .030, .110, .031 + o, .016, .027, 2.4, 3)], k=.02, cap=(.6, .9))
    def tall(g): foot(g); leg(g, .010, .02, k=.03); g.capsule([(.103, -.045, .035), (.103, -.045, .012)], [.032, .031], .01)
    def cut_b(top): return lambda X, F, Z: np.maximum.reduce([Z - top - .03 * np.clip(F * 8, -.5, 1), .0 - Z, np.minimum.reduce([.012 - Z, F - .055, F + .01]) * 0 - 1])
    part('TallBoots', tall, (-.13, .22, -.02, .56, .19), .004, 6000, 'boot_leather', clip=cut_b(.445))
    part('ShortBoots', tall, (-.13, .22, -.02, .30, .19), .004, 4500, 'boot_leather', clip=cut_b(.17))
    # --- helmet
    def helm(g):
        g.ellipsoid((0, -.004, 1.638), (.096, .117, .104), .01); g.ellipsoid((0, .100, 1.655), (.066, .072, .012), .016, pitch=-.16); g.ellipsoid((0, -.004, 1.745), (.012, .012, .006), .01)
    part('Helmet', helm, (-.14, .19, 1.55, 1.77, .12), .0035, 5000, 'helmet', clip=lambda X, F, Z: np.maximum.reduce([1.640 - Z + .10 * np.clip(-F, 0, 1) * -2.2 - .018 * (F > .09), .082 - np.sqrt((X / .0855) ** 2 + ((F + .004) / .106) ** 2 + ((Z - 1.632) / .092) ** 2) * .082]))
    # chin strap + eyes + lashes
    hdm = bpy.data.objects['Head']; hb = BVHTree.FromPolygons([tuple(q) for q in coords(hdm).tolist()], [tuple(p.vertices) for p in hdm.data.polygons]); v = []
    for a_ in np.linspace(-1.75, 1.75, 41):
        d = Vector((math.sin(a_), -.10 * math.cos(a_), -math.cos(a_))).normalized(); h = hb.ray_cast(Vector((0, -.022, 1.60)), d, .3); q = np.array(h[0]) + np.array(d) * .0022
        for df in (-.007, .007): v.append((q[0], q[1] - df, q[2]))
    st = studio.new_mesh('Strap', v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(40)]); finish(st, 'helmet_strap', (.05, .05, .05), .6, ['head'])
    ev, ef, uv = [], [], []
    for sg in (1, -1):
        c = np.array([sg * .0305, .0765, 1.6095]); o = len(ev); ax = np.array([sg * .13, .99, .0])
        ax /= np.linalg.norm(ax); u = np.array([1., 0, 0]); u -= ax * (u @ ax); u /= np.linalg.norm(u); w = np.array([0, 0, 1.])
        for i in range(11):
            th = i / 10 * 1.5
            for j in range(20):
                ph = TAU * j / 20; d = ax * math.cos(th) + (u * math.cos(ph) + w * math.sin(ph)) * math.sin(th); q = c + d * .0128; ev.append((q[0], -q[1], q[2])); uv.append((.5 + .5 * i / 10 * math.cos(ph), .5 + .5 * i / 10 * math.sin(ph)))
        ef += [(o + i * 20 + j, o + i * 20 + (j + 1) % 20, o + (i + 1) * 20 + (j + 1) % 20, o + (i + 1) * 20 + j) for i in range(10) for j in range(20)]
    e = studio.new_mesh('Eyes', ev, ef); bm = bmesh.new(); bm.from_mesh(e.data); L = bm.loops.layers.uv.new('UVMap')
    for fc in bm.faces:
        s = 1 if fc.calc_center_median().x > 0 else -1
        if fc.normal.dot(fc.calc_center_median() - Vector((s * .0305, -.0765, 1.6095))) < 0: fc.normal_flip()
        for lp in fc.loops: lp[L].uv = uv[lp.vert.index]
    bm.to_mesh(e.data); bm.free(); finish(e, 'eye', (.1, .1, .1), .1, ['head'])


def hairdos():
    hd = bpy.data.objects['Head']; dg = bpy.context.evaluated_depsgraph_get(); co = coords(hd)
    bvh = BVHTree.FromPolygons([tuple(q) for q in co.tolist()], [tuple(p.vertices) for p in hd.data.polygons])
    C = np.array([0, .004, 1.625]); ctx = dict(arm=ARM, skin=skin, set_color=set_color, material=material)
    def scalp(th, ph, off):
        """th: angle from the crown, ph: 0 front .. pi back (signed by side)."""
        d = Vector((math.sin(th) * math.sin(ph), -math.sin(th) * math.cos(ph), math.cos(th))); h = bvh.ray_cast(Vector(C), d, .3); r = h[3] if h[0] is not None else .095; return C + np.array(d) * (max(r, .070) + off), np.array(d)
    line = lambda ph: 1.02 + .50 * min(1, abs(ph) / 1.3) + .28 * max(0, (abs(ph) - 1.3) / 1.84)     # hairline angle
    def cap(R, k, off=.006, rng=None, tie=None, front=1.):
        """Strands combed from the parting back toward `tie` (or straight down)."""
        for j in range(110):
            ph = (j / 110 * 2 - 1) * math.pi; M = 9; pts = []; nn = []
            th1 = line(ph) * front
            for i in range(M):
                t = i / (M - 1)
                if tie is None: q, d = scalp(.08 + (th1 + .06 - .08) * t, ph, off + .004 * math.sin(t * 3.1))
                else:
                    dv = lambda th, ph: np.array([math.sin(th) * math.sin(ph), -math.sin(th) * math.cos(ph), math.cos(th)]); d0, d1 = dv(th1, ph), dv(tie, math.pi); om = math.acos(max(-1, min(1, d0 @ d1))) + 1e-6
                    if i == 0 and om > 2.4: d1 = d1
                    dm = (math.sin((1 - t) * om) * d0 + math.sin(t * om) * d1) / math.sin(om); dm = dm + np.array([0, 0, .35 * math.sin(math.pi * t) * max(0, math.cos(ph))]); dm /= np.linalg.norm(dm)
                    q, d = scalp(math.acos(dm[2]), math.atan2(dm[0], -dm[1]), off + .004 * math.sin(t * 3.1) + .0015 * (j % 3))
                pts.append(q); nn.append(d)
            pts = np.array(pts); tn = np.gradient(pts, axis=0); sd = np.cross(tn[M // 2], nn[M // 2]); sd /= np.linalg.norm(sd)
            R.add(pts, sd, .026, lambda i: {'head': 1.}, k + j, rng.random(), np.array(nn), taper=.9, stiff=1.); 
        # solid-looking underlayer
        return k + 110
    def strands(R, k, rng, root, n, length, spread, wave=.004, width=.020, bones=None, curve=None, fwd=0.):
        for j in range(n):
            u = rng.uniform(-1, 1); ph = rng.uniform(0, TAU); r = rng.random() ** .5; M = 11; pts = []
            for i in range(M):
                t = i / (M - 1); c = curve(t) if curve else np.array(root) + [0, .03 * t - .0 * t, -length * t]; s = spread(t) * r
                pts.append(c + np.array([math.cos(ph) * s, math.sin(ph) * s, 0]) + np.array([math.sin(t * 9 + ph) * wave, math.cos(t * 7 + ph) * wave, 0]) * t)
            pts = np.array(pts); out = np.array([math.cos(ph), math.sin(ph), .1]); R.add(pts, np.array([-math.sin(ph), math.cos(ph), 0]), width, bones or (lambda i: {'head': 1. - i / 14, 'neck': i / 14}), k + j, rng.random(), np.array([out] * M), taper=.35, stiff=.35)
        return k + n
    def make(name, fn):
        R = hair.Ribbons(); fn(R, np.random.default_rng(sum(map(ord, name)))); R.object(name, ctx, 'rider_hair')
    def pony(R, rng):
        k = cap(R, 0, rng=rng, tie=1.35); cv = lambda t: np.array([0, .100 + .055 * math.sin(min(t * 2.4, 1.6)) + .0 * t, 1.625 + .025 * math.sin(t * 3) - .36 * t ** 1.25])
        strands(R, k, rng, None, 46, .36, lambda t: .010 + .030 * math.sin(math.pi * min(1, t * .9 + .05)), curve=cv, width=.024)
    def low(R, rng):                                     # tied low: fits under the helmet
        k = cap(R, 0, rng=rng, tie=1.95, off=.004); cv = lambda t: np.array([0, .078 + .050 * math.sin(min(t * 2, 1.57)) , 1.560 - .33 * t])
        strands(R, k, rng, None, 46, .33, lambda t: .010 + .024 * math.sin(math.pi * min(1, t * .9 + .05)), curve=cv, width=.022)
    def braid(R, rng):
        k = cap(R, 0, rng=rng, tie=1.95, off=.004)
        for s in range(3):
            for j in range(9):
                M = 40; pts = []; w0 = rng.uniform(-1, 1)
                for i in range(M):
                    t = i / (M - 1); a = t * 30 + s * TAU / 3; amp = .015 * (1 - .45 * t); c = np.array([0, .082 + .045 * math.sin(min(t * 2, 1.57)), 1.565 - .36 * t]); pts.append(c + np.array([math.sin(a) * amp + w0 * .004, math.sin(2 * a) * amp * .45 + .004 * math.cos(j), 0]))
                R.add(np.array(pts), np.array([1., .3, 0]), .013, lambda i: {'head': 1. - i / 60, 'neck': i / 60}, k, rng.random(), np.array([[0, 1., .1]] * M), taper=.8, stiff=.5); k += 1
        strands(R, k, rng, None, 14, .07, lambda t: .006 + .012 * t, curve=lambda t: np.array([0, .127, 1.21 - .08 * t]), width=.014)
    def drape(length, off=.010, wave=.004):
        def f(R, rng):
            k = cap(R, 0, rng=rng, off=.007)
            for j in range(150):
                ph = math.copysign(rng.uniform(.62, math.pi), rng.uniform(-1, 1)); lay = rng.random(); th = rng.uniform(.15, .8); M = 13; pts, nn = [], []; q, d = scalp(th, ph, off); ln = length * rng.uniform(.85, 1.05)
                th2 = 1.45; n1 = 5
                for i in range(n1): q, d = scalp(th + (th2 - th) * i / (n1 - 1), ph, off + .010 * lay); pts.append(q); nn.append(d)
                o = np.array([d[0], d[1], 0]); o /= np.linalg.norm(o)
                for i in range(1, M - n1 + 1):
                    t = i / (M - n1); p = pts[n1 - 1] + np.array([0, 0, -ln * t]) + o * (.012 * math.sin(t * 2.4) - .010 * t + .006 * lay); 
                    if p[2] < 1.44: p = p + o * .02 * min(1, (1.44 - p[2]) / .1) + np.array([0, .028 * min(1, (1.44 - p[2]) / .1), 0]) * (1 if d[1] > -.2 else -1)
                    p = p + np.array([math.sin(t * 8 + j) * wave, 0, 0]); pts.append(p); nn.append(o)
                sd = np.cross([0, 0, 1.], o); R.add(np.array(pts), sd, .026, lambda i: {'head': 1. if i < 7 else 1 - (i - 6) / 12, 'neck': 0. if i < 7 else (i - 6) / 12}, k + j, rng.random(), np.array(nn), taper=.5, stiff=.4)
        return f
    def short(R, rng):
        k = cap(R, 0, rng=rng, off=.006, front=.97)
        for j in range(170):
            ph = rng.uniform(-math.pi, math.pi); th = rng.uniform(.0, 1.) * line(ph) * .92; M = 6; q, d = scalp(th, ph, .002); pts = [q]; nn = [d]; ln = .055 if abs(ph) < 1.2 or th < .7 else .035
            for i in range(1, M): t = i / (M - 1); q, d = scalp(th + ln * 7 * t * .9, ph + .5 * t, .004 + .016 * math.sin(t * 2.2)); pts.append(q); nn.append(d)
            tn = pts[-1] - pts[0]; sd = np.cross(tn, d); sd /= np.linalg.norm(sd) + 1e-9; R.add(np.array(pts), sd, .024, lambda i: {'head': 1.}, k + j, rng.random(), np.array(nn), taper=.5, stiff=1.)
    def bun(R, rng):
        k = cap(R, 0, rng=rng, tie=1.15)
        for j in range(60):
            a = rng.uniform(0, TAU); b = rng.uniform(0, TAU); ax = np.array([math.cos(a), math.sin(a) * .8, .5]); ax /= np.linalg.norm(ax); u = np.cross(ax, [0, 0, 1.]); u /= np.linalg.norm(u); w = np.cross(ax, u); c = np.array([0, .108, 1.668]); pts = [c + (u * math.cos(b + t) + w * math.sin(b + t)) * .032 for t in np.linspace(0, 2.6, 9)]
            nn = [(p - c) / .032 for p in pts]; R.add(np.array(pts), np.cross(nn[4], pts[5] - pts[3]) / .02, .020, lambda i: {'head': 1.}, k + j, rng.random(), np.array(nn), taper=.9, stiff=1.)
    for n, f in (('Hair_ponytail', pony), ('Hair_low', low), ('Hair_braid', braid), ('Hair_long', drape(.24)), ('Hair_bob', drape(.075, wave=.002)), ('Hair_short', short), ('Hair_bun', bun)): make(n, f)
    # scalp shell under every style
    def shell(g): head(g); g.d -= .0045
    part('Scalp', shell, (-.13, .14, 1.45, 1.74, .11), .004, 1800, 'rider_scalp', clip=lambda X, F, Z: scalp_clip(X, F, Z))


def scalp_clip(X, F, Z):
    f, z = F + .004, Z - 1.625; r = np.sqrt(X * X + f * f + z * z) + 1e-6; th = np.arccos(np.clip(z / r, -1, 1)); ph = np.abs(np.arctan2(X, f)); lim = .98 + .50 * np.minimum(1, ph / 1.3) + .28 * np.clip((ph - 1.3) / 1.84, 0, 1); return (th - lim) * .09


# ---------------------------------------------------------------- animation
class Human:
    def __init__(s, ob):
        s.ob = ob; s.rest = {b.name: b.matrix_local.to_3x3() for b in ob.data.bones}; s.par = {b.name: b.parent.name if b.parent else None for b in ob.data.bones}; s.order = [b.name for b in ob.data.bones]

    def matrices(s, p):
        """pitch>0 leans forward/flexes; every value is an absolute world lean unless noted."""
        g = p.get; M = lambda pit, yaw=0., rol=0.: Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(rol, 3, 'Y') @ Matrix.Rotation(pit, 3, 'X')
        D = {'root': Matrix.Identity(3)}; hp = g('hips', (0, 0, 0)); D['hips'] = M(*hp)
        a = np.array(hp, float); 
        for n in ('spine', 'chest', 'neck', 'head'): a = a + np.array(g(n, (0, 0, 0)), float); D[n] = M(*a)
        dz, dx = g('dz', 0.), g('dx', 0.)
        for sd, sg in (('L', 1), ('R', -1)):
            ff, fz, fp = g('foot' + sd, (0., 0., 0.))[:3]; splay = g('splay' + sd, 0.) * sg
            h0, k0, a0 = P['hip'][1:], P['kne'][1:], P['ank'][1:]; hy = np.array([hp[0], 0]); 
            hr = np.array([dx, dz]) + P['hips'][1:] + np.array([math.cos(hp[0]) * (h0 - P['hips'][1:])[0] + math.sin(hp[0]) * (h0 - P['hips'][1:])[1], -math.sin(hp[0]) * (h0 - P['hips'][1:])[0] + math.cos(hp[0]) * (h0 - P['hips'][1:])[1]])
            piv = np.array([.105, .02]) if fp > 0 else np.array([-.05, 0.]); q = a0 - piv; c, s_ = math.cos(fp), math.sin(fp); t = piv + np.array([c * q[0] + s_ * q[1], -s_ * q[0] + c * q[1]]) + [ff, fz]
            v = t - hr; l1, l2 = np.linalg.norm(k0 - h0), np.linalg.norm(a0 - k0); d = min(max(np.linalg.norm(v), .15), (l1 + l2) * .9995); b = math.atan2(v[1], v[0]); A = math.acos((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)); th = b + A
            k = hr + l1 * np.array([math.cos(th), math.sin(th)]); e = hr + v / np.linalg.norm(v) * d - k
            ang = lambda w0, w1: -((w1 - w0 + math.pi) % TAU - math.pi)
            pt = ang(math.atan2(*(k0 - h0)[::-1]), th); ps = ang(math.atan2(*(a0 - k0)[::-1]), math.atan2(e[1], e[0]))
            D['thigh' + sd] = M(pt, g('legyaw' + sd, 0.) * sg, -splay); D['shin' + sd] = M(ps, g('legyaw' + sd, 0.) * sg, -splay); D['foot' + sd] = M(fp, g('legyaw' + sd, 0.) * sg); D['toes' + sd] = M(min(fp, 0.) if fp <= 0 else fp * .25, g('legyaw' + sd, 0.) * sg)
            # arms: swing (forward +), out from the body, elbow flex, twist
            sw, out, el, tw = (list(g('arm' + sd, (0., .16, .15, 0.))) + [0.])[:4]; ch = D['chest']; D['clavicle' + sd] = ch @ M(0, 0, -g('shrug' + sd, 0.) * sg)
            down = Matrix.Rotation(sg * (.495 - out), 3, 'Y'); up = Matrix.Rotation(-sw, 3, 'X') @ down
            D['upperarm' + sd] = ch @ Matrix.Rotation(tw * sg, 3, 'Z') @ up; fa = ch @ Matrix.Rotation(tw * sg, 3, 'Z') @ Matrix.Rotation(-sw - el, 3, 'X') @ Matrix.Rotation(sg * (.495 - out * .6), 3, 'Y'); D['forearm' + sd] = fa
            hd = g('hand' + sd, (0., 0.)); D['hand' + sd] = fa @ Matrix.Rotation(-hd[0], 3, 'X'); D['fingers' + sd] = D['hand' + sd] @ Matrix.Rotation(sg * g('grip' + sd, .25), 3, 'Y')
        q = {n: (s.rest[n].inverted() @ (D[s.par[n]].inverted() @ D[n] if s.par[n] else D[n]) @ s.rest[n]).to_quaternion() for n in s.order}
        return q, s.rest['hips'].inverted() @ Vector((g('side', 0.), -dx, dz))

    def bake(s, name, poses):
        import skeleton
        class R: pass
        r = R(); r.order = s.order; r.ob = s.ob; r.matrices = s.matrices; r.a = None
        # reuse the horse baker with the hips as moving bone
        src = skeleton.Rig.bake
        act = bpy.data.actions.new(name); act.use_fake_user = True; N = len(poses); prev = {}; tr = {n: np.zeros((N, 4)) for n in s.order if n != 'root'}; loc = np.zeros((N, 3))
        for i, p in enumerate(poses):
            q, l = s.matrices(p); loc[i] = l
            for n in tr:
                k = q[n]
                if n in prev and prev[n].dot(k) < 0: k = -k
                prev[n] = k; tr[n][i] = k
        from bpy_extras import anim_utils
        s.ob.animation_data_create(); s.ob.animation_data.action = act; slot = act.slots.new('OBJECT', s.ob.name); s.ob.animation_data.action_slot = slot; bag = anim_utils.action_ensure_channelbag_for_slot(act, slot)
        def put(path, arr):
            for c in range(arr.shape[1]):
                fc = bag.fcurves.new(path, index=c); fc.keyframe_points.add(N); co = np.empty(N * 2); co[::2] = np.arange(N); co[1::2] = arr[:, c]; fc.keyframe_points.foreach_set('co', co); fc.update()
        for n, t in tr.items(): s.ob.pose.bones[n].rotation_mode = 'QUATERNION'; put(f'pose.bones["{n}"].rotation_quaternion', t)
        put('pose.bones["hips"].location', loc); act.use_frame_range = True; act.frame_start, act.frame_end = 0, N - 1


def clips():
    from gaits import keys, add, blend, smooth, pulse
    s = lambda p, f=1: math.sin(TAU * f * p); c = lambda p, f=1: math.cos(TAU * f * p); C = {}
    breathe = lambda T: (lambda t: dict(chest=(.012 * s(t / T, 2), 0, 0), head=(-.010 * s(t / T, 2), 0, 0), armL=(0, .006 * s(t / T, 2), 0, 0), armR=(0, .006 * s(t / T, 2), 0, 0)))
    stand = dict(footL=(.03, 0, 0), footR=(-.02, 0, 0), dz=-.012, legyawL=.16, legyawR=.12, spine=(.03, 0, 0), chest=(-.04, 0, 0), armL=(.05, .17, .22), armR=(.02, .17, .26))
    C['idle'] = keys([(0, stand), (2.5, add(stand, dict(side=.018, hips=(0, .03, .03), spine=(0, 0, -.03), head=(0, .12, 0)))), (5, add(stand, dict(side=-.012, hips=(0, -.03, -.02), head=(.03, -.10, 0)))), (7, stand)], breathe(7))
    def loco(stride, duty, lift, bob, lean, armsw, elbow, run):
        out = []
        for i in range(31):
            p = i / 30; q = {}
            for sd, f0 in (('L', 0.), ('R', .5)):
                ph = (p - f0) % 1; sw = stride * duty
                if ph < duty: t = ph / duty; x = sw * (.5 - t); q['foot' + sd] = (x, 0., -.30 * (1 - t / .15) if t < .15 and not run else (1.0 * ((t - .6) / .4) ** 1.5 if t > .6 else 0.))
                else:
                    t = (ph - duty) / (1 - duty); v = -sw * (1 - duty) / duty; h = (2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2); x = -sw / 2 * h[0] + v * h[1] + sw / 2 * h[2] + v * h[3] * .6
                    q['foot' + sd] = (x, lift * math.sin(math.pi * t ** .75) ** 1.2, 1.0 * (1 - smooth(t / .55)) - .30 * smooth((t - .7) / .3) * (0 if run else 1))
            q.update(dz=bob[0] + bob[1] * c(p - bob[2], 2), hips=(lean * .5, .10 * s(p + .25) * (1.4 if run else 1), .035 * s(p)), spine=(lean * .3, -.09 * s(p + .25), -.03 * s(p)), chest=(lean * .2, -.13 * s(p + .25), 0), neck=(-lean * .3, .06 * s(p + .25), 0), head=(-lean * .4, .05 * s(p + .25), 0), side=.016 * s(p),
                     armL=(-armsw * s(p + .25) + .05, .13, elbow + .22 * max(0, -s(p + .25)), .1 if run else 0), armR=(armsw * s(p + .25) + .05, .13, elbow + .22 * max(0, s(p + .25)), .1 if run else 0), gripL=.5 if run else .25, gripR=.5 if run else .25)
            out.append(q)
        return out
    C['walk'] = loco(1.40, .60, .085, (-.030, -.016, .10), .05, .42, .28, False); C['run'] = loco(2.70, .34, .20, (-.060, -.040, .17), .24, .62, 1.35, True)
    # --- mounted clips: legs and hands are placed by IK in game, the clips carry seat, spine and head
    sit = dict(footL=(.10, .36, -.10), footR=(.10, .36, -.10), splayL=.50, splayR=.50, legyawL=.18, legyawR=.18, spine=(.02, 0, 0), chest=(-.03, 0, 0), armL=(.42, .16, 1.02), armR=(.42, .16, 1.02), gripL=1.1, gripR=1.1, handL=(.1, 0), handR=(.1, 0))
    C['ride_idle'] = keys([(0, sit), (3, add(sit, dict(head=(0, .18, 0), chest=(0, .03, 0)))), (6, sit)], breathe(6))
    def ride(fn): return [add(sit, fn(i / 30)) for i in range(31)]
    C['ride_walk'] = ride(lambda p: dict(dx=.014 * s(p, 2), dz=.004 * c(p, 2), side=.010 * s(p), hips=(-.05 * s(p, 2), .03 * s(p), .025 * s(p)), spine=(.04 * s(p, 2), 0, -.02 * s(p)), chest=(.01 * s(p, 2), -.03 * s(p), 0), head=(-.01 * s(p, 2), 0, 0)))
    def post(p):
        u = .5 - .5 * c(p - .03); return dict(dz=.115 * u, dx=.055 * u, hips=(.20 - .10 * u, 0, 0), spine=(.03, 0, 0), chest=(-.05, 0, 0), head=(-.14 + .06 * u, 0, 0), armL=(.02 - .10 * u, 0, -.04 + .13 * u), armR=(.02 - .10 * u, 0, -.04 + .13 * u))
    C['ride_trot'] = ride(post)
    C['ride_canter'] = ride(lambda p: dict(dx=.030 * s(p + .10), dz=.012 + .010 * c(p - .2), hips=(.06 - .13 * s(p + .10), 0, 0), spine=(.02 + .07 * s(p + .12), 0, 0), chest=(.03 * s(p + .16), 0, 0), head=(-.05 + .02 * s(p + .2), 0, 0), armL=(.10 * s(p + .1), 0, -.12 * s(p + .1)), armR=(.10 * s(p + .1), 0, -.12 * s(p + .1))))
    C['ride_gallop'] = ride(lambda p: dict(dz=.115 + .022 * c(p - .3), dx=.02 + .02 * s(p + .1), hips=(.62 + .05 * s(p + .1), 0, 0), spine=(.08, 0, 0), chest=(-.02, 0, 0), neck=(-.18, 0, 0), head=(-.38 - .03 * s(p + .1), 0, 0), armL=(.24 + .10 * s(p + .1), 0, -.30), armR=(.24 + .10 * s(p + .1), 0, -.30)))
    fold = add(sit, dict(dz=.13, dx=.02, hips=(.72, 0, 0), spine=(.08, 0, 0), neck=(-.2, 0, 0), head=(-.45, 0, 0), armL=(.42, 0, -.40), armR=(.42, 0, -.40)))
    C['ride_jump'] = keys([(0, add(sit, dict(dz=.05, hips=(.25, 0, 0), head=(-.15, 0, 0)))), (.25, fold), (.62, fold), (.85, add(sit, dict(dz=.06, hips=(.12, 0, 0), spine=(-.05, 0, 0)))), (1., add(sit, dict(dz=.03, hips=(.12, 0, 0))))])
    C['ride_pat'] = keys([(0, sit), (.4, add(sit, dict(hips=(.22, 0, 0), chest=(.12, .12, 0), armR=(.60, .06, -.72), handR=(-.2, 0), gripR=-.9, head=(.12, 0, 0)))), (.6, add(sit, dict(hips=(.22, 0, 0), chest=(.12, .12, 0), armR=(.72, .06, -.70), gripR=-.9, head=(.12, 0, 0)))), (.8, add(sit, dict(hips=(.22, 0, 0), chest=(.12, .12, 0), armR=(.58, .06, -.72), gripR=-.9, head=(.12, 0, 0)))), (1.0, add(sit, dict(hips=(.22, 0, 0), chest=(.12, .12, 0), armR=(.72, .06, -.70), gripR=-.9, head=(.12, 0, 0)))), (1.5, sit)])
    # mount from the near side: foot in stirrup, spring, leg over, sit (root sits at the saddle; the game slides it in)
    C['mount'] = keys([(0, add(stand, dict())), (.35, add(stand, dict(footL=(.22, .55, -.2), armL=(1.5, .1, .1), armR=(1.4, .1, .3), hips=(.10, 0, 0)))), (.8, dict(dz=.35, footL=(.12, .55, .1), footR=(-.05, .30, .5), hips=(.35, 0, 0), armL=(1.0, .1, .5), armR=(1.0, .1, .5), head=(-.2, 0, 0))), (1.15, dict(dz=.30, footL=(.05, .42, 0), footR=(-.45, .85, .8), splayR=.7, hips=(.55, 0, 0), armL=(.8, .1, .6), armR=(.8, .1, .6), head=(-.3, 0, 0))), (1.6, add(sit, dict(dz=.06, hips=(.15, 0, 0)))), (1.9, sit)])
    C['dismount'] = keys([(0, sit), (.4, dict(dz=.25, footL=(.05, .42, 0), footR=(-.45, .85, .8), splayR=.7, hips=(.55, 0, 0), armL=(.8, .1, .6), armR=(.8, .1, .6), head=(-.3, 0, 0))), (.8, dict(dz=.10, footL=(0, .1, .4), footR=(0, .1, .4), hips=(.15, 0, 0), armL=(1.2, .1, .5), armR=(1.2, .1, .5))), (1.1, dict(dz=-.20, footL=(.02, 0, 0), footR=(-.02, 0, 0), hips=(.30, 0, 0), armL=(.8, .1, .5), armR=(.8, .1, .5))), (1.5, stand)])
    # --- care
    br = lambda a, z: add(stand, dict(armR=(1.25 + z, .02 + a, .10, .15), handR=(0, 0), gripR=.9, armL=(.9, .0, .5), hips=(.06, 0, 0), chest=(.05, .18 * a * 3, 0), head=(-.02, 0, 0)))
    C['brush'] = keys([(0, br(0, .15)), (.45, br(.35, .0)), (.75, br(.40, -.15)), (1.2, br(0, .15))])
    C['feed'] = keys([(0, stand), (.5, add(stand, dict(armR=(1.05, -.05, .25), gripR=-.25, handR=(-.35, 0), chest=(.06, .06, 0)))), (1.9, add(stand, dict(armR=(1.08, -.05, .22), gripR=-.25, handR=(-.35, 0), chest=(.06, .06, 0)))), (2.4, stand)])
    pick = dict(dz=-.34, dx=-.04, footL=(.18, 0, 0), footR=(-.20, 0, .55), hips=(.62, 0, 0), spine=(.25, 0, 0), chest=(.12, 0, 0), head=(.05, 0, 0), armL=(.95, .05, .55), armR=(1.0, .05, .75), gripL=.9, gripR=1.)
    C['pick_hoof'] = keys([(0, pick), (.4, add(pick, dict(armR=(-.12, 0, .22)))), (.8, pick)])
    C['pat'] = keys([(0, stand), (.4, add(stand, dict(armR=(1.35, 0, .1, .1), gripR=-.3, chest=(.05, .1, 0)))), (.8, add(stand, dict(armR=(1.15, .1, .18, .1), gripR=-.3, chest=(.05, .1, 0)))), (1.2, add(stand, dict(armR=(1.35, 0, .1, .1), gripR=-.3, chest=(.05, .1, 0)))), (1.6, stand)])
    C['wave'] = keys([(0, stand), (.4, add(stand, dict(armR=(.35, 1.75, 1.0), gripR=-.3))), (.65, add(stand, dict(armR=(.35, 1.95, .75), gripR=-.3))), (.9, add(stand, dict(armR=(.35, 1.75, 1.05), gripR=-.3))), (1.15, add(stand, dict(armR=(.35, 1.95, .75), gripR=-.3))), (1.7, stand)])
    C['talk'] = keys([(0, stand), (.7, add(stand, dict(armR=(.35, .12, 1.05), gripR=-.2, head=(.05, .06, .04)))), (1.4, add(stand, dict(armR=(.28, .22, .85), armL=(.30, .10, .95), gripL=-.2, gripR=-.2, head=(-.04, -.05, 0)))), (2.2, add(stand, dict(armL=(.2, .1, .7), head=(.05, 0, -.04)))), (3., stand)], breathe(3))
    C['cheer'] = keys([(0, stand), (.35, add(stand, dict(armL=(.2, 2.3, .5), armR=(.2, 2.3, .5), dz=.03, head=(-.15, 0, 0), gripL=.9, gripR=.9))), (.7, add(stand, dict(armL=(.2, 2.1, .9), armR=(.2, 2.1, .9), dz=-.03, gripL=.9, gripR=.9))), (1.05, add(stand, dict(armL=(.2, 2.3, .5), armR=(.2, 2.3, .5), dz=.03, head=(-.15, 0, 0), gripL=.9, gripR=.9))), (1.6, stand)])
    return C


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30
    ARM = armature(); geometry(); hairdos(); H = Human(ARM)
    CL = clips(); [H.bake(n, p) for n, p in CL.items()]
    ARM.animation_data.action = None
    for pb in ARM.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    print('[ok]', {o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'}, len(CL))
    if 'preview' in argv:
        S = os.environ['SW']; cam = studio.setup(res=(420, 620)); ps = []
        import json
        show = lambda names: [setattr(o, 'hide_render', o.type == 'MESH' and o.name not in names) for o in bpy.data.objects]
        A = ['Head', 'Eyes', 'Scalp', 'Hands', 'Forearms', 'Polo', 'Breeches', 'TallBoots', 'Hair_ponytail']; B = ['Head', 'Eyes', 'Scalp', 'Gloves', 'Jacket', 'Breeches', 'TallBoots', 'Helmet', 'Strap', 'Hair_low']; D = ['Head', 'Eyes', 'Scalp', 'Hands', 'Jumper', 'Jeans', 'ShortBoots', 'Vest', 'Hair_short']
        def pose(n, i):
            act = bpy.data.actions[n]; ARM.animation_data.action = act; ARM.animation_data.action_slot = act.slots[0]; bpy.context.scene.frame_set(i)
        for k, (set_, cl, fr, az, tgt, dist, lens) in enumerate([(A, None, 0, 25, (0, 0, .87), 4.6, 70), (B, None, 0, 25, (0, 0, .87), 4.6, 70), (D, None, 0, 160, (0, 0, .87), 4.6, 70), (A, None, 0, 25, (0, 0, 1.58), 1.3, 90), (B, None, 0, 70, (0, 0, 1.58), 1.3, 90), (A, None, 0, 0, (0, 0, 1.58), 1.3, 90),
                                                        (A, 'idle', 0, 25, (0, 0, .87), 4.6, 70), (A, 'walk', 4, 90, (0, 0, .87), 4.6, 70), (A, 'run', 8, 90, (0, 0, .87), 4.6, 70), (B, 'ride_trot', 14, 90, (0, 0, .87), 4.6, 70), (B, 'ride_gallop', 4, 90, (0, 0, .87), 4.6, 70), (A, 'pick_hoof', 4, 60, (0, 0, .87), 4.6, 70)]):
            show(set_)
            if cl: pose(cl, fr)
            p = f'{S}/ri_{k}.png'; studio.shot(cam, p, tgt, az, 4, dist, lens); ps.append(p)
        studio.sheet(ps, f'{S}/rider.png', 6); show([o.name for o in bpy.data.objects]); [setattr(o, 'hide_render', False) for o in bpy.data.objects]
        ARM.animation_data.action = None
    if 'noexport' not in argv:
        [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type in ('LIGHT', 'CAMERA')]
        out = os.path.join(ROOT, 'assets', 'models', 'characters'); os.makedirs(out, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'rider.blend'), compress=True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'rider.glb'), export_format='GLB', export_image_format='NONE', export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=False, export_optimize_animation_size=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
