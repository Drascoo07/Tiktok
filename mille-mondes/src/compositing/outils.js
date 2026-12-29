// Mêmes courbes que src/animations/outils.py : le film est une fonction du numéro d'image.
export const lin = (x, a, b) => Math.min(Math.max((x - a) / (b - a), 0), 1), doux = (x, a = 0, b = 1) => { const t = lin(x, a, b); return t * t * (3 - 2 * t); }, mix = (a, b, t) => a + (b - a) * t;
export const sortie = (x, a, b, p = 3) => 1 - (1 - lin(x, a, b)) ** p, entree = (x, a, b, p = 3) => lin(x, a, b) ** p, cloche = (x, c, w) => Math.exp(-(((x - c) / w) ** 2)), choc = (x, a, tau) => x < a ? 0 : Math.exp(-(x - a) / tau);
export const cles = (x, t) => { if (x <= t[0][0]) return t[0][1]; for (let i = 1; i < t.length; i++) if (x < t[i][0]) { const k = doux(x, t[i - 1][0], t[i][0]), a = t[i - 1][1], b = t[i][1]; return Array.isArray(a) ? a.map((v, j) => mix(v, b[j], k)) : mix(a, b, k); } return t.at(-1)[1]; };
export function hasard(g) { let s = g >>> 0; return () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const table = (n, k, g) => { const r = hasard(g), t = new Float32Array(n * k); for (let i = 0; i < t.length; i++) t[i] = r(); return t; };
export class Monde {            // caméra, comète et temps, relus au quart d'image
  constructor(d) { Object.assign(this, d); }
  ligne(f) { const x = Math.min(Math.max((f - this.debut) / this.pas, 0), this.donnees.length - 1), i = Math.floor(x), k = x - i, a = this.donnees[i]; if (k < 1e-6) return a; const b = this.donnees[i + 1]; return a.map((v, j) => v + (b[j] - v) * k); }
  cam(f) { const l = this.ligne(f), n = (a) => { const m = Math.hypot(...a); return a.map(v => v / m); }; return { pos: l.slice(0, 3), X: n(l.slice(3, 6)), Y: n(l.slice(6, 9)), Z: n(l.slice(9, 12)), foc: 1 / Math.tan(l[12] * Math.PI / 360), net: l[13], ouv: l[14] }; }
  comete(f) { return this.ligne(f).slice(15, 18); } temps(f) { return this.ligne(f)[18]; }
}
export const vue = c => { const { X, Y, Z, pos: p } = c, d = (a) => -(a[0] * p[0] + a[1] * p[1] + a[2] * p[2]); return [X[0], Y[0], Z[0], 0, X[1], Y[1], Z[1], 0, X[2], Y[2], Z[2], 0, d(X), d(Y), d(Z), 1]; };
export const projette = (c, P, asp) => { const d = P.map((v, i) => v - c.pos[i]), s = (a) => a[0] * d[0] + a[1] * d[1] + a[2] * d[2], z = -s(c.Z); return { u: .5 + .5 * s(c.X) * c.foc / (z * asp), v: .5 + .5 * s(c.Y) * c.foc / z, z }; };
