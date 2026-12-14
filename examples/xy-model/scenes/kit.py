"""kit: shared props for the XY-model explainer (arxiv-2602-07548). Import in every scene:

    import sys; from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from kit import *            # manim + explainer_kit + xymath as `xm` + everything below

Math lives in scenes/xymath.py (pure numpy; asserts the LOCK windings on import).
Colors follow storyboard `colors:`: SPIN SAND, VORTEX RED, ANTIVORTEX BLUE, HEAT ORANGE,
NOISE PURPLE, SCORE YELLOW, MANIFOLD TEAL, OFFCIRCLE PINK, OURS GREEN, neutrals INK / MUTED.
Needles are ALWAYS SAND; concepts are added as markers, rings and arrows, never by recoloring.
Keep content above SAFE_BOTTOM (y = -2.8): the bottom 15% is reserved for captions.

Catalogue
---------
xm (xymath)                      COLD, HOT, FROZEN, COLD_VARIANTS, A, B, defects, energy, score, tug, ...
SPIN, VORTEX, ANTIVORTEX, HEAT, NOISE, SCORE, MANIFOLD, OFFCIRCLE, OURS   concept colors
GRID_CENTER, CELL, SAFE_BOTTOM   default grid placement (0, 0.45), cell 0.6 (= HOME_GRID / HOME_CELL), y = -2.8
deg_str(d)                       '350°' (wrapped to [0, 360))

Needles and the grid:
Needle(pivot, length, angle, centered=True)   SAND line-arrow with a small head; .set_angle(deg),
                                 .angle, .pivot, .tip_point(), .set_alpha(a) (dim safely, animatable)
NeedleGrid(theta, cell, center)  n x n SAND needles (0.8 cell long) on faint site dots, [c, r] indexing.
  g.needle(c, r) / g.dot(c, r)   one needle / site dot
  g.site(c, r) / g.point(x, y)   scene point of a site / of fractional grid coords (square centres = x.5)
  g.cell                         live cell size (follows scaling)
  g.set_angles(theta)            instant
  g.turn_to(theta, **kw)         Animation: every needle turns the SHORT way to theta (use this, not .animate)
  g.turn_by(deltas, **kw)        Animation: turn by deltas (deg, may exceed 180, e.g. A through 360)
  g.fade_needles(alpha, keep)    AnimationGroup dimming all needles except `keep` sites
  g.ring(c, r, color)            white highlight ring around a site
  g.link(s1, s2) / g.links(c, r) INK bond line(s); wrapped bonds become two stubs off the edges
  g.bond_lines()                 all 2 n^2 periodic bonds in xm.bonds order
  g.score_arrows(scores, k)      YELLOW turn arrows hugging each needle (deg = k * score, clipped)
  g.kick_marks(deltas)           PURPLE zig-zag kick marks along each needle's circle
  g.wiggles(amp)                 ORANGE heat wiggle marks either side of every tip
  g.circles()                    small TEAL circle around every needle (s09/s10 'each needle on a circle')
TurnNeedles(grid, target=None, delta=None)   the Animation behind turn_to / turn_by
defect_markers(grid, theta, labels)   RED / BLUE squares at computed windings (z -1, behind needles);
                                 .vortices / .antivortices VGroups. Never hard-code positions.
grid_image(theta, side)          rasterized SAND needle grid (64 x 64 thumbnails, cheap) as ImageMobject
illustration_tag(text, corner)   MUTED 'illustration' tag in a corner (above the caption band)

Circle, arrows, kicks:
TealDial(center, radius, angle, tracker)   TEAL circle + 0/90/180/270 ticks (+ labels) + INK readout
                                 ('350°'); with a ValueTracker (degrees) the readout is live. .point_at(deg)
BigNeedle(center, radius, angle, tracker)  clock-hand SAND needle, pivot -> tip on the circle; .bind(tracker)
turn_arrow(center, radius, start_deg, delta_deg, color=YELLOW)   curved arrow hugging a circle
kick_mark(center, radius, start_deg, delta_deg)   PURPLE zig-zag arrow along a circle (a random turn)
wiggle_marks(center, radius, deg, amp)     two ORANGE arcs flanking a tip (thermal jostling)
FlatPlane(unit, center, extent)  INK x/y axes + FAINT lines + TEAL unit circle; .c2p(x, y), .circle
NoiseReadout(tracker, bar)       PURPLE 'noise level σ = 0.010' (+ log bar 0.01..3.0), tracker holds σ
sigma_str(s)                     '0.010', '0.30', '3.0'
t_str(T)                         '0.8', '1.3', '0.85' (temperature format used everywhere)

Heat and measurements:
Thermometer(tracker, height)     ORANGE thermometer, scale 0..2, live 'T = 0.80'; .y_of(T), .marker(T)
Gauge(name, color, real, tracker, show_real)   semicircle meter; value 0..1.3 (1 = full sweep); WHITE 'real'
                                 tick; .tracker (ValueTracker) animates it; value > 1 swings past full
Clipboard(names, colors, reals)  INK clipboard holding Gauges (2 per row); .gauge(name)
GAUGE_NAMES                      ('energy', 'energy jiggle', 'stiffness', 'vortices')

Paper and network:
paper_figure(stem, height, caption)   Group(img, cap) for paper/figures/<stem>.png, MUTED caption below
fig_tag(text, color)             small tag to lay over a paper figure (MUTED 'flat-space model', GREEN ...)
InputDial(text, color, value, tracker)   small dial (pointer sweeps 225° -> -45°) with label underneath
NetworkBox(title, inputs, width, height, unet)   INK box (or U-shape) with InputDials on its left;
                                 .in_port(i), .out_port(), .dials
Clipboard(..., cols=2)           cols: gauges per row (the corner chip uses one row of 5)

v2 STAGE PLAN (homes; never improvise these) -- boundary frames live in scenes/handoffs.py
HOME_GRID, HOME_CELL             (0, 0.45), 0.6: the centred grid (needles x ±2.34, y -1.89..2.79)
HOME_GRID_LEFT, HOME_CELL_LEFT   (-3.8, 0.45), 0.5: the side grid when a plot/figure/box sits right
HOME_UNDER_GRID_Y / HOME_TITLE_Y -2.45 (chips, 'the XY model') / 3.4 (title over the centred grid)
HOME_SIDE_X                      2.9: left edge of a text column right of the centred grid
CAPTION_TOP                      -2.9: nothing below (burned-in captions)
A_RADIUS_FRAC                    0.4: A's TEAL circle radius in cells (= needle half-length)
HOME_A_ZOOM_HOOK / _NEEDLES / HOME_A_ZOOM / HOME_BLOWUP_END_ZOOM   4.0 / 2.2 / 3.5 / 3.0, camera on A's pivot
HOME_THERMO (+_H)                (5.5, 0.35), height 3.2: full thermometer at the right edge
HOME_TEMP_CHIP                   (5.75, 3.3): ORANGE 'T = 0.8' corner chip
HOME_CLIPBOARD / HOME_CLIP_TR    beside centred grid (scale 0.8) / top right (scale 0.5); chip: UL corner strip
HOME_NET (+_W, _H)               (5.05, 0.6), 2.2 x 1.5: network body, dials on its left (x ≈ 2.7..3.9)
HOME_PLOT (+_W, _H)              (3.5, 0.6), 4.6 x 3.3: small plot right of the side grid (stiffness, Fig. 9)
HOME_GAUGE (+_R)                 (4.6, 0.6), r 0.95: one big gauge right of the centred grid
HOME_ENERGY_TOTAL                (4.5, 0.45): 'grid energy' readout
SLOT_FIG_MAIN / _SMALL / _RIGHT / _LEFT / _FULL   figure slots (centre, max w, max h); place(fig, SLOT)
FRAME_W, FRAME_H                 14.22, 8

v2 helpers and props
place(mob, slot)                 scale-to-fit a slot and move there
home_grid(theta, 'center'|'left')   NeedleGrid at a home;  grid_center(g)
to_home(g, where, *extra)        Animation carrying a grid (and glued extras, e.g. rings) to a home
set_camera(scene, w, c) / camera_to(scene, w, c)   instant / animated camera frame (see Handoff.camera_anim)
shrink(mob, zoom, about_point)   scale geometry + strokes by 1/zoom (props built at screen size for a zoom)
zlabel(text, zoom, size, color)  label that reads at `size` under a camera zoom
a_circle(g, site)                TEAL circle through A's tip (hook, diffusion, blowup, recap)
a_dial(g, zoom)                  A's dial (ticks, labels, readout) sized for camera zoom
noise_blob(point, radius)        fuzzy PURPLE nudge (diffusion end -> flat start)
NumberLine360(width, center)     0..360 line; .x_of .dot .bracket; .as_circle(c, r) to curl into the dial (needles, circle)
bracket(p0, p1, text, up)        square bracket with label ('340?', jiggle spreads, '≈1%')
roadmap_chips(lit)               'the magnet' / 'the AI' / 'the circle' under the grid
xy_label(), wraps_tag(), energy_total(theta)   needles furniture
mini_grid(theta, side)           framed vector mini-grid (snapshots, piles, thumbnails); .grid
model_card('A'|'B', theta, tag)  hook's 'model A' / 'model B' grid (returns in blowup, evidence)
temp_chip(T), home_thermometer(T)   ORANGE corner chip / Thermometer at HOME_THERMO (.T tracker)
home_clipboard(names, values, where='home'|'tr'|'chip'), clipboard_chip(values)   the hook's clipboard at its homes
CLIP_ALL                         GAUGE_NAMES + ('susceptibility',)
home_gauge(name, value)          one big gauge at HOME_GAUGE (sample end)
EnergyLine(lo, hi, ...)          energy number line; .p .dots(values) .avg_tick(values) .spread(values) (measure, sample)
StiffnessPlot(w, h, center)      axes + schematic curve + dotted ruler 2T/π + 'transition' ring; .dots_at(Ts)
spring(p0, p1), twist_handle(g), pushback(g, strength)   the twist-and-spring demo (s04)
flat_picture(g, zoom, gain)      flat plane at A's pivot: graph paper, fuzzy tips, kick dot, PINK/YELLOW split
AngleSquare(side, center)        the arcade screen (angle of A x angle of B); .p(a, b) .dot .edge_glow()
square_to_torus, torus_view, torus_mesh(t, center, S)   fake-3D roll (t 0..1) and bend (1..2) into the torus
home_network(unet)               NetworkBox at HOME_NET with noise / temperature dials
EffortPie(pink_frac, radius)     PINK 'stay on the circle' vs YELLOW 'physics' (blowup 0.85, build 0)
crop_fig(stem, box, height)      cropped paper figure panel
star(color), Fig9Plot(...)       Fig. 9 re-drawn with fits and the three stars (.stars['mc'|'mala'|'ode'])
xm additions: pair_grid, FRESH, POLISHED, AV_LOOP, twisted, TWIST_STEP, stiffness_curve, ruler, crossing_T,
              FIG9, FIG9_SIZES, FIG9_X
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from manim import *  # noqa: F401,F403
from explainer_kit import *  # noqa: F401,F403
from explainer_kit import theme

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xymath as xm  # noqa: E402

PAPER = Path(__file__).resolve().parent.parent / "paper"

SPIN, VORTEX, ANTIVORTEX = theme.SAND, theme.RED, theme.BLUE
HEAT, NOISE, SCORE = theme.ORANGE, theme.PURPLE, theme.YELLOW
MANIFOLD, OFFCIRCLE, OURS = theme.TEAL, theme.PINK, theme.GREEN

GRID_CENTER = np.array([0.0, 0.45, 0.0])   # v2: = HOME_GRID (was (0, 0.35))
CELL = 0.6                                  # v2: = HOME_CELL (was 0.62); needles span y -1.89..2.79
SAFE_BOTTOM = -2.8
CAPTION_TOP = -2.9                          # two-line burned-in caption top; nothing may sit below this


def deg_str(d: float) -> str:
    return f"{int(round(float(d))) % 360}°"


def _u(deg: float) -> np.ndarray:
    a = np.radians(deg)
    return np.array([np.cos(a), np.sin(a), 0.0])


# --------------------------------------------------------------------- needles

class Needle(VGroup):
    """SAND line-arrow with a small head that rotates about its pivot.
    centered=True: compass needle centred on the pivot (grid). False: clock hand pivot -> tip."""

    def __init__(self, pivot=ORIGIN, length: float = 0.5, angle: float = 0.0, centered: bool = True,
                 color=SPIN, stroke: float | None = None, tip_len: float | None = None, **kw):
        super().__init__(**kw)
        p = np.asarray(pivot, float)
        stroke = max(2.0, 7.0 * length) if stroke is None else stroke
        tl = 0.3 * length if tip_len is None else tip_len
        tl = min(tl, 0.35 if not centered else 0.3 * length)
        back = 0.5 * length if centered else 0.0
        front = length - back
        self.pivot_pt = VectorizedPoint(p)
        self.shaft = Line(p + LEFT * back, p + RIGHT * (front - 0.6 * tl), stroke_color=color, stroke_width=stroke)
        self.head = Polygon(p + RIGHT * front, p + RIGHT * (front - tl) + UP * tl * 0.45,
                            p + RIGHT * (front - tl) + DOWN * tl * 0.45,
                            stroke_color=color, stroke_width=1, fill_color=color, fill_opacity=1)
        self.add(self.pivot_pt, self.shaft, self.head)
        self.angle = 0.0
        self.set_angle(angle)

    @property
    def pivot(self) -> np.ndarray:
        return self.pivot_pt.get_location()

    def tip_point(self) -> np.ndarray:
        return self.head.get_vertices()[0]

    def set_angle(self, deg: float):
        d = float(deg) - self.angle
        if abs(d) > 1e-9:
            self.rotate(np.radians(d), about_point=self.pivot)
        self.angle = float(deg)
        return self

    def set_alpha(self, a: float):
        self.shaft.set_stroke(opacity=a)
        self.head.set_fill(opacity=a).set_stroke(opacity=a)
        return self


class NeedleGrid(VGroup):
    """n x n SAND needles on faint site dots. theta indexed [c, r] (degrees), origin bottom-left."""

    def __init__(self, theta=None, cell: float = CELL, center=GRID_CENTER, dots: bool = True,
                 dot_opacity: float = 0.35, stroke: float | None = None, **kw):
        super().__init__(**kw)
        theta = xm.COLD if theta is None else theta
        self.theta = np.array(theta, float)
        self.n = n = self.theta.shape[0]
        center = np.asarray(center, float)
        L = 0.8 * cell
        self.dots = VGroup()
        self.needles = VGroup()
        for c in range(n):
            for r in range(n):
                p = center + np.array([(c - (n - 1) / 2) * cell, (r - (n - 1) / 2) * cell, 0])
                self.dots.add(Dot(p, radius=max(0.012, 0.045 * cell), color=theme.INK,
                                  fill_opacity=dot_opacity if dots else 0))
                self.needles.add(Needle(p, L, self.theta[c, r], centered=True, stroke=stroke))
        self.dots.set_z_index(-2)
        self.add(self.dots, self.needles)

    # geometry ---------------------------------------------------------------
    def _i(self, c, r) -> int:
        return int(c) * self.n + int(r)

    def needle(self, c, r) -> Needle:
        return self.needles[self._i(c, r)]

    def dot(self, c, r) -> Dot:
        return self.dots[self._i(c, r)]

    def site(self, c, r) -> np.ndarray:
        return self.dots[self._i(c, r)].get_center()

    @property
    def cell(self) -> float:
        return float(np.linalg.norm(self.site(1, 0) - self.site(0, 0)))

    def point(self, x: float, y: float) -> np.ndarray:
        o = self.site(0, 0)
        ex = self.site(1, 0) - o
        ey = self.site(0, 1) - o
        return o + x * ex + y * ey

    # angles -----------------------------------------------------------------
    def set_angles(self, theta):
        th = np.asarray(theta, float)
        for c in range(self.n):
            for r in range(self.n):
                self.needle(c, r).set_angle(th[c, r])
        self.theta = th.copy()
        return self

    def turn_to(self, theta, **kw) -> Animation:
        return TurnNeedles(self, target=theta, **kw)

    def turn_by(self, deltas, **kw) -> Animation:
        return TurnNeedles(self, delta=deltas, **kw)

    def fade_needles(self, alpha: float, keep=(), **kw) -> AnimationGroup:
        keep = {tuple(k) for k in keep}
        anims = [self.needle(c, r).animate.set_alpha(alpha) for c in range(self.n) for r in range(self.n)
                 if (c, r) not in keep]
        return AnimationGroup(*anims, **kw)

    # decorations --------------------------------------------------------------
    def ring(self, c, r, color=WHITE, radius: float | None = None, stroke: float = 3) -> Circle:
        rad = 0.45 * self.cell if radius is None else radius
        return Circle(radius=rad, stroke_color=color, stroke_width=stroke).move_to(self.site(c, r))

    def link(self, s1, s2, color=theme.INK, stroke: float = 3) -> VGroup:
        (c1, r1), (c2, r2) = s1, s2
        dc, dr = c2 - c1, r2 - r1
        if abs(dc) <= 1 and abs(dr) <= 1:
            return VGroup(Line(self.site(c1, r1), self.site(c2, r2), stroke_color=color, stroke_width=stroke))
        # wrapped bond: two stubs pointing off the grid edges
        dc = -np.sign(dc) if abs(dc) > 1 else dc
        dr = -np.sign(dr) if abs(dr) > 1 else dr
        a, b = self.site(c1, r1), self.site(c2, r2)
        step = self.point(dc, dr) - self.point(0, 0)
        return VGroup(Line(a, a + 0.5 * step, stroke_color=color, stroke_width=stroke),
                      Line(b, b - 0.5 * step, stroke_color=color, stroke_width=stroke))

    def links(self, c, r, **kw) -> VGroup:
        return VGroup(*[self.link((c, r), nb, **kw) for nb in xm.neighbours(c, r, self.n)])

    def bond_lines(self, **kw) -> VGroup:
        return VGroup(*[self.link(a, b, **kw) for a, b in xm.bonds(self.n)])

    def score_arrows(self, scores, k: float = 40.0, max_deg: float = 80.0, min_deg: float = 8.0,
                     color=SCORE, stroke: float = 3.0) -> VGroup:
        """YELLOW turn arrow at each needle: from its head, sweeping k * score degrees (ccw > 0)."""
        s = np.asarray(scores, float)
        g = VGroup()
        R = 0.47 * self.cell
        for c in range(self.n):
            for r in range(self.n):
                d = float(np.clip(k * s[c, r], -max_deg, max_deg))
                if abs(d) < min_deg:
                    d = np.sign(d or 1) * min_deg
                g.add(turn_arrow(self.site(c, r), R, self.needle(c, r).angle, d, color=color, stroke=stroke,
                                 tip=0.09 * self.cell / CELL))
        return g

    def kick_marks(self, deltas, color=NOISE) -> VGroup:
        d = np.asarray(deltas, float)
        R = 0.47 * self.cell
        return VGroup(*[kick_mark(self.site(c, r), R, self.needle(c, r).angle, d[c, r], color=color,
                                  amp=0.035 * self.cell / CELL, teeth=3, stroke=max(1.5, 2.5 * self.cell / CELL))
                        for c in range(self.n) for r in range(self.n)])

    def wiggles(self, amp: float = 20.0, color=HEAT) -> VGroup:
        R = 0.42 * self.cell
        return VGroup(*[wiggle_marks(self.site(c, r), R, self.needle(c, r).angle, amp, color=color,
                                     stroke=max(1.5, 3 * self.cell / CELL))
                        for c in range(self.n) for r in range(self.n)])

    def circles(self, color=MANIFOLD, stroke: float = 1.6) -> VGroup:
        return VGroup(*[Circle(radius=0.44 * self.cell, stroke_color=color, stroke_width=stroke,
                               stroke_opacity=0.8).move_to(self.site(c, r))
                        for c in range(self.n) for r in range(self.n)])


class TurnNeedles(Animation):
    """Turn every needle of a NeedleGrid: to `target` (short way) or by `delta` (degrees, any size)."""

    def __init__(self, grid: NeedleGrid, target=None, delta=None, **kw):
        self.grid = grid
        self.start = grid.theta.copy()
        if delta is None:
            delta = xm.wrap(np.asarray(target, float) - self.start)
        self.delta = np.broadcast_to(np.asarray(delta, float), self.start.shape).copy()
        super().__init__(grid, **kw)

    def begin(self):
        self.start = self.grid.theta.copy()
        super().begin()

    def interpolate_mobject(self, alpha: float):
        a = self.rate_func(alpha)
        th = self.start + a * self.delta
        for c in range(self.grid.n):
            for r in range(self.grid.n):
                self.grid.needle(c, r).set_angle(th[c, r])
        self.grid.theta = xm.wrap360(th)

    def clean_up_from_scene(self, scene):
        super().clean_up_from_scene(scene)
        # keep needle.angle consistent with the wrapped theta
        for c in range(self.grid.n):
            for r in range(self.grid.n):
                nd = self.grid.needle(c, r)
                nd.angle = float(self.grid.theta[c, r])


def defect_markers(grid: NeedleGrid, theta=None, labels: bool = False, side: float = 0.62,
                   opacity: float = 0.55) -> VGroup:
    """RED (+1) / BLUE (-1) squares on every square with computed nonzero winding."""
    th = grid.theta if theta is None else theta
    g = VGroup()
    g.vortices, g.antivortices = VGroup(), VGroup()
    for x, y, w in xm.defects(th):
        col = VORTEX if w > 0 else ANTIVORTEX
        sq = Square(side * grid.cell, stroke_color=col, stroke_width=2.5, fill_color=col, fill_opacity=opacity)
        sq.move_to(grid.point(x, y))
        sq.winding = w
        sq.xy = (x, y)
        m = VGroup(sq)
        if labels:
            m.add(label("+1" if w > 0 else "−1", size=theme.SMALL, color=theme.INK, weight="BOLD").move_to(sq))
        (g.vortices if w > 0 else g.antivortices).add(m)
        g.add(m)
    g.set_z_index(-1)
    return g


def grid_image(theta, side: float = 1.6, color=SPIN, px: int = 768, frame: bool = True) -> ImageMobject:
    """Rasterized needle grid (for 64 x 64 icons and thumbnails, where 4096 VMobjects are too slow)."""
    from PIL import Image, ImageDraw

    th = np.radians(np.asarray(theta, float))
    n = th.shape[0]
    img = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cell = px / n
    rgb = tuple(int(255 * v) for v in ManimColor(color).to_rgb())
    w = max(2, int(round(cell * 0.2)))
    for c in range(n):
        for r in range(n):
            cx, cy = (c + 0.5) * cell, px - (r + 0.5) * cell
            dx, dy = 0.4 * cell * np.cos(th[c, r]), -0.4 * cell * np.sin(th[c, r])
            d.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=rgb + (255,), width=w)
            d.ellipse([cx + dx - w, cy + dy - w, cx + dx + w, cy + dy + w], fill=rgb + (255,))
    if frame:
        f = (int(255 * 0.55),) * 3 + (255,)
        d.rectangle([0, 0, px - 1, px - 1], outline=f, width=max(2, px // 160))
    m = ImageMobject(np.array(img))
    m.height = side
    return m


def illustration_tag(text: str = "illustration", corner=UR, size: int = theme.CAPTION) -> Text:
    t = label(text, size=size, color=theme.MUTED)
    t.to_corner(corner, buff=0.35)
    if corner[1] < 0:
        t.set_y(SAFE_BOTTOM + 0.3)
    return t


# --------------------------------------------------------------- circle props

def turn_arrow(center, radius: float, start_deg: float, delta_deg: float, color=SCORE, stroke: float = 5,
               tip: float = 0.2) -> VMobject:
    """Curved arrow hugging the circle (center, radius) from start_deg sweeping delta_deg (ccw > 0)."""
    arc = Arc(radius=radius, start_angle=np.radians(start_deg), angle=np.radians(delta_deg),
              arc_center=np.asarray(center, float), stroke_color=color, stroke_width=stroke)
    length = radius * abs(np.radians(delta_deg))
    tl = min(tip, 0.55 * length)
    arc.add_tip(tip_length=tl, tip_width=tl * 0.9)
    arc.tip.set_stroke(width=0).set_fill(color, opacity=1)
    return arc


def kick_mark(center, radius: float, start_deg: float, delta_deg: float, color=NOISE, amp: float = 0.05,
              stroke: float = 3, teeth: int = 6) -> VGroup:
    """PURPLE zig-zag along the circle from start_deg by delta_deg, with a small head (a random turn)."""
    c = np.asarray(center, float)
    k = 2 * teeth + 1
    angs = np.linspace(start_deg, start_deg + 0.85 * delta_deg, k)
    pts = []
    for i, a in enumerate(angs):
        rr = radius + (0 if i in (0, k - 1) else (amp if i % 2 else -amp))
        pts.append(c + rr * _u(a))
    zz = VMobject(stroke_color=color, stroke_width=stroke).set_points_as_corners(pts)
    end = c + radius * _u(start_deg + delta_deg)
    tang = _u(start_deg + delta_deg + (90 if delta_deg > 0 else -90))
    tl = min(0.14, 0.6 * radius * abs(np.radians(delta_deg)))
    nrm = _u(start_deg + delta_deg)
    head = Polygon(end, end - tl * tang + 0.45 * tl * nrm, end - tl * tang - 0.45 * tl * nrm,
                   stroke_width=0, fill_color=color, fill_opacity=1)
    return VGroup(zz, head)


def wiggle_marks(center, radius: float, deg: float, amp: float = 20.0, color=HEAT, stroke: float = 3,
                 gap: float = 8.0) -> VGroup:
    c = np.asarray(center, float)
    return VGroup(*[Arc(radius=radius, start_angle=np.radians(deg + s * gap), angle=np.radians(s * amp),
                        arc_center=c, stroke_color=color, stroke_width=stroke) for s in (1, -1)])


class TealDial(VGroup):
    """TEAL circle with ticks at 0/90/180/270 and an INK angle readout.
    Give a ValueTracker (degrees) to make the readout live (call .clear_updaters() when done)."""

    def __init__(self, center=ORIGIN, radius: float = 1.0, angle: float | None = None, tracker=None,
                 tick_labels: bool = True, readout: bool = True, readout_dir=UP, color=MANIFOLD,
                 stroke: float = 4, label_size: int = theme.SMALL, readout_size: int = theme.BODY, **kw):
        super().__init__(**kw)
        c = np.asarray(center, float)
        self.center_pt = VectorizedPoint(c)
        self.circle = Circle(radius=radius, stroke_color=color, stroke_width=stroke).move_to(c)
        self.ticks = VGroup()
        self.tick_labels = VGroup()
        tl = 0.09 + 0.05 * radius
        for d in (0, 90, 180, 270):
            u = _u(d)
            self.ticks.add(Line(c + u * (radius - tl / 2), c + u * (radius + tl / 2), stroke_color=color,
                                stroke_width=stroke * 0.8))
            if tick_labels:
                t = label(f"{d}°", size=label_size, color=theme.MUTED)
                t.move_to(c + u * (radius + tl + 0.08 + 0.5 * max(t.width * abs(u[0]), t.height * abs(u[1]))))
                self.tick_labels.add(t)
        self.add(self.center_pt, self.circle, self.ticks, self.tick_labels)
        self.radius = radius
        self.tracker = tracker
        self.readout = VGroup()
        if readout:
            def make():
                v = tracker.get_value() if tracker is not None else (angle or 0.0)
                t = label(deg_str(v), size=readout_size, color=theme.INK, font=theme.MONO)
                edge = self.tick_labels if len(self.tick_labels) else self.circle
                return t.next_to(VGroup(self.circle, edge), readout_dir, buff=0.18)
            self.readout = always_redraw(make) if tracker is not None else make()
            self.add(self.readout)

    @property
    def center(self):
        return self.center_pt.get_location()

    def point_at(self, deg: float, r: float | None = None) -> np.ndarray:
        rad = self.circle.width / 2 if r is None else r
        return self.center + rad * _u(deg)


class BigNeedle(Needle):
    """Zoomed single needle as a clock hand: pivot at `center`, tip on the circle of `radius`."""

    def __init__(self, center=ORIGIN, radius: float = 1.0, angle: float = xm.A_DEG, tracker=None, **kw):
        kw.setdefault("stroke", 6)
        kw.setdefault("tip_len", 0.24)
        super().__init__(center, radius, angle, centered=False, **kw)
        self.add(Dot(center, radius=0.06, color=SPIN))
        if tracker is not None:
            self.bind(tracker)

    def bind(self, tracker: ValueTracker):
        self.add_updater(lambda m: m.set_angle(tracker.get_value()))
        return self


class FlatPlane(VGroup):
    """Flat 2D space around one needle: INK x/y axes, FAINT lines every 0.5, TEAL unit circle.
    .c2p(x, y) maps flat coords (unit circle = needle tips) to scene points."""

    def __init__(self, unit: float = 1.8, center=ORIGIN, extent: float = 1.7, grid: bool = True, **kw):
        super().__init__(**kw)
        c = np.asarray(center, float)
        self.origin_pt = VectorizedPoint(c)
        self.unit_pt = VectorizedPoint(c + RIGHT * unit)
        e = extent * unit
        self.lines = VGroup()
        if grid:
            k = int(np.floor(extent / 0.5))
            for i in range(-k, k + 1):
                if i == 0:
                    continue
                v = i * 0.5 * unit
                self.lines.add(Line(c + LEFT * e + UP * v, c + RIGHT * e + UP * v, stroke_color=theme.FAINT, stroke_width=1.5),
                               Line(c + DOWN * e + RIGHT * v, c + UP * e + RIGHT * v, stroke_color=theme.FAINT, stroke_width=1.5))
        self.x_axis = Arrow(c + LEFT * e, c + RIGHT * (e + 0.2), buff=0, stroke_width=2.5, color=theme.INK, tip_length=0.15)
        self.y_axis = Arrow(c + DOWN * e, c + UP * (e + 0.2), buff=0, stroke_width=2.5, color=theme.INK, tip_length=0.15)
        self.circle = Circle(radius=unit, stroke_color=MANIFOLD, stroke_width=4).move_to(c)
        self.add(self.origin_pt, self.unit_pt, self.lines, self.x_axis, self.y_axis, self.circle)

    @property
    def unit(self) -> float:
        return float(np.linalg.norm(self.unit_pt.get_location() - self.origin_pt.get_location()))

    def c2p(self, x, y=None) -> np.ndarray:
        if y is None:
            x, y = x
        return self.origin_pt.get_location() + self.unit * np.array([x, y, 0.0])


# ------------------------------------------------------------------- noise

def sigma_str(s: float) -> str:
    s = float(s)
    if s < 0.0995:
        return f"{s:.3f}"
    if s < 0.995:
        return f"{s:.2f}"
    return f"{s:.1f}"


class NoiseReadout(VGroup):
    """PURPLE 'noise level σ = 0.010' (live from a tracker holding σ) + optional log bar 0.01..3.0."""

    def __init__(self, tracker: ValueTracker, bar: bool = True, width: float = 2.6, corner=UR,
                 size: int = theme.CAPTION, **kw):
        super().__init__(**kw)
        self.tracker = tracker
        anchor = VectorizedPoint(ORIGIN)
        self.anchor = anchor
        self.add(anchor)
        self.text = always_redraw(lambda: label(f"noise level  σ = {sigma_str(tracker.get_value())}", size=size,
                                                color=NOISE, font=theme.FONT).move_to(anchor.get_location(), aligned_edge=LEFT))
        self.add(self.text)
        if bar:
            lo, hi = np.log(0.01), np.log(3.0)
            self.track = Line(ORIGIN, RIGHT * width, stroke_color=theme.FAINT, stroke_width=8)
            self.track.next_to(self.text, DOWN, buff=0.22, aligned_edge=LEFT)
            tr = self.track

            def frac():
                v = float(np.clip(tracker.get_value(), 0.01, 3.0))
                return (np.log(v) - lo) / (hi - lo)

            self.fill = always_redraw(lambda: Line(tr.get_start(), tr.get_start() + (tr.get_end() - tr.get_start()) * frac()
                                                   + RIGHT * 1e-4, stroke_color=NOISE, stroke_width=8))
            self.ends = VGroup(label("0.01", size=theme.SMALL, color=theme.MUTED).next_to(tr.get_start(), DOWN, buff=0.12),
                               label("3.0", size=theme.SMALL, color=theme.MUTED).next_to(tr.get_end(), DOWN, buff=0.12))
            self.add(self.track, self.fill, self.ends)
        if corner is not None:
            # place using a static stand-in of the full readout
            w = max(width, 4.0)
            target = np.array([7.1 * corner[0] - (w + 0.35 if corner[0] > 0 else -0.35), 4 * corner[1] - 0.5, 0])
            self.shift(target - anchor.get_location())


# --------------------------------------------------------------- temperature

def t_str(T: float) -> str:
    """'0.8', '1.3', '0.85', '1.0' (two decimals, one trailing zero dropped)."""
    s = f"{float(T):.2f}"
    return s[:-1] if s.endswith("0") else s


class Thermometer(VGroup):
    """ORANGE thermometer on a 0..Tmax scale; fill and 'T = 0.80' follow `tracker` (holds T)."""

    def __init__(self, tracker: ValueTracker, height: float = 3.2, center=RIGHT * 5.2 + UP * 0.35, Tmax: float = 2.0,
                 ticks=(0.5, 1.0, 1.5), color=HEAT, **kw):
        super().__init__(**kw)
        c = np.asarray(center, float)
        self.tracker, self.Tmax = tracker, Tmax
        w = 0.26
        self.tube = RoundedRectangle(corner_radius=w / 2, width=w, height=height, stroke_color=theme.INK,
                                     stroke_width=2.5).move_to(c)
        self.bulb = Circle(radius=0.27, stroke_color=theme.INK, stroke_width=2.5, fill_color=color,
                           fill_opacity=1).move_to(self.tube.get_bottom() + DOWN * 0.12)
        self.bot_pt = VectorizedPoint(self.tube.get_bottom() + UP * 0.12)
        self.top_pt = VectorizedPoint(self.tube.get_top() + DOWN * 0.12)
        self.add(self.bot_pt, self.top_pt)
        self.scale_ticks = VGroup()
        for t in ticks:
            y = self.y_of(t)
            x = self.tube.get_right()[0]
            self.scale_ticks.add(Line([x, y, 0], [x + 0.14, y, 0], stroke_color=theme.MUTED, stroke_width=2),
                                 label(f"{t:.1f}", size=theme.SMALL, color=theme.MUTED).move_to([x + 0.42, y, 0]))
        self.fill = always_redraw(self._fill)
        self.readout = always_redraw(lambda: label(f"T = {t_str(tracker.get_value())}", size=theme.BODY,
                                                   color=color, font=theme.MONO).next_to(self.tube, UP, buff=0.25))
        self.add(self.tube, self.fill, self.bulb, self.scale_ticks, self.readout)

    def y_of(self, T: float) -> float:
        b, t = self.bot_pt.get_location()[1], self.top_pt.get_location()[1]
        return b + (t - b) * float(np.clip(T / self.Tmax, 0, 1))

    def _fill(self):
        x = self.tube.get_center()[0]
        b = self.bulb.get_center()[1]
        y = self.y_of(self.tracker.get_value())
        h = max(y - b, 0.01)
        return Rectangle(width=0.14, height=h, stroke_width=0, fill_color=HEAT, fill_opacity=1).move_to([x, b + h / 2, 0])

    def marker(self, T: float, text: str | None = None, color=theme.INK) -> VGroup:
        y = self.y_of(T)
        x = self.tube.get_left()[0] - 0.08
        tri = Triangle(color=color, fill_opacity=1, stroke_width=0).scale(0.09).rotate(-PI / 2).move_to([x - 0.08, y, 0])
        g = VGroup(tri)
        if text:
            g.add(label(text, size=theme.CAPTION, color=color).next_to(tri, LEFT, buff=0.1))
        return g


# -------------------------------------------------------------------- gauges

GAUGE_NAMES = ("energy", "energy jiggle", "stiffness", "vortices")


class Gauge(VGroup):
    """Semicircle meter. tracker value 0..1.3 (1 = full sweep, >1 swings past the end).
    WHITE 'real' tick at `real` (fraction). Start blank with value 0."""

    def __init__(self, name: str, color=theme.INK, real: float = 0.6, value: float = 0.0, radius: float = 0.55,
                 show_real: bool = True, tracker: ValueTracker | None = None, name_size: int = theme.CAPTION, **kw):
        super().__init__(**kw)
        self.tracker = tracker or ValueTracker(value)
        self.color, self.radius, self.real = color, radius, real
        self.center_pt = VectorizedPoint(ORIGIN)
        self.track = Arc(radius=radius, start_angle=PI, angle=-PI * 1.3, stroke_color=theme.FAINT, stroke_width=7)
        self.track_main = Arc(radius=radius, start_angle=PI, angle=-PI, stroke_color=theme.MUTED, stroke_width=2,
                              stroke_opacity=0.6).scale(1.0)
        self.add(self.center_pt, self.track, self.track_main)
        self.real_tick = VGroup()
        if show_real:
            a = PI - PI * real
            u = np.array([np.cos(a), np.sin(a), 0])
            tick = Line(u * (radius - 0.13), u * (radius + 0.13), stroke_color=WHITE, stroke_width=4)
            txt = label("real", size=theme.SMALL, color=WHITE).move_to(u * (radius + 0.3))
            self.real_tick = VGroup(tick, txt)
            self.add(self.real_tick)
        self.name_str = name
        self.name = label(name, size=name_size, color=color)
        self.name.next_to(self.track, DOWN, buff=0.12)
        self.add(self.name)
        self.arc = always_redraw(self._arc)
        self.pointer = always_redraw(self._pointer)
        self.add(self.arc, self.pointer)

    def _frac(self):
        return float(np.clip(self.tracker.get_value(), 0.0, 1.3))

    def _arc(self):
        f = self._frac()
        c = self.center_pt.get_location()
        r = self._r()
        return Arc(radius=r, start_angle=PI, angle=-PI * max(f, 1e-3), arc_center=c, stroke_color=self.color,
                   stroke_width=7, stroke_opacity=1 if f > 1e-3 else 0)

    def _r(self):
        return self.track_main.width / 2  # live radius (follows scaling)

    def _pointer(self):
        f = self._frac()
        c = self.center_pt.get_location()
        a = PI - PI * f
        r = self._r() * 0.85
        return Line(c, c + r * np.array([np.cos(a), np.sin(a), 0]), stroke_color=theme.INK, stroke_width=3)


class Clipboard(VGroup):
    """INK clipboard holding gauges (2 per row). Default: the four hook gauges, 'energy jiggle' ORANGE."""

    def __init__(self, names=GAUGE_NAMES, colors=None, reals=None, width: float = 3.8, radius: float = 0.5,
                 title: str | None = None, cols: int = 2, **kw):
        super().__init__(**kw)
        colors = colors or {"energy jiggle": HEAT}
        reals = reals or {}
        self.gauges = VGroup(*[Gauge(n, color=colors.get(n, theme.INK), real=reals.get(n, 0.6), radius=radius)
                               for n in names])
        rows = int(np.ceil(len(names) / cols))
        self.gauges.arrange_in_grid(rows, cols, buff=(0.55, 0.45))
        h = self.gauges.height + 0.9 + (0.5 if title else 0)
        self.board = RoundedRectangle(corner_radius=0.15, width=max(width, self.gauges.width + 0.6), height=h,
                                      stroke_color=theme.INK, stroke_width=2.5, fill_color=theme.BG, fill_opacity=1)
        self.clip = RoundedRectangle(corner_radius=0.06, width=1.1, height=0.28, stroke_color=theme.INK,
                                     stroke_width=2.5, fill_color=theme.FAINT, fill_opacity=1)
        self.clip.move_to(self.board.get_top())
        self.gauges.move_to(self.board).shift(DOWN * (0.12 if not title else 0.32))
        self.add(self.board, self.clip, self.gauges)
        if title:
            self.title = label(title, size=theme.CAPTION, color=theme.INK).next_to(self.clip, DOWN, buff=0.15)
            self.add(self.title)

    def gauge(self, name: str) -> Gauge:
        for g in self.gauges:
            if g.name_str == name:
                return g
        raise KeyError(name)


# ---------------------------------------------------------- paper and network

def paper_figure(stem: str, height: float = 4.0, caption_text: str | None = None) -> Group:
    """Paper figure paper/figures/<stem>.png with a MUTED caption under it. .img, .cap"""
    img = ImageMobject(str(PAPER / "figures" / f"{stem}.png"))
    img.height = height
    g = Group(img)
    g.img = img
    g.cap = None
    if caption_text:
        g.cap = label(caption_text, size=theme.CAPTION, color=theme.MUTED).next_to(img, DOWN, buff=0.15)
        g.add(g.cap)
    return g


def fig_tag(text: str, color=theme.MUTED, size: int = theme.CAPTION) -> VGroup:
    """Readable tag for overlaying a (light) paper figure: dark plate, colored text and border."""
    t = label(text, size=size, color=color)
    box = RoundedRectangle(corner_radius=0.08, width=t.width + 0.28, height=t.height + 0.2, stroke_color=color,
                           stroke_width=2, fill_color=theme.BG, fill_opacity=0.92)
    return VGroup(box, t.move_to(box))


class InputDial(VGroup):
    """Small dial for network inputs (noise level, temperature). Pointer sweeps 225° (lo) -> -45° (hi)."""

    def __init__(self, text: str, color=theme.INK, value: float = 0.5, lo: float = 0.0, hi: float = 1.0,
                 tracker: ValueTracker | None = None, radius: float = 0.3, readout=None, **kw):
        super().__init__(**kw)
        self.tracker = tracker or ValueTracker(value)
        self.lo, self.hi = lo, hi
        self.face = Circle(radius=radius, stroke_color=color, stroke_width=3, fill_color=color, fill_opacity=0.12)
        self.c_pt = VectorizedPoint(ORIGIN)
        self.text = label(text, size=theme.SMALL, color=color).next_to(self.face, DOWN, buff=0.1)
        self.add(self.c_pt, self.face, self.text)

        def ptr():
            f = float(np.clip((self.tracker.get_value() - lo) / (hi - lo), 0, 1))
            a = np.radians(225 - 270 * f)
            c = self.c_pt.get_location()
            r = self.face.width / 2 * 0.8
            return Line(c, c + r * np.array([np.cos(a), np.sin(a), 0]), stroke_color=color, stroke_width=3)

        self.pointer = always_redraw(ptr)
        self.add(self.pointer)
        if readout:
            self.readout = always_redraw(lambda: label(readout(self.tracker.get_value()), size=theme.SMALL, color=color,
                                                       font=theme.MONO).next_to(self.face, UP, buff=0.08))
            self.add(self.readout)


class NetworkBox(VGroup):
    """INK network box (or U-Net 'U' shape) with InputDials stacked on its left.
    inputs: list of (text, color) or InputDial. .in_port(i), .out_port(), .dials, .body, .title"""

    def __init__(self, title: str = "network", inputs=(), width: float = 2.6, height: float = 1.7,
                 unet: bool = False, **kw):
        super().__init__(**kw)
        if unet:
            w, h, t = width, height, 0.42 * width / 2.6
            pts = [(-w / 2, h / 2), (-w / 2 + t, h / 2), (-0.18 * w, -h / 2 + t), (0.18 * w, -h / 2 + t),
                   (w / 2 - t, h / 2), (w / 2, h / 2), (0.24 * w, -h / 2), (-0.24 * w, -h / 2)]
            self.body = Polygon(*[np.array([x, y, 0]) for x, y in pts], stroke_color=theme.INK, stroke_width=3,
                                fill_color=theme.INK, fill_opacity=0.08)
            self.title = label(title, size=theme.CAPTION, color=theme.INK).next_to(self.body, UP, buff=0.12)
        else:
            self.body = RoundedRectangle(corner_radius=0.15, width=width, height=height, stroke_color=theme.INK,
                                         stroke_width=3, fill_color=theme.INK, fill_opacity=0.06)
            self.title = label(title, size=theme.CAPTION, color=theme.INK).move_to(self.body)
            if self.title.width > width - 0.3:
                self.title.scale_to_fit_width(width - 0.3)
        self.add(self.body, self.title)
        self.dials = VGroup()
        for inp in inputs:
            d = inp if isinstance(inp, InputDial) else InputDial(*inp)
            self.dials.add(d)
        if len(self.dials):
            self.dials.arrange(DOWN, buff=0.3).next_to(self.body, LEFT, buff=0.35)
            self.wires = VGroup(*[Line(d.face.get_right(), [self.body.get_left()[0], d.face.get_center()[1], 0],
                                       stroke_color=theme.MUTED, stroke_width=2) for d in self.dials])
            self.add(self.wires, self.dials)

    def in_port(self, i: int | None = None) -> np.ndarray:
        if i is None or not len(self.dials):
            return self.body.get_left()
        return self.dials[i].face.get_left()

    def out_port(self) -> np.ndarray:
        return self.body.get_right()


# ============================================================================ v2 stage plan
# Every recurring object has ONE home (position + size). Scenes move things between these homes
# and never improvise positions for them. Frame 14.22 x 8; content within x in [-6.6, 6.6],
# y in [CAPTION_TOP = -2.9, 3.6].

FRAME_W, FRAME_H = config.frame_width, config.frame_height

HOME_GRID, HOME_CELL = GRID_CENTER, CELL                  # centred grid: needles x -2.34..2.34, y -1.89..2.79
HOME_GRID_LEFT, HOME_CELL_LEFT = np.array([-3.8, 0.45, 0.0]), 0.5   # side grid: x -5.79..-1.81, y -1.31..2.21
HOME_UNDER_GRID_Y = -2.45                                  # chips / 'the XY model' line under the centred grid
HOME_TITLE_Y = 3.4                                         # title above the centred grid ('manifold-aware')
HOME_SIDE_X = 2.9                                          # left edge of a text column right of the centred grid

A_RADIUS_FRAC = 0.4                                        # A's TEAL circle = needle half-length = 0.4 cell
HOME_A_ZOOM_HOOK = 4.0                                     # hook beat 5 dive
HOME_A_ZOOM_NEEDLES = 2.2                                  # needles beats 1-5 (A's dial)
HOME_A_ZOOM = 3.5                                          # diffusion end -> flat -> blowup start (camera on A's pivot)
HOME_BLOWUP_END_ZOOM = 3.0                                 # blowup end -> circle start (A alone)

HOME_THERMO, HOME_THERMO_H = np.array([5.5, 0.35, 0.0]), 3.2   # full thermometer at the right edge
HOME_TEMP_CHIP = np.array([5.75, 3.3, 0.0])                # ORANGE 'T = 0.8' corner chip (vortices)
HOME_CLIPBOARD, HOME_CLIPBOARD_SCALE = np.array([4.75, 0.45, 0.0]), 0.8   # hook: beside the centred grid
HOME_CLIP_TR, HOME_CLIP_TR_SCALE = np.array([4.7, 2.3, 0.0]), 0.5         # measure beats 1-4: top right
HOME_CLIP_CHIP_SCALE = 0.32                                # corner chip, to_corner(UL, buff=0.3)
HOME_NET, HOME_NET_W, HOME_NET_H = np.array([5.05, 0.6, 0.0]), 2.2, 1.5    # network box body (dials on its left)
HOME_PLOT, HOME_PLOT_W, HOME_PLOT_H = np.array([3.5, 0.6, 0.0]), 4.6, 3.3  # small plot right of the side grid
HOME_GAUGE, HOME_GAUGE_R = np.array([4.6, 0.6, 0.0]), 0.95                 # one big gauge right of the centred grid
HOME_ENERGY_TOTAL = np.array([4.5, 0.45, 0.0])             # 'grid energy' readout right of the centred grid

# figure slots: (centre, max width, max height); place(fig, SLOT) scales to fit (caption included)
SLOT_FIG_MAIN = (np.array([1.35, 0.5, 0.0]), 5.6, 4.6)     # right two-thirds next to the side grid
SLOT_FIG_SMALL = (np.array([5.35, -1.35, 0.0]), 2.4, 2.0)  # small, lower right
SLOT_FIG_RIGHT = (np.array([3.35, 0.45, 0.0]), 6.3, 5.0)   # right half
SLOT_FIG_LEFT = (np.array([-3.35, 0.45, 0.0]), 6.3, 5.0)   # left half
SLOT_FIG_FULL = (np.array([0.0, 0.45, 0.0]), 12.6, 5.9)


def place(mob, slot):
    """Scale mob to fit a slot (centre, max_w, max_h) and move it there."""
    c, w, h = slot
    k = min(w / mob.width, h / mob.height)
    return mob.scale(k).move_to(c)


def grid_center(g: NeedleGrid) -> np.ndarray:
    return 0.5 * (g.site(0, 0) + g.site(g.n - 1, g.n - 1))


def home_grid(theta=None, where: str = "center", **kw) -> NeedleGrid:
    """NeedleGrid at a home: 'center' (HOME_GRID, cell 0.6) or 'left' (HOME_GRID_LEFT, cell 0.5)."""
    c, cell = (HOME_GRID, HOME_CELL) if where == "center" else (HOME_GRID_LEFT, HOME_CELL_LEFT)
    return NeedleGrid(xm.COLD if theta is None else theta, cell=cell, center=c, **kw)


def to_home(g: NeedleGrid, where: str = "left", *extra):
    """Animation: carry grid g (and `extra` mobs glued to it, e.g. its rings) to a home."""
    c, cell = (HOME_GRID, HOME_CELL) if where == "center" else (HOME_GRID_LEFT, HOME_CELL_LEFT)
    k, gc = cell / g.cell, grid_center(g)
    grp = VGroup(g, *extra)
    return grp.animate.scale(k, about_point=gc).shift(c - gc)


def set_camera(scene, width: float = None, center=ORIGIN):
    scene.camera.frame.set(width=width or FRAME_W).move_to(center)


def camera_to(scene, width: float = None, center=ORIGIN, run_time: float = 1.2, **kw):
    return scene.camera.frame.animate(run_time=run_time, rate_func=kw.pop("rate_func", smooth), **kw) \
        .set(width=width or FRAME_W).move_to(center)


def shrink(mob, zoom: float, about_point=None):
    """Build a prop at screen size, then shrink(prop, zoom) so it reads the same under a camera zoom
    (scales geometry AND stroke widths by 1/zoom). Not for always_redraw props."""
    mob.scale(1 / zoom, about_point=about_point)
    for m in mob.family_members_with_points():
        if isinstance(m, VMobject) and m.get_stroke_width():
            m.set_stroke(width=m.get_stroke_width() / zoom)
    return mob


def zlabel(text: str, zoom: float = 1.0, size: int = theme.BODY, color=theme.INK, **kw) -> Text:
    """label() that reads at `size` on screen while the camera is zoomed by `zoom`."""
    return label(text, size=size, color=color, **kw).scale(1 / zoom)


# ---------------------------------------------------------------- needle A, the dial

def a_circle(g: NeedleGrid, site=xm.A, color=MANIFOLD, stroke: float = 2.5) -> Circle:
    """TEAL circle through the needle's tip (radius = 0.4 cell): 'each needle lives on a circle'."""
    return Circle(radius=A_RADIUS_FRAC * g.cell, stroke_color=color, stroke_width=stroke).move_to(g.site(*site))


