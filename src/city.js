import * as THREE from 'three';
import { COMMON, SKY_FRAG } from './glsl.js';
import { rng, waveTime, CUES, MOON, WIN, FLOOR_Y, WINDOW_Z, clamp, smooth, mix } from './timeline.js';

const G3 = THREE.GLSL3;
const f = x => Number(x).toFixed(5);

/* ------------------------------------------------------------------ plan de ville */
function streets() {
  const r = rng(11), xs = [{ c: 0, h: 20 }];
  for (const s of [1, -1]) { let x = 20; while (x < 2300) { const b = 52 + r() * 46; const hw = r() < 0.22 ? 10 : 6.5; x += b + hw; xs.push({ c: s * x, h: hw }); x += hw; } }
  const zs = [{ c: 26, h: 11 }];
  let z = 37; while (z < 760) { const b = 56 + r() * 40, hw = r() < 0.25 ? 10 : 6.5; z += b + hw; zs.push({ c: z, h: hw }); z += hw; }
  z = 15; while (z > -5200) { const b = 58 + r() * 48, hw = r() < 0.2 ? 11 : 6.5; z -= b + hw; zs.push({ c: z, h: hw }); z -= hw; }
  xs.sort((a, b) => a.c - b.c); zs.sort((a, b) => a.c - b.c);
  return { xs, zs };
}
const envelope = (x, z) => {
  const g = (cx, cz, sx, sz, h) => h * Math.exp(-(((x - cx) / sx) ** 2 + ((z - cz) / sz) ** 2));
  return g(-150, -620, 190, 330, 210) + g(260, -900, 200, 420, 230) + g(-620, -1500, 300, 500, 200)
    + g(420, -2300, 500, 600, 220) + g(-190, 250, 90, 130, 55) + g(170, 330, 80, 140, 60) + g(0, -3300, 900, 500, 160);
};

