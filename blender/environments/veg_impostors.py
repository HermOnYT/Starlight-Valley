"""Far billboards: evenly lit orthographic side view of every tree GLB -> foliage/imp_<tree>.png + impostors.json."""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from veg_common import *
from textures_common import write_png, down, dilate

TREES = "oak_a oak_b oak_c birch_a birch_b pine_a pine_b pine_c willow_a apple_blossom_a dead_tree_a sapling_a".split()
info = {}
for n in TREES:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / "vegetation" / f"{n}.glb"))
    for o in [o for o in bpy.data.objects if "colonly" in o.name]: bpy.data.objects.remove(o)
    o = next(o for o in bpy.data.objects if o.type == "MESH"); o.data.color_attributes[0].name = "Color"
    for m in bpy.data.materials: dress(m, flat=True)
    V = np.array([o.matrix_world @ v.co for v in o.data.vertices])
    s = float(max(V[:, 2].max(), 2 * np.abs(V[:, 0]).max()) * 1.02)
    sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = 1024; sc.view_settings.view_transform = "Standard"; sc.eevee.taa_render_samples = 16
    cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = s; cam.clip_end = 200
    co = bpy.data.objects.new("c", cam); co.location = (0, -60, s / 2); co.rotation_euler = (np.pi / 2, 0, 0); sc.collection.objects.link(co); sc.camera = co
    f = Path(tempfile.gettempdir()) / f"imp_{n}.png"
    sc.render.filepath = str(f); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(f)); im.alpha_mode = "CHANNEL_PACKED"
    px = np.empty(1024 * 1024 * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(1024, 1024, 4)[::-1].astype(float)
    a = down(px[..., 3]); rgb = down(px[..., :3] * px[..., 3:]) / np.maximum(a, 1e-4)[..., None]
    write_png(TEX / "foliage" / f"imp_{n}.png", np.dstack([dilate(rgb, a), np.clip((a - .5) * 1.5 + .55, 0, 1)]))
    f.unlink()
    info[n] = {"w": round(s, 3), "h": round(s, 3)}
    print("built impostor", n, info[n])
(MODELS / "vegetation/impostors.json").write_text(json.dumps(info, indent=1) + "\n")
