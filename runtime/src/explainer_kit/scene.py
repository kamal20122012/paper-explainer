"""NarratedScene: animation timed to narration, beat by beat.

Narration lives in the project's storyboard.yaml, not in scene code. A scene
looks up its own entry by class name and walks through its beats:

    class Hook(NarratedScene):
        def construct(self):
            with self.beat() as b:              # beat 1 of this scene
                self.play(Write(title), run_time=b.duration * 0.6)
            with self.beat() as b:              # beat 2 ...
                ...

Entering a beat synthesizes (or loads cached) speech and starts it at the
current time. Leaving the beat waits out whatever is left of the audio, so the
visuals never run ahead of the voice. Animations may run longer than the audio;
the next beat simply starts later.

`self.beat("literal text")` also works for scenes without a storyboard.

Every beat is written to a sidecar .srt (subtitles) and .beats.json (used by
the keyframe contact sheet to sample the meaningful moments).

Camera: scenes have a real moving camera (`self.camera.frame`). Use
`self.focus(mob)` / `self.unfocus()` for zooms and pans; captions stay pinned
to the screen.

Transitions: `self.clear_stage(*keep)` fades everything except what you carry
into the next idea (and moves carried objects if you pass targets).

Layout check: at the end of every beat the scene looks for text that overlaps
other text, runs off the visible frame, or sits under the captions, and
reports it (`.layout.json` next to the movie, and a WARN line).
"""

from __future__ import annotations

import json
import os
import sys
import textwrap
from contextlib import contextmanager
from pathlib import Path

import yaml
from manim import (DOWN, AnimationGroup, FadeOut, ImageMobject, MarkupText, MovingCameraScene,
                   Paragraph, RoundedRectangle, Text, VGroup, config, smooth)

from . import theme, tts


class Beat:
    def __init__(self, text: str, clip: tts.Clip, start: float, visual: str = ""):
        self.text = text
        self.clip = clip
        self.start = start
        self.visual = visual

    @property
    def duration(self) -> float:
        return self.clip.duration


def _find_storyboard(module_file: str | None) -> Path | None:
    if not module_file:
        return None
    for d in Path(module_file).resolve().parents:
        p = d / "storyboard.yaml"
        if p.exists():
            return p
    return None


