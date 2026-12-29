"""Monde 4, le rêve liquide : rubans de métal irisé, mercure, lumière nacrée. Images 240 à 285."""
import numpy as np, math
from . import noyau as K, instant as A
from ..animations.outils import *
from ..components import formes as F
from ..shaders import matieres as M
DEBUT, FIN, ENTREE = 240, 285, 255; g = np.random.default_rng(41); ANG = -A.az_f; RZ = rot((0, 0, 1), [ANG])[0]; YR = np.linspace(-9, 70, 300)
_H = A.heros(255)[0]
def cam(f):
    if f <= ENTREE: c = A.cam(f); return dict(c, pos=tuple(RZ @ (np.array(c['pos']) - _H)), vers=RZ @ np.asarray(c['vers']), roulis=c['roulis'], net=6., ouv=.045)
    y = float(courbe(f, [255, 256, 266, 279, 285, 286], [0, 1.45, 12.5, 23.2, 26.2, 26.25])); k = float(doux(f, 255, 262) * (1 - doux(f, 274, 285))); a = f * .09; return dict(pos=(.7 * k * math.sin(a), y, .8 * k * math.cos(a * .8)), vers=(.10 * k * math.cos(a), 1, -.10 * k * math.sin(a * .8)), roulis=.42 * math.sin((f - 255) / 30 * math.pi) * k, champ=float(courbe(f, [255, 265, 285], [88, 78, 74])), net=float(courbe(f, [255, 265, 285], [6, 8, 8.5])), ouv=.045)
def comete(f):
    if f <= ENTREE: return RZ @ (A.comete(f) - _H)
    c = cam(f)['pos'][1]; av = float(courbe(f, [255, 266, 285], [(RZ @ (A.comete(255) - _H))[1], 7.5, 8.5])); k = float(doux(f, 256, 264) * (1 - doux(f, 273, 284))); return np.array([.75 * k * math.sin(f * .15), c + av, .55 * k * math.cos(f * .13)])
MAT = {}
def ruban(k, f):
    w = np.linspace(-1, 1, 26); y, w = np.meshgrid(YR, w, indexing='ij'); n1 = bruit(np.stack([y * .075 + f * .010, 0 * y + k * 7.7, 0 * y + f * .004], -1)); a = 2 * np.pi * k / 5 + .085 * y + .010 * f + .9 * n1; larg = 1.9 + 1.0 * bruit(np.stack([y * .09, 0 * y + k * 3.1, 0 * y + f * .006], -1)); R = 4.6 + 1.5 * bruit(np.stack([y * .06 - f * .008, 0 * y + k * 5.3 + 9, 0 * y], -1))
    s = w * larg; onde = bruit(np.stack([y * .115 - f * .016, s * .17, 0 * y + k * 2.2 + f * .008], -1)); r = R - .16 * s ** 2 + onde * .95; r = r + .55 * np.maximum(np.abs(w) - .72, 0) ** 2 * 9; b = a + s / np.maximum(R, 2)
    return np.stack([r * .80 * np.cos(b), y, r * 1.28 * np.sin(b)], -1)
BP = np.stack([g.uniform(-2.7, 2.7, 26), np.linspace(3, 58, 26) + g.uniform(-1, 1, 26), g.uniform(-4, 4, 26)], -1); BP[:, [0, 2]] *= (np.maximum(np.hypot(BP[:, 0], BP[:, 2]), 1.9) / np.hypot(BP[:, 0], BP[:, 2]))[:, None]; BR = .22 + .55 * g.uniform(size=26) ** 1.6; BO = g.uniform(0, 6.28, (26, 3))
def mercure(f):
    """Gouttes doubles qui fusionnent : union lisse de sphères, extraite en surface."""
    from skimage.measure import marching_cubes; V, Fa, o = [], [], 0; cy = cam(f)['pos'][1]
    for p, r, q in zip(BP, BR, BO):
        if p[1] < cy - 2 or p[1] > cy + 34: continue
        n = 46; L = r * 2.6; t = np.linspace(-L, L, n); X = np.stack(np.meshgrid(t, t, t, indexing='ij'), -1); d = .62 * r * (1.25 + math.cos(f * .06 + q[0])); u = unit(np.array([math.cos(q[1]), math.sin(q[2]), math.sin(q[1])])); d1 = np.linalg.norm(X - u * d, axis=-1) - r * .72; d2 = np.linalg.norm(X + u * d, axis=-1) - r * .55; k = r * .75; h = np.clip(.5 + .5 * (d2 - d1) / k, 0, 1); S = d2 * (1 - h) + d1 * h - k * h * (1 - h); v, fa, *_ = marching_cubes(S, 0.); v = v * (2 * L / (n - 1)) - L + p + .25 * np.sin(f * .05 + q); V.append(v); Fa.append(fa[:, ::-1] + o); o += len(v)
    return F.triangles(np.concatenate(V), np.concatenate(Fa), MAT['mercure'], None, True, 'mercure') if V else None
