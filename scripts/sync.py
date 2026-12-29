# python3 scripts/sync.py bande-son.wav [pistes/] — attaques réellement présentes dans le fichier, comparées aux repères de l'image
import sys, wave, numpy as np
def load(p):
    w=wave.open(p); n=w.getnframes(); b=np.frombuffer(w.readframes(n),np.uint8).reshape(-1,3).astype(np.int32); x=(b[:,0]|b[:,1]<<8|b[:,2]<<16); x=np.where(x>=1<<23,x-(1<<24),x)/8388608; return x.reshape(-1,2),w.getframerate(),n
x,sr,n=load(sys.argv[1]); print(f'{sr} Hz, {n} échantillons = {n/sr:.6f} s'); tr=sys.argv[2] if len(sys.argv)>2 else None
def onset(y,t,w=.045):
    a=int((t-w)*sr); s=np.abs(np.diff(y[a:int((t+w)*sr)].mean(1))); s=np.convolve(s,np.ones(24)/24,'same'); pre=s[:int(.6*w*sr)].max()+1e-7; i=np.argmax(s>pre*1.6+2e-5); return a/sr+i/sr if (s>pre*1.6+2e-5).any() else None
c=load(tr+'/coupures.wav')[0] if tr else x; im=load(tr+'/impact.wav')[0] if tr else x; sg=load(tr+'/signature.wav')[0] if tr else x
for name,t,y in [('relais 1',3.0,c),('relais 2',3.5,c),('relais 3',3.9,c),('dernier quartier',5.70,c),('dernière lampe',6.2,c),('impact',11.0,im),('« LE MONDE S’ÉTEINT. »',12.02,sg),('« NETFLIX RESTE. »',12.72,sg)]:
    o=onset(y,t); print(f'{name:28s} image {t*30:6.1f}  prévu {t:.3f} s  mesuré '+(f'{o:.4f} s  écart {(o-t)*1000:+.1f} ms' if o else 'non détecté'))
h=load(tr+'/bourdon.wav')[0] if tr else x; r=lambda y,a,b:20*np.log10(np.sqrt((y[int(a*sr):int(b*sr)]**2).mean())+1e-9)
print('bourdonnement avant/après 6,2 s : %.0f / %.0f dBFS'%(r(h,6.1,6.19),r(h,6.23,6.4))); print('vide avant impact (10,89–10,99 s) : %.0f dBFS ; impact (11,0–11,1 s) : %.0f dBFS ; fin (14,5–15 s) : %.0f dBFS'%(r(x,10.89,10.99),r(x,11,11.1),r(x,14.5,15)))
