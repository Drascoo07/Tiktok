import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { COMMON } from './glsl.js';
import { SCREEN, FLOOR_Y, CEIL_Y, WINDOW_Z, GLASS_Z, WIN, rng } from './timeline.js';
const f = x => Number(x).toFixed(5);

const VERT = COMMON + `uniform mat4 projectionMatrix, viewMatrix; in vec3 position, normal; in vec2 uv; out vec3 vW, vN; out vec2 vUv; void main(){ vW=position; vN=normal; vUv=uv; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }`;

// Éclairage d'intérieur : l'écran est un rectangle lumineux, intégré analytiquement ;
// les ombres viennent d'un point tiré au sort sur l'écran à chaque sous-échantillon (pénombre réelle).
const LIGHT = COMMON + /* glsl */`
uniform vec4 uArea;        // demi-largeur, demi-hauteur, centre (surface encore lumineuse)
uniform float uLum;        // luminance de l'écran
uniform float uField;      // 1 = champ plein, 0 = logotype seul
uniform sampler2D tShadow; uniform mat4 uShadowPV; uniform vec3 uShadowPos; uniform float uIn;
float edge(vec3 a,vec3 b,vec3 n){ float c=clamp(dot(a,b),-.9999,.9999); vec3 x=cross(a,b); float l=length(x); return l<1e-6?0.:acos(c)*dot(x/l,n); }
float rectE(vec3 P,vec3 N,vec3 c,vec3 ex,vec3 ey){ vec3 a=normalize(c-ex-ey-P),b=normalize(c+ex-ey-P),d=normalize(c+ex+ey-P),e=normalize(c-ex+ey-P); return max(0.,(edge(a,b,N)+edge(b,d,N)+edge(d,e,N)+edge(e,a,N))/(2.*PI)); }
float shadow(vec3 P,vec3 N){
  vec4 q=uShadowPV*vec4(P+N*.012,1.); if(q.w<=0.) return 1.; vec3 s=q.xyz/q.w*.5+.5; if(s.x<.0||s.x>1.||s.y<0.||s.y>1.) return 1.;
  float d=length(P+N*.012-uShadowPos); float r=0.; float j=hash(int(gl_FragCoord.x),int(gl_FragCoord.y),int(uSeed),9)*6.283;
  for(int i=0;i<4;i++){ float a=j+float(i)*1.5708; r+=step(texture(tShadow,s.xy+vec2(cos(a),sin(a))*(.9+float(i)*.5)/1024.).r,1./(d-.02-.006*d)); } return r*.25; }
vec3 roomLight(vec3 P,vec3 N){
  float front=step(${f(SCREEN.z)},P.z);
  vec3 c=vec3(uArea.zw,${f(SCREEN.z)});
  float direct=rectE(P,-N,c,vec3(uArea.x,0.,0.),vec3(0.,uArea.y,0.))*front*shadow(P,N);
  // premier rebond : sol, plafond et mur du fond face à l'écran
  float b=.10*rectE(P,N,vec3(0.,${f(FLOOR_Y + 0.01)},1.7),vec3(2.2,0.,0.),vec3(0.,0.,1.5))+.085*rectE(P,-N,vec3(0.,${f(CEIL_Y - 0.01)},1.7),vec3(2.2,0.,0.),vec3(0.,0.,1.5));
  float areaK=uArea.x*uArea.y/${f(SCREEN.w * SCREEN.h / 4)};
  return RED*uLum*(direct*PI+(b+.012)*areaK*mix(.6,1.,smoothstep(.25,.9,areaK)));
}
float erfa(float x){ float s=sign(x); x=abs(x); float t=1./(1.+.47047*x); return s*(1.-(t*(.3480242+t*(-.0958798+t*.7478556)))*exp(-x*x)); }
float gbox(float x,float h,float s){ return .5*(erfa((x+h)/(s*1.414))-erfa((x-h)/(s*1.414))); }
vec3 gloss(vec3 P,vec3 N,vec3 V,vec2 rough){        // reflet de l'écran, toujours flouté : jamais de lettres au sol
  vec3 R=reflect(-V,N); if(R.z>-1e-3) return vec3(0.); float t=(${f(SCREEN.z)}-P.z)/R.z; if(t<0.) return vec3(0.); vec3 q=P+R*t;
  vec2 s=vec2(.05)+rough*t; return RED*uLum*gbox(q.x-uArea.z,uArea.x,s.x)*gbox(q.y-uArea.w,uArea.y,s.y); }
`;