def a_dial(g: NeedleGrid, zoom: float = HOME_A_ZOOM_NEEDLES, angle: float = xm.A_DEG, site=xm.A,
           readout: bool = True, tick_labels: bool = True) -> TealDial:
    """A's TEAL dial (ticks 0/90/180/270, readout) sized for a camera zoomed by `zoom` on the site."""
    r = A_RADIUS_FRAC * g.cell
    d = TealDial(ORIGIN, r * zoom, angle=angle, readout=readout, tick_labels=tick_labels, stroke=4)
    shrink(d, zoom).shift(g.site(*site) - d.center)
    return d


def noise_blob(point, radius: float = 0.09, color=NOISE, seed: int = 3) -> VGroup:
    """Fuzzy PURPLE blob (a nudge of unknown direction) on a tip."""
    rng = np.random.default_rng(seed)
    p = np.asarray(point, float)
    g = VGroup(*[Circle(radius=radius * f, stroke_width=0, fill_color=color, fill_opacity=o).move_to(p)
                 for f, o in ((1.0, 0.18), (0.7, 0.25), (0.42, 0.45))])
    for _ in range(14):
        a, rr = rng.uniform(0, TAU), radius * np.sqrt(rng.uniform(0.1, 1.2))
        g.add(Dot(p + rr * np.array([np.cos(a), np.sin(a), 0]), radius=radius * 0.09, color=color,
                  fill_opacity=0.8))
    return g


