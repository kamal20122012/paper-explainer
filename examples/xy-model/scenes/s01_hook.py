import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402


def robot_head() -> VGroup:
    head = RoundedRectangle(corner_radius=0.18, width=1.1, height=0.85, stroke_color=theme.INK, stroke_width=3)
    eyes = VGroup(*[Dot(head.get_center() + np.array([s * 0.24, 0.1, 0]), radius=0.08, color=theme.INK)
                    for s in (-1, 1)])
    mouth = Line(head.get_center() + np.array([-0.22, -0.2, 0]), head.get_center() + np.array([0.22, -0.2, 0]),
                 stroke_color=theme.INK, stroke_width=3)
    ant = Line(head.get_top(), head.get_top() + UP * 0.25, stroke_color=theme.INK, stroke_width=3)
    knob = Dot(ant.get_end(), radius=0.07, color=theme.INK)
    ears = VGroup(*[Rectangle(width=0.1, height=0.3, stroke_color=theme.INK, stroke_width=2.5)
                    .next_to(head, s, buff=0) for s in (LEFT, RIGHT)])
    return VGroup(head, eyes, mouth, ant, knob, ears)


def soft_glow(center, radius: float) -> VGroup:
    """Soft white halo (stacked translucent discs) behind the needles: 'look here', no concept color yet."""
    g = VGroup(*[Circle(radius=radius * f, stroke_width=0, fill_color=WHITE, fill_opacity=0.07).move_to(center)
                 for f in (1.0, 0.8, 0.6, 0.4)])
    return g.set_z_index(-3)


def reading_order(g: NeedleGrid):
    """Needles top row first, left to right (how the eye reads a page)."""
    return [g.needle(c, r) for r in range(g.n - 1, -1, -1) for c in range(g.n)]


