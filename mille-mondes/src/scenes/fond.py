"""Plan 5 : l'architecture du début, au repos, noire, éclairée seulement par ses bords. Deux images fixes (0 : rouge, 1 : blanc) modulées au compositing."""
import numpy as np, math
from . import noyau as K, architecture as A
from ..animations.outils import *
from ..components import formes as F
from ..shaders import matieres as M
DEBUT, FIN = 0, 1
def cam(f): return dict(pos=(0, -3.2, 0), vers=(0, 1, 0), champ=62., net=16., ouv=.05)
def scene(f, W, ech):
    s = K.vide(); K.reglages(W, max(ech, 48), 60.); v = M.fume('verre', (.30, .32, .34), .10); c = M.metal('cadre', (.16, .165, .175), .22); y = np.arange(9) * 4. + 5; R = np.repeat(np.eye(3)[None], 9, 0)
    K.objet(F.carreaux(A.P0, A.R0, A.W0, A.H0, .05, [v, v], .022, .1, 3)); K.objet(F.cadres(np.stack([0 * y, y, 0 * y], -1), R, A.GW, A.GH, [c, c], .13, .34, .32, 5)); K.camera(cam, f)
    if f == 0: L = [((-7.5, 3, -9), (0, 11, -3), 5, 18, 1.0, (1., .02, .03)), ((7.5, 3, 9), (0, 11, 3), 5, 18, .8, (1., .02, .03)), ((0, 58, 0), (0, 0, 0), 5.5, 8, .25, (1., .02, .03))]
    else: L = [((8.5, 4, -8), (0, 13, -3), 2, 22, 1.0, (.8, .9, 1.)), ((-8.5, 4, 8), (0, 13, 3), 2, 22, .8, (.8, .9, 1.))]
    for i, (P, v_, w, h, e, col) in enumerate(L): q = np.array(P, float); m = M.carton('c%d' % i, col, 1., 1.6, .5); m.cycles.emission_sampling = 'NONE'; K.objet(F.ecran(q, repere(np.array(v_, float) - q), w, h, m, 3.4 * e), cam=False, ombre=False)