class NumberLine360(VGroup):
    """MUTED straight number line 0..360 (ticks every 90). .x_of(deg), .dot(deg), .bracket(a, b, text).
    .as_circle(center, radius) gives the matching TEAL circle (0 deg first) for ReplacementTransform(line.track, ...)."""

    def __init__(self, width: float = 6.0, center=DOWN * 2.0, color=theme.MUTED, **kw):
        super().__init__(**kw)
        c = np.asarray(center, float)
        self.track = Line(c + LEFT * width / 2, c + RIGHT * width / 2, stroke_color=color, stroke_width=3)
        self.ticks = VGroup(*[Line(UP * 0.08, DOWN * 0.08, stroke_color=color, stroke_width=2).move_to(self.x_of(d))
                              for d in (0, 90, 180, 270, 360)])
        self.nums = VGroup(*[label(str(d), size=theme.SMALL, color=color).next_to(self.x_of(d), DOWN, buff=0.15)
                             for d in (0, 90, 180, 270, 360)])
        self.add(self.track, self.ticks, self.nums)

    def x_of(self, deg: float) -> np.ndarray:
        return self.track.point_from_proportion(float(np.clip(deg / 360.0, 0, 1)))

    def dot(self, deg: float, color=SPIN, radius: float = 0.08) -> Dot:
        return Dot(self.x_of(deg), radius=radius, color=color)

    def bracket(self, a: float, b: float, text: str, color=theme.INK, up: float = 0.3) -> VGroup:
        return bracket(self.x_of(a), self.x_of(b), text, color=color, up=up)

    @staticmethod
    def as_circle(center, radius: float, color=MANIFOLD, stroke: float = 4) -> Arc:
        return Arc(radius=radius, start_angle=0, angle=TAU, arc_center=np.asarray(center, float),
                   stroke_color=color, stroke_width=stroke)


