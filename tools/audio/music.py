"""Original score for Starlight Valley -> assets/audio/music/*.ogg.   blender -b -P music.py [-- piece | --lint]
Every piece is written out below as melody strings and chord charts, then performed (rubato, phrasing,
humanised timing) into a periodic buffer so reverb and ringing strings wrap and the loop has no seam.
The "Starlight" motif (a leap up a fifth, then a step down: D A . G F#) recurs in every piece."""
import os, re, sys
from itertools import combinations
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *
from instruments import *

PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "sus": (0, 5, 7), "7sus": (0, 5, 7, 10),
        "add9": (0, 4, 7, 2), "m9": (0, 3, 7, 10, 2), "m6": (0, 3, 7, 9), "m7b5": (0, 3, 6, 10), "6": (0, 4, 7, 9)}


def pc(s):
    return (PC[s[0]] + s.count("#") - s[1:].count("b")) % 12


def pitch(s):
    return pc(s[:-1]) + 12 * (int(s[-1]) + 1)


def melody(text, transpose=0):
    """'D5:1.5 r:.5 | ...' -> [(beat, beats, midi)], bar lines are only for the reader (and the linter)."""
    out, b = [], 0.
    for tok in text.replace("|", " ").split():
        nm, d = tok.split(":")
        if nm != "r":
            out.append((b, float(d), pitch(nm) + transpose))
        b += float(d)
    return out


def chart(text, bar):
    """'D | G/B | Em7 A7' -> [(beat, beats, pcs, bass_pc)]"""
    out = []
    for i, cell in enumerate(text.split("|")):
        cs = cell.split()
        for j, c in enumerate(cs):
            m = re.match(r"([A-G][#b]?)([^/]*)(?:/(.+))?$", c)
            root = pc(m[1])
            pcs = [(root + q) % 12 for q in QUAL[m[2]]]
            out.append((i * bar + j * bar / len(cs), bar / len(cs), pcs, pc(m[3]) if m[3] else root))
    return out


def near(p, target):
    """Pitch of class p closest to target."""
    return target + (p - target + 6) % 12 - 6


def voicings(ch, lo, hi, k):
    """Smoothest path of k-note voicings through the chart: covers the chord, moves as little as possible."""
    out, prev = [], None
    for _, _, pcs, _ in ch:
        cand = [p for p in range(lo, hi + 1) if p % 12 in pcs]
        best = None
        for v in combinations(cand, k):
            miss = len(set(pcs[:4]) - {p % 12 for p in v})
            gaps = np.diff(v)
            cost = 9 * miss + 4 * (gaps < 3).sum() + 3 * (gaps > 9).sum()
            cost += abs(np.mean(v) - (lo + hi) / 2) * .8 + (sum(abs(a - b) for a, b in zip(v, prev)) if prev else 0)
            if best is None or cost < best[0]:
                best = (cost, v)
        prev = best[1]
        out.append(prev)
    return out


