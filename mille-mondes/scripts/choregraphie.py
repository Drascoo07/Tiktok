"""Exporte caméra, comète et temps de chaque monde, au quart d'image, pour le compositing. Une seule source : les scènes."""
import sys, os, json, importlib, math; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
import numpy as np
from src.scenes import noyau as K
BR = dict(architecture=60, nuit_d_eau=160, ville_machine=90, instant=40, reve_liquide=60, convergence=60, fond=60); T = json.load(open(f'{R}/src/timeline.json')); O = {}
for m, a, b in T['mondes']:
    M = importlib.import_module('src.scenes.' + m); a0, b0 = (a, b) if m != 'fond' else (0, 0); d = 24 if m != 'architecture' else 0; t = np.arange((b0 - a0 + d + 1) * 4 + 1) / 4 + a0 - d; L = []
    for f in t:
        c = M.cam(max(f, a0 - .5)); B = K.base_camera(c); q = M.comete(f) if hasattr(M, 'comete') else (0, 0, 0); L.append([round(float(x), 5) for x in (*c['pos'], *B.T.ravel(), c['champ'], c.get('net', 10), c.get('ouv', 0), *q, M.temps(f) if m == 'instant' else 0)])
    O[m] = dict(debut=a0 - d, pas=.25, brume=BR[m], donnees=L)
from src.scenes import architecture as A, convergence as V
y = np.array([[f, A.cam(f)['pos'][1]] for f in np.arange(0, 152, .05)]); so = dict(portails=[round(float(np.interp(p, y[:, 1], y[:, 0])), 2) for p in A.YG if p < A.YP], verrous=sorted(round(float(t), 2) for t in 104 + 13 * np.arange(A.NR) / A.NR + 24), naissances=sorted(round(float(t), 2) for t in A.t_nait), fissures=sorted(round(float(t), 2) for t in V.t_arr), murs=sorted(round(float(t), 2) for t in V.t_pose)); json.dump(so, open(f'{R}/src/audio/reperes.json', 'w')); print({k: (len(v), v[0], v[-1]) for k, v in so.items()})
json.dump(O, open(f'{R}/src/camera/choregraphie.json', 'w'), separators=(',', ':')); print({k: len(v['donnees']) for k, v in O.items()}, os.path.getsize(f'{R}/src/camera/choregraphie.json') // 1024, 'Ko')
