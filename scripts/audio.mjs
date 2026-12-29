// node scripts/audio.mjs [dossier]   — bande-son entièrement synthétisée, 48 kHz stéréo, calée sur src/timeline.js
// Aucun échantillon : oscillateurs, bruits filtrés à graine fixe, réverbérations calculées.
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { CUES, DURATION, camera, waveTime, clamp, smooth, smoother, mix, rng } from '../src/timeline.js';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), out = path.resolve(root, process.argv[2] || 'audio'); fs.mkdirSync(path.join(out, 'pistes'), { recursive: true });
const SR = 48000, N = SR * DURATION, TAU = 2 * Math.PI, dB = x => Math.pow(10, x / 20);
const st = () => [new Float64Array(N), new Float64Array(N)], S = t => Math.round(t * SR);
const pan = p => [Math.cos((p + 1) * Math.PI / 4), Math.sin((p + 1) * Math.PI / 4)];

/* ---- outils ---- */
const white = seed => { const r = rng(seed); return () => r() * 2 - 1; };
function pink(seed) { const w = white(seed); let a = 0, b = 0, c = 0; return () => { const x = w(); a = .99765 * a + x * .0990460; b = .963 * b + x * .2965164; c = .57 * c + x * 1.0526913; return (a + b + c + x * .1848) * .22; }; }
function svf(q = .707) { let i1 = 0, i2 = 0; return (x, fc) => { const g = Math.tan(Math.PI * Math.min(fc, SR * .45) / SR), k = 1 / q, a1 = 1 / (1 + g * (g + k)), a2 = g * a1, a3 = g * a2, v3 = x - i2, v1 = a1 * i1 + a2 * v3, v2 = i2 + a2 * i1 + a3 * v3; i1 = 2 * v1 - i1; i2 = 2 * v2 - i2; return { lp: v2, bp: v1 * k, hp: x - k * v1 - v2 }; }; }
// variation lente et lisse, -1..1
function drift(seed, hz) { const r = rng(seed), p = Array.from({ length: Math.ceil(DURATION * hz) + 3 }, () => r() * 2 - 1); return t => { const x = t * hz, i = Math.floor(x), u = x - i, s = u * u * (3 - 2 * u); return p[i] * (1 - s) + p[i + 1] * s; }; }
function fft(re, im, inv) { const n = re.length; for (let i = 1, j = 0; i < n; i++) { let b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; } }
  for (let l = 2; l <= n; l <<= 1) { const h = l >> 1, a = (inv ? 1 : -1) * TAU / l, wr = new Float64Array(h), wi = new Float64Array(h); for (let k = 0; k < h; k++) { wr[k] = Math.cos(a * k); wi[k] = Math.sin(a * k); } for (let i = 0; i < n; i += l) for (let k = 0; k < h; k++) { const p = i + k, q = p + h, x = re[q] * wr[k] - im[q] * wi[k], y = re[q] * wi[k] + im[q] * wr[k]; re[q] = re[p] - x; im[q] = im[p] - y; re[p] += x; im[p] += y; } } if (inv) for (let i = 0; i < n; i++) { re[i] /= n; im[i] /= n; } }
function convolve(x, h) { const n = 1 << 20, a = new Float64Array(n), b = new Float64Array(n), c = new Float64Array(n), d = new Float64Array(n); a.set(x); c.set(h); fft(a, b); fft(c, d); for (let i = 0; i < n; i++) { const r = a[i] * c[i] - b[i] * d[i]; b[i] = a[i] * d[i] + b[i] * c[i]; a[i] = r; } fft(a, b, true); return a.subarray(0, N); }
// réponse d'un lieu : bruit décroissant, plus court dans l'aigu
function space(seed, pre, rtLow, rtHigh, tone, early = []) { return [0, 1].map(ch => { const L = Math.ceil((pre + rtLow * 1.1) * SR), h = new Float64Array(L), w = white(seed + ch * 17), f1 = svf(), f2 = svf(), f3 = svf(); let e = 0; for (let i = S(pre); i < L; i++) { const t = i / SR - pre, x = w(), lo = f1(x, 350).lp * 1.7, md = f2(x, 1400).bp, hi = f3(x, tone).hp * .35; const v = (lo * Math.exp(-6.9 * t / rtLow) + md * Math.exp(-6.9 * t / mix(rtLow, rtHigh, .55)) + hi * Math.exp(-6.9 * t / rtHigh)) * Math.min(1, t / .012); h[i] = v; e += v * v; } const g = 1 / Math.sqrt(e); for (let i = 0; i < L; i++) h[i] *= g; early.forEach(([d, a], k) => { h[S(d * (1 + .07 * ch * (k % 2 ? 1 : -1)))] += a; }); return h; }); }
const add = (bus, src, g = 1) => { for (let c = 0; c < 2; c++) for (let i = 0; i < N; i++) bus[c][i] += src[c][i] * g; };
const verb = (src, ir, g) => { const o = [convolve(src[0], ir[0]), convolve(src[1], ir[1])]; for (const c of o) for (let i = 0; i < N; i++) c[i] *= g; return o; };
const run = (t0, t1, fn) => { for (let i = Math.max(0, S(t0)), e = Math.min(N, S(t1)); i < e; i++) fn(i, i / SR); };