class Song:
    def __init__(self, name, beats, bpm, bar, rits=(), sway=.012):
        self.r, self.bar, self.beats = rng_for(name), bar, beats
        g = np.arange(0, beats + .125, .125)
        rate = 1 + sway * np.sin(TAU * g / (bar * 4) - .6)            # phrases lean forward, then relax
        for a, b, f in rits:
            rate *= np.where((g >= a) & (g < b), 1 + (f - 1) * np.clip((g - a) / (b - a), 0, 1) ** 1.5, 1)
        self.g, self.sec = g, np.concatenate([[0], np.cumsum(60 / bpm / rate[:-1] * .125)])
        self.n = n_(self.sec[-1])
        self.bus, self.dyn = {}, []

    def t(self, beat):
        return float(np.interp(beat, self.g, self.sec))

    def level(self, beat):
        """Piece-wide dynamic curve, set through self.dyn = [(beat, gain)]."""
        return float(np.interp(beat, *zip(*self.dyn))) if self.dyn else 1.

    def _bus(self, name):
        return self.bus.setdefault(name, np.zeros((self.n, 2)))

    def hit(self, bus, inst, beat, m, v, p=0., spread=.007, late=0.):
        v = v * self.level(beat) * (1 + self.r.normal(0, .06))
        vi = int(np.clip(round(v * 10), 1, 10))
        x = inst(m, vi, int(self.r.integers(3))) if m is not None else inst(vi, int(self.r.integers(3)))
        fine = (v * 10 / vi) ** 1.4
        add_loop(self._bus(bus), x, max(0, self.t(beat) + late + self.r.normal(0, spread)) if beat > .01 else 0, fine, p)

    def pad(self, bus, ch, at, lo, hi, k, v, attack=.45, bass=None):
        """Strings: common tones are held across chords, other voices move by the nearest step."""
        vs = voicings(ch, lo, hi, k)
        voices = [[] for _ in range(k)]
        for (b, d, _, _), v_ in zip(ch, vs):
            for line_, m in zip(voices, v_):
                if line_ and line_[-1][2] == m and line_[-1][1] < 2 * self.bar:
                    line_[-1][1] += d
                else:
                    line_.append([b, d, m])
        if bass:
            voices.append([[b, d, near(bp_, bass)] for b, d, _, bp_ in ch])
        for i, vo in enumerate(voices):
            for b, d, m in vo:
                t0, t1 = self.t(at + b), self.t(at + b + d)
                x = section(m, t1 - t0, 10 * v * self.level(at + b + d / 2) ** .8, self.r, min(attack, (t1 - t0) * .45), .65)
                add_loop(self._bus(bus), x, max(0, t0 - .08 + self.r.normal(0, .015)))

    def harp_arp(self, ch, at, v, pattern="roll", step=.5, inst=harp, bus="harp", p=-.25, lo=55, hi=74, root=43):
        """Broken chords from a voice-led hand position over the written bass."""
        vs = voicings(ch, lo, hi, 4)
        shape = {"roll": [-1, 0, 1, 2, 3, 2, 1, 0], "up": [-1, 0, 1, 2, 3, 4, 3, 2], "pick": [-1, 2, 0, 3, -2, 2, 1, 3], "three": [-1, 1, 2, 3, 2, 1],
                 "sparse": [-1, None, 1, None, 3, None, 2, None], "open": [-1, 1, 3, None, 2, None, 3, None], "jig": [-1, 1, 3, 2, 1, 3]}[pattern]
        for (b, d, pcs, bs), v_ in zip(ch, vs):
            low = near(bs, root)
            for i in range(int(round(d / step))):
                s = shape[i % len(shape)]
                if s is None:
                    continue
                m = low if s == -1 else near((bs + 7) % 12 if (bs + 7) % 12 in pcs else pcs[0], low + 6) if s == -2 else v_[0] + 12 if s == 4 else v_[s]
                acc = 1.12 if i == 0 else .92 if i % 2 else 1.
                self.hit(bus, inst, at + b + i * step, m, v * acc * (.86 if s >= 0 else 1), p + (m - 60) * .008, .009)

    def bassline(self, ch, at, v, inst=pizz, root=38, beats=(0,), bus="bass"):
        for b, d, pcs, bs in ch:
            for k in beats:
                if k < d:
                    fifth = (bs + 7) % 12 if (bs + 7) % 12 in pcs else bs
                    self.hit(bus, inst, at + b + k, near(bs if k == 0 else fifth, root), v * (1 if k == 0 else .8), 0, .006)

    def sing(self, bus, kind, notes, at, v, p=0., gap=.35):
        """Solo line. Phrases breathe: arch dynamics over 4 bars, higher is a little louder, last note of a phrase tapers."""
        if not notes:
            return
        mean = np.mean([m for _, _, m in notes])
        out = []
        for i, (b, d, m) in enumerate(notes):
            arch = .84 + .22 * np.sin(np.pi * ((b % (4 * self.bar)) / (4 * self.bar)) ** .85)
            vel = v * arch * (1 + .010 * (m - mean)) * self.level(at + b) * (1 + self.r.normal(0, .03))
            t0 = self.t(at + b) + (self.r.normal(.006, .010) if b + at > .01 else 0)
            t1 = self.t(at + b + d)
            last = i + 1 == len(notes) or notes[i + 1][0] > b + d + .01
            if last or (d >= 2 and (b + d) % (2 * self.bar) < .01):
                t1 -= min(gap * .6, .25 * (t1 - t0))
            out.append([max(t0, 0), t1, m, float(np.clip(vel, .05, 1))])
        for a, b_ in zip(out, out[1:]):
            if b_[0] - a[1] < .06:
                a[1] = b_[0]
        start = max(0, out[0][0] - .3)
        out = [(a - start, b_ - start, m, vv) for a, b_, m, vv in out]
        add_loop(self._bus(bus), line(kind, out, out[-1][1] + .6, self.r), start, 1, p)

    def bells(self, notes, at, v, p=.3, inst=celesta, bus="cel"):
        for b, d, m in notes:
            self.hit(bus, inst, at + b, m, v, p, .008)

    def mix(self, gains, send, room=2.6, bright=4200, wet=.5, target=-18):
        """gains: bus -> loudness trim in dB relative to the others (each bus is measured first)."""
        dry, wetb = np.zeros((self.n, 2)), np.zeros((self.n, 2))
        for k, b in self.bus.items():
            x = b * db(gains[k] - loud_int(b))
            dry += x
            wetb += x * send.get(k, .5)
        w = convolve(filt(wetb, hp(170), circ=True), reverb_ir(room, self.r, bright, .022), True)
        y = dry + wet * w
        y = filt(y, eq(300, -1.5, .8), hishelf(7500, 1.5), circ=True)
        return y, target


