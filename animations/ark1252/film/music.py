"""
Synthesised soundtrack (no samples, no licensed music): 120 BPM, one bar = 2 s, every shot starts on a beat.
    python music.py out.wav s01 s02 ... s14      # the shot list sets the arrangement, length and ending
"""
import sys, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
DUR = dict(s01=4, s02=4, s03=4, s04=5, s05=3, s06=6, s07=3, s08=3, s09=5, s10=3, s11=4, s12=6, s13=6, s14=3.5)
#             pad  arp  bass kick hat clap
MIX = dict(s01=(.8, .35, 0, 0, 0, 0), s02=(.9, .6, .8, 1, .3, 0), s03=(.9, .8, .9, 1, .6, 0), s04=(1, .9, .55, 0, .15, 0), s05=(.9, .8, .9, 1, .7, .6),
           s06=(.8, 1, 1, 1, .8, .8), s07=(.8, 1, 1, 1, .8, .8), s08=(.9, 1, 1, 1, .8, .8), s09=(.9, .5, .5, 0, .5, 0), s10=(.9, 1, 1, 1, .8, .8),
           s11=(1.1, .7, .5, 0, .35, 0), s12=(.8, 1, 1, 1, .8, .8), s13=(.9, .6, .8, .55, .4, 0), s14=(0, 0, 0, 0, 0, 0))
m2f = lambda m: 440 * 2 ** ((m - 69) / 12)
CH = [(50, [62, 66, 69, 76]), (47, [59, 62, 66, 69]), (43, [59, 62, 66, 69]), (45, [57, 62, 64, 69])]      # D  Bm7  Gmaj7  Asus4, counted back from the end card
rng = np.random.default_rng(1252)
T = lambda d: np.arange(int(d * SR)) / SR

def filt(x, kind, f, order=2): return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x)
class Bus:
    def __init__(s, n): s.b = np.zeros((2, n + SR * 4))
    def add(s, x, t, g=1.0, pan=0.0):
        i = int(t * SR)
        if i < 0: x = x[-i:]; i = 0
        x = x[:s.b.shape[1] - i]; a = (pan + 1) * np.pi / 4
        s.b[0, i:i + len(x)] += x * g * np.cos(a) * 1.414; s.b[1, i:i + len(x)] += x * g * np.sin(a) * 1.414

def pad(f, d, bright=1.7, ph=0):
    t = T(d + .9); x = sum(np.sin(2 * np.pi * f * k * t * (1 + dt) + k * ph + dt * 900) / k ** bright for k in range(1, 9) for dt in (-.0022, .0019))
    return x * np.clip(t / .35, 0, 1) * np.clip((d + .9 - t) / .9, 0, 1) ** 1.5 * .5
def pluck(f, d=.55, b=4.2):
    t = T(d); return (np.sin(2 * np.pi * f * t + b * np.exp(-t * 14) * np.sin(4 * np.pi * f * t)) + .25 * np.sin(4 * np.pi * f * t) * np.exp(-t * 12)) * np.exp(-t * 8.5) * np.clip(t / .003, 0, 1) * np.clip((d - t) / .05, 0, 1)
def bass(f, d): t = T(d); return np.tanh(1.5 * (np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .12 * np.sin(6 * np.pi * f * t))) * np.clip(t / .008, 0, 1) * np.clip((d - t) / .06, 0, 1) * np.exp(-t * 1.6)
def kick(): t = T(.32); return np.sin(2 * np.pi * (47 * t + 95 / 34 * (1 - np.exp(-34 * t)))) * np.exp(-t * 11) + .25 * filt(rng.normal(size=len(t)), "high", 2500) * np.exp(-t * 260)
def hat(d=.05): t = T(d + .03); return filt(rng.normal(size=len(t)), "high", 8200) * np.exp(-t / d * 3.2)
def clap(): t = T(.22); return filt(rng.normal(size=len(t)), "band", [1100, 3800]) * (np.exp(-t * 30) + .6 * np.exp(-np.abs(t - .012) * 300))
def noise_sweep(d, f0, f1, peak=.75):          # moving-band noise: whoosh, air, riser
    t = T(d); n = rng.normal(size=len(t)); out = np.zeros_like(n); K = 14
    for k in range(K):
        c = f0 * (f1 / f0) ** (k / (K - 1)); w = np.exp(-((t / d * (K - 1) - k) / 1.3) ** 2); out += filt(n, "band", [c * .72, min(c * 1.38, 20000)]) * w
    u = t / d; return out * np.where(u < peak, (u / peak) ** 1.8, np.clip((1 - u) / (1 - peak), 0, 1) ** 1.4)
