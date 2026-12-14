"""`explainer` command line: the single entry point skills and agents call.

    explainer doctor                       check toolchain, offer fixes
    explainer new <project_dir>            scaffold a project folder
    explainer fetch <arxiv|pdf> <project>  download + extract the paper
    explainer render <project> [scene_id ...] [-q l|m|h] [--sheet]
    explainer sheet <mp4>                  keyframe contact sheet
    explainer stitch <project> [-q h]      concatenate scenes + subtitles
    explainer qa <project> [-q h]          mechanical QA of the final video
    explainer lint-story <project>         jargon drift / grounding check of storyboard.yaml
    explainer blender <project> <scene> [-q l|h] [--frames a-b]
                                           render a scene's Blender 3D footage
    explainer voices                       list TTS voices
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

QUALITY_DIR = {"l": "480p15", "m": "720p30", "h": "1080p60", "k": "2160p60"}

SCENE_TEMPLATE = '''from manim import *
from explainer_kit import *


class {cls}(NarratedScene):
    def construct(self):
{body}
'''


def _ok(msg: str) -> None:
    print(f"  ok    {msg}")


def _bad(msg: str, fix: str) -> None:
    print(f"  MISSING {msg}\n          fix: {fix}")


def doctor(_: argparse.Namespace) -> int:
    print("paper-explainer doctor")
    problems = 0
    for tool, fix in [
        ("ffmpeg", "brew install ffmpeg   (Linux: apt install ffmpeg)"),
        ("ffprobe", "comes with ffmpeg"),
    ]:
        if shutil.which(tool):
            _ok(tool)
        else:
            _bad(tool, fix)
            problems += 1
    try:
        import manim  # noqa: F401

        _ok(f"manim {manim.__version__}")
    except Exception as ex:  # pycairo / pango build failures land here
        _bad(f"manim ({ex})", "macOS: brew install pkg-config cairo pango; Linux: apt install libcairo2-dev libpango1.0-dev pkg-config")
        problems += 1
    from . import tts

    be = tts.backend()
    if be == "kokoro":
        _ok("TTS: kokoro (local neural voice)")
    else:
        print(f"  note  TTS backend is '{be}'. For a natural voice run: explainer doctor --get-voice")
    if shutil.which("latex"):
        _ok("latex (optional; MathTex available)")
    else:
        print("  note  no LaTeX: equations use explainer_kit.eq (matplotlib mathtext). That's fine.")
    print("ready." if problems == 0 else f"{problems} problem(s).")
    return 1 if problems else 0


def get_voice(_: argparse.Namespace) -> int:
    from . import tts
    import urllib.request

    tts.KOKORO_DIR.mkdir(parents=True, exist_ok=True)
    base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        dst = tts.KOKORO_DIR / f
        if dst.exists():
            _ok(f"{f} present")
            continue
        print(f"  downloading {f} (~{'310' if f.endswith('onnx') else '27'} MB)...")
        urllib.request.urlretrieve(base + f, dst)
    _ok(f"kokoro models in {tts.KOKORO_DIR}")
    return 0


def voices(_: argparse.Namespace) -> int:
    from . import tts

    if tts.backend() != "kokoro":
        print("kokoro not installed; run: explainer doctor --get-voice")
        return 1
    print("\n".join(sorted(tts._kokoro().get_voices())))
    return 0


def new(a: argparse.Namespace) -> int:
    p = Path(a.project)
    (p / "scenes").mkdir(parents=True, exist_ok=True)
    (p / "out").mkdir(exist_ok=True)
    gi = p / ".gitignore"
    if not gi.exists():
        gi.write_text("media/\n__pycache__/\n")
    print(p.resolve())
    return 0


def fetch(a: argparse.Namespace) -> int:
    from .fetch import main as fetch_main

    sys.argv = ["fetch", a.source, a.project]
    fetch_main()
    return 0


def _scenes(project: Path, ids: list[str]) -> list[dict]:
    sb = yaml.safe_load((project / "storyboard.yaml").read_text())
    scenes = sb["scenes"]
    if not ids:
        return scenes
    by_id = {s["id"]: s for s in scenes}
    missing = [i for i in ids if i not in by_id]
    if missing:
        raise SystemExit(f"unknown scene id(s): {missing}; have {list(by_id)}")
    return [by_id[i] for i in ids]


def scaffold(a: argparse.Namespace) -> int:
    """Create missing scene files from storyboard.yaml with one stub per beat."""
    project = Path(a.project)
    for s in _scenes(project, a.scenes):
        f = project / s["file"]
        if f.exists():
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        lines = []
        for i, b in enumerate(s.get("beats", []), 1):
            lines.append(f"        # {i}. {b.get('visual', '')}")
            lines.append("        with self.beat() as b:")
            lines.append("            pass")
            lines.append("")
        f.write_text(SCENE_TEMPLATE.format(cls=s["class"], body="\n".join(lines) or "        pass"))
        print(f"created {f}")
    return 0


def _render_one(project: Path, s: dict, q: str, sheet: bool) -> tuple[str, int, str]:
    cmd = [sys.executable, "-m", "manim", f"-q{q}", "--media_dir", "media", s["file"], s["class"]]
    env = {**os.environ, "COLUMNS": "200"}  # wide tracebacks instead of a boxed, truncated one
    r = subprocess.run(cmd, cwd=project, capture_output=True, text=True, env=env)
    log = project / "media" / "logs" / f"{s['id']}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(r.stdout + r.stderr)
    lines = [l.strip(" │") for l in (r.stdout + r.stderr).splitlines()]
    errs = [l for l in lines if re.search(r"(Error|Exception)\b.*:", l) or l.lstrip().startswith("❱")]
    tail = "\n    ".join(errs[-6:]) + f"\n    full log: {log.relative_to(project)}"
    mp4 = project / "media" / "videos" / Path(s["file"]).stem / QUALITY_DIR[q] / f"{s['class']}.mp4"
    msg = ""
    if r.returncode == 0 and mp4.exists():
        msg = str(mp4.relative_to(project))
        warn = _audio_check(mp4)
        if warn:
            msg += f"\n    WARNING {warn}"
        if sheet:
            from .keyframes import sheet as make_sheet

            msg += "\n    sheet: " + str(make_sheet(mp4, mp4.with_suffix(".sheet.png")).relative_to(project))
    else:
        msg = tail
    return s["id"], r.returncode, msg


def _audio_check(mp4: Path) -> str:
    """Narration must cover the scene: compare speech beats with the audio track."""
    import json as _json

    beats = mp4.with_suffix(".beats.json")
    if not beats.exists():
        return ""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                        "stream=duration", "-of", "csv=p=0", str(mp4)], capture_output=True, text=True)
    try:
        audio = float(r.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        return "no audio track"
    last_speech = max(b["speech_end"] for b in _json.loads(beats.read_text()))
    if audio + 0.5 < last_speech:
        return f"audio ends at {audio:.1f}s but narration runs to {last_speech:.1f}s (narration dropped)"
    return ""


def render(a: argparse.Namespace) -> int:
    project = Path(a.project).resolve()
    scenes = _scenes(project, a.scenes)
    jobs = a.jobs or min(4, os.cpu_count() or 2)
    failed = 0
    with ThreadPoolExecutor(jobs) as ex:
        for sid, rc, msg in ex.map(lambda s: _render_one(project, s, a.quality, a.sheet), scenes):
            print(f"[{'ok' if rc == 0 else 'FAIL'}] {sid}: {msg}")
            failed += rc != 0
    return 1 if failed else 0


def sheet_cmd(a: argparse.Namespace) -> int:
    from .keyframes import sheet

    mp4 = Path(a.mp4)
    print(sheet(mp4, mp4.with_suffix(".sheet.png"), a.per_beat))
    return 0


def stitch_cmd(a: argparse.Namespace) -> int:
    from .stitch import stitch, _duration

    f = stitch(Path(a.project), a.quality, burn_subs=a.burn_subs)
    print(f, f"{_duration(f):.1f}s")
    return 0


def blender_cmd(a: argparse.Namespace) -> int:
    from . import blender as bl

    p = Path(a.project)
    for sid in a.scenes:
        bl.render(p, sid, a.quality, a.frames)
        print("sheet:", bl.preview(p, sid, a.quality))
    return 0


def lint_story_cmd(a: argparse.Namespace) -> int:
    from .lint_story import main_cli

    return main_cli(Path(a.project))


def qa_cmd(a: argparse.Namespace) -> int:
    from .qa import main_cli

    return main_cli(Path(a.project), a.quality)


def main() -> None:
    ap = argparse.ArgumentParser(prog="explainer")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("doctor")
    d.add_argument("--get-voice", action="store_true", help="download the Kokoro voice model")
    d.set_defaults(fn=lambda a: get_voice(a) if a.get_voice else doctor(a))

    sub.add_parser("voices").set_defaults(fn=voices)

    n = sub.add_parser("new")
    n.add_argument("project")
    n.set_defaults(fn=new)

    f = sub.add_parser("fetch")
    f.add_argument("source")
    f.add_argument("project")
    f.set_defaults(fn=fetch)

    sc = sub.add_parser("scaffold")
    sc.add_argument("project")
    sc.add_argument("scenes", nargs="*")
    sc.set_defaults(fn=scaffold)

    r = sub.add_parser("render")
    r.add_argument("project")
    r.add_argument("scenes", nargs="*", help="scene ids (default: all)")
    r.add_argument("-q", "--quality", default="l", choices=list(QUALITY_DIR))
    r.add_argument("--sheet", action="store_true", help="also build keyframe contact sheets")
    r.add_argument("-j", "--jobs", type=int, default=0)
    r.set_defaults(fn=render)

    s = sub.add_parser("sheet")
    s.add_argument("mp4")
    s.add_argument("--per-beat", type=int, default=2)
    s.set_defaults(fn=sheet_cmd)

    st = sub.add_parser("stitch")
    st.add_argument("project")
    st.add_argument("-q", "--quality", default="h", choices=list(QUALITY_DIR))
    st.add_argument("--burn-subs", action="store_true", help="also burn the .srt in with ffmpeg (needs libass)")
    st.set_defaults(fn=stitch_cmd)

    bl = sub.add_parser("blender", help="render Blender 3D footage for engine: blender scenes")
    bl.add_argument("project")
    bl.add_argument("scenes", nargs="+")
    bl.add_argument("-q", "--quality", default="l", choices=["l", "m", "h", "k"])
    bl.add_argument("--frames", help="frame range a-b, for quick tests")
    bl.set_defaults(fn=blender_cmd)

    ls = sub.add_parser("lint-story", help="check storyboard.yaml for jargon drift and grounding")
    ls.add_argument("project")
    ls.set_defaults(fn=lint_story_cmd)

    q = sub.add_parser("qa", help="check the stitched video: audio, sync, dead air, subtitles")
    q.add_argument("project")
    q.add_argument("-q", "--quality", default="h", choices=list(QUALITY_DIR))
    q.set_defaults(fn=qa_cmd)

    a = ap.parse_args()
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()
