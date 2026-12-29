import { CUES, WAVE_REF_Z, WIN, SCREEN, WINDOW_Z, MOON } from './timeline.js';
const f = x => Number(x).toFixed(5);

// Bibliothèque GLSL commune à tous les matériaux.
export const COMMON = /* glsl */`
precision highp float; precision highp int; precision highp sampler2D;
uniform float uT;          // temps du sous-échantillon (s)
uniform vec3  uCam;        // caméra (ou caméra miroir)
uniform float uSky;        // lueur du ciel 0..1
uniform float uRed;        // puissance de la fenêtre rouge
uniform float uMoon;       // clair de lune 0..1
uniform float uSeed;       // indice du sous-échantillon
uniform vec2  uRes;
const float PI = 3.14159265;
const vec3 WARM = vec3(.900,.640,.385);
const vec3 COOL = vec3(.690,.776,.880);
const vec3 LAMP = vec3(.940,.755,.545);
const vec3 MOONC = vec3(.905,.950,1.);
const vec3 MOOND = vec3(${MOON.map(f).join(',')});
const vec3 RED  = vec3(.7835,.00273,.00700);

uint pcg(uint v){ uint s=v*747796405u+2891336453u; uint w=((s>>((s>>28u)+4u))^s)*277803737u; return (w>>22u)^w; }
float hash(int a,int b,int c,int d){ return float(pcg(uint(a)+pcg(uint(b)+pcg(uint(c)+pcg(uint(d))))))/4294967295.; }
float hash2(vec2 p){ return hash(int(floor(p.x)),int(floor(p.y)),7,3); }
float noise(vec2 p){ vec2 i=floor(p),u=fract(p); u=u*u*(3.-2.*u);
  return mix(mix(hash2(i),hash2(i+vec2(1,0)),u.x),mix(hash2(i+vec2(0,1)),hash2(i+vec2(1,1)),u.x),u.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*noise(p); p=p*2.03+17.1; a*=.5; } return s; }
float sat(float x){ return clamp(x,0.,1.); }

float waveT(float x,float z){
  float D=max(60.,length(vec2(x,${f(WAVE_REF_Z)}-z)));
  return mix(${f(CUES.waveEnd)},${f(CUES.waveStart)},min(1.,log(D/60.)/${f(Math.log(5000 / 60))}));
}
float alive(float x,float z){ return 1.-smoothstep(-.10,.42,uT-waveT(x,z)); }

// Façon de mourir d'une source : 0 LED, 1 incandescence, 2 néon.
float dying(float dt,int kind){
  if(dt<0.) return 1.;
  if(kind==0) return 1.-smoothstep(0.,.035,dt);
  if(kind==1) return exp(-dt/.075)*(1.-smoothstep(.25,.45,dt));
  if(dt<.05) return .15; if(dt<.12) return .95; if(dt<.17) return .08; if(dt<.24) return .6; return 0.;
}

// Brume basse : elle ne brille que là où la ville est encore allumée.
vec3 hazeColor(vec3 P){
  float lit=.6*alive(P.x,P.z)+.4*alive(P.x*.4,mix(uCam.z,P.z,.4));
  return vec3(.0074,.0082,.0096)*(1.-.35*uMoon)+vec3(.0040,.0045,.0052)*uMoon+lit*vec3(.108,.100,.094);
}
vec3 haze(vec3 c,vec3 P){
  vec3 r=P-uCam; float D=length(r);
  float cy=abs(uCam.y); float py=abs(P.y);
  const float H=75.; float dy=py-cy;
  float k=abs(dy)<.5?exp(-cy/H)*D:D*H*(exp(-min(cy,py)/H)-exp(-max(cy,py)/H))/abs(dy);
  float od=k/1500.+D/5200.;
  float T=exp(-od);
  return c*T+hazeColor(P)*(1.-T);
}

// Lumière portée par la fenêtre rouge sur la ville.
vec3 redOn(vec3 P,vec3 N){
  vec3 L=vec3(0.,96.5,${f(WINDOW_Z + 0.05)})-P; float d2=dot(L,L); vec3 l=L/sqrt(d2);
  return RED*uRed*max(dot(N,l),0.)*max(-l.z,0.)/(d2+3.);
}
// Reflet de la fenêtre dans un plan : boîte adoucie.
float sbox(float x,float h,float s){ return smoothstep(-h-s,-h+s,x)-smoothstep(h-s,h+s,x); }
float redMirror(vec3 P,vec3 R,float rough){
  if(R.z>-1e-3) return 0.;
  float t=(${f(WINDOW_Z)}-P.z)/R.z; if(t<0.) return 0.;
  vec3 q=P+R*t; float s=.12+rough*t; float sx=max(s,.12);
  float n=(1.6/max(1.6,sx))*(1.2/max(1.2,sx));
  return sbox(q.x,max(1.6,sx),sx)*sbox(q.y-96.55,max(1.2,sx),sx)*n;
}
`;

export const SKY_FRAG = COMMON + /* glsl */`
in vec3 vDir; layout(location=0) out vec4 o;
void main(){
  vec3 d=normalize(vDir); float y=d.y;
  vec3 far=uCam+vec3(d.x,0.,d.z)/max(length(d.xz),1e-3)*5000.;
  vec3 hz=hazeColor(vec3(far.x,0.,far.z));
  vec3 night=mix(vec3(.0098,.0108,.0126),vec3(.0036,.0039,.0045),smoothstep(0.,.42,y));
  float g=exp(-max(y,0.)*7.5);
  vec3 c=night+vec3(.070,.067,.065)*uSky*g*.85;
  // plafond nuageux éclairé par la ville
  vec2 uv=d.xz/(max(y,0.)+.10)*1.15; float n=fbm(uv+vec2(3.1,uT*.012)); float n2=fbm(uv*2.7-1.3);
  float cl=smoothstep(.36,.78,n*.72+n2*.28);
  c+=cl*mix(vec3(.0030,.0033,.0039),vec3(.046,.044,.043),uSky)*exp(-max(y,0.)*2.6)*smoothstep(-.01,.10,y);
  c+=MOONC*uMoon*(.0020+.020*cl*cl+.003*cl)*exp(-max(y,0.)*1.5)*smoothstep(-.01,.12,y);
  c=mix(hz,c,smoothstep(-.012,.055,y));
  o=vec4(c,0.);
}`;