const OUT = space(101, .045, 3.4, 1.3, 2600), ROOM = space(202, .009, 1.5, .55, 3000, [[.0061, .30], [.0113, .22], [.0172, .16], [.0239, .11]]);
const ROOT = 36.708; // ré : tout le film tient sur cette note

/* ---- 1. la ville : rumeur, chaussée mouillée ---- */
const ville = st(); {
  for (let c = 0; c < 2; c++) { const p = pink(11 + c), p2 = pink(31 + c), f = svf(), f2 = svf(), h = svf(), m = drift(41 + c, 1.1), m2 = drift(51 + c, .7);
    run(0, 6.2, (i, t) => { const off = smoother(4.05, 5.9, t), cut = 900 * Math.pow(.09, off), a = Math.pow(1 - off, 1.6) * smooth(-.02, .12, t); const lo = f(h(p(), 45).hp, cut).lp, hi = f2(p2(), 1900).bp * Math.pow(1 - smooth(3.9, 5.1, t), 2); ville[c][i] += a * (lo * (.42 + .10 * m(t)) + hi * (.085 + .03 * m2(t))); }); }
  // passages lointains : pneus sur asphalte mouillé
  const r = rng(77); for (const [tc, w, p0, p1, g] of [[.35, .62, -.8, .3, .9], [1.25, .75, .9, -.2, 1], [2.05, .55, -.3, .8, .75], [2.75, .7, .7, -.7, 1], [3.7, .6, -.9, .1, .7]]) { const n = pink(600 + Math.floor(r() * 99)), f = svf(.8), f2 = svf(.6); run(tc - w * 2.2, tc + w * 2.4, (i, t) => { const u = (t - tc) / w, e = Math.exp(-u * u * (u < 0 ? 1.1 : .75)) * (1 - smooth(4.2, 4.9, t)); const dop = 1 - .16 * Math.tanh(u * 1.6), x = n(), y = (f(x, 1500 * dop).bp * .55 + f2(x, 3800 * dop).bp * .30) * e * g * .115, [L, R] = pan(mix(p0, p1, clamp(u * .35 + .5))); ville[0][i] += y * L; ville[1][i] += y * R; }); }
}
// deux avertisseurs très lointains, noyés dans l'écho des rues
const klaxon = st(); for (const [t0, d, f0, p, g] of [[1.42, .34, 370, .55, 1], [2.38, .20, 415, -.6, .7]]) { const f = svf(), [L, R] = pan(p); run(t0, t0 + d + .1, (i, t) => { const u = t - t0, e = Math.min(1, u / .03) * (1 - smooth(d, d + .08, u)); let y = 0; for (const k of [1, 1.259]) for (let h = 1; h < 7; h++) y += Math.sin(TAU * f0 * k * h * u + h) / (h + .6); y = f(y, 1100).lp * e * .030 * g; klaxon[0][i] += y * L; klaxon[1][i] += y * R; }); }
/* ---- 2. le bourdonnement : là depuis la première image, on ne l'entend qu'en le perdant ---- */
const bourdon = st(); { const m = drift(61, 3), f = [[50, .30], [100, 1], [150, .16], [200, .52], [300, .30], [400, .17], [600, .09], [800, .035]]; for (let c = 0; c < 2; c++) run(0, CUES.silence + .012, (i, t) => { let y = 0; for (const [h, a] of f) y += a * Math.sin(TAU * h * t + h * .013 + c * h * .0011); const g = dB(mix(-37, -27.5, smoother(4.3, 6.0, t))) * (1 + .07 * m(t)) * smooth(0, .08, t) * (1 - smooth(CUES.silence, CUES.silence + .010, t)); bourdon[c][i] += y * g; }); }
/* ---- 3. la nappe : chaude, puis elle descend et se durcit ---- */
const nappe = st(); { const V = [[2, .9, 0], [3, .55, 0], [4, .62, 0], [4.5, .26, 0], [6, .26, 0], [8, .16, 0], [9, .08, 0]]; for (let c = 0; c < 2; c++) for (const [k, a] of V) for (const det of [-1, 1]) { let ph = (k * 1.7 + det + c * 2.1) % TAU; const m = drift(700 + Math.round(k * 10) + det + c * 3, .8); run(0, 6.3, (i, t) => { const fall = smoother(4.0, 6.1, t), fr = ROOT * k * (1 + det * .0021 + c * .0007) * Math.pow(2, -fall * (3.2 + (k > 4 ? 1.1 : 0)) / 12); ph += TAU * fr / SR; const hard = 1 + 1.8 * fall, y = Math.tanh(Math.sin(ph) * hard + .3 * fall * Math.sin(ph * 2)) / Math.tanh(hard); nappe[c][i] += y * a * .040 * (.8 + .2 * m(t)) * smooth(0, .5, t) * (1 - smoother(5.0, 6.15, t)); }); } }
/* ---- 4. les coupures : trois relais, puis un disjoncteur par quartier ---- */
const coupures = st(), coupWet = st();
function relais(t0, p, g, far) { const n = white(Math.round(t0 * 1000)), f = svf(1.2), [L, R] = pan(p), modes = [[870, .0080, .55], [1790, .0050, .75], [3140, .0032, .7], [5200, .0020, .4]]; run(t0, t0 + .22, (i, t) => { const u = t - t0, hit = u0 => { const q = u - u0; if (q < 0) return 0; let y = n() * Math.exp(-q / .0014) * .9; for (const [h, d, a] of modes) y += a * Math.sin(TAU * h * q + h) * Math.exp(-q / d); return y + 1.1 * Math.sin(TAU * (150 - 500 * Math.min(q, .08)) * q) * Math.exp(-q / .034); }; const y = f(hit(0) + .42 * hit(.021), mix(7500, 2300, far)).lp * g; coupures[0][i] += y * L; coupures[1][i] += y * R; coupWet[0][i] += y * L * (.16 + .55 * far); coupWet[1][i] += y * R * (.16 + .55 * far); }); }
function disjoncteur(t0, p, g, far) { const n = white(Math.round(t0 * 7777)), f = svf(.8), f2 = svf(1.1), [L, R] = pan(p); let ph = 0; run(t0, t0 + .7, (i, t) => { const u = t - t0; ph += TAU * (46 + 95 * Math.exp(-u / .030)) / SR; const thump = Math.tanh(1.8 * Math.sin(ph)) * Math.exp(-u / .115) * Math.min(1, u / .0012), knock = (Math.sin(TAU * 212 * u) + .7 * Math.sin(TAU * 337 * u + 1) + .35 * Math.sin(TAU * 688 * u)) * Math.exp(-u / .042), arc = f(n(), mix(4200, 700, far)).lp * Math.exp(-u / .018) * 1.5; const y = f2(thump * .95 + knock * .42 + arc * .6, mix(9000, 900, far)).lp * g; coupures[0][i] += y * L; coupures[1][i] += y * R; coupWet[0][i] += y * L * (.35 + 1.1 * far); coupWet[1][i] += y * R * (.35 + 1.1 * far); }); }
relais(CUES.first[0], -.45, .40, .75); relais(CUES.first[1], .55, .46, .35); relais(CUES.first[2], -.60, .54, .12);
const quartiers = [[-420, -4300], [380, -2050], [-260, -1010], [210, -390], [-120, 60], [88, 236], [-60, 334], [0, 412]].map(([x, z]) => ({ x, z, t: waveTime(x, z), D: Math.hypot(x, 470 - z) }));
quartiers.forEach((q, k) => { const far = clamp(Math.log(q.D / 60) / Math.log(80)); disjoncteur(q.t, clamp(q.x / Math.max(110, q.D * .45), -.8, .8), mix(.40, .070, Math.pow(far, .8)) * (k === quartiers.length - 1 ? 1.3 : 1), far); });
// les trois dernières lampes : de minuscules contacts ; le dernier emporte le bourdonnement
CUES.last.forEach((t, k) => relais(t, [-.35, -.2, 0][k], [.045, .055, .10][k], .25));
/* ---- 5. l'air : ce qui reste quand il n'y a plus rien ---- */
const air = st(); { for (let c = 0; c < 2; c++) { const p = pink(81 + c), f = svf(.9), f2 = svf(), m = drift(91 + c, .55); run(6.1, 10.95, (i, t) => { const x = p(); air[c][i] += (f(x, 420 + 160 * m(t)).bp * .30 + f2(x, 2600).bp * .030) * smooth(6.1, 7.0, t) * (1 - smooth(10.2, 10.85, t)) * dB(-19) * (1 + .3 * m(t)); }); }
  // gouttes contre la vitre, au moment où la caméra les traverse
  for (const [t0, p, h, g] of [[10.36, -.5, 2900, .5], [10.52, .6, 3700, .7], [10.63, -.2, 2500, .8], [10.74, .35, 3200, 1]]) { const [L, R] = pan(p); run(t0, t0 + .06, (i, t) => { const u = t - t0, y = Math.sin(TAU * h * u * (1 + 2.2 * u)) * Math.exp(-u / .006) * .030 * g; air[0][i] += y * L; air[1][i] += y * R; }); } }
