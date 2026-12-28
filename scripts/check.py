"""Contrôle d'une séquence d'images : complétude, luminosité, mouvement, scintillement. Usage : check.py dossier"""
import sys, os
import numpy as np
from PIL import Image
d = sys.argv[1]; fs = sorted(f for f in os.listdir(d) if f.endswith('.png'))
miss = sorted(set(range(450)) - {int(f[:4]) for f in fs}); print('images', len(fs), 'manquantes', miss[:10])
A = np.stack([np.asarray(Image.open(os.path.join(d, f)).convert('RGB').resize((90, 160), Image.BOX), np.float32) for f in fs])
Y = A @ np.array([.2126, .7152, .0722], np.float32); m = Y.mean((1, 2)); dif = np.abs(np.diff(Y, axis=0)).mean((1, 2))
red = ((A[..., 0] > 60) & (A[..., 0] > 2.2 * A[..., 1])).mean((1, 2))
print('  s   luminosité  mouvement(max)  % rouge')
for s in range(0, 450, 15): print(f'{s/30:5.1f}  {m[s]:7.2f}  {dif[s:s+15].max() if s < 449 else 0:9.2f}  {100*red[s]:8.2f}')
med = np.array([np.median(dif[max(0, i-6):i+7]) for i in range(len(dif))]); j = np.where((dif > 3 * med + .35))[0]
print('sauts suspects (image, écart, voisinage):', [(int(i) + 1, round(float(dif[i]), 2), round(float(med[i]), 2)) for i in j])
fl = np.abs(Y[2:] - 2 * Y[1:-1] + Y[:-2]).mean((1, 2)); print('scintillement (dérivée seconde) max', round(float(fl.max()), 2), 'image', int(fl.argmax()) + 1, '| plan fixe 13,3–15 s :', round(float(fl[400:].max()), 3))
