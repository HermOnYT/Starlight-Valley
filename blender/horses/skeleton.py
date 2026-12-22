"""Horse skeleton layout plus a pose solver that turns hoof targets and trunk motion into bone rotations."""
import bpy, math
import numpy as np
from mathutils import Matrix, Quaternion, Vector

LEGS = ('FL', 'FR', 'HL', 'HR')


def bone_layout(a):
    """name -> (parent, head, tail) in unscaled sculpt space (x, f, z). +x is the horse's left... Blender x with -y forward: left = +x."""
    P = a.pt
    v = lambda q, x=0.: np.array([x, q[0], q[1]], float)
    b = {'root': (None, (0, 0, 0), (0, .25, 0)),
         'body': ('root', v(P(.0, 1.36)), v(P(.12, 1.36))),
         'chest': ('body', v(P(.02, 1.36)), v(P(.38, 1.34))),
         'loin': ('body', v(P(-.02, 1.37)), v(P(-.32, 1.39))),
         'pelvis': ('loin', v(P(-.32, 1.39)), v(P(-.66, 1.34)))}
    # neck: resample the neck curve below the crest
    nk = np.array(a.neck); T = np.r_[0, np.cumsum(np.hypot(*np.diff(nk, axis=0).T))]; T /= T[-1]
    q = [np.array([np.interp(t, T, nk[:, i]) for i in (0, 1)]) for t in (.12, .36, .59, .81, .985)]
    par = 'chest'
    for i in range(4):
        b[f'neck{i+1}'] = (par, v(q[i]), v(q[i + 1])); par = f'neck{i+1}'
    b['head'] = ('neck4', v(q[4]), v(a.headpt(.98)))
    b['jaw'] = ('head', v(a.headpt(.24, -.05)), v(a.headpt(.93, -.055)))
    e0, e1 = ear_axis(a)
    for s, sg in (('L', 1), ('R', -1)):
        m = np.array([sg, 1, 1])
        b['ear' + s] = ('head', e0 * m, e1 * m)
        b['scapula' + s] = ('chest', v(a.scap_top[:2], sg * a.scap_top[2]), v(a.shoulder[:2], sg * a.shoulder[2]))
        chain = [a.shoulder, a.elbow, a.knee, a.ffet, a.fcor, a.fcor + [.075 * a.p['hoof'], -a.fcor[1], 0]]
        for (n, p), i in zip((('humerus', 'scapula'), ('forearm', 'humerus'), ('cannonF', 'forearm'), ('pasternF', 'cannonF'), ('hoofF', 'pasternF')), range(5)):
            b[n + s] = (p + s, v(chain[i][:2], sg * chain[i][2]), v(chain[i + 1][:2], sg * chain[i + 1][2]))
        chain = [a.hip, a.stifle, a.hock, a.hfet, a.hcor, a.hcor + [.075 * a.p['hoof'], -a.hcor[1], 0]]
        for (n, p), i in zip((('femur', 'pelvis'), ('tibia', 'femur'), ('cannonH', 'tibia'), ('pasternH', 'cannonH'), ('hoofH', 'pasternH')), range(5)):
            pn = p if p == 'pelvis' else p + s
            b[n + s] = (pn, v(chain[i][:2], sg * chain[i][2]), v(chain[i + 1][:2], sg * chain[i + 1][2]))
    t = tail_curve(a); par = 'pelvis'
    for i in range(6):
        b[f'tail{i+1}'] = (par, v(t[i]), v(t[i + 1])); par = f'tail{i+1}'
    return b


def tail_curve(a):
    p = a.p
    d = a.pt(-.755, 1.395 + .01 * p['tail_set'] - .045 * p['croup'])
    z_end = max(.16, 1.42 - 1.02 * p['tail_len'])
    ts = p['tail_set']
    pts = [d, d + [-.075, -.02 + .03 * ts], d + [-.125 - .02 * ts, -.13 + .04 * ts]]
    x, z = pts[-1]
    for i in range(1, 5):
        t = i / 4
        pts.append(np.array([x - .015 + .03 * t * t - .03 * math.sin(t * 3), z + (z_end - z) * t]))
    return pts


def ear_axis(a):
    k = a.p['head']
    b0 = np.array([.052 * k, *a.headpt(.055, .052)])
    up = a.hn * .96 - a.hd * .28
    return b0, b0 + np.array([.032 * k, *(up * .155 * k)])


def build_armature(a, name):
    H = a.p['H']
    arm = bpy.data.armatures.new(name); ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    for n, (p, h, t) in bone_layout(a).items():
        e = arm.edit_bones.new(n)
        e.head = (h[0] * H, -h[1] * H, h[2] * H); e.tail = (t[0] * H, -t[1] * H, t[2] * H)
        e.align_roll((1, 0, 0))
        e.use_deform = n not in ('root', 'body')
        if p: e.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    return ob


def R(t):
    c, s = math.cos(t), math.sin(t)
    return np.array([[c, -s], [s, c]])


