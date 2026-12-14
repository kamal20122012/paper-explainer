"""Mechanical QA of a finished video: what a viewer would notice before content.

    explainer qa <project> [-q h]

Checks the stitched out/<slug>.mp4 against the storyboard and each scene's
beats.json, and prints PASS/FAIL lines plus a JSON report (out/<slug>.qa.json):

  - streams: video + audio present, audio length matches video
  - audio continuity: no holes in audio timestamps (players stutter on them)
  - narration coverage: every beat is audible during its speech window
    (catches narration silently dropped by the renderer)
  - sync: speech actually starts within 0.3 s of each beat's start
  - dead air: no stretch longer than MAX_DEAD_AIR without speech
  - loudness: integrated level in a sane range, no clipping
  - subtitles: .srt exists and covers every beat
  - cuts (WARN): each scene boundary carries something across: the "ink"
    (non-background pixels) of the last and first frames must overlap
    (IoU >= CUT_MIN_IOU), unless the storyboard marks the scene `cut: hard`.
    Writes out/<slug>.cuts.png (every boundary side by side) for reviewers.
  - layout (WARN): text collisions / clipping / text under captions recorded
    by NarratedScene in each scene's .layout.json

Exit status 1 if anything FAILs, so the pipeline can gate on it.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
import yaml

from .stitch import QUALITY_DIR, _video_duration, find_render

MAX_DEAD_AIR = 6.0
CUT_MIN_IOU = 0.25
SR = 16000
WIN = SR // 20  # 50 ms


def _probe(path: Path, sel: str, entries: str) -> list[str]:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", sel, "-show_entries", entries,
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return [l for l in r.stdout.splitlines() if l.strip()]


def _levels(mp4: Path) -> np.ndarray:
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vn", "-ac", "1",
                        "-ar", str(SR), str(wav)], check=True)
        x, _ = sf.read(wav)
    n = len(x) // WIN
    rms = np.sqrt((x[: n * WIN].reshape(n, WIN) ** 2).mean(1) + 1e-12)
    return 20 * np.log10(rms), np.abs(x).max()


def qa(project: Path, quality: str = "h") -> dict:
    sb = yaml.safe_load((project / "storyboard.yaml").read_text())
    slug = sb.get("slug", project.name)
    final = project / "out" / f"{slug}.mp4"
    res: dict = {"file": str(final), "checks": [], "beats": []}

    def check(name, ok, detail="", warn=False):
        res["checks"].append({"check": name, "ok": bool(ok), "detail": detail, "warn": warn})

    if not final.exists():
        check("exists", False, f"{final} missing; run explainer stitch")
        return res

    v = _video_duration(final)
    a = _probe(final, "a", "stream=duration")
    check("audio stream", bool(a), "no audio track" if not a else "")
    if not a:
        return res
    ad = float(a[0])
    check("audio length", abs(ad - v) < 0.25, f"audio {ad:.2f}s vs video {v:.2f}s")

    pts = [float(p.strip(",")) for p in _probe(final, "a", "packet=pts_time")]
    holes = [(round(p, 2), round(q - p, 3)) for p, q in zip(pts, pts[1:]) if q - p > 0.1]
    check("audio continuity", not holes, f"{len(holes)} timestamp holes, first {holes[:3]}")

    db, peak = _levels(final)
    voiced = db > -40
    check("clipping", peak < 0.99, f"peak {peak:.3f}")
    loud = float(np.median(db[voiced])) if voiced.any() else -99
    check("loudness", -32 < loud < -8, f"median speech level {loud:.1f} dBFS")

    # Narration coverage + sync, per beat.
    t0, bad_cov, bad_sync, speech = 0.0, [], [], np.zeros_like(voiced)
    for s in sb["scenes"]:
        mp4 = find_render(project, s["file"], s["class"], quality)
        bj = mp4.with_suffix(".beats.json")
        beats = json.loads(bj.read_text()) if bj.exists() else []
        for i, b in enumerate(beats):
            a_i, e_i = int((t0 + b["start"]) / 0.05), int((t0 + b["speech_end"]) / 0.05)
            seg = voiced[a_i:e_i]
            speech[a_i:e_i] = True
            cov = float(seg.mean()) if len(seg) else 0.0
            onset = next((k for k, x in enumerate(voiced[a_i: a_i + 40]) if x), None)
            lag = onset * 0.05 if onset is not None else None
            tag = f"{s['id']} b{i + 1} @{int((t0 + b['start']) // 60)}:{(t0 + b['start']) % 60:05.2f}"
            res["beats"].append({"beat": tag, "coverage": round(cov, 2), "onset_lag": lag})
            if cov < 0.55:
                bad_cov.append(f"{tag} ({cov:.0%} audible)")
            if lag is None or lag > 0.3:
                bad_sync.append(f"{tag} (no speech within 2 s)" if lag is None
                                else f"{tag} (speech starts {lag:.2f}s late)")
        t0 += _video_duration(mp4)
    check("narration coverage", not bad_cov, "; ".join(bad_cov[:8]))
    check("sync", not bad_sync, "; ".join(bad_sync[:8]))

    # Dead air: long stretches where no beat is speaking.
    run, longest, at = 0, 0, 0
    for k, x in enumerate(speech):
        run = 0 if x else run + 1
        if run > longest:
            longest, at = run, k
    check("dead air", longest * 0.05 <= MAX_DEAD_AIR,
          f"longest gap without narration {longest * 0.05:.1f}s ending at {at * 0.05:.1f}s")

    # Cuts and layout (warnings: taste, not breakage).
    mp4s = [find_render(project, s["file"], s["class"], quality) for s in sb["scenes"]]
    cuts, hard = _cuts(sb, mp4s, final.with_suffix(".cuts.png"))
    res["cuts"] = cuts
    check("cuts", not hard, ("hard cuts (nothing carried across): " + ", ".join(hard)) if hard
          else f"{len(cuts)} boundaries carry something across", warn=True)
    lay = []
    for s, mp4 in zip(sb["scenes"], mp4s):
        lj = mp4.with_suffix(".layout.json")
        for e in (json.loads(lj.read_text()) if lj.exists() else []):
            lay += [f"{s['id']} b{e['beat']}: {i}" for i in e["issues"]]
    res["layout"] = lay
    check("layout", not lay, "; ".join(lay[:8]) + (f" (+{len(lay) - 8} more)" if len(lay) > 8 else ""), warn=True)

    srt = final.with_suffix(".srt")
    n_cues = srt.read_text().count("-->") if srt.exists() else 0
    check("subtitles", n_cues >= len(res["beats"]), f"{n_cues} cues for {len(res['beats'])} beats")
    return res


def _gray(mp4: Path, t: float, w: int, h: int) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(mp4),
                          "-frames:v", "1", "-vf", f"scale={w}:{h},format=rgb24", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3) if len(raw) == w * h * 3 else np.zeros((h, w, 3), np.uint8)


def _cuts(sb: dict, mp4s: list[Path], sheet: Path) -> tuple[list[dict], list[str]]:
    """Ink-overlap score for each scene boundary, plus a side-by-side sheet."""
    out, hard, tiles = [], [], []
    scenes = sb["scenes"]
    for i in range(len(mp4s) - 1):
        a = _gray(mp4s[i], _video_duration(mp4s[i]) - 0.1, 320, 180)
        b = _gray(mp4s[i + 1], 0.0, 320, 180)
        ia, ib = a[::3, ::3].mean(2) > 51, b[::3, ::3].mean(2) > 51
        iou = float((ia & ib).sum() / max(1, (ia | ib).sum()))
        name = f"{scenes[i]['id']} -> {scenes[i + 1]['id']}"
        intended = scenes[i + 1].get("cut") == "hard"
        out.append({"cut": name, "ink_iou": round(iou, 2), "intended_hard": intended})
        if iou < CUT_MIN_IOU and not intended:
            hard.append(f"{name} ({iou:.2f})")
        tiles.append((name, iou, a, b))
    try:
        from PIL import Image, ImageDraw

        W, H, pad = 320, 180, 22
        img = Image.new("RGB", (2 * W + 30, len(tiles) * (H + pad) + 4), (40, 40, 40))
        d = ImageDraw.Draw(img)
        for k, (name, iou, a, b) in enumerate(tiles):
            y = k * (H + pad)
            col = (230, 90, 90) if iou < CUT_MIN_IOU else (200, 200, 200)
            d.text((6, y + 4), f"{name}   ink overlap {iou:.2f}", fill=col)
            img.paste(Image.fromarray(a), (0, y + pad))
            img.paste(Image.fromarray(b), (W + 30, y + pad))
            d.text((W + 8, y + pad + H // 2 - 6), "->", fill=col)
        sheet.parent.mkdir(parents=True, exist_ok=True)
        img.save(sheet)
    except Exception:
        pass
    return out, hard


def main_cli(project: Path, quality: str) -> int:
    r = qa(project, quality)
    for c in r["checks"]:
        tag = "PASS" if c["ok"] else ("WARN" if c.get("warn") else "FAIL")
        print(f"{tag}  {c['check']:<20} {c['detail']}")
    out = Path(r["file"]).with_suffix(".qa.json")
    if out.parent.exists():
        out.write_text(json.dumps(r, indent=1))
        print(f"report: {out}")
    return 0 if all(c["ok"] or c.get("warn") for c in r["checks"]) else 1