class Hook(NarratedScene):
    def construct(self):
        # hero:  the COLD 8x8 needle grid, then needle A inside it (the camera dives, no copies).
        # stage: grid at HOME_GRID; robot far left; clipboard at HOME_CLIPBOARD; model A/B as the grid
        #        and its twin side by side; camera dive to HOME_A_ZOOM_HOOK on A's pivot.
        # exit:  H.end_of_hook(): COLD grid at HOME_GRID, A's TEAL circle, roadmap chips (first lit), default camera.
        g = home_grid(xm.COLD)
        tag = illustration_tag().set_z_index(50)

        # 1. A grid of tiny compass needles, arriving in reading order.
        with self.beat() as b:
            self.play(FadeIn(g.dots), run_time=0.5)
            self.play(LaggedStart(*[FadeIn(n, scale=0.4) for n in reading_order(g)], lag_ratio=0.05),
                      run_time=b.duration * 0.6)
            self.play(FadeIn(tag), run_time=0.5)

        # 2. Suppose an AI drew it: robot, pencil line, glow on the two swirls, a question.
        with self.beat() as b:
            bot = robot_head().move_to([-5.2, 0.7, 0])
            ai = label("AI", size=theme.CAPTION, color=theme.INK).next_to(bot, DOWN, buff=0.2)
            pencil = DashedLine(bot.get_right() + RIGHT * 0.15, g.get_left() + LEFT * 0.15 + UP * 0.25,
                                stroke_color=theme.INK, stroke_width=2.5)
            self.play(FadeIn(VGroup(bot, ai), shift=RIGHT * 0.8), run_time=0.8)
            self.play(Create(pencil), run_time=0.7)
            glows = VGroup(*[soft_glow(g.point(x, y), 1.05 * g.cell) for x, y, _ in xm.defects(xm.COLD)])
            self.play(FadeIn(glows, scale=0.6), run_time=1.0)
            self.wait(0.4)
            q = label("?", size=64, color=theme.INK, weight="BOLD").move_to([0, 3.3, 0])
            self.play(FadeIn(q, shift=DOWN * 0.3, scale=1.4), run_time=0.7)

        # 3. The test is measurements: the question becomes a clipboard of blank gauges.
        with self.beat() as b:
            cb = home_clipboard()
            self.play(FadeOut(VGroup(bot, ai, pencil, glows), run_time=0.5),
                      q.animate(run_time=0.7).move_to(cb).scale(0.4).set_opacity(0))
            self.play(GrowFromPoint(cb, [0, 3.3, 0]), run_time=0.9)
            self.remove(q)
            for _ in range(2):
                self.play(*[gg.tracker.animate(rate_func=there_and_back).set_value(0.14) for gg in cb.gauges],
                          run_time=0.7)

        # 4. Two look-alike grids: B's energy-jiggle gauge swings far past 'real'; A's lands on it.
        with self.beat() as b:
            jB = cb.gauge("energy jiggle")
            cb.gauges.remove(jB)
            self.add(jB)
            cA, cB = np.array([-3.2, 1.0, 0]), np.array([3.2, 1.0, 0])
            k = 0.36 / g.cell
            self.play(FadeOut(cb), g.animate.scale(k).move_to(cA), run_time=1.0)
            gB = g.copy()
            self.add(gB)
            self.play(gB.animate.move_to(cB), run_time=1.0)
            nA = label("model A", size=theme.BODY, color=theme.INK).next_to(g, UP, buff=0.25)
            nB = label("model B", size=theme.BODY, color=theme.INK).next_to(gB, UP, buff=0.25)
            jA = Gauge("energy jiggle", color=HEAT, real=0.6, radius=0.5).scale(HOME_CLIPBOARD_SCALE * 1.5)
            jA.move_to(cA + DOWN * 2.45)  # built like the clipboard's gauge, so both read the same
            self.play(FadeIn(nA), FadeIn(nB), FadeIn(jA),
                      jB.animate.scale(0.6 / 0.4).move_to(cB + DOWN * 2.45), run_time=0.9)
            self.play(jA.tracker.animate.set_value(0.6), jB.tracker.animate.set_value(1.28),
                      run_time=max(1.6, b.duration * 0.35), rate_func=smooth)
            self.play(Indicate(jB.real_tick, color=WHITE, scale_factor=1.3), run_time=0.8)

        # 5. Model A slides home; the camera dives into needle A; its tip draws the circle it lives on.
        with self.beat() as b:
            for m in (jA, jB):
                m.arc.clear_updaters()
                m.pointer.clear_updaters()
            self.play(FadeOut(VGroup(gB, nA, nB, jA, jB)), to_home(g, "center"), run_time=1.0)
            pA = g.site(*xm.A)
            self.play(camera_to(self, FRAME_W / HOME_A_ZOOM_HOOK, pA, run_time=1.4),
                      g.fade_needles(0.35, keep=[xm.A], run_time=1.4))
            # DELIGHT: A's tip sweeps one slow full turn, laying the TEAL circle down behind it.
            R = A_RADIUS_FRAC * g.cell
            s = ValueTracker(0.0)
            trail = always_redraw(lambda: Arc(radius=R, start_angle=np.radians(xm.A_DEG),
                                              angle=np.radians(max(s.get_value(), 0.01)), arc_center=pA,
                                              stroke_color=MANIFOLD, stroke_width=2.5))
            nA_ = g.needle(*xm.A)
            nA_.add_updater(lambda m: m.set_angle(xm.A_DEG + s.get_value()))
            self.add(trail)
            self.wait(0.3)
            self.play(s.animate.set_value(360), run_time=max(2.6, b.duration * 0.45), rate_func=smooth)
            nA_.clear_updaters()
            nA_.set_angle(xm.A_DEG)
            trail.clear_updaters()
            self.remove(s)
            circ = a_circle(g)
            self.remove(trail)
            self.add(circ)
            cite = zlabel("Jha, 2026, arXiv 2602.07548", HOME_A_ZOOM_HOOK, size=theme.CAPTION, color=theme.MUTED)
            cite.move_to(pA + UP * (3.45 / HOME_A_ZOOM_HOOK))
            plate = BackgroundRectangle(cite, color=theme.BG, fill_opacity=0.9, buff=0.03)
            citeg = VGroup(plate, cite).set_z_index(50)
            self.play(FadeIn(citeg), run_time=0.6)
            self.wait(1.0)

        # 6. Back out to the whole grid; the circle stays; the roadmap chips line up, the first lights.
        with self.beat() as b:
            t = H.end_of_hook()
            self.play(H.end_of_hook().camera_anim(self, run_time=1.4), FadeOut(citeg, run_time=0.4),
                      g.fade_needles(1.0, run_time=1.4))
            dim = roadmap_chips(lit=None)
            self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in dim], lag_ratio=0.3),
                      run_time=max(1.2, b.duration * 0.35))
            self.play(ReplacementTransform(dim[0], t.chips[0]), run_time=0.6)
            self.play(FadeOut(tag), run_time=0.5)
            print("HANDOFF hook:", H.mismatch(self, t))