export function buildCity() {
  const { xs, zs } = streets(), r = rng(2026), out = [];
  // type : 0 bureaux verre, 1 résidentiel, 2 lames verticales, 3 bandeaux, 4 balcons, 5 ancien, 6 tour noire, 7 hôtel, 8 immeuble principal
  const spec = {
    0: { fh: [3.8, 4.1], mw: [1.5, 3.0], p: [0.30, 0.66], tp: [0.35, 0.95], br: [0.9, 1.5], alb: 0.030, kind: 0 },
    1: { fh: [2.9, 3.2], mw: [3.2, 4.4], p: [0.24, 0.44], tp: [0.0, 0.5], br: [0.8, 1.35], alb: 0.10, kind: 1 },
    2: { fh: [3.6, 4.0], mw: [2.0, 3.2], p: [0.30, 0.60], tp: [0.25, 0.8], br: [0.9, 1.5], alb: 0.075, kind: 0 },
    3: { fh: [3.5, 3.9], mw: [3.0, 5.0], p: [0.28, 0.58], tp: [0.4, 1.0], br: [0.8, 1.3], alb: 0.11, kind: 2 },
    4: { fh: [2.9, 3.1], mw: [3.8, 5.4], p: [0.30, 0.5], tp: [0.0, 0.45], br: [0.8, 1.3], alb: 0.13, kind: 1 },
    5: { fh: [3.3, 3.9], mw: [2.2, 3.0], p: [0.20, 0.42], tp: [0.0, 0.35], br: [0.7, 1.2], alb: 0.12, kind: 1 },
    6: { fh: [4.0, 4.2], mw: [1.5, 2.0], p: [0.10, 0.24], tp: [0.5, 1.0], br: [1.0, 1.7], alb: 0.012, kind: 0 },
    7: { fh: [3.0, 3.3], mw: [3.4, 4.0], p: [0.34, 0.55], tp: [0.0, 0.3], br: [0.7, 1.0], alb: 0.09, kind: 1 },
    8: { fh: [3.4, 3.4], mw: [3.7, 3.7], p: [0.36, 0.36], tp: [0.0, 0.4], br: [0.9, 1.1], alb: 0.10, kind: 1 },
  };
  const R = ([a, b]) => a + r() * (b - a);
  const style = type => { const s = spec[type]; return { type, fh: R(s.fh), mw: R(s.mw), p: R(s.p), tp: R(s.tp), br: R(s.br), alb: s.alb * (0.6 + r() * 0.8), kind: s.kind, seed: Math.floor(r() * 65535) }; };
  const push = (x, y0, z, w, h, d, st, o = {}) => out.push({ x, y0, z, w, h, d, ...st, tOff: o.tOff, crown: o.crown || 0, part: o.part || 0 });

  function roof(x, y, z, w, d, st, tOff, near) {
    // édicules, groupes froids, cuves : ce qui rend un toit crédible vu du ciel
    const n = near ? 3 + Math.floor(r() * 5) : 1 + Math.floor(r() * 2);
    for (let i = 0; i < n; i++) {
      const big = i === 0, ww = Math.min(w * 0.62, big ? 5 + r() * w * 0.32 : 1.6 + r() * 3.4), dd = Math.min(d * 0.62, big ? 5 + r() * d * 0.32 : 1.6 + r() * 3.4);
      const hh = big ? 2.6 + r() * 3.6 : 0.9 + r() * 1.6;
      push(x + (r() - 0.5) * (w - ww - 1.4), y, z + (r() - 0.5) * (d - dd - 1.4), ww, hh, dd, { ...st, alb: 0.05 + r() * 0.10 }, { tOff, part: 1 });
    }
  }
  function tower(x, z, w, d, h, type, opt = {}) {
    const st = { ...style(type), ...(opt.st || {}) };
    const tOff = opt.tOff ?? waveTime(x, z) + (r() - 0.5) * 0.30;
    const near = z > -260, o = { tOff, crown: opt.crown || 0 };
    if (h > 95 && !opt.plain) {
      const ph = 9 + r() * 12; push(x, 0, z, w, ph, d, { ...st, p: Math.min(0.8, st.p + 0.2) }, { tOff });
      let y = ph, cw = w * (0.80 + r() * 0.14), cd = d * (0.80 + r() * 0.14), left = h - ph;
      const steps = r() < 0.5 ? 1 : 2 + Math.floor(r() * 2);
      for (let i = 0; i < steps; i++) {
        const last = i === steps - 1, hh = last ? left : left * (0.45 + r() * 0.2);
        push(x, y, z, cw, hh, cd, st, { tOff, crown: last ? o.crown : 0 }); y += hh; left -= hh;
        if (!last) { cw *= 0.70 + r() * 0.16; cd *= 0.70 + r() * 0.16; }
      }
      push(x, y, z, cw * 0.62, 4 + r() * 6, cd * 0.62, st, { tOff, part: 1 });
      if (h > 170 && r() < 0.5) push(x, y, z, 0.9, 24 + r() * 30, 0.9, st, { tOff, part: 1 });
    } else {
      push(x, 0, z, w, h, d, st, o);
      if (r() < 0.35 && w > 18 && d > 18 && !opt.plain) { const hh = 3 + r() * 7; push(x + (r() - .5) * w * .3, h, z + (r() - .5) * d * .3, w * 0.55, hh, d * 0.6, st, { tOff }); }
      roof(x, h, z, w, d, st, tOff, near);
    }
  }

  // repères : trois avertissements, puis l'immeuble principal
  tower(-78, -330, 44, 44, 262, 6, { tOff: CUES.first[0], crown: 1, st: { p: 0.42, br: 1.5, tp: 0.7, kind: 0 } });
  tower(62, 118, 32, 36, 88, 3, { tOff: CUES.first[1], plain: true, st: { p: 0.78, br: 1.5, tp: 0.9, kind: 2 } });
  tower(-52, 232, 40, 34, 76, 0, { tOff: CUES.first[2], plain: true, st: { p: 0.82, br: 1.5, tp: 0.6, kind: 2 } });
  const reserved = [[-78, -330, 34], [62, 118, 27], [-52, 232, 30]];

  const hero = { ...style(8), tOff: 5.35, seed: 4242 };
  push(0, 0, WINDOW_Z - 11, 25.9, 105.4, 22, hero, { tOff: 5.35, part: 0 });
  roof(0, 105.4, WINDOW_Z - 11, 25.9, 22, hero, 5.35, true);

  // tours de premier plan : elles encadrent l'image et donnent l'échelle
  tower(-41, 484, 38, 40, 285, 2, { plain: true, st: { mw: 3.4, p: 0.52, tp: 0.45, br: 1.15 } });
  tower(43, 446, 40, 44, 232, 4, { plain: true, st: { p: 0.46, tp: 0.2 } });
  reserved.push([-41, 484, 32], [43, 446, 34]);

  for (let i = 0; i < xs.length - 1; i++) for (let j = 0; j < zs.length - 1; j++) {
    const X0 = xs[i].c + xs[i].h + 3.5, X1 = xs[i + 1].c - xs[i + 1].h - 3.5, Z0 = zs[j].c + zs[j].h + 3.5, Z1 = zs[j + 1].c - zs[j + 1].h - 3.5;
    const cz = (Z0 + Z1) / 2, reach = 75 + Math.max(0, 640 - cz) * 0.40;
    if (Math.min(Math.abs(X0), Math.abs(X1)) > reach || cz > 640) continue;
    const lots = []; const farB = cz < -1500;
    (function split(x0, x1, z0, z1, k) {
      const w = x1 - x0, d = z1 - z0, max = farB ? 62 : 30 + r() * 22;
      if ((w > max || d > max) && k < 5) {
        if (w > d) { const m = x0 + w * (0.36 + r() * 0.28); split(x0, m, z0, z1, k + 1); split(m, x1, z0, z1, k + 1); }
        else { const m = z0 + d * (0.36 + r() * 0.28); split(x0, x1, z0, m, k + 1); split(x0, x1, m, z1, k + 1); }
      } else lots.push([x0, x1, z0, z1]);
    })(X0, X1, Z0, Z1, 0);
    for (const [x0, x1, z0, z1] of lots) {
      const g = 0.4 + r() * 2.2, w = x1 - x0 - g * 2, d = z1 - z0 - g * 2; if (w < 7 || d < 7) continue;
      const x = (x0 + x1) / 2, z = (z0 + z1) / 2;
      if (z < 16 && z > -34 && Math.abs(x) < 34 + w / 2) continue;                 // parvis de l'immeuble principal
      if (reserved.some(([a, b, s]) => Math.abs(x - a) < s + w / 2 - 6 && Math.abs(z - b) < s + d / 2 - 6)) continue;
      if (r() < 0.035) continue;
      const nearHero = Math.exp(-((x / 130) ** 2 + ((z - 20) / 190) ** 2));
      let h = 15 + Math.pow(r(), 1.7) * 46 + envelope(x, z) * Math.pow(r(), 1.5) * 1.25;
      h *= 1 - 0.42 * nearHero;
      if (z > 60 && Math.abs(x) < 75) h = Math.min(h, 84);
      if (z > 300) h = Math.min(h, 96);
      const q = r();
      const type = h > 120 ? [0, 0, 2, 6, 3, 2][Math.floor(q * 6)] : h > 55 ? [0, 1, 2, 3, 4, 7, 0][Math.floor(q * 7)] : [5, 1, 5, 4, 3, 7, 1][Math.floor(q * 7)];
      tower(x, z, w, d, h, type, { crown: h > 150 && r() < 0.4 ? 0.5 + r() * 0.5 : 0 });
    }
  }
  out.sort((a, b) => b.z - a.z); // du plus proche au plus lointain : profite du test de profondeur

  const n = out.length, A = new Float32Array(n * 4), B = new Float32Array(n * 4), C = new Float32Array(n * 4), D = new Float32Array(n * 4), E = new Float32Array(n * 4);
  out.forEach((b, i) => {
    A.set([b.x, b.y0, b.z, b.type], i * 4); B.set([b.w, b.h, b.d, b.seed], i * 4); C.set([b.fh, b.mw, b.p, b.tp], i * 4);
    D.set([b.br, b.tOff, b.crown, b.part], i * 4); E.set([b.alb, b.kind, 0, 0], i * 4);
  });
  const box = new THREE.BoxGeometry(1, 1, 1); box.translate(0, 0.5, 0);
  const g = new THREE.InstancedBufferGeometry(); g.index = box.index; g.setAttribute('position', box.attributes.position); g.setAttribute('normal', box.attributes.normal);
  [['iA', A], ['iB', B], ['iC', C], ['iD', D], ['iE', E]].forEach(([k, v]) => g.setAttribute(k, new THREE.InstancedBufferAttribute(v, 4)));
  g.instanceCount = n;
  return { geometry: g, count: n, xs, zs };
}

const CITY_VERT = COMMON + /* glsl */`
uniform mat4 projectionMatrix, viewMatrix; uniform float uFlip;
in vec3 position, normal; in vec4 iA,iB,iC,iD,iE;
out vec3 vW; out vec3 vL; flat out vec3 vN; flat out vec4 fA,fB,fC,fD,fE;
void main(){ vL=vec3(position.x*iB.x,position.y*iB.y,position.z*iB.z); vW=vL+iA.xyz; vN=normal; fA=iA;fB=iB;fC=iC;fD=iD;fE=iE;
  gl_Position=projectionMatrix*viewMatrix*vec4(vW.x,vW.y*uFlip,vW.z,1.); }`;