def bracket(p0, p1, text: str = "", color=theme.INK, up: float = 0.3, size: int = theme.CAPTION,
            stroke: float = 3) -> VGroup:
    """Square bracket over the segment p0 -> p1 (offset `up`, negative = below) with a label."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    n = UP if up >= 0 else DOWN
    a, b = p0 + UP * up, p1 + UP * up
    br = VMobject(stroke_color=color, stroke_width=stroke).set_points_as_corners(
        [a - n * 0.12, a, b, b - n * 0.12])
    g = VGroup(br)
    if text:
        g.add(label(text, size=size, color=color).next_to(br, n, buff=0.1))
    return g


# ---------------------------------------------------------------- hook / needles furniture

CHIP_NAMES = ("the magnet", "the AI", "the circle")


def roadmap_chips(lit: int | None = 0) -> VGroup:
    chips = VGroup(*[chip(t, theme.INK if i == lit else theme.MUTED) for i, t in enumerate(CHIP_NAMES)])
    return chips.arrange(RIGHT, buff=0.5).move_to([0, HOME_UNDER_GRID_Y, 0])


def xy_label() -> Text:
    """'the XY model' name under the centred grid (needles end; unspoken)."""
    return label("the XY model", size=theme.BODY, color=theme.INK).move_to([0, HOME_UNDER_GRID_Y, 0])


def wraps_tag() -> VGroup:
    """TEAL 'wraps around' tag pinned top-right (needles beat 5 -> end of temperature)."""
    return chip("wraps around", MANIFOLD, size=theme.SMALL).to_corner(UR, buff=0.35)


def energy_total(theta=None, value: float | None = None) -> VGroup:
    v = xm.energy(xm.COLD if theta is None else theta) if value is None else value
    g = VGroup(label("grid energy", size=theme.CAPTION, color=theme.MUTED),
               label(f"{v:.1f}".replace("-", "−"), size=theme.HEADING, color=theme.INK, font=theme.MONO),
               label("sum of 128 bonds", size=theme.SMALL, color=theme.MUTED)).arrange(DOWN, buff=0.15)
    return g.move_to(HOME_ENERGY_TOTAL)


def mini_grid(theta, side: float = 1.2, frame: bool = True, dots: bool = False) -> VGroup:
    """Small vector needle grid (snapshots, mini-grids, thumbnails) in a FAINT frame. .grid"""
    n = np.asarray(theta).shape[0]
    g = NeedleGrid(theta, cell=side / n, center=ORIGIN, dot_opacity=0.35 if dots else 0.0)
    grp = VGroup(g)
    if frame:
        grp.add(Square(side + 0.12, stroke_color=theme.FAINT, stroke_width=2))
    grp.grid = g
    return grp


def model_card(which: str = "B", theta=None, side: float = 2.4, tag: str | None = None) -> VGroup:
    """The hook's 'model A' / 'model B' grid (same-looking grids). .grid, .name"""
    m = mini_grid(xm.COLD if theta is None else theta, side=side, dots=True)
    name = label(f"model {which}", size=theme.CAPTION, color=theme.INK).next_to(m, UP, buff=0.15)
    grp = VGroup(m, name)
    if tag:
        grp.add(label(tag, size=theme.SMALL, color=theme.MUTED).next_to(m, DOWN, buff=0.12))
    grp.grid, grp.name = m.grid, name
    return grp


