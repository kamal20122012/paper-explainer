# Paper Explainer

A Claude Code plugin that turns a research paper into a narrated, animated, 3Blue1Brown-style deep dive.

```
/paper-explainer:explain-paper 1706.03762
```

The scenes are built in parallel, and each one is rendered, looked at, and fixed before you see it. After that you give notes in plain English ("scene 4 is too fast", "use a different analogy in the hook") and only the affected scenes are re-rendered.

## Why

Most "paper to video" tools produce narrated slides, or animation code that runs but doesn't teach. This plugin is built around two beliefs:

1. **Story first.** A paper is written to defend a result. An explainer should let the viewer *rediscover* it: start from the pain the authors felt, follow one running example throughout, and introduce every mechanism by the problem it solves. The `paper-storytelling` skill encodes that method.
2. **Intuition before jargon.** Every concept climbs a ladder: feel the need, see it work, say it plainly, and only then name it. `explainer lint-story` draws the jargon curve across the script, so you can see where it drifts into paper-speak before anything is animated.
3. **Look at every frame.** Code that runs isn't a scene that works. Every render produces a keyframe contact sheet, one tile per narration beat, which Claude reviews against the narration and the paper's facts before moving on.

## How it works

```
paper ──fetch──▶ paper/ (text, page renders, figures)
      ──paper-analyst──▶ analysis.md        fact base, with page refs for every number
      ──storyteller────▶ storyboard.yaml    scenes, beat-by-beat narration, visual directions, color vocabulary, glossary
      ──lint-story + intuition-critic──▶ jargon curve, newcomer read-through, rewrites (before any animation)
      ──kit────────────▶ scenes/kit.py + handoffs.py   shared props, home positions, exact scene-boundary frames
      ──scene-coder ×N (parallel)──▶ scenes/*.py   Manim + explainer_kit
             └─ render → contact sheet + layout check → critique → fix (loop)
      ──visual-critic + video-qa──▶ fresh-eyes review, cut continuity, audio/sync QA
      ──stitch─────────▶ out/<slug>.mp4 + .srt
                         ▲ you give notes → /paper-explainer:revise
```

Narration lives in `storyboard.yaml`, not in code. Each scene reads its beats, speaks them with a local neural voice (Kokoro), and times its animation to the audio. Changing a sentence only re-synthesizes that sentence.

## Install

Requirements: [uv](https://docs.astral.sh/uv/), ffmpeg, and Cairo/Pango (for Manim).

```bash
# macOS
brew install uv ffmpeg pkg-config cairo pango
# Debian/Ubuntu
sudo apt install ffmpeg libcairo2-dev libpango1.0-dev pkg-config && curl -LsSf https://astral.sh/uv/install.sh | sh
```

In Claude Code:

```
/plugin marketplace add kamal20122012/paper-explainer
/plugin install paper-explainer@paper-explainer
```

Then check your setup, and optionally download the free local voice model (about 340 MB):

```
explainer doctor
explainer doctor --get-voice
```

No LaTeX is needed: equations are rendered through matplotlib's mathtext.

## Use

| Command | What it does |
|---------|--------------|
| `/paper-explainer:explain-paper <arxiv-id \| url \| pdf> [dir]` | Full pipeline, straight to a watchable draft |
| `/paper-explainer:revise <dir> "<notes>"` | Apply feedback to a draft |

The skills drive a bundled CLI, `scripts/explainer`. To use it yourself, alias it
(`alias explainer=~/.claude/plugins/cache/paper-explainer/paper-explainer/<version>/scripts/explainer`)
or run it from a clone of this repo:

```
explainer fetch 1706.03762 my-video     # paper text, page renders, figures
explainer scaffold my-video             # stub scene files from the storyboard
explainer render my-video qkv --sheet   # draft-render one scene + contact sheet
explainer render my-video -q h          # final quality, all scenes in parallel
explainer stitch my-video -q h          # final mp4 + subtitles
explainer lint-story my-video           # jargon curve / grounding check of the script
explainer qa my-video -q h              # audio, sync, captions, cut continuity, layout
```

## What's inside

```
.claude-plugin/   plugin + marketplace manifests
skills/           explain-paper, revise (slash commands)
                  paper-storytelling, manim-scene-craft, visual-critique, blender-shots (know-how)
agents/           paper-analyst, storyteller, intuition-critic, scene-coder, visual-critic, video-qa
scripts/explainer CLI wrapper (runs the runtime through `uv run --frozen` from the committed uv.lock;
                  venv cached in ~/.cache/paper-explainer)
runtime/          explainer_kit: NarratedScene (camera, captions, layout check), components, LaTeX-free eq(),
                  TTS, keyframes, stitch, qa, lint-story, optional Blender shots
examples/xy-model/    worked example: manifold-aware diffusion for the XY model (arXiv 2602.07548)
examples/attention/   worked example: "Attention Is All You Need" (made before the jargon checks)
```

## Examples

`examples/xy-model/` explains *manifold-aware diffusion for the 2D XY model*
(arXiv 2602.07548) to someone with no physics background, in 13 scenes and about 12 minutes. It
is the reference for the current pipeline: glossary with weights and moves, a
flat jargon curve, a shared kit with home positions, and `handoffs.py`, so every
scene boundary matches exactly.

```
explainer fetch 2602.07548 examples/xy-model
explainer render examples/xy-model -q l -j 4 && explainer stitch examples/xy-model -q l
```

`examples/attention/` is a complete project for *Attention Is All You Need*: analysis, a 10-scene storyboard, and scene code. Paper sources aren't shipped; fetch them first:

```
explainer fetch 1706.03762 examples/attention
explainer render examples/attention -q m && explainer stitch examples/attention -q m
```

It predates the jargon checks, and `explainer lint-story examples/attention` shows its later scenes drifting into jargon. That makes it a useful before-and-after for the storytelling rules.

## What to expect

- **Time:** a 10–12 minute video takes about 1–2 hours end to end on a laptop
  (most of it is agents writing and reviewing scenes). Draft renders take
  minutes. Optional Blender shots at 1080p can take an hour or more each.
- **Usage:** it's agent-heavy: dozens of subagent runs per video. Expect it to use
  a meaningful share of your Claude plan.
- **Quality:** drafts are watchable and accurate to the paper. They aren't
  hand-animated. Give notes with `/paper-explainer:revise` and iterate.
- **Everything runs locally:** rendering, voice (Kokoro, about 340 MB once), QA. No API keys.
- **Optional:** Blender 4.2+ on PATH for `engine: blender` 3D shots.

## Roadmap

- True 3D Manim scenes (ThreeDScene) alongside the Blender path
- Re-animate the paper's own plots from extracted data
- An interactive web companion (Distill-style) generated from the same storyboard
- More voices and languages; optional ElevenLabs backend

## License

MIT
