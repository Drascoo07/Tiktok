"""Plan 4 : l'image se fissure en carreaux, tous les mondes sont aspirés par le point rouge, qui bâtit une architecture monumentale. Le recul révèle qu'elle était le logo. Images 285 à 360."""
import numpy as np, math, os, re, bpy, zstandard
from . import noyau as K
from ..animations.outils import *
from ..components import formes as F
from ..shaders import matieres as M
DEBUT, FIN, YL, C = 285, 360, 14., np.array([0, 14., 0.]); ICI = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); SOURCES = [('nuit_d_eau', 163), ('ville_machine', 210), ('instant', 230), ('reve_liquide', 272)]; LOGO = 640 / 1080
# --- lettres officielles, découpées par une grille de carreaux
def lettres():
    d = re.search(r' d="([^"]+)"', open(f'{ICI}/src/assets/netflix-wordmark.svg').read()).group(1); T = re.findall(r'[MLHVCZ]|-?\d*\.?\d+(?:e-?\d+)?', d); out, i, p, cur, c = [], 0, np.zeros(2), [], None
    def lit(n):
        nonlocal i; v = [float(x) for x in T[i:i + n]]; i += n; return v
    while i < len(T):
        if T[i].isalpha(): c = T[i]; i += 1
        if c == 'Z': out.append(np.array(cur)); cur = []; continue
        if c in 'ML': p = np.array(lit(2)); cur.append(p); c = 'L'
        elif c == 'H': p = np.array([lit(1)[0], p[1]]); cur.append(p)
        elif c == 'V': p = np.array([p[0], lit(1)[0]]); cur.append(p)
        else:
            a = np.array(lit(6)).reshape(3, 2); t = np.linspace(0, 1, 9)[1:, None]; cur += list((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * a[0] + 3 * (1 - t) * t * t * a[1] + t ** 3 * a[2]); p = a[2]
    return [np.stack([(q[:, 0] - 154.5) * 10 / 83, (41.5 - q[:, 1]) * 10 / 83], 1) for q in out]
LARG = 309 * 10 / 83
def pieces():
    import shapely; from shapely.geometry import Polygon, box; from shapely.ops import unary_union; out = []; w, h = .92, 1.38
    for L in lettres():
        S = Polygon(L).buffer(0)
        for i in range(-22, 23):
            for j in range(-5, 6):
                x, z = i * w, (j + .5 * (i % 2)) * h; q = S.intersection(box(x - w / 2, z - h / 2, x + w / 2, z + h / 2))
                for g_ in getattr(q, 'geoms', [q]):
                    if g_.geom_type == 'Polygon' and g_.area > 1e-4: g_ = shapely.geometry.polygon.orient(g_.simplify(1e-4), 1); out.append(np.array(g_.exterior.coords)[:-1])
    return out
PC = pieces(); CT = np.array([(q.min(0) + q.max(0)) / 2 for q in PC]); PL = [q - c for q, c in zip(PC, CT)]; NP = len(PC); g = np.random.default_rng(77); OE = np.array([-5.4, 9.6, -5.6])       # position de la caméra en contre-plongée
t_pose = 307 + 29 * np.clip(np.linalg.norm(np.c_[CT[:, 0] + 3.5, CT[:, 1] * 1.4], axis=1) / 20, 0, 1) + g.uniform(0, 5, NP); ax_p, ph_p = unit(g.normal(size=(NP, 3))), g.uniform(0, 6.28, NP)
# --- peau : l'image du rêve liquide, en carreaux plan par plan
NX, NY = 13, 15; _i, _j = np.meshgrid(np.arange(NX), np.arange(NY), indexing='ij'); UV0 = np.stack([_i / NX, _j / NY], -1).reshape(-1, 2); UV1 = UV0 + [1 / NX, 1 / NY]; UC = (UV0 + UV1) / 2 * 2 - 1; NS = len(UC); prof = g.uniform(7.4, 9.6, NS); tan0 = math.tan(math.radians(37)); r_ = np.hypot(UC[:, 0] * 9 / 16, UC[:, 1]); t_arr = 286.5 + 15 * r_ ** .9 + g.uniform(0, 3.5, NS)
# --- pluie de souvenirs : des milliers d'images des quatre mondes
NM = 3000; th_m, r_m, y_m = g.uniform(0, 2 * np.pi, NM), 5 + 22 * g.uniform(size=NM) ** .7, g.uniform(-6, 34, NM); t_m = 284 + 24 * g.uniform(size=NM) ** .8 + r_m * .28; d_m = g.uniform(13, 22, NM); s_m = .20 + .75 * g.uniform(size=NM) ** 3; src = g.integers(0, 4, NM); cx, cy = g.uniform(.0, .72, NM), g.uniform(.12, .70, NM); axm, phm, wm = unit(g.normal(size=(NM, 3))), g.uniform(0, 6.28, NM), g.uniform(-.12, .12, NM)

def cam(f):
    k = float(tres_doux(f, 303, 334)); p = mix(np.array([0, 1.4 * float(sortie(f, 285, 312, 2)), 0]), OE + np.array([.045 * (f - 330), .02 * (f - 330), .015 * (f - 330)]), k); v = mix(C, np.array([1.6, YL + 2.2, 1.4]), k); q0 = math.exp(-(f - 285) / 4) * .06 * (f >= 285); p = p + q0 * np.array([math.sin(f * 2.3) - math.sin(285 * 2.3) * 0, 0, math.cos(f * 2.9)]) * float(lin(f, 285, 286)); roul = .26 * k + .05 * math.sin((f - 285) * .1) * (1 - k); champ = 74.
    if f > 343:
        c0 = cam(343); p0 = np.array(c0['pos']) - C; d0 = np.linalg.norm(p0); e = float(tres_doux(f, 343, 360)); d1 = LARG / (2 * LOGO * 9 / 16 * math.tan(math.radians(6))); d = math.exp(mix(math.log(d0), math.log(d1), e)); u = unit(mix(p0 / d0, np.array([0, -1., 0]), float(tres_doux(f, 343, 356)))); q = math.exp(mix(math.log(LARG / (2 * d0 * tan0 * 9 / 16)), math.log(LOGO), float(doux(f, 343, 360)))); ch = math.degrees(2 * math.atan(LARG / (2 * d * q * 9 / 16)))
        bas = np.array([0, 0, -110 / 1920 * 2 * math.tan(math.radians(6)) * d1 * float(tres_doux(f, 346, 360))]); p = C + u * d + bas; v0 = unit(np.asarray(c0['vers'])); v = p + mix(v0, -u, float(tres_doux(f, 343, 354))); roul = c0['roulis'] * float(1 - doux(f, 343, 356)); champ = ch
    return dict(pos=tuple(p), vers=np.asarray(v) - p, roulis=roul, champ=champ, net=float(np.linalg.norm(p - C)) if f < 312 else 11., ouv=.045 * float(doux(f, 287, 294) * (1 - doux(f, 340, 345))))
def comete(f): return C - [0, .4, 0]

def spirale(P0, s, tours, bombe):
    """Chute en spirale vers le point rouge : s de 0 à 1."""
    d = P0 - C; r = np.hypot(d[:, 0], d[:, 2]); a = np.arctan2(d[:, 2], d[:, 0]) + tours * s ** 2 * 2 * np.pi; rr = r * (1 - s) ** .8 * (1 + .25 * np.sin(np.pi * s)); return C + np.stack([rr * np.cos(a), d[:, 1] * (1 - s ** 1.6) - bombe * np.sin(np.pi * np.sqrt(s)), rr * np.sin(a)], -1)
MAT = {}
def construit(f):
    out = []; W, H = 2 * tan0 * 9 / 16 / NX, 2 * tan0 / NY; s = entree(f, t_arr, t_arr + 17, 1.7); P0 = np.stack([UC[:, 0] * tan0 * 9 / 16 * prof, prof, UC[:, 1] * tan0 * prof], -1); P = spirale(P0, s, .55, 2.2 + 1.5 * r_); pre = .10 * np.minimum(np.maximum(f - 285, 0), 6) * np.minimum(np.exp(-(t_arr - f) / 5), 1); P = P - np.stack([0 * s, pre, 0 * s], -1) * (1 - s)[:, None]
    ax = np.stack([-UC[:, 1], 0 * r_, UC[:, 0]], -1) + .35 * ax_p[np.arange(NS) % NP]; R = rot(unit(ax), 2.4 * np.pi * s ** 1.2 + .22 * pre); j = 1 - .035 * lin(f, 285, 287); e = (1 - s ** 3) * (s < .999); k = np.where(s < .999, 1 - .72 * s, 1e-4); out.append(F.affiches(P, R, W * prof * j * k, H * prof * j * k, UV0, UV1, MAT['peau'], {'emi': 1. - .35 * s, 'rougi': doux(s, .62, .95), 'vernis': lin(f, 285, 288) * np.ones(NS)}, 'peau'))
    s = entree(f, t_m, t_m + d_m, 1.6); P0 = np.stack([r_m * np.cos(th_m), y_m, r_m * np.sin(th_m)], -1); P = spirale(P0, s, .9, 1.); R = np.einsum('nij,njk->nik', rot(axm, phm + wm * f + 5 * s ** 2), repere(np.stack([np.cos(th_m), .6 + 0 * th_m, np.sin(th_m)], -1))); vis = np.where((s > .001) & (s < .998), 1, 1e-4) * np.minimum(s * 9, 1) * (1 - .6 * s); u0 = np.stack([(src + cx) / 4, cy], -1); out.append(F.affiches(P, R, s_m * vis, s_m * 1.5 * vis, u0, u0 + [.28 / 4, .28 * .84], MAT['souvenir'], {'emi': (1.5 + 2.4 * (s_m < .35)) * (1 - .2 * s), 'rougi': doux(s, .66, .97), 'vernis': np.ones(NM)}, 'souvenirs'))
    # murs : chaque pièce jaillit du point, pivote, se pose dans la façade puis s'étire vers le fond
    s = sortie(f, t_pose - 13, t_pose, 2.6); but = np.stack([CT[:, 0], np.full(NP, YL), CT[:, 1]], -1); d = but - C; P = C + d * s[:, None] - np.stack([0 * s, np.sin(np.pi * s) * (3 + 3 * np.abs(np.sin(ph_p))), 0 * s], -1); R = rot(ax_p, (1 - s) ** 1.5 * (4 + ph_p * .5)); plat = float(1 - tres_doux(f, 348, 360)); ep = .16 + 12 * sortie(f, t_pose, t_pose + 15, 3) * plat + .0
    v = np.where(f > t_pose - 13, np.minimum(.25 + s, 1), 1e-4); eclair = 1.25 * np.exp(-np.maximum(f - t_pose, 0) / 1.9) * (f > t_pose - 1) + .16 * (1 - s); polys = [q * a for q, a in zip(PL, v)]; out.append(F.prismes(polys, P, R, np.maximum(ep * np.minimum(v, 1), 1e-4), [MAT['mur'], MAT['flanc']], {'emi': eclair, 'coul': np.broadcast_to([1., .02, .03], (NP, 3))}, 'murs')); return out

def image(nom, a, W, H):
    im = bpy.data.images.new(nom, W, H, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color' if 'Non-Color' in [i.name for i in type(im.colorspace_settings).bl_rna.properties['name'].enum_items] else im.colorspace_settings.name; im.pixels.foreach_set(np.concatenate([a[::-1], np.ones((H, W, 1), np.float32)], -1).astype(np.float32).ravel()); im.update(); return im
def lit(W, monde, f):
    H = W * 16 // 9; p = f'{ICI}/renders/{W}/{monde}/{f:04d}.z'
    if not os.path.exists(p): raise SystemExit(f'il manque {p} : rendre d’abord ce monde')
    return np.frombuffer(zstandard.ZstdDecompressor().decompress(open(p, 'rb').read()), np.float16)[:W * H * 4].reshape(H, W, 4)[..., :3].astype(np.float32)
def scene(f, W, ech):
    s = K.vide(); K.reglages(W, ech, 60.); H = W * 16 // 9; k = float(doux(f, 347, 356)); MAT.update(peau=M.affiche('peau', image('peau', lit(W, 'reve_liquide', 285), W, H)), souvenir=M.affiche('souvenir', image('mondes', np.concatenate([np.minimum(lit(W, *q), 6) for q in SOURCES], 1), 4 * W, H)), mur=M.mur('mur', k), flanc=M.mur('flanc', 0.))
    for m in ('peau', 'souvenir', 'mur', 'flanc'): MAT[m].cycles.emission_sampling = 'NONE'
    K.lots(construit, f); K.camera(cam, f); a = float(doux(f, 286, 298)); b = float(1 - doux(f, 354, 360)); K.point(C - [0, 1.2, 0], .35, (3000 * a + 2600 * float(cloche(f, 306, 8))) * float(1 - .82 * doux(f, 307, 316)) * float(1 - doux(f, 318, 338)), (1, .03, .045), reflet=True); st = float(doux(f, 302, 322)) * b
    if st > 0:       # éclairage rasant : des arêtes, une nappe rouge au fond, et beaucoup de noir
        fr = M.carton('froid', (1., .90, .86), 1., 1.6, .5); ro = M.carton('rouge', (1., .04, .05), 1., 1.6, .5); fr.cycles.emission_sampling = ro.cycles.emission_sampling = 'NONE'
        for P, v, w, h, e, m in (((-24, 3, 6), (0, YL + 2, 0), 3.2, 40, 5.5, fr), ((16, 0, 19), (0, YL, 0), 30, 2.6, 6., fr), ((8, 2, -16), (0, YL, 0), 34, 3., 3., ro)): q = np.array(P, float); K.objet(F.ecran(q, repere(np.array(v, float) - q), w, h, m, e * st), cam=False, ombre=False)
        K.aire((-19, 12.6, 9), (6, YL + .5, -1), 5, 5, 5200 * st, (1, .80, .72), reflet=False); K.aire((6, 40, 16), (0, YL + 8, 0), 26, 4, 5000 * st, (1, .10, .08), reflet=False); K.point((-2.0, YL + 9, -9.5), .8, 2600 * st, (1, .06, .06), reflet=False)
