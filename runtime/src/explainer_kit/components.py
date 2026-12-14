"""Reusable visual vocabulary for paper explainers.

Small, predictable building blocks that look consistent across scenes and
papers. Prefer these over ad-hoc shapes; extend here when a pattern repeats.
All sizes are in manim units (frame is 14.2 × 8 wide × tall).
"""

from __future__ import annotations

from manim import (
    DOWN, LEFT, RIGHT, UP, ORIGIN,
    Arrow, CurvedArrow, Line, Rectangle, RoundedRectangle, Square, Text, VGroup,
    interpolate_color, ImageMobject, config,
)

from . import theme


def label(text: str, size: int = theme.BODY, color=theme.INK, weight: str = "NORMAL", font: str = theme.FONT) -> Text:
    return Text(text, font_size=size, color=color, weight=weight, font=font)


class Token(VGroup):
    """A word in a soft rounded box. `.text` and `.box` are the parts."""

    def __init__(self, word: str, color=theme.INK, size: int = theme.BODY, boxed: bool = True, **kw):
        super().__init__(**kw)
        self.word = word
        self.text = label(word, size=size, color=color)
        self.box = RoundedRectangle(
            corner_radius=0.08,
            width=self.text.width + 0.24,
            height=max(self.text.height, label("Ag", size=size).height) + 0.22,
            stroke_width=1.5 if boxed else 0,
            stroke_color=theme.FAINT,
            fill_color=theme.BG,
            fill_opacity=0.0,
        ).move_to(self.text)
        self.add(self.box, self.text)

    def tint(self, color, fill_opacity: float = 0.18):
        """Return an animation-friendly self with text, border and soft fill in `color`."""
        self.text.set_color(color)
        self.box.set_stroke(color, width=2).set_fill(color, opacity=fill_opacity)
        return self

    def untint(self):
        """Back to the neutral look (undo tint)."""
        self.text.set_color(theme.INK)
        self.box.set_stroke(theme.FAINT, width=1.5).set_fill(opacity=0)
        return self


class Sentence(VGroup):
    """Row of Tokens. Index with sentence[i] or sentence.find('it')."""

    def __init__(self, words: str | list[str], size: int = theme.BODY, buff: float = 0.12,
                 max_width: float = 13.0, boxed: bool = True, **kw):
        if isinstance(words, str):
            words = words.split()
        super().__init__(*[Token(w, size=size, boxed=boxed) for w in words], **kw)
        self.arrange(RIGHT, buff=buff)
        if self.width > max_width:
            self.scale_to_fit_width(max_width)

    def find(self, word: str, nth: int = 0) -> Token:
        hits = [t for t in self if t.word.strip(".,!?'\"").lower() == word.lower()]
        return hits[nth]

    def index_of(self, word: str) -> int:
        return list(self).index(self.find(word))


class VectorCells(VGroup):
    """A vector drawn as a column (or row) of cells; cell brightness encodes value.

    values in [-1, 1] (or any floats; they are normalized by max |v|).
    """

    def __init__(self, values, color=theme.BLUE, cell: float = 0.28, direction=DOWN,
                 show_numbers: bool = False, number_size: int = 16, **kw):
        super().__init__(**kw)
        vals = list(values)
        m = max((abs(v) for v in vals), default=1) or 1
        self.values = vals
        for v in vals:
            sq = Square(cell, stroke_width=1.2, stroke_color=color)
            a = abs(v) / m
            sq.set_fill(interpolate_color(theme.BG, color, 0.15 + 0.85 * a), opacity=1)
            if show_numbers:
                n = Text(f"{v:.1f}".replace("-0.", "-.").replace("0.", "."), font_size=number_size,
                         color=theme.INK, font=theme.MONO).move_to(sq)
                if n.width > cell * 0.9:
                    n.scale_to_fit_width(cell * 0.9)
                self.add(VGroup(sq, n))
            else:
                self.add(sq)
        self.arrange(direction, buff=0)


