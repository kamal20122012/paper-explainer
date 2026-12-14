import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402


def H_log(sid, issues):
    """Drafting aid: append the end-frame handoff check to $HANDOFF_LOG when set (stdout is captured by the CLI)."""
    import os
    if os.environ.get("HANDOFF_LOG"):
        with open(os.environ["HANDOFF_LOG"], "a") as f:
            f.write(f"{sid}: {issues}\n")

ZV = 2.5                                   # camera zoom for the square walks
V_LOOP, AV_LOOP = xm.LOOP_SQUARE, xm.AV_LOOP
SWIRL_SITES = sorted({*V_LOOP, *AV_LOOP})
HUD_OFF = np.array([1.75, 0.3, 0.0])       # side dial, relative to the camera centre


def live_chip(T: ValueTracker):
    """ORANGE corner chip 'T = 0.8' that follows a tracker (same look as kit temp_chip)."""
    return always_redraw(lambda: temp_chip(T.get_value()))


class DialHUD(VGroup):
    """Small TEAL side dial that copies a needle's direction while the walker passes (world size for zoom ZV).
    .walk (cumulative turn, deg), .base (start angle); pointer + white trail are live."""

    def __init__(self, center, base: float, title: str = "needle under the dot"):
        super().__init__()
        c = np.asarray(center, float)
        self.c_pt = VectorizedPoint(c)
        R = 0.42
        self.R = R
        self.walk, self.base = ValueTracker(0.0), ValueTracker(base)
        self.panel = RoundedRectangle(corner_radius=0.06, width=1.55, height=1.95, stroke_color=theme.FAINT,
                                      stroke_width=1.2, fill_color=theme.BG, fill_opacity=0.94).move_to(c + DOWN * 0.18)
        self.dial = Circle(radius=R, stroke_color=MANIFOLD, stroke_width=3).move_to(c)
        self.title = zlabel(title, ZV, theme.CAPTION, theme.MUTED).next_to(self.dial, UP, buff=0.1)
        self.pointer = always_redraw(lambda: Needle(self.c_pt.get_location(), 0.9 * R,
                                                    self.base.get_value() + self.walk.get_value(),
                                                    centered=False, stroke=3.5, tip_len=0.09))
        self.trail = always_redraw(lambda: Arc(radius=0.55 * R, start_angle=np.radians(self.base.get_value()),
                                               angle=np.radians(self.walk.get_value()) + 1e-4,
                                               arc_center=self.c_pt.get_location(), stroke_color=WHITE,
                                               stroke_width=2.5))
        self.counter = always_redraw(lambda: self.make_counter(f"turned  {self.walk.get_value():+.0f}°"))
        self.add(self.c_pt, self.panel, self.dial, self.title, self.trail, self.pointer, self.counter)

    def make_counter(self, text, color=theme.INK):
        return zlabel(text, ZV, theme.CAPTION, color, font=theme.MONO).move_to(
            self.c_pt.get_location() + DOWN * (self.R + 0.2))

    def freeze(self):
        for m in (self.pointer, self.trail, self.counter):
            m.clear_updaters()