def temp_chip(T: float = xm.T_COLD) -> VGroup:
    return chip(f"T = {t_str(T)}", HEAT).move_to(HOME_TEMP_CHIP)


def home_thermometer(T: float = xm.T_COLD, tracker: ValueTracker | None = None) -> Thermometer:
    tr = tracker or ValueTracker(T)
    th = Thermometer(tr, height=HOME_THERMO_H, center=HOME_THERMO)
    th.T = tr
    return th


# ---------------------------------------------------------------- clipboard homes

CLIP_ALL = GAUGE_NAMES + ("susceptibility",)


def home_clipboard(names=GAUGE_NAMES, values: dict | None = None, where: str = "home", cols: int = 2) -> Clipboard:
    """The hook's clipboard at a home: 'home' (beside centred grid), 'tr' (top right), 'chip' (UL corner).
    values: {gauge name: 0..1.3}; 'real' ticks sit at 0.6. 'susceptibility' is MUTED."""
    cb = Clipboard(names=names, colors={"energy jiggle": HEAT, "susceptibility": theme.MUTED}, cols=cols)
    for k, v in (values or {}).items():
        cb.gauge(k).tracker.set_value(v)
    if where == "home":
        cb.scale(HOME_CLIPBOARD_SCALE).move_to(HOME_CLIPBOARD)
    elif where == "tr":
        cb.scale(HOME_CLIP_TR_SCALE).move_to(HOME_CLIP_TR)
    else:
        cb.scale(HOME_CLIP_CHIP_SCALE).to_corner(UL, buff=0.3)
    return cb


