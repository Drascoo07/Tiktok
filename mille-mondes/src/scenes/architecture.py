"""Plans 1 et 2 : l'architecture de verre naît d'un clic, éclate, se clone et se verrouille en tunnel de portails. Images 0 à 150."""
import numpy as np, math
from . import noyau as K
from ..animations.outils import *
from ..components import formes as F
from ..shaders import matieres as M
DEBUT, FIN, Y0, YP, CLONES = 0, 150, 34., 48., 7
g = np.random.default_rng(21)

# --- implantation : 12 travées de deux nefs, plafond et sol
_p, _n = [], []
for b in range(12):
    y = 5.5 + 3.6 * b
    for sx in (-1, 1):
        for i, z in enumerate((-3.45, -1.15, 1.15, 3.45)):
            _p.append((sx * (3.0 + .35 * ((b + i) % 2)), y + .9 * ((i + b) % 2), z)); a = math.radians(38 + 10 * g.uniform(-1, 1)); _n.append((-sx * math.cos(a), -math.sin(a), 0))
            if (b + i) % 2 == 0: _p.append((sx * (5.6 + g.uniform(-.4, .6)), y + g.uniform(-1, 1), z * 1.25)); a = math.radians(66 + 12 * g.uniform(-1, 1)); _n.append((-sx * math.cos(a), -math.sin(a), g.uniform(-.1, .1)))
    for sz in (-1, 1):
        for x in (-1.25, 1.25): _p.append((x, y + 1.6 + .6 * (x > 0), sz * 5.35)); a = math.radians(40); _n.append((g.uniform(-.5, .5), -math.sin(a) * g.uniform(.4, 1.6), -sz * math.cos(a)))