/* ---- 6. la note : elle s'ouvre avec l'approche ---- */
const note = st(); { const near = t => clamp(1 - Math.log(camera(t).d / 5.37) / Math.log(300 / 5.37)); const H = [[1, 1], [2, .62], [3, .40], [4, .34], [5, .13], [6, .17], [7, .06], [8, .12], [10, .05], [12, .04]];
  for (let c = 0; c < 2; c++) { const f = svf(.9), f0 = svf(.9), w = pink(120 + c), bow = drift(130 + c, 9), slow = drift(140 + c, .9), ph = H.map(([h]) => h * 1.3 + c * .8), ph2 = H.map(([h]) => h * 2.9 + c * 1.9); run(7.2, 10.87, (i, t) => { const k = near(t); let y = 0; const base = ROOT * 4 * (1 + .0009 * slow(t)); H.forEach(([h, a], j) => { ph[j] += TAU * base * h * (1 + .00045 * h) / SR; ph2[j] += TAU * base * h * (1.0031 + .0003 * h) / SR; y += a * (Math.sin(ph[j]) + .55 * Math.sin(ph2[j])); }); y += w() * .5 * (.3 + .7 * k); y *= 1 + .10 * bow(t) * (.4 + k); const cut = 230 * Math.pow(26, Math.pow(k, 1.35)); const v = f0(f(y, cut).lp, cut * 1.3).lp; note[c][i] += v * dB(mix(-46, -20, Math.pow(k, .72))) * smooth(7.3, 8.1, t) * (1 - smooth(10.835, 10.868, t)); }); } }