def clipboard_chip(values: dict | None = None) -> Clipboard:
    """Clipboard corner chip (measure end -> diffusion -> flat; evidence). All five gauges on 'real'."""
    vals = {n: 0.6 for n in CLIP_ALL}
    vals.update(values or {})
    return home_clipboard(CLIP_ALL, vals, where="chip", cols=5)


def home_gauge(name: str = "energy jiggle", value: float = 0.6) -> Gauge:
    """One big gauge at HOME_GAUGE (sample end)."""
    g = Gauge(name, color=HEAT if name == "energy jiggle" else theme.INK, radius=HOME_GAUGE_R,
              name_size=theme.BODY, value=value)
    g.move_to(HOME_GAUGE)
    return g


# ---------------------------------------------------------------- energy line (measure, sample)

class EnergyLine(VGroup):
    """INK number line lo..hi for per-grid energies. .p(v), .dots(values), .avg_tick(values),
    .spread(values, color, text) (bracket over the dots' spread)."""

    def __init__(self, lo: float, hi: float, width: float = 5.0, center=ORIGIN, title: str = "energy",
                 ticks=None, fmt="{:.0f}", **kw):
        super().__init__(**kw)
        self.lo, self.hi = lo, hi
        c = np.asarray(center, float)
        self.track = Line(c + LEFT * width / 2, c + RIGHT * width / 2, stroke_color=theme.INK, stroke_width=2.5)
        self.add(self.track)
        self.tick_marks = VGroup()
        for t in (ticks if ticks is not None else np.linspace(lo, hi, 3)):
            p = self.p(t)
            self.tick_marks.add(Line(p + UP * 0.07, p + DOWN * 0.07, stroke_color=theme.INK, stroke_width=2),
                                label(fmt.format(t).replace("-", "−"), size=theme.SMALL, color=theme.MUTED)
                                .next_to(p, DOWN, buff=0.14))
        self.add(self.tick_marks)
        if title:
            self.title = label(title, size=theme.CAPTION, color=theme.MUTED).next_to(self.track, RIGHT, buff=0.2)
            self.add(self.title)

    def p(self, v: float) -> np.ndarray:
        return self.track.point_from_proportion(float(np.clip((v - self.lo) / (self.hi - self.lo), 0, 1)))

    def dots(self, values, color=SPIN, radius: float = 0.07, stack: bool = True) -> VGroup:
        g, used = VGroup(), []
        for v in values:
            p = self.p(v)
            lift = 0.0
            if stack:
                while any(abs(p[0] - q[0]) < 2 * radius and abs(lift - l) < 1e-6 for q, l in used):
                    lift += 2.1 * radius
                used.append((p, lift))
            g.add(Dot(p + UP * (0.16 + lift), radius=radius, color=color))
        return g

    def avg_tick(self, values, text: str = "average") -> VGroup:
        p = self.p(float(np.mean(values)))
        t = Line(p + DOWN * 0.12, p + UP * 0.55, stroke_color=WHITE, stroke_width=4)
        return VGroup(t, label(text, size=theme.SMALL, color=WHITE).next_to(t, UP, buff=0.08))

    def spread(self, values, color=HEAT, text: str = "jiggle", up: float = 1.15) -> VGroup:
        v = np.asarray(values, float)
        m, s = v.mean(), v.std()
        return bracket(self.p(m - s), self.p(m + s), text, color=color, up=up)


# ---------------------------------------------------------------- stiffness: plot, spring, twist