// Ombres portées de la lune : une seule carte, calculée une fois, la ville ne bouge pas.
export const MOON_C = [-20, 0, -130], MOON_H = 640;
const MU = (() => { const [x, y, z] = MOON, r = [z, 0, -x], l = Math.hypot(...r), R = r.map(a => a / l); return { R, U: [y * R[2] - z * R[1], z * R[0] - x * R[2], x * R[1] - y * R[0]] }; })();
const V3 = a => `vec3(${a.map(f).join(',')})`;
const MOON_GLSL = /* glsl */`
uniform sampler2D tMoon;
vec3 moonP(vec3 P){ vec3 q=P-${V3(MOON_C)}; return vec3(vec2(dot(q,${V3(MU.R)}),dot(q,${V3(MU.U)}))/${f(MOON_H)}*.5+.5,dot(q,MOOND)); }
// nuages qui passent : la lumière respire, l'immeuble principal reste en retrait
float cloudSh(vec3 P){ vec2 p=P.xz-MOOND.xz/MOOND.y*P.y; float n=fbm(p*.0042+vec2(uT*.075,uT*.022)+vec2(4.1,1.7)); float hero=exp(-(P.x*P.x/900.+(P.z-2.)*(P.z-2.)/700.)); return .27*mix(.18,1.32,smoothstep(.34,.64,n))*(1.-.42*hero); }
float moonRaw(vec3 P,vec3 N);
float moonSh(vec3 P,vec3 N){ return uMoon<.002?0.:moonRaw(P,N)*cloudSh(P); }
float moonRaw(vec3 P,vec3 N){
  vec3 q=moonP(P+N*.45); vec2 e=abs(q.xy-.5); float far=smoothstep(6.,70.,P.y)*.8; float in_=1.-smoothstep(.46,.495,max(e.x,e.y)); if(in_<=0.) return far;
  float j=hash(int(gl_FragCoord.x),int(gl_FragCoord.y),int(uSeed),19)*6.283, r=0.;
  for(int i=0;i<3;i++){ float a=j+float(i)*2.094; r+=step(texture(tMoon,q.xy+vec2(cos(a),sin(a))*(.5+.6*float(i))/4096.).r,q.z+.35); }
  return mix(far,r/3.,in_); }
`;
const CITY_FRAG = COMMON + MOON_GLSL + /* glsl */`
in vec3 vW; in vec3 vL; flat in vec3 vN; flat in vec4 fA,fB,fC,fD,fE;
layout(location=0) out vec4 o;
float I1(float x,float a,float b){ return floor(x)*(b-a)+clamp(fract(x)-a,0.,b-a); }
float cover(float x,float w,float a,float b){ w=max(w,1e-4); return (I1(x+.5*w,a,b)-I1(x-.5*w,a,b))/w; }

// Pièce simulée derrière la vitre : une vraie source, des ombres, du mobilier.
vec3 interior(vec2 q,vec2 s,vec3 rd,int id,bool home,vec3 wc){
  float dep=home?4.6:9.; float tx=(rd.x>0.?s.x-q.x:q.x)/max(abs(rd.x),1e-3), ty=(rd.y>0.?s.y-q.y:q.y)/max(abs(rd.y),1e-3), tz=dep/max(rd.z,1e-3);
  if(!home) tx=1e3;
  float t=min(tx,min(ty,tz)); vec3 h=vec3(q,0.)+rd*t; bool back=t==tz, flr=!back&&t==ty&&rd.y<0., cl=!back&&t==ty&&rd.y>=0.;
  float alb=back?.75:flr?.30:cl?.9:.62; vec3 c=vec3(0.);
  if(home){
    vec3 lp=vec3(s.x*(.2+.6*hash(id,3,3,1)),s.y*(hash(id,3,3,2)<.45?.92:.42),1.0+2.6*hash(id,3,3,3)); vec3 l=lp-h; float d2=dot(l,l);
    float E=1.15/(d2+.55)+.13; if(back){ float bx=h.x/s.x*4.+hash(id,1,1,1); float fh=hash(id,int(bx),5,1); if(h.y<s.y*(.10+.42*fh)) alb*=.22+.3*fh; else if(fract(bx)>.25&&fract(bx)<.75&&h.y>s.y*.5&&h.y<s.y*.78&&fh>.55) alb*=.35; }
    if(flr){ vec2 g=vec2(h.x/s.x*3.,h.z*.9); float f1=hash(id,int(g.x),int(g.y),8); if(f1>.45) alb=.12+.8*f1*f1; }
    c=wc*alb*E*1.25; float sp=length(cross(vec3(q,0.)-lp,rd)); c+=wc*4.5*smoothstep(.17,.10,sp)*step(dot(lp-vec3(q,0.),rd),t);
  } else {
    float fall=mix(1.,.55,h.z/dep); float E=.95*fall;
    if(cl){ vec2 g=vec2(h.x/2.4,h.z/1.8); float pn=step(.18,fract(g.x))*step(.30,fract(g.y))*step(fract(g.y),.62); c=wc*(.35+3.6*pn); }
    else { if(flr){ vec2 g=vec2(h.x/1.7+hash(id,2,2,2),h.z/1.5); float d=step(.16,fract(g.x))*step(.22,fract(g.y)); float w=hash(id,int(g.x),int(g.y),12); alb=mix(.16,.30+.65*w,d); }
      if(back){ float bx=h.x/1.3; alb*=h.y<s.y*.35?.35+.3*hash(id,int(bx),1,7):1.; } c=wc*alb*E*1.35; }
  }
  return c;
}
void main(){
  int type=int(fA.w+.5), seed=int(fB.w+.5), part=int(fD.w+.5), kind=int(fE.y+.5);
  vec3 V=uCam-vec3(vW.x,vW.y,vW.z); float dist=length(V); V/=dist; vec3 N=vN;
  float tOff=fD.y, dt=uT-tOff; float alb=fE.x;
  float live=alive(vW.x,vW.z)*step(dt,0.)+alive(vW.x,vW.z)*step(0.,dt)*.75;
  vec3 amb=vec3(.034,.031,.028)*uSky+vec3(.0180,.0197,.0228);
  float ao=.35+.65*smoothstep(0.,26.,vW.y);
  vec3 col;

  if(N.y>.5){                                   // toits
    vec2 p=vW.xz; float gr=mix(.72,1.25,fbm(p*.33+float(seed)*.01));
    float seam=1.-.25*(cover(p.x/3.2,fwidth(p.x)/3.2,0.,.04)+cover(p.y/2.7,fwidth(p.y)/2.7,0.,.04));
    vec2 e=.5*fB.xz-abs(vL.xz); float edge=min(e.x,e.y); float w=max(fwidth(edge),.01);
    float par=1.-smoothstep(.35-w,.35+w,edge);
    col=amb*(.085+.05*hash(seed,2,2,2))*gr*seam*1.5+amb*par*.16;
    // éclairage technique et verrières, quelques toits seulement
    if(part==0 && hash(seed,9,1,4)<.26){ vec2 c=(vec2(hash(seed,1,5,1),hash(seed,3,5,1))-.5)*fB.xz*.6; float r2=dot(vL.xz-c,vL.xz-c);
      col+=LAMP*.55*exp(-r2/(18.+40.*hash(seed,8,8,1)))*gr*dying(dt-.12,0)*.5; }
    float ms=moonSh(vW,N); float pud=smoothstep(.50,.66,fbm(p*.11+float(seed)*.37));
    col+=MOONC*uMoon*ms*MOOND.y*(.085+.07*hash(seed,2,2,2))*gr*seam*.62+MOONC*uMoon*ms*par*.030;
    col+=mix(vec3(.075,.070,.065)*uSky*.35,MOONC*.030,uMoon)*pud*(.05+.95*pow(1.-sat(V.y),4.)); // flaques : elles rendent le ciel
    col+=redOn(vW,N)*.05;
    o=vec4(haze(col,vW),0.); return;
  }
  bool sx=abs(N.x)>.5; float W=sx?fB.z:fB.x; float u=(sx?vL.z:vL.x)+.5*W; float v=vL.y; int face=sx?(N.x>0.?0:1):(N.z>0.?2:3);
  vec3 Tn=sx?vec3(0.,0.,1.):vec3(1.,0.,0.);
  if(part==1){                                  // édicules techniques
    float gr=.78+.34*noise(vec2(u*.9,v*.35)+float(seed%41)); float lw=fwidth(v*3.2); float lou=mix(1.,.80+.36*smoothstep(.1,.9,fract(v*3.2)),step(.45,hash(seed,4,4,face))*smoothstep(.6,.2,lw));
    col=amb*alb*ao*gr*lou*(1.1+.4*N.z)+redOn(vW,N)*alb*.6+MOONC*uMoon*moonSh(vW,N)*max(dot(N,MOOND),0.)*alb*gr*lou*.75; o=vec4(haze(col,vW),0.); return;
  }
  float fh=fC.x, nM=max(1.,floor(W/fC.y+.5)), mw=W/nM; float nF=max(1.,floor(fB.y/fh)); fh=fB.y/nF;
  float a=.2,b=.8,c=.28,d=.82;                  // embrasure par type
  if(type==0){a=.03;b=.97;c=.24;d=.99;} else if(type==2){a=.20;b=.80;c=.10;d=.99;} else if(type==3){a=.015;b=.985;c=.34;d=.86;}
  else if(type==4){a=.07;b=.93;c=.10;d=.86;} else if(type==5){a=.29;b=.71;c=.24;d=.80;} else if(type==6){a=.02;b=.98;c=.10;d=.99;}
  else if(type==7){a=.14;b=.86;c=.20;d=.84;} else if(type==8){a=.0676;b=.9324;c=.0441;d=.7647;}
  float cu=u/mw, cv=v/fh; float wu=fwidth(cu), wv=fwidth(cv); int iu=int(floor(cu)), iv=int(floor(cv));
  float win=cover(cu,wu,a,b)*cover(cv,wv,c,d);
  float edgeMargin=1.;
  // vitrines en pied d'immeuble
  bool shop=fA.y<.5 && vW.y<4.6 && part==0;

  // allumage de la fenêtre
  float p=fC.z, on, h=hash(iu,iv,seed,face), tp=fC.w, br=1.;
  if(type==0||type==2||type==3||type==6){
    float fl=hash(iv,seed,77,1); int seg=2+int(5.*hash(iv,seed,3,face)); float hs=hash(iu/seg,iv,seed,face+9);
    float pf=p*(fl<.16?1.7:fl<.42?.35:1.); on=step(hs,pf)*step(h,.90); br=(.55+.55*fl)*(.65+.9*pow(hash(iu/seg,iv,seed,face+6),2.)); tp+=.25*(hash(iu/seg,iv,seed,face+4)-.5);
  } else { float hf=hash(iu/2,iv,seed,face+5); on=step(hf,p)*step(h,.82)+step(h,p*.16); on=min(on,1.); tp+=.8*(hash(iu/2,iv,seed,face+4)-.5)*step(.35,h)+.0; br=.28+2.1*pow(hash(iu,iv,seed,face+6),2.6); }
  bool isHero=type==8;
  if(isHero&&face==2&&iu==3&&iv==28){ if(vW.x>-1.6&&vW.x<1.6&&vW.y>95.35&&vW.y<97.8) discard; on=0.; }
  if(isHero&&face==2&&iv>=27&&iv<=29&&iu>=2&&iu<=4) on*=step(.55,h);
  // extinction : le bâtiment, puis l'étage, puis la fenêtre
  float jit=.30*hash(iv,seed,31,2)+.20*hash(iu,iv,seed,face+13); if(hash(iu,iv,seed,face+21)<.03) jit+=.35+.35*h;
  if(isHero&&jit>.6) jit=(iu==3?${f(CUES.last[2])}:iu==0?${f(CUES.last[1])}:${f(CUES.last[0])})-tOff;
  float life=dying(dt-jit*step(3.95,tOff),kind==2&&h<.6?2:kind);
  vec3 wc=mix(WARM,COOL,sat(tp)); if(kind==1&&dt>jit) wc*=vec3(1.,.72,.42);
  vec3 lit=wc*br*fD.x*1.8; bool home=type==1||type==4||type==5||type==7||type==8;
  vec3 rd=vec3(dot(-V,Tn),-V.y,-dot(-V,N)); rd.y=-V.y; rd=normalize(vec3(rd.x,rd.y,max(rd.z,.02)));
#ifndef MIRROR
  if(wu<.55&&on*life>.001){ vec2 q=vec2(fract(cu)*mw,fract(cv)*fh); int rid=iu*131+iv*17+seed; if(!home) q.x+=float(iu)*mw;
    vec3 it=interior(q,vec2(home?mw:1e3,fh),rd,home?rid:iv*17+seed,home,wc)*br*fD.x*1.35;
    float bb=hash(iu,iv,seed,face+30), fu=fract(cu), fv=fract(cv), fw=(fu-a)/(b-a); float bl=bb<.38?(home?bb*2.4:bb*1.6):0.; float down=smoothstep(d-(d-c)*bl-.01,d-(d-c)*bl+.01,fv)*step(.01,bl);
    vec3 cloth=lit*(.40+(home?.10*sin(fw*46.+bb*30.):.05*sin(fv*fh*62.)))*(.65+.5*fv);
    float open=home?.10+.32*hash(iu,iv,seed,face+31):0.; float side=home?max(1.-smoothstep(open-.015,open+.015,fw),smoothstep(1.-open-.015,1.-open+.015,fw)):0.;
    it=mix(it,cloth,max(down*.94,side*.90));
    float mull=home?1.-.85*cover(fw*1.,fwidth(cu)/(b-a),.485,.515):1.; it*=mull;
    lit=mix(it,lit*.52,smoothstep(.28,.55,wu)); } else lit*=.52;
#else
  lit*=.52;
#endif
  float far=smoothstep(.9,2.4,max(wu,wv)); float onA=mix(on,p*.92,far);
  // verre : fresnel, ciel, ville d'en face, fenêtre rouge
  float nv=sat(dot(N,V)); float fr=.04+.96*pow(1.-nv,5.); fr=mix(fr,1.,type==0||type==6?.10:.03);
  vec3 jn=(vec3(hash(iu,iv,seed,40),hash(iu,iv,seed,41),hash(iu,iv,seed,42))-.5)*.012;
  vec3 Rr=reflect(-V,normalize(N+jn)); float az=atan(Rr.x,Rr.z)*22.; float sk=-.02+.20*hash(int(floor(az)),3,5,7)*(.5+.5*hash(int(floor(az*.4)),3,5,8)); float up=smoothstep(sk-.012,sk+.012,Rr.y);
  float cityR=.5+.9*noise(vec2(Rr.x*9.+Rr.z*7.,Rr.y*22.)+float(seed%97)); 
  vec3 env=mix(vec3(.085,.078,.070)*cityR*live,vec3(.075,.070,.065)*uSky,up)+vec3(.0110,.0121,.0141)*(.35+1.5*up*exp(-max(Rr.y,0.)*1.5));
  { vec2 gc=vec2(atan(Rr.x,Rr.z)*46.,Rr.y*74.); int gx=int(floor(gc.x)),gy=int(floor(gc.y)); float gh=hash(gx,gy,seed,60); vec2 gf=fract(gc); float blk=hash(gx/3,gy/5,7,61);
    float dotw=smoothstep(.05,.22,gf.x)*smoothstep(.95,.78,gf.x)*smoothstep(.12,.30,gf.y)*smoothstep(.88,.70,gf.y);
    env+=mix(WARM,COOL,hash(gx/3,gy/5,7,62))*dotw*step(.60,gh)*step(.30,blk)*(.10+.80*gh*blk)*live*(1.-up)*smoothstep(-.95,-.25,Rr.y); }
  env+=MOONC*uMoon*mix(.006*cityR,.014+.040*smoothstep(.35,.75,fbm(Rr.xz/(abs(Rr.y)+.18)*1.6+3.)),up);
  float mdif=max(dot(N,MOOND),0.), ms=mdif>0.?moonSh(vW,N):0.; vec3 ML=MOONC*uMoon*ms*mdif;
  env+=MOONC*uMoon*ms*1.6*pow(sat(dot(Rr,MOOND)),26.);
  vec3 glass=env*fr*1.6+vec3(.0016)+(home?vec3(.0026,.0028,.0031)*(.8+.22*sin(fract(cu)*(38.+20.*h)+h*9.)+.12*sin(fract(cu)*91.+h*5.))*max(step(fract(cu),.12+.34*fract(h*7.)),step(1.-.12-.34*fract(h*11.),fract(cu)))*step(.35,h)*smoothstep(.3,.1,wu):vec3(0.))+RED*uRed*.020*redMirror(vW,Rr,.018)*fr;
  // profondeur des embrasures : la lune rasante découpe le tableau, le linteau et l'appui
  float lt=dot(MOOND,Tn), rec=type==8?.30:type==5||type==1||type==7?.24:.14; float sW=rec*abs(lt)/max(mdif,.08), sH=rec*MOOND.y/max(mdif,.08);
  float um=fract(cu)*mw, vm=fract(cv)*fh; float dj=lt<0.?um-a*mw:b*mw-um, dh=d*fh-vm; float px=max(wu*mw,.012); float inl=smoothstep(sW-px,sW+px,dj)*smoothstep(sH-px,sH+px,dh);
  if(home&&wu<.4){ float cw=.12+.34*fract(h*7.), cw2=1.-.12-.34*fract(h*11.); float cm=step(.35,h)*max(step(fract(cu),cw),step(cw2,fract(cu))); float bl2=hash(iu,iv,seed,face+30)<.30?step(d-(d-c)*(.3+1.6*hash(iu,iv,seed,face+30)),fract(cv)):0.;
    float fold=.72+.28*sin(fract(cu)*(38.+20.*h)+h*9.)+.10*sin(fract(cu)*91.+h*5.); glass+=max(cm*fold,bl2*(.72+.18*sin(vm*70.)*smoothstep(.02,.005,wv*fh)))*(ML*inl*.30+MOONC*uMoon*.0011); 
    glass*=1.-.55*cover((fract(cu)-a)/(b-a),wu/(b-a),.488,.512); }
  // maçonnerie
  float street=exp(-vW.y/11.)*(abs(vW.x)<26.?1.5:1.); 
  vec3 sl=LAMP*.62*street*live+LAMP*.045*exp(-vW.y/60.)*live;
  float tex=.86+.28*noise(vec2(u*.6,v*.18)+float(seed%53)); if(wu<.2) tex*=.90+.2*noise(vec2(u*9.,v*9.));
  float ed=1.; if(type==4||type==3||type==8) ed=1.+.55*cover(cv,wv,0.,.07);
  vec3 wall=(amb*ao*(.80+.18*N.z+.42*max(N.x,0.)-.22*max(-N.x,0.))+sl)*alb*tex*ed*1.7+redOn(vW,N)*max(alb,.09)*tex*ed*.6;
  if(uMoon>.002){ float fine=1.; if(wu<.12){ float st=noise(vec2(u*5.3,v*.32)+float(seed%31)); fine=.80+.30*st+.16*(noise(vec2(u*21.,v*19.))-.5); }
    float lit2=1.+.0*lt; float sill=cover(cv,wv,c-.035,c)*cover(cu,wu,a-.02,b+.02), jamb=lt<0.?cover(cu,wu,b,b+.035/mw*1.6):cover(cu,wu,a-.035/mw*1.6,a), dark=lt<0.?cover(cu,wu,a-.05/mw,a):cover(cu,wu,b,b+.05/mw);
    wall+=ML*max(alb,.05)*tex*ed*fine*1.55*lit2*(1.-.55*dark)+ML*(.10*sill+.16*jamb*cover(cv,wv,c,d))*step(wu,.5); if(wu<.12) wall*=mix(1.,fine,.6); }
  if(isHero&&face==2){ vec2 g=vec2(max(abs(vW.x)-1.6,0.),max(abs(vW.y-96.57)-1.23,0.)); wall+=RED*uRed*.000022*exp(-length(g)*1.3)*tex; }
  float joint=1.-.35*cover(cu,wu,0.,.012)*step(wu,.5); wall*=joint;
  col=mix(wall,glass+lit*onA*life*(1.-fr*.6),win);
  if(type==6||type==2) { // arêtes lumineuses discrètes
    float e=min(u,W-u); float ew=max(fwidth(u),.05); float ln=(1.-smoothstep(.16,.16+ew,e))*min(1.,.2/ew)*step(.86,hash(seed,6,6,6))*step(vW.z,300.); col+=mix(LAMP,COOL,.5)*1.1*ln*dying(dt,0); }
  if(fD.z>0.){ float ct=fB.y-v; float k=smoothstep(11.5,10.5,ct)*(.35+.65*cover(cu,wu,.18,.82)); float ug=.22+.78*pow(sat((ct)/11.),1.6); col=mix(col,mix(COOL,vec3(.9),.4)*1.15*ug*fD.z*dying(dt,2),k*.92); }
  if(shop){ float su=u/6.5; int k=int(floor(su)); float hh=hash(k,seed,face,50); float sw=cover(su,fwidth(su),.05,.95)*smoothstep(.5,.9,v)*(1.-smoothstep(3.6,4.1,v)); col=mix(col,mix(WARM,COOL,hash(k,seed,face,51))*(.5+2.2*hh*hh)*step(.32,hh)*dying(dt-.1*hh,2),sw); }
  o=vec4(haze(col,vW),0.);
}`;

