"""Géométrie : le carreau (plaque au format affiche), le cadre, les éclats, les tubes, les lettres."""
import numpy as np

class Lot:
    """Un paquet de polygones prêt pour Blender."""
    def __init__(s, V, loops, starts, mat=0, matiere=None, att=None, lisse=False, nom='lot'):
        s.V, s.loops, s.starts, s.mat, s.matiere, s.att, s.lisse, s.nom = V, loops, starts, mat, matiere, att or {}, lisse, nom

def contour(seg=3):
    """Contour d'un rectangle arrondi : signes du coin (n,2) et normales (n,2). La taille est appliquée ensuite, donc le chanfrein ne s'étire jamais."""
    c, n = [], []
    for k, (sx, sz) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
        for j in range(seg + 1): a = np.pi / 2 * (k + j / seg); c.append((sx, sz)); n.append((np.cos(a), np.sin(a)))
    return np.array(c, float), np.array(n)

def _instancie(loops, starts, nv, N):
    L = len(loops); return (loops[None] + nv * np.arange(N)[:, None]).ravel(), (starts[None] + L * np.arange(N)[:, None]).ravel()

def carreaux(P, R, W, H, ep, matiere, ch=.03, rayon=.09, seg=3, att=None, nom='carreaux'):
    """Plaques pleines à chants chanfreinés. P (N,3) centres, R (N,3,3) repères (y = normale), W, H, ep (N,) ou scalaires.
    Matière 0 : faces et chanfreins. Matière 1 : le chant (ruban central), qui peut s'allumer."""
    N = len(P); W, H, ep, ch, rayon = [np.broadcast_to(np.asarray(a, float), (N,)) for a in (W, H, ep, ch, rayon)]; c, n = contour(seg); k = len(c)
    r = np.minimum(rayon, .45 * np.minimum(W, H)); ch = np.minimum(np.minimum(ch, ep * .35), r * .9)
    e = np.stack([-ch, 0 * ch, 0 * ch, -ch], 1); d = np.stack([-ep / 2, -ep / 2 + ch, ep / 2 - ch, ep / 2], 1)       # 4 anneaux
    demi = np.stack([W / 2 - r, H / 2 - r], 1); xz = c[None, None] * demi[:, None, None] + (r[:, None] + e)[:, :, None, None] * n[None, None]
    loc = np.stack([xz[..., 0], np.broadcast_to(d[:, :, None], xz.shape[:3]), xz[..., 1]], -1).reshape(N, 4 * k, 3)
    V = np.einsum('nij,nkj->nki', R, loc) + np.asarray(P)[:, None]
    lo, st, ma = [], [], []
    for a in range(3):
        for i in range(k): j = (i + 1) % k; st.append(len(lo)); lo += [a * k + i, a * k + j, (a + 1) * k + j, (a + 1) * k + i]; ma.append(1 if a == 1 else 0)
    st.append(len(lo)); lo += list(range(k))[::-1]; ma.append(0); st.append(len(lo)); lo += [3 * k + i for i in range(k)]; ma.append(0)
    lo, st = _instancie(np.array(lo), np.array(st), 4 * k, N); at = {q: np.repeat(np.broadcast_to(np.asarray(v, float), (N,) + np.shape(v)[1:]), 4 * k, 0) for q, v in (att or {}).items()}
    return Lot(V.reshape(-1, 3), lo, st, np.tile(ma, N), matiere, at, False, nom)