class NarratedScene(MovingCameraScene):
    voice: str | None = None
    speed: float = tts.DEFAULT_SPEED
    beat_pad: float = 0.35  # breathing room after each sentence
    # In-frame captions: each beat's narration at the bottom of the frame.
    # Turn off per scene (captions = False) or globally (PAPER_EXPLAINER_CAPTIONS=0).
    captions: bool = os.environ.get("PAPER_EXPLAINER_CAPTIONS", "1") != "0"
    caption_chars: int = 78  # wrap width

    def setup(self):
        # Manim caches Text as SVGs in a shared media/texts dir and writes/deletes a
        # sibling `<hash>_.svg` while loading; scenes rendered in parallel race on
        # identical strings. A per-scene text dir keeps caching without the race.
        config.text_dir = str(Path(config.media_dir) / "texts" / type(self).__name__)
        Path(config.text_dir).mkdir(parents=True, exist_ok=True)
        self.camera.background_color = theme.BG
        self._beats: list[dict] = []
        self._script: list[dict] = []
        self._cursor = 0
        self._layout: list[dict] = []
        self.storyboard: dict = {}
        self.colors: dict = {}
        sb = _find_storyboard(getattr(sys.modules.get(type(self).__module__), "__file__", None))
        if sb:
            self.storyboard = yaml.safe_load(sb.read_text()) or {}
            for s in self.storyboard.get("scenes", []):
                if s.get("class") == type(self).__name__:
                    self._script = s.get("beats", [])
            self.colors = {k: getattr(theme, v, v) for k, v in (self.storyboard.get("colors") or {}).items()}
            if self.voice is None:
                self.voice = self.storyboard.get("voice")
        self.voice = self.voice or tts.DEFAULT_VOICE

    @property
    def now(self) -> float:
        return self.renderer.time

    def color(self, concept: str):
        """Color assigned to a concept in storyboard.yaml (falls back to INK)."""
        return self.colors.get(concept, theme.INK)

    @contextmanager
    def beat(self, text: str | int | None = None, spoken: str | None = None, pad: float | None = None):
        """Narrate one beat while the body runs.

        text=None   next beat from storyboard.yaml
        text=int    that beat index (0-based) from storyboard.yaml
        text=str    literal narration
        spoken      what the voice says, if it should differ from the subtitle
        """
        visual = ""
        if text is None or isinstance(text, int):
            idx = self._cursor if text is None else text
            if idx >= len(self._script):
                raise IndexError(
                    f"{type(self).__name__}: beat {idx + 1} requested but storyboard has {len(self._script)}"
                )
            entry = self._script[idx]
            text, spoken, visual = entry["say"], spoken or entry.get("spoken"), entry.get("visual", "")
            self._cursor = idx + 1
        clip = tts.synth(spoken or text, voice=self.voice, speed=self.speed)
        start = self.now
        if clip.path is not None:
            self._add_narration(str(clip.path))
        b = Beat(text, clip, start, visual)
        cap = self._caption(text) if self.captions else None
        if cap is not None:
            self.add_foreground_mobject(cap)
        yield b
        remaining = clip.duration + (self.beat_pad if pad is None else pad) - (self.now - start)
        if remaining > 1 / config.frame_rate:
            self.wait(remaining)
        self._check_layout(len(self._beats) + 1, text, cap)
        if cap is not None:
            self.remove_foreground_mobject(cap)
            self.remove(cap)
        self._beats.append(
            {"start": round(start, 3), "end": round(self.now, 3),
             "speech_end": round(start + clip.duration, 3), "text": text}
        )

    def _caption(self, text: str):
        lines = textwrap.wrap(text, self.caption_chars) or [text]
        t = Text("\n".join(lines), font=theme.FONT, font_size=22, color=theme.INK, line_spacing=0.9)
        if t.width > config.frame_width - 1.0:
            t.scale_to_fit_width(config.frame_width - 1.0)
        box = RoundedRectangle(corner_radius=0.12, width=t.width + 0.5, height=t.height + 0.3,
                               stroke_width=0, fill_color="#000000", fill_opacity=0.72)
        cap = VGroup(box, t.move_to(box)).to_edge(DOWN, buff=0.15)
        cap.set_z_index(10_000)
        cap._is_caption = True
        # Pin to the screen, not the world: follow the camera frame when it zooms or pans.
        frame = self.camera.frame
        home = cap.get_center().copy()
        base_w = config.frame_width

        def pin(m):
            k = frame.width / base_w
            m.set(width=cap_w * k)
            m.move_to(frame.get_center() + home * k)

        cap_w = cap.width
        cap.add_updater(pin)
        pin(cap)
        return cap

    # ---- camera -----------------------------------------------------------------
    def focus(self, mob, zoom: float | None = None, margin: float = 1.4, run_time: float = 1.2, **kw):
        """Animate the camera onto `mob`. zoom=2 means 2x closer; default fits mob with margin.

        Use: self.play(self.focus(grid[42], zoom=3)); later self.play(self.unfocus()).
        """
        frame = self.camera.frame
        if zoom is None:
            w = max(mob.width * margin, mob.height * margin * config.frame_width / config.frame_height)
        else:
            w = config.frame_width / zoom
        return frame.animate(run_time=run_time, rate_func=kw.pop("rate_func", smooth), **kw).set(width=w).move_to(mob)

    def pin(self, mob, screen_pos=None):
        """Keep `mob` fixed on screen (size and position) while the camera moves.

        For readouts, tags and legends that belong to the viewer, not the world.
        screen_pos is where it sits in default-frame coordinates (default: where it is now,
        relative to the current frame). Returns mob; undo with mob.clear_updaters().
        """
        import numpy as np

        frame = self.camera.frame
        k0 = frame.width / config.frame_width
        home = (np.array(screen_pos, dtype=float) if screen_pos is not None
                else (mob.get_center() - frame.get_center()) / k0)
        w0 = mob.width / k0 if screen_pos is None else mob.width

        def upd(m):
            k = frame.width / config.frame_width
            if m.width > 0:
                m.scale(w0 * k / m.width)
            m.move_to(frame.get_center() + home * k)

        mob.add_updater(upd)
        upd(mob)
        return mob

    def unfocus(self, run_time: float = 1.2, **kw):
        """Animate the camera back to the full default frame."""
        return self.camera.frame.animate(run_time=run_time, **kw).set(width=config.frame_width).move_to([0, 0, 0])

    # ---- transitions ------------------------------------------------------------
    def clear_stage(self, *keep, targets: dict | None = None, run_time: float = 0.8, shift=None):
        """Fade out everything except `keep` (the objects carried into the next idea).

        targets={mob: mob.generate_target()-style Mobject or callable} moves carried
        objects at the same time, e.g. targets={grid: lambda m: m.animate.scale(0.5).to_corner(UL)}.
        Returns an AnimationGroup; play it: self.play(self.clear_stage(grid)).
        """
        keep_ids = set()
        for k in keep:
            keep_ids |= {id(x) for x in k.get_family()}
        gone = [m for m in self.mobjects
                if id(m) not in keep_ids and not getattr(m, "_is_caption", False)
                and m is not self.camera.frame]
        anims = [FadeOut(m, shift=shift) if shift is not None else FadeOut(m) for m in gone]
        for m, t in (targets or {}).items():
            anims.append(t(m) if callable(t) else m.animate.become(t))
        return AnimationGroup(*anims, run_time=run_time)

    # ---- layout check -----------------------------------------------------------
    def _visible_texts(self):
        out = []
        for m in self.mobjects:
            if getattr(m, "_is_caption", False):
                continue
            for x in m.get_family():
                if isinstance(x, (Text, MarkupText, Paragraph)) and not getattr(x, "_layout_ok", False):
                    try:
                        op = max(x.get_fill_opacity(), x.get_stroke_opacity())
                    except Exception:
                        op = 1.0
                    if op > 0.15 and x.width > 0.05 and len(x.submobjects) > 0:
                        out.append(x)
        return out

    def _check_layout(self, beat_no: int, text: str, cap) -> None:
        """Record text collisions, clipping and caption overlap at the end of a beat."""
        try:
            frame = self.camera.frame
            fx0, fx1 = frame.get_left()[0], frame.get_right()[0]
            fy0, fy1 = frame.get_bottom()[1], frame.get_top()[1]
            cap_top = cap.get_top()[1] if cap is not None else None
            texts = self._visible_texts()
            boxes = [(t, t.get_left()[0], t.get_right()[0], t.get_bottom()[1], t.get_top()[1]) for t in texts]
            issues = []

            def name(t):
                s = getattr(t, "text", "") or getattr(t, "original_text", "")
                return (s[:28] + "…") if len(s) > 28 else s

            for t, x0, x1, y0, y1 in boxes:
                inside_x = x1 > fx0 and x0 < fx1
                inside_y = y1 > fy0 and y0 < fy1
                if inside_x and inside_y and (x0 < fx0 - 0.02 or x1 > fx1 + 0.02 or y0 < fy0 - 0.02 or y1 > fy1 + 0.02):
                    issues.append(f"clipped by frame edge: '{name(t)}'")
                elif cap_top is not None and inside_x and y0 < cap_top - 0.05 and y1 > fy0 and \
                        (y1 - max(y0, fy0)) > 0.4 * (y1 - y0):
                    issues.append(f"under the captions: '{name(t)}'")
            for i in range(len(boxes)):
                a, ax0, ax1, ay0, ay1 = boxes[i]
                for j in range(i + 1, len(boxes)):
                    b, bx0, bx1, by0, by1 = boxes[j]
                    w = min(ax1, bx1) - max(ax0, bx0)
                    h = min(ay1, by1) - max(ay0, by0)
                    if w <= 0 or h <= 0:
                        continue
                    small = min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))
                    if small > 0 and w * h > 0.2 * small:
                        issues.append(f"text overlaps text: '{name(a)}' / '{name(b)}'")
            if issues:
                self._layout.append({"beat": beat_no, "t": round(self.now, 2), "say": text[:60],
                                     "issues": sorted(set(issues))})
        except Exception as e:  # never let the check break a render
            self._layout.append({"beat": beat_no, "issues": [f"layout check error: {e}"]})

    def _add_narration(self, path: str) -> None:
        """add_sound that survives Manim's cache.

        Manim drops add_sound() while `renderer.skip_animations` is set, and its
        renderer leaves that flag on after replaying a *cached* animation until
        the next play() resets it. A beat that starts right after a cached
        animation would silently lose its narration (seen as long silent gaps
        in re-rendered scenes). Use the renderer's original skip status instead,
        which is only true when the user really asked to skip (e.g. -s, -n).
        """
        r = self.renderer
        current = r.skip_animations
        r.skip_animations = getattr(r, "_original_skipping_status", current)
        try:
            self.add_sound(path)
        finally:
            r.skip_animations = current

    def tear_down(self):
        super().tear_down()
        if self._script and self._cursor < len(self._script):
            print(f"WARNING {type(self).__name__}: used {self._cursor}/{len(self._script)} storyboard beats")
        if not self._beats:
            return
        try:
            movie = Path(self.renderer.file_writer.movie_file_path)
        except Exception:
            return
        movie.parent.mkdir(parents=True, exist_ok=True)
        movie.with_suffix(".beats.json").write_text(json.dumps(self._beats, indent=2))
        movie.with_suffix(".layout.json").write_text(json.dumps(self._layout, indent=2))
        for e in self._layout:
            for i in e["issues"]:
                print(f"WARNING layout {type(self).__name__} b{e['beat']}: {i}")
        movie.with_suffix(".srt").write_text(_srt(self._beats))


def _ts(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def _srt(beats: list[dict]) -> str:
    return "\n".join(
        f"{i}\n{_ts(b['start'])} --> {_ts(b['speech_end'])}\n{b['text']}\n" for i, b in enumerate(beats, 1)
    )