/* ------------------------------------------------------------------ sol mouillé */
function groundMaps(xs, zs) {
  const make = (list, lo, hi) => { const n = hi - lo, a = new Float32Array(n * 2); let k = 0;
    for (let i = 0; i < n; i++) { const p = lo + i + 0.5; let best = 1e9, hw = 6.5; for (const s of list) { const e = Math.abs(p - s.c) - s.h; if (e < best) { best = e; hw = s.h; k = p - s.c; } } a[i * 2] = best; a[i * 2 + 1] = hw; }
    const t = new THREE.DataTexture(a, n, 1, THREE.RGFormat, THREE.FloatType); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; };
  return { tx: make(xs, -2400, 2400), tz: make(zs, -5300, 800) };
}
const GROUND_VERT = COMMON + `uniform mat4 projectionMatrix, viewMatrix; in vec3 position; out vec3 vW; void main(){ vW=position; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }`;
const GROUND_FRAG = COMMON + MOON_GLSL + /* glsl */`
in vec3 vW; layout(location=0) out vec4 o; uniform sampler2D tX,tZ,tRefl,tReflB; uniform float uReflOn;
float box(float x,float a,float b){ float w=max(fwidth(x),1e-4); return clamp((min(x+.5*w,b)-max(x-.5*w,a))/w,0.,1.); }
vec2 fet(sampler2D t,float p,float lo,float n){ float q=clamp(p-lo-.5,0.,n-1.001); int i=int(q); vec2 a=texelFetch(t,ivec2(i,0),0).xy,b=texelFetch(t,ivec2(i+1,0),0).xy; return vec2(mix(a.x,b.x,fract(q)),a.y); }
void main(){
  vec2 p=vW.xz; vec3 V=uCam-vW; float D=length(V); V/=D;
  vec2 ex=fet(tX,p.x,-2400.,4800.), ez=fet(tZ,p.y,-5300.,6100.);
  bool ave=abs(p.x)<20.&&p.y>15.; if(abs(p.x)<20.5&&p.y<14.5&&p.y>-34.) ex.x=6.;
  float road=max(1.-smoothstep(-3.4,-3.0,ex.x),1.-smoothstep(-3.4,-3.0,ez.x)); float side=max(1.-smoothstep(-.2,.2,ex.x),1.-smoothstep(-.2,.2,ez.x));
  float pave=max(side,step(min(ex.x,ez.x),6.));
  float n=fbm(p*vec2(.075,.045)), n2=fbm(p*.6+9.);
  float alb=mix(.05,mix(.060,.026,road),pave)*(.70+.6*n2);
  // marquage
  if(ave&&ez.x>0.){ float m=0.; for(int i=-2;i<=2;i++){ float cx=float(i)*4.1+0.; m+=box(p.x,cx-.09,cx+.09)*box(fract(p.y/9.)*9.,0.,4.2);} m+=box(abs(p.x),13.1,13.3); alb=mix(alb,.42,sat(m)*.72); }
  if(ave&&ez.x<=0.&&ez.x>-3.6){ alb=mix(alb,.42,box(fract(p.x/1.15)*1.15,0.,.55)*.62*step(abs(p.x),13.)); }
  // éclairage public
  float live=alive(p.x,p.y); vec3 E=vec3(0.);
  if(ave){ for(int s=-1;s<=1;s+=2) for(int i=0;i<2;i++){ float lz=(floor(p.y/27.)+float(i))*27.; vec2 q=vec2(p.x-float(s)*13.6,p.y-lz); float r2=dot(q,q)+64.; float on=1.-step(waveT(0.,lz)+.10*hash(int(lz),s,3,1),uT); E+=LAMP*on*640./(r2*sqrt(r2)); } }
  else { float s=min(ex.x,ez.x); float along=ex.x<ez.x?p.y:p.x; E+=LAMP*live*(.55+.45*cos(along*2.*PI/31.))*.62*exp(-max(s,0.)*.22); }
  vec3 amb=vec3(.034,.031,.028)*uSky+vec3(.0180,.0197,.0228);
  vec3 col=alb*(E*.9+amb*.8)+redOn(vW,vec3(0.,1.,0.))*alb*1.2+MOONC*uMoon*moonSh(vW,vec3(0.,1.,0.))*MOOND.y*alb*1.25;
  // reflet : flaques nettes, asphalte brillant étiré verticalement
  float wet=smoothstep(.36,.60,n)*road; vec2 uv=gl_FragCoord.xy/uRes; vec3 rf=vec3(0.);
  if(uReflOn>.5&&D<1800.){ vec2 rip=vec2((n2-.5)*.006,(noise(p*vec2(1.7,.5))-.5)*.010)*min(1.,140./D); vec3 s0=textureLod(tRefl,uv+rip*.5,0.).rgb,s1=textureLod(tReflB,uv+rip,0.).rgb; rf=mix(s1,min(s0,vec3(5.))*.55+s1*.45,wet*.8); }
  float fr=.085+.915*pow(1.-sat(V.y),4.2); col=col*(1.-fr*.5)+min(rf,vec3(9.))*fr*mix(.55,1.45,wet)*mix(.35,1.,road)*mix(.9,4.6,uSky);
  // la fenêtre rouge se reflète dans l'asphalte : une traînée verticale douce, jamais une forme
  if(p.y>15.){ vec3 Rg=reflect(-V,vec3(0.,1.,0.)); float t=(5.5-vW.z)/min(Rg.z,-1e-3); vec3 q=vW+Rg*t; float sx=1.3+.020*t, sy=2.+.17*t; float qx=(q.x+(n2-.5)*sx*.9)/sx, qy=(q.y-96.55)/sy;
    col+=RED*uRed*.00016*(1.-uSky)*exp(-.5*(qx*qx+qy*qy))*fr*mix(.55,1.1,wet)*road*(.8+.4*n2); }
  o=vec4(haze(col,vW),0.);
}`;