def boom(d=2.2, f=41): t = T(d); return np.sin(2 * np.pi * (f * t + 55 / 9 * (1 - np.exp(-9 * t)))) * np.exp(-t * 2.4) * np.clip(t / .004, 0, 1)
def metal(freqs, d, dec): t = T(d); return sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * dec * (1 + .35 * i)) / (1 + .4 * i) for i, f in enumerate(freqs)) * np.clip(t / .0008, 0, 1)
def clack():                                    # latch on the DIN rail
    x = metal([1870, 2930, 4410, 6230], .22, 38) * .5; y = metal([240, 410, 655], .22, 30); n = filt(rng.normal(size=len(x)), "band", [900, 6000]) * np.exp(-T(.22) * 85)
    z = np.zeros(int(.3 * SR)); z[:len(x)] += .55 * (x + n); o = int(.045 * SR); z[o:o + len(x)] += (x * .8 + y + n * 1.1); return z
def seat(): x = filt(rng.normal(size=int(.12 * SR)), "band", [500, 3800]) * np.exp(-T(.12) * 70); return x + .6 * metal([310, 720, 1480], .12, 45)
def blip(m, d=.7): t = T(d); f = m2f(m); return (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * f * 2.005 * t) * np.exp(-t * 9)) * np.exp(-t * 7) * np.clip(t / .004, 0, 1)