class StiffnessPlot(VGroup):
    """INK axes 'stiffness' vs 'temperature' (0..2), schematic curve, dotted ruler line 2T/pi and the
    crossing ring. Parts: .ax .curve .ruler .ruler_label .ring .ring_label .labels .schematic.
    Default size = HOME_PLOT (small, right of the side grid); pass width/height/center for a big one."""

    def __init__(self, width: float = HOME_PLOT_W, height: float = HOME_PLOT_H, center=HOME_PLOT,
                 curve: bool = True, ruler: bool = True, ring: bool = True, **kw):
        super().__init__(**kw)
        ax = Axes(x_range=[0, 2, 0.5], y_range=[0, 1.1, 0.5], x_length=width, y_length=height, tips=False,
                  axis_config={"color": theme.INK, "stroke_width": 2.5, "include_ticks": True, "tick_size": 0.06})
        ax.move_to(center)
        self.ax = ax
        xl = label("temperature", size=theme.CAPTION, color=theme.INK).next_to(ax.x_axis, DOWN, buff=0.38)
        yl = label("stiffness", size=theme.CAPTION, color=theme.INK).rotate(PI / 2).next_to(ax.y_axis, LEFT, buff=0.2)
        nums = VGroup(*[label(f"{t:.1f}", size=theme.SMALL, color=theme.MUTED).next_to(ax.c2p(t, 0), DOWN, buff=0.12)
                        for t in (0.5, 1.0, 1.5)])
        self.labels = VGroup(xl, yl, nums)
        self.schematic = label("schematic", size=theme.SMALL, color=theme.MUTED).next_to(ax.c2p(2, 0), UP, buff=0.12).align_to(ax.c2p(2, 0), RIGHT)
        self.add(ax, self.labels, self.schematic)
        self.curve = ax.plot(lambda t: float(xm.stiffness_curve(t)), x_range=[0.05, 1.95, 0.005],
                             color=theme.INK, stroke_width=4)
        Tm = 1.1 * np.pi / 2
        self.ruler = DashedLine(ax.c2p(0, 0), ax.c2p(Tm, 1.1), dash_length=0.08, stroke_color=theme.INK, stroke_width=3)
        self.ruler_label = label("Υ = 2T/π", size=theme.SMALL, color=theme.MUTED).next_to(ax.c2p(Tm, 1.1), RIGHT, buff=0.1)
        Tx = xm.crossing_T()
        self.cross_point = ax.c2p(Tx, float(xm.ruler(Tx)))
        self.ring = Circle(radius=0.2, stroke_color=WHITE, stroke_width=4).move_to(self.cross_point)
        self.ring_label = label("transition", size=theme.CAPTION, color=WHITE).next_to(self.ring, RIGHT, buff=0.12)
        if curve:
            self.add(self.curve)
        if ruler:
            self.add(self.ruler, self.ruler_label)
        if ring:
            self.add(self.ring, self.ring_label)

    def dots_at(self, Ts, color=theme.INK, radius: float = 0.07) -> VGroup:
        return VGroup(*[Dot(self.ax.c2p(t, float(xm.stiffness_curve(t))), radius=radius, color=color) for t in Ts])


