---
name: visual-critique
description: Checklist and procedure for reviewing a rendered paper-explainer scene from its keyframe contact sheet, finding layout, clarity, pacing and accuracy problems, and producing concrete fixes. Use after rendering any scene, before calling it done.
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/scripts/explainer" *)
---

> **CLI:** run it as `"${CLAUDE_PLUGIN_ROOT}/scripts/explainer"` (it isn't on PATH). Wherever
> these instructions, or the skill files you read, write `explainer …`, use that path.
> If `${CLAUDE_PLUGIN_ROOT}` shows up literally (you're not in Claude Code), the plugin root is
> `~/.paper-explainer` (where `scripts/install.sh` puts it; check `$PAPER_EXPLAINER_HOME`), and
> the CLI is plain `explainer` on PATH, or `~/.paper-explainer/scripts/explainer`. Read
> `~/.paper-explainer/…` for any `${CLAUDE_PLUGIN_ROOT}/…` path.

# Visual critique

Code that runs is not a scene that works. Every render gets looked at.

## Procedure

1. `explainer render <project> <scene_id> -q l --sheet`
2. Read the sheet PNG (`media/videos/<stem>/480p15/<Class>.sheet.png`). Each
   tile is labelled with its beat, timestamp and the start of the narration:
   `b3a` is the middle of beat 3 and `b3b` its settled end state.
3. Go through the checklist below for every tile and write findings as
   `beat → problem → fix`.
4. Fix, re-render, look again. Two passes minimum. Stop when a pass finds
   nothing above "polish".

## Checklist, in severity order

**Broken (must fix)**
- Something renders wrong: solid filled shapes where outlines were meant
  (the `set_opacity` trap), missing glyphs, black boxes.
- Content clipped by the frame edge, or overlapping text that can't be read.
- The visual contradicts the narration (it says "animal scores highest" but
  another bar is tallest).
- Numbers that don't add up, or a fact that isn't in analysis.md.

**Confusing (should fix)**
- The beat's narration has no matching visual change (a static frame for more than 3s while new ideas are spoken).
- More than one focal point. The eye doesn't know where to go.
- A new symbol or term appears before the thing it names was shown.
- A concept's color differs from storyboard `colors:`, or one color is used for two concepts.
- Leftovers from earlier beats clutter the frame.
- Text below 18pt carrying meaning, or low contrast (MUTED on FAINT).

**Flat (should fix): the scene works but has no soul**
- No clear hero: the eye has to search the frame.
- A picture *swaps* to another instead of morphing, carrying, zooming or emerging.
- A recurring object moved home or changed size between beats or scenes.
- Everything moves at the same pace, with no hold before or after the key reveal.
- Objects pop in (`Add`) where they should arrive.
- The scene has no moment of delight, or it's buried under labels.
- A fake zoom (a bigger copy swapped in) instead of a camera move.

**Polish (fix if cheap)**
- Uneven spacing or alignment, cramped margins.
- Abrupt cuts where a Transform would show continuity.
- Animation finishes long before the audio ends, leaving dead air (or the reverse, overrunning by more than 2s).

## Whole-video pass

After the individual scenes are clean, review all the sheets together as one
viewer watching the whole video. The worst problems only show up here:
- A color meaning one thing in scene 2 and another in scene 7.
- The running example's words or numbers drifting between scenes.
- A hook puzzle that is never solved on screen.
- Hard cuts with nothing carried across the boundary. Read `out/<slug>.cuts.png`
  (every boundary, last frame → first frame, with ink overlap). A red label is
  a cut QA flagged.
- The layout warnings in `explainer qa` (text collisions, clipping, text under
  captions). Each must be fixed or explained.
- A chart that contradicts the sentence spoken over it.

## Report format

```
scene: qkv  (pass 2)
b4b  BROKEN    value vectors overlap 'street' token → shift values row down 0.4
b6a  CONFUSING bars appear before narration mentions scores → move Bars into beat 6
b8b  POLISH    dead air 2.5s → lengthen flow animation to b.duration*0.8
b2a  FLAT      grid replaced by bigger copy → self.focus(grid[42], zoom=3) instead
verdict: needs another pass | clean
```