def cadres(P, R, W, H, matiere, larg=.12, prof=.2, rayon=.25, seg=5, att=None, trace=None, nom='cadres', filet=.03, lueur=None):
    """Cadres (portails). Section rectangulaire chanfreinée. Matière 1 : filet lumineux sur la tranche intérieure.
    trace : (N,) 0..1, part du contour déjà dessinée à partir du bas."""
    N = len(P); W, H, larg, prof, rayon = [np.broadcast_to(np.asarray(a, float), (N,)) for a in (W, H, larg, prof, rayon)]; c, n = contour(seg)
    # points supplémentaires sur les côtés pour pouvoir dessiner le cadre progressivement
    C, NN = [], []
    m = len(c)
    for i in range(m):
        C.append(c[i]); NN.append(n[i])
        if (i + 1) % (seg + 1) == 0: j = (i + 1) % m; C += [c[i] + (c[j] - c[i]) * q for q in (np.arange(1, 8) / 8)]; NN += [n[i]] * 7
    c, n = np.array(C), np.array(NN); k = len(c); b = .18
    e = np.array([0, 0, 0, 0, b, 1 - b, 1, 1, 1 - b, b]); d = np.array([0, 0, .5 - b, -.5 + b, -.5, -.5, -.5 + b, .5 - b, .5, .5]); s = len(e); o = [2, 0, 1, 3, 4, 5, 6, 7, 8, 9]; e, d = e[o], d[o]
    demi = np.stack([W / 2 - rayon, H / 2 - rayon], 1); xz = c[None, None] * demi[:, None, None] + (rayon[:, None] + e[None] * larg[:, None])[:, :, None, None] * n[None, None]
    dd = d[None] * prof[:, None]; fl = np.broadcast_to(np.asarray(filet, float), (N,)); dd[:, 1], dd[:, 2] = fl / 2, -fl / 2
    loc = np.stack([xz[..., 0], np.broadcast_to(dd[:, :, None], xz.shape[:3]), xz[..., 1]], -1); cen0 = xz.mean(1); tour = np.arctan2(cen0[..., 0], cen0[..., 1])
    if trace is not None:                      # paramètre le long du contour, 0 en bas au centre, 1 en haut au centre ; ce qui n'est pas tracé est replié
        cen = xz.mean(1); u = np.abs(np.arctan2(cen[..., 0], -cen[..., 1])) / np.pi; vis = (u <= np.asarray(trace)[:, None]); mid = loc.mean(1, keepdims=True); loc = np.where(vis[:, None, :, None], loc, mid)
    V = np.einsum('nij,nkj->nki', R, loc.reshape(N, s * k, 3)) + np.asarray(P)[:, None]; lo, st, ma = [], [], []
    for a in range(s):
        for i in range(k): j = (i + 1) % k; a2 = (a + 1) % s; st.append(len(lo)); lo += [a * k + i, a2 * k + i, a2 * k + j, a * k + j]; ma.append(1 if a == 1 else 0)
    lo, st = _instancie(np.array(lo), np.array(st), s * k, N); at = {q: np.repeat(np.broadcast_to(np.asarray(v, float), (N,) + np.shape(v)[1:]), s * k, 0) for q, v in (att or {}).items()}
    if lueur is not None: at['emi'] = at['emi'] * np.repeat(lueur(tour)[:, None], s, 1).ravel()      # intensité selon l'angle autour du cadre
    return Lot(V.reshape(-1, 3), lo, st, np.tile(ma, N), matiere, at, False, nom)

def tubes(C, r, matiere, seg=6, att=None, nom='tubes'):
    """Tubes le long de courbes C (N,K,3), rayon r (N,K). att : valeurs (N,K) ou (N,K,3)."""
    C = np.asarray(C, float); N, K = C.shape[:2]; r = np.broadcast_to(np.asarray(r, float), (N, K)); T = np.gradient(C, axis=1); T /= np.maximum(np.linalg.norm(T, axis=-1, keepdims=True), 1e-9)
    ref = np.where(np.abs(T[..., 2:3]) > .9, np.array([1., 0, 0]), np.array([0, 0, 1.])); A = np.cross(T, ref); A /= np.maximum(np.linalg.norm(A, axis=-1, keepdims=True), 1e-9); B = np.cross(T, A)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False); V = C[:, :, None] + r[..., None, None] * (np.cos(a)[None, None, :, None] * A[:, :, None] + np.sin(a)[None, None, :, None] * B[:, :, None])
    i, j = np.meshgrid(np.arange(K - 1), np.arange(seg), indexing='ij'); j2 = (j + 1) % seg; q = np.stack([i * seg + j, i * seg + j2, (i + 1) * seg + j2, (i + 1) * seg + j], -1).reshape(-1)
    lo, st = _instancie(q, np.arange(0, len(q), 4), K * seg, N); at = {}
    for n, v in (att or {}).items(): v = np.asarray(v, float); v = np.broadcast_to(v, (N, K) + v.shape[2:]); at[n] = np.repeat(v[:, :, None], seg, 2).reshape((-1,) + v.shape[2:])
    return Lot(V.reshape(-1, 3), lo, st, 0, matiere, at, True, nom)

def grille(V, matiere, ferme_u=False, att=None, lisse=True, nom='grille'):
    """Surface paramétrée V (U,W,3)."""
    U, W = V.shape[:2]; i, j = np.meshgrid(np.arange(U if ferme_u else U - 1), np.arange(W - 1), indexing='ij'); i2 = (i + 1) % U
    q = np.stack([i * W + j, i2 * W + j, i2 * W + j + 1, i * W + j + 1], -1).reshape(-1); return Lot(V.reshape(-1, 3), q, np.arange(0, len(q), 4), 0, matiere, {k: np.asarray(v, float).reshape((U * W,) + np.shape(v)[2:]) for k, v in (att or {}).items()}, lisse, nom)

def triangles(V, F, matiere, att=None, lisse=False, nom='tri'):
    F = np.asarray(F); return Lot(np.asarray(V, float), F.ravel(), np.arange(0, F.size, 3), 0, matiere, att, lisse, nom)