/* ---- 7. l'impact : un seul, puis du métal frotté ---- */
const impact = st(), impWet = st(); { const T0 = CUES.glass, n = white(9001), f = svf(.8), f2 = svf(.7); let ph = 0;
  run(T0, 14.6, (i, t) => { const u = t - T0; ph += TAU * (ROOT + 62 * Math.exp(-u / .028)) / SR; const sub = Math.tanh(1.5 * Math.sin(ph)) * Math.exp(-u / .62) * .66; let body = 0; for (const [k, a, d] of [[2, .62, .95], [3, .30, .80], [4, .46, .85], [6, .30, .62], [8, .26, .50], [10, .12, .36], [12, .10, .28]]) body += a * Math.sin(TAU * ROOT * k * u + k) * Math.exp(-u / d); body = Math.tanh(1.25 * body) * .62 * Math.min(1, u / .003); const hit = f(n(), 2600 * Math.exp(-u / .03) + 180).lp * Math.exp(-u / .022) * 1.25 + (Math.sin(TAU * 178 * u) + .8 * Math.sin(TAU * 311 * u + .5) + .45 * Math.sin(TAU * 523 * u + 1)) * Math.exp(-u / .050) * .34; const y = (sub + body + f2(hit, 5200).lp) * Math.min(1, u / .0008); impact[0][i] += y * .72; impact[1][i] += y * .72; impWet[0][i] += (body * .7 + hit) * .5; impWet[1][i] += (body * .7 + hit) * .5; });
  // résonance : partiels inharmoniques, attaque lente, frottement irrégulier
  [[4, .20, .05, 1.5], [8.06, .17, .09, 1.35], [11.94, .13, .14, 1.15], [16.4, .11, .18, 1.0], [21.7, .075, .22, .85], [27.2, .05, .26, .70], [34.6, .035, .30, .55], [45.3, .020, .32, .42], [58.7, .013, .20, .34], [77.2, .008, .14, .26]].forEach(([k, a, at, d], j) => { for (let c = 0; c < 2; c++) { const rub = drift(300 + j * 2 + c, 13), sl = drift(340 + j * 2 + c, 2.3); let p = j * 1.1 + c * (.6 + j * .35); run(T0, 14.6, (i, t) => { const u = t - T0; p += TAU * ROOT * k * (1 + .0007 * sl(t) + (c ? .0006 : -.0006)) / SR; const y = Math.sin(p) * a * (1 - Math.exp(-u / at)) * Math.exp(-u / d) * (1 + .38 * rub(t) * Math.exp(-u / 1.4)) * .62; impact[c][i] += y; impWet[c][i] += y * .45; }); } });
}
/* ---- 8. la signature : la première note s'éteint, la seconde reste ---- */
const signature = st(), sigWet = st(); function touche(t0, k, g, d, p) { const [L, R] = pan(p); run(t0, 14.6, (i, t) => { const u = t - t0; let y = 0; for (const [h, a, q] of [[1, 1, 1], [2.003, .30, .55], [3.01, .12, .33], [5.04, .035, .16]]) y += a * Math.sin(TAU * ROOT * k * h * u) * Math.exp(-u / (d * q)); y *= (1 - Math.exp(-u / .007)) * g; signature[0][i] += y * L; signature[1][i] += y * R; sigWet[0][i] += y * L; sigWet[1][i] += y * R; }); }
touche(CUES.line1 + .02, 7.127, .105, .24, -.12);                       // do : retombe aussitôt
touche(CUES.line2 + .02, 8, .118, .85, .06); touche(CUES.line2 + .02, 12, .050, .80, .22); // ré et la : ils tiennent

