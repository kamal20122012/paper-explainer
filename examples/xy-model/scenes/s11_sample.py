import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402

SIGMAS = [3.0, 1.0, 0.3, 0.1, 0.03, 0.01]
ZOOM_A = 2.5


def noise_cloud(center, w: float, h: float, n: int = 220, seed: int = 7) -> VGroup:
    """PURPLE haze of specks over a rectangle (the grid dissolving into noise)."""
    rng = np.random.default_rng(seed)
    c = np.asarray(center, float)
    haze = RoundedRectangle(corner_radius=0.3, width=w, height=h, stroke_width=0, fill_color=NOISE,
                            fill_opacity=0.14).move_to(c)
    specks = VGroup(*[Dot(c + np.array([rng.uniform(-w / 2, w / 2), rng.uniform(-h / 2, h / 2), 0]),
                          radius=rng.uniform(0.015, 0.04), color=NOISE, fill_opacity=rng.uniform(0.4, 0.9))
                      for _ in range(n)])
    return VGroup(haze, specks)


def ghost_grid(theta, like: NeedleGrid, alpha: float = 0.35) -> NeedleGrid:
    gg = NeedleGrid(theta, cell=like.cell, center=grid_center(like), dots=False)
    gg.needles.set_color(theme.INK)
    for nd in gg.needles:
        nd.set_alpha(alpha)
    return gg


