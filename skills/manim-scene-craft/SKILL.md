---
name: manim-scene-craft
description: How to write paper-explainer scene code with Manim and explainer_kit, including narration-synced beats, the component library, LaTeX-free equations, layout rules, and known Manim traps. Use whenever writing, fixing, or revising a scenes/*.py file in a paper-explainer project.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/scripts/explainer" *)
---

> **CLI:** run it as `"${CLAUDE_PLUGIN_ROOT}/scripts/explainer"` (it isn't on PATH). Wherever
> these instructions, or the skill files you read, write `explainer …`, use that path.
> If `${CLAUDE_PLUGIN_ROOT}` shows up literally (you're not in Claude Code), the plugin root is
> `~/.paper-explainer` (where `scripts/install.sh` puts it; check `$PAPER_EXPLAINER_HOME`), and
> the CLI is plain `explainer` on PATH, or `~/.paper-explainer/scripts/explainer`. Read
> `~/.paper-explainer/…` for any `${CLAUDE_PLUGIN_ROOT}/…` path.

# Writing a scene

Every scene is a `NarratedScene` whose narration comes from `storyboard.yaml`.
The scene's job is to make each beat's words *visible*.

```python
from manim import *
from explainer_kit import *        # NarratedScene, eq, components, palette (BLUE, INK, BODY, ...)

class QueryKeyValue(NarratedScene):          # class name == storyboard `class`
    def construct(self):
        Q = self.color("query")                # colors come from storyboard `colors:`
        s = Sentence("The animal didn't cross the street because it was too tired.", size=34)

        with self.beat() as b:                 # beat 1: voice starts here
            self.play(FadeIn(s), run_time=b.duration * 0.5)
        with self.beat() as b:                 # beat 2: waits for beat 1's audio first
            ...
```

- `with self.beat() as b:` takes the next storyboard beat, plays its audio, and
  when the block ends waits for the audio to finish. `b.duration` is the speech
  length in seconds; spend most of it animating (`run_time=b.duration * 0.6`).
- Use **every** beat, in order. A warning prints if beats are left unused.
- Animations may overrun a beat; the next beat starts later. Avoid overrunning
  by more than a second or two, or the pacing drags.
- Narration text is never hard-coded in scenes. To change words, edit
  storyboard.yaml.

## The component library (explainer_kit.components)

| Component | Use |
|-----------|-----|
| `Sentence(text, size)` | Row of `Token`s. `s.find("it")`, `s.index_of("it")`, `s[i]` |
| `Token(word).tint(color)` | Highlight a word (text, border, soft fill) |
| `VectorCells(values, color, show_numbers=)` | A vector as a column of cells |
| `attention_arc(src, dst, color, weight, above=)` | Curved arrow, thickness and opacity follow weight 0..1 |
| `Bars(values, labels, colors, fmt=)` | Simple bar chart with value labels |
| `Heatmap(matrix, color, show_numbers=)` | Score or attention grid |
| `Block(text, color)` | Architecture box |
| `title_card`, `quote_card(text, source, highlight=)` | Paper title, paper quotes |
| `caption(text)` | Small bottom caption ("illustrative weights") |
| `gpu_grid()` | Grid of cores for parallelism visuals |
| `chip(text, color)` | Small tinted label tag |
| `dashed_box(text)` | Tentative / 'not yet' state |
| `hatch(w, h)` | Diagonal hatching for a region (error group, not seen, cut off) |
| `veil(*mobs)` | Safe dimming (covers with background) |
| `elbow_arrow(points)` | Residual / skip-connection arrows |
| `figure_point(img)` | Aim labels at parts of a paper figure: `P = figure_point(img); P(0.3, 0.7)` |
| `eq(r"\frac{QK^T}{\sqrt{d_k}}", color, height=)` | Equations, no LaTeX needed |
| `reveal(mob)` / `emerge_from(mob, source)` | Arrivals with intent (drift and settle / grow out of the producer) |
| `pulse_ring(mob, color)` / `underline(mob)` / `glow(mob, color)` | One emphasis per beat (ring, line under a word, halo behind a shape) |
| `breathe(mob)` | Tiny idle motion for a resting hero |
| `count_label(tracker, fmt)` | A number that counts with a `ValueTracker` |
| `self.focus(mob, zoom=)` / `self.unfocus()` | Camera moves (captions stay pinned) |
| `self.clear_stage(*keep, targets=)` | Carry objects to the next idea, fade the rest |

`eq` uses matplotlib mathtext: fractions, sub/superscripts, Greek, `\sqrt`,
`\sum`, `\mathrm`, `\mathbf`, `\left( \right)` all work. `\begin{...}`
environments do **not**: build matrices from `Heatmap`, `VectorCells` or
`VGroup`s of `eq` instead. To color parts of an equation, build it from several
`eq()` pieces arranged with `.arrange(RIGHT, buff=0.08)`.

If a visual pattern repeats across scenes, propose it as a new component rather
than copy-pasting.

## Direction: giving a scene soul

A scene that draws the right things can still feel like a slide deck. What makes
it feel alive is *direction*: where things sit, how the eye is led, and how
one idea turns into the next. Plan it before coding. Write a 3-line plan at the
top of `construct()` as a comment: **hero** (the one object this scene is
about), **stage** (where each recurring object lives), **exit** (what the last
frame hands to the next scene).

### Staging
- **One hero per beat.** Every beat has exactly one thing the eye should be on.
  Everything else is smaller, dimmer (`veil`), or gone.
- **Home positions.** A recurring object (the grid, the dial, the network box)
  always returns to the same place and size. Write these once in the kit
  (`HOME_GRID = LEFT*3.2`) and never improvise them per scene.
- **Composition.** Use the frame. Put the hero on a third (x ≈ ±2.4) when
  there's a supporting element, and centre it when it's alone. Labels go on the
  side with open space, aligned to a shared edge. Keep breathing room: at least
  0.3 between unrelated objects, and nothing within 0.4 of the frame edge.
- **Reserve the caption band** (bottom 1.1 units) for subtitles. The layout
  check warns when text sits under the captions.

### The camera is a storyteller
`self.focus(mob, zoom=...)`, `self.unfocus()`, and `self.camera.frame.animate`
for custom moves.
- **Zoom in to enter detail** (one needle out of 64), and **zoom out to return
  to the big picture**. Don't swap the grid for a bigger copy: the viewer loses
  where they are.
- **Slow, eased moves** (1–1.5 s, `smooth`). At most one camera move per beat,
  and never during a sentence's key word.
- **Hold still while reading.** Don't move the camera while text the viewer
  must read is appearing.

### Transitions: never just swap pictures
Every change of picture uses one of these, in order of preference:
1. **Morph:** the old thing *becomes* the new one (`ReplacementTransform`,
   `TransformMatchingShapes`): the number line bends into the circle, the
   scores become a row.
2. **Carry:** keep one object, clear the rest (`self.clear_stage(keep, targets=...)`),
   move the kept one to its new home, then build around it.
3. **Zoom through:** the camera dives into a part (`focus`), and the next idea is
   built at that scale.
4. **Emerge:** new things grow out of what produces them (`emerge_from(result, box)`),
   arrows draw from their source, and values flow along links.
5. **Wipe or fade:** only for genuinely new topics, and then declare it:
   `cut: hard` on the scene in storyboard.yaml.

**Scene boundaries are contracts.** The kit defines `handoffs.py` with one
builder per boundary (`end_of_needles()`), and the scene that ends there and the
one that starts there both use it, so the frames match exactly. QA measures every
cut (`ink overlap`) and warns on hard cuts that weren't declared.

### Motion grammar
- **Arrive, don't pop:** `reveal(mob)` (fade, a small drift, settle) instead of `Add`.
  Groups arrive with `LaggedStart(..., lag_ratio=0.08–0.15)`, in reading order.
- **Leave quietly:** fades are faster than arrivals (0.4–0.6 s).
- **Emphasis budget:** one emphasis per beat. Use `pulse_ring`, `underline`,
  `glow` or `Indicate`; never stack two on the same thing.
- **Rhythm:** vary pace. Build fast through the familiar parts, then **slow
  down and hold (0.5–1 s of stillness) right before and after the key
  reveal**. The idea needs a moment to land.
- **Life at rest:** a resting hero may `breathe()` very slightly. Never more
  than one object, and never during reading.
- **Motion means something.** Rotation is for angles, flow along an arrow is for
  information moving, and shaking is for noise or heat. Don't animate for decoration.

### Don't let the toolkit become a template
The helpers above are vocabulary, not a recipe. If every beat is "reveal,
pulse_ring, clear_stage", the viewer feels the machinery.
- Use a different emphasis from one beat to the next. Often the best emphasis is
  *none*: the motion itself is the point.
- Vary scene shapes: one continuous camera move through a single object, a
  side-by-side contrast, a montage of evidence, a slow build in one place.
- Let the content choose the move: a rotation explains angles, a flow explains
  transport, a morph explains "this is really that". Choose for meaning first.
- Scenes next to each other shouldn't share a layout (not every scene is "grid on
  the left, panel on the right").

### Delight
Each scene earns one moment people would screenshot: the payoff number landing
exactly on the reference line, a pattern snapping into order, a needle sweeping
a full turn. Plan it, give it the hold, and don't bury it under captions or labels.

## Layout rules

- Frame is about 14.2 × 8 units. Keep content within x ∈ [-6.6, 6.6] and
  y ∈ [-3.6, 3.6]. Leave the bottom 0.8 units free for subtitles if they will be burned in.
- One focal point at a time. When a new idea arrives, move the old one aside,
  shrink it, or remove it.
- Text sizes: `TITLE` 56, `HEADING` 40, `BODY` 30, `CAPTION` 22, `SMALL` 18.
  Nothing smaller than 18 should carry meaning.
- Colors are vocabulary: use `self.color(concept)` for concepts and `INK`,
  `MUTED` and `FAINT` for everything else. Never introduce a new accent for decoration.
- Prefer motion that explains (Transform one thing into what it becomes,
  vectors flowing into a sum) over motion that decorates (spins, bounces).
- Show concrete numbers when it helps understanding. Compute them in Python
  so they are consistent (sums add up, softmax sums to 1).

## Known traps (each one has bitten us)

- **`set_opacity` on arcs or tinted tokens turns them into filled blobs.** It
  sets fill opacity too. To dim, use `FadeOut`, or `set_stroke(opacity=...)` on
  arcs and `token.text.set_opacity(...)` on text only.
- **Hallucinated Manim API.** Stick to Manim Community v0.19+ names: `Create`
  (not `ShowCreation`), `FadeIn(m, shift=UP)` (not `FadeInFrom`),
  `m.animate.method()`, `LaggedStart`, `AnimationGroup`, `Succession`,
  `ReplacementTransform`, `TransformMatchingShapes`, `Indicate`,
  `Circumscribe`, `GrowArrow`, `GrowFromCenter`. If unsure, check with
  `uv run python -c "import manim; help(manim.X)"`.
- **`Integer`, `DecimalNumber`, `MathTex`, `Tex` need LaTeX** and crash without it. For live numbers use `always_redraw(lambda: label(f"{x:.2f}", font=MONO))`; for math use `eq()`.
- To dim things safely, cover them: `veil(*mobs, opacity=0.8)` (BG-colored backgrounds).
- `Text` with `weight="BOLD"` needs the string constant; `t2c` only colors exact substrings.
- `Transform(a, b)` keeps `a` on screen (now looking like `b`); use
  `ReplacementTransform` when later code refers to `b`.
- Don't animate the same mobject in two simultaneous animations in one `play`.
- `CurvedArrow` between tokens on the same row: use `attention_arc`, which
  picks curvature from distance.
- `VGroup(*self.mobjects)` fails when images are on screen; use `Group`.
- Objects created by `ReplacementTransform` are drawn on top; tags laid over a
  transformed group need `set_z_index`.
- `ImageMobject` (paper figures) can't be Transformed; use `FadeIn` and `FadeOut`.
- An `always_redraw` or updater left running slows every later frame; remove
  it when done (`m.clear_updaters()`).
- **Zoom and stroke weight:** strokes, dots and arrow tips don't scale with the
  camera. At zoom 4 a normal needle looks chunky, and at zoom 0.5 it looks hairline. Build
  zoomed-in props with thinner strokes (or scale stroke widths by 1/zoom). An
  `Arrow` keeps its tip size when scaled: wrap it in a VGroup before scaling.
- **Labels that belong to the viewer** (readouts, legends, "illustration" tags)
  should not zoom with the world: `self.pin(mob)`.
- **Two animations on one object in one `play`** (e.g. a move and a custom
  turn on the same grid) can silently drop one. Play them separately, or fold
  both into one `.animate` chain.
- **Leftover `ValueTracker`s** count as scene content (they sit at their value
  on the x axis). Remove them before comparing frames or ending a scene.

## Rendering

```
explainer render <project> <scene_id> -q l --sheet   # fast draft + contact sheet
explainer render <project> -q h                      # final quality, all scenes
```

Always look at the sheet (Read the PNG) before calling a scene done. See the
`visual-critique` skill for what to check.
