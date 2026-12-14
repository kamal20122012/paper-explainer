"""s07 flat: the broken version, one continuous zoom on needle A (storyboard v2)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402

Z0 = HOME_A_ZOOM      # 3.5: where diffusion leaves the camera, and where we hand off
ZF = 6.5              # flat-space framing: A's circle ~3.1 screen units across
ZK = 22.0             # the delight: so close that A's circle is a gentle arc and the true arrow is readable


# ------------------------------------------------------------------ local helpers (zoom-aware drawing)

def restyled(m, k: float):
    """Copy of m with stroke widths x k and Dots scaled x k: keeps on-screen weight when the zoom changes by 1/k."""
    t = m.copy()
    for s in t.family_members_with_points():
        if isinstance(s, Dot):
            s.scale(k)
        elif isinstance(s, VMobject) and s.get_stroke_width():
            s.set_stroke(width=s.get_stroke_width() * k)
    return t


def zarrow(p0, p1, Z: float, color, stroke: float = 6, ratio: float = 0.3) -> Arrow:
    """Straight arrow p0 -> p1 that reads like a screen-size arrow under camera zoom Z."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    a = Arrow(ORIGIN, (p1 - p0) * Z, buff=0, stroke_width=stroke, color=color,
              max_tip_length_to_length_ratio=ratio, max_stroke_width_to_length_ratio=1e3)
    shrink(VGroup(a), Z, about_point=ORIGIN)      # via a group: Arrow.scale alone would keep the tip size
    return a.shift(p0)


def zline(p0, p1, Z: float, color=theme.INK, stroke: float = 3, dashed: bool = False, dash: float = 0.09):
    if dashed:
        return DashedLine(p0, p1, stroke_color=color, stroke_width=stroke / Z, dash_length=dash / Z)
    return Line(p0, p1, stroke_color=color, stroke_width=stroke / Z)


