"""Bande-son originale, 48 kHz stéréo, écrite sur les numéros d'image de src/timeline.json et src/audio/reperes.json.
  son.py exports/bande-son.wav        musique, impacts, souffles et textures ; -14 LUFS, crête réelle < -1 dBTP"""
import sys, os, json, subprocess, re, numpy as np
from scipy.signal import fftconvolve, butter, sosfilt, sosfiltfilt, stft, istft, resample_poly
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SR, DUR = 48000, 15.0; N = int(SR * DUR); Q = 4 * SR; J = json.load(open(f'{R}/src/audio/reperes.json')); C = json.load(open(f'{R}/src/camera/choregraphie.json')); g = np.random.default_rng(2024); T = lambda f: f / 30.
BUS = {k: np.zeros((N + Q, 2)) for k in ('musique', 'pouls', 'impacts', 'souffles', 'textures', 'salle', 'halle')}
def pose(bus, x, t, gain=1., pan=0., salle=0., halle=0.):
    """Pose un son à la seconde t ; pan -1..1 (nombre ou courbe) ; envois vers deux réverbérations."""
    x = np.asarray(x, float); x = np.stack([x, x], 1) if x.ndim == 1 else x; p = (np.clip(pan, -1, 1) + 1) * np.pi / 4; L, D = np.cos(p) * 1.414, np.sin(p) * 1.414; x = x * np.stack([np.broadcast_to(L, len(x)), np.broadcast_to(D, len(x))], 1) * gain; i = int(round(t * SR))
    if i < 0: x, i = x[-i:], 0
    x = x[:N + Q - i]
    for b, k in ((bus, 1), ('salle', salle), ('halle', halle)):
        if k: BUS[b][i:i + len(x)] += x * k
tps = lambda d: np.arange(int(d * SR)) / SR
def env(n, a=.004, r=.05): e = np.ones(n); a, r = int(a * SR), int(r * SR); e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2; return e
filtre = lambda x, f, t='low', o=2: sosfilt(butter(o, f, t, fs=SR, output='sos'), x, axis=0)
def souffle(d, fc, larg, amp, graine=0):
    """Bruit dont la hauteur, la largeur (octaves) et la force suivent des courbes u -> valeur, u de 0 à 1."""
    n = int(d * SR); r = np.random.default_rng(graine); o = []
    for _ in range(2):
        f, t, Z = stft(r.normal(size=n + 4096), SR, nperseg=1024, noverlap=768); u = np.clip(t / d, 0, 1)[None]; w = np.exp(-.5 * (np.log2(np.maximum(f, 20)[:, None] / fc(u)) / larg(u)) ** 2) / np.sqrt(np.maximum(fc(u) * larg(u), 30) / 1000); o.append(istft(Z * w, SR, nperseg=1024, noverlap=768)[1][:n])
    u = np.arange(n) / n; return np.stack(o, 1) * (amp(u) * env(n, .003, .02))[:, None] * 3
def nappe(notes, d, fc, amp, det=.006, graine=0, harm=36):
    """Accord en dents de scie désaccordées, brillance fc(u) en Hz, sans repliement."""
    n = int(d * SR); m = n // 4 + 1; tm = np.arange(m) * 4 / SR; u = tm / d; r = np.random.default_rng(graine); o = np.zeros((m, 2)); F = fc(u)
    for f0 in notes:
        for k in range(5):
            fr = f0 * (1 + det * (k - 2) / 2 * (1 + .1 * r.normal())); ph = r.uniform(0, 6.28); vib = .0015 * np.sin(2 * np.pi * (4.2 + .5 * k) * tm + k) / 4.2 * f0; v = np.zeros(m)
            for h in range(1, min(harm, int(5600 / fr)) + 1): v += np.sin(h * (2 * np.pi * fr * tm + ph + vib)) / h / (1 + (h * fr / F) ** 4)
            p = (k - 2) * .38; o += v[:, None] * np.array([1 - p, 1 + p]) * .5
    x = resample_poly(o, 4, 1, axis=0)[:n]; return x * (amp(np.arange(n) / n))[:, None] * .09 / np.sqrt(len(notes))