/* ------------------------------------------------------------------ points lumineux : lampadaires et phares */
function sprites() {
  const P = [], r = rng(77), { xs, zs } = streets();
  for (let i = 1; i < 25; i++) for (const s of [-1, 1]) { const z = i * 27; P.push({ x: s * 13.6, y: 9.6, z, size: 0.55, I: 26, tOff: waveTime(0, z) + 0.05 * r(), kind: 0, v: 0, tp: 0.12 }); }
  for (let z = -54; z > -2600; z -= 27) for (const s of [-1, 1]) P.push({ x: s * 13.6, y: 9.6, z, size: 0.55, I: 26, tOff: waveTime(0, z) + 0.05 * r(), kind: 0, v: 0, tp: 0.12 });
  for (const a of xs) { if (Math.abs(a.c) < 1) continue; for (let z = 620; z > -2400; z -= 31) { if (Math.abs(a.c) > 60 + (640 - z) * 0.4) continue; const s = r() < 0.5 ? -1 : 1; P.push({ x: a.c + s * (a.h - 2), y: 8.5, z, size: 0.5, I: 20, tOff: waveTime(a.c, z) + 0.2 * r(), kind: 0, v: 0, tp: 0.12 + 0.2 * r() }); } }
  for (const a of zs) { if (a.c < -1700) continue; const lim = 70 + (640 - a.c) * 0.4; for (let x = -lim; x < lim; x += 31) { if (Math.abs(x) < 16 && a.c > 14) continue; P.push({ x, y: 8.5, z: a.c + (r() < 0.5 ? -1 : 1) * (a.h - 2), size: 0.5, I: 20, tOff: waveTime(x, a.c) + 0.2 * r(), kind: 0, v: 0, tp: 0.12 + 0.2 * r() }); } }
  // circulation sur l'avenue : toutes les voies viennent vers nous (phares blancs, aucun feu rouge)
  const cars = [];
  for (const lane of [-10.2, -6.1, -2.0, 2.0, 6.1, 10.2]) { let z = 30 + r() * 30; while (z < 640) { cars.push({ x: lane + (r() - .5) * .5, z, v: 8 + r() * 5, stop: r() * .35 }); z += 15 + r() * r() * 70; } }
  for (const c of cars) for (const s of [-1, 1]) P.push({ x: c.x + s * 0.72, y: 0.68, z: c.z + 2.25, size: 0.22, I: 46, tOff: waveTime(0, c.z) + 0.30 + c.stop, kind: 0, v: c.v, tp: 0.75, car: 1 });
  // rues transversales
  for (const a of zs) { if (a.c < -900) continue; const lim = 60 + (640 - a.c) * 0.4; for (let x = -lim; x < lim; x += 14 + r() * 60) { P.push({ x, y: 0.8, z: a.c + 2, size: 0.3, I: 14, tOff: waveTime(x, a.c) + 0.25 + r() * .3, kind: 0, v: 0, tp: 0.7 }); } }
  return { P, cars };
}
const SPRITE_VERT = COMMON + /* glsl */`
uniform mat4 projectionMatrix, viewMatrix; uniform float uFlip, uDrive; in vec3 position; in vec4 iP; in vec4 iQ; in vec4 iR; out vec2 vQ; out vec3 vC; 
void main(){ vec3 P=iP.xyz; P.z+=iQ.w*uDrive; float on=dying(uT-iQ.z,0); vec4 c=projectionMatrix*viewMatrix*vec4(P.x,P.y*uFlip,P.z,1.);
  float px=iP.w*projectionMatrix[1][1]*uRes.y*.5/max(c.w,.1); float s=max(px,1.15); float I=iQ.x*min(1.,(px*px)/(s*s))*on;
  float face=1.; if(iR.x>.5) face=smoothstep(0.,.9,normalize(uCam-P).z);
  vC=mix(LAMP,COOL,iQ.y)*I*face; vec3 h=haze(vec3(1.),P)-haze(vec3(0.),P); vC*=h; vQ=position.xy*2.;
  c.xy+=position.xy*2.*s*2.6/uRes*c.w; gl_Position=on<.001||c.w<.5?vec4(2.,2.,2.,1.):c; }`;
