"""Contact sheets from the exported GLBs with the texture contract applied.
bl -b -P bld_preview.py -- out.png WxH yaw pitch rowwidth group/name ...     (sheet)
bl -b -P bld_preview.py -- out.png WxH cam=x,y,z at=x,y,z lens=24 [sun=0.3] [lights=60] group/name   (scene shot)"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bld_lib import *
a = sys.argv[sys.argv.index('--') + 1:]; out, res = a[0], [int(x) for x in a[1].split('x')]; kv = dict(x.split('=') for x in a[2:] if '=' in x); rest = [x for x in a[2:] if '=' not in x]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def load(n):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, n + '.glb')); obs = [o for o in bpy.data.objects if o not in before]
    for o in obs:
        if '-colonly' in o.name: o.hide_render = True; continue
        for s in (o.material_slots if o.type == 'MESH' else ()): 
            nm = s.material.name.split('.')[0].removesuffix('_src'); s.material.name = nm + '_src' if not s.material.get('sv') else nm; s.material = mat(nm)
    return obs
def bbox(obs):
    p = [o.matrix_world @ Vector(c) for o in obs if o.type == 'MESH' and '-colonly' not in o.name for c in o.bound_box]; return [min(q[i] for q in p) for i in range(3)], [max(q[i] for q in p) for i in range(3)]
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
if 'cam' in kv:
    for n in rest:
        for o in load(n):
            if o.type == 'EMPTY' and o.name.startswith('light_') and 'lights' in kv:
                l = bpy.data.lights.new('L', 'POINT'); l.energy = float(kv['lights']); l.color = (1, .72, .42); l.shadow_soft_size = .12; q = bpy.data.objects.new('L', l); q.location = o.matrix_world.translation + Vector((0, 0, -.32)); sc.collection.objects.link(q)
    cam.location = [float(x) for x in kv['cam'].split(',')]; tgt = Vector([float(x) for x in kv['at'].split(',')]); cam.data.lens = float(kv.get('lens', 28)); lo = [-60] * 3; hi = [60] * 3
else:
    yaw, pitch, rw = (math.radians(float(rest[0])), math.radians(float(rest[1])), float(rest[2])); x = y = 0; rh = 0; ext = []; 
    for n in rest[3:]:
        obs = load(n); lo, hi = bbox(obs); w, d = hi[0] - lo[0], hi[1] - lo[1]; g = .12 * max(w, d, hi[2]) + .05
        if x + w > rw and x > 0: x = 0; y += rh + g * 2; rh = 0
        for o in obs:
            if not o.parent: o.location += Vector((x - lo[0], y - lo[1], 0))
        ext += [(x, y, 0), (x + w, y + d, hi[2])]; x += w + g; rh = max(rh, d + hi[2] * .7)
    bpy.context.view_layer.update(); lo = [min(e[i] for e in ext) for i in range(3)]; hi = [max(e[i] for e in ext) for i in range(3)]; tgt = Vector([(lo[i] + hi[i]) / 2 for i in range(3)])
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch))); cam.data.lens = 60; cam.location = tgt + d * 10; cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
    sc.render.resolution_x, sc.render.resolution_y = res; co = [c for p, q in zip(ext[::2], ext[1::2]) for X in (p[0], q[0]) for Y in (p[1], q[1]) for Z in (p[2], q[2]) for c in (X, Y, Z)]; loc, _ = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), co); cam.location = loc + d * (loc - tgt).length * .03
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler() if 'cam' in kv else cam.rotation_euler; cam.data.clip_end = 500; cam.data.clip_start = .05
if 'noground' not in kv:
    b = B('ground'); b.quad([(-150, -150, 0), (150, -150, 0), (150, 150, 0), (-150, 150, 0)], kv.get('ground', 'sv_grass_ground')); b.build('x', export=False)[0].location = (0, 0, float(kv.get('gz', 0)))
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = float(kv.get('sun', 3.6)); sun.data.color = (1, .90, .76); sun.data.angle = .02; sa = float(kv.get('sa', -35)); sun.rotation_euler = (math.radians(52), 0, math.radians(sa)); sc.collection.objects.link(sun)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .70, .95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = float(kv.get('sky', .75))
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = int(kv.get('spp', 48)); sc.eevee.use_raytracing = True; sc.eevee.fast_gi_method = 'GLOBAL_ILLUMINATION'; sc.eevee.use_shadows = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(kv.get('ev', .25)); sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100; sc.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
