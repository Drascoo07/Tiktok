"""Monde 1, la nuit d'eau : monolithes au format des carreaux, eau noire, lune immense. Images 119 à 190 (visible dès le portail)."""
import numpy as np, math
from . import noyau as K, architecture as A
from ..animations.outils import *
from ..components import formes as F
from ..shaders import matieres as M
DEBUT, FIN, ENTREE, YP = 119, 189, 150, 76.
LW, LH, LE = 19., 28.5, 2.2; O = np.array([0, 0, 4.3]); LUNE = unit(np.array([.07, 1, .235])); g = np.random.default_rng(5)
# monolithes : allée libre au centre, tailles à queue lourde
_x, _y, _w, _a = [], [], [], []
for i in range(120):
    s = -1 if i % 2 else 1; y = 9 + 300 * (i / 120) ** 1.35 + g.uniform(-2, 2); w = 2.6 + 9 * g.uniform() ** 2.2 + y * .012; x = s * (4.6 + w * .5 + (y * .06 + 5) * g.uniform(0, 1) ** 1.5 * (1 + y * .03))
    if abs(y - YP) < 9 and abs(x) < LW * .5 + w + 1: x = s * (LW * .5 + w + 4)
    _x.append(x); _y.append(y); _w.append(w); _a.append(g.uniform(-.28, .28))
MX, MY, MW, MA = map(np.array, (_x, _y, _w, _a)); MH = MW * 1.5 * g.uniform(.8, 1.35, len(MW)); PENCHE = g.normal(0, .025, len(MW))

def cam(f):
    if f <= ENTREE: c = A.cam(f); return dict(c, pos=tuple(O + np.array(c['pos']) - [0, A.YP, 0]))
    y = float(courbe(f, [150, 151, 162, 175, 187, 191], [0, 1.45, 19.5, 45.5, YP, 86.4])); z = float(courbe(f, [150, 152, 164, 174, 187, 190], [4.3, 4.15, 1.55, 1.75, 6.2, 6.6])); x = 1.5 * math.sin((f - 150) * .085) * float(1 - doux(f, 168, 185)) * float(doux(f, 150, 156))
    v = np.array([-.05 * math.cos((f - 150) * .085) * float(doux(f, 150, 156)), 1, float(courbe(f, [150, 162, 175, 190], [0, .10, .10, .0]))]); return dict(pos=(x, y, z), vers=v, roulis=.10 * math.sin((f - 150) * .11) * float(1 - doux(f, 172, 186)), champ=float(courbe(f, [150, 164, 176, 187, 191], [90, 70, 72, 95, 95])), net=float(courbe(f, [150, 165, 187], [13, 26, 22])), ouv=float(courbe(f, [150, 160, 187], [.03, .07, .05])))

def comete(f):
    if f <= ENTREE: return O + A.comete(f) - [0, A.YP, 0]
    c = cam(f); av = float(courbe(f, [150, 160, 173], [A.comete(150)[1] - A.YP, 19, YP - 1.4 - cam(173)['pos'][1]])); y = c['pos'][1] + av if f < 173 else YP - 1.4; x = 2.4 * math.sin((f - 150) * .24) * float(doux(f, 152, 158) * (1 - doux(f, 165, 172)))
    z = float(courbe(f, [150, 159, 171, 173, 178], [4.3, .7, .7, 1.2, LH])); return np.array([x, y, z])

ouverture = lambda f: float(entree(f, 175.5, 188, 1.7)) * 1.28
MAT = {}
def construit(f):
    n = len(MX); R = np.einsum('nij,njk->nik', rot((0, 0, 1), MA), rot((0, 1, 0), PENCHE)); P = np.stack([MX, MY, MH * .5 - .6], -1); out = [F.carreaux(P, R, MW, MH, MW * .16, [MAT['pierre'], MAT['pierre']], MW * .012, MW * .03, 3, None, 'monolithes')]
    a = ouverture(f); s = np.array([-1, 1.]); Rp = rot((0, 0, 1), -s * a * 1.0); piv = np.stack([s * LW / 2, np.full(2, YP + LE / 2), np.full(2, LH / 2 - .5)], -1); P = piv + np.einsum('nij,nj->ni', Rp, np.stack([-s * LW / 4, 0 * s, 0 * s], -1)); out.append(F.carreaux(P, Rp, LW / 2 - .02, LH, LE, [MAT['pierre'], MAT['pierre']], .05, .08, 3, None, 'portes'))
    zz = np.linspace(-.4, LH - .6, 40); haut = comete(f)[2] if f >= 172 else -1; e = np.where(zz < haut, 26 * float(1 - doux(f, 180, 187)), 0); out.append(F.tubes(np.stack([np.zeros(40), np.full(40, YP - .06), zz], -1)[None], np.where(zz < haut, .05 + .05 * np.exp(-((zz - haut) / 3) ** 2), 0)[None], MAT['fente'], 6, {'emi': e[None], 'coul': np.broadcast_to([1., .16, .14], (1, 40, 3))}, 'fente'))
    s_ = np.linspace(0, 1, 26); tr = np.array([comete(f - 5.5 * q) for q in s_]); out.append(F.tubes(tr[None], (.10 * (1 - s_) ** 1.3 + .004)[None], MAT['trainee'], 6, {'emi': (60 * (1 - s_) ** 2)[None], 'coul': np.broadcast_to([1., .03, .04], (1, 26, 3))}, 'trainee')); out[-1].vis = dict(cam=False, ombre=False); return out