const SPRITE_FRAG = COMMON + /* glsl */`in vec2 vQ; in vec3 vC; layout(location=0) out vec4 o; void main(){ float r=length(vQ)*2.6; float a=exp(-r*r*.8); o=vec4(vC*a,0.); }`;
// Nappe de lumière des phares sur la chaussée
const POOL_VERT = COMMON + /* glsl */`
uniform mat4 projectionMatrix, viewMatrix; uniform float uDrive; in vec3 position; in vec4 iP; in vec4 iQ; out vec2 vQ; out float vI; out vec3 vW;
void main(){ vQ=position.xy*2.; vI=dying(uT-iQ.z,0); vW=vec3(iP.x+position.x*7.5,.04,iP.z+iQ.w*uDrive+10.+position.y*20.); gl_Position=projectionMatrix*viewMatrix*vec4(vW,1.); if(vI<.001) gl_Position=vec4(2.,2.,2.,1.); }`;
const POOL_FRAG = COMMON + /* glsl */`in vec2 vQ; in float vI; in vec3 vW; layout(location=0) out vec4 o; void main(){ vec2 q=vQ; q.y=q.y+.45; float a=exp(-q.x*q.x*4.5-q.y*q.y*3.2)*(1.-smoothstep(.8,1.,abs(vQ.x)))*(1.-smoothstep(.8,1.,abs(vQ.y))); vec3 h=haze(vec3(1.),vW)-haze(vec3(0.),vW); o=vec4(vec3(.80,.79,.78)*a*vI*.055*h,0.); }`;
const CAR_VERT = COMMON + /* glsl */`
uniform mat4 projectionMatrix, viewMatrix; uniform float uFlip, uDrive; in vec3 position, normal; in vec4 iP; in vec4 iQ; out vec3 vN; out vec3 vW; out float vA;
void main(){ vec3 P=position+vec3(iP.x,0.,iP.z+iQ.w*uDrive); vW=P; vN=normal; vA=iQ.y; gl_Position=projectionMatrix*viewMatrix*vec4(P.x,P.y*uFlip,P.z,1.); }`;
const CAR_FRAG = COMMON + /* glsl */`in vec3 vN; in vec3 vW; in float vA; layout(location=0) out vec4 o; void main(){ vec3 N=normalize(vN),V=normalize(uCam-vW); float fr=.05+.6*pow(1.-sat(dot(N,V)),4.); float lv=alive(vW.x,vW.z);
  vec3 c=(vec3(.05)*uSky+LAMP*lv*.16*(.3+.7*sat(N.y))+vec3(.008))*mix(.03,.45,vA)+fr*(LAMP*.10*lv+vec3(.05)*uSky+.006)+redOn(vW,N)*.15; o=vec4(haze(c,vW),0.); }`;