def spring(p0, p1, coils: int = 7, amp: float = 0.14, color=theme.INK, stroke: float = 3) -> VMobject:
    """Zig-zag spring between p0 and p1. Compress / go slack with Transform(s, spring(p0, p1b, ...))."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    u = d / L
    nrm = np.array([-u[1], u[0], 0])
    k = 2 * coils
    pts = [p0, p0 + u * 0.08 * L]
    for i in range(1, k):
        pts.append(p0 + u * (0.08 * L + 0.84 * L * i / k) + nrm * amp * (1 if i % 2 else -1))
    pts += [p0 + u * 0.92 * L, p1]
    return VMobject(stroke_color=color, stroke_width=stroke).set_points_as_corners(pts)


def twist_handle(g: NeedleGrid, col: int = 0) -> VGroup:
    """INK handle gripping column `col` (s04 twist)."""
    top, bot = g.site(col, g.n - 1), g.site(col, 0)
    w = 0.7 * g.cell
    grip = RoundedRectangle(corner_radius=0.1, width=w, height=(top - bot)[1] + w, stroke_color=theme.INK,
                            stroke_width=3).move_to(0.5 * (top + bot))
    bar = Line(grip.get_left(), grip.get_left() + LEFT * 0.45, stroke_color=theme.INK, stroke_width=6)
    knob = Circle(radius=0.12, stroke_color=theme.INK, stroke_width=3, fill_color=theme.INK,
                  fill_opacity=1).move_to(bar.get_end())
    return VGroup(grip, bar, knob)


def pushback(g: NeedleGrid, strength: float = 1.0) -> VGroup:
    """Spring at the right edge + INK push-back arrow (length ~ strength, 1 = cold grid; ~0.1 = slack)."""
    x0 = g.get_right()[0] + 0.15
    y = grid_center(g)[1]
    s = spring([x0, y, 0], [x0 + 1.3 - 0.7 * strength, y, 0], coils=6, amp=0.04 + 0.12 * strength)
    a = Arrow([x0 + 0.4 + 0.9 * max(strength, 0.12), y - 0.55, 0], [x0 + 0.3, y - 0.55, 0], buff=0,
              stroke_width=5, color=theme.INK, max_tip_length_to_length_ratio=0.35)
    return VGroup(s, a)


# ---------------------------------------------------------------- flat space around needle A

def flat_picture(g: NeedleGrid, zoom: float = HOME_A_ZOOM, gain: float = 4.0, fuzzy: bool = True,
                 split: bool = True, labels: bool = True, site=xm.A) -> VGroup:
    """Flat-space picture around A's pivot at the needle's own scale (unit = A's TEAL radius),
    readable under camera zoom `zoom`. Parts: .plane (FlatPlane, .c2p) .tips (63 fuzzy SAND dots, B last)
    .kick (WHITE dot at FLAT_KICK) .pink (radial, 'back onto the circle') .yellow (along the circle)
    .corner (right-angle mark) .labels {flat, pink, yellow}. Arrows are drawn `gain` x longer (schematic)."""
    U = A_RADIUS_FRAC * g.cell * zoom                    # screen-size unit, shrunk at the end
    grp = VGroup()
    plane = FlatPlane(unit=U, center=ORIGIN, extent=1.7)
    plane.lines.set_z_index(-3)
    P = lambda xy: U * np.array([xy[0], xy[1], 0.0])
    others = [(c, r) for c in range(8) for r in range(8) if (c, r) not in (xm.A, xm.B)]
    off = np.random.default_rng(7).normal(0, 0.12, (len(others) + 1, 2)) if fuzzy else np.zeros((len(others) + 1, 2))
    tips = VGroup(*[Dot(P(xm.tip(xm.COLD[s]) + off[i]), radius=0.035, color=SPIN, fill_opacity=0.55)
                    for i, s in enumerate(others)],
                  Dot(P(xm.TIP_B + off[-1]), radius=0.055, color=SPIN))
    kick = Dot(P(xm.FLAT_KICK), radius=0.07, color=WHITE)
    rad, tan = xm.radial_tangential(xm.FLAT_KICK)
    k0 = P(xm.FLAT_KICK)
    pink = Arrow(k0, k0 + gain * P(rad), buff=0, stroke_width=6, color=OFFCIRCLE, max_tip_length_to_length_ratio=0.3)
    yel = Arrow(k0, k0 + gain * P(tan), buff=0, stroke_width=6, color=SCORE, max_tip_length_to_length_ratio=0.4)
    ur, ut = rad / np.linalg.norm(rad), tan / np.linalg.norm(tan)
    q = 0.12
    corner = VMobject(stroke_color=theme.INK, stroke_width=2).set_points_as_corners(
        [k0 + q * np.array([*ur, 0]), k0 + q * np.array([*(ur + ut), 0]), k0 + q * np.array([*ut, 0])])
    grp.add(plane, tips, kick)
    labs = {}
    if split:
        grp.add(pink, yel, corner)
    if labels:
        labs["flat"] = label("flat space", size=theme.BODY, color=theme.INK).next_to(P((0, 1.5)), LEFT, buff=0.2)
        labs["pink"] = label("back onto the circle", size=theme.CAPTION, color=OFFCIRCLE).next_to(k0, UR, buff=0.25)
        labs["yellow"] = label("turn: physics", size=theme.CAPTION, color=SCORE).next_to(k0 + gain * P(tan), DR, buff=0.12)
        grp.add(labs["flat"])
        if split:
            grp.add(labs["pink"], labs["yellow"])
    shrink(grp, zoom, about_point=ORIGIN)
    grp.shift(g.site(*site))
    grp.plane, grp.tips, grp.kick, grp.pink, grp.yellow, grp.corner, grp.labels = plane, tips, kick, pink, yel, corner, labs
    return grp


# ---------------------------------------------------------------- arcade screen and torus

class AngleSquare(VGroup):
    """The arcade screen: square of (angle of A, angle of B), both 0..360. .p(a, b), .dot,
    .edge_glow() (TEAL matching edge pairs with chevrons)."""

    def __init__(self, side: float = 3.6, center=RIGHT * 1.0 + UP * 0.45, a: float = xm.A_DEG, b: float = xm.B_DEG, **kw):
        super().__init__(**kw)
        c = np.asarray(center, float)
        self.side = side
        self.sq = Square(side, stroke_color=theme.INK, stroke_width=3).move_to(c)
        self.xlab = label("angle of A", size=theme.CAPTION, color=theme.INK).next_to(self.sq, DOWN, buff=0.38)
        self.ylab = label("angle of B", size=theme.CAPTION, color=theme.INK).rotate(PI / 2).next_to(self.sq, LEFT, buff=0.38)
        bl, br, tl = self.sq.get_corner(DL), self.sq.get_corner(DR), self.sq.get_corner(UL)
        self.nums = VGroup(label("0°", size=theme.SMALL, color=theme.MUTED).next_to(bl, DOWN, buff=0.1),
                           label("360°", size=theme.SMALL, color=theme.MUTED).next_to(br, DOWN, buff=0.1),
                           label("360°", size=theme.SMALL, color=theme.MUTED).next_to(tl, LEFT, buff=0.1))
        self.dot = Dot(self.p(a, b), radius=0.09, color=WHITE).set_z_index(3)
        self.add(self.sq, self.xlab, self.ylab, self.nums, self.dot)

    def p(self, a: float, b: float) -> np.ndarray:
        bl = self.sq.get_corner(DL)
        s = self.sq.width
        return bl + np.array([(a % 360) / 360 * s, (b % 360) / 360 * s, 0])

    def edge_glow(self, color=MANIFOLD) -> VGroup:
        sq = self.sq
        L, R, T, Bm = (sq.get_corner(DL), sq.get_corner(UL)), (sq.get_corner(DR), sq.get_corner(UR)), \
            (sq.get_corner(UL), sq.get_corner(UR)), (sq.get_corner(DL), sq.get_corner(DR))
        g = VGroup()
        for (p, q), n in ((L, 1), (R, 1), (T, 2), (Bm, 2)):
            ln = Line(p, q, stroke_color=color, stroke_width=7)
            mid, d = 0.5 * (p + q), (q - p) / np.linalg.norm(q - p)
            chev = VGroup(*[VMobject(stroke_color=color, stroke_width=4).set_points_as_corners(
                [mid + (k * 0.16 - 0.1) * d + np.cross(d, OUT) * 0.12, mid + (k * 0.16) * d,
                 mid + (k * 0.16 - 0.1) * d - np.cross(d, OUT) * 0.12]) for k in range(n)])
            g.add(VGroup(ln, chev))
        return g


def _rot(alpha, beta):
    ca, sa, cb, sb = np.cos(alpha), np.sin(alpha), np.cos(beta), np.sin(beta)
    Rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    Ry = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    return Rx @ Ry


def square_to_torus(u, v, t, S: float = 3.6):
    """Square coords u, v in [0, 1] (A angle, B angle) -> 3D. t in [0, 2]: 0..1 rolls the square into
    a tube (left edge meets right), 1..2 bends the tube so top meets bottom (a torus)."""
    t1, t2 = float(np.clip(t, 0, 1)), float(np.clip(t - 1, 0, 1))
    x0, y0 = (u - 0.5) * S, (v - 0.5) * S
    phi1 = t1 * TAU
    if phi1 < 1e-4:
        X, Z, R1 = x0, np.zeros_like(x0), 1e9
    else:
        R1 = S / phi1
        a = x0 / R1
        X, Z = R1 * np.sin(a), R1 * (1 - np.cos(a))
    stretch = 1 + 1.6 * t2
    y = y0 * stretch
    phi2 = t2 * TAU
    if phi2 < 1e-4:
        Y, Z2 = y, Z
    else:
        R2 = S * stretch / phi2
        zc = min(R1, 1e6)
        rho = R2 + (Z - zc)
        b = y / R2
        Y, Z2 = rho * np.sin(b), (zc - R2) + rho * np.cos(b)
    return np.stack([X, Y, Z2], axis=-1)


def torus_view(t):
    s = smooth(min(t / 2, 1))
    return _rot(np.radians(-28) * s, np.radians(62) * s)


def torus_mesh(t: float, center=RIGHT * 1.0 + UP * 0.45, nu: int = 36, nv: int = 18, S: float = 3.6,
               mark=(xm.A_DEG / 360, xm.B_DEG / 360), with_dot: bool = True) -> VGroup:
    """Fake-3D shaded mesh of the square rolling (t 0..1) and bending (t 1..2) into the torus, drawn
    in 2D (works in NarratedScene; no ThreeDScene). .mark_point = where (A, B) = (350, 10) sits.
    Animate with an always_redraw over a ValueTracker t, or Transform between t values."""
    us, vs = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)
    U, V = np.meshgrid(us, vs, indexing="ij")
    P = square_to_torus(U, V, t, S)
    M = torus_view(t)
    P = P @ M.T
    mid = 0.5 * (P.reshape(-1, 3).max(0) + P.reshape(-1, 3).min(0))
    P = P - mid
    light = np.array([-0.45, 0.55, 1.0])
    light /= np.linalg.norm(light)
    faces = []
    for i in range(nu):
        for j in range(nv):
            q = [P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]]
            n = np.cross(q[1] - q[0], q[3] - q[0])
            nn = np.linalg.norm(n)
            shade = abs(n @ light) / nn if nn > 1e-9 else 1.0
            faces.append((np.mean([p[2] for p in q]), q, shade))
    faces.sort(key=lambda f: f[0])
    g = VGroup()
    dark = ManimColor("#123A33")
    c = np.asarray(center, float)
    for _, q, sh in faces:
        pts = [np.array([p[0], p[1], 0]) + c for p in q]
        f = VMobject(stroke_color=interpolate_color(dark, MANIFOLD, 0.15), stroke_width=0.8,
                     fill_color=interpolate_color(dark, MANIFOLD, 0.25 + 0.75 * sh), fill_opacity=1)
        f.set_points_as_corners([*pts, pts[0]])
        g.add(f)
    g.mark_point = None
    if mark is not None:
        p = square_to_torus(np.array(mark[0]), np.array(mark[1]), t, S) @ M.T - mid
        g.mark_point = np.array([p[0], p[1], 0]) + c
        if with_dot:
            g.add(Dot(g.mark_point, radius=0.1, color=WHITE))
    return g


# ---------------------------------------------------------------- network furniture

def home_network(unet: bool = False, title: str | None = None, dials: bool = True) -> NetworkBox:
    """Network box at HOME_NET with PURPLE 'noise level' and ORANGE 'temperature' dials on its left."""
    inputs = [InputDial("noise level", NOISE, 0.5), InputDial("temperature", HEAT, 0.4)] if dials else []
    nb = NetworkBox(title or ("U-Net" if unet else "network"), inputs, width=HOME_NET_W, height=HOME_NET_H, unet=unet)
    nb.shift(HOME_NET - nb.body.get_center())
    if unet:
        nb.title.set_color(theme.MUTED)
    return nb


class EffortPie(VGroup):
    """Where the network's effort goes: PINK slice 'stay on the circle', YELLOW slice 'physics'.
    pink_frac 0.85 (flat, blowup) -> 0.0 (build). .yellow, .pink, .labels"""

    def __init__(self, pink_frac: float = 0.85, radius: float = 0.55, center=ORIGIN, labels: bool = True, **kw):
        super().__init__(**kw)
        c = np.asarray(center, float)
        pf = float(np.clip(pink_frac, 0, 1))
        y0 = PI / 2
        self.yellow = AnnularSector(inner_radius=0, outer_radius=radius, angle=TAU * (1 - pf) if pf < 1 else 1e-3,
                                    start_angle=y0, fill_color=SCORE, fill_opacity=1, stroke_width=0).move_arc_center_to(c)
        self.pink = AnnularSector(inner_radius=0, outer_radius=radius, angle=TAU * pf if pf > 0 else 1e-3,
                                  start_angle=y0 + TAU * (1 - pf), fill_color=OFFCIRCLE, fill_opacity=1 if pf > 0 else 0,
                                  stroke_width=0).move_arc_center_to(c)
        self.rim = Circle(radius=radius, stroke_color=theme.INK, stroke_width=2).move_to(c)
        self.add(self.yellow, self.pink, self.rim)
        self.labels = VGroup()
        if labels:
            if pf > 0:
                self.labels.add(label("stay on the circle", size=theme.SMALL, color=OFFCIRCLE).next_to(self.rim, DOWN, buff=0.12))
            self.labels.add(label("physics", size=theme.SMALL, color=SCORE).next_to(self.rim, UP, buff=0.12))
            self.add(self.labels)


# ---------------------------------------------------------------- paper figures, evidence

def crop_fig(stem: str, box, height: float) -> ImageMobject:
    """Crop paper/figures/<stem>.png to the fractional box (x0, y0, x1, y1), y measured from the top."""
    from PIL import Image
    im = Image.open(PAPER / "figures" / f"{stem}.png").convert("RGB")
    W, H = im.size
    x0, y0, x1, y1 = box
    m = ImageMobject(np.array(im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)))))
    m.height = height
    return m


def star(color, r: float = 0.15) -> Star:
    return Star(5, outer_radius=r, stroke_width=0, fill_color=color, fill_opacity=1)


FIG9_STYLE = {"mc": (theme.INK, "real simulation"), "mala": (OURS, "with polish"), "ode": (theme.MUTED, "smooth rewind only")}


class Fig9Plot(VGroup):
    """Fig. 9 re-drawn: 'transition temperature' vs 1 / (ln L)^2, .marks (points per size), straight fits to the
    infinite-grid edge (x = 0). .ax .marks .fits .labels .stars (star + value/name label + leader, by key)
    Default at HOME_PLOT (right of the side grid); star labels sit in the gap left of the axes."""

    def __init__(self, width: float = HOME_PLOT_W, height: float = HOME_PLOT_H, center=HOME_PLOT,
                 fits: bool = True, stars: bool = True, **kw):
        super().__init__(**kw)
        ax = Axes(x_range=[0, 0.26, 0.05], y_range=[0.86, 1.03, 0.02], x_length=width, y_length=height,
                  axis_config=dict(color=theme.INK, stroke_width=2, include_tip=False, include_ticks=False)).move_to(center)
        self.ax = ax
        xl = label("1 / (ln L)²  (bigger grids →)", size=theme.SMALL, color=theme.MUTED).next_to(ax, DOWN, buff=0.15)
        yl = label("transition temperature", size=theme.CAPTION, color=theme.INK).next_to(ax, UP, buff=0.12).align_to(ax, LEFT)
        src = label("Fig. 9, p. 12 (re-drawn)", size=theme.SMALL, color=theme.MUTED).next_to(xl, DOWN, buff=0.08).align_to(ax, RIGHT)
        self.labels = VGroup(xl, yl, src)
        self.add(ax, self.labels)
        xs = [float(xm.FIG9_X(L)) for L in xm.FIG9_SIZES]
        self.marks, self.fits = VGroup(), VGroup()
        for k, (b0, ys) in xm.FIG9.items():
            col = FIG9_STYLE[k][0]
            xx, yy = np.array(xs), np.array(ys)
            slope = np.sum(xx * (yy - b0)) / np.sum(xx * xx)
            for x, y in zip(xs, ys):
                m = (Square(0.11, stroke_width=0, fill_color=col, fill_opacity=1) if k == "mc" else
                     Dot(radius=0.065, color=col) if k == "mala" else
                     Triangle(stroke_width=0, fill_color=col, fill_opacity=1).scale(0.08))
                self.marks.add(m.move_to(ax.c2p(x, y)))
            self.fits.add(DashedLine(ax.c2p(0.255, b0 + slope * 0.255), ax.c2p(0, b0), stroke_color=col,
                                     stroke_width=3, dash_length=0.1))
        self.add(self.marks)
        if fits:
            self.add(self.fits)
        self.stars = {}
        offs = {"mc": 0.75, "mala": 0.0, "ode": -0.75}
        for k, (b0, _) in xm.FIG9.items():
            col, name = FIG9_STYLE[k]
            s = star(col).move_to(ax.c2p(0, b0))
            t = VGroup(label(f"{b0:.3f}", size=theme.BODY, color=col, font=theme.MONO),
                       label(name, size=theme.SMALL, color=col)).arrange(DOWN, buff=0.06, aligned_edge=RIGHT)
            t.move_to([0, ax.c2p(0, b0)[1] + offs[k], 0]).align_to(ax.c2p(0, 0) + LEFT * 0.45, RIGHT)
            ln = Line(t[0].get_right() + RIGHT * 0.08, s.get_center() + LEFT * 0.17, stroke_color=col, stroke_width=2)
            self.stars[k] = VGroup(s, t, ln)
        if stars:
            self.add(*self.stars.values())