const FRAG = LIGHT + /* glsl */`
in vec3 vW, vN; in vec2 vUv; layout(location=0) out vec4 o;
uniform vec3 uAlb; uniform float uType, uRough, uSpec;
void main(){
  vec3 P=vW,N=normalize(vN),V=normalize(uCam-P); if(dot(N,V)<0.) N=-N;
  vec3 alb=uAlb; float rough=uRough, spec=uSpec; vec3 Nb=N; int type=int(uType+.5);
  if(type==1){               // parquet : lames de 14 cm, huilées
    float px=P.x/.14; float id=floor(px); float zz=P.z+hash(int(id),3,1,1)*2.3; float pid=floor(zz/1.7); float h=hash(int(id),int(pid),4,4);
    float g=fbm(vec2(P.x*42.+h*30.,P.z*2.6+h*9.)); alb*=(.62+.55*h)*(.70+.6*g); float w=fwidth(px); float gap=1.-smoothstep(.012+w*.5,.03+w,min(fract(px),1.-fract(px)))*1.; float gz=1.-smoothstep(.0,.010,min(fract(zz/1.7),1.-fract(zz/1.7)));
    alb*=1.-.75*max(gap,gz); Nb=normalize(N+vec3((h-.5)*.030+(g-.5)*.020,0.,(hash(int(id),int(pid),8,1)-.5)*.026)); rough*=.8+.5*g; }
  else if(type==2){ float g=fbm(P.xy*3.+P.zz*2.1); alb*=.92+.16*g; Nb=normalize(N+.010*vec3(noise(P.yz*60.)-.5,noise(P.xz*60.)-.5,noise(P.xy*60.)-.5)); }
  else if(type==3){ vec2 u=vUv*vec2(240.,240.); float wv=.5+.5*sin(u.x*PI)*sin(u.y*PI); float fw=smoothstep(1.2,.3,fwidth(u.x)); alb*=mix(1.,.72+.56*wv,fw)*(.86+.28*fbm(P.xy*9.+P.z*7.)); }
  vec3 E=roomLight(P,Nb); vec3 col=alb*E/PI*2.4;
  if(type==4){               // voilage : une part de la lumière le traverse
    float th=.70+.30*sin(vUv.y*900.)*smoothstep(1.,.2,fwidth(vUv.y*900.)/3.); col+=alb*roomLight(P,-Nb)/PI*.95*th; }
  if(type==3){ float sh=pow(1.-sat(dot(Nb,V)),2.6); col+=roomLight(P+Nb*.03,normalize(vec3(uArea.zw,0.)-P))/PI*sh*.42; } // lisière lumineuse du tissu
  float fr=spec+(1.-spec)*pow(1.-sat(dot(Nb,V)),5.);
  if(type==1) col+=gloss(P,Nb,V,vec2(rough*.55,rough*1.25))*fr*shadow(P,N)*.80; else if(spec>0.) col+=gloss(P,Nb,V,vec2(rough))*fr;
  // nuit résiduelle venue de la baie vitrée
  float wd=max(.0,dot(Nb,normalize(vec3(0.,96.7,5.6)-P))); col+=alb*wd*(vec3(.020,.021,.023)+vec3(.05)*uSky)*exp(-(5.5-P.z)*.35)*.35;
  o=vec4(uIn>.5?col:haze(col,P),0.);
}`;