export function buildCityScenes(U, reflTex) {
  const data = buildCity(), main = new THREE.Scene(), mirror = new THREE.Scene();
  main.matrixWorldAutoUpdate = mirror.matrixWorldAutoUpdate = false;
  const camM = { value: new THREE.Vector3() }, one = { value: 1 }, minus = { value: -1 };
  const uMain = { ...U, uFlip: one }, uMir = { ...U, uFlip: minus, uCam: camM };
  const mat = (vs, fs, u, o = {}) => new THREE.RawShaderMaterial({ glslVersion: G3, vertexShader: vs, fragmentShader: fs, uniforms: u, ...o });
  const add = (scene, g, m, order = 0) => { const x = new THREE.Mesh(g, m); x.frustumCulled = false; x.renderOrder = order; scene.add(x); return x; };

  const cityMain = add(main, data.geometry, mat(CITY_VERT, CITY_FRAG, uMain), 1);
  add(mirror, data.geometry, mat(CITY_VERT, CITY_FRAG, uMir, { side: THREE.BackSide, defines: { MIRROR: 1 } }), 1);

  // sol
  const gt = groundMaps(data.xs, data.zs), gg = new THREE.BufferGeometry();
  gg.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-2400, 0, 800, 2400, 0, 800, 2400, 0, -5300, -2400, 0, 800, 2400, 0, -5300, -2400, 0, -5300]), 3));
  const ground = add(main, gg, mat(GROUND_VERT, GROUND_FRAG, { ...uMain, tX: { value: gt.tx }, tZ: { value: gt.tz }, tRefl: { value: reflTex[0] }, tReflB: { value: reflTex[1] }, uReflOn: U.uReflOn }), 2);

  // ciel
  const sg = new THREE.PlaneGeometry(2, 2), skyV = COMMON + `uniform mat4 uInvPV; in vec3 position; out vec3 vDir; void main(){ vec4 a=uInvPV*vec4(position.xy,1.,1.), b=uInvPV*vec4(position.xy,-1.,1.); vDir=a.xyz/a.w-b.xyz/b.w; gl_Position=vec4(position.xy,.99999,1.); }`;
  add(main, sg, mat(skyV, SKY_FRAG, { ...uMain, uInvPV: U.uInvPV }, { depthWrite: false }), 3);
  add(mirror, sg, mat(skyV.replace('vDir=a.xyz/a.w-b.xyz/b.w;', 'vDir=a.xyz/a.w-b.xyz/b.w; vDir.y=-vDir.y;'), SKY_FRAG, { ...uMir, uInvPV: U.uInvPV }, { depthWrite: false, side: THREE.DoubleSide }), 3);

  // lampadaires, phares, véhicules
  const { P, cars } = sprites(), n = P.length, a = new Float32Array(n * 4), b = new Float32Array(n * 4), c = new Float32Array(n * 4);
  P.forEach((p, i) => { a.set([p.x, p.y, p.z, p.size], i * 4); b.set([p.I, p.tp, p.tOff, p.v], i * 4); c.set([p.car || 0, 0, 0, 0], i * 4); });
  const q = new THREE.PlaneGeometry(1, 1), ig = new THREE.InstancedBufferGeometry(); ig.index = q.index; ig.setAttribute('position', q.attributes.position);
  ig.setAttribute('iP', new THREE.InstancedBufferAttribute(a, 4)); ig.setAttribute('iQ', new THREE.InstancedBufferAttribute(b, 4)); ig.setAttribute('iR', new THREE.InstancedBufferAttribute(c, 4)); ig.instanceCount = n;
  const additive = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };
  const spMain = add(main, ig, mat(SPRITE_VERT, SPRITE_FRAG, { ...uMain, uDrive: U.uDrive }, additive), 6);
  add(mirror, ig, mat(SPRITE_VERT, SPRITE_FRAG, { ...uMir, uDrive: U.uDrive }, { ...additive, side: THREE.DoubleSide }), 6);

  const nc = cars.length, ca = new Float32Array(nc * 4), cb = new Float32Array(nc * 4), cr = rng(5);
  cars.forEach((k, i) => { ca.set([k.x, 0, k.z, 0], i * 4); cb.set([0, Math.pow(cr(), 2), waveTime(0, k.z) + 0.30 + k.stop, k.v], i * 4); });
  const inst = g => { const x = new THREE.InstancedBufferGeometry(); x.index = g.index; for (const k of ['position', 'normal']) x.setAttribute(k, g.attributes[k]); x.setAttribute('iP', new THREE.InstancedBufferAttribute(ca, 4)); x.setAttribute('iQ', new THREE.InstancedBufferAttribute(cb, 4)); x.instanceCount = nc; return x; };
  // carrosserie : profil extrudé, plus crédible qu'un parallélépipède
  const s = new THREE.Shape(); [[-2.2, .32], [-2.22, .82], [-1.35, .95], [-.75, 1.42], [.75, 1.45], [1.75, .98], [2.2, .86], [2.22, .32]].forEach(([x, y], i) => i ? s.lineTo(x, y) : s.moveTo(x, y));
  const body = new THREE.ExtrudeGeometry(s, { depth: 1.72, bevelEnabled: true, bevelSize: .06, bevelThickness: .06, bevelSegments: 1 }); body.translate(0, 0, -.86); body.rotateY(Math.PI / 2);
  const flipZ = body.attributes.position; for (let i = 0; i < flipZ.count; i++) flipZ.setZ(i, -flipZ.getZ(i));
  const bn = body.attributes.normal; for (let i = 0; i < bn.count; i++) bn.setZ(i, -bn.getZ(i));
  const cg = inst({ index: null, attributes: body.attributes });
  add(main, cg, mat(CAR_VERT, CAR_FRAG, { ...uMain, uDrive: U.uDrive }, { side: THREE.DoubleSide }), 1);
  add(main, inst(q), mat(POOL_VERT, POOL_FRAG, { ...uMain, uDrive: U.uDrive }, { ...additive, side: THREE.DoubleSide }), 5);
  const moonScene = new THREE.Scene(); moonScene.matrixWorldAutoUpdate = false;
  add(moonScene, data.geometry, mat(`precision highp float; in vec3 position; in vec4 iA,iB; out float vD; void main(){ vec3 q=position*iB.xyz+iA.xyz-${V3(MOON_C)}; vD=dot(q,${V3(MOON)}); gl_Position=vec4(dot(q,${V3(MU.R)})/${f(MOON_H)},dot(q,${V3(MU.U)})/${f(MOON_H)},-vD/3000.,1.); }`, `precision highp float; in float vD; layout(location=0) out vec4 o; void main(){ o=vec4(vD); }`, {}, { side: THREE.DoubleSide }));
  return { moonScene, main, mirror, camM, count: data.count, lights: n, cars: nc, cityMain, ground, spMain };
}