def sub(d, f0, f1, tau=.06, chute=.5, sat=1.6): t = tps(d); ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / tau)) / SR; return np.tanh(sat * np.sin(ph) * np.exp(-t / chute)) * env(len(t), .002, .08)
def cloche(f, d=1.6, ind=1.4, r=2.76): t = tps(d); return np.sin(2 * np.pi * f * t + ind * np.exp(-t * 6) * np.sin(2 * np.pi * f * r * t)) * np.exp(-t * 3.2 / d) * env(len(t), .001, .05)
def lit(nom, vit=1.):
    sr, x = wavfile.read(f'{R}/src/audio/matiere/{nom}.wav'); x = x.astype(float) / (32768 if x.dtype == np.int16 else 2147483648 if x.dtype == np.int32 else 1); x = np.stack([x, x], 1) if x.ndim == 1 else x; x = resample_poly(x, SR, sr, axis=0) if sr != SR else x
    k = np.abs(x).max(1); k = np.argmax(k > .12 * k.max()) if nom in ('loquet', 'relais', 'portail', 'tambour', 'explosion', 'glace', 'ampoule', 'enclume', 'cran', 'tinte', 'verre', 'chrono') else 0; x = x[max(0, k - 48):]      # l'attaque tombe sur l'image
    if vit != 1: i = np.arange(0, len(x) - 1, vit); x = np.stack([np.interp(i, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
    return x / np.abs(x).max()
def bruit_impact(d, fc, tau): t = tps(d); return filtre(g.normal(size=(len(t), 2)), fc) * np.exp(-t / tau)[:, None] * env(len(t), .001, .05)[:, None]
def impact(t, force=1., f0=140, f1=36, metal=1., halle=.5, grave=1.):
    pose('impacts', sub(2.2, f0, f1, .055, .55), t, .85 * force * grave); pose('impacts', bruit_impact(1.2, 2400, .07), t, .35 * force, halle=halle); pose('impacts', bruit_impact(1.6, 240, .22), t, .9 * force, halle=.2)
    if metal: pose('impacts', lit('portail', .55), t, .42 * force * metal, halle=halle); pose('impacts', lit('tambour', .6), t, .35 * force * metal, halle=halle); pose('impacts', lit('explosion', .8), t, .55 * force, halle=.2)
inverse = lambda x: x[::-1]
D1, A1, D2, A2, Bb1, F2, D3, F3, G3, A3, Bb3, C4, D4, E4, F4, G4, A4, C5, D5, E5, F5, A5, D6 = 36.71, 55., 73.42, 110., 58.27, 87.31, 146.83, 174.61, 196., 220., 233.08, 261.63, 293.66, 329.63, 349.23, 392., 440., 523.25, 587.33, 659.25, 698.46, 880., 1174.66
monte = lambda a, b, p=1.: (lambda u: a * (b / a) ** (np.asarray(u) ** p)); cst = lambda v: (lambda u: v + 0 * np.asarray(u, float)); arc = lambda a, b: (lambda u: np.clip(u / a, 0, 1) ** 1.5 * np.clip((1 - u) / b, 0, 1) ** 1.5)

# ── Plan 1 : le noir, le point, le clic, l'architecture qui se dessine
pose('musique', nappe([D1, D2, A1], 2.62, monte(90, 520, 2), lambda u: .15 + 1.15 * u ** 1.6, graine=1), 0, 1.0, halle=.25); pose('souffles', souffle(2.5, monte(260, 700), cst(1.1), lambda u: .05 + .10 * u, 3), 0, .5)
for k, f in ((0, 3), (1, 9)): pose('pouls', sub(.5, 70, 46, .03, .12, 1.2), T(f), .28 + .1 * k)
def clic(t, force=1.):
    """La signature sonore du film : un vrai relais, sec, suivi d'un souffle de salle immense. Le même au début et à la fin."""
    pose('textures', lit('loquet', 1.15)[:int(.2 * SR)], t - .004, .95 * force, salle=.25, halle=.35); pose('textures', filtre(lit('relais', .9), 180, 'high')[:int(1.2 * SR)], t - .004, .55 * force, halle=.5); pose('impacts', sub(1.4, 92, 41, .04, .34, 1.2), t, .62 * force); pose('textures', cloche(D6, 2.4, .8, 1.41), t, .055 * force, halle=.9)
clic(T(15)); pose('souffles', souffle(1.9, monte(5200, 240, .5), cst(.7), lambda u: np.exp(-u * 4), 5), T(15), .34, halle=.5)
for i, (f, p) in enumerate(((D5, -.7), (A5, .6), (F5, -.3), (D6, .4))): d = 1.75 - .18 * i; t = tps(d); x = np.sin(2 * np.pi * np.cumsum(f * (1 - .5 * np.exp(-t * 5))) / SR + .6 * np.sin(2 * np.pi * 5.1 * t)) * arc(.25, .5)(t / d); pose('textures', x, T(18 + 5 * i), .035, np.linspace(p, -p * .2, len(x)), halle=.9)
for i, f in enumerate(J['naissances'][::2]): n = (D4, F4, A4, C5, D5, E5, A5)[int(g.integers(7))]; pose('textures', cloche(n * (2 if g.uniform() < .4 else 1), .9, 1.8, 3.5), T(f), .012 + .022 * i / 96, g.uniform(-.9, .9), halle=.6); pose('textures', lit('tinte', g.uniform(.8, 1.5))[:int(.12 * SR)], T(f), .05 + .06 * i / 96, g.uniform(-.9, .9), salle=.3)
for k in range(4): pose('pouls', sub(.45, 88, 44, .03, .13, 1.4), T(30 + 15 * k - (0 if k < 3 else 0)), .30 + .09 * k)
pose('souffles', souffle(.95, monte(220, 5200, 1.6), cst(.8), lambda u: u ** 3, 7), T(75) - .95, .50); pose('textures', inverse(lit('verre', .8))[-int(.7 * SR):], T(75) - .7, .30, halle=.3)
# ── Plan 2 : l'onde rouge, les clones, la suspension, le verrouillage, l'accélération
impact(T(75), 1.05, 165, 36, 1., .55); pose('impacts', lit('glace', .8), T(75.5), .45, halle=.4); pose('impacts', lit('ampoule', .75), T(76), .30, halle=.4)
pose('souffles', souffle(1.25, monte(6000, 160, .55), cst(.9), lambda u: np.exp(-u * 3.4), 9), T(75), .60, halle=.4)
for i in range(70): u = (i / 70) ** .75; pose('textures', lit('cran', 1.1 + 1.3 * u)[:int(.05 * SR)], T(77 + 24 * u), .20 * (1 - .45 * u), g.uniform(-.9, .9), salle=.35)
pose('musique', nappe([D2, A2, D3, F3], 1.75, monte(380, 300), lambda u: .8 * np.exp(-u * 1.6) + .1, graine=2), T(75), .9, halle=.4)
for i, f in enumerate(J['verrous']): pose('textures', lit('loquet', .85 + .5 * i / 33)[:int(.09 * SR)], T(f), .16 + .16 * i / 33, .8 * np.sin(i * 1.9), salle=.3)
for i, f in enumerate(np.concatenate([np.arange(105, 135, 7.5), np.arange(135, 150, 3.75)])): pose('pouls', sub(.32, 120, 49, .025, .10, 2.), T(f), .42 + .025 * i)
arp = [D3, A3, D4, F4, C4, A3, F4, A4]
def pluck(f, d=.22, br=2600, gra=0): return nappe([f], d, lambda u: 180 + br * np.exp(-u * 5), lambda u: np.exp(-u * 4.2) * np.clip(u * 60, 0, 1), .009, gra, 24)
for i in range(24): u = i / 24; pose('musique', pluck(arp[i % 8] * (1 if i < 16 else 2), .2, 500 + 4200 * u ** 2, i), T(105 + 1.875 * i), .50 + .75 * u, .5 * (-1) ** i, halle=.18)
for i, f in enumerate(J['portails']): d = .42 - .26 * i / 11; pose('souffles', souffle(d, lambda u: 900 * 2 ** (1.7 - 3.2 * np.asarray(u)) , cst(.55), arc(.5, .42), 20 + i), T(f) - d * .5, .42 + .30 * i / 11, np.linspace(-.9, .9, int(d * SR)) * (-1) ** i, salle=.2)
pose('souffles', souffle(1.5, monte(150, 6500, 1.8), cst(.75), lambda u: u ** 2.6, 11), T(150) - 1.5, .62); pose('musique', nappe([D3, A3, D4], 1.0, monte(300, 5200, 2), lambda u: u ** 2.5, .014, 4), T(150) - 1., .80)
# ── Monde 1 : la nuit d'eau
impact(T(150), .85, 110, 34, .35, .6); pose('impacts', lit('plonge', .6), T(150), .60, halle=.5); pose('impacts', lit('plouf', .7), T(151), .55, halle=.5); pose('souffles', souffle(1.35, monte(2600, 170, .35), cst(.8), lambda u: np.exp(-u * 2.2), 13), T(150), .52)
pose('musique', nappe([Bb1, F2, D3, A3, C4], 1.36, lambda u: 420 + 700 * u, arc(.08, .10), .008, 5), T(150), 1.15, halle=.5)
for f, n in ((156, A5), (163, F5), (168, D6)): pose('textures', cloche(n, 2., .7, 1.41), T(f), .07, g.uniform(-.7, .7), halle=1.)
for f in (165, 180): pose('pouls', sub(.6, 96, 40, .04, .2, 1.5), T(f), .55)
for q in range(5): pose('textures', lit('verre', .62 + .13 * q)[:int(.30 * SR)], T(173 + 1.1 * q), .13 + .02 * q, .5 * (-1) ** q, halle=.35)      # les cinq portails de la grande porte s'allument
pose('textures', lit('verre', .45), T(173), .32, halle=.5); pose('souffles', souffle(.5, monte(300, 5200), cst(.45), lambda u: u ** 1.2 * (1 - u ** 8), 14), T(173), .42); pose('impacts', lit('portail', .42)[int(.05 * SR):int(1.0 * SR)], T(175), .42, halle=.35)
# ── Monde 2 : la ville-machine
impact(T(187), .72, 150, 41, .4, .25); vil = [D3, D4, A3, F4, D3, C4, A3, G4]
for i in range(16): t = T(187 + 1.875 * i); pose('musique', pluck(vil[i % 8], .20, 3800, 40 + i), t, 1.05, .55 * (-1) ** i, salle=.15); pose('musique', pluck(D2, .12, 900, 60 + i), t, .85 if i % 4 else 1.1)
for f in (195, 210): pose('pouls', sub(.42, 165, 44, .028, .16, 2.4), T(f), .85); pose('textures', bruit_impact(.12, 9000, .02), T(f), .10)
for i in range(16): pose('textures', filtre(g.normal(size=int(.035 * SR)), 7000, 'high') * np.exp(-tps(.035) * 130), T(187 + 1.875 * i), .10 if i % 2 else .05, .4 * (-1) ** (i // 2))
n = int(1.0 * SR); pose('souffles', souffle(1.0, lambda u: 500 + 1500 * np.sin(np.pi * np.asarray(u)), cst(.6), arc(.5, .5), 15), T(187), .55, np.sin(np.linspace(0, 2 * np.pi, n)))
pose('souffles', souffle(.55, monte(250, 7000, 1.5), cst(.8), lambda u: u ** 2.4, 16), T(217) - .55, .62); pose('impacts', inverse(lit('enclume', .7))[-int(.45 * SR):], T(217) - .45, .28)
# ── Monde 3 : l'explosion, puis le temps figé : presque rien, une note tenue
impact(T(217), 1.15, 190, 33, 1., .7); pose('impacts', lit('ampoule', .6), T(217), .50, halle=.6); pose('impacts', lit('glace', .6), T(218), .40, halle=.6)
pose('souffles', souffle(.42, monte(5000, 300, .5), cst(1.), lambda u: (1 - u) ** 2, 17), T(217), .75)
d = T(245) - T(223); t = tps(d); pose('musique', sum(np.sin(2 * np.pi * f * t + .4 * np.sin(2 * np.pi * (.9 + k * .37) * t)) * a for k, (f, a) in enumerate(((D6 * 2, .20), (A5 * 2, .16), (E5 * 2, .10), (D5, .20)))) * arc(.12, .30)(t / d), T(223), .060, halle=1.2)
for k, f in enumerate((226, 233.5, 241)): pose('textures', lit('chrono', .5)[:int(.3 * SR)], T(f), .38 - .06 * k, (-.5, .5, 0)[k], halle=.7)
for i in range(26): pose('textures', cloche(D6 * 2 ** (g.uniform(0, 1.4)), .8, .6, 3.1), T(224 + 18 * g.uniform()), .012, g.uniform(-1, 1), halle=.9)
pose('souffles', souffle(.42, monte(300, 6000, 1.2), cst(.7), lambda u: u ** 1.8, 18), T(243), .55); pose('impacts', inverse(lit('ampoule', .8))[-int(.4 * SR):], T(255) - .4, .40); pose('textures', lit('verre', 1.3), T(254.6), .40, halle=.6)
# ── Monde 4 : le rêve liquide
impact(T(255), .55, 96, 43, 0., .5, .8); pose('musique', nappe([F2, C4 / 2, A3, C4, E4, G4, A4], 1.02, lambda u: 900 + 2600 * u, lambda u: np.clip(u * 9, 0, 1) * (1 + .25 * u), .007, 6), T(255), 1.55, halle=.55)
for i, n_ in enumerate((A4, C5, E5, G4 * 2, A5, E5 * 2, D6, C5 * 2)): pose('textures', cloche(n_, 1.6, .5, 2.), T(255 + 3.75 * i), .085, .7 * np.sin(i * 2.2), halle=.9)
pose('textures', filtre(lit('bulles', .8), 900), T(256), .32, .3, halle=.4); pose('textures', lit('plouf', 1.3), T(268), .28, -.4, halle=.6)
for f in (255, 270): pose('pouls', sub(.5, 110, 43.65, .03, .18, 1.6), T(f), .60)
# ── Plan 4 : arrêt net, fissures, aspiration, les murs
pose('impacts', lit('glace', 1.), T(285), .85, halle=.30); pose('impacts', bruit_impact(.25, 5000, .03), T(285), .45, salle=.4); pose('impacts', sub(.9, 70, 30, .05, .22, 1.8), T(285), .75)
for i, f in enumerate(J['fissures'][::2]): pose('textures', lit('glace', g.uniform(1.1, 2.2))[int(.02 * SR):int(.10 * SR)], T(f - 4), .22, g.uniform(-.9, .9), salle=.3)
d = T(343) - T(288); pose('souffles', souffle(d, monte(120, 4800, 1.5), lambda u: 1.1 - .4 * np.asarray(u), lambda u: .10 + .9 * u ** 1.7, 21), T(288), .60, .85 * np.sin(np.linspace(0, 1, int(d * SR)) ** 1.7 * 2 * np.pi * 5))
pose('musique', nappe([A1, A2, D3, E4 / 2, A3, D4], d, monte(160, 4200, 1.6), lambda u: .12 + 1.2 * u ** 1.5, .010, 7), T(288), 1.30, halle=.35)
t = tps(d); u = t / d; pose('musique', sum(np.sin(2 * np.pi * np.cumsum(55 * 2 ** ((k + 1.6 * u) % 6)) / SR) * np.sin(np.pi * ((k + 1.6 * u) % 6) / 6) ** 2 for k in range(6)) * u ** 1.4, T(288), .13, halle=.3)
for i, f in enumerate((300, 307.5, 315, 322.5, 326.25, 330, 333.75, 335.6, 337.5, 339.4, 341.2)): k = i / 10; pose('impacts', sub(.5, 135, 46 + 6 * k, .03, .17, 2.4), T(f), .55 + .28 * k); pose('impacts', lit('portail', .7 + .5 * k)[:int(.5 * SR)], T(f), .20 + .16 * k, .5 * (-1) ** i, halle=.35); pose('impacts', lit('enclume', .5 + .25 * k)[:int(.5 * SR)], T(f), .10 + .07 * k, -.5 * (-1) ** i, halle=.4)
for i, f in enumerate(J['murs'][::3]): pose('textures', lit('cran', g.uniform(.6, 1.1))[:int(.08 * SR)], T(f), .15 + .12 * i / 80, g.uniform(-.8, .8), salle=.3)
pose('impacts', sub(.8, 120, 36, .04, .3, 2.2), T(343), .85); pose('souffles', souffle(.56, monte(3800, 130, .8), cst(.7), lambda u: (1 - u) ** 1.2, 22), T(343), .55, halle=.3); pose('souffles', souffle(.40, monte(200, 7500, 1.4), cst(.6), lambda u: u ** 3.2, 23), T(359.2) - .40, .62)
# ── Plan 5 : l'impact du logo, le même clic, les mondes qui défilent dans les lettres
impact(T(360), 1.45, 175, D1, 1., .85); pose('impacts', sub(3., 60, D1, .1, 1.1, 1.3), T(360), .60)
pose('musique', nappe([D1, D2, A2, D3, A3, D4, E4, A4], 3.0, lambda u: 260 + 5200 * np.exp(-u * 3.2), lambda u: np.clip(u * 90, 0, 1) * np.exp(-u * 1.55) * np.clip((1 - u) * 5, 0, 1), .008, 8), T(360), 2.3, halle=.65)
clic(T(375), .85)
for i in range(23): pose('textures', lit('tinte', 1. + .5 * (i % 3) / 3)[:int(.08 * SR)], T(390 + 13 * i / 23), .12, -.75 + 1.5 * i / 23, salle=.35); pose('textures', cloche((D5, A5, D6, E5 * 2)[i % 4], .5, .6, 3.), T(392 + 15 * i / 23), .016, -.75 + 1.5 * i / 23, halle=.7)
pose('textures', cloche(D5, 2.2, .5, 2.), T(412), .10, 0, halle=.8); pose('textures', cloche(A4, 2.2, .5, 2.), T(412), .08, 0, halle=.8)

# ── Mixage : réverbérations, effacement de la musique sous les impacts, limiteur
def reponse(d, grave, aigu, pre, graine):
    n = int(d * SR); r = np.random.default_rng(graine); t = np.arange(n) / SR; x = np.zeros((n, 2))
    for lo, hi, tau in ((90, 500, grave), (500, 2500, (grave + aigu) / 2), (2500, 9000, aigu)): x += sosfiltfilt(butter(2, (lo, hi), 'band', fs=SR, output='sos'), r.normal(size=(n, 2)), axis=0) * np.exp(-t / tau)[:, None]
    x *= np.minimum(t / .012, 1)[:, None]; x = np.concatenate([np.zeros((int(pre * SR), 2)), x]); return x / np.sqrt((x ** 2).sum(0))
rev = lambda x, h: np.stack([fftconvolve(x[:, c], h[:, c])[:len(x)] for c in (0, 1)], 1)
sal, hal = rev(BUS['salle'], reponse(.7, .12, .06, .006, 1)), rev(BUS['halle'], reponse(3.6, .75, .32, .022, 2)); efface = np.ones(N + Q)
for f, p in ((75, .75), (150, .6), (187, .5), (217, .85), (255, .35), (285, .97), (360, .55)) + tuple((x, .45) for x in (195, 210, 270, 315, 330)): i = int(T(f) * SR); t = np.arange(N + Q - i) / SR; efface[i:] *= 1 - p * np.exp(-t / (.16 if f != 285 else .11))
coupe = np.ones(N + Q)                      # l'arrêt brutal : la réverbération et la musique tombent avec l'image
i = int(T(285) * SR); coupe[i:i + int(.09 * SR)] = np.linspace(1, .12, int(.09 * SR)); j = int(T(292) * SR); coupe[i + int(.09 * SR):j] = .12; coupe[j:j + int(.4 * SR)] = np.linspace(.12, 1, int(.4 * SR)); i = int(T(356) * SR); coupe[i:int(T(360) * SR)] *= np.linspace(1, .05, int(T(360) * SR) - i)
gel = np.interp(np.arange(N + Q) / SR, [0, T(219), T(226), T(242), T(243.5)], [1, 1, .16, .16, 1])       # le temps figé : l'explosion s'éteint d'un coup, reste la note
BUS['impacts'] *= gel[:, None]; BUS['pouls'] *= gel[:, None]; hal *= (.35 + .65 * gel)[:, None]
mus = BUS['musique'] * (efface * coupe)[:, None]; NIV = dict(musique=1.65, pouls=.58, impacts=.62, souffles=.62, textures=1.45, salle=.42, halle=.62); pist = dict(musique=mus, pouls=BUS['pouls'], impacts=BUS['impacts'], souffles=BUS['souffles'], textures=BUS['textures'], salle=sal, halle=hal * (coupe * (.4 + .6 * efface))[:, None]); mix_ = sum(v * NIV[k] for k, v in pist.items())[:N]
mix_ = sosfiltfilt(butter(2, 26, 'high', fs=SR, output='sos'), mix_, axis=0); bas = sosfiltfilt(butter(2, 120, fs=SR, output='sos'), mix_, axis=0); mix_ = mix_ - bas + bas.mean(1, keepdims=True); mix_[-int(.30 * SR):] *= np.cos(np.linspace(0, np.pi / 2, int(.30 * SR)))[:, None] ** 2
def limite(x, gain, plaf=10 ** (-1.6 / 20)):
    x = np.tanh(x * gain * .9) / .9 * .55 + x * gain * .45; h = np.abs(resample_poly(x, 4, 1, axis=0)).max(1)[:4 * N].reshape(-1, 4).max(1); w = int(.004 * SR); r = np.minimum(1, plaf / np.maximum(maximum_filter1d(h, 2 * w + 1), 1e-9)); s = r.copy(); a = np.exp(-1 / (.09 * SR))
    b = -maximum_filter1d(-r, w); y = np.empty_like(b); v = 1.
    for i, q in enumerate(b): v = q if q < v else a * v + (1 - a) * q; y[i] = v
    return x * uniform_filter1d(y, w)[:, None]
def ecrit(p, x): wavfile.write(p, SR, np.round(np.clip(x, -1, 1) * 8388607).astype(np.int32) * 256)
def mesure(p): s = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; s = s[s.rindex('Summary'):]; return float(re.search(r'I:\s+(-?[\d.]+)', s)[1]), float(re.search(r'Peak:\s+(-?[\d.]+)', s)[1]), float(re.search(r'LRA:\s+([\d.]+)', s)[1])
out = sys.argv[1] if len(sys.argv) > 1 else f'{R}/exports/bande-son.wav'; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); G = .5 / np.sqrt((mix_ ** 2).mean()) * .35
for _ in range(5):
    y = limite(mix_, G); ecrit(out, y); I, P, L = mesure(out); print(f'gain {G:.2f} : {I} LUFS, crête {P} dBTP, dynamique {L} LU'); 
    if abs(I + 14) < .15: break
    G *= 10 ** ((-14 - I) / 20)
if '--pistes' in sys.argv:
    for k, v in pist.items(): ecrit(out.replace('.wav', f'-{k}.wav'), v[:N] * NIV[k] * G)
print('niveau par piste (dB efficace) :', {k: round(20 * np.log10(np.sqrt((v[:N] ** 2).mean()) * NIV[k] * G + 1e-9), 1) for k, v in pist.items()})
