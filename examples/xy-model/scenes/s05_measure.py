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

E_LO, E_HI = -115.0, -110.0          # energies of the ten cold grids sit in -113.7 .. -111.5
LINE_Y = -0.5
ZM = 2.2                             # camera zoom into the left cloud (delight)

# Fig. 2 (p07_2) read-off, fractions of the image (x from left, y from top)
F2_T08_X = 0.4128                    # T = 0.8 on the x axis
F2_TOP, F2_AXIS = 0.03, 0.915        # plot frame
F2_BLACK_08, F2_BLUE_08 = 0.833, 0.066   # black curve and light-blue point at T = 0.8
# Fig. 4 (p08_1): the light-blue dashed curve crosses the dotted 2T/pi line here
F4_CROSS = (0.462, 0.418)


def mixed_mini(dev: float, seed: int, n: int = 4, side: float = 0.34) -> VGroup:
    """Illustration: a small grid, calm when its energy sits near the middle, wild at the edges."""
    a = 8 + 80 * dev ** 1.5
    th = xm.wrap360(25 + np.random.default_rng(seed).uniform(-a, a, (n, n)))
    return mini_grid(th, side=side)


class Measurements(NarratedScene):
    def construct(self):
        # hero  : b1-2 the cloud of energies (average tick, jiggle bracket); b3-4 two clouds, same middle, different
        #         spread, and the right mix of calm and wild grids; b5-7 the paper's charts (Fig. 2 gap, Fig. 4 crossing).
        # stage : COLD grid stays at HOME_GRID_LEFT all scene; clipboard at HOME_CLIP_TR (5 slots, scale 0.5), later the
        #         UL corner chip; energy line under the minis; figures in SLOT_FIG_MAIN / SLOT_FIG_SMALL.
        # exit  : end_of_measure(): grid left, clipboard chip UL (all 5 on 'real'), Fig. 2 main, Fig. 4 small, no overlays.
        h = H.end_of_vortices(self)
        g, plot = h.grid, h.plot
        E = np.array([xm.energy(t) for t in xm.COLD_VARIANTS])
        mean = float(E.mean())
        assert E_LO < E.min() and E.max() < E_HI
        wide = mean + 2 * (E - mean)
        assert E_LO < wide.min() and wide.max() < E_HI

        cb = home_clipboard(CLIP_ALL, where="tr", cols=5)
        gE, gJ, gS, gV, gX = (cb.gauge(n) for n in CLIP_ALL)
        cb.gauges.remove(gS, gX)               # stiffness arrives as the morphed plot; susceptibility slides in later
        tag = illustration_tag(corner=UL)

        # 1. The stiffness plot folds into its gauge; ten grids peel off ours; each drops its energy; the average.
        with self.beat() as b:
            self.play(reveal(cb), run_time=0.6)
            k = gS.width / plot.width
            self.play(plot.animate.scale(k).move_to(gS.get_center()), run_time=0.9)
            self.play(FadeOut(plot), FadeIn(gS), run_time=0.3)
            self.remove(gS)                    # from here it is drawn as part of the clipboard
            cb.gauges.add(gS)
            minis = VGroup(*[mini_grid(t, side=0.5) for t in xm.COLD_VARIANTS]).arrange_in_grid(2, 5, buff=(0.14, 0.16))
            minis.move_to([0.3, 1.95, 0])
            el = EnergyLine(E_LO, E_HI, width=6.2, center=[2.1, LINE_Y, 0], ticks=range(-115, -109), title="energy")
            self.play(LaggedStart(*[TransformFromCopy(g, m) for m in minis], lag_ratio=0.07), FadeIn(tag),
                      run_time=1.4)
            self.play(Create(el), run_time=0.5)
            dots = el.dots(E)
            starts = [d.copy().move_to(m.get_bottom()) for d, m in zip(dots, minis)]
            self.play(LaggedStart(*[ReplacementTransform(s, d) for s, d in zip(starts, dots)], lag_ratio=0.12),
                      run_time=1.6)
            avg = el.avg_tick(E)
            self.play(Create(avg[0]), FadeIn(avg[1]), gE.tracker.animate.set_value(gE.real), run_time=0.8)

        # 2. The spread: the jiggle.
        with self.beat() as b:
            br = el.spread(E, up=-0.8)
            self.play(GrowFromCenter(br[0]), run_time=0.8)
            self.play(FadeIn(br[1], shift=DOWN * 0.1), run_time=0.4)
            hc = label("heat capacity = spread of energy ÷ (N T²)", size=theme.SMALL, color=theme.MUTED)
            hc.next_to(br, DOWN, buff=0.2)
            self.play(FadeIn(hc), gJ.tracker.animate.set_value(gJ.real), run_time=1.0)

        # 3. Two piles, same middle; one jiggles twice as much.
        with self.beat() as b:
            elL = EnergyLine(E_LO, E_HI, width=3.0, center=[0.25, LINE_Y, 0], ticks=[-115, -112.5, -110],
                             fmt="{:g}", title="")
            elR = EnergyLine(E_LO, E_HI, width=3.0, center=[4.35, LINE_Y, 0], ticks=[-115, -112.5, -110],
                             fmt="{:g}", title="")
            dL, aL, bL = elL.dots(E), elL.avg_tick(E, "same average"), elL.spread(E, up=-0.8, text="jiggle")
            self.play(FadeOut(minis), FadeOut(hc), run_time=0.4)
            self.play(ReplacementTransform(el, elL), ReplacementTransform(dots, dL), ReplacementTransform(avg, aL),
                      ReplacementTransform(br, bL), run_time=1.0)
            dR0 = VGroup(*[d.copy() for d in dL])
            aR = elR.avg_tick(wide, "same average")
            self.play(TransformFromCopy(elL, elR), TransformFromCopy(dL, dR0), TransformFromCopy(aL, aR), run_time=0.9)
            dR = elR.dots(wide)
            bR = elR.spread(wide, up=-0.8, text="twice the jiggle")
            self.play(ReplacementTransform(dR0, dR), run_time=1.2)
            self.play(GrowFromCenter(bR[0]), FadeIn(bR[1]), run_time=0.7)

        # 4. DELIGHT: dive into the left pile: its dots are grids, calm in the middle, wild at the edges.
        with self.beat() as b:
            cloud_c = np.array([elL.p(mean)[0], 0.4, 0])
            self.play(camera_to(self, FRAME_W / ZM, cloud_c, run_time=1.0))
            order = np.argsort(E)
            dev = np.abs(E - mean) / np.abs(E - mean).max()
            xs = cloud_c[0] + (np.arange(10) - 4.5) * 0.5
            minis2, links = VGroup(), VGroup()
            for slot, i in enumerate(order):
                m = mixed_mini(dev[i], 60 + i).move_to([xs[slot], 1.3, 0])
                minis2.add(m)
                links.add(Line(dL[i].get_center(), m.get_bottom(), stroke_color=theme.FAINT, stroke_width=1.2))
            self.play(LaggedStart(*[GrowFromPoint(minis2[s], dL[i].get_center()) for s, i in enumerate(order)],
                                  lag_ratio=0.06), LaggedStart(*[Create(l) for l in links], lag_ratio=0.06),
                      run_time=1.2)
            self.wait(1.0)                                   # hold: the right mix
            self.play(*[minis2[s].animate.scale(0.05).move_to(dL[i]) for s, i in enumerate(order)],
                      FadeOut(links), run_time=0.7)
            self.remove(minis2)
            self.play(camera_to(self, FRAME_W, ORIGIN, run_time=1.0))
            pair = VGroup(Square(0.09, stroke_width=0, fill_color=VORTEX, fill_opacity=1),
                          Square(0.09, stroke_width=0, fill_color=ANTIVORTEX, fill_opacity=1)).arrange(RIGHT, buff=0.04)
            pair.move_to(gV.center_pt.get_location() + UP * 0.13)
            self.play(gS.tracker.animate.set_value(gS.real), gV.tracker.animate.set_value(gV.real), FadeIn(pair),
                      run_time=0.8)
            self.play(FadeIn(gX, shift=LEFT * 0.3), run_time=0.5)
            self.remove(gX)
            cb.gauges.add(gX)
            self.play(gX.tracker.animate.set_value(gX.real), run_time=0.5)

        # 5. The warning made real: Fig. 2 grows out of the 'energy jiggle' gauge.
        with self.beat() as b:
            self.play(FadeOut(VGroup(elL, elR, dL, dR, aL, aR, bL, bR, pair, tag)),
                      cb.animate.scale(HOME_CLIP_CHIP_SCALE / HOME_CLIP_TR_SCALE).to_corner(UL, buff=0.3), run_time=0.9)
            fig2 = place(paper_figure("p07_2", height=4.0, caption_text="Fig. 2, p. 7"), SLOT_FIG_MAIN)
            src = gJ.center_pt.get_location()
            self.play(FadeIn(fig2, shift=fig2.get_center() - src, scale=0.08), run_time=1.0)
            P = figure_point(fig2.img)

            def tagged(text, color, at, aim):
                t = fig_tag(text, color=color).move_to(P(*at))
                end = P(*aim)
                ln = Line(t.get_left() if aim[0] < at[0] - 0.05 else (t.get_bottom() if aim[1] > at[1] else t.get_top()),
                          end, stroke_color=theme.BG, stroke_width=3)
                return VGroup(ln, t)
            t_flat = tagged("flat-space model", theme.MUTED, (0.68, 0.33), (0.49, 0.33))
            t_ours = tagged("this paper", OURS, (0.24, 0.66), (0.28, 0.83))
            t_true = tagged("real simulation", theme.INK, (0.84, 0.76), (0.79, 0.855))
            self.play(FadeIn(t_flat, shift=LEFT * 0.1), run_time=0.6)
            self.play(FadeIn(t_ours), run_time=0.5)
            self.play(FadeIn(t_true), run_time=0.5)

        # 6. At 0.8: roughly ten times too high.
        with self.beat() as b:
            vline = Line(P(F2_T08_X, F2_TOP), P(F2_T08_X, F2_AXIS), stroke_color=HEAT, stroke_width=3,
                         stroke_opacity=0.8)
            self.play(Create(vline), run_time=0.8)
            self.wait(0.3)
            gap = Arrow(P(F2_T08_X, F2_BLACK_08), P(F2_T08_X, F2_BLUE_08 + 0.02), buff=0, stroke_width=7,
                        color=HEAT, max_tip_length_to_length_ratio=0.08)
            self.play(GrowArrow(gap), run_time=1.4)
            ten = VGroup(fig_tag("≈ 10×", color=HEAT, size=theme.HEADING),
                         fig_tag("our reading of Fig. 2", color=theme.MUTED, size=theme.SMALL)).arrange(DOWN, buff=0.08)
            ten.move_to(P(0.72, 0.52))
            self.play(FadeIn(ten[0], scale=0.8), run_time=0.6)
            self.play(FadeIn(ten[1]), run_time=0.4)
            self.wait(0.8)

        # 7. Yet on stiffness the same model comes fairly close: the trap.
        with self.beat() as b:
            fig4 = place(paper_figure("p08_1", height=2.0, caption_text="Fig. 4, p. 8"), SLOT_FIG_SMALL)
            self.play(FadeIn(fig4, shift=LEFT * 0.6), run_time=0.8)
            Q = figure_point(fig4.img)
            ring = VGroup(Circle(radius=0.17, stroke_color=theme.BG, stroke_width=6),
                          Circle(radius=0.17, stroke_color=WHITE, stroke_width=2)).move_to(Q(*F4_CROSS))
            t4 = fig_tag("flat-space model", size=theme.SMALL).move_to([fig4.img.get_center()[0], 0.05, 0])
            p4 = Line(t4.get_bottom(), ring.get_top(), stroke_color=theme.MUTED, stroke_width=2)
            self.play(FadeIn(t4), Create(p4), run_time=0.6)
            self.play(Create(ring), run_time=0.7)
            self.wait(2.8)
            overlays = VGroup(t_flat, t_ours, t_true, vline, gap, ten, t4, p4, ring)
            self.play(FadeOut(overlays), run_time=0.6)
            H_log("measure", H.mismatch(self, H.end_of_measure()))