def attention_arc(src, dst, color=theme.INK, weight: float = 1.0, above: bool = True,
                  max_stroke: float = 7.0, tip: bool = True):
    """Curved arrow from token `src` to token `dst`, thickness ∝ weight (0..1)."""
    s = src.get_top() if above else src.get_bottom()
    d = dst.get_top() if above else dst.get_bottom()
    if abs(s[0] - d[0]) < 1e-3:
        return VGroup()
    span = abs(s[0] - d[0])
    # Short spans need more curvature to read as an arc rather than a dash.
    angle = (-1 if s[0] > d[0] else 1) * (-1 if above else 1) * max(1.2, min(2.0, 0.9 + span * 0.1))
    stroke = 0.8 + (max_stroke - 0.8) * max(0.0, min(1.0, weight))
    arc = CurvedArrow(s + 0.05 * (UP if above else DOWN), d + 0.05 * (UP if above else DOWN),
                      angle=angle, color=color, stroke_width=stroke,
                      tip_length=0.12 + 0.1 * weight)
    op = 0.25 + 0.75 * weight
    # Never call set_opacity on an arc: it also sets fill opacity and turns the
    # curve into a filled blob. Style stroke and tip separately.
    arc.set_fill(opacity=0).set_stroke(color, width=stroke, opacity=op)
    if tip:
        arc.tip.set_fill(color, opacity=op).set_stroke(width=0)  # stroked tips look hollow when faint
    else:
        arc.remove(arc.tip)
    return arc


class Bars(VGroup):
    """Simple labelled bar chart. `.bars`, `.labels`, `.values_text`."""

    def __init__(self, values, labels=None, colors=None, height: float = 3.0, bar_width: float = 0.6,
                 buff: float = 0.35, fmt: str = "{:.2f}", show_values: bool = True,
                 label_size: int = theme.CAPTION, vmax: float | None = None, **kw):
        super().__init__(**kw)
        vmax = vmax or max(values) or 1
        colors = colors or [theme.BLUE] * len(values)
        self.bars, self.labels, self.values_text = VGroup(), VGroup(), VGroup()
        for i, v in enumerate(values):
            h = max(0.02, height * v / vmax)
            r = Rectangle(width=bar_width, height=h, stroke_width=0, fill_color=colors[i], fill_opacity=0.9)
            r.move_to(RIGHT * i * (bar_width + buff), aligned_edge=DOWN)
            self.bars.add(r)
            if labels:
                self.labels.add(label(str(labels[i]), size=label_size, color=theme.MUTED).next_to(r, DOWN, buff=0.15))
            if show_values:
                self.values_text.add(label(fmt.format(v), size=label_size - 2, color=theme.INK).next_to(r, UP, buff=0.1))
        self.baseline = Line(self.bars.get_corner(DOWN + LEFT) + LEFT * 0.2,
                             self.bars.get_corner(DOWN + RIGHT) + RIGHT * 0.2,
                             stroke_color=theme.MUTED, stroke_width=1.5)
        self.add(self.baseline, self.bars, self.labels, self.values_text)


class Heatmap(VGroup):
    """Grid of cells colored by value (rows × cols). `.cells[r][c]`."""

    def __init__(self, matrix, color=theme.YELLOW, cell: float = 0.45, low=theme.BG, show_numbers=False,
                 number_size: int = 14, **kw):
        super().__init__(**kw)
        flat = [v for row in matrix for v in row]
        lo, hi = min(flat), max(flat)
        span = (hi - lo) or 1
        self.cells = VGroup()
        for row in matrix:
            r = VGroup()
            for v in row:
                sq = Square(cell, stroke_width=1, stroke_color=theme.FAINT)
                sq.set_fill(interpolate_color(low, color, 0.08 + 0.92 * (v - lo) / span), opacity=1)
                if show_numbers:
                    t = Text(f"{v:.1f}", font_size=number_size, font=theme.MONO, color=theme.INK).move_to(sq)
                    r.add(VGroup(sq, t))
                else:
                    r.add(sq)
            r.arrange(RIGHT, buff=0)
            self.cells.add(r)
        self.cells.arrange(DOWN, buff=0)
        self.add(self.cells)