/* ---- mixage ---- */
const pistes = { ville, bourdon, nappe, coupures: st(), air, note: st(), impact: st(), signature: st() };
add(pistes.coupures, coupures); add(pistes.coupures, verb(coupWet, OUT, .62));
add(pistes.note, note); add(pistes.note, verb(note, OUT, .30));
add(pistes.impact, impact); add(pistes.impact, verb(impWet, ROOM, .55));
add(pistes.signature, signature); add(pistes.signature, verb(sigWet, ROOM, .40));
add(pistes.ville, verb(ville, OUT, .10)); add(pistes.ville, klaxon, .25); add(pistes.ville, verb(klaxon, OUT, 1.0));
// ce qui précède l'impact se vide pendant 0,13 s ; la queue du dehors s'arrête à la vitre ; silence complet à 14,5 s
const vide = t => t < CUES.glass ? 1 - .985 * smooth(CUES.glass - .150, CUES.glass - .118, t) : 0;
const gates = { ville: t => vide(t) * (1 - smooth(6.0, 6.9, t)), bourdon: () => 1, nappe: () => 1, coupures: t => vide(t) * (1 - smooth(6.2, 6.85, t)), air: vide, note: vide, impact: t => 1 - smoother(13.3, 14.5, t), signature: t => 1 - smoother(13.5, 14.5, t) };
const gains = { ville: .70, bourdon: 1, nappe: 1.55, coupures: 1.0, air: 1, note: 1, impact: .78, signature: .95 };
for (const k in pistes) for (const c of pistes[k]) for (let i = 0; i < N; i++) c[i] *= gates[k](i / SR) * gains[k];
// saturation douce des crêtes, piste par piste : le limiteur final n'a presque plus à travailler
const doux = (x, c) => c * Math.tanh(x / c); for (const [k, c] of [['impact', .74], ['coupures', .50]]) for (const b of pistes[k]) for (let i = 0; i < N; i++) b[i] = doux(b[i], c);
const master = st(); for (const k in pistes) add(master, pistes[k]);
for (const c of master) { const h = svf(); for (let i = 0; i < N; i++) c[i] = h(c[i], 24).hp; }
const G = +(process.env.GAIN_DB || 2.8), CEIL = dB(+(process.env.CEIL_DB || -1.6));
// limiteur à anticipation (2 ms), stéréo lié, mesure suréchantillonnée ×4
{ const g = dB(G), LA = 96, need = new Float64Array(N); const at = (c, x) => { const i = Math.floor(x), u = x - i, a = c[i - 1] || 0, b = c[i] || 0, d = c[i + 1] || 0, e = c[i + 2] || 0; return b + .5 * u * (d - a + u * (2 * a - 5 * b + 4 * d - e + u * (3 * (b - d) + e - a))); };
  for (let i = 0; i < N; i++) { let p = 0; for (const c of master) for (let k = 0; k < 4; k++) p = Math.max(p, Math.abs(at(c, i + k / 4)) * g); need[i] = p > CEIL ? CEIL / p : 1; }
  const hold = new Float64Array(N); for (let i = 0; i < N; i++) { let m = 1; for (let k = 0; k <= LA; k++) if (i + k < N && need[i + k] < m) m = need[i + k]; hold[i] = m; }
  let r = 1, box = new Float64Array(LA).fill(1), sum = LA, j = 0, min = 1, zones = {}; for (let i = 0; i < N; i++) { r = Math.min(hold[i], r + (1 - r) * (1 - Math.exp(-1 / (.09 * SR)))); sum += r - box[j]; box[j] = r; j = (j + 1) % LA; const a = sum / LA; min = Math.min(min, a); if (a < .84) { const z = (i / SR).toFixed(1); zones[z] = Math.min(zones[z] ?? 1, a); } for (const c of master) c[i] *= g * a; } console.log('réduction maximale du limiteur', (20 * Math.log10(min)).toFixed(1), 'dB ; au-delà de 1,5 dB à', Object.entries(zones).sort((a, b) => a[0] - b[0]).map(([z, a]) => z + ' s (' + (20 * Math.log10(a)).toFixed(1) + ')').join(' ')); }

