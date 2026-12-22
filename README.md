# Starlight Valley

A third-person open-world horse riding game for Windows, built with Godot 4.8 and Blender 5.3. Ride a two-kilometre valley of meadows, forest, highlands and coast; look after your horses, earn their trust, take quests and compete.

Every model, texture, animation, sound and piece of music in this repository was made for this game by the generators in `blender/` and `tools/`.

![Title screen](docs/screenshots/menu.jpg)
![Riding out from the estate](docs/screenshots/riding.jpg)
![Pearlwind Coast](docs/screenshots/coast.jpg)
![The estate at night](docs/screenshots/night.jpg)

## Play

**[Download the game for Windows](https://github.com/HermOnYT/Starlight-Valley/releases/latest/download/StarlightValley-Windows.zip)** (237 MB), unzip it, and run `StarlightValley.exe`. Keep `StarlightValley.pck` next to it. Nothing else to install or build.

The exe is not code-signed, so Windows may show a SmartScreen warning the first time: choose "More info", then "Run anyway".

Needs Windows 10 or 11 (64-bit) and a graphics card with Vulkan 1.2 support.

| | On foot | Riding |
|---|---|---|
| W A S D | Walk and run | W faster, S slower (hold to stop, then back), A D turn |
| Shift | Walk slowly | Gallop |
| Space | | Jump |
| E | Talk, mount, use | Talk, use |
| F | Care for your horse | Dismount |
| Q | Whistle for your horse | |
| 1 2 4 | | Bow, rear, pat (at a halt; bow and rear need trust) |
| Mouse, wheel | Look, zoom | Look, zoom |
| M J I H K | Map, journal, bags, horse, stable | same |
| Esc | Pause | Pause |

Gamepads work too. The game saves by itself every minute, after quests and competitions, and when you quit. Saves are in `%APPDATA%\Godot\app_userdata\Starlight Valley`.

## What is in the game

- **Horses:** ten breeds with their own bodies, coats, markings, manes and stats. Walk, trot, canter, gallop, jump, rein back, graze, drink, lie down and more. Up to eight owned horses, with naming, levels, training, tack and trust.
- **Care:** pat, brush, pick hooves, water and feed. Condition changes how fast stamina recovers and how the coat looks. Trust unlocks new things to do together.
- **World:** the estate, the village of Larkmere, Whisperwood, the Greyfell Highlands and the Pearlwind Coast. 16 places to discover, 12 hidden star shrines, two wild horses to befriend, fast travel, and a day and night cycle.
- **Competitions:** three show jumping courses, two dressage tests, one cross-country course and three timed trails, all with medals and personal bests.
- **Progress:** 16 quests, 13 villagers, rider levels and skills, a tack and clothing shop, and a horse market.

## Work on it

1. Install [Git LFS](https://git-lfs.com) and run `git lfs install` once.
2. Clone the repository.
3. Open `project.godot` with **Godot 4.8 stable** (standard build, not .NET). The first import takes a few minutes.
4. Press F5.

Blender 5.3 is only needed to change models or textures. Each asset is built by a Python script that also saves the `.blend` next to it:

```
blender -b -P blender/horses/build_horse.py -- hanoverian
blender -b -P blender/characters/build_rider.py
blender -b --factory-startup -P tools/world/gen_terrain.py -- assets/ui/world_map.png
```

After adding new textures or music, import once, run `python tools/fix_imports.py`, then import again.

### Export

In Godot, install the 4.8 export templates (Editor > Manage Export Templates), then use Project > Export > Windows > Export Project, or:

```
godot --headless --path . --export-release Windows build/windows/StarlightValley.exe
```

### Automatic playtest

The game can play itself. It uses its own save file, saves screenshots, and exits with 1 when a check fails. It works on the project and on the exported exe:

```
StarlightValley.exe -- --smoke=menu,ride,care,npc,quests,save,pages --out=C:/some/folder
StarlightValley.exe -- --smoke=life,act:jump_1,act:dressage_1,act:xc_1,act:trail_beach --out=C:/some/folder
```

All scenarios are in `scripts/systems/smoke.gd` (`t_...` functions).

### Folders

| Folder | Contents |
|---|---|
| `assets/` | Models, textures, audio and baked world data the game loads |
| `autoload/` | Settings, audio, and the game state and save file |
| `blender/` | Blender sources and the Python scripts that build them |
| `data/` | `world.json`: roads, buildings, fences, places |
| `dev/` | Small scenes for looking at models and places while developing |
| `docs/` | Asset contract and screenshots |
| `scenes/` | The start scene; everything else is built in code |
| `scripts/` | Gameplay: `horses`, `player`, `npcs`, `quests`, `activities`, `world`, `ui`, `systems` |
| `shaders/` | Terrain, grass, foliage, water, sky, coat, hair, skin |
| `tools/` | World and audio generators |

## Status

Version 1.0.0. The whole list above is playable from start to finish. Known limits:

- English only, and keys cannot be rebound in the game.
- Characters do not speak; dialogue is text.
- Tested on one computer (AMD Radeon RX 9060 XT: 75 to 200 frames per second at 1080p, High). On weaker cards, lower Quality or Resolution scale in Settings.