def ciel(N, d):
    c = N.m('MAXIMUM', N.vm('DOT_PRODUCT', d, tuple(LUNE)), 0.); z = N.n('SeparateXYZ', {0: d}).outputs[2]; l1 = N.m('MULTIPLY', N.m('POWER', c, 90.), .55); l2 = N.m('MULTIPLY', N.m('POWER', c, 9.), .16); bas = N.m('MULTIPLY', N.m('EXPONENT', N.m('MULTIPLY', N.m('ABSOLUTE', z), -5.)), .055)
    a = N.echelle((.62, .93, .93), l1); b = N.echelle((.20, .66, .76), l2); e = N.echelle((.13, .55, .66), N.m('ADD', bas, .008)); return N.vm('ADD', N.vm('ADD', a, b), e)

def scene(f, W, ech):
    s = K.vide((ciel, .0095)); K.reglages(W, ech, 160., noir=False); s.world = s.world; N = M.Noeuds(s.world.node_tree); d = N.n('NewGeometry').outputs['Incoming']; d = N.echelle(d, -1.); c = N.vm('DOT_PRODUCT', d, tuple(LUNE)); disque = N.rampe(c, math.cos(.158), math.cos(.1545))
    tx = N.n('TexNoise', {'Vector': d, 'Scale': 13., 'Detail': 7., 'Roughness': .62}).outputs[0]; crat = N.rampe(tx, .30, .68); lum = N.m('MULTIPLY', disque, N.m('ADD', .75, N.m('MULTIPLY', crat, 1.5))); N.relie(N.n('Background', {'Color': N.vm('ADD', ciel(N, d), N.echelle((.80, .97, .94), lum))}), N.n('OutputWorld').inputs['Surface'])
    MAT.update(pierre=M.laque('pierre', (.010, .013, .015), .24, coat=.6), fente=M.lumiere('fente'), trainee=M.lumiere('trainee')); MAT['fente'].cycles.emission_sampling = MAT['trainee'].cycles.emission_sampling = 'NONE'
    m, N = M._mat('eau'); geo = N.n('NewGeometry'); po = N.n('Mapping', {'Vector': geo.outputs['Position'], 'Scale': (1., .42, 1.)}); n1 = N.n('TexNoise', {'Vector': po, 'W': f * .035, 'Scale': .75, 'Detail': 5., 'Roughness': .55}, noise_dimensions='4D'); di = N.n('CameraData').outputs['View Distance']
    bu = N.n('Bump', {'Height': n1.outputs[0], 'Strength': N.m('ADD', N.m('MULTIPLY', N.m('EXPONENT', N.m('MULTIPLY', di, -.03)), .42), .05), 'Distance': .32}); M._fin(N, N.n('BsdfPrincipled', {'Base Color': (.001, .003, .004), 'Roughness': .035, 'IOR': 1.45, 'Normal': bu.outputs[0]})); K.objet(F.quad((0, 240, 0), np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0.]]).T, 900, 900, m, 'eau'))
    K.lots(construit, f); K.camera(cam, f); C = comete(f); K.point(C, .25, 5200 * (1 if f < 173 else 1.8), (1, .03, .04)); K.aire((60, 190, 95), (0, 40, 0), 70, 40, 260000, (.62, .92, .95), reflet=False)
    a = ouverture(f)
    if a > 0:
        jeu = LW * (1 - math.cos(a)) + LE * math.sin(a) * .0; K.objet(F.quad((0, YP + LE + .1, LH / 2 - .5), np.eye(3), max(jeu, .02), LH, M.trou())); K.aire((0, YP + LE + 1.5, 9), (0, 0, 0), max(jeu, .3), 20, 9000 * float(doux(f, 176, 184)), (.35, .45, 1.))