class Sampling(NarratedScene):
    def construct(self):
        # hero:  the one grid, carried from build: scrambled, rewound, polished, judged by its jiggle gauge.
        # stage: grid at HOME_GRID_LEFT with the U-Net right (b1-b3), props right of it, grid to HOME_GRID at the end.
        # exit:  end_of_sample(): POLISHED grid at HOME_GRID, big 'energy jiggle' gauge at HOME_GAUGE on 'real'.
        h = H.end_of_build(self)
        g, rings, net = h.grid, h.rings, h.net
        t = H.end_of_sample()
        A = xm.A
        seq = xm.noising_sequence(xm.POLISHED, sigmas=SIGMAS[::-1], seed=11)[::-1]   # seq[0]: sigma 3.0
        tag = illustration_tag(corner=DL)

        # 1. The ringed grid dissolves into noise; a scrambled grid emerges; YELLOW arrows rewind it.
        with self.beat() as b:
            gc = grid_center(g)
            cloud = noise_cloud(gc, 4.6, 4.2)
            self.play(FadeOut(VGroup(h.chip, h.pie, h.pie_label)), FadeIn(tag), run_time=0.5)
            self.play(FadeOut(rings), FadeIn(cloud, scale=0.85), g.turn_to(seq[0]), run_time=1.6)
            sig = ValueTracker(3.0)
            ro = NoiseReadout(sig, bar=True, width=2.6, corner=None)
            ro.shift(np.array([-1.2, 2.75, 0]) - ro.anchor.get_location())
            flow = CurvedArrow(net.body.get_bottom() + DOWN * 0.1, g.get_right() + RIGHT * 0.25 + DOWN * 0.6,
                               angle=-0.9, color=SCORE, stroke_width=4, tip_length=0.2)
            self.play(FadeOut(cloud), FadeIn(ro), Create(flow), run_time=1.0)
            step_t = max(0.6, (b.duration - 4.5) / (len(seq) - 1) / 1.35)
            for k in range(1, len(seq)):
                d = xm.wrap(seq[k] - g.theta)
                arrows = g.score_arrows(d, k=0.8, max_deg=70, stroke=2.5)
                self.play(FadeIn(arrows, run_time=0.35 * step_t))
                self.play(g.turn_to(seq[k]), FadeOut(arrows), sig.animate.set_value(SIGMAS[k]), run_time=step_t)
            self.play(g.turn_to(xm.POLISHED), run_time=0.3)

        # 2. Zoom onto A: its angle through the rewind is a smooth curve; solver steps cut its bends.
        with self.beat() as b:
            ro.text.clear_updaters(); ro.fill.clear_updaters()
            self.play(FadeOut(ro), FadeOut(flow), run_time=0.4)
            pA = g.site(*A)
            rA = g.ring(*A, stroke=2)
            self.play(camera_to(self, FRAME_W / ZOOM_A, pA + RIGHT * 2.0 + DOWN * 0.3, run_time=1.3), Create(rA))
            a_end = float(xm.POLISHED[A])
            ang = lambda u: a_end + 150 * (1 - u) ** 1.4 * np.cos(6.0 * u)         # illustration of A's path
            # build the plot at screen size, then shrink it for the zoomed camera
            ax = Axes(x_range=[0, 1, 0.25], y_range=[-120, 170, 50], x_length=6.0, y_length=3.6,
                      axis_config=dict(color=theme.INK, stroke_width=3, include_tip=True, tip_length=0.2,
                                       include_ticks=False))
            xl = label("rewind time →", size=theme.CAPTION, color=theme.MUTED).next_to(ax.x_axis, DOWN, buff=0.15) \
                .align_to(ax.x_axis, RIGHT)
            yl = label("angle of A", size=theme.CAPTION, color=theme.MUTED).next_to(ax.y_axis, UP, buff=0.1) \
                .align_to(ax.y_axis, LEFT)
            curve = ax.plot(ang, x_range=[0, 1, 0.005], color=theme.INK, stroke_width=5)
            us = np.linspace(0, 1, 5)
            chords = VGroup(*[Line(ax.c2p(u0, ang(u0)), ax.c2p(u1, ang(u1)), stroke_color=SPIN, stroke_width=4)
                              for u0, u1 in zip(us[:-1], us[1:])])
            knots = VGroup(*[Dot(ax.c2p(u, ang(u)), radius=0.08, color=SPIN) for u in us])
            gaps = VGroup()
            for u0, u1 in zip(us[:-1], us[1:]):
                ss = np.linspace(u0, u1, 30)
                pts = [ax.c2p(s, ang(s)) for s in ss] + [ax.c2p(u0, ang(u0))]
                gaps.add(Polygon(*pts, stroke_width=0, fill_color=theme.MUTED, fill_opacity=0.45))
            big = int(np.argmax([gp.width * gp.height for gp in gaps]))
            gl = label("step error", size=theme.CAPTION, color=theme.MUTED)
            gl.move_to([gaps[big].get_center()[0], ax.c2p(0, -120)[1] - 0.3, 0])
            ode = label("probability-flow ODE, RK3", size=theme.SMALL, color=theme.MUTED) \
                .next_to(ax, UP, buff=0.1).align_to(ax, RIGHT)
            plot = VGroup(ax, xl, yl, curve, chords, knots, gaps, gl, ode)
            shrink(plot, ZOOM_A, about_point=ORIGIN)
            plot.move_to([0.4, 1.4, 0])
            self.play(GrowFromPoint(VGroup(ax, xl, yl), pA), run_time=0.9)
            g.needle(*A).set_angle(ang(0)); g.theta[A] = ang(0) % 360
            ua = ValueTracker(0.0)
            follow = lambda m: m.set_angle(ang(ua.get_value()))
            g.needle(*A).add_updater(follow)
            self.play(Create(curve), ua.animate.set_value(1.0), run_time=max(2.0, b.duration * 0.3), rate_func=linear)
            g.needle(*A).remove_updater(follow)
            g.needle(*A).set_angle(a_end); g.theta[A] = a_end
            self.remove(ua)
            self.play(LaggedStart(*[Create(c) for c in chords], lag_ratio=0.3), FadeIn(knots), run_time=1.3)
            self.play(FadeIn(gaps), FadeIn(gl), FadeIn(ode), run_time=0.9)

        # 3. Camera pulls back: Fig. 10, smooth rewind alone vs with polish.
        with self.beat() as b:
            self.play(self.unfocus(run_time=1.2), FadeOut(plot), FadeOut(rA), FadeOut(net), run_time=1.2)
            fig = place(paper_figure("p13_0", height=4.0, caption_text="Fig. 10, p. 13"), SLOT_FIG_RIGHT)
            fig.shift(RIGHT * 0.15 + DOWN * 0.1)
            P = figure_point(fig.img)
            self.play(FadeIn(fig, shift=LEFT * 0.3), run_time=0.8)
            t1 = fig_tag("smooth rewind only").next_to(fig.img, UP, buff=0.15).align_to(fig.img, LEFT)
            a1 = Arrow(t1.get_bottom(), P(0.052, 0.17), buff=0.05, color=theme.MUTED, stroke_width=3, tip_length=0.14)
            t2 = fig_tag("with polish", OURS).next_to(fig.img, UP, buff=0.15).align_to(P(0.47, 0), LEFT)
            a2 = Arrow(t2.get_bottom(), P(0.509, 0.30), buff=0.05, color=OURS, stroke_width=3, tip_length=0.14)
            self.play(FadeIn(t1), GrowArrow(a1), run_time=0.7)
            self.play(Circumscribe(Rectangle(width=0.5, height=0.9).move_to(P(0.07, 0.27)), color=HEAT), run_time=1.0)
            self.play(FadeIn(t2), GrowArrow(a2), run_time=0.7)
            note = label("panel titles all read L = 64; sizes run 8 to 64 in order", size=theme.SMALL,
                         color=theme.MUTED).next_to(fig, DOWN, buff=0.08)
            self.play(FadeIn(note), run_time=0.5)
        figg = Group(fig, t1, a1, t2, a2, note)

        # 4. The polish proposes: every needle gets a faint ghost turned a little; A's is the brightest.
        with self.beat() as b:
            self.play(FadeOut(figg, shift=RIGHT * 0.6), run_time=0.6)
            rng = np.random.default_rng(4)
            push = np.clip(np.degrees(xm.score(g.theta, xm.T_COLD)) * 0.04, -10, 10)
            kick = rng.normal(0, 7, g.theta.shape)
            push[A], kick[A] = 24.0, 14.0
            prop = xm.wrap360(g.theta + push + kick)
            ghost = ghost_grid(prop, g, alpha=0.5)
            ghost.needle(*A).set_alpha(0.95)
            sA, cell = g.site(*A), g.cell
            a0 = float(g.theta[A])
            pushA = turn_arrow(sA, 0.5 * cell, a0, push[A], stroke=4, tip=0.1)
            kickA = kick_mark(sA, 0.5 * cell, a0 + push[A], kick[A], amp=0.025, stroke=2.5, teeth=2)
            Z = 1.6
            self.play(camera_to(self, FRAME_W / Z, np.array([-2.3, 0.1, 0]), run_time=1.2), FadeOut(tag, run_time=0.4))
            key = VGroup(
                VGroup(Line(ORIGIN, RIGHT * 0.4, stroke_color=SCORE, stroke_width=5),
                       label("push along its arrow", size=theme.CAPTION, color=SCORE)).arrange(RIGHT, buff=0.15),
                VGroup(Line(ORIGIN, RIGHT * 0.4, stroke_color=NOISE, stroke_width=5),
                       label("plus a random kick", size=theme.CAPTION, color=NOISE)).arrange(RIGHT, buff=0.15),
                VGroup(Line(ORIGIN, RIGHT * 0.4, stroke_color=theme.INK, stroke_width=5, stroke_opacity=0.4),
                       label("faint: the proposal", size=theme.CAPTION, color=theme.MUTED)).arrange(RIGHT, buff=0.15),
            ).arrange(DOWN, aligned_edge=LEFT, buff=0.25)
            key.scale(1 / Z).next_to(g, RIGHT, buff=0.45).align_to(g, UP).shift(DOWN * 0.3)
            self.play(Create(pushA), FadeIn(key[0]), run_time=0.8)
            self.play(Create(kickA), FadeIn(key[1]), run_time=0.8)
            self.play(LaggedStart(*[FadeIn(n) for n in ghost.needles], lag_ratio=0.01), FadeIn(key[2]),
                      run_time=max(1.2, b.duration * 0.3))

        # 5. The check: a balance weighs old against new; better -> keep; worse -> a coin decides.
        with self.beat() as b:
            self.play(self.unfocus(run_time=1.0), FadeOut(VGroup(key, pushA, kickA)), FadeIn(tag), run_time=1.0)
            piv = np.array([3.6, 0.55, 0])
            L = 1.55
            tilt = ValueTracker(0.0)                     # degrees; > 0: right (new) end up
            endp = lambda s: piv + s * L * np.array([np.cos(np.radians(tilt.get_value())),
                                                    np.sin(np.radians(tilt.get_value())), 0])
            beam = always_redraw(lambda: Line(endp(-1), endp(1), stroke_color=theme.INK, stroke_width=5))
            stand = Polygon(piv, piv + DL * 0.35 + DOWN * 0.15, piv + DR * 0.35 + DOWN * 0.15,
                            stroke_color=theme.INK, stroke_width=3, fill_color=theme.FAINT, fill_opacity=1)
            old = mini_grid(g.theta, side=1.0)
            new = mini_grid(prop, side=1.0)
            old.add_updater(lambda m: m.move_to(endp(-1) + DOWN * 0.85))
            new.add_updater(lambda m: m.move_to(endp(1) + DOWN * 0.85))
            strings = always_redraw(lambda: VGroup(
                Line(endp(-1), endp(-1) + DOWN * 0.29, stroke_color=theme.MUTED, stroke_width=2),
                Line(endp(1), endp(1) + DOWN * 0.29, stroke_color=theme.MUTED, stroke_width=2)))
            nm_old = always_redraw(lambda: label("old", size=theme.CAPTION, color=theme.INK).move_to(endp(-1) + DOWN * 1.6))
            nm_new = always_redraw(lambda: label("new", size=theme.CAPTION, color=theme.INK).move_to(endp(1) + DOWN * 1.6))
            head = label("more likely?", size=theme.BODY, color=theme.INK).move_to(piv + UP * 1.6)
            aside = label("likelihood change = arrows added up along the turn (p. 6)", size=theme.SMALL,
                          color=theme.MUTED).move_to(piv + UP * 1.1)
            self.play(FadeIn(stand), FadeIn(beam), FadeIn(strings), FadeIn(old), FadeIn(new), FadeIn(nm_old),
                      FadeIn(nm_new), FadeIn(head), run_time=0.8)
            self.play(tilt.animate.set_value(-14), run_time=0.9, rate_func=rush_from)      # new is heavier: tips
            keep = label("keep", size=theme.BODY, color=theme.INK).move_to(piv + DOWN * 2.15)
            self.play(g.turn_to(prop), FadeOut(ghost), FadeIn(keep), run_time=0.9)
            self.play(FadeIn(aside), run_time=0.4)
            # a worse proposal
            prop2 = xm.wrap360(g.theta + np.random.default_rng(5).normal(0, 14, g.theta.shape))
            ghost2 = ghost_grid(prop2, g)
            new2 = mini_grid(prop2, side=1.0).move_to(new)
            new.clear_updaters()
            self.play(FadeIn(ghost2), FadeOut(keep), ReplacementTransform(new, new2), run_time=0.7)
            new2.add_updater(lambda m: m.move_to(endp(1) + DOWN * 0.85))
            self.play(tilt.animate.set_value(12), run_time=0.8, rate_func=rush_from)
            coin = VGroup(Circle(radius=0.28, stroke_color=theme.INK, stroke_width=3, fill_color=theme.FAINT,
                                 fill_opacity=1), label("?", size=theme.BODY, color=theme.INK)).move_to(piv + DOWN * 2.15)
            self.play(FadeIn(coin, scale=0.6), run_time=0.3)
            for _ in range(2):
                self.play(coin.animate.stretch(0.06, 0), run_time=0.15)
                self.play(coin.animate.stretch(1 / 0.06, 0), run_time=0.15)
            res = label("this time: undo", size=theme.BODY, color=theme.INK).move_to(coin)
            self.play(ReplacementTransform(coin, res), FadeOut(ghost2), run_time=0.6)
        for m in (old, new2):
            m.clear_updaters()
        beam.clear_updaters(); strings.clear_updaters(); nm_old.clear_updaters(); nm_new.clear_updaters()
        scale_props = VGroup(stand, beam, strings, old, new2, nm_old, nm_new, head, aside, res)

        # 6. Why keep worse grids: the row of kept grids gets the real spread of energies.
        with self.beat() as b:
            self.play(FadeOut(scale_props), run_time=0.5)
            self.remove(tilt)
            calm = [xm.COLD_VARIANTS[i] for i in (0, 1, 2, 3, 4, 5)]
            wild = xm.metropolis(8, 1.25, 120, 3)
            row_th = calm[:4] + [wild] + calm[4:]
            es = [xm.energy(th) for th in row_th]
            lo, hi = min(es) - 6, max(es) + 6
            el = EnergyLine(lo, hi, width=5.0, center=np.array([3.4, -1.0, 0]), title="",
                            ticks=[round(lo + 6), round(hi - 6)])
            thumbs = VGroup(*[mini_grid(th, side=0.6) for th in row_th]).arrange(RIGHT, buff=0.2)
            thumbs.move_to([3.4, 2.45, 0])
            wi = 4
            coin_i = VGroup(Circle(radius=0.13, stroke_color=theme.INK, stroke_width=2, fill_color=theme.FAINT,
                                   fill_opacity=1), label("✓", size=theme.SMALL, color=theme.INK)) \
                .next_to(thumbs[wi], UP, buff=0.1)
            etl = label("energy", size=theme.SMALL, color=theme.MUTED).next_to(el.track, LEFT, buff=0.2)
            self.play(Create(el.track), FadeIn(el.tick_marks), FadeIn(etl), run_time=0.5)
            dots = el.dots(es, color=SPIN, radius=0.08)
            for i, (th, d) in enumerate(zip(thumbs, dots)):
                anims = [FadeIn(th, shift=DOWN * 0.2)]
                if i == wi:
                    anims.append(FadeIn(coin_i, scale=0.5))
                self.play(*anims, run_time=0.3)
                self.play(TransformFromCopy(th, d), run_time=0.35)
            mine = el.spread(es, color=HEAT, text="kept grids", up=1.3)
            real = el.spread(es, color=WHITE, text="real", up=1.95)
            self.play(FadeIn(real), run_time=0.6)
            self.play(TransformFromCopy(real, mine), run_time=0.9)
            self.wait(0.3)

        # 7. Fifty rounds of polish; DELIGHT: the jiggle gauge overshoots and settles on 'real'.
        with self.beat() as b:
            self.play(FadeOut(VGroup(el, etl, dots, thumbs, coin_i, mine, real, tag)), run_time=0.5)
            gauge = home_gauge("energy jiggle", 0.0)
            n = ValueTracker(0)
            ctr = always_redraw(lambda: label(f"{int(round(n.get_value()))} polish steps", size=theme.BODY,
                                              color=theme.INK, font=theme.MONO).move_to([4.6, 2.75, 0]))
            src = label("(p. 6)", size=theme.SMALL, color=theme.MUTED).move_to([4.6, 2.3, 0])
            self.play(to_home(g, "center"), FadeIn(gauge, shift=LEFT * 0.3), FadeIn(ctr), FadeIn(src), run_time=1.1)
            rng = np.random.default_rng(21)
            jit = [xm.wrap360(xm.POLISHED + rng.uniform(-9, 9, (8, 8))) for _ in range(3)] + [xm.POLISHED]
            tt = max(3.0, b.duration * 0.45)
            self.play(n.animate.set_value(50),
                      Succession(*[g.turn_to(j, run_time=tt / len(jit)) for j in jit]),
                      Succession(gauge.tracker.animate(run_time=tt * 0.45, rate_func=smooth).set_value(1.18),
                                 gauge.tracker.animate(run_time=tt * 0.3, rate_func=smooth).set_value(0.47),
                                 gauge.tracker.animate(run_time=tt * 0.25, rate_func=smooth).set_value(0.6)),
                      run_time=tt, rate_func=linear)
            ctr.clear_updaters()
            self.wait(1.0)                                         # hold on 'real'
            asides = VGroup(label("MALA: Metropolis-adjusted Langevin", size=theme.SMALL, color=theme.MUTED),
                            label("polish uses T = 1 arrows × 1/T (p. 6)", size=theme.SMALL, color=theme.MUTED)) \
                .arrange(DOWN, buff=0.1).move_to([4.6, -1.45, 0])
            self.play(FadeIn(asides), run_time=0.5)
            self.wait(max(0.5, b.duration * 0.15))
            self.play(FadeOut(VGroup(asides, ctr, src)), run_time=0.5)
            self.remove(n, sig)

        print("MISMATCH sample:", H.mismatch(self, t))
