import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402

Z = HOME_A_ZOOM_NEEDLES          # camera zoom on A for beats 1-4
ZD = 3.0                         # beat 5 push-in for the wrap-around reveal
NBRS = [(5, 6), (7, 6), (6, 5), (6, 7)]   # left, right (= B), down, up
GHOST = (5, 6)


def sw(w: float, zoom: float = Z) -> float:
    """Stroke width that reads as `w` on screen under the camera zoom."""
    return w / zoom


def at_zoom(mob, zoom: float, center):
    """Prop built at screen size -> shrink for the zoom (geometry + strokes), then place it."""
    shrink(mob, zoom, about_point=mob.get_center())
    return mob.move_to(center)


def pin_to_screen(scene, m):
    """Keep m at its default-camera screen spot and size while the camera zooms (like the captions)."""
    frame = scene.camera.frame
    home, w0 = m.get_center().copy(), m.width

    def upd(mm):
        k = frame.width / FRAME_W
        mm.set(width=w0 * k)
        mm.move_to(frame.get_center() + home * k)
    m.add_updater(upd)
    upd(m)
    return m


class Needles(NarratedScene):
    def construct(self):
        # hero:  needle A (one angle on its TEAL dial), then the A-B pair, then all 128 bonds.
        # stage: COLD grid at HOME_GRID; camera on A's pivot at HOME_A_ZOOM_NEEDLES (beats 1-4), a closer push
        #        for the wrap reveal; readouts in the band above the grid, plots in the empty space right of B.
        # exit:  H.end_of_needles(): COLD grid, 'the XY model' under it, grid-energy total right, 'wraps around' UR.
        h = H.end_of_hook(self)
        g, circ, chips = h.grid, h.a_circle, h.chips
        pA, pB = g.site(*xm.A), g.site(*xm.B)
        nA, nB = g.needle(*xm.A), g.needle(*xm.B)
        R = A_RADIUS_FRAC * g.cell
        TOP_Y = 3.15                         # readout band above the grid (top row tops out at y 2.79)
        RIGHT_X = 3.55                       # centre of the empty space right of the grid under zoom Z

        # 1. One needle, one angle: A's circle grows ticks and becomes its dial; '350°' comes off the tip.
        with self.beat() as b:
            self.play(FadeOut(chips, run_time=0.4))
            self.play(camera_to(self, FRAME_W / Z, pA, run_time=1.3),
                      g.fade_needles(0.3, keep=[xm.A], run_time=1.3))
            dial = a_dial(g, zoom=Z, readout=False)
            self.play(ReplacementTransform(circ, dial.circle), LaggedStart(*[GrowFromCenter(t) for t in dial.ticks],
                                                                            lag_ratio=0.2), run_time=0.9)
            self.play(FadeIn(dial.tick_labels), run_time=0.5)
            readA = zlabel("A  350°", Z, size=theme.BODY, font=theme.MONO).move_to([pA[0] - 0.45, TOP_Y, 0])
            leadA = DashedLine(readA.get_bottom() + DOWN * 0.04, pA + UP * (R + 0.05) + LEFT * 0.05,
                               stroke_color=theme.MUTED, stroke_width=sw(2), dash_length=0.04)
            self.play(GrowFromPoint(readA, nA.tip_point()), Create(leadA), run_time=0.8)

        # 2. Only four neighbours: links draw out to them, and only they light up.
        with self.beat() as b:
            links = VGroup(*[g.link(xm.A, nb, stroke=sw(4)) for nb in NBRS]).set_z_index(-1)
            dial.remove(dial.tick_labels)          # gone for good (so later fades of the dial don't revive them)
            self.play(FadeOut(dial.tick_labels, run_time=0.4),
                      LaggedStart(*[AnimationGroup(Create(l), g.needle(*nb).animate.set_alpha(1.0))
                                    for l, nb in zip(links, NBRS)], lag_ratio=0.45),
                      run_time=max(1.6, b.duration * 0.55))

        # 3. A ghost of the left neighbour turns a full circle; the bond's energy bar rides it; the bar
        #    becomes the -cos curve.
        with self.beat() as b:
            nL = g.needle(*GHOST)
            phi = ValueTracker(float(xm.COLD[GHOST]))              # ghost angle, deg
            ghost = nL.copy().set_alpha(0.75).set_z_index(2)
            ghost.add_updater(lambda m: m.set_angle(phi.get_value()))
            # energy bar: -1 (bottom) .. +1 (top), in the space right of B
            bh, bx, by0 = 1.5, RIGHT_X - 0.45, 1.05
            frame = Rectangle(width=0.22, height=bh, stroke_color=theme.MUTED, stroke_width=sw(2))
            frame.move_to([bx, by0 + bh / 2, 0])

            def e_now():
                return float(-np.cos(np.radians(phi.get_value() - xm.A_DEG)))

            def bar():
                hh = max(0.01, (e_now() + 1) / 2 * bh)
                return Rectangle(width=0.22, height=hh, stroke_width=0, fill_color=theme.INK,
                                 fill_opacity=0.9).move_to([bx, by0 + hh / 2, 0])
            fill = always_redraw(bar)
            e_t = zlabel("energy", Z, size=theme.CAPTION).next_to(frame, UP, buff=0.08)
            hi = zlabel("+1", Z, size=theme.CAPTION, color=theme.MUTED).next_to(frame.get_corner(UR), RIGHT, buff=0.06)
            lo = zlabel("−1", Z, size=theme.CAPTION, color=theme.MUTED).next_to(frame.get_corner(DR), RIGHT, buff=0.06)
            state = always_redraw(lambda: zlabel(
                "aligned" if abs(xm.wrap(phi.get_value() - xm.A_DEG)) < 30 else
                ("opposite" if abs(xm.wrap(phi.get_value() - xm.A_DEG)) > 150 else ""),
                Z, size=theme.CAPTION, color=theme.INK).next_to(frame, RIGHT, buff=0.32).shift(UP * 0.0))
            self.add(ghost)
            self.play(FadeIn(frame), FadeIn(fill), FadeIn(e_t), FadeIn(hi), FadeIn(lo), run_time=0.6)
            self.add(state)
            self.play(phi.animate.set_value(xm.A_DEG), run_time=0.6)            # line it up with A: -1
            self.play(phi.animate.set_value(xm.A_DEG + 360), run_time=max(2.4, b.duration * 0.3), rate_func=linear)
            state.clear_updaters()
            self.remove(state)
            fill.clear_updaters()
            # the bar becomes the curve it has been tracing
            ax = Axes(x_range=[0, 360, 90], y_range=[-1, 1, 1], x_length=1.55, y_length=1.05, tips=False,
                      axis_config={"color": theme.MUTED, "stroke_width": sw(2), "include_numbers": False})
            ax.move_to([RIGHT_X + 0.05, 1.62, 0])
            curve = ax.plot(lambda x: -np.cos(np.radians(x)), x_range=[0, 360], color=theme.INK, stroke_width=sw(3.5))
            xl = VGroup(*[zlabel(f"{v}°", Z, size=theme.SMALL, color=theme.MUTED).next_to(ax.c2p(v, -1), DOWN, buff=0.05)
                          for v in (0, 180, 360)])
            formula = eq(r"\mathrm{bond\ energy} = -\cos(\theta_1 - \theta_2)", color=theme.INK, height=0.36)
            formula.scale(1 / Z).move_to([RIGHT_X - 0.05, 2.72, 0])
            self.play(ReplacementTransform(VGroup(frame, fill), VGroup(ax, curve)),
                      FadeOut(VGroup(e_t), run_time=0.4),
                      ReplacementTransform(hi, xl[1]), ReplacementTransform(lo, VGroup(xl[0], xl[2])), run_time=1.1)
            self.play(FadeIn(formula, shift=DOWN * 0.05), run_time=0.7)
            dot = always_redraw(lambda: Dot(ax.c2p(xm.wrap360(phi.get_value() - xm.A_DEG + 1e-6),
                                                   e_now()), radius=0.05, color=WHITE))
            phi.set_value(xm.A_DEG)
            self.add(dot)
            self.play(phi.animate.set_value(xm.A_DEG + 359.5), run_time=max(1.8, b.duration * 0.25), rate_func=linear)
            dot.clear_updaters()
            ghost.clear_updaters()
            self.remove(phi)

        # 4. A and B: 350 and 10. On a straight number line that's 340 apart.
        with self.beat() as b:
            plot = VGroup(ax, curve, xl, formula, dot, ghost)
            self.play(FadeOut(plot), FadeOut(links),
                      *[g.needle(*nb).animate.set_alpha(0.3) for nb in NBRS if nb != xm.B], run_time=0.6)
            readB = zlabel("B  10°", Z, size=theme.BODY, font=theme.MONO).move_to([pB[0] + 0.45, TOP_Y, 0])
            leadB = DashedLine(readB.get_bottom() + DOWN * 0.04, nB.tip_point() + UP * 0.07,
                               stroke_color=theme.MUTED, stroke_width=sw(2), dash_length=0.04)
            self.play(GrowFromPoint(readB, nB.tip_point()), Create(leadB), Indicate(nB, color=SPIN, scale_factor=1.25),
                      run_time=0.8)
            nl = NumberLine360(width=1.75 * Z, center=ORIGIN)
            at_zoom(nl, Z, [RIGHT_X - 0.05, 1.2, 0])
            dA = Dot(nl.x_of(350), radius=0.05, color=SPIN).set_z_index(5)
            dB = Dot(nl.x_of(10), radius=0.05, color=WHITE).set_z_index(5)
            tA = zlabel("A", Z, size=theme.CAPTION).next_to(dA, UP, buff=0.05)
            tB = zlabel("B", Z, size=theme.CAPTION).next_to(dB, UP, buff=0.05)
            self.play(Create(nl.track), FadeIn(nl.ticks), FadeIn(nl.nums), run_time=0.8)
            self.play(FadeIn(dA, scale=1.6), FadeIn(dB, scale=1.6), FadeIn(tA), FadeIn(tB), run_time=0.5)
            w = float(np.linalg.norm(nl.x_of(350) - nl.x_of(10))) * Z
            br = bracket(LEFT * w / 2, RIGHT * w / 2, "340?", color=theme.INK, up=0, size=theme.BODY)
            shrink(br, Z, about_point=ORIGIN).shift((nl.x_of(10) + nl.x_of(350)) / 2 + UP * 0.36)
            self.play(Create(br[0]), FadeIn(br[1], shift=DOWN * 0.03), run_time=0.9)

        # 5. DELIGHT: the line curls up into A's dial; 350 and 10 land 20 degrees apart across 0.
        with self.beat() as b:
            self.play(FadeOut(VGroup(br, nl.ticks, nl.nums, tA, tB)), run_time=0.4)
            dA.add_updater(lambda m: m.move_to(nl.track.point_from_proportion(350 / 360)))
            dB.add_updater(lambda m: m.move_to(nl.track.point_from_proportion(10 / 360)))
            self.play(Transform(nl.track, NumberLine360.as_circle(pA, R, stroke=sw(4))), run_time=1.8,
                      rate_func=smooth)
            dA.clear_updaters()
            dB.clear_updaters()
            self.remove(nl.track)
            cam_c = pA + np.array([0.42, 0.2, 0])
            self.play(camera_to(self, FRAME_W / ZD, cam_c, run_time=1.1),
                      dA.animate.scale(Z / ZD), dB.animate.scale(Z / ZD))
            gap = Arc(radius=R + 0.07, start_angle=np.radians(-10), angle=np.radians(20), arc_center=pA,
                      stroke_color=WHITE, stroke_width=sw(4, ZD))
            g20 = zlabel("20°", ZD, size=theme.BODY, color=WHITE).move_to(pA + np.array([0.31, 0.27, 0]))
            self.play(Create(gap), FadeIn(g20, scale=1.4), run_time=0.5)
            self.wait(1.0)
            be = xm.bond_energy(xm.A_DEG, xm.B_DEG)
            rd = VGroup(zlabel("bond energy", ZD, size=theme.BODY),
                        zlabel(f"−cos 20° = {be:.2f}".replace("-", "−"), ZD, size=theme.BODY, font=theme.MONO))
            rd.arrange(DOWN, aligned_edge=LEFT, buff=0.05).move_to([pB[0] + 1.2, pA[1] - 0.05, 0])
            plate = BackgroundRectangle(rd, color=theme.BG, fill_opacity=0.85, buff=0.03)
            self.play(FadeIn(plate), FadeIn(rd, shift=UP * 0.03), run_time=0.7)
            wraps = pin_to_screen(self, wraps_tag())
            self.play(FadeIn(wraps, scale=1.2), run_time=0.6)

        # 6. Pull back; every bond flashes once, the total counts up; the model gets its name.
        with self.beat() as b:
            t = H.end_of_needles()
            zoomed = VGroup(dial, dA, dB, gap, g20, rd, plate, readA, readB, leadA, leadB)
            self.play(t.camera_anim(self, run_time=1.3), FadeOut(zoomed, run_time=0.6),
                      g.fade_needles(1.0, run_time=1.3))
            wraps.clear_updaters()
            bl = g.bond_lines(stroke=3).set_z_index(-1)
            cums = np.concatenate([[0.0], np.cumsum([xm.bond_energy(xm.COLD[a], xm.COLD[c]) for a, c in xm.bonds()])])
            k = ValueTracker(0)
            total = always_redraw(lambda: energy_total(value=float(cums[int(round(k.get_value()))])))
            self.add(total)
            sweep = max(2.2, b.duration * 0.4)
            self.play(LaggedStart(*[Succession(Create(l, run_time=0.25), FadeOut(l, run_time=0.5)) for l in bl],
                                  lag_ratio=0.04, run_time=sweep),
                      k.animate(run_time=sweep, rate_func=linear).set_value(len(cums) - 1))
            total.clear_updaters()
            self.remove(total, k, *bl)
            self.add(t.total)
            self.play(Write(t.xy_label), run_time=1.0)
            print("HANDOFF needles:", H.mismatch(self, t))