# --------------------------------------------------------------------------- the scores
STAR_A = "D5:1 A5:2 G5:.5 F#5:.5 | G5:1.5 F#5:.5 D5:2 | D5:1 F#5:2 E5:.5 D5:.5 | E5:3 D5:.5 E5:.5 | D5:1 B5:2 A5:.5 G5:.5 | A5:1.5 G5:.5 F#5:2 | G5:1 F#5:.5 E5:.5 C#5:1 E5:1 | D5:4"
STAR_AC = "D | G | Bm7 | A | G | D/F# | Em7 A7 | D"
STAR_B = "B4:1.5 C#5:.5 D5:1 F#5:1 | E5:1 C#5:1 A4:2 | B4:1.5 C#5:.5 D5:1 G5:1 | F#5:3 E5:1 | G5:1.5 F#5:.5 E5:1 D5:1 | F#5:1.5 E5:.5 D5:1 B4:1 | E5:1 F#5:1 G5:1 B5:1 | A5:3 E5:1"
STAR_BC = "Bm | F#m7 | G | D/F# | Em7 | Bm7 | Em7 | Asus A7"

SCORE = {
    "theme_main": [(4, STAR_A, STAR_AC), (4, STAR_B, STAR_BC),
                   (4, "F#4:2 E4:1 D4:1 | B3:2 D4:2 | F#4:2 A4:2 | C#4:2 E4:2 | G4:2 D4:2 | D4:2 A3:2 | B3:2 C#4:2 | D4:4", STAR_AC)],
    "valley_day": [(4, "r:1 D5:1 G5:1.5 A5:.5 | B5:3 G5:1 | G5:1 A5:.5 G5:.5 E5:2 | F#5:1.5 E5:.5 D5:2 | r:1 D5:1 G5:1.5 A5:.5 | C6:2 B5:1 G5:1 | A5:1.5 G5:.5 F#5:1 D5:1 | G5:4",
                    "G | Cmaj7 | Em7 | D | G/B | C | Am7 D7 | G"),
                   (4, "E4:1.5 F#4:.5 G4:2 | F#4:1.5 E4:.5 D4:2 | E4:1.5 D4:.5 C4:1 E4:1 | D4:3 B3:1 | C4:1.5 D4:.5 E4:1 G4:1 | G4:1.5 F#4:.5 E4:2 | E4:1 G4:1 A4:1 G4:1 | F#4:2 A4:2",
                    "Em7 | Bm7 | C | G/B | Am7 | Em7 | C | D"),
                   (4, "r:1 B5:.5 D6:.5 G6:2 | r:1 E6:.5 D6:.5 B5:2 | r:1 B5:.5 D6:.5 G6:1 F#6:1 | A5:4", "Em7 | Cmaj7 | G/B | Dsus D"),
                   (4, "G5:1 D6:2 C6:.5 B5:.5 | C6:1.5 B5:.5 G5:2 | G5:1 B5:2 A5:.5 G5:.5 | A5:4", "G | C | Em7 | Dsus D"),
                   (4, "E5:2 G5:2 | D5:3 B4:1 | C5:1.5 D5:.5 E5:2 | D5:4 | E5:1 G5:1 C6:2 | A5:2 G5:2 | G5:2 A5:2 | G5:4", "C | G/B | Am7 | G | C | Cm6 | Dsus | G")],
    "forest_calm": [(3, "B4:2 E5:1 | E5:1.5 C#5:.5 A4:1 | B4:2 D5:1 | A4:3 | B4:1 E5:1 G5:1 | E5:2 C#5:1 | B4:1 C5:1 E5:1 | D5:1.5 C#5:.5 B4:1", "Em | A/C# | G | D | Em | A/C# | Cmaj7 | Bm7"),
                    (3, "r:1 E6:1 G6:1 | D6:3 | r:1 C6:1 E6:1 | B5:3 | r:1 G5:1 E6:1 | D6:2 B5:1 | C6:1 A5:1 E5:1 | F#5:3", "Cmaj7 | G/B | Am7 | Em | Cmaj7 | G/B | F#m7b5 | B7sus B7"),
                    (3, "E3:2 G3:1 | F#3:2 A3:1 | G3:2 E3:1 | D3:2 B3:1 | C4:1.5 B3:.5 A3:1 | G3:2 B3:1 | A3:1.5 G3:.5 F#3:1 | F#3:3", "Em | D | C | G | Am | Em | D/F# | Bm7"),
                    (3, "E5:.5 B5:1.5 A5:.5 G5:.5 | A5:1 E5:2 | E5:.5 G5:1.5 F#5:.5 E5:.5 | F#5:3 | E5:.5 B5:1.5 A5:.5 G5:.5 | A5:1 E5:2 | G5:1 E5:1 B4:1 | F#5:3", "Em | A/C# | Cmaj7 | D | Em | A/C# | Cmaj7 | Bm7")],
    "coast_highland": [(4, "A4:1.5 B4:.5 C#5:1 E5:1 | D5:1.5 C#5:.5 B4:2 | A4:1 D5:1 F#5:1.5 E5:.5 | E5:4 | C#5:1 F#5:2 G#5:.5 A5:.5 | A5:1.5 F#5:.5 D5:1 F#5:1 | D5:1 C#5:.5 B4:.5 F#5:1 D5:1 | E5:2 B4:2", "A | G | D/F# | A | F#m | D | Bm7 | Esus E"),
                       (4, "A5:2 G#5:1 F#5:1 | F#5:1.5 E5:.5 D5:2 | E5:1 A5:2 B5:1 | B5:3 G#5:1 | A5:2 C#6:1 A5:1 | A5:1.5 G#5:.5 F#5:2 | F#5:1 A5:1 B5:1 D6:1 | B5:2 G#5:2", "F#m | D | A/C# | E | F#m | D | Bm7 | E"),
                       (4, "D4:1 A4:2 G4:.5 F#4:.5 | E4:4 | D4:1 F#4:2 E4:.5 D4:.5 | E4:4", "D | A/C# | Bm7 | Esus E")],
    "evening": [(4, "C5:2 A4:1 C5:1 | D5:3 C5:1 | A4:2 F4:1 A4:1 | G4:4 | A4:2 C5:1 F5:1 | F5:1.5 E5:.5 D5:2 | D5:1 Bb4:1 E4:1 G4:1 | F4:4", "F | Bbmaj7 | F/A | C | Dm7 | Bbmaj7 | Gm7 C7 | F"),
                (4, "F3:1 D4:2 C4:.5 Bb3:.5 | C4:1.5 Bb3:.5 A3:2 | D4:2 C4:1 Bb3:1 | A3:4 | F3:1 D4:2 C4:.5 Bb3:.5 | C4:1 E4:2 D4:1 | D4:1.5 C4:.5 Bb3:2 | C4:4", "Bbmaj7 | Am7 | Gm7 | F | Bbmaj7 | Am7 | Gm7 | Csus C")],
    "competition": [(6, "D5:2 A5:1 A5:1 G5:1 F#5:1 | G5:2 F#5:1 D5:3 | D5:2 F#5:1 F#5:1 E5:1 D5:1 | E5:3 C#5:1 D5:1 E5:1 | D5:2 B5:1 B5:1 A5:1 G5:1 | A5:2 G5:1 F#5:3 | G5:1 F#5:1 E5:1 C#5:2 E5:1 | D5:3 D5:2 r:1", "D | G | Bm7 | A | G | D/F# | Em7 A7 | D"),
                    (6, "B5:2 G5:1 B5:1 A5:1 G5:1 | A5:2 F#5:1 D5:2 F#5:1 | G5:2 E5:1 G5:1 F#5:1 E5:1 | E5:2 C#5:1 A4:3 | B4:1 D5:1 G5:1 B5:2 G5:1 | A5:1 F#5:1 D5:1 A5:3 | B5:1 A5:1 G5:1 E5:1 F#5:1 G5:1 | F#5:2 E5:1 D5:3", "G | D/F# | Em7 | A | G | D/F# | Em7 A7 | D"),
                    (6, "B4:3 D5:3 | D5:3 B4:3 | A4:3 F#5:3 | E5:6 | F#5:3 D5:3 | G5:3 D5:3 | E5:3 G5:3 | A5:3 E5:3", "Bm | G | D/F# | A | Bm7 | G | Em7 | A7")],
}


