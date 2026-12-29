"""Monde 3, l'instant : l'explosion causée par la comète, le temps qui se fige, puis la plongée dans un éclat de verre. Images 217 à 256."""
import numpy as np, math
from . import noyau as K
from ..animations.outils import *
from ..components import formes as F
from ..shaders import matieres as M
DEBUT, FIN, ENTREE = 217, 255, 217; g = np.random.default_rng(33); N = 1250; MOD = [(v * np.array([1.15, .16, 1.5]), *r) for v, *r in F.eclats_modeles(12, 3)]; AZ = [math.radians(a) for a in (-20, -8, 52, 60)]
temps = lambda f: float(courbe(f, [216, 217, 225, 230, 241, 246, 256], [-.6, .3, 8.2, 9.4, 10.1, 11.6, 22.]))     # temps de l'explosion : normal, figé, relancé
rayon = lambda v, T: .6 + v * (1 - np.exp(-np.maximum(T, 0) / 6.0)) + .035 * v * T
D = unit(g.normal(size=(N, 3))); V = 2.2 + 13 * g.uniform(size=N) ** 1.5; S = .06 + 1.15 * g.uniform(size=N) ** 4.2 + .14 * g.uniform(size=N); GR = 26; _a = np.linspace(-.55, 1.35, GR) + g.uniform(-.05, .05, GR); _z = np.where(np.arange(GR) % 2, 1, -1) * g.uniform(.28, .62, GR); D[:GR] = unit(np.stack([np.sin(_a) * 1., -np.cos(_a), _z], -1)); V[:GR] = g.uniform(4.6, 6.6, GR); S[:GR] = g.uniform(.55, 1.25, GR); AX = unit(g.normal(size=(N, 3))); W_ = g.uniform(-.5, .5, N); PH = g.uniform(0, 6.28, N); IM = g.integers(0, 12, N); TY = np.where(g.uniform(size=N) < .56, 0, np.where(g.uniform(size=N) < .6, 1, 2))
az_f = AZ[3]; HD = np.array([math.sin(az_f), -math.cos(az_f), 0.]); HV = 3.7                      # direction de l'éclat héros, face à la caméra finale
def heros(f):
    T = temps(f); P = HD * rayon(HV, T) + np.array([0, 0, 1]) * .9 * float(1 - doux(f, 238, 255)) + np.array([-HD[1], HD[0], 0]) * 1.5 * float(1 - doux(f, 236, 254)); a = float(1 - tres_doux(f, 232, 254)); return P, np.einsum('nij,njk->nik', rot((.3, .2, 1), [a * 1.25]), repere([-HD]))[0]
def cam(f):
    f = max(f, 216.5); az = float(courbe(f, [217, 225, 241, 256], AZ)); r = float(courbe(f, [217, 219, 225, 236, 243], [3.0, 5.4, 9.8, 9.2, 8.7])); P = np.array([math.sin(az) * r, -math.cos(az) * r, 1.4 * math.sin((f - 217) * .09) * float(1 - doux(f, 240, 254))]); H = heros(f)[0]; k = float(entree(f, 239, 255, 1.9)); P1 = P * 1.; 
    if k > 0: Q = heros(255)[0]; e = -unit(-HD); P1 = mix(P, Q + e * 8.7 * (1 - k) ** 1.0 * 0 + (P - Q) * (1 - k), min(k * 1.6, 1) if k < 1 else 1)
    if f > 255: P1 = heros(255)[0] - HD * (f - 255) * 1.5
    v = -P; v = unit(v) * float(1 - doux(f, 240, 252)) + unit(-HD) * float(doux(f, 240, 252)); q = math.exp(-max(f - 217, 0) / 3.) * .10; return dict(pos=tuple(P1 + q * np.array([math.sin(f * 2.9), math.cos(f * 2.1), math.sin(f * 3.7)])), vers=v, roulis=.32 * math.sin((f - 217) * .083) * float(1 - doux(f, 240, 254)), champ=float(courbe(f, [217, 225, 241, 255], [92, 74, 66, 88])), net=float(np.linalg.norm(P1 - H)) * float(doux(f, 236, 244)) + (np.linalg.norm(P1) - 2.5) * float(1 - doux(f, 236, 244)) + .3, ouv=.075)
