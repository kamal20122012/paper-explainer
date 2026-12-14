"""Equations without a LaTeX install.

Renders TeX-style math through matplotlib's mathtext into an SVG of glyph
outlines, then loads it as a manim SVGMobject. Covers the subset of TeX that
papers usually need (fractions, sub/superscripts, Greek, sqrt, sums, \\mathrm,
\\mathbf, ...). Use manim's MathTex instead if a full LaTeX install exists and
you need environments mathtext lacks (align, matrices via \\begin{...}).
"""

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import rcParams  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from manim import SVGMobject, VGroup  # noqa: E402

from . import theme  # noqa: E402

CACHE = Path.home() / ".cache" / "paper-explainer" / "eq"

rcParams["mathtext.fontset"] = "cm"  # Computer Modern, the paper look
rcParams["svg.fonttype"] = "path"  # glyphs as outlines, no font dependency


def _render_svg(tex: str) -> Path:
    key = hashlib.sha1(tex.encode()).hexdigest()[:16]
    out = CACHE / f"{key}.svg"
    if out.exists():
        return out
    CACHE.mkdir(parents=True, exist_ok=True)
    fig = Figure()
    fig.patch.set_visible(False)
    fig.text(0, 0, f"${tex}$", fontsize=40)
    tmp = out.with_name(f"{key}.{os.getpid()}.tmp.svg")
    fig.savefig(tmp, format="svg", transparent=True, bbox_inches="tight", pad_inches=0.02)
    os.replace(tmp, out)  # atomic: parallel renders never see a half-written file
    return out


def _private_copy(svg: Path) -> Path:
    """Manim writes and deletes a sibling `<name>_.svg` while loading an SVG, so
    parallel renders loading the same cached file race. Load a per-process copy."""
    d = Path(tempfile.gettempdir()) / f"paper-explainer-{os.getpid()}"
    d.mkdir(exist_ok=True)
    dst = d / svg.name
    if not dst.exists():
        shutil.copyfile(svg, dst)
    return dst


def eq(tex: str, color=theme.INK, height: float | None = None, cap: float = 0.30) -> SVGMobject:
    """Return a filled mobject of the rendered equation.

    `tex` is the math body without surrounding $...$.
    By default glyphs get a fixed type size (`cap` = height of a capital letter,
    0.30 sits well beside Text at BODY size), so separately rendered pieces line up and
    a long equation is wider rather than squashed. Pass `height=` to force a
    total height instead.
    Note: leading/trailing spacing (\\;) is trimmed by the tight bounding box;
    render "=" or spaced operators as their own piece when composing.
    """
    mob = SVGMobject(str(_private_copy(_render_svg(tex))), height=None, should_center=True)
    mob.set_stroke(width=0).set_fill(color, opacity=1)
    if height is not None:
        mob.set(height=height)
    else:
        mob.scale(cap / _CAP_UNITS)
    return mob


# Height of a capital "X" rendered at fontsize 40, in SVGMobject's natural units
# (measured once; depends only on the mathtext font and the fontsize above).
_CAP_UNITS = 27.325