def part(piece, i, tr=0):
    bar, mel, ch = SCORE[piece][i]
    return melody(mel, tr), chart(ch, bar)


def lint():
    """Bars must add up; long strong-beat melody notes must belong to the chord."""
    ok = True
    for name, parts in SCORE.items():
        for k, (bar, mel, ch) in enumerate(parts):
            assert len(mel.split("|")) == len(ch.split("|")), (name, k)
            for i, cell in enumerate(mel.split("|")):
                assert abs(sum(float(t.split(":")[1]) for t in cell.split()) - bar) < 1e-6, (name, k, i + 1)
            cs = chart(ch, bar)
            for b, d, m in melody(mel):
                c = [c for c in cs if c[0] <= b < c[0] + c[1]][0]
                if d >= 1 and b % (bar / 2) == 0 and m % 12 not in c[2]:
                    print(f"non-chord tone {name} part {k} bar {int(b // bar) + 1} midi {m} over {c[2]}")
                    ok = False
    print("lint", "clean" if ok else "has notes to review")


def rep(ch, times, bar):
    n = sum(d for _, d, _, _ in ch)
    return [(b + i * n, d, p, s) for i in range(times) for b, d, p, s in ch]


def theme_main():
    s = Song("theme_main", 160, 88, 4, [(12, 16, .9), (76, 80, .88), (108, 112, .84), (148, 160, .72)])
    s.dyn = [(0, .62), (16, .72), (47, .80), (80, .72), (105, .95), (112, 1), (140, 1), (150, .62), (160, .42)]
    A, Ac = part("theme_main", 0); B, Bc = part("theme_main", 1); C, _ = part("theme_main", 2)
    intro = chart("D | Gadd9/D | D | A7sus", 4)
    s.harp_arp(intro, 0, .62, "roll")
    s.pad("str", intro[2:], 0, 55, 72, 3, .28, .9)
    s.bells(melody("r:4 r:2 D6:1 A6:1 | r:4 | r:2 G6:1 E6:1"), 0, .42)
    # A: flute alone over harp
    s.harp_arp(Ac, 16, .62, "roll"); s.sing("flute", "flute", A, 16, .62, .12)
    s.pad("str", Ac, 16, 52, 69, 3, .30)
    # A': strings take over the harmony, cello answers below
    s.harp_arp(Ac, 48, .64, "up"); s.sing("flute", "flute", A, 48, .72, .12); s.sing("cello", "cello", C, 48, .5, -.25)
    s.pad("str", Ac, 48, 52, 72, 4, .42); s.bassline(Ac, 48, .6)
    s.bells([(b, d, m + 12) for b, d, m in A if d >= 2], 48, .36)
    # B: cello sings, flute answers from above
    s.harp_arp(Bc, 80, .58, "roll"); s.sing("cello", "cello", [(b, d, m - 12) for b, d, m in B], 80, .78, -.2)
    s.pad("str", Bc, 80, 57, 76, 4, .44, bass=40); s.bassline(Bc, 80, .55)
    s.sing("flute", "flute", melody("r:14 A5:1 B5:1 | r:8 | B5:2 D6:2 | D6:2 C#6:1"), 80, .5, .2)
    # A'': everyone
    s.harp_arp(Ac, 112, .72, "up", .5); s.pad("str", Ac, 112, 55, 76, 5, .62, .3, bass=38); s.bassline(Ac, 112, .72, beats=(0, 2))
    s.sing("flute", "flute", A, 112, .85, .15); s.sing("vln", "fiddle", A, 112, .62, -.15); s.sing("horn", "horn", C, 112, .55, .25)
    s.bells([(b, d, m + 12) for b, d, m in A if b % 4 == 1 or d >= 2], 112, .46)
    for bar in range(8):
        s.hit("drum", lambda v, q: frame_drum(v, 0, q), 112 + bar * 4, None, .62)
        for b, v in ((2, .3), (3, .42), (3.5, .28)):
            s.hit("drum", lambda v, q: frame_drum(v, 1, q), 112 + bar * 4 + b, None, v)
    # coda: motif once more, far away
    coda = chart("Gadd9 | D/F# | Em7 Asus | D", 4)
    s.harp_arp(coda, 144, .56, "sparse"); s.pad("str", coda, 144, 55, 72, 4, .36, .8)
    s.bells(melody("D6:1 A6:2 G6:.5 F#6:.5 | A5:4 | r:4 | D6:1 F#6:1 A6:2"), 144, .5)
    return s.mix({"harp": -22, "str": -23, "flute": -19, "cello": -20, "vln": -24.5, "horn": -26, "cel": -28, "bass": -25, "drum": -27},
                 {"flute": .6, "cello": .45, "cel": .9, "drum": .4, "bass": .15, "horn": .8, "str": .6, "vln": .7})


