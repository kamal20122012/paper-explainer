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

SIGMAS = (0.01, 0.1, 0.4, 1.0, 3.0)      # radians, like the paper's noise levels (illustration of the climb)
BACK_SIGMAS = (1.0, 0.3, 0.06, 0.01)     # the readout on the way back
Z_AB = 3.0                               # camera on A and B (the tug)
ZA = HOME_A_ZOOM                         # 3.5, camera on A (the drill; the handoff to flat)


def rewind_path(start, end, seed: int = 5):
    """Illustration of the reverse walk: shortest-way blend from the scramble to `end`, with shrinking randomness."""
    rng = np.random.default_rng(seed)
    out = []
    for u, amp in ((0.4, 14.0), (0.7, 8.0), (0.9, 4.0), (1.0, 0.0)):
        th = xm.lerp_angle(start, end, u)
        out.append(xm.wrap360(th + rng.normal(0, amp, th.shape)) if amp else np.array(end, float))
    return out


def screen_prop(mob, zoom, site_pt):
    """Prop built around ORIGIN at screen size -> shrunk for the camera zoom and moved onto a needle's pivot."""
    return shrink(mob, zoom, about_point=ORIGIN).shift(site_pt)


class DiffusionInAMinute(NarratedScene):
    def construct(self):
        # hero  : b1-2 the grid being scrambled (and the missing way back); b3-4 the YELLOW turn arrows that walk it back
        #         to a fresh grid; b5 B's tug on A; b6 the network that must learn the arrows; b7 the drill on needle A.
        # stage : COLD grid carried from HOME_GRID_LEFT to HOME_GRID; noise readout right of it (HOME_SIDE_X); clipboard
        #         chip stays UL; network at HOME_NET; camera dives to A+B (zoom 3) and finally to A (zoom 3.5).
        # exit  : end_of_diffusion(): grid veiled but A, A's TEAL circle, PURPLE blob on A's tip, chip UL, camera zoom 3.5 on A.
        h = H.end_of_measure(self)
        g = h.grid
        sig = ValueTracker(0.01)
        tag = illustration_tag(corner=UR)

        # 1. Figures leave, the grid walks home; noise: random nudges, five times over.
        with self.beat() as b:
            self.play(FadeOut(h.fig2, shift=RIGHT * 3), FadeOut(h.fig4, shift=RIGHT * 3), run_time=0.8)
            self.play(to_home(g, "center"), run_time=1.0)
            readout = NoiseReadout(sig, corner=None)
            readout.shift(np.array([HOME_SIDE_X + 0.1, 1.9, 0]) - readout.anchor.get_location())
            ctx = label("score-based generative model;\nsame family as diffusion\nimage generators",
                        size=theme.SMALL, color=theme.MUTED).move_to([-4.6, -0.3, 0])
            self.play(FadeIn(readout), FadeIn(tag), FadeIn(ctx), run_time=0.6)
            seq = xm.noising_sequence(xm.COLD, SIGMAS, seed=0)
            seq[0] = xm.COLD
            step = max(0.9, (b.duration - 3.0) / 4)
            for k in range(1, len(seq)):
                kicks = g.kick_marks(xm.wrap(seq[k] - seq[k - 1]))
                self.play(FadeIn(kicks, run_time=step * 0.3))
                self.play(g.turn_to(seq[k]), FadeOut(kicks), sig.animate.set_value(SIGMAS[k]), run_time=step * 0.7)
            scr = seq[-1]

        # 2. Easy one way; the way back is the hard part.
        with self.beat() as b:
            y1, y2 = -2.28, -2.62
            fwd = Arrow([-1.4, y1, 0], [1.4, y1, 0], buff=0, color=theme.INK, stroke_width=4)
            bwd = Arrow([1.4, y2, 0], [-1.4, y2, 0], buff=0, color=theme.INK, stroke_width=4)
            easy = label("easy", size=theme.CAPTION, color=theme.INK).move_to(fwd)
            easy.add_background_rectangle(color=theme.BG, opacity=1, buff=0.06)
            q = label("?", size=theme.BODY, color=theme.INK, weight="BOLD").move_to(bwd)
            q.add_background_rectangle(color=theme.BG, opacity=1, buff=0.06)
            ends = VGroup(label("real", size=theme.SMALL, color=theme.MUTED).move_to([-1.95, (y1 + y2) / 2, 0]),
                          label("scrambled", size=theme.SMALL, color=theme.MUTED).move_to([2.3, (y1 + y2) / 2, 0]))
            self.play(FadeOut(ctx), FadeIn(ends), GrowArrow(fwd), run_time=0.7)
            self.play(FadeIn(easy), run_time=0.3)
            self.play(GrowArrow(bwd), sig.animate.set_value(2.2), run_time=0.9)
            self.play(FadeIn(q, scale=1.4), sig.animate.set_value(3.0), run_time=0.6)
            self.play(Wiggle(q), run_time=0.8)

        # 3. What would help: a little turn arrow at every needle.
        path = rewind_path(scr, xm.FRESH)
        K = 0.9
        with self.beat() as b:
            self.play(FadeOut(VGroup(fwd, bwd, easy, q, ends)), run_time=0.5)
            arrows = g.score_arrows(xm.wrap(path[0] - g.theta), k=K, stroke=3.5)
            self.play(LaggedStart(*[Create(a) for a in arrows], lag_ratio=0.015), run_time=b.duration * 0.55)

        # 4. Follow them, with a dash of randomness: back to a fresh grid. DELIGHT: a new pair blooms.
        with self.beat() as b:
            site = (7, 4)
            sc = label("score", size=theme.BODY, color=SCORE).move_to([HOME_SIDE_X + 0.75, g.site(*site)[1] - 0.2, 0])
            ptr = Line(sc.get_left() + LEFT * 0.08, g.site(*site) + RIGHT * 0.2, stroke_color=SCORE, stroke_width=2)
            self.play(FadeIn(sc, shift=LEFT * 0.1), Create(ptr), run_time=0.6)
            for k, th in enumerate(path):
                if k > 0:
                    arrows = g.score_arrows(xm.wrap(th - g.theta), k=K, stroke=3.5)
                    self.play(FadeIn(arrows), run_time=0.25)
                self.play(g.turn_to(th), FadeOut(arrows), sig.animate.set_value(BACK_SIGMAS[k]),
                          run_time=0.85, rate_func=smooth)
            marks = defect_markers(g, labels=True)
            assert [(x, y, w) for x, y, w in xm.defects(g.theta)] == [(1.5, 5.5, 1), (3.5, 5.5, -1)]
            self.play(LaggedStart(*[GrowFromCenter(m) for m in marks], lag_ratio=0.3), run_time=0.7)
            self.wait(1.0)                                   # hold on the fresh pair
            new = label("illustration: a new grid, not a copy", size=theme.SMALL, color=theme.MUTED)
            new.next_to(g, LEFT, buff=0.35).align_to(g, DOWN)
            self.play(FadeIn(new), run_time=0.4)

        # 5. For a clean grid we know the arrows: B tugs A toward 10 degrees.
        with self.beat() as b:
            self.play(FadeOut(VGroup(marks, sc, ptr, new, readout)), g.turn_to(xm.COLD), run_time=1.0)
            A, B = g.site(*xm.A), g.site(*xm.B)
            self.play(self.focus(VGroup(g.needle(*xm.A), g.needle(*xm.B)), zoom=Z_AB, run_time=1.2),
                      g.fade_needles(0.3, keep=[xm.A, xm.B], run_time=1.2))
            la = zlabel("A  350°", Z_AB, theme.CAPTION, SPIN, font=theme.MONO).move_to(A + UP * 0.36)
            lb = zlabel("B  10°", Z_AB, theme.CAPTION, SPIN, font=theme.MONO).move_to(B + UP * 0.36)
            self.play(FadeIn(la), FadeIn(lb), run_time=0.5)
            R = 0.3                                          # turn arrows at A's head and tail: the needle pivots
            tug = float(xm.tug(xm.A_DEG, xm.B_DEG, xm.T_COLD))      # 0.43, counterclockwise
            assert abs(tug - 0.43) < 0.01
            arc = VGroup(*[screen_prop(turn_arrow(ORIGIN, R * Z_AB, a0, 40 * tug, color=SCORE, stroke=7, tip=0.24),
                                       Z_AB, A) for a0 in (xm.A_DEG, xm.A_DEG - 180)])
            self.play(Create(arc), run_time=1.0)
            self.wait(0.4)
            f = zlabel("tug ∝ sin(angle gap) ÷ T", Z_AB, theme.CAPTION, theme.MUTED).move_to((A + B) / 2 + DOWN * 0.48)
            self.play(FadeIn(f), run_time=0.5)

        # 6. The network isn't told: it must learn the arrows, at every noise level and temperature.
        with self.beat() as b:
            self.play(FadeOut(VGroup(la, lb, arc, f)), self.unfocus(run_time=1.1), g.fade_needles(1.0, run_time=1.1))
            net = home_network()
            self.play(emerge_from(net, Dot(net.body.get_center())), run_time=0.8)
            g_in = CurvedArrow(g.get_corner(UR) + RIGHT * 0.1 + DOWN * 0.2, net.body.get_top() + LEFT * 0.4,
                               angle=-PI / 3, color=theme.MUTED, stroke_width=3, tip_length=0.18)
            self.play(Create(g_in), run_time=0.6)
            out = CurvedArrow(net.body.get_bottom() + LEFT * 0.3, g.get_corner(DR) + RIGHT * 0.15 + UP * 0.15,
                              angle=-PI / 3, color=SCORE, stroke_width=3, tip_length=0.18)
            arrows = g.score_arrows(xm.score(xm.COLD, xm.T_COLD), k=18, stroke=3.5)
            self.play(Create(out), run_time=0.6)
            self.play(LaggedStart(*[Create(a) for a in arrows], lag_ratio=0.01),
                      net.dials[0].tracker.animate(rate_func=there_and_back).set_value(1.0),
                      net.dials[1].tracker.animate.set_value(0.8), run_time=1.6)
            self.play(net.dials[0].tracker.animate.set_value(0.15), net.dials[1].tracker.animate.set_value(0.3),
                      run_time=0.8)

        # 7. The practice drill on A: nudge by a known amount, the network points back.
        with self.beat() as b:
            A = g.site(*xm.A)
            self.play(FadeOut(VGroup(net, g_in, out, arrows, tag)), g.fade_needles(0.3, keep=[xm.A]), run_time=0.7)
            t = H.end_of_diffusion()
            circ = a_circle(g)
            self.play(t.camera_anim(self, run_time=1.2), Create(circ, run_time=1.2))
            ghostA = g.needle(*xm.A).copy().set_alpha(0.3)
            self.add(ghostA)
            dsm = zlabel("denoising score matching (Eq. 12)", ZA, theme.SMALL, theme.MUTED).move_to(A + UP * 0.5)
            dsm.add_background_rectangle(color=theme.BG, opacity=0.9, buff=0.02)
            rs = A_RADIUS_FRAC * g.cell * ZA                     # circle radius in screen units
            kick = screen_prop(kick_mark(ORIGIN, rs + 0.18, xm.A_DEG, xm.CIRCLE_KICK_DEG, amp=0.05, teeth=4), ZA, A)
            delta = np.zeros((g.n, g.n))
            delta[xm.A] = xm.CIRCLE_KICK_DEG
            self.play(FadeIn(kick), g.turn_by(delta), FadeIn(dsm), run_time=0.8)
            kicked = xm.A_DEG + xm.CIRCLE_KICK_DEG
            target = screen_prop(turn_arrow(ORIGIN, rs + 0.42, kicked, -xm.CIRCLE_KICK_DEG, stroke=6, tip=0.2), ZA, A)
            back = zlabel("point back", ZA, theme.SMALL, SCORE).next_to(target, RIGHT, buff=0.04)
            back.add_background_rectangle(color=theme.BG, opacity=0.9, buff=0.02)
            self.play(Create(target), FadeIn(back), run_time=0.7)
            guess = ValueTracker(14.0)                       # the network's guess: wrong way first, then converges
            g_arc = always_redraw(lambda: screen_prop(turn_arrow(ORIGIN, rs - 0.25, kicked, guess.get_value(),
                                                                 stroke=3, tip=0.13), ZA, A))
            self.play(FadeIn(g_arc), run_time=0.3)
            for v in (-34.0, -19.0, -27.0, -xm.CIRCLE_KICK_DEG):
                self.play(guess.animate.set_value(v), run_time=0.4)
            g_arc.clear_updaters()
            self.remove(guess)                               # the tracker is not part of the frame
            blob = t.blob
            self.play(g.turn_by(-delta), ReplacementTransform(kick, blob), FadeOut(ghostA),
                      FadeOut(VGroup(target, back, g_arc)), run_time=0.9)
            self.play(FadeOut(dsm), run_time=0.4)
            H_log("diffusion", H.mismatch(self, t))
