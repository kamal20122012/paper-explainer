import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402

F6_BOX = (0.515, 0.0, 1.0, 1.0)
LINE_X = -0.75                     # left edge of the recap column right of the side grid
LINE_SIZE = 23


def open_box(s: float = 0.3, color=theme.MUTED) -> Square:
    return Square(s, stroke_color=color, stroke_width=2.5)


def cross(at, s: float = 0.14, color=theme.INK, stroke: float = 4) -> VGroup:
    at = np.asarray(at, float)
    return VGroup(Line(at + UL * s, at + DR * s, stroke_color=color, stroke_width=stroke),
                  Line(at + DL * s, at + UR * s, stroke_color=color, stroke_width=stroke))


def recap_line(text: str, y: float) -> Text:
    t = label(text, size=LINE_SIZE, color=theme.INK)
    return t.move_to([0, y, 0]).align_to([LINE_X + 0.95, 0, 0], LEFT)


class LimitsAndRecap(NarratedScene):
    def construct(self):
        # hero:  the polished grid, our constant companion, ending as needle A making one full turn on its circle.
        # stage: grid at HOME_GRID_LEFT while limits are read (cards in the right two-thirds); HOME_GRID for the
        #        blueprint and the finale; recap lines in a column right of the side grid.
        # exit:  last scene: full 8x8 COLD grid at HOME_GRID, camera at rest.
        h = H.end_of_evidence(self)
        g, cb, f9 = h.grid, h.clipboard, h.fig9

        # 1. The evidence files into a stack; the fine print.
        with self.beat() as b:
            th = 0.62
            f6 = crop_fig("p10_0", F6_BOX, th)
            f2 = paper_figure("p07_2", height=th).img
            f7 = paper_figure("p11_0", height=th).img
            slot9 = Rectangle(width=th * 1.39, height=th, stroke_width=0)
            top = Group(f6, f2, f7, slot9).arrange(RIGHT, buff=0.15)
            f11 = paper_figure("p13_1", height=0.6).img
            f12 = paper_figure("p14_0", height=0.6).img
            low = Group(f11, f12).arrange(RIGHT, buff=0.15)
            low_l = VGroup(label("energy and susceptibility", size=theme.SMALL, color=theme.MUTED),
                           label("also match, p. 12–14", size=theme.SMALL, color=theme.MUTED)).arrange(DOWN, buff=0.05)
            stack = Group(top, low, low_l).arrange(DOWN, buff=0.2).move_to([4.45, 1.85, 0])
            for m in (f11, f12):
                m.set_opacity(0.55)
            frame9 = SurroundingRectangle(slot9, buff=0.0, stroke_color=theme.FAINT, stroke_width=2)
            self.play(f9.animate.scale_to_fit_height(th).move_to(slot9), FadeIn(frame9), FadeOut(cb), run_time=1.1)
            self.play(LaggedStart(*[FadeIn(m, shift=DOWN * 0.2) for m in (f6, f2, f7)], lag_ratio=0.2),
                      FadeIn(low, shift=DOWN * 0.2), FadeIn(low_l), run_time=1.0)
            rows = VGroup(*[label(s, size=theme.BODY, color=theme.INK) for s in
                            ("single author", "arXiv preprint", "XY model only", "trained on 64 × 64")])
            rows.arrange(DOWN, aligned_edge=LEFT, buff=0.28)
            dots = VGroup(*[Dot(radius=0.05, color=theme.INK).next_to(r, LEFT, buff=0.22) for r in rows])
            inner = VGroup(dots, rows)
            card = RoundedRectangle(corner_radius=0.15, width=inner.width + 0.9, height=inner.height + 0.7,
                                    stroke_color=theme.INK, stroke_width=2.5)
            head = label("the fine print", size=theme.CAPTION, color=theme.MUTED)
            VGroup(head, card).arrange(DOWN, buff=0.15).move_to([0.85, -0.45, 0])
            inner.move_to(card)
            self.play(Create(card), FadeIn(head), run_time=0.6)
            self.play(LaggedStart(*[FadeIn(VGroup(d, r), shift=RIGHT * 0.2) for d, r in zip(dots, rows)],
                                  lag_ratio=0.35), run_time=max(1.5, b.duration * 0.4))
        stack_all = Group(stack, f9, frame9)

        # 2. The flat rival differs in more than the circle.
        with self.beat() as b:
            self.play(FadeOut(VGroup(card, inner, head)), FadeOut(stack_all), run_time=0.6)
            xs_box = (1.85, 5.15)
            ys = (1.15, 0.3, -0.55)
            boxes = VGroup(*[RoundedRectangle(corner_radius=0.12, width=2.8, height=2.6, stroke_color=theme.INK,
                                              stroke_width=2.5).move_to([x, 0.3, 0]) for x in xs_box])
            heads = VGroup(label("flat-space model", size=theme.CAPTION, color=theme.MUTED).next_to(boxes[0], UP, buff=0.15),
                           label("this paper", size=theme.CAPTION, color=theme.INK).next_to(boxes[1], UP, buff=0.15))
            self.play(Create(boxes), FadeIn(heads), run_time=0.7)
            data = [("geometry", "flat plane", "circles"),
                    ("noise schedule", "DDPM schedule", "wrapped, own schedule"),
                    ("rewind", "DDPM steps", "smooth rewind + polish")]
            cells = VGroup()
            for (name, a, c), y in zip(data, ys):
                row = VGroup(label(name, size=theme.CAPTION, color=theme.INK).move_to([0, y, 0]).align_to([-1.45, 0, 0], LEFT),
                             label(a, size=theme.SMALL, color=theme.INK).move_to([xs_box[0], y, 0]),
                             label("≠", size=theme.BODY, color=theme.INK).move_to([(xs_box[0] + xs_box[1]) / 2, y, 0]),
                             label(c, size=theme.SMALL, color=theme.INK).move_to([xs_box[1], y, 0]))
                cells.add(row)
                self.play(FadeIn(row, shift=RIGHT * 0.15), run_time=0.6)
            obs = label("our observation: three changes at once, not one", size=theme.CAPTION, color=theme.MUTED) \
                .next_to(boxes, DOWN, buff=0.3)
            self.play(FadeIn(obs), *[Indicate(r[2], color=theme.INK) for r in cells], run_time=0.9)

        # 3. The polish carries real weight: 0.893 with it, 0.871 without, beside Fig. 10.
        with self.beat() as b:
            self.play(FadeOut(VGroup(boxes, heads, cells, obs)), run_time=0.5)
            f10 = paper_figure("p13_0", height=2.3, caption_text="Fig. 10: the jiggle across sizes").move_to([0.95, 0.55, 0])
            rows = VGroup()
            for val, txt, col in (("0.893", "with polish", OURS), ("0.871", "without polish", theme.MUTED)):
                rows.add(VGroup(star(col, 0.16), VGroup(label(val, size=theme.HEADING, color=col, font=theme.MONO),
                                                       label(txt, size=theme.CAPTION, color=col))
                                .arrange(DOWN, aligned_edge=LEFT, buff=0.05)).arrange(RIGHT, buff=0.25))
            rows.arrange(DOWN, aligned_edge=LEFT, buff=0.45).move_to([5.0, 0.7, 0])
            ref = label("real simulation 0.902", size=theme.SMALL, color=theme.INK).next_to(rows, UP, buff=0.35) \
                .align_to(rows, LEFT)
            self.play(FadeIn(f10), run_time=0.7)
            self.play(FadeIn(ref), GrowFromCenter(rows[0][0]), FadeIn(rows[0][1]), run_time=0.7)
            self.play(GrowFromCenter(rows[1][0]), FadeIn(rows[1][1]), run_time=0.7)
            slip = label("without polish, both slip", size=theme.CAPTION, color=theme.INK) \
                .next_to(rows, DOWN, buff=0.4).align_to(rows, LEFT)
            self.play(FadeIn(slip), Circumscribe(rows[1], color=theme.MUTED), run_time=1.0)

        # 4. What isn't there: three open boxes.
        with self.beat() as b:
            self.play(FadeOut(Group(f10, rows, ref, slip)), run_time=0.5)
            ttl = label("not in the paper", size=theme.BODY, color=theme.INK)
            items = VGroup(*[VGroup(open_box(), label(s, size=theme.BODY, color=theme.MUTED)).arrange(RIGHT, buff=0.3)
                             for s in ("vortex counts vs temperature", "error bars", "speed vs Monte Carlo")])
            items.arrange(DOWN, aligned_edge=LEFT, buff=0.35)
            q = label("“... though not completely accurately”  (p. 8)", size=theme.CAPTION, color=theme.MUTED)
            VGroup(ttl, items, q).arrange(DOWN, buff=0.45).move_to([2.2, 0.45, 0])
            ttl.align_to(items, LEFT); q.align_to(items, LEFT)
            self.play(FadeIn(ttl), run_time=0.4)
            self.play(LaggedStart(*[FadeIn(i, shift=RIGHT * 0.2) for i in items], lag_ratio=0.5),
                      run_time=max(1.6, b.duration * 0.45))
            self.play(FadeIn(q), run_time=0.6)

        # 5. A blueprint: the ringed grid from the circle scene returns to centre.
        with self.beat() as b:
            self.play(FadeOut(VGroup(ttl, items, q)), run_time=0.5)
            self.play(g.turn_to(xm.COLD), run_time=0.8)
            self.play(to_home(g, "center"), run_time=1.1)
            rings = g.circles()
            self.play(LaggedStart(*[Create(r) for r in rings], lag_ratio=0.01), run_time=1.0)
            bp = label("“a blueprint for modeling more complex continuous symmetries”  (p. 14)", size=theme.CAPTION,
                       color=theme.MUTED).move_to([0, HOME_UNDER_GRID_Y, 0])
            self.play(FadeIn(bp), run_time=0.7)

        # 6. Recap 1: the grid heats up; its vortex pair comes apart.
        with self.beat() as b:
            self.play(FadeOut(bp), FadeOut(rings), run_time=0.4)
            self.play(to_home(g, "left"), run_time=0.9)
            rec = label("Recap", size=theme.HEADING, color=theme.INK).move_to([LINE_X, 2.95, 0], aligned_edge=LEFT)
            l1 = recap_line("needles agree, heat shakes, pairs split near 0.9", 1.95)
            mk = defect_markers(g, xm.COLD, opacity=0.75)
            self.play(FadeIn(rec), FadeIn(l1, shift=RIGHT * 0.2), FadeIn(mk), run_time=0.8)
            self.play(g.turn_to(xm.HOT), mk.vortices.animate.shift(LEFT * 1.0 * g.cell),
                      mk.antivortices.animate.shift(RIGHT * 1.0 * g.cell + UP * 1.0 * g.cell),
                      run_time=max(1.6, b.duration * 0.35))
            hot = defect_markers(g, xm.HOT, opacity=0.75)
            self.play(FadeOut(mk), FadeIn(hot), run_time=0.7)

        # 7. Recap 2 and 3: the jiggle gauge on 'real'; the flat arrow's wasted in/out part, crossed out.
        with self.beat() as b:
            gauge = Gauge("jiggle", color=HEAT, real=0.6, radius=0.3, name_size=theme.SMALL)
            gauge.move_to([LINE_X + 0.1, 0.75, 0])
            l2 = recap_line("match the measurements, especially the jiggle", 0.75)
            self.play(FadeIn(gauge), FadeIn(l2, shift=RIGHT * 0.2), run_time=0.6)
            self.play(gauge.tracker.animate.set_value(0.6), run_time=0.8)
            gauge.arc.clear_updaters(); gauge.pointer.clear_updaters()
            cc, r = np.array([LINE_X + 0.1, -0.55, 0]), 0.3
            circ = Circle(radius=r, stroke_color=MANIFOLD, stroke_width=3).move_to(cc)
            needle = BigNeedle(cc, r, 350, stroke=3, tip_len=0.1)
            tipp = cc + r * np.array([np.cos(np.radians(350)), np.sin(np.radians(350)), 0])
            rad = Arrow(tipp + RIGHT * 0.38, tipp, buff=0.02, color=OFFCIRCLE, stroke_width=4, tip_length=0.12,
                        max_tip_length_to_length_ratio=0.35)
            x = cross(rad.get_center(), 0.12)
            yel = turn_arrow(cc, r + 0.1, 350, 60, stroke=4, tip=0.13)
            l3 = recap_line("flat space: effort spent staying on circles", -0.55)
            self.play(FadeIn(circ), FadeIn(needle), FadeIn(l3, shift=RIGHT * 0.2), run_time=0.6)
            self.play(GrowArrow(rad), Create(yel), run_time=0.7)
            self.play(Create(x), run_time=0.5)

        # 8. Recap 4: the PINK part fades; the YELLOW arrow on the TEAL circle is all that's left.
        with self.beat() as b:
            self.play(FadeOut(VGroup(rad, x)), run_time=0.6)
            icon = VGroup(circ, needle, yel)
            l4 = recap_line("on the circle: every arrow is physics", -1.75)
            self.play(icon.animate.move_to([LINE_X + 0.15, -1.75, 0]), FadeIn(l4, shift=RIGHT * 0.2),
                      l3.animate.set_opacity(0.45), run_time=0.9)
            self.play(Indicate(yel, color=SCORE, scale_factor=1.25), run_time=0.8)

        # 9. DELIGHT (callback to the hook): zoom on A; its tip sweeps one full turn, redrawing its circle; pull back.
        with self.beat() as b:
            self.play(FadeOut(VGroup(rec, l1, l2, l3, l4, gauge, icon, hot)), run_time=0.6)
            self.play(g.turn_to(xm.COLD), run_time=1.0)
            self.play(to_home(g, "center"), run_time=1.0)
            A = xm.A
            pA = g.site(*A)
            self.play(self.focus(g.needle(*A), zoom=4.0, run_time=1.4), g.fade_needles(0.35, keep=[A], run_time=1.4))
            tr = ValueTracker(0.0)
            R = A_RADIUS_FRAC * g.cell
            a0 = float(xm.COLD[A])
            trail = always_redraw(lambda: Arc(radius=R, start_angle=np.radians(a0), angle=np.radians(max(tr.get_value(), 0.5)),
                                              arc_center=pA, stroke_color=MANIFOLD, stroke_width=4))
            self.add(trail)
            g.needle(*A).add_updater(lambda m: m.set_angle(a0 + tr.get_value()))
            self.play(tr.animate.set_value(360), run_time=max(2.4, b.duration * 0.4), rate_func=smooth)
            g.needle(*A).clear_updaters()
            g.needle(*A).set_angle(a0)
            trail.clear_updaters()
            self.remove(tr)
            self.wait(0.8)
            self.play(self.unfocus(run_time=2.4, rate_func=smooth), g.fade_needles(1.0, run_time=2.4), run_time=2.4)
            self.wait(1.5)
