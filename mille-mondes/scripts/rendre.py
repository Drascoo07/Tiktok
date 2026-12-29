"""Rendu Cycles. Exemples :
  rendre.py architecture 0-150 --largeur 270 --ech 16      une séquence
  rendre.py instant 232 --largeur 540 --png                une image, avec aperçu PNG
  rendre.py tout --largeur 1080 --ech 20                   le film (reprend là où il s'est arrêté)
"""
import sys, os, argparse, importlib, json, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
import numpy as np
MONDES = ['architecture', 'nuit_d_eau', 'ville_machine', 'instant', 'reve_liquide', 'convergence', 'fond']
def liste(t):
    o = []
    for x in t.split(','): a, *b = x.split('-'); o += range(int(a), int(b[0].split(':')[0]) + 1, int((b[0].split(':') + ['1'])[1])) if b else [int(a)]
    return o
p = argparse.ArgumentParser(); p.add_argument('monde'); p.add_argument('images', nargs='?'); p.add_argument('--largeur', type=int, default=270); p.add_argument('--ech', type=int, default=16); p.add_argument('--png', action='store_true'); p.add_argument('--dossier'); p.add_argument('--part', default='0/1'); p.add_argument('--refaire', action='store_true')
a = p.parse_args(); D = a.dossier or f'{R}/renders/{a.largeur}'; k, n = map(int, a.part.split('/'))
from src.scenes import noyau
for m in (MONDES if a.monde == 'tout' else a.monde.split(',')):
    M = importlib.import_module('src.scenes.' + m); im = liste(a.images) if a.images else list(range(M.DEBUT, M.FIN + 1, getattr(M, 'PAS', 1))); os.makedirs(f'{D}/{m}', exist_ok=True)
    for f in [x for i, x in enumerate(im) if i % n == k]:
        s = f'{D}/{m}/{f:04d}.z'
        if os.path.exists(s) and not (a.refaire or a.png): continue
        t = time.time(); M.scene(f, a.largeur, a.ech); d = noyau.calcule(s, f); print(m, f, f'{time.time()-t:.1f} s (rendu {d:.1f})', flush=True)
        if a.png:
            import zstandard; from PIL import Image; W, H = a.largeur, a.largeur * 16 // 9; b = np.frombuffer(zstandard.ZstdDecompressor().decompress(open(s, 'rb').read()), np.float16)[:W * H * 4].reshape(H, W, 4).astype(float)
            c = b[..., :3]; x = c.max(-1, keepdims=True); c = c * (1 - np.exp(-x * 1.4)) / np.maximum(x, 1e-6); Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(s[:-2] + '.png')