def construit(f):
    out = [F.grille(ruban(k, f), MAT['nacre'], False, None, True, 'ruban%d' % k) for k in range(5)]
    v, u = np.meshgrid(np.linspace(0, np.pi, 48), np.linspace(0, 2 * np.pi, 96, endpoint=False)); S = np.stack([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v)], -1); r = .52 * float(doux(f, 243, 257)) + .02; X, Y, Z = S[..., 0], S[..., 1], S[..., 2]; b = 1 + .10 * np.sin(f * .21) * (1.5 * Z ** 2 - .5) + .07 * np.sin(f * .17 + 1) * X * Y * 2 + .05 * np.cos(f * .26) * X * Z * (Y + .6); out.append(F.grille(S * (r * b)[..., None] + comete(f), MAT['goutte'], True, None, True, 'goutte')); return out
def ciel(N, d):
    """Boîte à lumière nacrée : bandes claires et sombres, indispensables pour que le chrome ait du relief."""
    x, y, z = N.n('SeparateXYZ', {0: d}).outputs; bande = lambda v, c, w: N.m('EXPONENT', N.m('MULTIPLY', N.m('POWER', N.m('ABSOLUTE', N.m('DIVIDE', N.m('SUBTRACT', v, c), w)), 4.), -1.)); tot = N.vm('ADD', (.012, .010, .020), N.echelle((.16, .13, .22), N.rampe(z, -.9, .6)))
    for v, c, w, col in ((z, .80, .20, (2.1, 2.0, 2.0)), (x, .74, .17, (1.5, 1.35, 1.65)), (x, -.80, .13, (1.1, 1.45, 1.6)), (z, -.62, .11, (1.0, .62, .95)), (z, .22, .05, (.75, .55, .95))): tot = N.vm('ADD', tot, N.echelle(col, bande(v, c, w)))
    h = N.rampe(y, .30, .97); tot = N.vm('ADD', tot, N.echelle((.20, .13, .30), N.rampe(y, -.2, .7))); return N.mixc(h, tot, N.mixc(N.rampe(y, .80, 1.), (.50, .36, .66), (1.25, 1.10, 1.12)))
def scene(f, W, ech):
    s = K.vide((lambda N, d: N.mixc(N.rampe(N.vm('DOT_PRODUCT', d, (0, 1, 0)), .80, 1.), (.50, .36, .66), (1.25, 1.10, 1.12)), .011)); K.reglages(W, ech, 60., noir=False); N = M.Noeuds(s.world.node_tree); d = N.echelle(N.n('NewGeometry').outputs['Incoming'], -1.); N.relie(N.n('Background', {'Color': ciel(N, d)}), N.n('OutputWorld').inputs['Surface'])
    for nom, base, r, ep in (('nacre', (.93, .92, .95), .09, 1.), ('mercure', (.90, .91, .94), .02, .6)):
        m, N = M._mat(nom); t = N.n('TexNoise', {'Vector': N.n('NewGeometry').outputs['Position'], 'Scale': .22, 'Detail': 2.}).outputs[0]; M._fin(N, N.n('BsdfPrincipled', {'Base Color': base, 'Metallic': 1., 'Roughness': r, 'Thin Film Thickness': N.m('ADD', 250., N.m('MULTIPLY', t, 420. * ep)), 'Thin Film IOR': 1.38})); MAT[nom] = m
    MAT['goutte'] = M.metal('goutte', (.60, .002, .008), .06); nt = M.Noeuds.__new__(M.Noeuds); nt.t = MAT['goutte'].node_tree; b = next(n for n in nt.t.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = (1., .003, .010, 1); b.inputs['Emission Strength'].default_value = .12; b.inputs['Coat Weight'].default_value = 1.; b.inputs['Coat Roughness'].default_value = .02; K.lots(construit, f); K.camera(cam, f); me = mercure(f)
    if me: K.objet(me)
    K.point(comete(f), .3, 500, (1, .03, .05))
