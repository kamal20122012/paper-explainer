---
name: blender-shots
description: How to build a high-fidelity 3D shot for a paper-explainer scene with Blender (engine blender in storyboard.yaml) - a headless Blender script timed to the narration, played under a Manim scene that adds labels and captions. Use when a storyboard scene has engine blender, or a concept needs real 3D (surfaces, landscapes, volumes, camera moves).
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/scripts/explainer" *)
---

> **CLI:** run it as `"${CLAUDE_PLUGIN_ROOT}/scripts/explainer"` (it isn't on PATH). Wherever
> these instructions, or the skill files you read, write `explainer …`, use that path.
> If `${CLAUDE_PLUGIN_ROOT}` shows up literally (you're not in Claude Code), the plugin root is
> `~/.paper-explainer` (where `scripts/install.sh` puts it; check `$PAPER_EXPLAINER_HOME`), and
> the CLI is plain `explainer` on PATH, or `~/.paper-explainer/scripts/explainer`. Read
> `~/.paper-explainer/…` for any `${CLAUDE_PLUGIN_ROOT}/…` path.

# Blender 3D shots

Use 3D only where depth carries meaning, such as a density landscape, a surface,
or a space-time tube. Everything else stays in Manim. One or two 3D shots per
video is plenty.

## Files

A scene with `engine: blender` in storyboard.yaml has two files:

| File | Runs in | Does |
|---|---|---|
| `scenes/<stem>_3d.py` | Blender (headless) | geometry, materials, lights, camera, per-frame motion |
| `scenes/<stem>.py` | Manim | plays the frames with `Footage`, and draws labels, equations and captions on top |

Render the footage first, then the Manim scene:

```
explainer blender <project> <scene_id> -q l              # draft: 854x480@15, about 30 s per 10 s of footage
explainer blender <project> <scene_id> -q l --frames 1-30   # quick look
explainer render <project> <scene_id> -q l --sheet
explainer blender <project> <scene_id> -q h              # final: 1920x1080@30 (slow; do it once)
```

`explainer blender` prints a frame contact sheet (`media/blender/<stem>/<q>/sheet.png`).
Read it the same way you read Manim sheets.

## Blender script skeleton

See `example_landscape_3d.py` (two Gaussian hills melting under noise,
with balls jostling on the surface) and `example_landscape.py` (its Manim
side). The key calls:

```python
import sys; sys.path.insert(0, sys.argv[sys.argv.index("--bkit") + 1])
import bkit, bpy, numpy as np
T = bkit.setup()                  # empty scene, theme BG, EEVEE, resolution, fps, frame range
mat = bkit.material("m", "blue", roughness=0.5, coat=0.3)   # palette names = theme colors
bkit.three_point_lights()
cam, tgt = bkit.camera((0, -4.6, 3.0), target=(0, 0, 0.25), lens=40)
bkit.key(cam, T.frame(0), location=(...))  # keyframe at the start of beat 1 (0-based)
bkit.key(cam, T.frame(2, 0.5), location=(...))  # halfway through beat 3
bkit.on_frame(lambda frame, t: ...)      # procedural motion: update mesh, move objects
bkit.render()
```

## Timing

- `T.beats[i]` has `start`, `end` and `speech_end` in seconds. They are computed from
  the same TTS clips the Manim scene will play.
- `T.frame(i, frac)` converts a beat position to a frame. `T.t(i, frac)` gives seconds.
  Never hard-code seconds. Narration edits move everything automatically after a
  re-render.
- On the Manim side, keep each beat narration-bound: animations inside `with self.beat()`
  must fit in the speech. Otherwise the footage, which runs on its own clock, drifts ahead
  of the voice. If a beat must run long, give it `pad:` in the storyboard (both sides read
  it).

## Look

- The background is the theme BG, so cuts between Manim and Blender scenes are seamless.
  Use palette colors and keep each one's meaning from the storyboard's `colors:` map.
- Use soft, glossy materials (roughness 0.3–0.5). Avoid pure white highlights: lower the
  light energy or raise roughness when the surface blows out.
- Keep the bottom ~15% of the frame free of important detail; captions sit there.
- Make camera moves slow and continuous: at most one move per beat, eased. An orbit of
  20–40° across a shot is plenty.
- Use procedural geometry from numpy (`mesh.vertices.foreach_set("co", ...)`) for math
  surfaces. It is exact, so the shot and the 2D scenes show the same function.
- For many small objects (particles), use linked duplicates of one mesh (see the example).
  Use geometry-nodes instancing past about 500.

## Manim side

```python
class Landscape(NarratedScene):
    def construct(self):
        fx = Footage.for_scene(self).play_from(self)   # full-frame, behind everything
        self.add(fx)
        with self.beat():
            self.play(FadeIn(Text("two kinds of image", font=FONT).to_edge(UP)))
```

Overlays are plain Manim: titles, equations with `eq()`, and arrows pointing at
fixed screen spots. Keep overlays away from moving 3D detail, or place them per
beat where the camera will be.

## Matching cuts between 2D and 3D

Viewers notice when a flat map jumps size or position at a 2D↔3D cut. Register
the Blender camera to the Manim map:
- with a horizontal sensor fit, 1 Manim unit per unit tangent is
  `K = FRAME_W * lens / sensor_width`;
- looking straight down from height `d`, one world unit spans `K / d` Manim units;
- so to make the unit square fill a `MAP_SIDE`-unit Manim map, use
  `d = K / MAP_SIDE`. (Writing `sensor/lens` instead of `lens/sensor` is an
  easy mistake that is off by (36/lens)² — 6% at 35 mm.)

Open 3D shots top-down on exactly the previous scene's last 2D frame, and end them
top-down on the next scene's first frame. Then tilt in or out. Check each cut by
diffing the last and first frames with ffmpeg; the mean difference should be
only a few levels.

Write a small track JSON from Blender (the screen positions of key points per
frame, via the same projection) so Manim labels follow 3D objects exactly.

## Traps

- Blender 5 accepts only `BLENDER_EEVEE` (no `_NEXT`). `bkit.setup()` handles this.
- `--factory-startup` ignores the user's add-ons and preferences. Don't rely on them.
- Script errors show up in `media/blender/<stem>/<q>/blender.log`; the CLI prints the tail.
- Don't store modules or functions as attributes on Manim mobjects: Manim's cache hashes
  attributes and fails on them.
- Emission plus a lit base colour clips channels under the Standard view transform, so
  ORANGE turns yellow and BLUE turns pale cyan. Keep emission at or below about 0.8 with
  a dark base, then sample pixel colours from a rendered frame to check.
- `Footage.play_from(scene)` follows the scene clock. Don't drive footage with your own
  dt updaters: they lose a frame at every play()/wait() and drift seconds behind the
  voice.
