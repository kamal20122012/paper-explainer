---
name: explain-paper
description: Turn a research paper (arXiv id, arXiv URL, or PDF path) into a narrated, 3Blue1Brown-style animated deep-dive video. Runs the full pipeline (fetch, analysis, story, parallel scene coding with a render-and-critique loop, voiced final render, stitching). Use when the user wants to explain, animate, or make a video of a paper.
argument-hint: <arxiv-id | arxiv-url | path/to/paper.pdf> [project-dir]
allowed-tools: Bash("${CLAUDE_PLUGIN_ROOT}/scripts/explainer" *)
---

> **CLI:** run it as `"${CLAUDE_PLUGIN_ROOT}/scripts/explainer"` (it isn't on PATH). Wherever
> these instructions, or the skill files you read, write `explainer …`, use that path.
> If `${CLAUDE_PLUGIN_ROOT}` shows up literally (you're not in Claude Code), the plugin root is
> `~/.paper-explainer` (where `scripts/install.sh` puts it; check `$PAPER_EXPLAINER_HOME`), and
> the CLI is plain `explainer` on PATH, or `~/.paper-explainer/scripts/explainer`. Read
> `~/.paper-explainer/…` for any `${CLAUDE_PLUGIN_ROOT}/…` path.

# Explain a paper as a video

Arguments: `$ARGUMENTS`. The first is the paper source. The optional second is
the project directory (default: `./explainers/<short-slug>`).

The CLI is `"${CLAUDE_PLUGIN_ROOT}/scripts/explainer"` (called `explainer` below). Run all steps from the user's
working directory. Run end to end to a watchable draft without stopping; the user gives notes
after watching.

**Other agent harnesses (Codex, Gemini CLI, Cursor, Copilot, OpenCode…).** The pipeline below
delegates to named agents (`paper-analyst`, `storyteller`, `scene-coder`…). If your harness
can't spawn a subagent by that name:
- spawn a generic subagent and tell it to read `<root>/agents/<name>.md` and act as that agent; or
- if there are no subagents at all, do the role yourself: read `<root>/agents/<name>.md` and follow it.
Where the steps say "in parallel", run the scene batches one after another instead. Slower,
same result.

## 0. Toolchain

Run `explainer doctor`. If it reports MISSING items, show the fix commands and
ask before installing anything. If the TTS backend isn't kokoro, offer
`explainer doctor --get-voice` (about 340 MB download, free local voice). Drafts work
without it.

Subagents may be blocked from writing report files. When `paper-analyst` or
`storyteller` returns file content instead of writing it, save it yourself
(`analysis.md`, `storyboard.yaml`) before going on.

## 1. Fetch

```
explainer new <project>
explainer fetch <source> <project>
```

Tell the user the title and page count.

## 2. Analyze

Delegate to the `paper-analyst` agent with the project path. When it returns,
give the user its five-line summary.

## 3. Story

Delegate to the `storyteller` agent. Then tell the user, in a few lines, the
hook (first scene's narration), the scene list and the estimated duration, **as
information, not a question**, and go straight on to building. The person
usually doesn't know the paper (that's why they want the video), so asking
them to approve a story they can't judge is friction. Feedback comes after
they watch the draft.

Only stop for approval if the user asked to review the story first (e.g.
"let me see the script before you animate").

### 3b. Intuition pass (before any animation)

Text is cheap and renders are expensive, so fix understanding now:
1. Run `explainer lint-story <project>`. It shows the jargon curve, grounding and
   new terms per scene.
2. Delegate to the `intuition-critic` agent. It reads the script as a newcomer and
   marks each beat clear, fuzzy or lost, with rewrites.
3. If its verdict is `revise`, send its report to the `storyteller` to apply,
   then re-run lint-story. Do at most one revision round, then go on.

## 4. Shared kit (before parallel coding)

Parallel scene coders can't see each other's work, so recurring props drift
(four different-looking bowls, three kinds of record card). Before fanning out,
run **one** `scene-coder` with this job: read storyboard.yaml, list every
visual object that appears in more than one scene (props, cards, timelines,
labels, charts in the paper's style), and implement them in
`<project>/scenes/kit.py` as functions or classes, plus a short docstring
catalogue at the top. It renders a one-scene gallery (`scenes/s00_kit.py`,
not listed in the storyboard) and checks the sheet. Scene coders must import
from `kit` and only add to it by proposing changes in their report.

The kit coder also writes the **stage plan and handoffs**:
- `HOME_*` constants: the fixed position and size of every recurring object.
- `scenes/handoffs.py`: one function per scene boundary (`end_of_<scene_id>()`)
  that builds the exact frame where that scene ends and the next one begins,
  from the storyboard's bridging objects. Scene N must end by matching it, and
  scene N+1 must start from it. Without this, parallel coders guess each
  other's frames and the cuts jump.
- Boundaries the story treats as a fresh start get `cut: hard` on the scene in
  storyboard.yaml.

## 5. Build scenes

Group scenes into 3 or 4 batches of related scenes and run one `scene-coder`
agent per batch **in parallel** (a single message with multiple agent calls).
Give each its project path and scene ids, and tell it to import shared props
from `scenes/kit.py` and not edit it. Scenes are independent files, so there
are no conflicts.

When they return, collect the component ideas they proposed. If two or more
agents proposed the same pattern, mention it to the user as a runtime improvement.

## 6. Fresh-eyes review

Run `explainer render <project> -q l --sheet` for all scenes, then delegate
to the `visual-critic` agent for all scenes. Send scenes marked "needs another
pass" back to a scene-coder with the critic's notes (in parallel again).
Stop after two review rounds even if polish items remain.

Stitch a draft so the user can watch it: `explainer stitch <project> -q l`,
then run the QA gate (below) at `-q l` before handing it over.
Give them the path to `out/<slug>.mp4`, and ask for notes. Point out that they
can say things like "scene 4 is too fast" or "use a different analogy in the
hook", which go to the `revise` skill.

## 7. Final render

After the user is happy:
```
explainer blender <project> <blender scene ids...> -q h   # only if any scene has engine: blender
explainer render <project> -q h
explainer stitch <project> -q h            # soft subtitles
explainer stitch <project> -q h --burn-subs  # optional: burned-in captions
```
Then the **QA gate**: delegate to the `video-qa` agent (project path and
quality). Never hand a video to the user while `explainer qa` FAILs or the
agent says `blocked`. Fix the blockers it names (re-render those scenes,
re-stitch) and re-run QA, at most two rounds. Before re-stitching, warn the
user if the old video is open in a player. The stitcher swaps the file
atomically, but an already-open player keeps showing the old copy.

Report the final path, the duration, and the subtitle file. Suggest a YouTube
description built from analysis.md: title, paper link, and a chapter list
using each scene's start time (sum the durations from ffprobe).