class Rig:
    """Pose solver in unscaled sculpt space. Angles are radians, positive = nose/toe up (counter-clockwise with f to the right)."""

    def __init__(s, a, ob):
        s.a, s.ob = a, ob
        s.lay = bone_layout(a)
        s.rest = {b.name: b.matrix_local.to_3x3() for b in ob.data.bones}
        s.order = [b.name for b in ob.data.bones]
        s.par = {b.name: b.parent.name if b.parent else None for b in ob.data.bones}

    def j(s, n):
        return np.array(s.lay[n][1][1:], float)

    def solve(s, p):
        """p: dict of pose controls -> {bone: (3x3 world delta)}, body offset."""
        g = p.get
        ang, yaw, roll = {}, {}, {}
        c = s.j('body'); off = np.array([g('dx', 0.), g('dz', 0.)])
        th = g('pitch', 0.); lo = th + g('loin', 0.) * .5; pe = th + g('loin', 0.)
        ang.update(body=th, chest=th + g('chest', 0.), loin=lo, pelvis=pe)
        at = lambda q, t, piv, piv_new: piv_new + R(t) @ (q - piv)
        chest0 = at(s.j('chest'), th, c, c + off)
        loin0 = at(s.j('loin'), th, c, c + off)
        pel0 = at(s.j('pelvis'), lo, s.j('loin'), loin0)
        C = lambda q: at(q, ang['chest'], s.j('chest'), chest0)
        PV = lambda q: at(q, pe, s.j('pelvis'), pel0)
        t = ang['chest']; w = g('neck_yaw', (0, 0, 0, 0)); acc = 0.
        for i, d in enumerate(g('neck', (0, 0, 0, 0))):
            t += d; acc += w[i]; ang[f'neck{i+1}'] = t; yaw[f'neck{i+1}'] = acc
        ang['head'] = t + g('head', 0.); yaw['head'] = acc + g('head_yaw', 0.); roll['head'] = g('head_roll', 0.)
        ang['jaw'] = ang['head'] - g('jaw', 0.); yaw['jaw'] = yaw['head']; roll['jaw'] = roll['head']
        for i, sd in enumerate('LR'):
            ang['ear' + sd] = ang['head'] + g('ear_pitch', (0, 0))[i]; yaw['ear' + sd] = yaw['head'] + g('ear_yaw', (0, 0))[i]; roll['ear' + sd] = roll['head']
        t = pe; y = 0.; tp, ty = g('tail', (0,) * 6), g('tail_yaw', (0,) * 6)
        for i in range(6):
            t += tp[i]; y += ty[i]; ang[f'tail{i+1}'] = t; yaw[f'tail{i+1}'] = y
        for leg in LEGS:
            fore = leg[0] == 'F'; sd = leg[1]; k = 'F' if fore else 'H'
            foot, lift, hp, pp = g(leg, (0., 0., 0., 0.))[:4]        # hoof offset f, z, hoof pitch, pastern extra flex
            cor = s.j('hoof' + k + sd); base = np.array([cor[0] + .02, 0.])
            fet0 = s.j('pastern' + k + sd)
            piv = base + [.055 * s.a.p['hoof'], 0] if hp < 0 else base - [.045, 0]  # roll over the toe or land on the heel
            ncor = piv + [foot, lift] + R(hp) @ (cor - piv)
            past = hp * .55 + pp
            fet = ncor + R(past) @ (fet0 - cor)
            ang['hoof' + k + sd], ang['pastern' + k + sd] = hp, past
            if fore:
                s.fore(ang, sd, C, fet, g('fold' + sd, 0.))
            else:
                s.hind(ang, sd, PV, fet)
            r_ = g('splay', {}).get(leg, 0.)
            if r_:
                for n in (('humerus', 'forearm', 'cannonF', 'pasternF', 'hoofF') if fore else ('femur', 'tibia', 'cannonH', 'pasternH', 'hoofH')):
                    roll[n + sd] = r_
        return ang, yaw, roll, off, g('roll', 0.), g('yaw', 0.)

    def fore(s, ang, sd, C, fet, fold):
        S0, E0, K0, F0 = (s.j(n + sd) for n in ('humerus', 'forearm', 'cannonF', 'pasternF'))
        top = C(s.j('scapula' + sd)); tr = ang['chest']
        rest_e = C(E0)
        sw = np.clip(math.atan2(fet[0] - rest_e[0], max(rest_e[1] - fet[1], .25)) - math.atan2(F0[0] - E0[0], E0[1] - F0[1]), -.9, 1.1)
        L1, L2 = np.linalg.norm(K0 - E0), np.linalg.norm(F0 - K0)
        sc = tr * .6 + .27 * sw + .10 * fold; hu = tr * .5 + .30 * sw + .45 * fold
        best = None
        for extra in np.linspace(0, .6, 25):
            for sg in ((0,) if extra == 0 else (1, -1)):
                h_ = hu + sg * extra
                sh = top + R(sc + sg * extra * .3) @ (S0 - s.j('scapula' + sd))
                e = sh + R(h_) @ (E0 - S0)
                d = np.linalg.norm(fet - e)
                over = max(d - (L1 + L2) * .9995, 0)
                if best is None or over < best[0] - 1e-5:
                    best = (over, sc + sg * extra * .3, h_, e, d)
            if best[0] <= 0: break
        _, sc, hu, e, d = best
        d = min(max(d, abs(L1 - L2) + .03), (L1 + L2) * .9995)
        base = math.atan2(*(fet - e)[::-1])
        A = math.acos(np.clip((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1))
        fa = base + A                                         # knee bends forward
        k = e + L1 * np.array([math.cos(fa), math.sin(fa)])
        ca = math.atan2(*(fet - k)[::-1])
        w = lambda q: (q + math.pi) % (2 * math.pi) - math.pi
        ang['scapula' + sd], ang['humerus' + sd] = sc, hu
        ang['forearm' + sd] = w(fa - math.atan2(*(K0 - E0)[::-1])); ang['cannonF' + sd] = w(ca - math.atan2(*(F0 - K0)[::-1]))

    def hind(s, ang, sd, PV, fet):
        H0, S0, K0, F0 = (s.j(n + sd) for n in ('femur', 'tibia', 'cannonH', 'pasternH'))
        h = PV(H0); v1, v2, v3 = S0 - H0, K0 - S0, F0 - K0
        tgt = fet - h; d = np.linalg.norm(tgt)
        ln = lambda x: np.linalg.norm(v1 + R(-x) @ v2 + v3)
        lo, hi = -.50, 1.55                                   # stifle and hock are coupled: they open and close together
        for _ in range(26):
            m = (lo + hi) / 2
            if ln(m) > d: lo = m
            else: hi = m
        x = (lo + hi) / 2
        q = v1 + R(-x) @ v2 + v3
        al = math.atan2(*tgt[::-1]) - math.atan2(*q[::-1])
        w = lambda q: (q + math.pi) % (2 * math.pi) - math.pi
        ang['femur' + sd] = ang['cannonH' + sd] = w(al); ang['tibia' + sd] = w(al - x)

    def matrices(s, p):
        ang, yaw, roll, off, br, by = s.solve(p)
        D = {}
        G = Matrix.Rotation(by, 3, 'Z') @ Matrix.Rotation(br, 3, 'Y')
        for n in s.order:
            m = Matrix.Rotation(yaw.get(n, 0.), 3, 'Z') @ Matrix.Rotation(roll.get(n, 0.), 3, 'Y') @ Matrix.Rotation(-ang.get(n, 0.), 3, 'X')
            if n[-1] in 'LR' and not n.startswith(('ear', 'scapula')):
                # legs ignore trunk roll/sway: lean them just enough to keep the hooves planted
                j = s.lay['humerus' + n[-1] if n.startswith(('hum', 'fore')) or n[-2] == 'F' else 'femur' + n[-1]][1]
                lean = (p.get('side', 0.) + (j[2] - s.lay['body'][1][2]) * br) / j[2]
                D[n] = Matrix.Rotation(by, 3, 'Z') @ Matrix.Rotation(lean, 3, 'Y') @ m
            else:
                D[n] = Matrix.Identity(3) if n == 'root' else G @ m
        q = {}
        for n in s.order:
            p_ = s.par[n]; rel = D[p_].inverted() @ D[n] if p_ else D[n]
            r = s.rest[n]
            q[n] = (r.inverted() @ rel @ r).to_quaternion()
        H = s.a.p['H']
        loc = s.rest['body'].inverted() @ Vector((p.get('side', 0.) * H, -off[0] * H, off[1] * H))
        return q, loc

    def bake(s, name, poses, fps=30):
        act = bpy.data.actions.new(name); act.use_fake_user = True
        s.ob.animation_data_create(); s.ob.animation_data.action = act
        N = len(poses); prev = {}
        tracks = {n: np.zeros((N, 4)) for n in s.order if n != 'root'}; loc = np.zeros((N, 3))
        for i, p in enumerate(poses):
            q, l = s.matrices(p); loc[i] = l
            for n in tracks:
                k = q[n]
                if n in prev and prev[n].dot(k) < 0: k = -k
                prev[n] = k; tracks[n][i] = k
        for n in tracks: s.ob.pose.bones[n].rotation_mode = 'QUATERNION'
        from bpy_extras import anim_utils
        slot = act.slots.new('OBJECT', s.ob.name); s.ob.animation_data.action_slot = slot
        bag = anim_utils.action_ensure_channelbag_for_slot(act, slot)
        def put(path, arr):
            for c in range(arr.shape[1]):
                fc = bag.fcurves.new(path, index=c); fc.keyframe_points.add(N)
                co = np.empty(N * 2); co[::2] = np.arange(N); co[1::2] = arr[:, c]
                fc.keyframe_points.foreach_set('co', co); fc.update()
        for n, t in tracks.items(): put(f'pose.bones["{n}"].rotation_quaternion', t)
        put('pose.bones["body"].location', loc)
        act.use_frame_range = True; act.frame_start, act.frame_end = 0, N - 1
        return act