const TV_FRAG = COMMON + /* glsl */`
in vec3 vW; layout(location=0) out vec4 o; uniform sampler2D tLogo,tDist; uniform float uReveal,uLum,uBloomTV; uniform vec2 uLogoHalf;
void main(){ // alpha = part de rouge de marque exact, restitué tel quel après l'étalonnage
  vec2 q=vW.xy-vec2(${f(SCREEN.x)},${f(SCREEN.y)}); vec2 uv=q/uLogoHalf*.5+.5; float logo=all(greaterThan(uv,vec2(0.)))&&all(lessThan(uv,vec2(1.)))?texture(tLogo,uv).r:0.;
  float dst=texture(tDist,q/vec2(${f(SCREEN.w)},${f(SCREEN.h)})+.5).r;
  // le champ rouge s'éteint des bords vers les lettres ; les lettres, elles, ne bougent pas
  float k=uReveal; float field=pow(1.-k,1.9)*exp(-dst*mix(0.,15.,k*(2.-k)));
  vec2 e=vec2(${f(SCREEN.w / 2 - 0.007)},${f(SCREEN.h / 2 - 0.007)})-abs(q); field*=smoothstep(0.,.0015,min(e.x,e.y))*(1.-.16*smoothstep(.30,1.1,length(q/vec2(.83,.467))));
  float a=mix(field,max(field,1.),logo*smoothstep(0.,.16,k)); /* avant l'impact, rien ne trahit les lettres */ o=vec4(RED*a*uLum*uBloomTV+vec3(.0006),a); }`;

// Vitre après la pluie. Chaque goutte est une petite lentille : elle renvoie l'écran à l'envers.
const GLASS_FRAG = COMMON + /* glsl */`
in vec3 vW; layout(location=0) out vec4 o; uniform float uLum,uGlass,uBloomTV,uLens;
vec3 through(vec3 d){ // ce que voit la goutte dans la chambre
  float t=(${f(SCREEN.z)}-vW.z)/min(d.z,-.05); vec3 q=vW+d*t; vec2 e=abs(q.xy-vec2(${f(SCREEN.x)},${f(SCREEN.y)}))-vec2(${f(SCREEN.w / 2)},${f(SCREEN.h / 2)}); float s=1.-smoothstep(-.03,.05,max(e.x,e.y));
  float fl=smoothstep(95.9,95.0,q.y)*smoothstep(2.6,.4,abs(q.x)), ce=smoothstep(97.6,98.4,q.y); return RED*uLum*(s*uBloomTV*.62+.050*fl+.045*ce+.006); }
void main(){ vec3 I=normalize(vW-uCam); vec2 p=vW.xy; vec3 c=vec3(0.); float cov=0.;
  float z=uCam.z-vW.z, F=uCam.z-${f(SCREEN.z)}, coc=uLens*max(0.,1.-z/F); // rayon du flou de mise au point, ramené au plan de la vitre
  if(uGlass>.001) for(int k=0;k<3;k++){ float s=k==0?.024:k==1?.052:.118, pr=k==0?.20:k==1?.32:.34; vec2 g=p/s+float(k)*13.7+21.3; g.y+=.37*floor(g.x); vec2 i=floor(g); float h=hash2(i+float(k)*7.);
    if(h<pr){ float r=s*((k==0?.045:.055)+.075*pow(hash2(i+91.),1.6)), R=min(r+coc,s*.46), soft=clamp(coc/r,0.,8.); vec2 c2=mix(vec2(R/s),vec2(1.-R/s),vec2(hash2(i+31.),hash2(i+57.))); vec2 d=(fract(g)-c2)*s*vec2(1.,mix(.80+.35*h/pr,1.,sat(soft))); float l=length(d)/R; float w=max(fwidth(l),mix(.05,.16,sat(soft)));
      float m=(1.-smoothstep(1.-w,1.+w*.2,l))*uGlass; if(m>0.){ float op=min(1.,1.25*(r*r)/(coc*coc+1e-9)); vec2 n=d/r; float bk=smoothstep(.15,.75,soft); vec3 cc=vec3(0.);
        if(bk<1.){ vec3 dir=normalize(I+vec3(-n*(.55+.75*dot(n,n)),0.)); cc=through(dir)*(1.-.75*smoothstep(.72,1.,l))+MOONC*uMoon*.05*smoothstep(.30,.0,length(n-vec2(-.42,.46))); }
        vec3 mean=RED*uLum*uBloomTV*(.085+.05*h/pr)*(.80+.35*smoothstep(.55,.95,l)); cc=mix(cc,mean,bk); m*=mix(1.,op,bk); c=c*(1.-m)+cc*m; cov=1.-(1.-cov)*(1.-m); } } }
  float fr=.04+.9*pow(1.-abs(I.z),5.); float sm=fbm(p*vec2(1.2,.35)+3.); vec3 rf=(vec3(.012,.0125,.0135)*(1.+uMoon)+vec3(.07)*uSky)*fr*(1.+sm);
  o=vec4(c+rf*(1.-cov),cov); }`;