def valley_day():
    s = Song("valley_day", 176, 70.4, 4, [(44, 48, .92), (92, 96, .9), (124, 128, .92), (164, 176, .74)])
    s.dyn = [(0, .6), (16, .74), (48, .62), (64, .78), (92, .9), (96, .95), (124, .85), (130, .6), (144, .74), (164, .74), (176, .45)]
    g = dict(inst=guitar, bus="gtr", p=-.3, lo=55, hi=71, root=43)
    intro = chart("G | Cmaj7 | G/B | D7sus", 4)
    s.harp_arp(intro, 0, .6, "pick", **g)
    A, Ac = part("valley_day", 0); B, Bc = part("valley_day", 1); br, brc = part("valley_day", 2); st, stc = part("valley_day", 3); E, Ec = part("valley_day", 4)
    s.harp_arp(Ac, 16, .62, "pick", **g); s.sing("flute", "flute", A, 16, .62, .2); s.pad("str", Ac, 16, 52, 69, 3, .30, .8)
    s.harp_arp(brc, 48, .5, "sparse", p=.1); s.bells(br, 48, .55); s.pad("str", brc, 48, 55, 74, 4, .32, 1.)
    s.harp_arp(Bc, 64, .6, "pick", **g); s.sing("cello", "cello", B, 64, .7, -.15); s.pad("str", Bc, 64, 57, 74, 4, .36, .7); s.bassline(Bc, 64, .5)
    s.bells(melody("r:15 D6:.5 G6:.5 | r:15 D6:.5 A6:.5"), 64, .4)
    s.harp_arp(Ac, 96, .66, "pick", **g); s.harp_arp(Ac, 96, .42, "up", p=.35, lo=62, hi=79, root=55)
    s.sing("flute", "flute", A, 96, .74, .2); s.pad("str", Ac, 96, 52, 74, 4, .42, .5, bass=43); s.bassline(Ac, 96, .55, beats=(0, 2))
    s.sing("cello", "cello", melody("G3:2 B3:2 | C4:2 E4:2 | B3:2 G3:2 | A3:2 F#3:2 | G3:2 D4:2 | E4:2 C4:2 | C4:2 A3:2 | B3:4"), 96, .42, -.15)
    s.harp_arp(stc, 128, .5, "sparse", p=.1); s.bells(st, 128, .52); s.pad("str", stc, 128, 55, 72, 3, .28, 1.)
    s.harp_arp(Ec, 144, .58, "pick", **g); s.sing("flute", "flute", E, 144, .52, .2); s.pad("str", Ec, 144, 52, 71, 4, .34, .8, bass=43)
    return s.mix({"gtr": -22, "str": -24, "flute": -19.5, "cello": -20, "cel": -22.5, "harp": -24, "bass": -26},
                 {"gtr": .3, "flute": .65, "cello": .5, "cel": .9, "bass": .15, "str": .6, "harp": .6}, 2.4)