class Vortices(NarratedScene):
    def construct(self):
        # hero  : b1-2 the walk around one square (side dial turns a full circle); b3 the bound pair vs free swirls;
        #         b4-6 the twisted grid's push-back, which becomes the stiffness curve.
        # stage : COLD grid at HOME_GRID (from temperature); camera dives to zoom 2.5 on the squares, side dial is a HUD
        #         riding with the camera; ORANGE corner chip HOME_TEMP_CHIP; grid carried to HOME_GRID_LEFT for the plot.
        # exit  : end_of_vortices(): COLD grid at HOME_GRID_LEFT + StiffnessPlot (curve, ruler, ring), default camera.
        h = H.end_of_temperature(self)
        g = h.grid
        T = ValueTracker(xm.T_COLD)
        tag = illustration_tag(corner=UL)

        def walk(hud, loop, rt):
            turns = xm.loop_turns(g.theta, loop)
            dot = Dot(g.site(*loop[0]), radius=0.05, color=WHITE).set_z_index(5)
            ring = g.ring(*loop[0], radius=0.17, stroke=2.5).set_z_index(5)
            path = Polygon(*[g.site(*p) for p in loop[:-1]], stroke_color=WHITE, stroke_width=2,
                           stroke_opacity=0.5).set_z_index(-1)
            self.play(FadeIn(dot), Create(ring), Create(path), run_time=0.5)
            seg = rt / (len(loop) - 1)
            for i in range(1, len(loop)):
                self.play(dot.animate.move_to(g.site(*loop[i])), ring.animate.move_to(g.site(*loop[i])),
                          hud.walk.animate.set_value(turns[i]), run_time=seg, rate_func=smooth)
            return VGroup(dot, ring, path)

        # 1. Thermometer folds into the corner chip; dive into the vortex square; the walk; DELIGHT full turn.
        with self.beat() as b:
            th = h.thermometer
            th.fill.clear_updaters()
            th.readout.clear_updaters()
            chip0 = temp_chip(xm.T_COLD)
            self.play(ReplacementTransform(VGroup(th, h.marker, h.question), chip0), FadeOut(h.wraps),
                      FadeIn(tag), run_time=0.9)
            self.remove(chip0)
            tchip = live_chip(T)
            self.add(tchip)
            sq = g.point(2.5, 3.5)
            cam = sq + RIGHT * 0.95
            hud = DialHUD(cam + HUD_OFF, g.theta[V_LOOP[0]])
            self.play(camera_to(self, FRAME_W / ZV, cam, run_time=1.4),
                      g.fade_needles(0.3, keep=SWIRL_SITES, run_time=1.4))
            self.play(FadeIn(hud), run_time=0.5)
            trail = walk(hud, V_LOOP, b.duration * 0.5)
            hud.counter.clear_updaters()
            done = hud.make_counter("turns: 1")
            self.play(ReplacementTransform(hud.counter, done), run_time=0.3)
            hud.counter = done
            self.wait(1.0)                                   # hold on the closed circle

        # 2. RED vortex; pan to the mirror square; same walk ends at -1; BLUE antivortex.
        with self.beat() as b:
            marks = defect_markers(g, labels=True)
            vtx, avx = marks.vortices[0], marks.antivortices[0]
            assert [m.xy for m in (vtx[0], avx[0])] == [(2.5, 3.5), (4.5, 3.5)]
            vname = hud.make_counter("vortex", VORTEX).shift(DOWN * 0.2)
            self.play(FadeOut(trail), GrowFromCenter(vtx), FadeIn(vname, shift=UP * 0.05), run_time=0.8)
            self.wait(0.8)
            pan = g.point(4.5, 3.5) - sq
            hud.freeze()
            self.play(camera_to(self, FRAME_W / ZV, cam + pan, run_time=1.2),
                      VGroup(hud, vname).animate.shift(pan), run_time=1.2)
            hud2 = DialHUD(cam + pan + HUD_OFF, g.theta[AV_LOOP[0]])
            self.play(FadeOut(hud), FadeOut(vname), FadeIn(hud2), run_time=0.4)
            trail = walk(hud2, AV_LOOP, b.duration * 0.3)
            hud2.counter.clear_updaters()
            done = hud2.make_counter("turns: −1")
            aname = hud2.make_counter("antivortex", ANTIVORTEX).shift(DOWN * 0.2)
            self.play(ReplacementTransform(hud2.counter, done), FadeOut(trail), GrowFromCenter(avx),
                      FadeIn(aname, shift=UP * 0.05), run_time=0.7)
            hud2.counter = done
            hud2.freeze()

        # 3. Back out: the pair is tied like dancers; heat to 1.3, they let go: 10 and 10.
        with self.beat() as b:
            self.play(FadeOut(hud2), FadeOut(aname), self.unfocus(run_time=1.3), g.fade_needles(1.0, run_time=1.3))
            p1, p2 = vtx.get_center(), avx.get_center()

            def tie_pts(k):
                a = (p1 + p2) / 2 - (p2 - p1) / 2 * k
                bb = (p1 + p2) / 2 + (p2 - p1) / 2 * k
                n_z = 11
                return [a + (bb - a) * i / (n_z - 1) + (UP * 0.07 * (1 if i % 2 else -1) if 0 < i < n_z - 1 else 0)
                        for i in range(n_z)]
            tie = VMobject(stroke_color=WHITE, stroke_width=4).set_points_as_corners(tie_pts(0.7)).set_z_index(3)
            self.play(Create(tie), run_time=0.6)
            # the dancers lean apart, the elastic holds them, they snap back
            self.play(vtx.animate.shift(LEFT * 0.18), avx.animate.shift(RIGHT * 0.18),
                      tie.animate.set_points_as_corners(tie_pts(1.05)), run_time=0.7)
            self.play(vtx.animate.shift(RIGHT * 0.18), avx.animate.shift(LEFT * 0.18),
                      tie.animate.set_points_as_corners(tie_pts(0.7)), run_time=0.35, rate_func=rush_into)
            self.wait(0.5)
            hot = defect_markers(g, theta=xm.HOT, labels=False)
            nv, na = len(hot.vortices), len(hot.antivortices)
            assert (nv, na) == xm.count_defects(xm.HOT) == (10, 10)
            self.play(T.animate.set_value(xm.T_HOT), g.turn_to(xm.HOT), FadeOut(tie), FadeOut(marks, scale=0.6),
                      run_time=1.6)
            self.play(LaggedStart(*[GrowFromCenter(m) for m in hot], lag_ratio=0.08), run_time=1.6)
            cnt = VGroup(label(f"vortices: {nv}", size=theme.BODY, color=VORTEX, font=theme.MONO),
                         label(f"antivortices: {na}", size=theme.BODY, color=ANTIVORTEX, font=theme.MONO)
                         ).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([-4.75, 1.3, 0])
            self.play(FadeIn(cnt, shift=RIGHT * 0.15), run_time=0.6)
            bkt = label("BKT transition", size=theme.CAPTION, color=theme.MUTED)
            ctx = label("context: Nobel Prize in Physics 2016;\nnot from the paper", size=theme.SMALL,
                        color=theme.MUTED)
            asides = VGroup(bkt, ctx).arrange(DOWN, aligned_edge=LEFT, buff=0.15).move_to([-4.75, -0.6, 0])
            asides.align_to(cnt, LEFT)
            self.play(FadeIn(asides), run_time=0.5)

        # 4. Back to cool; grab the left edge and twist; the twist ripples across; the spring pushes back.
        with self.beat() as b:
            self.play(T.animate.set_value(xm.T_COLD), g.turn_to(xm.COLD), FadeOut(hot), FadeOut(cnt), FadeOut(asides),
                      run_time=1.2)
            handle = twist_handle(g)
            self.play(FadeIn(handle, shift=RIGHT * 0.2), run_time=0.6)
            s = ValueTracker(0.0)
            k = ValueTracker(0.0)
            base, target = xm.COLD.copy(), xm.twisted()
            delta = xm.wrap(target - base)

            def ripple(m):
                u = s.get_value()
                for c in range(g.n):
                    f = float(np.clip((u - c / 12) * 2.4, 0, 1))      # column c starts later: a ripple
                    for r in range(g.n):
                        g.needle(c, r).set_angle(base[c, r] + delta[c, r] * smooth(f))
            g.add_updater(ripple)
            spr = always_redraw(lambda: pushback(g, k.get_value()))
            self.add(spr)
            self.play(s.animate.set_value(1.0), run_time=2.2, rate_func=linear)
            self.play(k.animate.set_value(1.0), run_time=1.0)
            g.remove_updater(ripple)
            g.theta = target.copy()

        # 5. Heat sweep: the push-back collapses past 0.9; the spring's lengths drop as dots onto the plot.
        with self.beat() as b:
            P = StiffnessPlot()
            ylab = P.labels[1]
            self.play(to_home(g, "left", handle), run_time=1.0)
            self.play(FadeIn(VGroup(P.ax, P.labels[0], P.labels[2], P.schematic)), run_time=0.6)
            s08 = float(xm.stiffness_curve(xm.T_COLD))
            dots = VGroup()
            for Ti in (0.5, 0.8, 0.95, 1.1, 1.3, 1.6):
                anims = [T.animate.set_value(Ti), k.animate.set_value(float(xm.stiffness_curve(Ti)) / s08)]
                if Ti == 1.1:
                    anims.append(g.turn_to(xm.HOT))
                self.play(*anims, run_time=0.45)
                d = P.dots_at([Ti])[0]
                d0 = d.copy().move_to(spr[0].get_end())           # the dot leaves the spring's free end
                self.play(ReplacementTransform(d0, d), run_time=0.3)
                dots.add(d)
            self.play(Create(P.curve), run_time=1.0)
            self.play(FadeIn(ylab, shift=RIGHT * 0.15), FadeOut(dots), run_time=0.6)

        # 6. Theory's ruler; the crossing is the transition. Grid cools back for the handoff.
        with self.beat() as b:
            spr.clear_updaters()
            self.play(T.animate.set_value(xm.T_COLD), g.turn_to(xm.COLD), FadeOut(handle), FadeOut(spr), run_time=0.9)
            tchip.clear_updaters()
            self.play(FadeOut(tchip), FadeOut(tag), run_time=0.4)
            self.play(Create(P.ruler), run_time=b.duration * 0.25)
            self.play(FadeIn(P.ruler_label), run_time=0.4)
            self.wait(0.4)
            self.play(Create(P.ring), FadeIn(P.ring_label, shift=LEFT * 0.1), run_time=0.8)
            self.remove(*[m for m in self.mobjects if isinstance(m, ValueTracker)])   # bookkeeping, not frame
            t = H.end_of_vortices()
            H_log("vortices", H.mismatch(self, t))
