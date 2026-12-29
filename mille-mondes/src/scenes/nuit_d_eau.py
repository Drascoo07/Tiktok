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
MX, MY, MW, MA = map(np.array, (_x, _y, _w, _a)); MH = MW * 1.5 * g.uniform(.8, 1.35, len(MW)); PENCHE = g.normal(0, .025, len(MW)); LUIT = np.where(g.uniform(size=len(MW)) < .55, g.uniform(.35, 1., len(MW)), 0.); TEINTE = np.array([(.35, .85, 1.), (.75, .95, 1.), (1., .72, .42)])[g.choice(3, len(MW), p=(.5, .35, .15))]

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
    # chaque monolithe est une porte close : deux cadres gravés et un rai de lumière qui filtre au milieu
    dev = lambda q: P + np.einsum('nij,nj->ni', R, np.stack([0 * MW, -MW * .08 - q, 0 * MW], -1))
    for e_, lg in ((.78, .05), (.56, .035)): out.append(F.cadres(dev(MW * .012), R, MW * e_, MH * (1 - (1 - e_) * .62), [MAT['pierre'], MAT['pierre']], MW * lg, MW * .05, MW * .03, 2, None, None, 'gravures'))
    ix = np.where(LUIT > 0)[0]; bat = 1 + .25 * np.sin(f * .11 + ix * 2.3); out.append(F.carreaux((P + np.einsum('nij,nj->ni', R, np.stack([0 * MW, -MW * .08 - .015, -MH * .10], -1)))[ix], R[ix], MW[ix] * .011 + .012, MH[ix] * .62, .03, [MAT['fente'], MAT['fente']], .001, .004, 1, {'emi': 3.4 * LUIT[ix] * bat, 'coul': TEINTE[ix]}, 'rais'))
    a = ouverture(f); s = np.array([-1, 1.]); Rp = rot((0, 0, 1), -s * a * 1.0); piv = np.stack([s * LW / 2, np.full(2, YP + LE / 2), np.full(2, LH / 2 - .5)], -1); P = piv + np.einsum('nij,nj->ni', Rp, np.stack([-s * LW / 4, 0 * s, 0 * s], -1)); out.append(F.carreaux(P, Rp, LW / 2 - .02, LH, LE, [MAT['pierre'], MAT['pierre']], .05, .08, 3, None, 'portes'))
    # la grande porte : portails emboîtés en relief, solidaires des battants ; ils s'allument du centre vers le bord quand la comète frappe (image 173)
    for q in range(5):
        wk, hk = 1.5 + 1.62 * q, 3.2 + 2.3 * q; ep = .30; av = float(np.exp(-max(f - 173 - 1.1 * q, 0) / 5.) * (f >= 173 + 1.1 * q)); L_, C_ = [], []
        for i, sx in enumerate(s):
            for (x0, z0, w0, h0) in ((sx * wk, 0, ep, 2 * hk + ep), (sx * (wk / 2 + .03), hk, wk - .06, ep), (sx * (wk / 2 + .03), -hk, wk - .06, ep)): L_.append((i, x0 - sx * LW / 2, z0, w0, h0))
        i_ = np.array([l[0] for l in L_]); a_ = np.array([l[1:] for l in L_], float)
        for dy, k_, mt, at in ((.10, 1., 'pierre', None), (.27, .22, 'fente', {'emi': np.full(len(L_), 18 * av), 'coul': np.broadcast_to([1., .03, .04], (len(L_), 3))})):
            if mt == 'fente' and av < .01: continue
            Q = piv[i_] + np.einsum('nij,nj->ni', Rp[i_], np.stack([a_[:, 0], np.full(len(L_), -LE / 2 - dy), a_[:, 1]], -1)); fin_ = np.minimum(a_[:, 2], a_[:, 3]) < 1; out.append(F.carreaux(Q, Rp[i_], np.where(a_[:, 2] < a_[:, 3], a_[:, 2] * k_, a_[:, 2]), np.where(a_[:, 2] < a_[:, 3], a_[:, 3], a_[:, 3] * k_), .34 if mt == 'pierre' else .05, [MAT[mt], MAT[mt]], .03, .02, 2, at, f'relief-{mt}-{q}'))
    serre = float(doux(f, 182, 186.4)); zl = cam(f)['pos'][2]; zz = np.linspace(mix(-.4, zl - .3, serre), mix(LH - .6, zl + .3, serre), 40)   # le trait se rassemble en un point : la comète du monde suivant
    haut = comete(f)[2] if f >= 172 else -1; e = np.where(zz < haut, mix(26 * float(1 - doux(f, 180, 187)), 16, serre), 0); fuseau = mix(1, np.sqrt(np.sin(np.pi * np.linspace(.02, .98, 40))), serre); out.append(F.tubes(np.stack([np.zeros(40), np.full(40, YP - .06), zz], -1)[None], np.where(zz < haut, (.05 + .05 * np.exp(-((zz - haut) / 3) ** 2)) * fuseau, 0)[None], MAT['fente'], 6, {'emi': e[None], 'coul': np.broadcast_to([1., .16, .14], (1, 40, 3))}, 'fente'))
    s_ = np.linspace(0, 1, 26); tr = np.array([comete(f - 5.5 * q) for q in s_]); out.append(F.tubes(tr[None], (.10 * (1 - s_) ** 1.3 + .004)[None], MAT['trainee'], 6, {'emi': (60 * (1 - s_) ** 2)[None], 'coul': np.broadcast_to([1., .03, .04], (1, 26, 3))}, 'trainee')); out[-1].vis = dict(cam=False, ombre=False); return out

