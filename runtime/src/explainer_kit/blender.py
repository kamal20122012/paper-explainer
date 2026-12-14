"""Blender shots: high-fidelity 3D footage under a narrated Manim scene.

A storyboard scene with `engine: blender` has two files:

    scenes/s05_landscape.py      the Manim scene (overlays, captions, voice)
    scenes/s05_landscape_3d.py   the Blender script (geometry, camera, lights)

`explainer blender <project> <scene_id> -q l|h` works out the beat timings
from the narration (the same TTS clips the Manim scene will use), writes
them to timing.json, and runs Blender headless:

    blender -b --factory-startup -P scenes/<stem>_3d.py -- --timing ... --out ...

The script imports `bkit` (on sys.path; see blender_kit/bkit.py) for timing
helpers, a theme-matched look and the render call. Frames go to
media/blender/<stem>/<quality>/f_00001.png. The Manim scene then plays them
with `Footage` (components.py) as a full-frame background and draws labels,
equations and captions on top.

Keep the Manim side's beats narration-bound (no beat longer than its speech
plus pad), or the footage and the voice drift apart. Footage holds its last
frame if the scene runs longer.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

import yaml

from . import tts

BKIT_DIR = Path(__file__).parent / "blender_kit"
# Draft / final settings: (width, height, fps, samples)
QUALITY = {"l": (854, 480, 15, 16), "m": (1280, 720, 30, 32), "h": (1920, 1080, 30, 64),
           "k": (3840, 2160, 30, 64)}
BEAT_PAD = 0.35  # must match NarratedScene.beat_pad


def find_blender() -> str | None:
    for c in (shutil.which("blender"), "/Applications/Blender.app/Contents/MacOS/Blender"):
        if c and Path(c).exists():
            return c
    return None


def scene_entry(project: Path, scene_id: str) -> dict:
    sb = yaml.safe_load((project / "storyboard.yaml").read_text())
    for s in sb["scenes"]:
        if s["id"] == scene_id or Path(s["file"]).stem == scene_id:
            return s | {"_voice": sb.get("voice") or tts.DEFAULT_VOICE}
    raise SystemExit(f"no scene {scene_id!r} in storyboard.yaml")


def timing(scene: dict) -> dict:
    t, beats = 0.0, []
    for b in scene.get("beats", []):
        clip = tts.synth(b.get("spoken") or b["say"], voice=scene["_voice"])
        d = clip.duration + float(b.get("pad", BEAT_PAD))
        beats.append({"start": round(t, 3), "end": round(t + d, 3),
                      "speech_end": round(t + clip.duration, 3),
                      "say": b["say"], "visual": b.get("visual", "")})
        t += d
    return {"id": scene["id"], "duration": round(t, 3), "beats": beats,
            "blender": scene.get("blender", {})}


def frames_dir(project: Path, stem: str, quality: str) -> Path:
    return project / "media" / "blender" / stem / quality


def render(project: Path, scene_id: str, quality: str = "l", frames: str | None = None) -> Path:
    project = project.resolve()
    s = scene_entry(project, scene_id)
    stem = Path(s["file"]).stem
    script = project / "scenes" / f"{stem}_3d.py"
    if not script.exists():
        raise SystemExit(f"missing Blender script {script}")
    blender = find_blender()
    if not blender:
        raise SystemExit("Blender not found. Install it (brew install --cask blender) and retry.")
    w, h, fps, samples = QUALITY[quality]
    out = frames_dir(project, stem, quality)
    if out.exists() and not frames:
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    tim = timing(s)
    tim.update({"width": w, "height": h, "fps": fps, "samples": samples, "quality": quality,
                "out": str(out), "project": str(project), "frames": frames})
    (out / "timing.json").write_text(json.dumps(tim, indent=1))
    log = out / "blender.log"
    t0 = time.time()
    with log.open("w") as fh:
        r = subprocess.run(
            [blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(script), "--",
             "--timing", str(out / "timing.json"), "--bkit", str(BKIT_DIR)],
            stdout=fh, stderr=subprocess.STDOUT, cwd=project,
        )
    n = len(list(out.glob("f_*.png")))
    if r.returncode != 0 or n == 0:
        tail = log.read_text().splitlines()[-25:]
        raise SystemExit("Blender render failed:\n" + "\n".join(tail) + f"\n(full log: {log})")
    print(f"{n} frames {w}x{h}@{fps} in {time.time() - t0:.0f}s -> {out.relative_to(project)}")
    return out


def preview(project: Path, scene_id: str, quality: str = "l") -> Path:
    """Contact sheet of ~12 frames, for the critic loop."""
    s = scene_entry(project, scene_id)
    out = frames_dir(project, Path(s["file"]).stem, quality)
    frames = sorted(out.glob("f_*.png"))
    if not frames:
        raise SystemExit("no frames; run explainer blender first")
    pick = [frames[round(i * (len(frames) - 1) / 11)] for i in range(12)]
    tmp = out / "_sheet"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    for i, f in enumerate(pick):
        shutil.copy(f, tmp / f"{i:02d}.png")
    sheet = out / "sheet.png"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-pattern_type", "glob", "-i", str(tmp / "*.png"),
                    "-vf", "scale=640:-1,tile=4x3:padding=4:color=0x333333", "-frames:v", "1", str(sheet)],
                   check=True)
    shutil.rmtree(tmp)
    return sheet
