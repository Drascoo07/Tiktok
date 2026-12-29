"""Pont vers Blender : maillages, caméra, lumières, rendu. Aucune animation Blender : tout est recalculé pour chaque image."""
import bpy, math, os, time, numpy as np, OpenEXR, zstandard
from ..animations.outils import unit, repere, quat
IPS, OBT = 30, .5                                     # images par seconde, obturateur 180°

def vide(brume=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.render.fps = IPS; s.unit_settings.system = 'NONE'
    from ..shaders import matieres; matieres.BRUME = brume; return s

def objet(lot, vit=None, cam=True, ombre=True, reflet=True):
    m = bpy.data.meshes.new(lot.nom); V = lot.V.astype(np.float32); m.vertices.add(len(V)); m.vertices.foreach_set('co', V.ravel()); m.loops.add(len(lot.loops)); m.loops.foreach_set('vertex_index', lot.loops.astype(np.int32))
    m.polygons.add(len(lot.starts)); m.polygons.foreach_set('loop_start', lot.starts.astype(np.int32)); mats = lot.matiere if isinstance(lot.matiere, (list, tuple)) else [lot.matiere]
    for x in mats: m.materials.append(x)
    if len(mats) > 1: m.polygons.foreach_set('material_index', np.broadcast_to(lot.mat, (len(lot.starts),)).astype(np.int32))
    m.polygons.foreach_set('use_smooth', np.full(len(lot.starts), lot.lisse)); m.update(calc_edges=True)
    for k, v in lot.att.items():
        v = np.asarray(v, np.float32)
        if v.ndim == 1: m.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', v)
        elif v.shape[1] == 2: m.attributes.new(k, 'FLOAT2', 'POINT').data.foreach_set('vector', v.ravel())
        else: m.attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([v[:, :3], np.ones((len(v), 1), np.float32)], 1).ravel())
    if vit is not None: m.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.nan_to_num(vit).astype(np.float32).ravel())
    o = bpy.data.objects.new(lot.nom, m); bpy.context.scene.collection.objects.link(o); o.visible_camera, o.visible_shadow, o.visible_glossy = cam, ombre, reflet; return o

