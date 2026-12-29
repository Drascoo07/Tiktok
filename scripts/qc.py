# python3 scripts/qc.py film.mp4 [dossier_images] — contrôle du fichier livré, après décodage
import sys, json, subprocess as sp, numpy as np
from PIL import Image
f=sys.argv[1]; src=sys.argv[2] if len(sys.argv)>2 else None; ok=True
def t(name,cond,val):
    global ok; ok&=bool(cond); print(('OK   ' if cond else 'ÉCHEC'),name,':',val)
p=json.loads(sp.run(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',f],capture_output=True,text=True).stdout)
v=[s for s in p['streams'] if s['codec_type']=='video'][0]; a=[s for s in p['streams'] if s['codec_type']=='audio']
W,H=v['width'],v['height']
t('codec vidéo',v['codec_name']=='h264',f"{v['codec_name']} {v['profile']} {v['pix_fmt']}"); t('définition',(W,H)==(1080,1920),f'{W}×{H}'); t('cadence',v['r_frame_rate']=='30/1' and v['avg_frame_rate']=='30/1',v['r_frame_rate'])
t('nombre d’images',v['nb_read_frames']=='450',v['nb_read_frames']); t('durée vidéo',abs(float(v['duration'])-15)<1e-3,v['duration']+' s'); t('couleur déclarée',v.get('color_space')=='bt709' and v.get('color_primaries')=='bt709',v.get('color_space'))
if a: t('audio',a[0]['codec_name']=='aac' and a[0]['sample_rate']=='48000' and a[0]['channels']==2,f"{a[0]['codec_name']} {a[0]['sample_rate']} Hz, {a[0]['channels']} canaux, {float(a[0]['duration']):.3f} s"); t('durée audio',abs(float(a[0]['duration'])-15)<.03,a[0]['duration'])
t('durée du fichier',abs(float(p['format']['duration'])-15)<.03,p['format']['duration']+' s, '+f"{int(p['format']['size'])/1e6:.1f} Mo, {int(p['format']['bit_rate'])/1e6:.1f} Mbit/s")
VF='scale={}:{}:in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+area,format=rgb24'
w,h=270,480; raw=sp.run(['ffmpeg','-loglevel','error','-i',f,'-vf',VF.format(w,h),'-f','rawvideo','-'],capture_output=True).stdout; X=np.frombuffer(raw,np.uint8).reshape(-1,h,w,3).astype(np.float32); L=X@np.array([.2126,.7152,.0722],np.float32); n=len(X)
d=np.abs(np.diff(L,axis=0)).mean((1,2)); dup=[i+1 for i in range(n-1) if d[i]<1e-3]; t('aucune image répétée',not dup,dup or 'aucune')
nb=np.array([np.median(d[max(0,i-4):i+5]) for i in range(n-1)]); J=[(i+1,round(float(d[i]),1),round(float(nb[i]),1)) for i in range(n-1) if d[i]>2.2*nb[i]+1.2]; t('aucune coupe ni saut',not J,J or 'aucun')
m=L.mean((1,2)); osc=[i for i in range(1,n-1) if not 88<=i<=132 and (m[i]-m[i-1])*(m[i]-m[i+1])>0 and min(abs(m[i]-m[i-1]),abs(m[i]-m[i+1]))>.6]; t('aucun clignotement global',not osc,osc or 'aucun (hors néons mourants, voulus, de 3,0 à 4,4 s)'); s=np.abs(L[398:-2]-2*L[399:-1]+L[400:]).mean(); t('plan final stable (13,3–15 s)',s<.6,f'{s:.3f} niveau sur 255')
def full(i): return np.frombuffer(sp.run(['ffmpeg','-loglevel','error','-i',f,'-vf',f'select=eq(n\\,{i}),'+VF.format(W,H),'-frames:v','1','-f','rawvideo','-'],capture_output=True).stdout,np.uint8).reshape(H,W,3)
Z=full(449).astype(int); k=(Z[...,0]>200)&(Z[...,1]<50); ys,xs=np.where(k); R=np.median(Z[k],axis=0).astype(int); t('rouge du logotype, dernière image',np.abs(R-[229,9,20]).max()<=2,f'{R.tolist()} pour [229, 9, 20]')
B=np.median(Z[400:480,300:780].reshape(-1,3),axis=0).astype(int); t('noir',np.abs(B-8).max()<=5,B.tolist())
try:
    ref=Image.open('out/ref.png').convert('RGB'); r=Image.fromarray(np.clip(np.asarray(ref)[...,0]/229*255,0,255).astype('uint8')); x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max(); c=np.clip((Z[...,0]-10.)/219,0,1)[y0-20:y1+21,x0-20:x1+21]>.5; best=0
    for ww in np.arange(x1-x0,x1-x0+5,.5):
        hh=ww*83/309; q=3090/ww
        for cx in np.arange(-1,1.1,.5):
            for cy in np.arange(-1.5,1.6,.5):
                X0=(c.shape[1]-ww)/2+cx; Y0=(c.shape[0]-hh)/2+cy; M=np.asarray(r.transform((c.shape[1],c.shape[0]),Image.AFFINE,(q,0,-X0*q,0,q,-Y0*q),Image.BILINEAR))>127; best=max(best,(M&c).sum()/(M|c).sum())
    t('logotype superposé au fichier officiel',best>.985,f'{best*100:.1f} %, {x1-x0+1} px de large, centre x {(x0+x1)/2:.1f}')
except FileNotFoundError: print('—     référence du logotype absente')
tx=(Z.min(-1)>100); ty,tX=np.where(tx); lum=lambda c:(lambda q:np.where(q<=.03928,q/12.92,((q+.055)/1.055)**2.4)@np.array([.2126,.7152,.0722]))(np.asarray(c)/255.); cr=lambda c:(lum(c)+.05)/(lum(B)+.05)
bl=Z[ty.min():ty.max()+1]; mid=(ty.min()+ty.max())//2; g1=np.percentile(Z[ty.min():mid][tx[ty.min():mid]],90,axis=0); g2=np.percentile(Z[mid:ty.max()][tx[mid:ty.max()]],90,axis=0); t('contraste du slogan',cr(g1)>4.5 and cr(g2)>7,f'ligne 1 {cr(g1):.1f}:1, ligne 2 {cr(g2):.1f}:1 ; hauteur du bloc {ty.max()-ty.min()+1} px, de x {tX.min()} à {tX.max()}')
rd=[int(((X[i][...,0]>200)&(X[i][...,1]<60)).sum()) for i in (328,329,330,331,332,334)]; print('      rouge plein, images 328 à 334 :',rd)
print('      luminosité par seconde :',' '.join(f'{m[i*30:(i+1)*30].mean():.0f}' for i in range(15)))
for q in (210,240,270): print(f'      image {q} : centiles 5/50/95 =',np.percentile(L[q],(5,50,95)).round().astype(int).tolist())
if a:
    e=sp.run(['ffmpeg','-hide_banner','-nostats','-i',f,'-map','0:a','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr[-700:]; I=float(e.split('I:')[1].split()[0]); P=float(e.split('Peak:')[1].split()[0]); t('niveau sonore',abs(I+14)<=1,f'{I} LUFS'); t('crête vraie',P<=-1,f'{P} dBTP')
print('BILAN :','tout est conforme' if ok else 'À CORRIGER')
