# Asset contract

Everything is original and made by the Python generators in `blender/` (run with Blender 5.3 `-b -P`).
Each generator writes the `.blend` source next to itself and exports runtime files into `assets/`.

## Style bible
Polished *semi-realistic, slightly painterly* countryside. Believable proportions, chunky readable shapes,
bevelled edges, visible wood grain/stone joints, gentle colour variation, warm golden-hour friendly palette.
Never oversaturated, never flat-shaded blocks, no plastic look (roughness 0.6-0.95 for nearly everything).
Signature palette: honey timber, slate blue roofs, cream plaster, charcoal ironwork with small brass caps,
sage/olive greens, lavender + soft gold accents. The motif is a small eight-point star.

## Conventions
* Units metres, origin at ground centre, Z up in Blender; "front" faces Blender -Y (= Godot +Z). Transforms applied.
* GLB, one asset per file, snake_case, `assets/models/<group>/<name>.glb`. Export with modifiers applied, no lights/cameras.
* **Do not embed images** (`export_image_format='NONE'`). Material *names* are the contract: a material called
  `sv_<set>` is swapped on import for the tileable set `assets/textures/<set>_{albedo,normal,orm}.png`
  (ORM = occlusion/roughness/metallic). A material may be called `sv_<set>__<tint>` where tint is a 6-digit hex multiplier
  (e.g. `sv_planks__e8d8c0`). Textures 1024 px, seamless. UVs in metres: 1 UV unit = 2 m of surface, unless noted.
* Alpha cards (leaves, flowers, grass) use a material `leaf_<name>` -> `assets/textures/foliage/<name>.png` (RGBA) + `<name>_normal.png`.
* Plain colours are allowed for tiny things: `plain_<hex>` / `plain_<hex>_r<roughness 0-100>_m<metal 0-100>`, `glass`, `emit_<hex>`.
* Vertex colour on vegetation: R = wind sway weight (0 at root, 1 at tips), G = random phase per branch/card, B = baked AO, A = 1.
  Foliage card normals must be bent outward from the crown centre (soft fluffy shading).
* Collision: extra low-poly objects named `<something>-colonly` (Godot generates static trimesh collision). Walls, floors, posts only.