def comete(f): return np.array([0, 0, 0.]) if f < 243 else heros(f)[0] - HD * float(courbe(f, [243, 249, 256], [-heros(243)[0] @ -HD, 1.5, 4.]))
MAT = {}
def plaque(f):
    """L'éclat héros : un morceau de carreau brisé, poli."""
    a = np.array([[-1.5, -2.5], [.6, -2.9], [1.7, -1.2], [1.35, .9], [1.8, 2.3], [.2, 3.0], [-1.1, 2.2], [-1.75, .3]]) * .78; k = len(a); P, R = heros(f); t = .09; o = []
    for y, s in ((-t, .965), (-t * .45, 1), (t * .45, 1), (t, .965)): o.append(np.c_[a[:, 0] * s, np.full(k, y), a[:, 1] * s])
    return np.concatenate(o) @ R.T + P, k
def construit(f):
    T = temps(f); r = rayon(V, T); P = D * r[:, None]; c = np.array(cam(f)['pos']); d = P - c; q = np.linalg.norm(d, axis=1); P = P + unit(d) * (np.maximum(1.9 - q, 0) ** 1.0)[:, None]; axe_ = -HD; q = P - c; al = q @ axe_; pe = q - al[:, None] * axe_; m = np.linalg.norm(pe, axis=1); dh = float((heros(f)[0] - c) @ axe_); devant = (al > 0) & (al < dh + .3); P = P + pe / np.maximum(m, 1e-3)[:, None] * (np.maximum(2.6 - m, 0) * devant * float(doux(f, 233, 241)))[:, None]      # rien ne masque la porte
    R = np.einsum('nij,njk->nik', rot(AX, W_ * T * 1.4 + PH), rot(AX[:, [1, 2, 0]], PH * 3)); s = S * np.clip(T / 1.5 + .2, 0, 1); out = []
    for t, m in ((0, 'obsidienne'), (1, 'verre'), (2, 'or')): i = np.where(TY == t)[0]; out.append(F.eclats(MOD, IM[i], P[i], R[i], s[i] * (1 if t < 2 else .55), MAT[m], None, m))
    p, k = plaque(f); lo, st = [], []
    for a in range(3):
        for i in range(k): j = (i + 1) % k; st.append(len(lo)); lo += [a * k + i, a * k + j, (a + 1) * k + j, (a + 1) * k + i]
    out.append(F.Lot(p, np.array(lo), np.array(st), 0, MAT['tranche'], {}, False, 'heros')); return out
def scene(f, W, ech):
    s = K.vide(); K.reglages(W, ech, 40.); MAT.update(obsidienne=M.laque('obsidienne', (.014, .011, .010), .16, coat=0.), verre=M.fume('eclat', (.62, .55, .48), .05, ior=1.7), tranche=M.metal('tranche', (.95, .9, .85), .08)); MAT['or'] = M.metal('or', (1., .56, .17), .22)
    K.lots(construit, f); K.camera(cam, f); T = temps(f); e = 1.4 * math.exp(-T / 3.5) + .55; K.point((0, 0, 0), .45, 15000 * e, (1, .48, .15)); m = M.lumiere('coeur', (1., .66, .30), 1.); m.cycles.emission_sampling = 'NONE'; v, u = np.meshgrid(np.linspace(0, np.pi, 24), np.linspace(0, 2 * np.pi, 40, endpoint=False)); S_ = np.stack([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v)], -1); b = 1 + .22 * bruit(S_ * 2.2 + T * .12); K.objet(F.grille(S_ * (.46 * b * (1 - math.exp(-T / 1.2)))[..., None], m, True, {'emi': 9 * e * (.45 + .9 * np.clip(bruit(S_ * 3.7 + 5 + T * .1) + .5, 0, 1.4))}), ombre=False)
    c = np.array(cam(f)['pos']); fr = M.carton('contre', (.45, .62, 1), 1., 1.6, .5); fr.cycles.emission_sampling = 'NONE'; x = np.cross(unit(-c), [0, 0, 1])
    for q, w in ((x * 16 - c * .4, 5.), (-x * 15 + c * .3 + np.array([0, 0, 9]), 2.2)): K.objet(F.ecran(q, repere(-q), 12, 20, fr, w), cam=False, ombre=False)
    if f >= 240: p, k = plaque(f); K.objet(F.Lot(p[k:2 * k] * 1., np.arange(k), np.array([0]), 0, M.trou(), {}, False, 'trou'))