function wav(file, [L, R]) { const b = Buffer.alloc(44 + N * 6), r = rng(4); b.write('RIFF', 0); b.writeUInt32LE(36 + N * 6, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 6, 28); b.writeUInt16LE(6, 32); b.writeUInt16LE(24, 34); b.write('data', 36); b.writeUInt32LE(N * 6, 40); let o = 44; for (let i = 0; i < N; i++) for (const c of [L, R]) { b.writeIntLE(clamp(Math.round(c[i] * 8388607 + (c[i] ? r() - .5 : 0)), -8388608, 8388607), o, 3); o += 3; } fs.writeFileSync(file, b); }
wav(path.join(out, 'bande-son.wav'), master); for (const k in pistes) wav(path.join(out, 'pistes', k + '.wav'), pistes[k]);
const rms = (c, a, b) => { let s = 0; for (let i = S(a); i < S(b); i++) s += c[0][i] ** 2 + c[1][i] ** 2; return 10 * Math.log10(s / (2 * (S(b) - S(a))) + 1e-12); };
console.log('niveau (dBFS efficace) par demi-seconde'); for (let t = 0; t < 15; t += .5) console.log(t.toFixed(1).padStart(5), rms(master, t, t + .5).toFixed(1).padStart(7), Object.entries(pistes).map(([k, p]) => k.slice(0, 5) + ' ' + rms(p, t, t + .5).toFixed(0)).filter(x => !/-1[0-9]{2}/.test(x)).join('  '));
console.log('claquements :', quartiers.map(q => q.t.toFixed(2)).join(' '));