def forest_calm():
    s = Song("forest_calm", 144, 72, 3, [(33, 36, .9), (57, 60, .9), (81, 84, .9), (105, 108, .9), (130, 144, .75)], .02)
    s.dyn = [(0, .6), (12, .72), (60, .74), (80, .9), (106, .8), (132, .62), (144, .42)]
    A, Ac = part("forest_calm", 0); M, Mc = part("forest_calm", 1); B, Bc = part("forest_calm", 2); T, Tc = part("forest_calm", 3)
    intro = chart("Em9 | A/E | Em9 | A/E", 3)
    s.harp_arp(intro, 0, .58, "three", root=40); s.pad("str", intro, 0, 55, 71, 3, .22, 1.2)
    s.harp_arp(Ac, 12, .58, "three", root=40); s.sing("flute", "flute", A, 12, .6, .2); s.pad("str", Ac, 12, 52, 67, 3, .28, .9)
    s.harp_arp(Mc, 36, .54, "three", root=43, lo=57, hi=76); s.bells(M, 36, .56); s.pad("str", Mc, 36, 55, 74, 4, .32, 1.1)
    s.harp_arp(Bc, 60, .54, "three", root=40); s.sing("cello", "cello", B, 60, .74, -.2); s.pad("str", Bc, 60, 59, 76, 4, .36, .9)
    s.bells(melody("r:11 F#6:1 | r:11 B5:1"), 60, .38)
    s.harp_arp(Ac, 84, .6, "three", root=40); s.sing("flute", "flute", A, 84, .7, .2); s.pad("str", Ac, 84, 52, 72, 4, .42, .6, bass=40)
    s.sing("cello", "cello", melody("E3:3 | C#3:2 E3:1 | D3:3 | F#3:3 | E3:3 | E3:2 A3:1 | G3:3 | F#3:3"), 84, .45, -.2)
    s.harp_arp(Tc, 108, .52, "three", root=43); s.bells(T, 108, .5); s.pad("str", Tc, 108, 55, 72, 3, .30, 1.)
    s.sing("flute", "flute", melody("r:9 A4:1 D5:2 | r:9 B4:3"), 108, .42, .2)
    out = chart("Em9 | A/E | Em9 | Em", 3)
    s.harp_arp(out[:3], 132, .5, "three", root=40); s.pad("str", out, 132, 55, 71, 3, .24, 1.)
    s.hit("harp", harp, 141, 40, .5); s.hit("harp", harp, 141.1, 59, .4); s.hit("harp", harp, 141.2, 64, .4); s.bells(melody("r:1 B5:1 E6:1"), 141, .4)
    return s.mix({"harp": -22.5, "str": -23, "flute": -19.5, "cello": -20, "cel": -21.5}, {"flute": .85, "cello": .6, "cel": 1.1, "str": .75, "harp": .6}, 3.4, 3600, .55)