def build(shots):
    st, t = [], 0.0
    for s in shots: st.append((s, t)); t += DUR[s]
    N = int(round(t * SR)); total = t; mus, dr, fx, wet = Bus(N), Bus(N), Bus(N), Bus(N)
    end = next((a for s, a in st if s == "s14"), total); mix = lambda x: next((MIX[s] for s, a in reversed(st) if x >= a - 1e-6), MIX["s14"]); at = {s: a for s, a in st}
    chord = lambda x: CH[int(round((np.floor((x - end) / 2 + 1e-6)))) % 4]
    x = end
    while x > 1e-6: x -= 2                      # bars are laid back from the end card so that it always lands on D
    bars = np.arange(x, end - 1e-6, 2.0)
    for b in bars:
        root, notes = chord(b); d = 2.0
        if b + d <= 0: continue
        for i, n in enumerate([root + 12] + notes):
            for q in (0, 1):
                g = mix(max(b, 0) + q)[0]; mus.add(pad(m2f(n), 1.0, 1.75, i), b + q, .036 * g, (-.6, .5, -.3, .6, 0)[i]); wet.add(pad(m2f(n), 1.0, 2.0, i + 2), b + q, .020 * g, (.6, -.5, .3, -.6, 0)[i])
    seq = [0, 2, 1, 3, 2, 4, 1, 3, 0, 2, 4, 3, 1, 2, 4, 3]
    kicks = []; k, hatv = kick(), None
    for i in range(int(end * 8 + 1e-6)):
        tt = i / 8; p, a, ba, ki, ha, cl = mix(tt); shot = next(s for s, q in reversed(st) if tt >= q - 1e-6); loc = tt - at[shot]; root, notes = chord(tt); pos = i % 16
        six = shot in ("s04", "s11"); tones = notes + [notes[1] + 12]
        if a and (i % 2 == 0 or six or pos in (3, 11)):
            if shot == "s01" and i % 4: continue
            if shot == "s13" and 2.15 < loc < 2.8: continue
            v = pluck(m2f(tones[seq[pos]] + (12 if six else 0)), .5, 4.0); g = a * (.080 if six else .110) * (1.0 if pos % 4 == 0 else .72); pn = .55 * np.sin(i * 1.7)
            mus.add(v, tt, g, pn); wet.add(v, tt, g * .5, -pn)
            for e in (1, 2, 3): mus.add(v, tt + .375 * e, g * .36 ** e * 1.1, pn * (-1) ** e)
        if ba and pos in (0, 3, 6, 8, 11, 14): mus.add(bass(m2f(root - (0 if root < 46 else 12)), .30 if pos in (3, 11) else .42), tt, .088 * ba)
        if shot == "s09" and loc >= 2.5: ki, ha, cl = .9, .7, .5
        if ki and pos % 4 == 0: dr.add(k, tt, .24 * ki); kicks.append(tt)
        if ha and i % 2 == 0: dr.add(hat(.028 if pos % 4 == 0 else .05), tt, (.115) * ha * (1.25 if pos % 4 == 2 else .7), .25)
        if ha > .5 and i % 2: dr.add(hat(.018), tt, .055 * ha, -.3)
        if cl and pos in (4, 12): c = clap(); dr.add(c, tt, .24 * cl); wet.add(c, tt, .12 * cl)
    def S(x, t, g, pan=0, w=.5): fx.add(x, t, g, pan); wet.add(x, t, g * w, -pan)
    for s, a in st:
        root, notes = chord(a)
        if s == "s01": S(noise_sweep(3.98, 260, 6500, .985), a, .055); S(boom(2.6, 36), a + .15, .15)
        if s == "s02": S(boom(), a, .36); S(metal([587, 880, 1174, 1760], 2.2, 2.2), a, .050, .2, 1.2)
        if s == "s03": S(seat(), a + .28, .16, .2); S(noise_sweep(2.3, 320, 2100, .55), a + .35, .10, .3)
        if s == "s04": S(boom(1.8, 38), a, .20); tt = T(1.3); S(np.sin(2 * np.pi * (73 * tt + 26 * tt ** 2)) * (tt / 1.3) ** 2 * np.clip((1.3 - tt) / .2, 0, 1), a + .05, .10); S(boom(2.0, 44), a + .98, .28); [S(blip(n + 12, 1.4), a + .98 + .03 * i, .040, (-.5, .5, -.2, .3)[i], 1.4) for i, n in enumerate(notes)]
        if s == "s05": S(seat(), a + .93, .42, .1); S(noise_sweep(1.35, 1700, 300, .6), a + 1.25, .08); S(seat(), a + 2.52, .36); S(boom(.7, 52), a + 2.52, .20)
        if s == "s06": [S(blip(m, .6), a + q, .085, p, .9) for q, m, p in ((.5, 74, -.4), (1.4, 78, -.1), (2.5, 81, .1), (3.75, 78, .3), (4.45, 86, .5))]
        if s == "s07": S(noise_sweep(1.0, 500, 1800, .5), a, .065, -.4); S(blip(78, .6), a + .85, .085, .1, .9); S(blip(81, .6), a + 1.95, .085, -.4, .9)
        if s == "s08": [S(blip(m, .7), a + .55 + .28 * i, .08, p, .9) for i, (m, p) in enumerate(((74, -.6), (78, 0), (81, .6)))]
        if s == "s09": S(noise_sweep(1.9, 260, 1500, .7), a, .10, -.5); S(clack(), a + 2.40, .62, .2, .35); S(boom(.6, 55), a + 2.45, .30); S(blip(74, .5), a + 2.75, .06, .2, .9); S(blip(81, .8), a + 2.87, .06, .2, .9)
        if s == "s10": [S(blip(m, .35), a + q, .07, p, .6) for q, m, p in ((.3, 81, 0), (.65, 78, .4), (1.0, 86, -.3))]
        if s == "s11": S(noise_sweep(4.2, 700, 3800, .45), a - .1, .060, .3, .8)
        if s == "s12": S(noise_sweep(1.3, 1500, 380, .5), a + .1, .08, .2); S(seat(), a + .15, .16); [S(blip(m, .5), a + q, .07, p, .8) for q, m, p in ((1.75, 74, .3), (2.05, 78, .6), (2.4, 81, -.1), (3.85, 86, -.5))]
        if s == "s13":
            tt = T(.55); S(np.sin(2 * np.pi * (330 * tt - 190 * tt ** 2)) * np.exp(-tt * 5) * np.clip(tt / .005, 0, 1), a + 2.2, .13, .3, .8); S(blip(74, .5), a + 2.9, .08, .3, .9); S(blip(81, .9), a + 3.03, .08, .3, .9)
        if s == "s14":
            S(boom(2.6), a, .32)
            for i, n in enumerate((38, 50, 57, 62, 66, 69, 76)):
                t_ = T(3.4); v = pad(m2f(n), 2.6, 1.9, i) * np.exp(-T(3.5) * .75); S(v, a, .060, (-.5, .5, -.3, .3, -.6, .6, 0)[i], .9)
            for i, n in enumerate((74, 78, 81, 88)): S(blip(n, 1.6), a + .125 * i, .055, (-.5, .4, -.2, .3)[i], 1.4)
        if s not in ("s01", "s02", "s14") and a > 0 and shots.index(s) and s in ("s06", "s09", "s12", "s13"): S(noise_sweep(.9, 400, 5200, .97), a - .9, .055)
    if "s14" in at and end > 0: S(noise_sweep(1.4, 400, 6000, .98), end - 1.4, .060)
    n = mus.b.shape[1]; duck = np.ones(n); tk = np.arange(int(.30 * SR)) / (.30 * SR)
    for q in kicks: i = int(q * SR); duck[i:i + len(tk)] = np.minimum(duck[i:i + len(tk)], .50 + .50 * tk ** .8)
    ir_t = T(2.0); ir = np.stack([filt(rng.normal(size=len(ir_t)), "band", [220, 6500]) * np.exp(-ir_t * 3.1) for _ in (0, 1)]); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
    rev = np.stack([fftconvolve(wet.b[c], ir[c])[:n] for c in (0, 1)])
    y = (mus.b * duck + dr.b + fx.b + rev * .85 * (.6 + .4 * duck))[:, :N]
    y = np.stack([filt(c, "high", 28) for c in y]); fo = int(.55 * SR); y[:, -fo:] *= np.linspace(1, 0, fo) ** 1.3; y[:, :240] *= np.linspace(0, 1, 240)
    y = y + .55 * np.stack([filt(c, 'high', 3200, 1) for c in y])          # gentle presence shelf
    y = np.tanh(y * 1.05 / np.percentile(np.abs(y), 99.9)) * .85
    return y

if __name__ == "__main__":
    y = build(sys.argv[2:]); print(f"{y.shape[1] / SR:.2f}s peak {np.abs(y).max():.2f}")
    with wave.open(sys.argv[1], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y.T * 32767).astype("<i2").tobytes())
