"""Matières Cycles. Attributs lus sur la géométrie : 'emi' (intensité lumineuse), 'coul' (couleur)."""
import bpy

class Noeuds:
    """Écriture compacte d'un graphe de matière."""
    def __init__(s, arbre): s.t = arbre; s.t.nodes.clear()
    def n(s, type_, entrees=None, **props):
        x = s.t.nodes.new('ShaderNode' + type_)
        for k, v in props.items(): setattr(x, k, v)
        for k, v in (entrees or {}).items(): s.relie(v, x.inputs[k])
        return x
    def relie(s, v, sock):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == 'RGBA': sock.default_value = (*v, 1)
        else: sock.default_value = v
    def m(s, op, a, b=0., c=0.): return s.n('Math', {0: a, 1: b, 2: c}, operation=op).outputs[0]
    def vm(s, op, a, b=(0, 0, 0)):
        x = s.n('VectorMath', {0: a, 1: b}, operation=op); return x.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH') else x.outputs[0]
    def att(s, nom): return s.n('Attribute', attribute_name=nom)
    def rampe(s, x, a, b): return s.n('MapRange', {'Value': x, 'From Min': a, 'From Max': b}, interpolation_type='SMOOTHSTEP').outputs[0]
    def mixc(s, f, a, b): 
        x = s.n('Mix', data_type='RGBA'); s.relie(f, x.inputs[0]); s.relie(a, x.inputs[6]); s.relie(b, x.inputs[7]); return x.outputs[2]
    def echelle(s, c, k):
        x = s.n('VectorMath', {0: c, 'Scale': k}, operation='SCALE'); return x.outputs[0]

BRUME = None      # fonction (Noeuds, direction) -> couleur, et densité ; réglée par chaque monde

def _fin(N, surf, disp=None):
    out = N.n('OutputMaterial')
    if BRUME:
        f, dens = BRUME; lp = N.n('LightPath'); geo = N.n('NewGeometry'); voit = N.m('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray'])
        fac = N.m('MULTIPLY', N.m('SUBTRACT', 1., N.m('EXPONENT', N.m('MULTIPLY', lp.outputs['Ray Length'], -dens))), voit)
        d = N.echelle(geo.outputs['Incoming'], -1.); em = N.n('Emission', {'Color': f(N, d), 'Strength': 1.}); surf = N.n('MixShader', {0: fac, 1: surf, 2: em})
    N.relie(surf, out.inputs['Surface'])
    if disp is not None: N.relie(disp, out.inputs['Displacement'])

def _mat(nom):
    m = bpy.data.materials.new(nom); return m, Noeuds(m.node_tree)

def _emission(N, surf, force=1., couleur=None):
    """Ajoute la lumière portée par l'attribut 'emi'."""
    e = N.n('Emission', {'Color': couleur or N.att('coul').outputs['Color'], 'Strength': N.m('MULTIPLY', N.att('emi').outputs['Fac'], force)}); return N.n('AddShader', {0: surf, 1: e})

def verre(nom='verre', teinte=(.86, .9, .93), rug=.02, ior=1.46, disp=0., emi=False, ombre=.75):
    """Verre épais ; laisse passer la lumière directe (sinon l'architecture s'éteint elle-même)."""
    m, N = _mat(nom); b = N.n('BsdfPrincipled', {'Base Color': teinte, 'Roughness': rug, 'IOR': ior, 'Transmission Weight': 1., 'Transmission Dispersion Scale': disp})
    s = _emission(N, b) if emi else b; lp = N.n('LightPath'); tr = N.n('BsdfTransparent', {0: tuple(ombre * c for c in teinte)}); _fin(N, N.n('MixShader', {0: lp.outputs['Is Shadow Ray'], 1: s, 2: tr})); return m

def metal(nom='metal', coul=(.05, .052, .06), rug=.16, aniso=0.):
    m, N = _mat(nom); _fin(N, N.n('BsdfPrincipled', {'Base Color': coul, 'Metallic': 1., 'Roughness': rug, 'Anisotropic': aniso})); return m

def laque(nom='laque', coul=(.012, .013, .02), rug=.12, emi=False, att_coul=False, coat=1.):
    m, N = _mat(nom); b = N.n('BsdfPrincipled', {'Base Color': N.att('base').outputs['Color'] if att_coul else coul, 'Roughness': rug, 'Coat Weight': coat, 'Coat Roughness': .04}); _fin(N, _emission(N, b) if emi else b); return m

