"""Builds one breed end to end: sculpt -> quad retopology -> skin -> hair -> tack -> clips -> .blend + .glb
Usage: blender -b -P blender/horses/build_horse.py -- <breed> [preview]"""
import sys, os, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, 'blender', 'common')]
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import anatomy, skeleton, gaits, hair, tack, studio

T0 = time.time()
def log(*x): print(f'[{time.time()-T0:6.1f}s]', *x, flush=True)

sstep = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def smooth_mesh(v, q, w, it):
    n = len(v); e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    deg = np.bincount(e[:, 0], minlength=n)[:, None]
    for i in range(it):
        m = np.stack([np.bincount(e[:, 0], v[e[:, 1], c], n) for c in range(3)], 1) / deg
        v = v + (m - v) * w[:, None] * (.6 if i % 2 == 0 else -.0)
    return v


def retopo(a, hv, hq, tris):
    """Adaptive, mirror-symmetric reduction: detail stays around eyes, nostrils and joints. Returns verts, faces, sculpt normals."""
    hi = studio.new_mesh('hi', hv, hq)
    no = np.empty(len(hv) * 3); hi.data.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
    if (no * (hv - hv.mean(0))).sum() < 0: no = -no
    vg = hi.vertex_groups.new(name='keep')
    t = ((-hv[:, 1] - a.poll[0]) * a.hd[0] + (hv[:, 2] - a.poll[1]) * a.hd[1]) / a.hl
    head = (t > .05) & (-hv[:, 1] > a.poll[0] - .05) & (hv[:, 2] > a.leg_top + .2)
    vg.add([int(i) for i in np.nonzero(head)[0]], .75, 'REPLACE'); vg.add([int(i) for i in np.nonzero(~head)[0]], .25, 'REPLACE')
    m = hi.modifiers.new('d', 'DECIMATE'); m.ratio = tris / (2 * len(hq)); m.use_symmetry = True; m.symmetry_axis = 'X'
    m.vertex_group = 'keep'; m.invert_vertex_group = True; m.vertex_group_factor = 1.
    bpy.context.view_layer.objects.active = hi; hi.select_set(True); bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.tris_convert_to_quads(face_threshold=.6, shape_threshold=.6); bpy.ops.object.mode_set(mode='OBJECT')
    lv = np.empty(len(hi.data.vertices) * 3); hi.data.vertices.foreach_get('co', lv); lv = lv.reshape(-1, 3)
    polys = [tuple(p.vertices) for p in hi.data.polygons]
    bpy.data.objects.remove(hi)
    kd = KDTree(len(hv))
    for i, q in enumerate(hv): kd.insert(q, i)
    kd.balance()
    ln = np.array([no[kd.find(q)[1]] for q in lv])
    log('retopo', len(lv), 'verts', len(polys), 'faces')
    return lv, polys, ln


def ear(a, sg, nu=14, nv=16):
    """Closed, cupped ear with an inner surface; returns verts (blender space), faces, inner mask."""
    b0, b1 = skeleton.ear_axis(a); ax = b1 - b0; L = np.linalg.norm(ax); ax /= L
    fw = np.array([.55, *(a.hd * .55 + a.hn * .2)]); fw -= ax * (fw @ ax); fw /= np.linalg.norm(fw)
    sd = np.cross(ax, fw)
    V, F, I = [], [], []
    for layer in (0, 1):
        for j in range(nv):
            t = j / (nv - 1)
            w = .034 * a.p['head'] * (math.sin(math.pi * (t * .70 + .20)) ** .8) * (1 - t ** 3.2) ** .7 + .0012
            open_ = 2.35 * (1 - .28 * t) if t > .12 else 2.95
            c = b0 + ax * (L * (t * 1.02 - .06)) + sd * 0 - fw * .006 * math.sin(t * math.pi) + fw * .020 * t * t
            for i in range(nu):
                th = (i / (nu - 1) - .5) * 2 * open_
                r = w * (1 if layer == 0 else .84)
                p = c + (-fw * math.cos(th) + sd * math.sin(th) * .88) * r + (ax * .003 if layer else 0)
                V.append(p); I.append(layer)
    idx = lambda l, j, i: l * nu * nv + j * nu + i
    for l in (0, 1):
        for j in range(nv - 1):
            for i in range(nu - 1):
                q = (idx(l, j, i), idx(l, j, i + 1), idx(l, j + 1, i + 1), idx(l, j + 1, i)); F.append(q if l == 0 else q[::-1])
    for j in range(nv - 1):
        F.append((idx(0, j, 0), idx(0, j + 1, 0), idx(1, j + 1, 0), idx(1, j, 0))); F.append((idx(0, j + 1, nu - 1), idx(0, j, nu - 1), idx(1, j, nu - 1), idx(1, j + 1, nu - 1)))
    for i in range(nu - 1): F.append((idx(0, nv - 1, i), idx(0, nv - 1, i + 1), idx(1, nv - 1, i + 1), idx(1, nv - 1, i)))
    V = np.array(V); V[:, 0] *= sg
    if sg < 0: F = [f[::-1] for f in F]
    V = np.stack([V[:, 0], -V[:, 1], V[:, 2]], 1)
    return V, F, np.array(I)


