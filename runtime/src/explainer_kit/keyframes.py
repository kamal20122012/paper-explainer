"""Contact sheet of keyframes for visual review.

    python -m explainer_kit.keyframes path/to/Scene.mp4 [-o sheet.png] [--per-beat 2]

Grabs frames at meaningful moments: for every beat (from the sidecar
.beats.json) the midpoint and the settled end state. Without beats.json it
samples evenly. Each tile is labelled with beat number, timestamp, and the
start of the narration so a reviewer can check "does the picture match the
words?" as well as layout problems (overlap, clipping, clutter, contrast).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _duration(mp4: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def _grab(mp4: Path, t: float, dst: Path, width: int) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(t, 0):.3f}", "-i", str(mp4),
         "-frames:v", "1", "-vf", f"scale={width}:-1", str(dst)],
        check=True,
    )


def moments(mp4: Path, per_beat: int = 2) -> list[tuple[float, str]]:
    beats_file = mp4.with_suffix(".beats.json")
    dur = _duration(mp4)
    if beats_file.exists():
        beats = json.loads(beats_file.read_text())
        out = []
        for i, b in enumerate(beats, 1):
            s, e = b["start"], min(b["end"] - 0.05, dur - 0.15)
            pts = [e] if per_beat == 1 else [s + (e - s) * k / per_beat for k in range(1, per_beat)] + [e]
            for j, t in enumerate(pts):
                label = f"b{i}{'abcdefg'[j]} {t:5.1f}s  {b['text'][:60]}"
                out.append((t, label))
        return out
    n = 12
    return [(dur * (k + 0.5) / n, f"{dur * (k + 0.5) / n:5.1f}s") for k in range(n)]


def sheet(mp4: Path, out: Path, per_beat: int = 2, cols: int = 3, width: int = 640) -> Path:
    pts = moments(mp4, per_beat)
    with tempfile.TemporaryDirectory() as td:
        tiles = []
        for k, (t, _) in enumerate(pts):
            p = Path(td) / f"{k:03}.png"
            _grab(mp4, t, p, width)
            tiles.append(Image.open(p).convert("RGB"))
        if not tiles:
            raise SystemExit("no frames")
        tw, th = tiles[0].size
        lab = 26
        rows = (len(tiles) + cols - 1) // cols
        canvas = Image.new("RGB", (cols * tw, rows * (th + lab)), (40, 40, 40))
        draw = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 14)
        except OSError:
            font = ImageFont.load_default()
        for k, (img, (_, label)) in enumerate(zip(tiles, pts)):
            x, y = (k % cols) * tw, (k // cols) * (th + lab)
            canvas.paste(img, (x, y + lab))
            draw.text((x + 6, y + 5), label, fill=(230, 230, 230), font=font)
            draw.rectangle([x, y + lab, x + tw - 1, y + lab + th - 1], outline=(90, 90, 90))
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4", type=Path)
    ap.add_argument("-o", "--out", type=Path)
    ap.add_argument("--per-beat", type=int, default=2)
    ap.add_argument("--cols", type=int, default=3)
    a = ap.parse_args()
    out = a.out or a.mp4.with_suffix(".sheet.png")
    print(sheet(a.mp4, out, a.per_beat, a.cols))


if __name__ == "__main__":
    main()