def ciel(N, d):
    c = N.m('MAXIMUM', N.vm('DOT_PRODUCT', d, tuple(LUNE)), 0.); z = N.n('SeparateXYZ', {0: d}).outputs[2]; l1 = N.m('MULTIPLY', N.m('POWER', c, 90.), .55); l2 = N.m('MULTIPLY', N.m('POWER', c, 9.), .16); bas = N.m('MULTIPLY', N.m('EXPONENT', N.m('MULTIPLY', N.m('ABSOLUTE', z), -5.)), .055)
    a = N.echelle((.62, .93, .93), l1); b = N.echelle((.20, .66, .76), l2); e = N.echelle((.13, .55, .66), N.m('ADD', bas, .008)); return N.vm('ADD', N.vm('ADD', a, b), e)

def pierre():
    """Pierre noire mouillée : grandes dalles jointes, cannelures fines, coulures qui changent le reflet."""
    m, N = M._mat('pierre'); q = N.n('SeparateXYZ', {0: N.n('TexCoord').outputs['Object']}); u = N.m('ADD', q.outputs[0], N.m('MULTIPLY', q.outputs[1], .31)); v = N.n('CombineXYZ', {0: q.outputs[2], 1: u, 2: 0.})
    dalle = N.n('TexBrick', {'Vector': v, 'Scale': 1., 'Mortar Size': .035, 'Mortar Smooth': .25, 'Brick Width': 4.6, 'Row Height': 1.55, 'Color1': (.85, .85, .85), 'Color2': (1, 1, 1), 'Mortar': (0, 0, 0)}).outputs[0]
    coul = N.n('TexNoise', {'Vector': N.n('CombineXYZ', {0: N.m('MULTIPLY', u, 1.7), 1: N.m('MULTIPLY', q.outputs[2], .10), 2: q.outputs[1]}), 'Scale': 1.4, 'Detail': 6., 'Roughness': .6}).outputs[0]
    gros = N.n('TexNoise', {'Vector': N.n('TexCoord').outputs['Object'], 'Scale': 2.2, 'Detail': 7., 'Roughness': .62}).outputs[0]
    bu = N.n('Bump', {'Height': N.m('ADD', dalle, N.m('MULTIPLY', gros, .22)), 'Strength': .55, 'Distance': .10}); rug = N.m('ADD', .10, N.m('MULTIPLY', N.rampe(coul, .36, .66), .34))
    M._fin(N, N.n('BsdfPrincipled', {'Base Color': N.mixc(dalle, (.003, .004, .005), (.016, .020, .023)), 'Roughness': rug, 'Coat Weight': .5, 'Coat Roughness': .08, 'Normal': bu.outputs[0]})); return m

