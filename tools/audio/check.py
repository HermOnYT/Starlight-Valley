"""Verify every rendered file: level, clipping, edge clicks, loop seam, spectral centroid; optional spectrogram sheet.
blender -b -P check.py -- [sheet.png subdir/prefix]"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *
import aud

COLS = np.array([[0, 0, 12], [40, 10, 90], [150, 40, 110], [240, 110, 50], [255, 230, 130], [255, 255, 255]]) / 255


def spec(x, w, h, fmin=60, fmax=16000):
    x = x if x.ndim == 1 else x.mean(1)
    nf = 2048
    x = np.pad(x, nf // 2)
    pos = np.linspace(0, len(x) - nf - 1, w).astype(int)
    S = np.stack([np.abs(np.fft.rfft(x[p:p + nf] * np.hanning(nf))) for p in pos], 1)
    S = 20 * np.log10(S / S.max() + 1e-9)
    b = np.geomspace(fmin, fmax, h) * nf / SR
    img = np.stack([np.interp(b, np.arange(len(S)), S[:, i]) for i in range(w)], 1)
    v = np.clip(img / 75 + 1, 0, 1) * 5
    return np.stack([np.interp(v, range(6), COLS[:, c]) for c in range(3)], 2)      # row 0 = low freq (bpy images are bottom-up)


def sheet(path, prefix, cw=300, ch=170):
    import bpy
    fs = sorted(glob.glob(os.path.join(ROOT, prefix + "*")))
    nc = 1 if cw > 700 else 5
    nr = -(-len(fs) // nc)
    im = np.zeros((nr * (ch + 8), nc * (cw + 8), 4), np.float32)
    im[..., 3] = 1
    for i, p in enumerate(fs):
        r, c = nr - 1 - i // nc, i % nc
        im[r * (ch + 8):r * (ch + 8) + ch, c * (cw + 8):c * (cw + 8) + cw, :3] = spec(aud.Sound(p).data(), cw, ch)
        print(i // nc, c, os.path.basename(p))
    b = bpy.data.images.new("s", im.shape[1], im.shape[0])
    b.pixels.foreach_set(im.ravel())
    b.filepath_raw, b.file_format = path, "PNG"
    b.save()


def main():
    bad, total = [], 0
    for p in sorted(glob.glob(os.path.join(ROOT, "*", "*.*"))):
        if not p.endswith((".wav", ".ogg")):
            continue
        nm = os.path.relpath(p, ROOT).replace("\\", "/")
        x = aud.Sound(p).data().astype(float)
        rate = aud.Sound(p).specs[0]
        x = x[:, 0] if x.shape[1] == 1 else x
        total += os.path.getsize(p)
        m = x if x.ndim == 1 else x.mean(1)
        P = np.abs(np.fft.rfft(m)) ** 2
        cen = (P * np.fft.rfftfreq(len(m), 1 / SR)).sum() / P.sum()
        pk = 20 * np.log10(np.abs(x).max())
        loop = p.endswith(".ogg")
        if loop:
            d = np.abs(np.diff(x, axis=0)).max(1)
            seam = np.abs(x[0] - x[-1]).max() / np.sort(d)[int(.999 * len(d))]        # vs the 99.9th percentile step inside
            e = lambda s: 10 * np.log10((s ** 2).mean() + 1e-12)
            edge = f"seam {seam:4.2f} jump {e(x[:4410]) - e(x[-4410:]):+5.1f}dB corr {np.corrcoef(x.T)[0, 1]:.2f}"
            ok = seam < 1.5
        else:
            edge = f"ends {np.abs(x[0]).max():.4f}/{np.abs(x[-1]).max():.4f}"
            ok = max(np.abs(x[0]).max(), np.abs(x[-1]).max()) < .003
        ok = ok and pk < -2.0 and rate == SR and np.isfinite(x).all() and abs(m.mean()) < .003
        lo = loud_int(x) if loop else loud_short(x)
        print(f"{nm:28s}{len(x)/SR:7.2f}s pk{pk:6.1f} loud{lo:6.1f} cen{cen:6.0f}Hz {edge}{'' if ok else '  <<< BAD'}")
        if not ok:
            bad.append(nm)
    print(f"total {total/1e6:.1f} MB, bad: {bad or 'none'}")


a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sheet(a[0], a[1], *map(int, a[2:])) if a else main()
