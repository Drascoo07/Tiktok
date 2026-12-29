"""Fonctions du temps. Tout le film est une fonction pure du numéro d'image : ni horloge, ni état."""
import numpy as np

def lin(x, a, b):
    """0 avant a, 1 après b, linéaire entre les deux."""
    return np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)

def doux(x, a=0., b=1.):
    t = lin(x, a, b); return t * t * (3 - 2 * t)

def tres_doux(x, a=0., b=1.):
    t = lin(x, a, b); return t ** 3 * (t * (6 * t - 15) + 10)

def sortie(x, a=0., b=1., p=3.):
    """Part vite, se pose."""
    return 1 - (1 - lin(x, a, b)) ** p

def entree(x, a=0., b=1., p=3.):
    """Part lentement, accélère."""
    return lin(x, a, b) ** p

def ressort(x, a=0., b=1., n=2.2, amorti=5.):
    """Se verrouille avec un léger dépassement."""
    t = lin(x, a, b); return np.where(t >= 1, 1., 1 - np.exp(-amorti * t) * np.cos(n * np.pi * t) * (1 - t))

def mix(a, b, t):
    return a + (b - a) * t

def cloche(x, c, w):
    return np.exp(-((np.asarray(x, float) - c) / w) ** 2)

def courbe(x, xs, ys):
    """Interpolation monotone (Fritsch-Carlson), à vitesse continue : aucune saccade aux clés."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); h = np.diff(xs); d = np.diff(ys) / h
    m = np.zeros_like(ys); m[0], m[-1] = d[0], d[-1]
    s = d[:-1] * d[1:] > 0; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    m[1:-1][s] = ((w1 + w2)[s]) / (w1[s] / d[:-1][s] + w2[s] / d[1:][s])
    x = np.clip(np.asarray(x, float), xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, x, side='right') - 1, 0, len(h) - 1); t = (x - xs[i]) / h[i]
    return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])

def unit(v):
    v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def rot(axe, a):
    """Matrices de rotation (N,3,3) autour d'axes (N,3) ou (3,), angles (N,)."""
    a = np.atleast_1d(np.asarray(a, float)); k = np.broadcast_to(unit(axe), (len(a), 3)); c, s = np.cos(a), np.sin(a); C = 1 - c; x, y, z = k.T
    return np.stack([np.stack([c + x * x * C, x * y * C - z * s, x * z * C + y * s], -1), np.stack([y * x * C + z * s, c + y * y * C, y * z * C - x * s], -1), np.stack([z * x * C - y * s, z * y * C + x * s, c + z * z * C], -1)], -2)

def quat(R):
    """Matrices (N,3,3) vers quaternions (N,4), w en tête."""
    m = R; w = np.sqrt(np.maximum(0, 1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2])) / 2; x = np.sqrt(np.maximum(0, 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2])) / 2
    y = np.sqrt(np.maximum(0, 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2])) / 2; z = np.sqrt(np.maximum(0, 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2])) / 2
    x = np.copysign(x, m[:, 2, 1] - m[:, 1, 2]); y = np.copysign(y, m[:, 0, 2] - m[:, 2, 0]); z = np.copysign(z, m[:, 1, 0] - m[:, 0, 1]); return np.stack([w, x, y, z], -1)

def mat(q):
    w, x, y, z = unit(q).T
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)

def slerp(Ra, Rb, t):
    """Interpolation de rotations, une valeur de t par instance."""
    a, b = quat(Ra), quat(Rb); d = np.sum(a * b, -1, keepdims=True); b = np.where(d < 0, -b, b); d = np.clip(np.abs(d), 0, 1); t = np.broadcast_to(np.asarray(t, float), (len(a),))[:, None]
    th = np.arccos(d); s = np.sin(th); ok = s > 1e-4; s = np.where(ok, s, 1)
    return mat(np.where(ok, np.sin((1 - t) * th) / s * a + np.sin(t * th) / s * b, (1 - t) * a + t * b))

def repere(avant, haut=(0, 0, 1)):
    """Repères (N,3,3) : colonnes x (largeur), y (normale = avant), z (hauteur)."""
    n = unit(avant); h = np.broadcast_to(np.asarray(haut, float), n.shape); x = unit(np.cross(n, h)); z = np.cross(x, n); return np.stack([x, n, z], -1)

_P = np.random.default_rng(7).permutation(512); _P = np.concatenate([_P, _P, _P]); _G = unit(np.random.default_rng(8).normal(size=(512, 3)))
def bruit(p):
    """Bruit de gradient 3D, environ -1..1. p : (...,3)."""
    p = np.asarray(p, float); i = np.floor(p).astype(int); f = p - i; u = f ** 3 * (f * (f * 6 - 15) + 10); i &= 511; r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _P[(_P[(_P[(i[..., 0] + dx) & 511] + i[..., 1] + dy) & 511] + i[..., 2] + dz) & 511]; g = _G[h]; d = f - (dx, dy, dz)
                r = r + np.sum(g * d, -1) * (u[..., 0] if dx else 1 - u[..., 0]) * (u[..., 1] if dy else 1 - u[..., 1]) * (u[..., 2] if dz else 1 - u[..., 2])
    return r * 1.6