def rest_attributes(ob, a, extra=None):
    """UVMap = side projection in metres, UV2 = (lateral, region id); colour = (AO, points, skin, inner-ear/dark)."""
    me = ob.data; n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    f, z, x = -co[:, 1], co[:, 2], co[:, 0]
    u1 = me.uv_layers.new(name='UVMap'); u1.data.foreach_set('uv', np.stack([f, z], 1)[li].ravel())
    u2 = me.uv_layers.new(name='UVRest'); u2.data.foreach_set('uv', np.stack([x, np.zeros(n)], 1)[li].ravel())
    return co, f, z, x, li


def set_color(me, arr):
    c = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', arr.astype(np.float32).ravel())
    me.color_attributes.active_color = c


def ambient(co, no, bvh, rays=40):
    rng = np.random.default_rng(3); d = rng.normal(size=(rays, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    out = np.ones(len(co))
    for i in range(len(co)):
        h = d * np.sign(d @ no[i])[:, None]; w = h @ no[i]; o = Vector(co[i] + no[i] * .006); occ = 0.
        for k in range(rays):
            hit = bvh.ray_cast(o, Vector(h[k]), .5)
            if hit[0] is not None: occ += w[k] * (1 - .6 * hit[3] / .5)
        out[i] = 1 - occ / w.sum()
    return out


def material(name, col, rough=.6):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    return m


def weights_from_segments(co, rig, names, sig, H):
    """Fallback/explicit skin: softmax of distance to bone segments."""
    D = []
    for n in names:
        _, h, t = rig.lay[n]; h, t = [np.array((q[0], -q[1], q[2])) * H for q in (h, t)]
        ab = t - h; u = np.clip(((co - h) @ ab) / (ab @ ab), 0, 1); D.append(np.linalg.norm(co - h - u[:, None] * ab, axis=1))
    D = np.array(D).T; w = np.exp(-(D - D.min(1, keepdims=True)) / sig); return w / w.sum(1, keepdims=True)


def skin(ob, arm, W, names):
    for j, n in enumerate(names):
        vg = ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)
        for i in np.nonzero(W[:, j] > .004)[0]: vg.add([int(i)], float(W[i, j]), 'REPLACE')
    ob.parent = arm; m = ob.modifiers.new('Armature', 'ARMATURE'); m.object = arm


def body_weights(co, rig, polys, a, H):
    """Region-gated distance weights, relaxed over the surface."""
    lay = rig.lay; names = [n for n in rig.order if n not in ('root', 'body') and not n.startswith(('ear', 'tail'))]
    f, z, x = -co[:, 1] / H, co[:, 2] / H, co[:, 0] / H
    D = np.full((len(co), len(names)), 9.)
    rad = dict(chest=.20, loin=.20, pelvis=.17, neck1=.16, neck2=.13, neck3=.11, neck4=.10, head=.08, jaw=.05)
    q = np.stack([x, f, z], 1)
    for j, n in enumerate(names):
        h, t = lay[n][1], lay[n][2]
        if n in ('chest', 'loin', 'pelvis'): h, t = h * [1, 1, 1] - [0, 0, .14], t - [0, 0, .14]
        ab = t - h; u = np.clip(((q - h) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(q - h - u[:, None] * ab, axis=1)
        r = rad.get(n, dict(scapula=.10, humerus=.09, femur=.12, tibia=.07, forearm=.06).get(n[:-1], .035))
        d = d - r
        if n[-1] in 'LR':
            s = 1 if n[-1] == 'L' else -1
            d = d + np.clip(-x * s + .015, 0, None) * 12
            if n[:-1] in ('scapula', 'humerus', 'femur'): d = d + .035
            if n[:-1] == 'humerus': d = d + np.clip(z - lay[n][1][2] - .05, 0, None) * 1.2
            if n[:-1] == 'femur': d = d + np.clip(z - lay[n][1][2] - .02, 0, None) * 2.0
        if n.startswith('neck'):
            ax = lay[n][2] - lay[n][1]; ax = ax / np.linalg.norm(ax); d = d + np.clip(-((q - lay[n][1]) @ ax) - .02, 0, None) * 1.8
        if n == 'jaw':
            v = (f - a.poll[0]) * a.hn[0] + (z - a.poll[1]) * a.hn[1]; tt = ((f - a.poll[0]) * a.hd[0] + (z - a.poll[1]) * a.hd[1]) / a.hl
            line = np.interp(tt, [.2, .5, .8, .86, .93, 1.02], [-.075, -.055, -.026, -.031, -.034, -.035]) * a.p['head']
            d = np.where((v < line) & (tt > .28) & (z > a.leg_top + .2) & (f > a.poll[0]), -.05, 9.)
        D[:, j] = d
    # legs below the trunk belong only to leg bones
    low = z < a.leg_top - .16
    for j, n in enumerate(names):
        if n in rad or n[:-1] in ('scapula',): D[low, j] = 9
        if n in ('chest', 'loin', 'pelvis', 'neck1'): D[z > a.poll[1] - .12, j] = 9
        if n[:-1] in ('scapula', 'humerus', 'forearm') or n[-2:-1] == 'F': D[:, j] += np.clip(.22 - f, 0, None) * 1.3
        if n[:-1] in ('femur', 'tibia') or n[-2:-1] == 'H': D[:, j] += np.clip(f + .30, 0, None) * 1.3
    sig = (.014 + .062 * sstep(z, a.leg_top - .30, a.leg_top + .08))[:, None]
    W = np.exp(-np.clip(D - D.min(1, keepdims=True), 0, 5) / sig); W /= W.sum(1, keepdims=True)
    e = np.array([(p[i], p[(i + 1) % len(p)]) for p in polys for i in range(len(p))]); e = np.concatenate([e, e[:, ::-1]])
    deg = np.bincount(e[:, 0], minlength=len(co))[:, None]; up = np.clip((z - .45) * 2.2, .25, 1)[:, None]
    jawmask = W[:, names.index('jaw')] > .5
    for it in range(46):
        M = np.stack([np.bincount(e[:, 0], W[e[:, 1], c], len(co)) for c in range(W.shape[1])], 1) / deg
        lam = .5 * up * np.where((z > a.poll[1] - .75 * a.hl) & (f > a.poll[0] - .02), (it < 2), 1)[:, None] * np.where(z < .5 * a.p['leg'], it < 4, 1)[:, None]
        W = W + (M - W) * lam
    # rigid hooves
    for s, sg in (('L', 1), ('R', -1)):
        for k, c in (('F', a.fcor), ('H', a.hcor)):
            m = (z < c[1] + .004 - (f - c[0]) * .10) & (x * sg > 0) & ((f > 0) == (k == 'F'))
            W[m] = 0; W[m, names.index(f'hoof{k}{s}')] = 1
    # keep the strongest four
    o = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, o, 0, 1); W[W < .02] = 0; W /= W.sum(1, keepdims=True)
    return W, names


def build(breed, tris=34000):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    a = anatomy.Anatomy(breed); H = a.p['H']
    g = anatomy.sculpt(a, .005); hv, hq = g.mesh(); hv = hv.astype(float); hq = hq.astype(int)
    f, z = -hv[:, 1], hv[:, 2]
    t = ((f - a.poll[0]) * a.hd[0] + (z - a.poll[1]) * a.hd[1]) / a.hl
    w = 1 - sstep(t, .0, .15) * (z > a.leg_top + .1) * .97; w[z < .12] *= .1
    hv = smooth_mesh(hv, hq, w, 24)
    log(breed, 'sculpt', len(hv))
    lv, polys, ln = retopo(a, hv, hq, tris)
    nb = len(lv)
    V, F = [lv * H], list(polys); ear_tag = []; off = nb
    for sg in (1, -1):
        ev, ef, ei = ear(a, sg); V.append(ev * H); F += [tuple(i + off for i in q) for q in ef]; off += len(ev); ear_tag.append(ei)
    V = np.concatenate(V)
    body = studio.new_mesh('Body', V, F)
    arm = skeleton.build_armature(a, 'HorseRig'); rig = skeleton.Rig(a, arm)
    # normals must face outward
    bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(body.data); bm.free()
    co, f, z, x, li = rest_attributes(body, a)
    no = np.empty(len(co) * 3); body.data.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
    no[:nb] = ln
    body.data.normals_split_custom_set_from_vertices([tuple(q) for q in no.tolist()])
    bvh = BVHTree.FromPolygons([tuple(q) for q in co.tolist()], [tuple(q) for q in F])
    ao = ambient(co, no, bvh); log('ao')
    fs, zs, xs = f / H, z / H, np.abs(x) / H
    fore = fs > 0; kn, hk = a.knee[1], a.hock[1]
    pts = np.where(fore, 1 - sstep(zs, kn - .03, kn + .20), 1 - sstep(zs, hk - .02, hk + .20)) * (zs < a.leg_top)
    ht = ((fs - a.poll[0]) * a.hd[0] + (zs - a.poll[1]) * a.hd[1]) / a.hl
    ishead = (zs > a.leg_top + .15) & (fs > a.poll[0] - .02)
    muz = sstep(ht, .66, .93) * ishead
    inner = np.zeros(len(co)); inner[nb:] = np.concatenate(ear_tag)
    eardark = np.zeros(len(co)); evz = np.concatenate([np.repeat(np.linspace(0, 1, 16), 14)] * 2 + [np.repeat(np.linspace(0, 1, 16), 14)] * 2); eardark[nb:] = sstep(evz, .45, 1.)
    eyed = np.linalg.norm(np.stack([xs - a.eye[0], fs - a.eye[1], zs - a.eye[2]], 1), axis=1)
    ez = (1 - sstep(eyed, .022, .050)) * ishead
    nos = np.array(a.headpt(.88, .015)); nd = np.linalg.norm(np.stack([(xs - .058 * a.p['muzzle']) * 1.2, fs - nos[0], zs - nos[1]], 1), axis=1)
    nostril = (1 - sstep(nd, .010, .032)) * ishead
    hoofm = np.zeros(len(co), bool)
    for m_, c in ((fore, a.fcor), (~fore, a.hcor)): hoofm |= m_ & (zs < c[1] - .002 - (fs - c[0]) * .10)
    set_color(body.data, np.stack([np.clip(ao, 0, 1), np.clip(np.maximum.reduce([pts, muz * .9, eardark * .8]), 0, 1), np.clip(np.maximum.reduce([muz * .55 * (ht > .7), nostril, ez * .9]), 0, 1), 1 - .9 * inner], 1))
    # region id in UVRest.y: 0 coat, 1 hoof, 2 inner ear
    reg = np.where(hoofm, 1., np.where(inner > .5, 2., 0.)); uv = body.data.uv_layers['UVRest']; uv.data.foreach_set('uv', np.stack([x, reg], 1)[li].ravel())
    body.data.materials.append(material('horse_coat', (.30, .13, .06)))
    W, names = body_weights(co[:nb], rig, polys, a, H)
    names2 = names + ['earL', 'earR', ]
    W2 = np.zeros((len(co), len(names2))); W2[:nb, :len(names)] = W
    ne = (len(co) - nb) // 2
    for i, sd in enumerate('LR'):
        s = slice(nb + i * ne, nb + (i + 1) * ne); wv = sstep(np.tile(np.repeat(np.linspace(0, 1, 16), 14), 2), .02, .25)
        W2[s, names2.index('ear' + sd)] = wv; W2[s, names2.index('head')] = 1 - wv
    skin(body, arm, W2, names2); log('skin')
    # eyes
    ev, ef, euv = [], [], []
    for sg in (1, -1):
        c = np.array([sg * (a.eye[0] - .0035), -a.eye[1], a.eye[2]]) * H; r = a.eye_r * H
        ax = np.array([sg, -.16 * a.hd[0] - .10 * a.hn[0], .06]); ax /= np.linalg.norm(ax)
        u = np.array([0, -a.hd[0], a.hd[1]]); u -= ax * (u @ ax); u /= np.linalg.norm(u); vv = np.cross(ax, u)
        o = len(ev); nr, ns = 12, 24
        for i in range(nr + 1):
            th = i / nr * math.pi * .62
            for j in range(ns):
                ph = TAU * j / ns; d = ax * math.cos(th) * (1.04 if i == 0 else 1) + (u * math.cos(ph) + vv * math.sin(ph)) * math.sin(th)
                ev.append(c + d * r); euv.append((.5 + .5 * i / nr * math.cos(ph), .5 + .5 * i / nr * math.sin(ph)))
        for i in range(nr):
            for j in range(ns):
                q = (o + i * ns + j, o + i * ns + (j + 1) % ns, o + (i + 1) * ns + (j + 1) % ns, o + (i + 1) * ns + j)
                ef.append(q[::-1] if sg < 0 else q)
    eye = studio.new_mesh('Eyes', ev, ef)
    bm = bmesh.new(); bm.from_mesh(eye.data)
    uvl = bm.loops.layers.uv.new('UVMap'); bm.verts.ensure_lookup_table()
    for fc in bm.faces:
        for lp in fc.loops: lp[uvl].uv = euv[lp.vert.index]
    bm.to_mesh(eye.data); bm.free()
    fix_out(eye, a.eye, H)
    eye.data.materials.append(material('horse_eye', (.03, .015, .01), .08))
    skin(eye, arm, np.ones((len(ev), 1)), ['head'])
    bvh_low = BVHTree.FromPolygons([tuple(q) for q in co[:nb].tolist()], [tuple(q) for q in polys])
    ctx = dict(a=a, rig=rig, arm=arm, H=H, bvh=bvh_low, co=co[:nb], W=W, names=names, material=material, skin=skin, set_color=set_color, no=no[:nb])
    hair.build(ctx); log('hair')
    tack.build(ctx); log('tack')
    for n, poses in gaits.clips(rig).items():
        rig.bake(n, poses)
    arm.animation_data.action = None
    for pb in arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    log('clips', len(bpy.data.actions))
    return a, arm, rig, ctx

TAU = math.tau

def fix_out(eye, c, H):
    me = eye.data
    for p in me.polygons:
        s = 1 if p.center.x > 0 else -1
        ctr = Vector((s * (c[0] - .0035) * H, -c[1] * H, c[2] * H))
        if p.normal.dot(p.center - ctr) < 0: p.flip()
    me.update()


def write_info(breed, a, ctx):
    import json
    H = a.p['H']; k = a.leg_top / .93
    info = dict(height=round(float(1.575 * H + a.lift * H), 3), scale=H, strides={g: round(float(v[0] * k * H), 4) for g, v in gaits.GAITS.items()}, back_stride=round(float(.95 * k * H), 4),
                markers=ctx['markers'], feather=a.p['feather'], bones={})
    for n in ('chest', 'head', 'neck2', 'pelvis', 'hoofFL', 'hoofFR', 'hoofHL', 'hoofHR'):
        h = ctx['rig'].lay[n][1] * H; info['bones'][n] = [round(float(q), 4) for q in (h[0], h[2], h[1])]
    json.dump(info, open(os.path.join(ROOT, 'assets', 'models', 'horses', f'{breed}.json'), 'w'), indent=1)


def export(breed, arm):
    out = os.path.join(ROOT, 'assets', 'models', 'horses'); os.makedirs(out, exist_ok=True)
    src = os.path.join(HERE, f'{breed}.blend')
    bpy.ops.wm.save_as_mainfile(filepath=src, compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f'{breed}.glb'), export_format='GLB', export_image_format='NONE', export_animations=True,
                              export_animation_mode='ACTIONS', export_force_sampling=False, export_optimize_animation_size=False, export_def_bones=False,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True, export_apply=False, export_tangents=False)
    if os.path.exists(src + '1'): os.remove(src + '1')


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    a, arm, rig, ctx = build(argv[0])
    if 'preview' in argv:
        import preview; preview.run(argv, a, arm, rig)
    if 'noexport' not in argv:
        export(argv[0], arm); write_info(argv[0], a, ctx); log('exported')