class FlatSpace(NarratedScene):
    def construct(self):
        # hero:  needle A's tip as a point in flat space, and the rewind arrow that splits in two
        # stage: camera on A's pivot the whole scene (3.5 -> 6.5 -> 22 -> 3.5); flat plane centred on the pivot;
        #        the rest of the grid stays veiled; clipboard chip UL (off camera)
        # exit:  H.end_of_flat(): flat_picture at zoom 3.5 (fuzzy tips, kick dot, PINK + YELLOW split), A veiled 0.35
        h = H.end_of_diffusion(self)
        g, circ, blob = h.grid, h.a_circle, h.blob
        pivot = g.site(*xm.A)
        nA = g.needle(*xm.A)

        fp = flat_picture(g, zoom=ZF, fuzzy=True, split=False, labels=True)
        pl, P = fp.plane, fp.plane.c2p
        V = lambda v: P(v) - P((0, 0))                      # flat vector (needle units) -> scene vector
        others = [(c, r) for c in range(8) for r in range(8) if (c, r) not in (xm.A, xm.B)]
        sites = others + [xm.B]                              # flat_picture's tip order (B last)
        tips = fp.tips.copy()                                # exact tips (on the circle); fp.tips is the fuzzy target
        for d, s in zip(tips, sites):
            d.move_to(P(xm.tip(xm.COLD[s])))
        dotA = fp.kick.copy().move_to(P(xm.TIP_A))
        flat_lab = fp.labels["flat"]

        # 1. The nudge on A's tip resolves into a point; flat axes and graph paper grow out of A's pivot.
        with self.beat() as b:
            self.wait(0.4)
            self.play(camera_to(self, FRAME_W / ZF, pivot, run_time=1.6),
                      circ.animate.set_stroke(width=2.5 * Z0 / ZF), g.fade_needles(0.15, keep=[xm.A], run_time=1.6),
                      ReplacementTransform(blob, dotA, run_time=1.6))
            lines = sorted(pl.lines, key=lambda l: np.linalg.norm(l.get_center() - pivot))
            self.play(GrowFromPoint(pl.x_axis, pivot), GrowFromPoint(pl.y_axis, pivot),
                      LaggedStart(*[GrowFromPoint(l, pivot) for l in lines], lag_ratio=0.06),
                      FadeIn(pl.circle), run_time=max(1.5, b.duration * 0.3))
            self.remove(pl.x_axis, pl.y_axis, pl.circle, *pl.lines)
            self.add(pl, dotA)
            # 'a number free to slide anywhere': a marker glides along the x axis, straight through the circle
            xv = ValueTracker(0.0)
            mark = always_redraw(lambda: VGroup(
                zline(P((xv.get_value(), -0.07)), P((xv.get_value(), 0.07)), ZF, WHITE, stroke=4),
                zlabel(f"{xv.get_value():.2f}".replace("-", "−"), ZF, theme.SMALL, theme.MUTED, font=theme.MONO)
                .next_to(P((xv.get_value(), -0.07)), DOWN, buff=0.08 / ZF)))
            self.play(FadeIn(mark), run_time=0.3)
            self.play(xv.animate.set_value(1.55), run_time=1.0)
            self.play(xv.animate.set_value(-1.2), run_time=1.4)
            self.play(xv.animate.set_value(0.4), run_time=0.8)
            mark.clear_updaters()
            self.play(FadeOut(mark), run_time=0.4)

        # 2. A becomes a point: dashed drops to both axes, its two coordinates, 'flat space'.
        with self.beat() as b:
            ta = P(xm.TIP_A)
            dx = zline(ta, P((xm.TIP_A[0], 0)), ZF, dashed=True, stroke=2.5)
            dy = zline(ta, P((0, xm.TIP_A[1])), ZF, dashed=True, stroke=2.5)
            coords = VGroup(zlabel("(cos θ, sin θ)", ZF, theme.CAPTION, font=theme.MONO),
                            zlabel("= (0.985, −0.174)", ZF, theme.CAPTION, font=theme.MONO))
            coords.arrange(DOWN, aligned_edge=LEFT, buff=0.1 / ZF)
            coords.move_to(pivot + np.array([2.0, -0.75, 0]) / ZF, aligned_edge=UL)
            self.play(nA.animate.set_alpha(0.35), Create(dx), Create(dy), run_time=b.duration * 0.3)
            self.play(FadeIn(coords, shift=0.1 * DOWN / ZF), run_time=b.duration * 0.25)
            self.wait(b.duration * 0.15)
            self.play(Write(flat_lab), run_time=0.9)

        # 3. Every real tip sits on the circle: B's needle is carried onto A's pivot, then all 62 others.
        with self.beat() as b:
            self.play(FadeOut(VGroup(dx, dy, coords)), run_time=0.4)
            ghostB = g.needle(*xm.B).copy().set_alpha(0.9)
            shift = pivot - g.site(*xm.B)
            dB = tips[-1]
            self.play(ghostB.animate.shift(shift), run_time=1.0)
            self.play(FadeIn(dB, scale=2.5), ghostB.animate.set_alpha(0.0), run_time=0.5)
            self.remove(ghostB)
            starts = [g.needle(*s).tip_point() for s in others]
            ends = [d.get_center().copy() for d in tips[:-1]]
            for d, p0 in zip(tips[:-1], starts):
                d.move_to(p0)
            rad = zline(pivot, P(xm.tip(125)), ZF, MANIFOLD, stroke=3)
            one = zlabel("length 1", ZF, theme.CAPTION, MANIFOLD).next_to(P(0.5 * xm.tip(125)), LEFT, buff=0.22 / ZF)
            self.play(LaggedStart(*[d.animate.move_to(e) for d, e in zip(tips[:-1], ends)], lag_ratio=0.02),
                      run_time=max(1.6, b.duration * 0.4))
            self.play(Create(rad), FadeIn(one), run_time=0.8)
            self.remove(*tips)
            self.add(tips, dotA)

        # 4. Flat noise kicks A's tip in any direction -- this one straight off the circle; the rest blur.
        with self.beat() as b:
            self.play(FadeOut(rad), FadeOut(one), run_time=0.4)
            dirs = np.arange(0, 360, 30) + 5
            spray = VGroup(*[zarrow(ta, ta + V(0.2 * xm.tip(d)), ZF, NOISE, stroke=3, ratio=0.35) for d in dirs])
            self.play(LaggedStart(*[GrowArrow(s) for s in spray], lag_ratio=0.06), run_time=b.duration * 0.3)
            kp = P(xm.FLAT_KICK)
            kick = zarrow(ta, kp, ZF, NOISE, stroke=5, ratio=0.3)
            self.play(FadeOut(spray), GrowArrow(kick), run_time=0.6)
            T = max(1.0, b.duration * 0.3)
            self.play(dotA.animate(run_time=T, rate_func=rush_from).move_to(kp),
                      Transform(tips, fp.tips, run_time=T), FadeOut(kick, run_time=0.5))

        # 5. 1.25 long: not a real needle. The camera dives to the kick; the rewind arrow points back to 350°.
        with self.beat() as b:
            u = xm.FLAT_KICK / np.linalg.norm(xm.FLAT_KICK)
            off = V(0.2 * np.array([-u[1], u[0]]))
            ruler = VGroup(zline(pivot + off, kp + off, ZF, stroke=3),
                           *[zline(p + off + V(0.06 * np.array([-u[1], u[0]])), p + off - V(0.06 * np.array([-u[1], u[0]])),
                                   ZF, stroke=3) for p in (pivot, kp)])
            r_lab = zlabel(f"{np.linalg.norm(xm.FLAT_KICK):.2f}", ZF, theme.BODY, font=theme.MONO)
            r_lab.next_to(kp + off, RIGHT, buff=0.15 / ZF)
            not_real = zlabel("not a real needle", ZF, theme.CAPTION, theme.MUTED).next_to(r_lab, UP, buff=0.12 / ZF)
            not_real.align_to(r_lab, LEFT)
            self.play(Create(ruler), FadeIn(r_lab), run_time=1.0)
            self.play(FadeIn(not_real, shift=0.1 * UP / ZF), run_time=0.6)
            self.wait(max(0.3, b.duration * 0.25))
            # dive: everything keeps its on-screen weight; the graph paper steps back
            k = ZF / ZK
            plane_t = restyled(pl, k)
            for m in (plane_t.x_axis, plane_t.y_axis, *plane_t.lines):
                m.set_stroke(opacity=0.35)
            plane_t.x_axis.tip.set_fill(opacity=0.35)
            plane_t.y_axis.tip.set_fill(opacity=0.35)
            cam_c = P((1.1, -0.06))
            self.play(camera_to(self, FRAME_W / ZK, cam_c, run_time=1.8),
                      Transform(pl, plane_t), Transform(tips, restyled(tips, k)), Transform(dotA, restyled(dotA, k)),
                      circ.animate.set_stroke(width=2.5 * Z0 / ZK), nA.animate.set_alpha(0.15),
                      g.dot(*xm.A).animate.set_fill(opacity=0),
                      FadeOut(VGroup(ruler, r_lab, not_real), run_time=0.6), FadeOut(flat_lab, run_time=0.6))
            white = zarrow(kp, P(xm.TIP_A), ZK, WHITE, stroke=7, ratio=0.22)
            self.play(GrowArrow(white), run_time=0.8)
            home = zlabel("A's real spot: 350°", ZK, theme.CAPTION, SPIN).next_to(P(xm.TIP_A), DL, buff=0.08 / ZK)
            self.play(FadeIn(home), run_time=0.5)

        # 6. DELIGHT: the arrow splits into in/out (PINK) and along (YELLOW), snaps square. Hold. Pull back out.
        with self.beat() as b:
            rad_v, tan_v = xm.radial_tangential(xm.FLAT_KICK)
            pink = zarrow(kp, kp + V(rad_v), ZK, OFFCIRCLE, stroke=8, ratio=0.3)
            yel = zarrow(kp, kp + V(tan_v), ZK, SCORE, stroke=8, ratio=0.4)
            ur, ut = np.array([*u, 0]), np.array([*(tan_v / np.linalg.norm(tan_v)), 0])
            q = 0.16 / ZK
            corner = VMobject(stroke_color=theme.INK, stroke_width=2.5 / ZK).set_points_as_corners(
                [kp - q * ur, kp - q * ur + q * ut, kp + q * ut])
            apart_p, apart_y = -ut * 0.35 / ZK, ur * 0.35 / ZK
            w2 = white.copy()
            self.add(w2)
            pink.shift(apart_p), yel.shift(apart_y)
            self.play(ReplacementTransform(white, pink), ReplacementTransform(w2, yel), FadeOut(home), run_time=1.0)
            self.play(pink.animate.shift(-apart_p), yel.animate.shift(-apart_y), run_time=0.35, rate_func=rush_into)
            self.play(Create(corner), run_time=0.3)
            p_lab = zlabel("back onto the circle", ZK, theme.BODY, OFFCIRCLE).next_to(kp + V(rad_v) * 0.5, UP, buff=0.6 / ZK)
            p_lab.align_to(kp + V(rad_v) * 0.85, LEFT)
            y_lab = zlabel("turn: physics", ZK, theme.BODY, SCORE).next_to(kp + V(tan_v) * 0.6, RIGHT, buff=0.3 / ZK)
            j1 = zlabel("job 1", ZK, theme.CAPTION, theme.MUTED).next_to(p_lab, UP, buff=0.08 / ZK)
            j2 = zlabel("job 2", ZK, theme.CAPTION, theme.MUTED).next_to(y_lab, UP, buff=0.08 / ZK).align_to(y_lab, LEFT)
            self.play(FadeIn(VGroup(j1, p_lab), shift=0.1 * UP / ZK), run_time=0.7)
            self.wait(max(0.2, b.duration * 0.12))
            self.play(FadeIn(VGroup(j2, y_lab), shift=0.1 * UP / ZK), run_time=0.7)
            self.wait(1.0)                                   # the hold
            remaining = b.duration - (self.now - b.start) - 1.6
            if remaining > 0:
                self.wait(remaining)

            # pull back to the handoff frame: every piece morphs into its zoom-3.5 version
            t = H.end_of_flat()
            mine = VGroup(pl, tips, dotA, pink, yel, corner, flat_lab, p_lab, y_lab)
            self.remove(pl, tips, dotA, pink, yel, corner, p_lab, y_lab)
            flat_lab.set_opacity(0)
            self.add(mine)
            self.play(t.camera_anim(self, run_time=1.6), Transform(mine, t.flat, run_time=1.6),
                      circ.animate.set_stroke(width=2.5), nA.animate.set_alpha(0.35),
                      g.fade_needles(0.3, keep=[xm.A], run_time=1.6), g.dot(*xm.A).animate.set_fill(opacity=0.35),
                      FadeOut(VGroup(j1, j2), run_time=0.4))
            print("handoff end_of_flat mismatch:", H.mismatch(self, t))
