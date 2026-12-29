import * as THREE from 'three';
import * as T from './timeline.js';
import { buildCityScenes } from './city.js';
import { buildRoom } from './room.js';

/* Rendu d'une image = moyenne de S sous-images (anticrénelage, flou de mouvement, profondeur de champ, ombres douces). */
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const RT = (w, h, type, o = {}) => new THREE.WebGLRenderTarget(w, h, { type, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, generateMipmaps: false, ...o });
const QUAD_V = `precision highp float; in vec3 position; out vec2 vU; void main(){ vU=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }`;

async function logoTexture() {
  // Tracé officiel : couverture (R) et distance normalisée au contour (G)
  const svg = await (await fetch('/assets/brand/netflix-wordmark.svg')).text(), d = svg.match(/ d="([^"]+)"/)[1];
  const W = 2472, H = 664, c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d', { willReadFrequently: true });
  x.setTransform(W / 309, 0, 0, H / 83, 0, 0); x.fillStyle = '#fff'; x.fill(new Path2D(d)); const px = x.getImageData(0, 0, W, H).data;
  const wm = T.SCREEN.w * 0.63, out = new Uint8Array(W * H * 4);
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const a = (H - 1 - j) * W + i; out[a * 4] = px[(j * W + i) * 4 + 3]; out[a * 4 + 3] = 255; }
  // distance euclidienne exacte aux lettres (Felzenszwalb), sur toute la surface de l'écran, puis adoucie
  const w = 664, h = Math.round(w * T.SCREEN.h / T.SCREEN.w), m = T.SCREEN.w / w, INF = 1e12, g = new Float64Array(w * h), lh = wm * 83 / 309;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const X = ((i + .5) * m - T.SCREEN.w / 2) / wm + .5, Y = ((j + .5) * m - T.SCREEN.h / 2) / lh + .5; const u = Math.floor(X * W), v = Math.floor((1 - Y) * H); g[j * w + i] = u >= 0 && u < W && v >= 0 && v < H && px[(v * W + u) * 4 + 3] > 127 ? 0 : INF; }
  const edt = (f, n) => { const v = new Int32Array(n), z = new Float64Array(n + 1), o = new Float64Array(n); let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF; for (let a = 1; a < n; a++) { let s; do { s = ((f[a] + a * a) - (f[v[k]] + v[k] * v[k])) / (2 * a - 2 * v[k]); } while (s <= z[k] && --k >= 0); k++; v[k] = a; z[k] = s; z[k + 1] = INF; } k = 0; for (let a = 0; a < n; a++) { while (z[k + 1] < a) k++; o[a] = (a - v[k]) ** 2 + f[v[k]]; } return o; };
  for (let i = 0; i < w; i++) { const l = new Float64Array(h); for (let j = 0; j < h; j++) l[j] = g[j * w + i]; const o = edt(l, h); for (let j = 0; j < h; j++) g[j * w + i] = o[j]; }
  for (let j = 0; j < h; j++) g.set(edt(g.slice(j * w, j * w + w), w), j * w);
  let D = Float32Array.from(g, x => Math.sqrt(x) * m); const cl = (x, n) => Math.min(n - 1, Math.max(0, x)), rad = 9;
  for (let p = 0; p < 3; p++) for (const [dx, dy] of [[1, 0], [0, 1]]) { const E = new Float32Array(w * h); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { let q = 0; for (let r = -rad; r <= rad; r++) q += D[cl(j + dy * r, h) * w + cl(i + dx * r, w)]; E[j * w + i] = q / (2 * rad + 1); } D = E; }
  const F = new Float32Array(w * h * 4); D.forEach((x, i) => { F[i * 4] = x; }); const dist = new THREE.DataTexture(F, w, h, THREE.RGBAFormat, THREE.FloatType); dist.minFilter = dist.magFilter = THREE.LinearFilter; dist.needsUpdate = true;
  const t = new THREE.DataTexture(out, W, H, THREE.RGBAFormat, THREE.UnsignedByteType); t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true;
  return { tex: t, dist, half: new THREE.Vector2(wm / 2, lh / 2) };
}