class Block(VGroup):
    """Labelled rounded box for architecture diagrams."""

    def __init__(self, text: str, color=theme.BLUE, width: float = 3.2, height: float = 0.8,
                 size: int = theme.CAPTION, **kw):
        super().__init__(**kw)
        self.box = RoundedRectangle(corner_radius=0.12, width=width, height=height, stroke_color=color,
                                    stroke_width=2.5, fill_color=color, fill_opacity=0.15)
        self.text = label(text, size=size, color=theme.INK)
        if self.text.width > width - 0.3:
            self.text.scale_to_fit_width(width - 0.3)
        self.text.move_to(self.box)
        self.add(self.box, self.text)


def title_card(title: str, subtitle: str = "", meta: str = "") -> VGroup:
    t = label(title, size=theme.TITLE, weight="BOLD")
    if t.width > 12.5:
        t.scale_to_fit_width(12.5)
    g = VGroup(t)
    if subtitle:
        g.add(label(subtitle, size=theme.BODY, color=theme.MUTED))
    if meta:
        g.add(label(meta, size=theme.CAPTION, color=theme.MUTED))
    return g.arrange(DOWN, buff=0.3)


def quote_card(text: str, source: str, width: float = 10.5, highlight: str | None = None,
               highlight_color=theme.YELLOW) -> VGroup:
    """Paper quote with source line. `highlight` substring gets colored."""
    body = Text(f"“{text}”", font_size=theme.BODY, color=theme.INK, font=theme.FONT, slant="ITALIC",
                t2c={highlight: highlight_color} if highlight else None)
    if body.width > width:
        body.scale_to_fit_width(width)
    bar = Line(UP, DOWN, stroke_color=highlight_color, stroke_width=4).set_height(body.height + 0.2)
    src = label(f"— {source}", size=theme.CAPTION, color=theme.MUTED)
    inner = VGroup(body, src).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
    bar.next_to(inner, LEFT, buff=0.3).align_to(inner, UP)
    return VGroup(bar, inner)


def caption(text: str, color=theme.MUTED, size: int = theme.CAPTION, to_edge=DOWN, buff: float = 0.5) -> Text:
    """Small on-screen caption anchored to an edge (default bottom)."""
    return label(text, size=size, color=color).to_edge(to_edge, buff=buff)


def gpu_grid(rows: int = 6, cols: int = 16, cell: float = 0.18, color=theme.GREEN) -> VGroup:
    """Grid of tiny cores. Light cores with .set_fill(color, 1)."""
    g = VGroup(*[Square(cell, stroke_width=0.8, stroke_color=theme.FAINT, fill_color=theme.FAINT, fill_opacity=1)
                 for _ in range(rows * cols)])
    g.arrange_in_grid(rows, cols, buff=0.05)
    g.core_color = color
    return g


__all__ = [
    "label", "Token", "Sentence", "VectorCells", "attention_arc", "Bars", "Heatmap", "Block",
    "title_card", "quote_card", "caption", "gpu_grid", "ORIGIN",
]


def veil(*mobs, opacity: float = 0.8, buff: float = 0.1) -> VGroup:
    """Dim mobjects by covering them with BG-colored rectangles.

    Safe for arcs and tinted tokens, unlike set_opacity (which fills them).
    """
    from manim import BackgroundRectangle

    return VGroup(*[BackgroundRectangle(m, color=theme.BG, fill_opacity=opacity, buff=buff) for m in mobs])


__all__.append("veil")


def elbow_arrow(points, color=theme.MUTED, width: float = 3.0) -> VGroup:
    """Polyline through `points` with an arrow tip on the last segment (residual/skip connections)."""
    segs = VGroup(*[Line(points[i], points[i + 1], stroke_color=color, stroke_width=width)
                    for i in range(len(points) - 2)])
    tip = Arrow(points[-2], points[-1], buff=0, stroke_width=width, color=color, tip_length=0.16)
    return VGroup(segs, tip)


def figure_point(img):
    """For a paper figure (ImageMobject), return P(fx, fy) mapping fractional image
    coords (0..1, y measured from the top) to scene points, to aim callouts at parts."""
    import numpy as np

    W, H, C = img.width, img.height, img.get_center()
    return lambda fx, fy: C + np.array([(fx - 0.5) * W, (0.5 - fy) * H, 0])


__all__ += ["elbow_arrow", "figure_point"]