def lumiere(nom='lumiere', coul=None, force=1., visible=True):
    m, N = _mat(nom); e = N.n('Emission', {'Color': coul or N.att('coul').outputs['Color'], 'Strength': N.m('MULTIPLY', N.att('emi').outputs['Fac'], force)}); s = e
    if not visible: s = N.n('MixShader', {0: N.n('LightPath').outputs['Is Camera Ray'], 1: e, 2: N.n('BsdfTransparent')})
    _fin(N, s); return m

def trou(nom='trou'):
    """Percée du portail : laisse voir l'image du monde suivant."""
    m, N = _mat(nom); N.relie(N.n('Holdout'), N.n('OutputMaterial').inputs['Surface']); return m

def fume(nom='fume', teinte=(.30, .33, .36), rug=.07, emi=False, ior=1.6, corps=(.006, .007, .009), diff=.35):
    """Verre fumé sans réfraction : reflets nets, transparence teintée. Silencieux et rapide, même à trente épaisseurs."""
    m, N = _mat(nom); fr = N.n('Fresnel', {'IOR': ior}); bs = N.n('NewGeometry').outputs['Backfacing']; fr = N.m('MAXIMUM', fr, .045); gl = N.n('BsdfAnisotropic', {'Color': (1, 1, 1), 'Roughness': rug})
    tr = N.n('MixShader', {0: diff, 1: N.n('BsdfTransparent', {0: teinte}), 2: N.n('BsdfDiffuse', {'Color': corps})}); s = N.n('MixShader', {0: fr, 1: tr, 2: gl}); s = _emission(N, s) if emi else s
    lp = N.n('LightPath'); _fin(N, N.n('MixShader', {0: lp.outputs['Is Shadow Ray'], 1: s, 2: N.n('BsdfTransparent', {0: tuple(.8 * c + .15 for c in teinte)})})); return m

def carton(nom='carton', coul=(1, 1, 1), force=1., pente=2., bord=.35):
    """Grande source en dégradé (uv dans l'attribut 'uvl'), invisible en direct : dessine de vrais reflets de studio."""
    m, N = _mat(nom); u = N.n('SeparateXYZ', {0: N.att('uvl').outputs['Vector']}); a = N.m('SUBTRACT', 1., N.m('POWER', N.m('ABSOLUTE', u.outputs[0]), pente)); b = N.m('SUBTRACT', 1., N.m('POWER', N.m('ABSOLUTE', u.outputs[1]), 1 / bord))
    e = N.n('Emission', {'Color': coul, 'Strength': N.m('MULTIPLY', N.m('MULTIPLY', N.m('MAXIMUM', a, 0.), N.m('MAXIMUM', b, 0.)), N.m('MULTIPLY', N.att('emi').outputs['Fac'], force))}); lp = N.n('LightPath'); hid = N.m('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Transmission Ray']); N.relie(N.n('MixShader', {0: hid, 1: e, 2: N.n('BsdfTransparent')}), N.n('OutputMaterial').inputs['Surface']); return m

def affiche(nom, image, force=1.):
    """Image lumineuse sous un vernis ; l'attribut 'emi' règle sa force, 'rougi' la fait virer au rouge."""
    m, N = _mat(nom); t = N.n('TexImage', {'Vector': N.att('uvi').outputs['Vector']}, extension='EXTEND', interpolation='Linear'); t.image = image; c = N.mixc(N.att('rougi').outputs['Fac'], t.outputs[0], (1.6, .008, .018)); e = N.n('Emission', {'Color': c, 'Strength': N.m('MULTIPLY', N.att('emi').outputs['Fac'], force)})
    g = N.n('BsdfAnisotropic', {'Color': (1, 1, 1), 'Roughness': .12}); fr = N.m('MULTIPLY', N.n('Fresnel', {'IOR': 1.5}), N.att('vernis').outputs['Fac']); _fin(N, N.n('MixShader', {0: fr, 1: e, 2: g})); return m

def mur(nom, k, coul=(.62, .0016, .0045)):
    """Laque rouge profonde ; k -> 1 : le rouge exact de la marque, sans ombre ni reflet."""
    m, N = _mat(nom); b = N.n('BsdfPrincipled', {'Base Color': coul, 'Roughness': .22, 'Coat Weight': 1., 'Coat Roughness': .05}); s = _emission(N, b); _fin(N, N.n('MixShader', {0: k, 1: s, 2: N.n('Emission', {'Color': (.7835, .0027, .0070), 'Strength': 1.})})); return m