export const TYPE = { family: 'Hanken Grotesk', file: 'hanken-grotesk-latin-600-normal.woff2', weight: 600, track: 0.075, size: 0.098 };
async function textTexture() {
  const face = new FontFace(TYPE.family, `url(/assets/fonts/${TYPE.file})`, { weight: String(TYPE.weight) }); await face.load(); document.fonts.add(face);
  const W = 2600, H = 760, c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d', { willReadFrequently: true });
  const ppm = W / 1.56, fs = TYPE.size * ppm; x.font = `${TYPE.weight} ${fs}px "${TYPE.family}"`; x.letterSpacing = `${TYPE.track * fs}px`; x.textBaseline = 'alphabetic'; x.fillStyle = '#fff';
  const lines = ['LE MONDE S’ÉTEINT.', 'NETFLIX RESTE.'], widths = lines.map(l => x.measureText(l).width - TYPE.track * fs);
  const out = new Uint8Array(W * H * 4);
  lines.forEach((l, k) => { x.clearRect(0, 0, W, H); x.fillText(l, (W - widths[k]) / 2, k ? 640 : 300); const px = x.getImageData(0, 0, W, H).data; for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) out[((H - 1 - j) * W + i) * 4 + k] = px[(j * W + i) * 4 + 3]; });
  const t = new THREE.DataTexture(out, W, H, THREE.RGBAFormat, THREE.UnsignedByteType); t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
  return { tex: t, half: new THREE.Vector2(1.56 / 2, 1.56 / 2 * H / W), widths: widths.map(w => w / ppm) };
}

const POST = /* glsl */`precision highp float; precision highp int; in vec2 vU; layout(location=0) out vec4 o;
uniform sampler2D tA,tB[7],tText; uniform vec2 uPx; uniform float uE,uBloom,uFrame,uInside; uniform mat4 uInvPV; uniform vec3 uCamP; uniform vec2 uTextHalf,uLines; uniform float uTextY,uTV;
uint pcg(uint v){ uint s=v*747796405u+2891336453u; uint w=((s>>((s>>28u)+4u))^s)*277803737u; return (w>>22u)^w; }
float rnd(uint a){ return float(pcg(a))/4294967295.; }
vec3 film(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
vec3 enc(vec3 c){ return mix(c*12.92,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,c)); }
void main(){
  vec4 a=texture(tA,vU); a.rgb=max(a.rgb-vec3(.7835,.00273,.007)*a.a*uTV,vec3(0.)); // l'écran est restitué à part, plus bas
  vec3 b=texture(tB[0],vU).rgb*.20+texture(tB[1],vU).rgb*.20+texture(tB[2],vU).rgb*.18+texture(tB[3],vU).rgb*.15+texture(tB[4],vU).rgb*.12+texture(tB[5],vU).rgb*.09+texture(tB[6],vU).rgb*.06;
  vec3 c=mix(a.rgb,b,uBloom);
  vec2 q=(vU-.5)*vec2(.9,1.); c*=1.-.62*smoothstep(.22,.80,length(q))*.75;
  vec3 g=film(c*uE); float l=dot(g,vec3(.2126,.7152,.0722)); g=enc(g);
  g=mix(g,g*g*(3.-2.*g),.38*smoothstep(.02,.25,l));       // contraste, sans boucher les noirs
  g=mix(vec3(8./255.),vec3(1.),g);                          // le noir le plus profond est #080808
  // rouge de marque exact, hors étalonnage
  float m=clamp(a.a,0.,1.); g=mix(g,vec3(229.,9.,20.)/255.,m);
  // slogan, posé sur le mur sous l'écran
  if(uLines.x+uLines.y>0.){ vec4 f=uInvPV*vec4(vU*2.-1.,1.,1.),n=uInvPV*vec4(vU*2.-1.,-1.,1.); vec3 d=f.xyz/f.w-n.xyz/n.w; vec3 p=uCamP+d*(-uCamP.z/d.z); vec2 t=(p.xy-vec2(0.,uTextY))/uTextHalf*.5+.5;
    if(all(greaterThan(t,vec2(0.)))&&all(lessThan(t,vec2(1.)))){ vec2 k=texture(tText,t).rg; vec2 e=enc(vec3(uLines,0.)).xy; g=mix(g,vec3(242./255.),k.x*e.x); g=mix(g,vec3(242./255.),k.y*e.y); } }
  // grain argentique, plus présent dans les tons moyens ; casse aussi les bandes dans les noirs
  uint s=uint(gl_FragCoord.x)+uint(gl_FragCoord.y)*1920u+uint(uFrame)*2073600u; float r=rnd(s)+rnd(s^0x9e3779b9u)-1.; float amt=(2.0+3.8*sqrt(max(l,0.))*(1.-l*.6))/255.*(1.-.8*m); g+=r*amt;
  o=vec4(g,1.); }`;

