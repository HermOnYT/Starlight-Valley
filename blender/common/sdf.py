"""Small numpy SDF sculpting kit: smooth unions of lofted tubes and ellipsoids on a symmetric grid.

Sculpt space: x = lateral, f = forward, z = up. The grid covers x >= 0 and is mirrored when meshed.
"""
import numpy as np
import openvdb

F = np.float32


def rot2(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s], [s, c]], F)


class Grid:
    def __init__(self, fmin, fmax, zmin, zmax, xmax, h):
        self.h = h
        self.x = (np.arange(int(xmax / h) + 1) * h).astype(F)
        self.f = (np.arange(int((fmax - fmin) / h) + 1) * h + fmin).astype(F)
        self.z = (np.arange(int((zmax - zmin) / h) + 1) * h + zmin).astype(F)
        self.d = np.full((len(self.x), len(self.f), len(self.z)), 0.3, F)

    def box(self, lo, hi):
        s = []
        for ax, l, u in zip((self.x, self.f, self.z), lo, hi):
            a, b = np.searchsorted(ax, l), np.searchsorted(ax, u)
            s.append(slice(max(a - 1, 0), min(b + 1, len(ax))))
        s = tuple(s)
        X, Y, Z = np.meshgrid(self.x[s[0]], self.f[s[1]], self.z[s[2]], indexing='ij')
        return s, X, Y, Z

    def union(self, s, d, k):
        a = self.d[s]
        h = np.clip(k - np.abs(a - d), 0, None) / k
        self.d[s] = np.minimum(a, d) - h * h * k * 0.25

    def subtract(self, s, d, k):
        a = self.d[s]
        b = -d
        h = np.clip(k - np.abs(a - b), 0, None) / k
        self.d[s] = np.maximum(a, b) + h * h * k * 0.25

    # -- primitives -------------------------------------------------------
    def ellipsoid(self, c, r, k=0.05, pitch=0.0, yaw=0.0, roll=0.0, cut=False):
        """c=(x,f,z), r=(rx,rf,rz); pitch tilts in the f/z plane, yaw in x/f, roll in x/z."""
        m = max(r) + k + 2 * self.h
        s, X, Y, Z = self.box((c[0] - m, c[1] - m, c[2] - m), (c[0] + m, c[1] + m, c[2] + m))
        x, f, z = X - c[0], Y - c[1], Z - c[2]
        if yaw:
            q = rot2(yaw); x, f = q[0, 0] * x + q[0, 1] * f, q[1, 0] * x + q[1, 1] * f
        if roll:
            q = rot2(roll); x, z = q[0, 0] * x + q[0, 1] * z, q[1, 0] * x + q[1, 1] * z
        if pitch:
            q = rot2(-pitch); f, z = q[0, 0] * f + q[0, 1] * z, q[1, 0] * f + q[1, 1] * z
        k0 = np.sqrt((x / r[0]) ** 2 + (f / r[1]) ** 2 + (z / r[2]) ** 2) + 1e-6
        k1 = np.sqrt((x / r[0] ** 2) ** 2 + (f / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2) + 1e-6
        d = k0 * (k0 - 1) / k1
        (self.subtract if cut else self.union)(s, d.astype(F), k)

    def capsule(self, pts, radii, k=0.03, cut=False):
        pts = np.asarray(pts, F); radii = np.asarray(radii, F)
        m = radii.max() + k + 2 * self.h
        s, X, Y, Z = self.box(pts.min(0) - m, pts.max(0) + m)
        best = np.full(X.shape, 9, F)
        for a, b, ra, rb in zip(pts[:-1], pts[1:], radii[:-1], radii[1:]):
            ab = b - a
            t = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1] + (Z - a[2]) * ab[2]) / max(ab @ ab, 1e-9), 0, 1)
            d = np.sqrt((X - a[0] - t * ab[0]) ** 2 + (Y - a[1] - t * ab[1]) ** 2 + (Z - a[2] - t * ab[2]) ** 2) - (ra + t * (rb - ra))
            best = np.minimum(best, d)
        (self.subtract if cut else self.union)(s, best, k)

    def tube(self, st, k=0.04, cap=(0.6, 0.6), n_samples=72):
        """Loft. st rows: f, z, x, lateral, up, down, n_up, n_down. 'up' is left of the travel direction in f/z."""
        st = np.asarray(st, float)
        T = np.r_[0, np.cumsum(np.hypot(*(np.diff(st[:, :2], axis=0).T)))]
        u = np.linspace(0, T[-1], n_samples)
        c = np.stack([hermite(T, st[:, i], u) for i in range(st.shape[1])], 1).astype(F)
        tan = np.gradient(c[:, :2], axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]
        m = max(c[:, 3:6].max(), 0.01) + k + 2 * self.h
        s, X, Y, Z = self.box((c[:, 2].min() - m, c[:, 0].min() - m, c[:, 1].min() - m),
                              (c[:, 2].max() + m, c[:, 0].max() + m, c[:, 1].max() + m))
        # nearest curve parameter depends on f,z only
        fz = np.stack([Y[0].ravel(), Z[0].ravel()], 1)
        d2 = ((fz[:, None, :] - c[None, :, :2]) ** 2).sum(2)
        i = d2.argmin(1)
        du = u[1] - u[0]
        rel = fz - c[i, :2]
        off = (rel * tan[i]).sum(1) / du
        ti = np.clip(i + off, 0, n_samples - 1)
        i0 = np.minimum(ti.astype(int), n_samples - 2); w = (ti - i0)[:, None].astype(F)
        cc = c[i0] * (1 - w) + c[i0 + 1] * w
        tt = tan[i0] * (1 - w) + tan[i0 + 1] * w
        tt /= np.linalg.norm(tt, axis=1)[:, None]
        rel = fz - cc[:, :2]
        ax = (rel * tt).sum(1)
        v = rel[:, 1] * tt[:, 0] - rel[:, 0] * tt[:, 1]
        shp = Y[0].shape
        g = lambda a: a.reshape(shp)[None].astype(F)
        up = v >= 0
        b = np.where(up, cc[:, 4], cc[:, 5]); n = np.where(up, cc[:, 6], cc[:, 7])
        a = cc[:, 3]
        capr = np.where(ti < 1, cap[0], cap[1]) * np.minimum(a, b) + 1e-4
        U = np.abs(X - g(cc[:, 2])); V = g(np.abs(v)); A = g(np.abs(ax))
        U0 = np.maximum(U, 1e-6)
        s_ = ((U0 / g(a)) ** g(n) + (np.maximum(V, 1e-6) / g(b)) ** g(n))
        s_ = (s_ ** (2 / g(n)) + (A / g(capr)) ** 2) ** 0.5
        r = np.sqrt(U * U + V * V + A * A)
        d = np.where(s_ < 1e-3, -g(np.minimum(a, b)), r * (1 - 1 / np.maximum(s_, 1e-3)))
        d = np.maximum(d, -g(np.minimum(a, b)))
        self.union(s, d.astype(F), k)

    def blur(self, it=1):
        for _ in range(it):
            for ax in range(3):
                d = self.d
                p = np.concatenate([np.take(d, [1 if ax == 0 else 0], ax), np.take(d, range(d.shape[ax] - 1), ax)], ax)
                q = np.concatenate([np.take(d, range(1, d.shape[ax]), ax), np.take(d, [-1], ax)], ax)
                self.d = 0.5 * d + 0.25 * (p + q)

    def mesh(self, adapt=0.0):
        """Returns verts in Blender space (x, -f, z), and quads."""
        full = np.concatenate([self.d[:0:-1], self.d], 0)
        g = openvdb.FloatGrid(1.0)
        g.copyFromArray(np.clip(full, -4 * self.h, 4 * self.h) / self.h)
        v, q = g.convertToQuads(0.0)
        v = v * self.h
        v[:, 0] -= self.x[-1]
        f = v[:, 1] + self.f[0]
        out = np.stack([v[:, 0], -f, v[:, 2] + self.z[0]], 1)
        return out, q


def hermite(T, y, u):
    """Monotone-ish cubic through the stations."""
    if len(T) < 3:
        return np.interp(u, T, y)
    m = np.gradient(y, T)
    i = np.clip(np.searchsorted(T, u, 'right') - 1, 0, len(T) - 2)
    h = T[i + 1] - T[i]; t = (u - T[i]) / h
    return ((2 * t**3 - 3 * t**2 + 1) * y[i] + (t**3 - 2 * t**2 + t) * h * m[i]
            + (-2 * t**3 + 3 * t**2) * y[i + 1] + (t**3 - t**2) * h * m[i + 1])
