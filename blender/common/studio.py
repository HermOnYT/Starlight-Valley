"""Preview renders used while iterating on assets."""
import bpy, math
from mathutils import Vector


def new_mesh(name, v, faces, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, q)) for q in v], [], [tuple(map(int, f)) for f in faces])
    me.update()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def setup(bg=(.42, .50, .60), sun=3.5, res=(900, 700)):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*bg, 1)
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = sun; l.angle = .05
    o = bpy.data.objects.new('sun', l); o.rotation_euler = (math.radians(48), math.radians(12), math.radians(35)); sc.collection.objects.link(o)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 70
    return cam


def shot(cam, path, target, az, el, dist, lens=70):
    t = Vector(target); a, e = math.radians(az), math.radians(el)
    cam.location = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def sheet(paths, out, cols):
    """Tile equally sized PNGs into one image."""
    import numpy as np
    ims = []
    for p in paths:
        im = bpy.data.images.load(p); w, h = im.size
        a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); ims.append(a.reshape(h, w, 4)); bpy.data.images.remove(im)
    while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
    rows = [np.concatenate(ims[i:i + cols], 1) for i in range(0, len(ims), cols)]
    full = np.concatenate(rows[::-1], 0)
    o = bpy.data.images.new('sheet', full.shape[1], full.shape[0]); o.pixels.foreach_set(full.ravel())
    o.filepath_raw = out; o.file_format = 'PNG'; o.save()