export function buildRoom(U) {
  const group = new THREE.Scene(), solid = new THREE.Scene(), glass = new THREE.Scene();
  for (const s of [group, solid, glass]) s.matrixWorldAutoUpdate = false;
  const mat = (fs, u = {}, o = {}) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: fs, uniforms: { ...U, ...u }, side: THREE.DoubleSide, ...o });
  const M = (hex, type = 0, rough = .5, spec = 0) => mat(FRAG, { uAlb: { value: new THREE.Color(hex) }, uType: { value: type }, uRough: { value: rough }, uSpec: { value: spec } });
  const depth = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: { uShadowPos: U.uShadowPos }, vertexShader: `precision highp float; uniform mat4 projectionMatrix, viewMatrix; in vec3 position; out vec3 vW; void main(){ vW=position; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }`, fragmentShader: `precision highp float; in vec3 vW; uniform vec3 uShadowPos; layout(location=0) out vec4 o; void main(){ o=vec4(1./max(length(vW-uShadowPos),.02)); }` });
  const add = (g, m, cast = true) => { if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2)); const x = new THREE.Mesh(g, m); x.frustumCulled = false; group.add(x); if (cast) { const s = new THREE.Mesh(g, depth); s.frustumCulled = false; solid.add(s); } return x; };
  const box = (w, h, d, x, y, z) => { const g = new THREE.BoxGeometry(w, h, d); g.translate(x, y, z); return g; };
  const rbox = (w, h, d, r = .04, s = 4) => new RoundedBoxGeometry(w, h, d, s, r);
  const Y = FLOOR_Y, X = 2.75, ZW = WINDOW_Z - 0.28;

  // coque
  const plaster = M('#8d8984', 2, .6, 0), wallTV = M('#6f6c68', 2, .5, 0), ceil = M('#9a9692', 2, .6, 0);
  const plane = (w, h, rx, ry, x, y, z) => { const g = new THREE.PlaneGeometry(w, h); g.rotateX(rx); g.rotateY(ry); g.translate(x, y, z); return g; };
  add(plane(X * 2, CEIL_Y - Y, 0, 0, 0, (Y + CEIL_Y) / 2, 0), wallTV, false);
  add(plane(ZW, CEIL_Y - Y, 0, Math.PI / 2, -X, (Y + CEIL_Y) / 2, ZW / 2), plaster, false);
  add(plane(ZW, CEIL_Y - Y, 0, -Math.PI / 2, X, (Y + CEIL_Y) / 2, ZW / 2), plaster, false);
  add(plane(X * 2, ZW, Math.PI / 2, 0, 0, CEIL_Y, ZW / 2), ceil, false);
  add(plane(X * 2, ZW, -Math.PI / 2, 0, 0, Y, ZW / 2), M('#4a3322', 1, .16, .045), false);
  add(mergeGeometries([box(X * 2, .09, .014, 0, Y + .045, .007), box(.014, .09, ZW, -X + .007, Y + .045, ZW / 2), box(.014, .09, ZW, X - .007, Y + .045, ZW / 2)]), M('#7d7a76', 0, .4, .03), false);
  // mur de façade percé de la baie, tableaux et menuiserie
  const wz = (ZW + WINDOW_Z) / 2, wt = WINDOW_Z - ZW;
  add(mergeGeometries([box(X + WIN.x0, 2.9, wt - .02, (-X + WIN.x0) / 2, Y + 1.4, wz - .01), box(X - WIN.x1, 2.9, wt - .02, (X + WIN.x1) / 2, Y + 1.4, wz - .01), box(3.2, .22, wt - .02, 0, WIN.y1 + .11, wz - .01), box(3.2, .16, wt - .02, 0, WIN.y0 - .08, wz - .01)]), plaster);
  const fr = .055, fz = WINDOW_Z - .13;
  add(mergeGeometries([box(fr, 2.45, .07, WIN.x0 + fr / 2, 96.575, fz), box(fr, 2.45, .07, WIN.x1 - fr / 2, 96.575, fz), box(3.2, fr, .07, 0, WIN.y0 + fr / 2, fz), box(3.2, fr, .07, 0, WIN.y1 - fr / 2, fz)]), M('#292929', 0, .22, .05));
  add(box(3.36, .05, .20, 0, WIN.y0 - .03, WINDOW_Z + .06), M('#6b6965', 2, .35, .04), false); // appui extérieur

  // téléviseur
  const { x: sx, y: sy, w: sw, h: sh } = SCREEN;
  add(box(sw + .012, sh + .012, .034, sx, sy, .024), M('#080808', 0, .12, .03), false);
  const tvm = mat(TV_FRAG, { tLogo: U.tLogo, tDist: U.tDist, uReveal: U.uReveal, uBloomTV: U.uBloomTV, uLogoHalf: U.uLogoHalf });
  const tv = new THREE.PlaneGeometry(sw, sh); tv.translate(sx, sy, SCREEN.z); add(tv, tvm, false);

  // fauteuil, vu de trois quarts dos
  const chair = []; const put = (g, x, y, z, rx = 0, rz = 0) => { g.rotateX(rx); g.rotateZ(rz); g.translate(x, y, z); chair.push(g); };
  put(rbox(.66, .17, .66, .06), 0, .36, 0, .05); put(rbox(.62, .13, .60, .055), 0, .485, -.02, .05);
  put(rbox(.72, .66, .17, .075, 6), 0, .70, .37, .20); put(rbox(.50, .34, .14, .065, 6), .02, .70, .25, .24);
  put(rbox(.13, .40, .74, .06, 6), -.385, .44, .03); put(rbox(.13, .40, .74, .06, 6), .385, .44, .03);
  const chairG = mergeGeometries(chair); chairG.rotateY(.30); chairG.translate(.86, Y, 2.62); add(chairG, M('#5a5652', 3, .6, 0));
  const legs = mergeGeometries([[-.3, -.28], [.3, -.28], [-.3, .34], [.3, .34]].map(([a, b]) => { const g = new THREE.CylinderGeometry(.014, .010, .26, 10); g.translate(a, .13, b); return g; })); legs.rotateY(.30); legs.translate(.86, Y, 2.62); add(legs, M('#2a211b', 0, .3, .04));
  // plaid jeté sur le dossier : une vie s'est arrêtée là, un instant plus tôt
  { const nu = 40, nv = 60, pos = [], uv = [], idx = [], r = rng(8), ph = [r() * 6, r() * 6, r() * 6];
    const path = v => { const L = v * 1.12; if (L < .46) return [.30 + .20 * (.46 - L) * -.35, .56 + L - .0]; if (L < .62) { const a = (L - .46) / .16 * Math.PI; return [.405 - Math.cos(a) * .105, 1.02 + Math.sin(a) * .035]; } return [.51 + (L - .62) * -.17, 1.02 - (L - .62)]; };
    for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = i / nu, v = j / nv, [z, y] = path(v); const drop = Math.max(0, v - .55) * 2; const w = .34 + .03 * Math.sin(v * 5 + ph[0]); const fold = (Math.sin(u * 15 + ph[1] + v * 1.7) * .5 + Math.sin(u * 27 + ph[2] - v * 2.2) * .25) * (.006 + .022 * drop); pos.push(-.10 + (u - .5) * w + .02 * Math.sin(v * 7), y + .004 * Math.sin(u * 9), z + fold + .012); uv.push(u * .9, v * 2.2); }
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + 1, c = a + nu + 1, d = c + 1; idx.push(a, c, b, b, c, d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); g.rotateY(.30); g.translate(.86, Y, 2.62); add(g, M('#b5aca0', 3, .8, 0)); }

  // table basse, tasse, livre
  const lathe = (pts, s = 48) => new THREE.LatheGeometry(pts.map(([a, b]) => new THREE.Vector2(a, b)), s);
  const table = mergeGeometries([lathe([[0, .372], [.35, .372], [.362, .380], [.362, .392], [.35, .40], [0, .40]]), ...[0, 2.09, 4.19].map(a => { const g = new THREE.CylinderGeometry(.013, .010, .38, 10); g.translate(Math.cos(a) * .25, .19, Math.sin(a) * .25); return g.toNonIndexed ? g : g; })].map(g => g.toNonIndexed()));
  table.translate(-.80, Y, 1.95); add(table, M('#3a2a20', 0, .14, .05));
  const cup = lathe([[0, .404], [.030, .404], [.036, .41], [.039, .485], [.036, .487], [.033, .415], [0, .412]]); const h = new THREE.TorusGeometry(.022, .005, 10, 24); h.translate(.056, .447, 0); const cupG = mergeGeometries([cup.toNonIndexed(), h.toNonIndexed()]); cupG.rotateY(-.6); cupG.translate(-.62, Y, 1.98); add(cupG, M('#d8d4cd', 0, .18, .05));
  const book = mergeGeometries([box(.20, .022, .27, 0, .411, 0), box(.18, .018, .25, .01, .431, .005)]); book.rotateY(.35); book.translate(-.93, Y, 1.90); add(book, M('#77726b', 0, .4, .02));

  // lampadaire éteint et plante
  const lamp = mergeGeometries([lathe([[0, 0], [.14, 0], [.14, .018], [.012, .03], [.010, 1.42], [0, 1.42]]).toNonIndexed(), lathe([[.13, 1.34], [.19, 1.34], [.145, 1.64], [.10, 1.64]]).toNonIndexed()]); lamp.translate(1.95, Y, .62); add(lamp, M('#8a857e', 0, .4, .03));
  { const parts = [lathe([[0, 0], [.13, 0], [.17, .30], [.155, .30], [.14, .27], [0, .27]]).toNonIndexed()], r = rng(31);
    for (let k = 0; k < 26; k++) { const a = r() * 6.283, len = .55 + r() * .75, lean = .15 + r() * .75, wd = .018 + r() * .022, pos = [], idx = [], S = 14; for (let i = 0; i <= S; i++) { const t = i / S, x = lean * t * t * .8, y = .27 + len * (t - .32 * lean * t * t * t), ww = wd * Math.sin(Math.PI * Math.min(1, t * .92 + .08)) + .001; pos.push(x * Math.cos(a) - ww * Math.sin(a), y, x * Math.sin(a) + ww * Math.cos(a), x * Math.cos(a) + ww * Math.sin(a), y, x * Math.sin(a) - ww * Math.cos(a)); if (i < S) { const b = i * 2; idx.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); } }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(pos.length / 3 * 2), 2)); parts.push(g.toNonIndexed()); }
    const g = mergeGeometries(parts); g.translate(-1.95, Y, .75); add(g, M('#5f6a55', 0, .35, .03)); }

  // voilages de lin
  for (const s of [-1, 1]) { const nu = 90, nv = 24, pos = [], uv = [], idx = [], r = rng(s + 5), p1 = r() * 6, p2 = r() * 6; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = i / nu, v = j / nv, g = 1 - .16 * Math.sin(v * Math.PI * .9); const x = s * (1.92 - u * .72 * g), fold = Math.sin(u * 44 + p1 + Math.sin(v * 2) * .3) * (.030 + .012 * v) + Math.sin(u * 17 + p2) * .018; pos.push(x, 97.86 - v * 2.63, 5.02 + fold); uv.push(u, v); } for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + 1, c = a + nu + 1; idx.push(a, c, b, b, c, c + 1); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); add(g, M('#cfc8bd', 4, .8, 0)); }

  // cadre au mur
  add(mergeGeometries([box(.03, .78, .58, -X + .016, 96.62, 2.5)]), M('#26231f', 0, .2, .04), false); add(box(.034, .68, .48, -X + .016, 96.62, 2.5), M('#a8a297', 2, .3, .03), false);

  // vitre
  const gp = new THREE.PlaneGeometry(3.1, 2.36); gp.translate(0, 96.575, GLASS_Z);
  const gm = new THREE.Mesh(gp, mat(GLASS_FRAG, { uGlass: U.uGlass, uBloomTV: U.uBloomTV, uLens: U.uLens }, { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor })); gm.frustumCulled = false; glass.add(gm);
  return { group, solid, glass };
}