def quad(P, R, W, H, matiere, nom='quad'):
    c = np.array([[-.5, 0, -.5], [.5, 0, -.5], [.5, 0, .5], [-.5, 0, .5]]) * [W, 1, H]; return Lot(c @ np.asarray(R).T + P, np.arange(4), np.array([0]), 0, matiere, {}, False, nom)

def eclats_modeles(n=10, graine=3, pts=11, plat=.55):
    """Modèles d'éclats : enveloppes convexes irrégulières, arêtes vives."""
    from scipy.spatial import ConvexHull
    g = np.random.default_rng(graine); out = []
    for _ in range(n):
        p = g.normal(size=(pts, 3)); p /= np.linalg.norm(p, axis=1, keepdims=True); p *= g.uniform(.55, 1, (pts, 1)); p *= [1, g.uniform(plat * .5, plat * 1.3), g.uniform(.6, 1.25)]; h = ConvexHull(p); F = h.simplices.copy(); c = p.mean(0)
        for i, (a, b, d) in enumerate(F):
            if np.dot(np.cross(p[b] - p[a], p[d] - p[a]), p[a] - c) < 0: F[i] = [a, d, b]
        out.append((p, F))
    return out

def eclats(modeles, idx, P, R, S, matiere, att=None, nom='eclats'):
    V, F, at, o = [], [], {k: [] for k in (att or {})}, 0
    for m, (mv, mf) in enumerate(modeles):
        s = np.where(idx == m)[0]
        if not len(s): continue
        v = np.einsum('nij,nkj->nki', R[s], mv[None] * np.asarray(S)[s].reshape(len(s), 1, -1)) + P[s][:, None]; V.append(v.reshape(-1, 3)); F.append((mf[None] + o + len(mv) * np.arange(len(s))[:, None, None]).reshape(-1, 3)); o += len(s) * len(mv)
        for k in at: at[k].append(np.repeat(np.asarray(att[k])[s], len(mv), 0))
    return triangles(np.concatenate(V), np.concatenate(F), matiere, {k: np.concatenate(v) for k, v in at.items()}, False, nom)

def prismes(polys, P, R, ep, matiere, att=None, nom='prismes'):
    """Polygones (listes de points (n,2) en x,z, anti-horaires, centrés) extrudés vers l'arrière. Avant en y=0, arrière en y=ep. Matière 0 : avant et arrière, 1 : flancs."""
    V, lo, st, ma, o, ix = [], [], [], [], 0, []; ep = np.broadcast_to(np.asarray(ep, float), (len(polys),))
    for q, p in enumerate(polys):
        n = len(p); a = np.c_[p[:, 0], np.zeros(n), p[:, 1]]; b = a + [0, ep[q], 0]; V.append(np.concatenate([a, b]) @ R[q].T + P[q]); st.append(len(lo)); lo += [o + i for i in range(n)]; ma.append(0); st.append(len(lo)); lo += [o + n + i for i in range(n)][::-1]; ma.append(0)
        for i in range(n): j = (i + 1) % n; st.append(len(lo)); lo += [o + j, o + i, o + n + i, o + n + j]; ma.append(1)
        o += 2 * n; ix += [q] * (2 * n)
    return Lot(np.concatenate(V), np.array(lo), np.array(st), np.array(ma), matiere, {k: np.asarray(v, float)[ix] for k, v in (att or {}).items()}, False, nom)

def affiches(P, R, W, H, uv0, uv1, matiere, att=None, nom='affiches'):
    """Carreaux minces portant une image : uv0 et uv1 sont les coins bas-gauche et haut-droit dans l'image."""
    N = len(P); c = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1.]]); L = np.stack([c[None, :, 0] * (np.asarray(W) / 2)[:, None], np.zeros((N, 4)), c[None, :, 1] * (np.asarray(H) / 2)[:, None]], -1); V = np.einsum('nij,nkj->nki', R, L) + np.asarray(P)[:, None]; uv = uv0[:, None] + (c[None] * .5 + .5) * (uv1 - uv0)[:, None]
    at = {k: np.repeat(np.broadcast_to(np.asarray(v, float), (N,) + np.shape(v)[1:]), 4, 0) for k, v in (att or {}).items()}; at['uvi'] = np.c_[uv.reshape(-1, 2), np.zeros(4 * N)]; return Lot(V.reshape(-1, 3), np.arange(4 * N), np.arange(0, 4 * N, 4), 0, matiere, at, False, nom)

def ecran(P, R, W, H, matiere, emi, nu=9, nom='carton'):
    """Panneau de lumière subdivisé, avec coordonnées -1..1 dans 'uvl'."""
    a = np.linspace(-1, 1, nu); u, v = np.meshgrid(a, a, indexing='ij'); V = np.stack([u * W / 2, 0 * u, v * H / 2], -1) @ np.asarray(R).T + P; o = grille(V, matiere, False, {'uvl': np.stack([u, v, 0 * u], -1), 'emi': np.full((nu, nu), float(emi))}, False, nom); return o