def coast_highland():
    s = Song("coast_highland", 176, 81, 4, [(44, 48, .94), (76, 80, .92), (108, 112, .88), (156, 160, .92), (164, 176, .78)])
    s.dyn = [(0, .58), (16, .72), (48, .82), (80, .84), (106, 1), (112, 1), (142, .92), (146, .7), (160, .66), (176, .45)]
    A, Ac = part("coast_highland", 0); B, Bc = part("coast_highland", 1); H, Hc = part("coast_highland", 2)
    intro = chart("A | G/A | D/A | A", 4)
    s.harp_arp(intro, 0, .6, "up", root=45); s.pad("str", intro, 0, 57, 73, 4, .34, 1.2, bass=33 + 12)
    s.sing("horn", "horn", melody("r:4 | r:4 | D4:1 A4:2 G4:.5 F#4:.5 | E4:4"), 0, .5, .25)
    s.harp_arp(Ac, 16, .62, "up", root=45); s.sing("whis", "whistle", A, 16, .62, .15); s.pad("str", Ac, 16, 52, 69, 3, .34, .8, bass=45)

    def drums(at, bars, v):
        for k in range(bars):
            for b, kind, g in ((0, 0, 1), (1.5, 1, .5), (2, 0, .7), (3, 1, .6), (3.5, 1, .42)):
                s.hit("drum", lambda vv, q, kd=kind: frame_drum(vv, kd, q), at + 4 * k + b, None, v * g)
    s.harp_arp(Ac, 48, .66, "up", root=45); s.sing("whis", "whistle", A, 48, .74, .15); s.pad("str", Ac, 48, 52, 73, 4, .5, .5, bass=45); s.bassline(Ac, 48, .62, beats=(0, 2)); drums(48, 8, .5)
    s.sing("horn", "horn", melody("E4:4 | D4:4 | F#4:4 | E4:2 C#4:2 | A3:2 C#4:2 | D4:4 | F#4:2 D4:2 | E4:4"), 48, .42, .25)
    # B: violins soar, horn holds the thread, cello runs beneath
    s.harp_arp(Bc, 80, .66, "up", root=43); s.sing("vln", "fiddle", B, 80, .80, -.15); s.sing("vln", "fiddle", [(b, d, m - 12) for b, d, m in B], 80, .55, .1)
    s.pad("str", Bc, 80, 55, 76, 5, .6, .4, bass=40); s.bassline(Bc, 80, .66, beats=(0, 2)); drums(80, 8, .55)
    s.sing("horn", "horn", melody("C#4:4 | D4:2 F#4:2 | E4:4 | E4:2 G#4:2 | F#4:4 | F#4:2 D4:2 | D4:2 F#4:2 | E4:4"), 80, .55, .25)
    s.harp_arp(Ac, 112, .72, "up", root=45); s.sing("whis", "whistle", A, 112, .85, .15); s.sing("vln", "fiddle", A, 112, .7, -.15)
    s.pad("str", Ac, 112, 55, 76, 5, .66, .35, bass=38); s.bassline(Ac, 112, .74, beats=(0, 2)); drums(112, 8, .68)
    s.sing("cello", "cello", melody("A3:1 C#4:1 E4:2 | D4:1 B3:1 G3:2 | F#3:1 A3:1 D4:2 | C#4:2 E4:2 | A3:1 C#4:1 F#4:2 | F#4:2 D4:2 | D4:1 B3:1 F#3:2 | B3:2 G#3:2"), 112, .55, -.25)
    s.harp_arp(Hc, 144, .58, "sparse", root=45); s.sing("horn", "horn", H, 144, .62, .25); s.pad("str", Hc, 144, 55, 74, 4, .42, .9, bass=45)
    s.harp_arp(intro, 160, .52, "up", root=45); s.pad("str", intro, 160, 57, 73, 4, .32, 1.1, bass=45); s.sing("whis", "whistle", melody("E5:3 C#5:1 | B4:4 | A4:4 | A4:3 r:1"), 160, .4, .15)
    return s.mix({"harp": -23, "str": -21.5, "whis": -19.5, "vln": -20.5, "cello": -24.5, "horn": -22, "bass": -25, "drum": -24.5},
                 {"whis": .75, "vln": .75, "horn": .9, "str": .7, "drum": .5, "bass": .15, "cello": .5}, 3.0, 4200, .55)


def evening():
    s = Song("evening", 120, 60.6, 4, [(36, 40, .9), (68, 72, .9), (98, 104, .88), (110, 120, .74)], .02)
    s.dyn = [(0, .6), (8, .72), (40, .78), (68, .85), (72, .78), (104, .6), (120, .4)]
    A, Ac = part("evening", 0); B, Bc = part("evening", 1)
    intro = chart("F | Bbmaj7/F", 4)
    s.harp_arp(intro, 0, .5, "sparse", root=41); s.pad("str", intro, 0, 53, 69, 3, .22, 1.4)
    s.harp_arp(Ac, 8, .52, "open", root=41); s.bells([(b, d, m + 12) for b, d, m in A], 8, .55, .15); s.pad("str", Ac, 8, 53, 69, 3, .24, 1.2)
    s.harp_arp(Bc, 40, .5, "open", root=41, lo=57, hi=76); s.sing("cello", "cello", B, 40, .62, -.15); s.pad("str", Bc, 40, 57, 74, 4, .30, 1.1)
    s.harp_arp(Ac, 72, .54, "open", root=41); s.sing("flute", "flute", A, 72, .48, .2); s.pad("str", Ac, 72, 53, 72, 4, .32, 1., bass=41)
    s.bells([(b, d, m + 24) for b, d, m in A if d >= 2], 72, .36, .3)
    out = chart("Bbmaj7 | F/A | Gm7 Csus | F", 4)
    s.harp_arp(out[:-1], 104, .46, "sparse", root=41); s.pad("str", out, 104, 53, 70, 4, .26, 1.3); s.bells(melody("F5:1 C6:2 Bb5:.5 A5:.5 | C6:4 | r:4 | F5:1 A5:1 C6:2"), 104, .45)
    for i, m in enumerate((41, 53, 60, 65)):
        s.hit("harp", harp, 116 + i * .12, m, .45)
    return s.mix({"harp": -22.5, "str": -23, "flute": -20.5, "cello": -20, "cel": -20}, {"cel": .8, "flute": .8, "cello": .6, "str": .7, "harp": .6}, 3.2, 3000, .5, -20)