def scene(f, W, ech):
    s = K.vide((ciel, .0095)); K.reglages(W, ech, 160., noir=False); s.world = s.world; N = M.Noeuds(s.world.node_tree); d = N.n('NewGeometry').outputs['Incoming']; d = N.echelle(d, -1.); c = N.vm('DOT_PRODUCT', d, tuple(LUNE)); disque = N.rampe(c, math.cos(.158), math.cos(.1545))
    tx = N.n('TexNoise', {'Vector': d, 'Scale': 13., 'Detail': 7., 'Roughness': .62}).outputs[0]; crat = N.rampe(tx, .30, .68); lum = N.m('MULTIPLY', disque, N.m('ADD', .75, N.m('MULTIPLY', crat, 1.5))); N.relie(N.n('Background', {'Color': N.vm('ADD', ciel(N, d), N.echelle((.80, .97, .94), lum))}), N.n('OutputWorld').inputs['Surface'])
    MAT.update(pierre=pierre(), fente=M.lumiere('fente'), trainee=M.lumiere('trainee')); MAT['fente'].cycles.emission_sampling = MAT['trainee'].cycles.emission_sampling = 'NONE'
    m, N = M._mat('eau'); geo = N.n('NewGeometry'); po = N.n('Mapping', {'Vector': geo.outputs['Position'], 'Scale': (1., .42, 1.)}); n1 = N.n('TexNoise', {'Vector': po, 'W': f * .035, 'Scale': .75, 'Detail': 5., 'Roughness': .55}, noise_dimensions='4D'); di = N.n('CameraData').outputs['View Distance']
    bu = N.n('Bump', {'Height': n1.outputs[0], 'Strength': N.m('ADD', N.m('MULTIPLY', N.m('EXPONENT', N.m('MULTIPLY', di, -.03)), .42), .05), 'Distance': .32}); M._fin(N, N.n('BsdfPrincipled', {'Base Color': (.001, .003, .004), 'Roughness': .035, 'IOR': 1.45, 'Normal': bu.outputs[0]})); K.objet(F.quad((0, 240, 0), np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0.]]).T, 900, 900, m, 'eau'))
    K.lots(construit, f); K.camera(cam, f); C = comete(f); K.point(C, .25, 5200 * (1 if f < 173 else 1.8), (1, .03, .04), reflet=False); yc = cam(f)['pos'][1]; L_ = np.array([-14., yc - 20, 46]); lu = M.carton('lueur', (.42, .78, .92), 1., 1.0, .9); lu.cycles.emission_sampling = 'NONE'
    K.objet(F.ecran(L_, repere(np.array([4., yc + 50, 4]) - L_), 78, 58, lu, 8. * float(doux(f, 119, 150))), cam=False, ombre=False); K.aire((60, 190, 95), (0, 40, 0), 70, 40, 260000, (.62, .92, .95), reflet=False)
    a = ouverture(f)
    if a > 0:
        jeu = LW * (1 - math.cos(a)) + LE * math.sin(a) * .0; K.objet(F.quad((0, YP + LE + .1, LH / 2 - .5), np.eye(3), max(jeu, .02), LH, M.trou())); K.aire((0, YP + LE + 1.5, 9), (0, 0, 0), max(jeu, .3), 20, 9000 * float(doux(f, 176, 184)), (.35, .45, 1.))