def chip(text: str, color=theme.INK, size: int = theme.CAPTION) -> VGroup:
    """Small tinted label tag (class labels, 'example', 'illustration')."""
    t = label(text, size=size, color=color, weight="BOLD")
    box = RoundedRectangle(corner_radius=0.08, width=t.width + 0.3, height=t.height + 0.2,
                           stroke_color=color, stroke_width=2, fill_color=color, fill_opacity=0.16)
    return VGroup(box, t.move_to(box))


def dashed_box(text: str, color=theme.MUTED, size: int = theme.CAPTION, num_dashes: int = 40) -> VGroup:
    """Text in a dashed rounded box: tentative or 'not yet' states."""
    from manim import DashedVMobject

    t = label(text, size=size, color=color)
    box = RoundedRectangle(corner_radius=0.1, width=t.width + 0.4, height=t.height + 0.3).set_stroke(color, 2)
    return VGroup(DashedVMobject(box, num_dashes=num_dashes), t.move_to(box))


def hatch(width: float, height: float, color=theme.INK, step: float = 0.18, stroke: float = 1.5) -> VGroup:
    """Diagonal hatching clipped to a width × height rectangle centered at ORIGIN
    (an 'error group', 'not seen', or 'cut off' region). Move it with .move_to()."""
    import numpy as np

    lines = VGroup()
    w, h = width, height
    c = -(w + h) / 2
    while c < (w + h) / 2:
        lo, hi = max(-w / 2, c - h / 2), min(w / 2, c + h / 2)
        if hi - lo > 1e-3:
            lines.add(Line(np.array([lo, lo - c, 0]), np.array([hi, hi - c, 0]),
                           stroke_color=color, stroke_width=stroke))
        c += step
    return lines


__all__ += ["chip", "dashed_box", "hatch"]


# --- Blender footage -------------------------------------------------------

class Footage(ImageMobject):
    """Full-frame playback of a Blender shot rendered by `explainer blender`.

        fx = Footage.for_scene(self)   # finds media/blender/<stem>/<quality>/
        self.add(fx); fx.play_from(self)  # starts advancing with scene time

    Frames advance with scene time at the footage's own fps and hold the last
    frame at the end. Draw labels, equations and captions on top as usual.
    """

    def __init__(self, folder, fps: float, **kw):
        from pathlib import Path as _P

        self.frames = [str(f) for f in sorted(_P(folder).glob("f_*.png"))]
        if not self.frames:
            raise FileNotFoundError(f"no Blender frames in {folder}; run `explainer blender`")
        self.fps = fps
        self._idx, self._t = 0, 0.0
        super().__init__(self._load(0), **kw)
        self.set_z_index(-100)
        self.scale_to_fit_width(config.frame_width)
        if self.height > config.frame_height:
            self.scale_to_fit_height(config.frame_height)
        self.move_to(ORIGIN)

    def _load(self, i):
        import numpy as _np
        from PIL import Image as _Image

        return _np.array(_Image.open(self.frames[i]).convert("RGBA"))

    def show(self, i: int):
        i = max(0, min(i, len(self.frames) - 1))
        if i != self._idx:
            self.pixel_array = self._load(i)
            self._idx = i
        return self

    def play_from(self, scene, t0: float = 0.0):
        """Advance with the scene clock, starting now (footage time t0).

        Reads the renderer's clock rather than summing dt: dt updaters miss a
        frame at every play()/wait() boundary, which drifted footage seconds
        behind the narration over a long scene.
        """
        start = scene.renderer.time - t0

        def upd(m, dt):
            m._t = scene.renderer.time - start
            m.show(int(round(m._t * m.fps)))

        self.add_updater(upd)
        return self

    @property
    def duration(self) -> float:
        return len(self.frames) / self.fps

    @classmethod
    def for_scene(cls, scene, quality: str | None = None):
        import json as _json
        import sys as _sys
        from pathlib import Path as _P

        mod = _sys.modules.get(type(scene).__module__)
        stem = _P(getattr(mod, "__file__", "x")).stem
        project = _P(getattr(mod, "__file__", ".")).resolve().parent.parent
        qmap = {480: "l", 720: "m", 1080: "h", 2160: "k"}
        want = quality or qmap.get(config.pixel_height, "h")
        base = project / "media" / "blender" / stem
        # Prefer the matching quality; fall back to whatever was rendered.
        for q in [want, "h", "m", "l", "k"]:
            d = base / q
            if any(d.glob("f_*.png")):
                fps = _json.loads((d / "timing.json").read_text())["fps"]
                return cls(d, fps)
        raise FileNotFoundError(f"no Blender frames under {base}; run `explainer blender {project} {stem}`")