P0 = np.array(_p); R0 = np.where((np.abs(P0[:, 2]) > 5.2)[:, None, None] & (np.abs(P0[:, 0]) < 2)[:, None, None], repere(_n, (0, 1, 0)), repere(_n)); N = len(P0)
W0, H0 = np.full(N, 1.42), np.full(N, 2.12); t_nait = 30 + 26 * (P0[:, 1] - 5) / 42 + g.uniform(0, 9, N)
# --- trajectoires de l'éclatement
_r = P0[:, [0, 2]]; _ex = unit(np.c_[_r[:, 0] * 1.0, g.uniform(-9, 1.5, N) * .55, _r[:, 1] * .9] + g.normal(size=(N, 3)) * .9); vit = g.uniform(1.6, 6.0, N); axe = unit(g.normal(size=(N, 3))); spin = g.uniform(-1.5, 1.5, N)
t_choc = 75 + 6.5 * np.clip((Y0 - P0[:, 1]) / Y0, -.2, 1) + .25 * np.linalg.norm(_r, axis=1)
# --- clones et leurs places dans le tunnel
idx = np.repeat(np.arange(N), CLONES); c = np.tile(np.arange(CLONES), N); kap = c - (CLONES - 1) / 2; NC = len(idx)
ordre = np.argsort(P0[idx, 1] + g.uniform(-6, 6, NC)); rang = np.empty(NC, int); rang[ordre] = np.arange(NC); NR, PASY = 33, 4 / 3; an = np.minimum(rang // 40, NR - 1); u = rang - an * 40; couche = u // 20; jit = g.uniform(0, 1, NC)
# chaque anneau est un entonnoir rectangulaire : 4 carreaux en haut et en bas, 6 sur chaque flanc, puis la même chose en plus large derrière
A0, B0, LOUV, HC = 2.58, 3.98, math.radians(40), 2.04; ray = (couche + .5) * (HC + .05) * math.sin(LOUV); pos = u % 20; haut = pos < 8; sg = np.where(haut, np.where(pos < 4, 1, -1), np.where(pos < 14, 1, -1)); q_ = np.where(haut, pos % 4 - 1.5, (pos - 8) % 6 - 2.5)
larg_ = np.where(haut, 2 * (A0 + ray) / 4, 2 * (B0 + ray) / 6); XT, ZT = np.where(haut, q_ * larg_, sg * (A0 + ray)), np.where(haut, sg * (B0 + ray), q_ * larg_); NX, NZ = np.where(haut, 0, sg), np.where(haut, sg, 0); ya = 5. + PASY * an; ry = ya - (couche + .5) * (HC + .05) * math.cos(LOUV)
t_range = 98.5 + 13 * an / NR + g.uniform(0, 2, NC); CW, CH = larg_ - .05, HC
YG = 5. + 4 * np.arange(11.); GW, GH = 4.7, 7.5

def cam(f):
    y = float(courbe(f, [-2, 0, 30, 74, 75, 79, 88, 105, 120, 135, 150, 152], [-.02, 0, .60, 3.7, 3.77, 2.7, 3.0, 5.9, 13.9, 27.6, 48., 50.9])); q = 1.6 * math.exp(-max(f - 75, 0) / 5) * (f >= 75)
    x = .28 * math.sin(f * .035) + .05 * q * math.sin(f * 2.7); z = -.25 + .3 * math.sin(f * .021 + .6) + .05 * q * math.cos(f * 3.1); k = float(doux(f, 100, 140)); x, z = x * (1 - k), z * (1 - k)
    ro = math.radians(3.2 * math.sin(f * .03 - .4)) * (1 - k) + float(tres_doux(f, 104, 150)) * math.pi / 2 * .0 + .22 * math.sin(np.pi * float(lin(f, 104, 150))) 
    net = float(courbe(f, [0, 18, 46, 75, 100, 150], [34, 34, 13, 12, 9, 11])); ouv = float(courbe(f, [0, 20, 50, 75, 100, 150], [.02, .03, .055, .055, .05, .03]))
    return dict(pos=(x, y, z), vers=(-x * .03, 1, -z * .03), roulis=ro, champ=float(courbe(f, [0, 78, 104, 140, 150], [62, 62, 70, 90, 90])), net=net, ouv=ouv)

def comete(f):
    """Le point rouge : immobile au fond, puis comète qui nous frôle et plonge dans le portail."""
    k = float(tres_doux(f, 106, 122)); av = float(courbe(f, [106, 120, 134, 145, 152], [30, 6.5, 8, 12, 17])); yc = cam(f)['pos'][1]; a = (f - 106) * .19; r = 1.25 * float(doux(f, 106, 118) * (1 - doux(f, 132, 146)))
    return np.array([r * math.cos(a), mix(Y0, yc + av, k), r * 1.3 * math.sin(a)])

def torsion(y, f):
    k = doux(f, 106, 132); return k * (.052 * (y - YP) + .5 * (1 - lin(f, 108, 150)) ** 1.0 * 1.2)

def places(f):
    tw = torsion(ya, f); ct, st = np.cos(tw), np.sin(tw); P = np.stack([ct * XT + st * ZT, ry, -st * XT + ct * ZT], -1); cl, sl = math.cos(LOUV), math.sin(LOUV)
    return P, repere(-np.stack([(ct * NX + st * NZ) * cl, 0 * NX + sl, (-st * NX + ct * NZ) * cl], -1), (0, 1, 0))

def plaques(f):
    ouvre = sortie(f, t_nait, t_nait + 16, 4); W = W0 * np.where(f < t_nait, 1e-4, np.maximum(ouvre, .012)); H = H0 * np.where(f < t_nait, 1e-4, sortie(f, t_nait - 4, t_nait + 8, 3)); flot = np.stack([.05 * np.sin(f * .05 + axe[:, 0] * 9), 0 * W, .07 * np.sin(f * .043 + axe[:, 1] * 9)], -1)
    tau = np.maximum(f - t_choc, 0); E = 1 - np.exp(-tau / 6.5) + .006 * tau; P = P0 + flot + _ex * (vit * E)[:, None]; R = np.einsum('nij,njk->nik', rot(axe, spin * E * .62), R0)
    nait = 1.6 * np.where(f < t_nait, 0, np.exp(-np.maximum(f - t_nait, 0) / 7.)); d = np.linalg.norm(P0 - [0, Y0, 0], axis=1); onde = 2.6 * cloche(d, (f - 15) * 1.9, 2.4) * (f > 15); choc = np.where(f > t_choc, 4.5 * np.exp(-tau / 6) + 1.5 * np.exp(-tau / 26), 0)
    if f < 74.9 - 0: 
        seul = np.where(f < t_nait, np.where(onde > .02, 1, 1e-4), 1.); W2, H2 = np.where(f < t_nait, W0 * seul, W), np.where(f < t_nait, H0 * seul, H); return P, R, W2, H2, nait + onde, np.zeros(N)
    # clones en éventail
    fan = ressort(f, t_choc + 1, t_choc + 17, 1.4, 4.5)[idx]; k = tres_doux(f, t_range, t_range + 14); ang = np.radians(17.) * kap * fan; Pi, Ri = P[idx], R[idx]; piv = np.array([0, 0, -1.45]); Ry = rot((0, 1, 0), ang); off = piv - np.einsum('nij,j->ni', Ry, piv) + np.stack([0 * ang, kap * .13 * fan, 0 * ang], -1)
    Pa = Pi + np.einsum('nij,nj->ni', Ri, off); Ra = np.einsum('nij,njk->nik', Ri, Ry); rad = np.hypot(Pa[:, 0], Pa[:, 2]); m = 1.75; Pa[:, [0, 2]] *= (np.sqrt(rad ** 2 + m ** 2) / np.maximum(rad, 1e-3))[:, None] * .93
    Ps, Rs = places(f); P = mix(Pa, Ps, k[:, None]) + unit(Pa * [1, 0, 1]) * (np.sin(np.pi * k) * 1.3)[:, None]; q = np.hypot(P[:, 0] / 3.0, P[:, 2] / 4.55); lib = np.maximum(1 - q, 0) * doux(f, 78, 92); P[:, [0, 2]] += (unit(np.c_[P[:, 0], P[:, 2]] + 1e-6) * [3.0, 4.55]) * lib[:, None]      # le couloir reste libre : rien ne bouche l'objectif
    R = slerp(Ra, Rs, k); W = mix(W0[idx], CW, k); H = mix(H0[idx], CH, k)
    vis = np.where((c == 3) | (f > t_choc[idx] + .5), 1., 1e-4); ver = 4 * np.exp(-((f - t_range - 12) / 3.) ** 2) * (couche == 0); e = choc[idx] * (.35 + .65 * jit); return P, R, W * vis, H * vis, e, ver

MAT = {}
def construit(f):
    P, R, W, H, e, ver = plaques(f); rouge, blanc = np.array([1., .012, .02]), np.array([.9, .95, 1.]); bleu = np.array([.25, .75, .9]); q = np.maximum(e + ver, 1e-6)[:, None]
    tard = float(doux(f, 74, 76)); C = ((blanc if tard < .5 else rouge) * e[:, None] + mix(blanc, bleu, float(doux(f, 122, 146))) * ver[:, None]) / q; out = [F.carreaux(P, R, W, H, .05, [MAT['verre'], MAT['chant']], .022, .1, 3, {'emi': e + ver, 'coul': C}, 'plaques')]
    # portails
    k = np.arange(len(YG)); tr = doux(f, 18 + 2.6 * k, 40 + 2.6 * k); tw = torsion(YG, f); coup = np.where(f > 75 + (Y0 - YG) / Y0 * 6.5, 1, 0); tau = np.maximum(f - 75 - (Y0 - YG) / Y0 * 6.5, 0); s = 1 + .22 * coup * np.exp(-tau / 10) * np.sin(np.minimum(tau / 5, np.pi / 2)); R = rot((0, 1, 0), tw + .16 * coup * np.exp(-tau / 9) * np.sin(tau * .35)); PG = np.stack([0 * YG, YG, 0 * YG], -1)
    eg = np.where(tr > 0, 1, 0) * (1.1 + 5 * np.exp(-((f - 40 - 2.6 * k) / 9.) ** 2)) + 16 * coup * np.exp(-tau / 7); net = float(doux(f, 104, 118)); yc = cam(f)['pos'][1]; file = lambda y: .55 + 2.2 * np.exp(-((((y - f * 2.1) % 16) - 8) / 2.2) ** 2); acc = (k % 3 == 1) * (1 - float(doux(f, 139, 142))); eg = mix(eg, 7. * file(YG) + 6. * acc, net); cg = np.where((coup * np.exp(-tau / 14))[:, None] > .2, rouge, mix(mix(blanc, bleu, float(doux(f, 125, 146))), rouge, (acc * net)[:, None])); out.append(F.cadres(PG, R, GW * s, GH * s, [MAT['cadre'], MAT['filet']], .13, .34, .32, 5, {'emi': eg, 'coul': cg}, tr if f < 75 else None, 'portails', .035, lambda a: net + (1 - net) * (.10 + 1.5 * np.exp(-((np.angle(np.exp(1j * (a - (f * .045 * (1 - 2 * (k % 2)) + k * 1.9)[:, None]))) / .75) ** 2)) + .9 * (coup * np.exp(-tau / 8))[:, None])))
    if f > 100:   # un trait de lumière par entonnoir, posé quand l'anneau se verrouille
        j = np.arange(NR); yj = 5. + PASY * j; j = j[j % 3 != 0]; yj = yj[j]; al = doux(f, 111 + 13 * j / NR, 115 + 13 * j / NR); fl = np.exp(-np.maximum(f - 112.5 - 13 * j / NR, 0) / 4.) * al; out.append(F.cadres(np.stack([0 * yj, yj, 0 * yj], -1), rot((0, 1, 0), torsion(yj, f)), GW + .34, GH + .34, [MAT['cadre'], MAT['filet']], .035, .06, .24, 4, {'emi': al * (1.5 * file(yj) + 14 * fl), 'coul': mix(np.broadcast_to(mix(rouge, bleu * .55, float(doux(f, 134, 147))), (len(j), 3)), blanc, .30 * fl[:, None])}, np.maximum(al, 1e-3), 'nervures', .03))
    op = float(doux(f, 112, 128)); out.append(F.cadres(np.array([[0, YP, 0.]]), rot((0, 1, 0), torsion(np.array([YP]), f)), GW, GH, [MAT['cadre'], MAT['filet']], .16, .4, .32, 5, {'emi': np.array([5. * op + .01]), 'coul': bleu[None]}, None, 'dernier', .06))
    # filets longitudinaux : partent du point, consumés par l'onde
    X = np.array([[sx * a, sz * b] for a, b in ((GW / 2 + .06, GH / 2 + .06), (5.9, 5.9)) for sx in (-1, 1) for sz in (-1, 1)]); yy = np.linspace(1, 47, 70); av = 36 * float(sortie(f, 16, 52, 2)); mort = 40 * float(lin(f, 75, 82)); d = np.abs(yy - Y0); on = (d < av) & (d >= mort); r = np.where(on, .012 + .0011 * np.abs(yy - 2), 0.)[None] * np.ones((8, 1)); tete = 2.2 + 16 * np.exp(-((d - av) / 1.6) ** 2)
    out.append(F.tubes(np.stack([np.stack([np.full(70, x), yy, np.full(70, z)], -1) for x, z in X]), r, MAT['ligne'], 5, {'emi': np.broadcast_to(tete, (8, 70)), 'coul': np.broadcast_to(mix(blanc, rouge, np.exp(-((d - av) / 2.5) ** 2)[:, None]), (8, 70, 3))}, 'filets'))
    return out

def scene(f, W, ech):
    s = K.vide(); K.reglages(W, ech, 60.); op_ = float(doux(f, 103, 119)); te = tuple(c * (1 - .9 * op_) for c in (.42, .45, .48)); dv = .35 + .6 * op_; co = tuple(c * (1 + .8 * op_) for c in (.006, .007, .009))      # le verre fumé devient noir quand il se verrouille
    MAT.update(verre=M.fume('verre', te, .06 + .05 * op_, diff=dv, corps=co), chant=M.fume('chant', te, .12, True, diff=dv), cadre=M.metal('cadre', (.16, .165, .175), .24), filet=M.laque('filet', (.01, .01, .012), .3, True), ligne=M.lumiere('ligne'))
    for m in ('chant', 'filet', 'ligne'): MAT[m].cycles.emission_sampling = 'NONE'
    K.lots(construit, f); K.camera(cam, f); C = comete(f); naissance = float(doux(f, 1, 9)); puls = 1 + 5 * math.exp(-max(f - 15, 0) / 5) * (f >= 15) + 7 * math.exp(-max(f - 75, 0) / 7) * (f >= 75)
    K.point(C, .16, 900 * naissance * puls * (1 if f < 106 else .9), (1, .03, .04), reflet=True)
    stud = .04 * float(doux(f, 14, 18) * (1 - doux(f, 20, 30))) + float(doux(f, 28, 66)) * (1 - .5 * float(doux(f, 76, 84) * (1 - doux(f, 96, 110)))) * (1 - .86 * float(doux(f, 110, 124))); froid, chaud = M.carton('froid', (.80, .90, 1), 1., 1.6, .5), M.carton('chaud', (1, .95, .9), 1., 1.6, .5); froid.cycles.emission_sampling = chaud.cycles.emission_sampling = 'NONE'; Rl = lambda P, v: repere(np.array(v, float) - np.array(P, float))
    def ec(P, v, w, h, e, m): K.objet(F.ecran(np.array(P, float), Rl(P, v), w, h, m, e * stud + 1e-5), cam=False, ombre=False)
    for sx in (-1, 1): ec((sx * 9.5, 20, 3.4), (0, 23, 0), 58, 6.5, 2.4 if sx < 0 else 1.1, froid)
    cy = 36 - 40 * float(lin(f, 44, 76)); cv = float(cloche(f, 60, 13))
    for sx in (-1, 1): ec((sx * 7.8, cy + 3 * sx, 0), (0, cy + 3 * sx - 2, 0), 5., 15, 9. * cv, froid)
    ec((0, 20, 11), (0, 20.01, 0), 5, 60, 2.0, chaud); ec((0, 70, 14), (0, 30, 0), 26, 9, 5., froid); ec((2.5, -7, -5), (0, 20, 0), 8, 5, .8, chaud)
    ncam = cam(f)['pos'][1]; dans = float(doux(f, 108, 120))
    if dans > 0:   # deux lampes qui courent dans le tunnel et font briller les entonnoirs
        for dy, w, q in ((8., 2400, (1, .10, .09)), (3.0, 420, (.8, .9, 1))): K.point((0, ncam + dy, 0), .5, w * dans * (1 - float(doux(f, 132, 143.5))), q, reflet=False)
    port = float(doux(f, 122, 148))
    if port > 0: K.aire((0, YP - .3, 0), (0, 0, 0), GW * .9, GH * .9, 1500 * port, (.22, .62, .72))
    if f > 118:   # percée vers la nuit d'eau
        o = float(doux(f, 118, 130)); K.objet(F.quad((0, YP + .02, 0), rot((0, 1, 0), torsion(np.array([YP]), f))[0], GW * o + .001, (GH + .1) * (.35 + .65 * o), M.trou()), ombre=False)   # la lumière de la comète continue d'éclairer le tunnel une fois la porte franchie
