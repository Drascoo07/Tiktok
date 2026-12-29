"""Monde 2, la ville-machine : canyon de blocs laqués vivants, tubes de lumière que la comète allume à son passage. Images 175 à 217."""
import numpy as np, math
from . import noyau as K, nuit_d_eau as A
from ..animations.outils import *
from ..components import formes as F
from ..shaders import matieres as M
DEBUT, FIN, ENTREE = 176, 217, 187
X, Z, L, CU, CV = 6.4, 9.8, 78., 1.9, 2.85; g = np.random.default_rng(11); O = np.array([0, 0, -1.2])
P0, NN, HH = [], [], []           # centre de cellule sur la paroi, normale entrante, axe de hauteur du bloc
for s in (-1, 1):
    for z in np.arange(-3, 4) * CV:
        for y in np.arange(-4, L, CU): P0.append((s * X, y, z)); NN.append((-s, 0, 0)); HH.append((0, 0, 1))
    for x in np.arange(-3, 4) * CU:
        for y in np.arange(-4, L, CV): P0.append((x, y, s * (Z + .2))); NN.append((0, 0, -s)); HH.append((0, 1, 0))
P0, NN, HH = map(np.array, (P0, NN, HH)); n = len(P0); h1, h2, h3 = g.uniform(size=(3, n)); RB = repere(NN, HH); FOND = 61.

def cam(f):
    if f <= ENTREE: c = A.cam(f); q = A.cam(ENTREE)['pos']; return dict(c, pos=tuple(O + np.array(c['pos']) - q))
    y = float(courbe(f, [187, 188, 200, 212, 218], [0, 1.75, 21.0, 38.5, 47.5])); k = float(doux(f, 187, 200)); return dict(pos=(.9 * math.sin((f - 187) * .13) * float(doux(f, 187, 194) * (1 - doux(f, 206, 216))), y, O[2] * (1 - k)), vers=(.06 * math.sin((f - 187) * .16) * float(1 - doux(f, 206, 214)), 1, 0), roulis=A.cam(ENTREE)['roulis'] * (1 - k) + math.pi * float(doux(f, 187, 216)),
        champ=float(courbe(f, [187, 200, 209, 217], [95, 96, 84, 40])), net=float(courbe(f, [187, 200, 217], [18, 12, 10])), ouv=.035)

def comete(f):
    if f < 178: return np.array([0, -8 + (f - 176) * 4, 0.])
    c = cam(min(f, 214)); av = float(courbe(f, [178, 187, 200, 211, 214], [24, 14, 11, 13, FOND - .5 - cam(214)['pos'][1]])); a = (f - 187) * .30; r = 1.6 * float(doux(f, 187, 194) * (1 - doux(f, 204, 212))); return np.array([r * math.cos(a), c['pos'][1] + av, O[2] * float(1 - doux(f, 187, 200)) + r * 1.3 * math.sin(a)])

def relief(f):
    """Hauteur de chaque bloc : grandes vagues, paliers francs, puis fermeture en iris."""
    y = P0[:, 1]; q = np.stack([y * .075 - f * .055, P0[:, 0] * .16 + f * .012, P0[:, 2] * .16], -1); v = .5 + .5 * np.clip(bruit(q) * 1.7, -1, 1); m = 1.0 + 2.1 * v ** 1.6 + .55 * h1 * np.sin(f * .16 + h2 * 6.28) + 1.3 * (h3 > .93)
    cot = np.abs(NN[:, 0]) > .5; maxi = np.where(cot, X + .1, Z + .3); d = np.where(cot, np.abs(P0[:, 2]) / Z, np.abs(P0[:, 0]) / X); arr = 47.5 + 9 * h1; f_ = doux(f, 203 + 5 * h2, 214 + 3 * h2) * (y > 50.5); rond = maxi - (.75 + 2.4 * h3) * (1 - .3 * float(lin(f, 208, 217))) - .2 * d
    return mix(np.maximum(m, .2), np.maximum(rond, 1), f_)

