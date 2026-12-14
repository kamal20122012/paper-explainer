"""Stitch rendered scenes into the final video.

    python -m explainer_kit.stitch <project_dir> [--quality l|m|h|k] [--burn-subs]

Reads <project>/storyboard.yaml for scene order (each scene has `file` and
`class`), finds each scene's rendered mp4 under <project>/media, concatenates
them, merges the per-scene .srt files with time offsets, and writes
<project>/out/<slug>.mp4 and .srt (subtitles also muxed as a soft track).
"""

from __future__ import annotations

import argparse
import re
import os
import subprocess
import tempfile
from pathlib import Path

import yaml

QUALITY_DIR = {"l": "480p15", "m": "720p30", "h": "1080p60", "k": "2160p60"}


def _duration(mp4: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def _video_duration(mp4: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
         "-of", "csv=p=0", str(mp4)], capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def _has_audio(mp4: Path) -> bool:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
         "-of", "csv=p=0", str(mp4)], capture_output=True, text=True,
    )
    return bool(r.stdout.strip())


def _parse_ts(s: str) -> float:
    h, m, rest = s.split(":")
    sec, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def _fmt_ts(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def _shift_srt(text: str, offset: float, start_index: int) -> tuple[list[str], int]:
    blocks, idx = [], start_index
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.splitlines()
        if len(lines) < 3:
            continue
        a, b = [x.strip() for x in lines[1].split("-->")]
        blocks.append(f"{idx}\n{_fmt_ts(_parse_ts(a) + offset)} --> {_fmt_ts(_parse_ts(b) + offset)}\n" + "\n".join(lines[2:]))
        idx += 1
    return blocks, idx


def find_render(project: Path, file: str, cls: str, quality: str) -> Path:
    stem = Path(file).stem
    p = project / "media" / "videos" / stem / QUALITY_DIR[quality] / f"{cls}.mp4"
    if not p.exists():
        raise SystemExit(f"missing render: {p}  (render scene {cls} at -q{quality} first)")
    return p


SUB_STYLE = ("FontName=Helvetica Neue,FontSize=15,PrimaryColour=&H00F0F0F0,"
             "BorderStyle=4,BackColour=&H99000000,Outline=0,Shadow=0,MarginV=14")


def stitch(project: Path, quality: str = "h", burn_subs: bool = False) -> Path:
    sb = yaml.safe_load((project / "storyboard.yaml").read_text())
    slug = sb.get("slug", project.name)
    clips = [find_render(project, s["file"], s["class"], quality) for s in sb["scenes"]]

    out_dir = project / "out"
    out_dir.mkdir(exist_ok=True)
    srt_blocks, idx, offset = [], 1, 0.0
    for c in clips:
        srt = c.with_suffix(".srt")
        if srt.exists():
            b, idx = _shift_srt(srt.read_text(), offset, idx)
            srt_blocks += b
        offset += _video_duration(c)
    srt_path = out_dir / f"{slug}.srt"
    srt_path.write_text("\n\n".join(srt_blocks) + "\n")

    # Write to a temp name and swap it in atomically: overwriting the mp4 in
    # place while a player (QuickTime) has it open makes the player read a mix
    # of old and new bytes, which sounds like audio randomly muting.
    dest = out_dir / f"{slug}.mp4"
    final = out_dir / f".{slug}.partial.mp4"
    with tempfile.TemporaryDirectory() as td:
        lst = Path(td) / "list.txt"
        lst.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
        video = Path(td) / "video.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
             "-map", "0:v", "-c:v", "copy", str(video)],
            check=True,
        )
        # One continuous soundtrack. Each scene's audio is a little shorter than
        # its video; concatenating the mp4s directly leaves holes in the audio
        # timestamps at every scene boundary, which players render as stutter,
        # glitches and drifting sync. Pad each scene to its exact video length
        # (silence if it has no audio) and join the PCM before encoding once.
        joined = Path(td) / "joined.mp4"
        ins, parts = [], []
        for i, c in enumerate(clips):
            ins += ["-i", str(c)]
            dur = _video_duration(c)
            if _has_audio(c):
                parts.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,"
                             f"apad=whole_dur={dur:.6f},atrim=0:{dur:.6f},asetpts=N/SR/TB[a{i}]")
            else:
                parts.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{dur:.6f},asetpts=N/SR/TB[a{i}]")
        graph = ";".join(parts) + ";" + "".join(f"[a{i}]" for i in range(len(clips))) \
            + f"concat=n={len(clips)}:v=0:a=1[a]"
        track = Path(td) / "track.m4a"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", graph,
                        "-map", "[a]", "-c:a", "aac", "-b:a", "192k", str(track)], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(track),
                        "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest", str(joined)], check=True)
        if burn_subs and "subtitles" not in subprocess.run(
                ["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout:
            print("note: this ffmpeg has no 'subtitles' filter (libass); writing a soft subtitle track instead. "
                  "Captions are already drawn in-frame by NarratedScene.")
            burn_subs = False
        if burn_subs:
            # Burned-in captions on a translucent box (readable over any frame),
            # plus the soft track so players can still toggle a clean copy.
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", str(joined), "-i", str(srt_path),
                 "-vf", f"subtitles={srt_path}:force_style='{SUB_STYLE}'",
                 "-map", "0:v", "-map", "0:a", "-map", "1", "-c:a", "copy", "-c:s", "mov_text",
                 "-crf", "18", str(final)],
                check=True,
            )
        else:
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", str(joined), "-i", str(srt_path),
                 "-map", "0", "-map", "1", "-c", "copy", "-c:s", "mov_text", str(final)],
                check=True,
            )
    os.replace(final, dest)
    return dest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project", type=Path)
    ap.add_argument("--quality", "-q", default="h", choices=list(QUALITY_DIR))
    ap.add_argument("--burn-subs", action="store_true")
    a = ap.parse_args()
    f = stitch(a.project, a.quality, burn_subs=a.burn_subs)
    print(f, f"{_duration(f):.1f}s")


if __name__ == "__main__":
    main()