__all__.append("Footage")


# ---- direction: motion with intent ----------------------------------------------
# Small, tasteful moves that make a scene feel directed rather than assembled.
# Each returns an Animation (or a mobject with an updater) you play like any other.

def reveal(mob, direction=UP, distance: float = 0.25, scale: float = 0.96, **kw):
    """Arrive, don't pop: fade in while drifting a little and settling to full size."""
    from manim import FadeIn

    return FadeIn(mob, shift=direction * distance, scale=scale, **kw)


def emerge_from(mob, source, **kw):
    """Grow `mob` out of the thing that produces it (a cell from its row, a result from a box)."""
    from manim import GrowFromPoint

    return GrowFromPoint(mob, source.get_center(), **kw)


def pulse_ring(mob, color=theme.INK, scale: float = 1.8, run_time: float = 0.9, width: float = 4):
    """A ring that expands from `mob` and fades: 'look here' without moving the object."""
    from manim import Circle

    r = max(mob.width, mob.height) / 2 + 0.1
    ring = Circle(radius=r, stroke_color=color, stroke_width=width).move_to(mob)
    return _pulse(ring, scale, run_time)


def _pulse(ring, scale, run_time):
    from manim import UpdateFromAlphaFunc

    base = ring.copy()

    def upd(m, a):
        m.become(base.copy().scale(1 + (scale - 1) * a).set_stroke(opacity=(1 - a) ** 1.5))

    return UpdateFromAlphaFunc(ring, upd, run_time=run_time, remover=True)


def underline(mob, color=theme.YELLOW, buff: float = 0.08, width: float = 4, **kw):
    """Draw a line under `mob` left to right (emphasis for a word or number)."""
    from manim import Create

    ln = Line(mob.get_corner(DOWN + LEFT) + DOWN * buff, mob.get_corner(DOWN + RIGHT) + DOWN * buff,
              stroke_color=color, stroke_width=width)
    return Create(ln, **kw), ln


def glow(mob, color=theme.YELLOW, layers: int = 6, max_width: float = 26, opacity: float = 0.16) -> VGroup:
    """Soft halo behind a shape or line (stacked translucent strokes). Add it under `mob`.

    Text inside `mob` is skipped. Use for the one thing that matters in a beat.
    """
    halo = VGroup()
    for i in range(layers, 0, -1):
        c = mob.copy().set_fill(opacity=0).set_stroke(color=color, width=max_width * i / layers,
                                                       opacity=opacity * (1 - (i - 1) / layers))
        for t in [x for x in c.get_family() if isinstance(x, Text)]:
            t.set_stroke(opacity=0)  # halo the outline, never the lettering
        halo.add(c)
    halo.set_z_index(mob.z_index - 1)
    return halo


def breathe(mob, amplitude: float = 0.015, period: float = 3.0):
    """Very slow, tiny scale oscillation so a resting hero object feels alive.

    Use on at most one object at a time; remove with mob.clear_updaters().
    """
    import math

    state = {"t": 0.0, "s": 1.0}

    def upd(m, dt):
        state["t"] += dt
        s = 1 + amplitude * math.sin(2 * math.pi * state["t"] / period)
        m.scale(s / state["s"])
        state["s"] = s

    mob.add_updater(upd)
    return mob


def count_label(tracker, fmt: str = "{:.2f}", size: int = theme.BODY, color=theme.INK, font: str = theme.MONO):
    """A number that follows a ValueTracker (no LaTeX). Animate tracker.animate.set_value(x)."""
    from manim import always_redraw

    return always_redraw(lambda: Text(fmt.format(tracker.get_value()), font=font, font_size=size, color=color))


__all__ += ["reveal", "emerge_from", "pulse_ring", "underline", "glow", "breathe", "count_label"]