CY, VI, BL = np.array([.05, .62, 1.]), np.array([.26, .07, 1.]), np.array([.62, .8, 1.]); MAT = {}
def construit(f):
    h = relief(f); cot = np.abs(NN[:, 0]) > .5; W, H = np.full(n, CU - .10), np.full(n, CV - .10); P = P0 + NN * (h / 2 - .6)[:, None]; out = [F.carreaux(P, RB, W, H, h + 1.2, [MAT['laque'], MAT['laque']], .05, .10, 2, None, 'blocs')]
    yc = comete(f)[1]; d = P0[:, 1] - yc; act = 1 / (1 + np.exp(np.clip(d * .55, -40, 40))); choc = 10 * np.exp(-((d + 2) / 3.2) ** 2); typ = np.where((h1 < .60)[:, None], CY, np.where((h1 < .74)[:, None], VI, BL)); e = (act * (1.2 + 3.2 * h3 ** 2) + .55 * choc) * (1 + .3 * np.sin(f * .9 + h3 * 40) * (h3 > .8))
    face = lambda i, u, v, z=.012: P0[i] + NN[i] * (h[i] + z)[:, None] + HH[i] * v[:, None] + RB[i][:, :, 0] * u[:, None]
    # rails de lumière : posés sur l'arête des blocs, parallèles à la course, donc nets à pleine vitesse
    lg = np.where(cot, CU, CV) - .10; ax = np.where(cot[:, None], RB[:, :, 0], HH); la = np.where(cot, CV, CU) - .10; tr_ = np.cross(NN, ax); i = np.where(h2 < .34)[0]; Rr = repere(NN[i], tr_[i])
    for sg in (-1, 1):
        k = i if sg > 0 else i[h3[i] > .55]; q = Rr if sg > 0 else Rr[h3[i] > .55]; Pk = P0[k] + NN[k] * (h[k] + .02)[:, None] + tr_[k] * (sg * (la[k] / 2 - .10))[:, None]; out.append(F.carreaux(Pk, q, lg[k] - .10, .045, .05, [MAT['tube'], MAT['tube']], .008, .02, 1, {'emi': 2.6 * e[k], 'coul': typ[k]}, 'rails'))
    # anneaux : quelques sections entières s'allument quand la comète les franchit
    m = np.where((np.floor(P0[:, 1] / CV).astype(int) % 5 == 0) & (h2 > .34) & (h3 > .25))[0]; ea = 7 * np.exp(-np.maximum(-d[m] - 1, 0) / 9.) * (d[m] < -1); out.append(F.cadres(face(m, 0 * m, 0 * m), RB[m], W[m] - .22, H[m] - .22, [MAT['tube'], MAT['tube']], .020, .03, .05, 2, {'emi': ea + .02, 'coul': typ[m]}, None, 'anneaux', .02))
    out.append(F.quad((0, FOND, 0), np.eye(3), 40, 40, MAT['laque'], 'fond')); s_ = np.linspace(0, 1, 26); tr = np.array([comete(f - 5 * q) if f - 5 * q >= 178 else comete(178) for q in s_]); out.append(F.tubes(tr[None], (.10 * (1 - s_) ** 1.3 + .004)[None], MAT['trainee'], 6, {'emi': (45 * (1 - s_) ** 2)[None], 'coul': np.broadcast_to([1., .03, .04], (1, 26, 3))}, 'trainee')); out[-1].vis = dict(cam=False, ombre=False); return out

def ciel(N, d):
    c = N.m('MAXIMUM', N.vm('DOT_PRODUCT', d, (0, 1, 0)), 0.); return N.vm('ADD', N.echelle((.05, .10, .55), N.m('MULTIPLY', N.m('POWER', c, 5.), .16)), (.0015, .002, .010))

def scene(f, W, ech):
    s = K.vide((ciel, .022)); K.reglages(W, ech, 90.); s.render.motion_blur_shutter = .25; MAT.update(laque=M.laque('laque', (.055, .066, .125), .24, coat=.6), tube=M.lumiere('tube'), trainee=M.lumiere('trainee')); MAT['trainee'].cycles.emission_sampling = MAT['tube'].cycles.emission_sampling = 'NONE'
    K.lots(construit, f); K.camera(cam, f); y0 = cam(f)['pos'][1]; vi = float(1 - doux(f, 212, 217)); K.aire((0, y0 + 30, 0), (0, y0, 0), 7, 11, 5200 * vi * float(1 - doux(y0 + 30, 50, FOND - .7)), (.20, .42, 1.), reflet=False); K.aire((0, y0 - 5, 0), (0, y0 + 20, 0), 8, 14, 1900 * vi, (.55, .25, 1.), reflet=False); K.point(comete(f), .2, 700, (1, .03, .04)); ch = float(entree(f, 208, 217, 2.5))
    if ch > 0: K.point(comete(214) - [0, 1.5, 0], .8, 60000 * ch, (1, .62, .26))
