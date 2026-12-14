import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402

MID = np.array([0.35, 0.55, 0.0])   # centre of the stage between the side grid (x < -1.8) and the dials (x > 2.6)


def tip_pair(name: str, deg: float) -> VGroup:
    x, y = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    s = f"{name}  ({x:.3f}, {y:.3f})".replace("-", "−")
    return label(s, size=theme.CAPTION, color=SPIN, font=theme.MONO)


def cross(at, s: float = 0.16, color=theme.INK, stroke: float = 4) -> VGroup:
    at = np.asarray(at, float)
    return VGroup(Line(at + UL * s, at + DR * s, stroke_color=color, stroke_width=stroke),
                  Line(at + DL * s, at + UR * s, stroke_color=color, stroke_width=stroke))


class BuildingTheModel(NarratedScene):
    def construct(self):
        # hero:  the network box and what crosses its border (angles in, turns out); the grid is the client.
        # stage: ringed grid at HOME_GRID_LEFT, U-Net at HOME_NET (dials on its left), demos in the middle (MID).
        # exit:  end_of_build(): ringed COLD grid left, 'manifold-aware' chip, U-Net + both dials, all-YELLOW pie.
        h = H.end_of_circle(self)
        g, rings, title = h.grid, h.rings, h.title
        t = H.end_of_build()                       # target layout (never added)
        net = home_network(unet=True)
        dN, dT = net.dials
        wN, wT = net.wires
        tag = illustration_tag(corner=DL)

        # 1. Carry the ringed grid left; the title becomes a chip; the U-Net emerges at right.
        with self.beat() as b:
            self.play(to_home(g, "left", rings), ReplacementTransform(title, t.chip), run_time=1.3)
            self.play(Create(net.body), FadeIn(net.title), FadeIn(tag), run_time=0.9)
            fy = dN.face.get_center()[1]
            feed = Arrow([g.get_right()[0] + 0.35, fy, 0], [dN.face.get_left()[0] - 0.15, fy, 0],
                         buff=0, stroke_width=3, color=theme.MUTED, max_tip_length_to_length_ratio=0.06)
            self.play(GrowArrow(feed), FadeIn(dN, shift=LEFT * 0.2), Create(wN), run_time=b.duration * 0.25)
            self.play(Indicate(net.body, color=theme.INK, scale_factor=1.04), run_time=0.8)

        # 2. Reading: 350 and 10 look far apart on a number line; bent into a circle, their tips sit close.
        with self.beat() as b:
            rA, rB = g.ring(*xm.A), g.ring(*xm.B)
            nA = label("350", size=theme.BODY, color=SPIN, font=theme.MONO).next_to(rA, UP, buff=0.08)
            nB = label("10", size=theme.BODY, color=SPIN, font=theme.MONO).next_to(rB, UP, buff=0.08).shift(RIGHT * 0.15)
            self.play(FadeOut(feed), Create(rA), Create(rB), FadeIn(nA), FadeIn(nB), run_time=0.8)
            nl = NumberLine360(width=3.6, center=MID + DOWN * 0.2)
            dA, dB = nl.dot(350), nl.dot(10)
            self.play(FadeIn(nl), run_time=0.5)
            self.play(nA.animate.next_to(dA, UP, buff=0.15), nB.animate.next_to(dB, UP, buff=0.15),
                      FadeIn(dA, scale=0.5), FadeIn(dB, scale=0.5), run_time=1.0)
            far = nl.bracket(10, 350, "looks far apart", color=theme.MUTED, up=-0.75)
            self.play(FadeIn(far), run_time=0.5)
            self.wait(0.4)
            # the line bends into the circle; 350 and 10 become tips that almost touch
            C, R = MID + UP * 0.25, 1.0
            circ = NumberLine360.as_circle(C, R, stroke=4)
            tA, tB = Dot(C + R * np.array([np.cos(np.radians(350)), np.sin(np.radians(350)), 0]), radius=0.08, color=SPIN), \
                Dot(C + R * np.array([np.cos(np.radians(10)), np.sin(np.radians(10)), 0]), radius=0.08, color=SPIN)
            needleA = BigNeedle(C, R, 350, stroke=4, tip_len=0.16).set_alpha(0.55)
            needleB = BigNeedle(C, R, 10, stroke=4, tip_len=0.16).set_alpha(0.55)
            pA, pB = tip_pair("A", 350), tip_pair("B", 10)
            pairs = VGroup(pA, pB).arrange(DOWN, aligned_edge=LEFT, buff=0.14).move_to(MID + DOWN * 1.45)
            self.play(ReplacementTransform(nl.track, circ), FadeOut(VGroup(nl.ticks, nl.nums, far)),
                      ReplacementTransform(dA, tA), ReplacementTransform(dB, tB),
                      FadeOut(nA), FadeOut(nB), run_time=1.4)
            self.play(FadeIn(needleA), FadeIn(needleB), run_time=0.4)
            self.play(TransformFromCopy(tA, pA), TransformFromCopy(tB, pB), run_time=0.9)
            inp = label("input = the tip (cos θ, sin θ)", size=theme.SMALL, color=theme.MUTED) \
                .next_to(pairs, DOWN, buff=0.12)
            self.play(FadeIn(inp), run_time=0.4)
            # the two pairs flow into the box through its noise dial side
            ghosts = VGroup(pA.copy(), pB.copy())
            self.play(ghosts.animate.scale(0.3).move_to(net.body.get_center()).set_opacity(0),
                      run_time=0.9, rate_func=rush_into)
            self.remove(ghosts)

        # 3. Only for reading: what comes back is a turn; practice nudges are turns; no in/out arrow.
        with self.beat() as b:
            self.play(FadeOut(VGroup(pairs, inp, tB, needleB, rB)), needleA.animate.set_alpha(1), run_time=0.5)
            in_l = label("in: a tip", size=theme.CAPTION, color=theme.MUTED).next_to(circ, UP, buff=0.2)
            self.play(FadeIn(in_l), Indicate(tA, color=WHITE, scale_factor=1.6), run_time=0.8)
            back = CurvedArrow(net.body.get_bottom() + DOWN * 0.05, C + 1.22 * np.array([np.cos(np.radians(-28)), np.sin(np.radians(-28)), 0]),
                               angle=-0.7, color=SCORE, stroke_width=3, tip_length=0.15)
            turn = turn_arrow(C, R + 0.18, 350, 38, stroke=6, tip=0.22)
            out_l = label("output: one turn per needle", size=theme.CAPTION, color=theme.MUTED) \
                .next_to(circ, DOWN, buff=0.3).align_to(circ, LEFT).shift(LEFT * 0.9)
            self.play(Create(back), run_time=0.7)
            self.play(Create(turn), FadeIn(out_l), run_time=0.8)
            # A's ring on the grid gets the same yellow turn: the network answers on the circle
            small_turn = turn_arrow(g.site(*xm.A), 0.47 * g.cell, 350, 50, stroke=3, tip=0.09)
            self.play(Create(small_turn), run_time=0.5)
            # a practice nudge slides along the ring, never off it
            kick = kick_mark(C, R - 0.2, 350, -40, amp=0.05, stroke=3)
            self.play(Create(kick), run_time=0.7)
            tipA = C + R * np.array([np.cos(np.radians(350)), np.sin(np.radians(350)), 0])
            rad = Arrow(tipA + 1.0 * np.array([np.cos(np.radians(-10)), np.sin(np.radians(-10)), 0]), tipA,
                        buff=0.05, color=OFFCIRCLE, stroke_width=6, tip_length=0.2, max_tip_length_to_length_ratio=0.3)
            self.play(GrowArrow(rad), run_time=0.4)
            self.play(rad.animate.set_opacity(0.3), run_time=0.15)
            self.play(rad.animate.set_opacity(1), run_time=0.15)
            x = cross(rad.get_center(), 0.2)
            self.play(Create(x), run_time=0.4)

        # 4. DELIGHT: every needle spins +70 together; the energy readout doesn't move.
        with self.beat() as b:
            self.play(FadeOut(VGroup(circ, tA, needleA, turn, kick, rad, x, back, in_l, out_l, small_turn, rA)),
                      run_time=0.5)
            e0 = xm.energy(xm.COLD)
            spin = ValueTracker(0.0)
            en = VGroup(label("grid energy", size=theme.CAPTION, color=theme.MUTED),
                        always_redraw(lambda: label(f"{xm.energy(g.theta):.1f}".replace("-", "−"), size=theme.HEADING,
                                                    color=theme.INK, font=theme.MONO).move_to(MID + UP * 0.25)))
            en[0].move_to(MID + UP * 0.85)
            ang = always_redraw(lambda: label(f"every needle +{spin.get_value():.0f}°", size=theme.CAPTION,
                                              color=theme.INK, font=theme.MONO).move_to(MID + DOWN * 0.75))
            aside = label("random global rotation (Eq. 11)", size=theme.SMALL, color=theme.MUTED) \
                .move_to(MID + DOWN * 1.35)
            gc = grid_center(g)
            record = VGroup(*[Arc(radius=2.25, start_angle=np.radians(a), angle=np.radians(40), arc_center=gc,
                                  stroke_color=theme.MUTED, stroke_width=3).add_tip(tip_length=0.15, tip_width=0.13)
                              for a in (20, 200)])
            self.play(FadeIn(en), FadeIn(ang), run_time=0.6)
            self.wait(0.3)
            self.play(g.turn_by(70.0), spin.animate.set_value(70), Create(record),
                      run_time=max(2.4, b.duration * 0.35), rate_func=smooth)
            self.wait(1.0)                                        # hold: same energy
            self.play(FadeIn(aside), FadeOut(record), run_time=0.5)
            # free extra examples: two more random spins peel off copies; the last brings it home
            ang.clear_updaters()
            self.play(FadeOut(ang), run_time=0.3)
            extras = VGroup()
            for k, d in enumerate((-160.0, 90.0)):
                snap = mini_grid(g.theta, side=0.62)
                snap.move_to(g.get_center())
                self.add(snap)
                self.play(snap.animate.move_to(MID + np.array([-0.85 + 0.85 * k, -2.05, 0])), g.turn_by(d),
                          run_time=0.9)
                extras.add(snap)
            last = mini_grid(g.theta, side=0.62).move_to(g.get_center())
            self.play(last.animate.move_to(MID + np.array([0.85, -2.05, 0])), run_time=0.6)
            extras.add(last)
            en[1].clear_updaters()
            assert np.abs(xm.wrap(g.theta - xm.COLD)).max() < 1e-6

        # 5. Told the temperature; practises on simulated 64x64 grids from very cold to very hot.
        with self.beat() as b:
            self.play(FadeOut(VGroup(en, aside, extras)), run_time=0.5)
            self.play(FadeIn(dT, shift=UP * 0.3), Create(wT), run_time=0.8)
            self.play(dT.tracker.animate.set_value(0.95), run_time=0.6)
            self.play(dT.tracker.animate.set_value(0.05), run_time=0.6)
            self.play(dT.tracker.animate.set_value(0.4), run_time=0.4)
            Ts = (0.1, 0.7, 1.3, 1.9)
            ax0, ax1, ay = -0.95, 1.75, -1.75
            tx = lambda T: ax0 + (ax1 - ax0) * (T - 0.1) / 1.8
            axis = Arrow([ax0 - 0.2, ay, 0], [ax1 + 0.3, ay, 0], buff=0, stroke_width=4, color=HEAT,
                         max_tip_length_to_length_ratio=0.05)
            ends = VGroup(label("very cold", size=theme.SMALL, color=HEAT).next_to([ax0, ay, 0], DOWN, buff=0.15),
                          label("very hot", size=theme.SMALL, color=HEAT).next_to([ax1, ay, 0], DOWN, buff=0.15))
            thumbs = Group(*[grid_image(xm.metropolis(64, T, 200, i), side=0.62).move_to([tx(T), ay + 0.6, 0])
                             for i, T in enumerate(Ts)])
            mc = label("Monte Carlo data, T = 0.1–1.9 (p. 5)", size=theme.SMALL, color=theme.MUTED) \
                .move_to([(ax0 + ax1) / 2, ay + 1.2, 0])
            self.play(GrowArrow(axis), FadeIn(ends), run_time=0.6)
            self.play(LaggedStart(*[FadeIn(th, shift=UP * 0.2) for th in thumbs], lag_ratio=0.2), FadeIn(mc),
                      run_time=1.2)
            flows = [th.copy() for th in thumbs]
            self.play(LaggedStart(*[f.animate.scale(0.25).move_to(net.body.get_center()).set_opacity(0) for f in flows],
                                  lag_ratio=0.15), run_time=1.4)
            for f in flows:
                self.remove(f)
            # unnarrated asides: noise levels by the noise dial, wrap-around links on the grid
            nz = label("147 noise levels, σ = 0.01–3.0", size=theme.SMALL, color=theme.MUTED) \
                .next_to(net.body, UP, buff=0.55).align_to(net.body, RIGHT)
            links = VGroup(*[g.link((7, r), (0, r), color=MANIFOLD, stroke=6) for r in range(8)])
            pad = label("circular padding", size=theme.SMALL, color=MANIFOLD).next_to(g, DOWN, buff=0.4)
            self.play(FadeIn(nz), Create(links), FadeIn(pad), run_time=0.9)

        # 6. The pie from blowup returns inside the box; its PINK slice drains away: all physics.
        with self.beat() as b:
            self.play(FadeOut(Group(axis, ends, thumbs, mc, nz, links, pad, tag)), run_time=0.5)
            pie0 = EffortPie(0.85, radius=0.32, labels=False).move_to(t.pie)
            stay = label("stay on the circle", size=theme.SMALL, color=OFFCIRCLE).next_to(net.body, DOWN, buff=0.15)
            self.play(GrowFromCenter(pie0), FadeIn(stay), run_time=0.8)
            self.wait(0.4)
            self.play(ReplacementTransform(pie0, t.pie), ReplacementTransform(stay, t.pie_label),
                      run_time=max(1.6, b.duration * 0.35), rate_func=smooth)
            self.play(Indicate(t.pie_label, color=SCORE), run_time=0.8)

        # exit: end_of_build
        self.remove(spin)
        print("MISMATCH build:", H.mismatch(self, t))
