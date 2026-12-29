// Chronologie unique du film. Tout (image, et plus tard son) est une fonction pure du temps.
export const FPS = 30, FRAMES = 450, DURATION = 15;
export const WIDTH = 1080, HEIGHT = 1920;

// Repères du monde, en mètres. L'écran est le centre du monde : plan z = 0, face à +z.
export const SCREEN = { x: 0, y: 96.5, z: 0.045, w: 1.66, h: 0.934 };
export const FLOOR_Y = 95.2, CEIL_Y = 97.95, WINDOW_Z = 5.5, GLASS_Z = 5.37;
export const WIN = { x0: -1.6, x1: 1.6, y0: 95.35, y1: 97.8 };
export const EYE_Y = 96.23;

export const CUES = {
  first: [3.0, 3.5, 3.9],      // trois avertissements
  waveStart: 4.1, waveEnd: 5.7,
  last: [5.98, 6.09, 6.2],     // les trois dernières lampes ; la toute dernière est juste sous la fenêtre rouge
  silence: 6.2,                // le bourdonnement se coupe
  glass: 11.0,                 // traversée de la vitre + impact
  revealEnd: 11.8,
  line1: 12.0, line2: 12.7, hold: 13.2,
};

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const smoother = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * t * (t * (6 * t - 15) + 10); };
export const mix = (a, b, t) => a + (b - a) * t;

export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Interpolation monotone (Fritsch–Carlson) puis lissage gaussien : aucune cassure d'accélération.
function pchip(keys) {
  const n = keys.length, x = keys.map(k => k[0]), y = keys.map(k => k[1]);
  const h = [], s = [], m = new Array(n).fill(0);
  for (let i = 0; i < n - 1; i++) { h[i] = x[i + 1] - x[i]; s[i] = (y[i + 1] - y[i]) / h[i]; }
  m[0] = s[0]; m[n - 1] = s[n - 2];
  for (let i = 1; i < n - 1; i++) {
    if (s[i - 1] * s[i] <= 0) m[i] = 0;
    else { const w1 = 2 * h[i] + h[i - 1], w2 = h[i] + 2 * h[i - 1]; m[i] = (w1 + w2) / (w1 / s[i - 1] + w2 / s[i]); }
  }
  return t => {
    if (t <= x[0]) return y[0] + m[0] * (t - x[0]);
    if (t >= x[n - 1]) return y[n - 1];
    let i = 0; while (t > x[i + 1]) i++;
    const u = (t - x[i]) / h[i], u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * y[i] + (u3 - 2 * u2 + u) * h[i] * m[i] + (-2 * u3 + 3 * u2) * y[i + 1] + (u3 - u2) * h[i] * m[i + 1];
  };
}
function gauss(f, sigma) {
  const K = 24, w = [], o = []; let sum = 0;
  for (let i = -K; i <= K; i++) { const u = i / K * 3; const g = Math.exp(-u * u / 2); o.push(u * sigma); w.push(g); sum += g; }
  return t => { let a = 0; for (let i = 0; i < w.length; i++) a += w[i] * f(t + o[i]); return a / sum; };
}

// Distance caméra → écran, en logarithme : on pilote le grossissement perçu.
const L = Math.log;
const logD = gauss(pchip([
  [0, L(620)], [3, L(553)], [6, L(480)], [7.2, L(300)], [8.2, L(110)], [9, L(47)], [10, L(15.5)],
  [10.5, L(7.6)], [11.0, L(5.265)], [11.6, L(4.86)], [12.4, L(4.72)], [13.1, L(4.7)], [15, L(4.7)],
]), 0.16);
const fovF = gauss(pchip([[0, 58], [3, 55], [6, 50], [9, 44], [11, 40], [12.8, 38], [15, 38]]), 0.25);
const syF = gauss(pchip([[0, 850], [6, 880], [9, 880], [11, 830], [12.8, 800], [15, 800]]), 0.25);

export function camera(t) {
  const d = Math.exp(logD(t)), fov = fovF(t);
  const k = clamp(d / 620);
  const pk = Math.pow(k, 1.25), pe = Math.pow(4.7 / 620, 1.25);
  const y = EYE_Y + (210 - EYE_Y) * (pk - pe) / (1 - pe);
  const x = -9 * Math.pow(k, 1.6) * (1 - smooth(0, 7.5, t) * 0.6);
  const fpx = (HEIGHT / 2) / Math.tan(fov * Math.PI / 360);
  const off = Math.atan((HEIGHT / 2 - syF(t)) / fpx);
  const pitch = Math.atan2(SCREEN.y - y, d) - off;
  const yaw = Math.atan2(x, d);
  return { x, y, z: d, d, fov, pitch, yaw, fpx };
}

// Heure de la coupure en un point du sol : la panne vient de l'horizon vers nous.
export const WAVE_REF_Z = 470;
export function waveTime(x, z) {
  const D = Math.max(60, Math.hypot(x, WAVE_REF_Z - z));
  return mix(CUES.waveEnd, CUES.waveStart, Math.min(1, Math.log(D / 60) / Math.log(5000 / 60)));
}

// La lune : on ne la voyait pas, la ville l'éclipsait. Elle monte quand tout s'est tu, puis cède à la chambre.
export const MOON = (() => { const v = [-0.74, 0.50, 0.44], l = Math.hypot(...v); return v.map(x => x / l); })();
export const moon = t => smoother(5.9, 7.7, t) * mix(1, 0.48, smooth(8.1, 9.9, t));

// Lueur du ciel, exposition, état de l'écran.
export const skyGlow = t => 1 - 0.10 * smooth(3.0, 4.1, t) - 0.90 * smooth(4.05, 5.9, t);
export const exposure = t => {
  let e = 1.0;
  e = mix(e, 2.6, smoother(5.4, 7.2, t));     // l'œil s'habitue au noir
  e = mix(e, 1.0, smoother(9.4, 11.0, t));    // puis se referme sur l'écran
  return e;
};
// Extinction du champ rouge autour du logotype : 0 = champ plein, 1 = logotype seul.
export const reveal = t => {
  // attaque franche, calée sur l'impact ; fin douce
  const u = clamp((t - CUES.glass + 0.012) / (CUES.revealEnd - CUES.glass + 0.06)); const k = 1 - Math.pow(1 - u, 2.6);
  return { k };
};
export const roomLight = t => mix(1.0, 0.33, 1 - Math.pow(1 - clamp((t - CUES.glass + 0.012) / 1.05), 2.4));
export const textLine = t => {
  const a = smooth(CUES.line1, CUES.line1 + 0.28, t) * mix(1, 0.27, smoother(12.62, 13.15, t)); // lumière linéaire
  const b = smooth(CUES.line2, CUES.line2 + 0.28, t);
  return { a, b };
};