def aire(P, vers, w, h, W, coul=(1, 1, 1), cam=False, reflet=True, haut=(0, 0, 1)):
    l = bpy.data.lights.new('aire', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = w, h, W, coul; o = bpy.data.objects.new('aire', l); bpy.context.scene.collection.objects.link(o); o.location = P
    R = repere(np.asarray(vers, float) - np.asarray(P, float), haut); M = np.stack([R[:, 0], R[:, 2], -R[:, 1]], 1); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = quat(M[None])[0]; o.visible_camera = cam; o.visible_glossy = reflet; return o

def point(P, r, W, coul, cam=False, reflet=True):
    l = bpy.data.lights.new('point', 'POINT'); l.shadow_soft_size, l.energy, l.color = r, W, coul; o = bpy.data.objects.new('point', l); bpy.context.scene.collection.objects.link(o); o.location = P; o.visible_camera = cam; o.visible_glossy = reflet; return o

def base_camera(c):
    """Repère caméra 3x3 (droite, haut, arrière) à partir de la visée et du roulis (radians)."""
    R = repere(c['vers'], c.get('haut', (0, 0, 1))); x, y, z = R[:, 0], R[:, 2], -R[:, 1]; a = c.get('roulis', 0.); return np.stack([math.cos(a) * x + math.sin(a) * y, -math.sin(a) * x + math.cos(a) * y, z], 1)

def camera(cam, f):
    d = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', d); s = bpy.context.scene; s.collection.objects.link(o); s.camera = o; d.sensor_fit = 'VERTICAL'; d.sensor_height = 24; o.rotation_mode = 'QUATERNION'; d.clip_start, d.clip_end = .01, 5000; q0 = None
    for k, g in ((0, f - .5), (1, f), (2, f + .5)):   # clés à ±1/2 image : flou de mouvement exact de la caméra
        c = cam(g); q = quat(base_camera(c)[None])[0]
        if q0 is not None and np.dot(q, q0) < 0: q = -q
        q0 = q; o.location = c['pos']; o.rotation_quaternion = q; d.lens = 12 / math.tan(math.radians(c['champ']) / 2); t = 1 + (k - 1) * .5
        d.dof.use_dof = c.get('ouv', 0) > 0; d.dof.focus_distance = c.get('net', 10); d.dof.aperture_fstop = d.lens * 1e-3 / max(2 * c.get('ouv', 0), 1e-9) if c.get('ouv', 0) > 0 else 100
        for a in ('location', 'rotation_quaternion'): o.keyframe_insert(a, frame=t)
        for a in ('lens', 'dof.focus_distance', 'dof.aperture_fstop'): d.keyframe_insert(a, frame=t)
    for i in (o, d):
        for l in i.animation_data.action.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    s.frame_set(1); return o

def lots(construit, f, **kw):
    """Construit la géométrie et calcule la vitesse exacte de chaque sommet (unités par seconde)."""
    A, B, C = construit(f), construit(f - OBT / 2), construit(f + OBT / 2)
    def range_(L):      # appariement par nom et rang : un objet qui apparaît ne décale pas les autres
        d, n = {}, {}
        for x in L: n[x.nom] = n.get(x.nom, -1) + 1; d[x.nom, n[x.nom]] = x
        return d
    B, C = range_(B), range_(C)
    for cle, a in range_(A).items():
        b, c = B.get(cle), C.get(cle); v = (c.V - b.V) / OBT * IPS if b is not None and c is not None and b.V.shape == c.V.shape == a.V.shape else None; objet(a, v, **getattr(a, 'vis', {}))

def reglages(W, ech, brume_max=100., noir=True):
    s = bpy.context.scene; r, c = s.render, s.cycles; r.resolution_x, r.resolution_y, r.resolution_percentage = W, W * 16 // 9, 100; c.device = 'CPU'; c.samples = ech; c.use_adaptive_sampling = False; c.use_light_tree = True; c.sampling_pattern = 'BLUE_NOISE'
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.denoising_quality = 'BALANCED'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 6, 1, 3, 4, 8; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.blur_glossy = .3
    r.use_motion_blur = True; r.motion_blur_shutter = OBT; r.film_transparent = False; c.film_exposure = 1.; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.4
    s.world = s.world or bpy.data.worlds.new('monde')
    if noir: s.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    s.world.mist_settings.start, s.world.mist_settings.depth, s.world.mist_settings.falloff = 0, brume_max, 'LINEAR'; s.view_layers[0].use_pass_mist = True; r.use_persistent_data = False

def calcule(sortie, graine=0):
    """Rend et enregistre RVBA + distance moyenne (demi-flottants compressés)."""
    s = bpy.context.scene; s.cycles.seed = graine; i = s.render.image_settings; i.media_type = 'MULTI_LAYER_IMAGE'; i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '16'; i.exr_codec = 'ZIP'; tmp = sortie + '.exr'; s.render.filepath = tmp; t = time.time()
    fd = os.dup(1); nul = os.open(os.devnull, os.O_WRONLY); os.dup2(nul, 1)
    try: bpy.ops.render.render(write_still=True)
    finally: os.dup2(fd, 1); os.close(fd); os.close(nul)
    with OpenEXR.File(tmp, separate_channels=True) as e:
        ch = {k: v.pixels for p in e.parts for k, v in p.channels.items()}; g = lambda n: next(v for k, v in ch.items() if n in k); im = np.stack([g('Combined.' + x) for x in 'RGBA'], -1); mi = g('Mist')
    os.remove(tmp); buf = np.nan_to_num(np.clip(im, 0, 6e4)).astype(np.float16).tobytes() + np.asarray(mi, np.float16).tobytes()
    with open(sortie + '.tmp', 'wb') as h: h.write(zstandard.ZstdCompressor(level=3).compress(buf))
    os.replace(sortie + '.tmp', sortie); return time.time() - t