export async function createFilm(canvas, W, H) {
  const R = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  R.setPixelRatio(1); R.setSize(W, H, false); R.autoClear = false; R.outputColorSpace = THREE.LinearSRGBColorSpace; R.toneMapping = THREE.NoToneMapping;
  const HF = THREE.HalfFloatType, logo = await logoTexture(), text = await textTexture();
  const v = x => ({ value: x });
  const main = RT(W, H, HF, { depthBuffer: true, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), refl = RT(Math.ceil(W / 2), Math.ceil(H / 2), HF, { depthBuffer: true }), acc = RT(W, H, THREE.FloatType, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  const reflB = [0, 1].map(() => RT(Math.ceil(W / 4), Math.ceil(H / 4), HF));
  const accH = RT(W, H, HF), shadow = RT(1024, 1024, HF, { depthBuffer: true, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  const U = { uT: v(0), uCam: v(new THREE.Vector3()), uSky: v(1), uRed: v(0), uSeed: v(0), uRes: v(new THREE.Vector2(W, H)), uDrive: v(0), uInvPV: v(new THREE.Matrix4()), uReflOn: v(1),
    uArea: v(new THREE.Vector4()), uLum: v(1), uField: v(1), tShadow: v(shadow.texture), uShadowPV: v(new THREE.Matrix4()), uShadowPos: v(new THREE.Vector3()), uIn: v(0), uGlass: v(1),
    tLogo: v(logo.tex), tDist: v(logo.dist), uReveal: v(0), uBloomTV: v(1), uLogoHalf: v(logo.half), uMoon: v(0), tMoon: v(null), uLens: v(0) };
  const cam = new THREE.PerspectiveCamera(50, W / H, 1, 7000); cam.rotation.order = 'YXZ'; const sc = new THREE.PerspectiveCamera(150, 1, .03, 8);
  const city = buildCityScenes(U, [refl.texture, reflB[1].texture]), room = buildRoom(U);

  { const m = new THREE.WebGLRenderTarget(4096, 4096, { type: THREE.FloatType, format: THREE.RedFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true, generateMipmaps: false }); R.setRenderTarget(m); R.setClearColor(0, 0); R.clear(true, true, false); R.render(city.moonScene, cam); U.tMoon.value = m.texture; }

  const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const qs = new THREE.Scene(), qm = new THREE.Mesh(tri); qm.frustumCulled = false; qs.add(qm); const qc = new THREE.Camera();
  const pass = (m, t) => { qm.material = m; R.setRenderTarget(t); R.render(qs, qc); };
  const Q = (fs, u, o = {}) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: QUAD_V, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false, ...o });
  const addM = Q(`precision highp float; in vec2 vU; uniform sampler2D t; uniform float w; layout(location=0) out vec4 o; void main(){ vec4 c=texelFetch(t,ivec2(gl_FragCoord.xy),0); o=vec4(min(c.rgb,vec3(60.)),c.a)*w; }`, { t: v(main.texture), w: v(1) }, { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor });
  const copyM = Q(`precision highp float; in vec2 vU; uniform sampler2D t; layout(location=0) out vec4 o; void main(){ o=texelFetch(t,ivec2(gl_FragCoord.xy),0); }`, { t: v(acc.texture) });
  const downM = Q(`precision highp float; in vec2 vU; uniform sampler2D t; uniform vec2 p; layout(location=0) out vec4 o; vec3 s(float x,float y){ return texture(t,vU+vec2(x,y)*p).rgb; } void main(){ vec3 c=s(0.,0.)*.125+(s(-2.,-2.)+s(2.,-2.)+s(-2.,2.)+s(2.,2.))*.03125+(s(0.,-2.)+s(-2.,0.)+s(2.,0.)+s(0.,2.))*.0625+(s(-1.,-1.)+s(1.,-1.)+s(-1.,1.)+s(1.,1.))*.125; o=vec4(c,1.); }`, { t: v(null), p: v(new THREE.Vector2()) });
  const blurM = Q(`precision highp float; in vec2 vU; uniform sampler2D t; uniform vec2 p; layout(location=0) out vec4 o; void main(){ vec3 c=texture(t,vU).rgb*.1964; float w[4]=float[4](.2969,.0945,.0104,.0); float k[4]=float[4](1.4117,3.2941,5.1765,7.); for(int i=0;i<3;i++) c+=(texture(t,vU+p*k[i]).rgb+texture(t,vU-p*k[i]).rgb)*w[i]; o=vec4(c,1.); }`, { t: v(null), p: v(new THREE.Vector2()) });
  const streakM = Q(`precision highp float; in vec2 vU; uniform sampler2D t; uniform float r; layout(location=0) out vec4 o; void main(){ vec3 c=vec3(0.); float s=0.; for(int i=-8;i<=8;i++){ float k=float(i)/4.; float w=exp(-k*k*.5); c+=min(texture(t,vU+vec2(float((i*i)%5-2)*.0006,k*r)).rgb,vec3(20.))*w; s+=w; } o=vec4(c/s,1.); }`, { t: v(null), r: v(.01) });
  // le flou suit la résolution : l'aperçu et le 1080p ont le même halo
  const chain = []; { let w = W, h = H; for (let i = 0; i < 7; i++) { w = Math.max(2, Math.ceil(w / 2)); h = Math.max(2, Math.ceil(h / 2)); chain.push([RT(w, h, HF), RT(w, h, HF)]); } }
  const skip = Math.max(0, Math.round(Math.log2(1080 / W)));
  const postM = Q(POST, { tA: v(accH.texture), tB: v(chain.map(c => c[0].texture)), tText: v(text.tex), uPx: v(new THREE.Vector2(1 / W, 1 / H)), uE: v(1), uBloom: v(.1), uFrame: v(0), uInside: v(0), uInvPV: v(new THREE.Matrix4()), uCamP: v(new THREE.Vector3()), uTextHalf: v(text.half), uLines: v(new THREE.Vector2()), uTextY: v(95.79), uTV: v(0) });
  postM.uniforms.tB.value = Array.from({ length: 7 }, (_, i) => chain[Math.max(0, i - skip)][0].texture);

  const drive = t => { const a = Math.min(t, 3.7); let s = a; if (t > 3.7) { const k = Math.min(1, (t - 3.7) / 2.5); s += 2.5 * (k - k * k * k + k * k * k * k / 2); } return s; }; // freinage doux jusqu'à l'arrêt
  function setCam(t, jx, jy, lens) {
    const c = T.camera(t); cam.fov = c.fov; cam.near = Math.min(4, Math.max(.06, c.d * .012)); cam.far = c.d < 30 ? 2500 : 7000; cam.aspect = W / H;
    cam.position.set(c.x, c.y, c.z); cam.rotation.set(c.pitch, -(-c.yaw), 0); cam.updateMatrixWorld(true);
    cam.setViewOffset(W, H, jx, jy, W, H);
    if (lens) { // objectif mince : la mise au point reste sur l'écran
      const e = cam.matrixWorld.elements, rx = lens[0], ry = lens[1]; cam.position.x += e[0] * rx + e[4] * ry; cam.position.y += e[1] * rx + e[5] * ry; cam.position.z += e[2] * rx + e[6] * ry; cam.updateMatrixWorld(true);
      const fd = c.d, p = cam.projectionMatrix.elements; p[8] += -(rx / fd) * p[0] * -1 * -1; p[9] += -(ry / fd) * p[5] * -1 * -1; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    }
    U.uInvPV.value.multiplyMatrices(cam.matrixWorld, cam.projectionMatrixInverse); U.uCam.value.copy(cam.position); city.camM.value.set(cam.position.x, -cam.position.y, cam.position.z); return c;
  }

  function state(t) {
    const rv = T.reveal(t); U.uT.value = t; U.uSky.value = T.skyGlow(t); U.uMoon.value = T.moon(t); U.uDrive.value = drive(t); U.uReveal.value = rv.k;
    const k = rv.k, hw = T.SCREEN.w / 2, hh = T.SCREEN.h / 2; U.uArea.value.set(T.mix(hw, logo.half.x, k), T.mix(hh, logo.half.y, k), T.SCREEN.x, T.SCREEN.y);
    const far = T.smooth(60, 300, T.camera(t).d); U.uLum.value = T.mix(3.4, 5.2, far) * T.mix(1, 1.5, k); U.uBloomTV.value = (1 - k) * T.mix(.45, 1, T.smooth(3.5, 6.5, t));
    U.uRed.value = 900 * T.roomLight(t) * T.mix(1, .2, U.uSky.value); U.uGlass.value = 1 - T.smooth(6.6, 12.5, T.camera(t).d);
  }

  function render(frame, S, o = {}) {
    const t0 = frame / T.FPS, sh = o.shutter ?? 0.5; let cc;
    R.setRenderTarget(acc); R.setClearColor(0, 0); R.clear(true, true, false);
    for (let i = 0; i < S; i++) {
      const ts = Math.max(0, t0 + ((i + .5) / S - .5) * sh / T.FPS); state(ts);
      const u1 = halton(i + 1, 2), u2 = halton(i + 1, 3), rr = 1.15 * (u1 < .5 ? Math.sqrt(2 * u1) - 1 : 1 - Math.sqrt(2 - 2 * u1)), r2 = 1.15 * (u2 < .5 ? Math.sqrt(2 * u2) - 1 : 1 - Math.sqrt(2 - 2 * u2));
      const d0 = T.camera(ts).d, lr = S >= 8 ? .012 * (1 - T.smooth(9, 26, d0)) : 0, la = 6.2832 * halton(i + 1, 5), ll = Math.sqrt(halton(i + 1, 7)) * lr;
      cc = setCam(ts, rr, r2, lr > 0 ? [Math.cos(la) * ll, Math.sin(la) * ll] : null); U.uSeed.value = i; U.uIn.value = d0 < T.WINDOW_Z ? 1 : 0;
      if (d0 < 260) {
        const a = U.uArea.value; sc.position.set(a.z + (halton(i + 1, 3) * 2 - 1) * a.x * .96, a.w + (halton(i + 1, 5) * 2 - 1) * a.y * .96, .06); sc.rotation.set(0, Math.PI, 0); sc.updateMatrixWorld(true); U.uShadowPos.value.copy(sc.position); U.uShadowPV.value.multiplyMatrices(sc.projectionMatrix, sc.matrixWorldInverse);
        R.setRenderTarget(shadow); R.setClearColor(0, 0); R.clear(true, true, false); U.tShadow.value = null; R.render(room.solid, sc); U.tShadow.value = shadow.texture;
      }
      const cityOn = d0 > T.WINDOW_Z + .02; U.uReflOn.value = d0 > 14 ? 1 : 0;
      if (cityOn && d0 > 14) { U.uRes.value.set(refl.width, refl.height); R.setRenderTarget(refl); R.setClearColor(0, 0); R.clear(true, true, false); R.render(city.mirror, cam); // reflet étiré verticalement par l'asphalte
        for (const [src, dst, r] of [[refl, reflB[0], .0045], [reflB[0], reflB[1], .0135]]) { streakM.uniforms.t.value = src.texture; streakM.uniforms.r.value = r; pass(streakM, dst); } }
      U.uRes.value.set(W, H); R.setRenderTarget(main); R.setClearColor(0, 0); R.clear(true, true, false);
      R.render(room.group, cam); if (cityOn) R.render(city.main, cam); if (d0 > T.GLASS_Z + .02) { setCam(ts, rr, r2, null); U.uLens.value = lr; R.render(room.glass, cam); } // flou calculé, donc sans grain
      addM.uniforms.w.value = 1 / S; pass(addM, acc);
    }
    pass(copyM, accH);
    let src = accH; for (const [a, b] of chain) { downM.uniforms.t.value = src.texture; downM.uniforms.p.value.set(1 / src.width, 1 / src.height); pass(downM, a); src = a; }
    for (const [a, b] of chain) for (let k = 0; k < 1; k++) { blurM.uniforms.t.value = a.texture; blurM.uniforms.p.value.set(1 / a.width, 0); pass(blurM, b); blurM.uniforms.t.value = b.texture; blurM.uniforms.p.value.set(0, 1 / a.height); pass(blurM, a); }
    state(t0); const c = setCam(t0, 0, 0, null), pu = postM.uniforms, ln = T.textLine(t0);
    pu.uE.value = T.exposure(t0); pu.uBloom.value = T.mix(.17, .06, T.smooth(9.5, 11.6, t0)); pu.uFrame.value = frame; pu.uTV.value = U.uLum.value * U.uBloomTV.value; pu.uInvPV.value.copy(U.uInvPV.value); pu.uCamP.value.copy(cam.position); pu.uLines.value.set(ln.a, ln.b);
    pass(postM, null); return { d: c.d, info: { buildings: city.count, lights: city.lights, cars: city.cars, textWidths: text.widths } };
  }
  return { render, R, U };
}
