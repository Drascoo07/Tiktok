// Particules, comète et traînée. Chaque particule a une cause : la comète, l'explosion, l'aspiration ou l'air que l'on traverse.
import { lin, doux, mix, sortie, entree, cloche, choc, table, cles } from './outils.js';
export const NMAX = 9000; const H = table(NMAX, 8, 1234), HD = table(NMAX, 8, 77), h = (i, k) => H[i * 8 + k], e = (i, k) => HD[i * 8 + k];
const dir = i => { const z = 2 * h(i, 0) - 1, a = 6.28318 * h(i, 1), r = Math.sqrt(1 - z * z); return [r * Math.cos(a), r * Math.sin(a), z]; }, dirs = Array.from({ length: NMAX }, (_, i) => dir(i)), mod = (a, b) => ((a % b) + b) % b;
const ROUGE = [1, .035, .05], TIEDE = [1, .42, .12];
export function particules(nom, M, f, out) {
  let n = 0; const O = nom === 'ville_machine' ? .125 : .25, ajoute = (p0, p1, c, i, r) => { if (n >= NMAX || i <= 1e-4) return; out.a0.set(p0, n * 3); out.a1.set(p1, n * 3); out.col.set([c[0], c[1], c[2], i], n * 4); out.ray[n] = r; n++; };
  const C = M.cam(f).pos, K = (t) => M.comete(t);
  // air : volume répété autour de la caméra
  const air = (N, L, col, I, r, der, filtre) => { for (let i = 0; i < N; i++) { const q = t => [0, 1, 2].map(k => { const b = h(i, k) * L[k] * 7 + der[k] * t * (.5 + h(i, 3)) + .25 * Math.sin(t * .05 + h(i, 4) * 6.28 + k); return b; }), a = q(f - O), b = q(f + O), w = [0, 1, 2].map(k => mod(b[k] - C[k] + L[k] / 2, L[k]) - L[k] / 2), p1 = w.map((v, k) => v + C[k]), p0 = p1.map((v, k) => v + a[k] - b[k]); let m = 1; for (let k = 0; k < 3; k++) m *= 1 - doux(Math.abs(w[k]) / (L[k] / 2), .7, 1); if (filtre) m *= filtre(p1, i); ajoute(p0, p1, typeof col === 'function' ? col(i, p1) : col, I * m * (.3 + 1.4 * h(i, 5) ** 3), r * (.5 + h(i, 6))); } };
  // braises : naissent sur la trajectoire de la comète et restent sur place en s'éteignant
  const braises = (N, P, v, I, r, col = ROUGE, fin = 1e9) => { for (let i = 0; i < N; i++) { const per = P * (.5 + h(i, 5)), tb = Math.floor((f + h(i, 6) * per) / per) * per - h(i, 6) * per, age = f - tb; if (tb < M.debut || tb > fin) continue; const k0 = K(tb), d = dirs[i], u = a => { const s = v * h(i, 7) * (1 - Math.exp(-Math.max(a, 0) / 7)); return [k0[0] + d[0] * s, k0[1] + d[1] * s, k0[2] + d[2] * s - .0016 * a * a]; }, q = age / per; ajoute(u(age - O), u(age + O), q < .3 ? [1, .25, .14] : col, I * (1 - q) ** 2 * lin(age, 0, .6), r * (.4 + .9 * h(i, 3))); } };
  if (nom === 'architecture') {
    const k = doux(f, 22, 70); air(700, [9, 22, 13], f < 75 ? [.8, .88, 1] : [1, .45, .42], .55 * k, .010, [.01, 0, .012]);
    if (f > 15 && f < 60) { const k0 = K(15); for (let i = 0; i < 420; i++) { const d = dirs[i], v = 2 + 16 * h(i, 3) ** 2, u = t => { const s = v * (1 - Math.exp(-Math.max(t - 15, 0) / 9)); return [k0[0] + d[0] * s * .8, k0[1] - Math.abs(d[1]) * s, k0[2] + d[2] * s * .8]; }; ajoute(u(f - O), u(f + O), ROUGE, 9 * choc(f, 15, 9 + 10 * h(i, 4)), .028 * (.4 + h(i, 6))); } }
    if (f > 75) { const k0 = K(75); for (let i = 0; i < 2600; i++) { const d = dirs[i], v = 6 + 46 * h(i, 3), t0 = 75 + h(i, 5) * 2.5, u = t => { const s = v * (1 - Math.exp(-Math.max(t - t0, 0) / 8)); return [k0[0] + d[0] * s * .42 * (1 + .1 * Math.sin(s + i)), k0[1] - (Math.abs(d[1]) * .8 + .12) * s, k0[2] + d[2] * s * .6]; }; ajoute(u(f - O), u(f + O), h(i, 6) < .12 ? [1, .55, .4] : ROUGE, 10 * choc(f, t0, 9 + 22 * h(i, 4)), .030 * (.35 + h(i, 7))); } }
    if (f > 105) braises(900, 26, 1.1, 9, .014);
  } else if (nom === 'nuit_d_eau') { air(900, [16, 34, 12], (i) => h(i, 7) < .05 ? [1, .1, .1] : [.62, .95, .95], .85, .016, [.012, 0, .008], p => doux(p[2], 0, .5)); braises(900, 30, .8, 10, .013, ROUGE, 172); if (f > 173) for (let i = 0; i < 900; i++) { const t0 = 173 + 9 * h(i, 2), z = K(t0)[2], s = h(i, 1) < .5 ? -1 : 1, u = t => { const a = Math.max(t - t0, 0); return [s * (.05 + a * .22 * h(i, 3)), 74.5 - a * (.15 + .5 * h(i, 4)), z + (h(i, 5) - .5) * a * .3 - .010 * a * a]; }; ajoute(u(f - O), u(f + O), h(i, 6) < .2 ? [1, .5, .35] : ROUGE, 12 * choc(f, t0, 6), .030 * (.4 + h(i, 7))); }
  } else if (nom === 'ville_machine') { air(700, [11, 34, 17], i => h(i, 7) < .6 ? [.12, .72, 1] : h(i, 7) < .9 ? [.42, .18, 1] : [1, .1, .12], 1.5, .016, [0, -.5, 0]); braises(900, 20, .9, 9, .013); }
  else if (nom === 'instant') {
    const T = M.temps(f), T0 = M.temps(f - O), T1 = M.temps(f + O), r = (v, t) => .6 + v * (1 - Math.exp(-Math.max(t, 0) / 6)) + .035 * v * t, fige = cloche(f, 234, 9);
    const inc = .42, tw = -.55, anneau = a => { const x = Math.cos(a), y = Math.sin(a), z = y * Math.sin(inc), y1 = y * Math.cos(inc); return [x * Math.cos(tw) - z * Math.sin(tw), y1, x * Math.sin(tw) + z * Math.cos(tw)]; };
    for (let i = 0; i < 7600; i++) { const q = h(i, 2); let d, v, I, w = .55, c = h(i, 6) < .16 ? [1, .78, .5] : h(i, 6) < .88 ? TIEDE : [.45, .68, 1];
      if (q < .46) { d = anneau(6.2832 * h(i, 0)); v = 3.5 + .9 * (h(i, 1) - .5) * h(i, 3) + .22 * Math.sin(13 * h(i, 0) * 6.2832) * h(i, 4); const e = (h(i, 5) - .5) * .05; d = [d[0] + e, d[1] - e * .5, d[2] + e]; I = 3.4; w = .35; }     // l'anneau de choc
      else if (q < .60) { d = dirs[i]; v = 4 + 15 * h(i, 3) ** 1.2; I = 15; w = 2 + 4.5 * h(i, 5); }                                              // fils suspendus : la trace de chaque débris
      else { d = dirs[i]; v = 1.5 + 17 * h(i, 3) ** 1.3; I = 1.5; w = .15; }
      const u = t => { const s = r(v, t), a = .10 * Math.sin(v * 3 + i) * s * .12; return [d[0] * s + a, d[1] * s - a, d[2] * s + a * .5]; }; ajoute(u(Math.max(T0 - w * lin(f, 217, 221), 0)), u(T1), c, I * (1 + 16 * Math.exp(-T / 2.8)) * (.25 + 1.6 * h(i, 4) ** 3) * (1 + .4 * fige * Math.sin(f * .5 + i)), (q < .60 && q >= .46 ? .010 : .015) * (.4 + h(i, 7))); }
    if (f > 243) braises(420, 14, .6, 14 * (1 - doux(f, 248, 253)), .013, ROUGE); }
  else if (nom === 'reve_liquide') { air(420, [9, 22, 13], [1, .97, 1], 1.1, .012, [.012, .01, .02]); }
  else if (nom === 'convergence') {
    const COUL = [[.5, 1, .95], [.15, .7, 1], [1, .55, .16], [.92, .8, 1]], P0 = K(290), arr = 1 - doux(f, 318, 326);
    for (let i = 0; i < 7600; i++) { const t0 = 286 + 30 * h(i, 2) ** .9, d = 11 + 12 * h(i, 3), k = entree(f, t0, t0 + d, 1.8); if (f < t0 - 1 || k >= 1) continue; const R = 2.5 + 15 * h(i, 4) ** .8, an = 6.2832 * h(i, 5), y = -16 + 26 * h(i, 6), u = t => { const s = entree(t, t0, t0 + d, 1.8), rr = R * (1 - s) ** .8, a = an + 5.4 * s * s; return [P0[0] + rr * Math.cos(a), P0[1] + y * (1 - s) ** 1.2, P0[2] + rr * Math.sin(a)]; }, c = COUL[i & 3], w = doux(k, .55, .95); ajoute(u(f - O), u(f + O), c.map((v, j) => mix(v, ROUGE[j], w)), 4.2 * doux(k, 0, .12) * (1 + 1.6 * k * k) * (.3 + h(i, 7)), .020 * (.4 + e(i, 1))); }
    if (f > 312) air(700, [18, 26, 20], ROUGE, 1.5 * doux(f, 312, 330) * (1 - doux(f, 347, 354)), .016, [.01, -.02, .035]); }
  else if (nom === 'fond') { air(380, [9, 20, 14], ROUGE, .9 * doux(f, 361, 380), .011, [.006, .004, .016], p => doux(Math.hypot(p[0], p[2] * .6) / Math.max(p[1] - C[1], 1), .06, .22)); }
  return n;
}
export function comete(nom, f) { // force du coeur et de la traînée
  if (nom === 'architecture') return { c: 26 * doux(f, 0, 9) * (1 + 3.2 * choc(f, 15, 4) + 6 * choc(f, 75, 5)) * (1 + .05 * Math.sin(f * .7)), r: .15 * (.4 + .6 * doux(f, 0, 12)) * (1 + 1.1 * choc(f, 15, 3)) * (1 + 1.6 * choc(f, 75, 5)) * mix(1, .55, doux(f, 106, 122)), t: doux(f, 108, 116) };
  if (nom === 'nuit_d_eau') return { c: 30, r: .085 * (1 + .8 * choc(f, 173, 5)), t: 1 - .75 * doux(f, 172, 176) }; if (nom === 'ville_machine') return { c: 30 * (1 + 2 * entree(f, 208, 216)), r: .08, t: 1 };
  if (nom === 'instant') return { c: 30 * lin(f, 242.5, 244) * (1 - doux(f, 249, 254)), r: .07, t: lin(f, 242.5, 244) * (1 - doux(f, 250, 254)) }; if (nom === 'convergence') return { c: 22 * doux(f, 286, 296) * (1 - doux(f, 316, 326)), r: .16 * (1 + 1.4 * cloche(f, 307, 6)), t: 0 }; return { c: 0, r: .1, t: 0 };
}
const BR = 5, NS = 44; export const NRUBAN = BR * NS * 2;
export function ruban(M, nom, f, k, out) { // cinq brins torsadés autour de la trajectoire
  let v = 0; for (let b = 0; b < BR; b++) for (let i = 0; i < NS; i++) { const age = 13 * (i / (NS - 1)) ** 1.35, P = t => { const p = M.comete(t), a = (f - t), s = b ? .011 * a * (1 + .4 * b) * (.7 + .3 * Math.sin(a * .5 + b)) : 0, w = t * .55 + b * 1.57; return [p[0] + Math.cos(w) * s, p[1], p[2] + Math.sin(w) * s]; }, p = P(f - age), q = P(f - age - .3), A = k * (1 - i / (NS - 1)) ** 2.1 * (b ? 2.6 : 13), c = i < 5 && !b ? [1, .34, .22] : ROUGE;
    for (const s of [-1, 1]) { out.position.set(p, v * 3); out.av.set(q, v * 3); out.col.set([...c, A], v * 4); out.cote[v] = s; out.larg[v] = (b ? .012 : .045) * (1 - .75 * i / NS); v++; } }
}
export const indexRuban = () => { const x = []; for (let b = 0; b < BR; b++) for (let i = 0; i < NS - 1; i++) { const o = (b * NS + i) * 2; x.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); } return x; };