def competition():
    s = Song("competition", 480, 321, 6, [], .004)                    # beat = quaver, two dotted beats a bar, trotting
    s.dyn = [(0, .7), (48, .75), (144, .85), (238, .95), (242, .72), (288, .75), (380, 1), (470, 1), (480, .8)]
    A, Ac = part("competition", 0); B, Bc = part("competition", 1); C, Cc = part("competition", 2)
    vamp = chart("D | G/D | D | A | D | G | Em7 | A7", 6)
    form = [vamp, Ac, Ac, Bc, Bc, Ac, Cc, Cc, Ac, Bc]
    for k, ch in enumerate(form):
        at = k * 48
        quiet = k in (0, 5)
        s.harp_arp(ch, at, .60, "jig", 1, inst=guitar, bus="gtr", p=-.35, lo=54, hi=71, root=45)
        s.bassline(ch, at, .62 if quiet else .74, beats=(0, 3), root=40)
        if k in (2, 4, 7, 8, 9):
            s.pad("str", ch, at, 55, 74, 4, .42, .25)
        if k in (4, 6, 7, 9):
            s.harp_arp(ch, at, .5, "jig", 1, p=.35, lo=62, hi=79, root=57)
        for bar in range(8):
            fill = bar == 7
            for b, kind, g in ((0, 0, 1), (2, 1, .42), (3, 0, .72), (5, 1, .55)) + (((4, 1, .5),) if fill else ()):
                if k or bar >= 2:
                    s.hit("drum", lambda vv, q, kd=kind: frame_drum(vv, kd, q), at + bar * 6 + b, None, g * (.5 if quiet else .68), .05, .005)
            if k not in (0,):
                for b, g in enumerate((.8, .35, .55, .7, .35, .6)):
                    s.hit("shk", shaker, at + bar * 6 + b, None, g * (.5 if quiet else .7), .4, .005)
    s.bells(melody("r:42 E5:2 F#5:1 G5:2 A5:1"), 0, .6, inst=harp, bus="harp")
    s.sing("whis", "whistle", A, 48, .68, .15, .2); s.sing("whis", "whistle", A, 96, .74, .15, .2)
    under = [(b, 3, next(q for q in range(m - 3, 0, -1) if any(c[0] <= b < c[0] + c[1] and q % 12 in c[2] for c in Ac))) for b, _, m in A if b % 3 == 0]  # nearest chord tone below, on the beats
    s.sing("fid", "fiddle", under, 96, .5, -.2, .2)
    s.sing("fid", "fiddle", B, 144, .78, -.2, .2); s.sing("fid", "fiddle", B, 192, .82, -.2, .2); s.sing("whis", "whistle", B, 192, .6, .2, .2)
    s.bells([(b, d, m + 12) for b, d, m in A], 240, .52)
    s.sing("horn", "horn", [(b, d, m - 12) for b, d, m in C], 288, .66, .2, .2)
    s.sing("horn", "horn", [(b, d, m - 12) for b, d, m in C], 336, .7, .2, .2); s.sing("fid", "fiddle", C, 336, .74, -.2, .2)
    s.sing("whis", "whistle", A, 384, .85, .15, .2); s.sing("fid", "fiddle", A, 384, .7, -.2, .2)
    s.sing("fid", "fiddle", B, 432, .88, -.2, .2); s.sing("whis", "whistle", B, 432, .8, .2, .2)
    s.sing("horn", "horn", melody("D4:6 | D4:6 | E4:6 | C#4:6 | D4:6 | D4:6 | E4:3 C#4:3 | D4:5 r:1"), 432, .5, .2, .2)
    return s.mix({"gtr": -22, "bass": -23, "drum": -22, "shk": -31, "whis": -20, "fid": -20.5, "horn": -21.5, "str": -25, "harp": -25, "cel": -23},
                 {"gtr": .25, "bass": .1, "drum": .3, "shk": .2, "whis": .5, "fid": .5, "horn": .7, "cel": .7}, 1.7, 4800, .42)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if a == ["--lint"]:
        lint()
    else:
        for k in a or SCORE:
            y, target = globals()[k]()
            save_loop("music/" + k, y, target, 176)
