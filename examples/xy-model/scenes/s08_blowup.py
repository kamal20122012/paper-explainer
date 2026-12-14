"""s08 blowup: one continuous transformation of the PINK arrow, ending on a prediction (storyboard v2)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402

Z0 = HOME_A_ZOOM          # 3.5: flat hands off here
ZB = 6.5                  # 'stay with needle A': same framing as the flat scene
ZE = HOME_BLOWUP_END_ZOOM  # 3.0: circle starts here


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
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    a = Arrow(ORIGIN, (p1 - p0) * Z, buff=0, stroke_width=stroke, color=color,
              max_tip_length_to_length_ratio=ratio, max_stroke_width_to_length_ratio=1e3)
    shrink(VGroup(a), Z, about_point=ORIGIN)
    return a.shift(p0)


def pinned(scene, build, screen_pos, edge=RIGHT):
    """always_redraw mob that stays at a fixed SCREEN position and size whatever the camera does."""
    fr = scene.camera.frame

    def f():
        k = fr.width / FRAME_W
        m = build().scale(k)
        return m.move_to(fr.get_center() + np.asarray(screen_pos, float) * k, aligned_edge=edge)
    return always_redraw(f)


class ArrowBlowup(NarratedScene):
    def construct(self):
        # hero:  the PINK in/out arrow on needle A: it grows 1, 3, 10, 30x, becomes Fig. 1a's spike, then the pie's
        #        big PINK slice; the scene ends on A alone (the prediction pause)
        # stage: camera on A's pivot (3.5 -> 6.5 -> pulls back twice -> full frame); Fig. 1a left (SLOT_FIG_LEFT),
        #        network at HOME_NET, clipboard carried out of its UL chip
        # exit:  H.end_of_blowup(): A alone on its TEAL circle, other needles alpha 0, site dots hidden, zoom 3
        h = H.end_of_flat(self)
        g, fp, circ, cb = h.grid, h.flat, h.a_circle, h.clipboard
        pivot = g.site(*xm.A)
        nA = g.needle(*xm.A)
        P = fp.plane.c2p
        V = lambda v: P(v) - P((0, 0))
        others = [(c, r) for c in range(8) for r in range(8) if (c, r) not in (xm.A, xm.B)]
        sites = others + [xm.B]
        kp = fp.kick.get_center().copy()
        rad_v, tan_v = xm.radial_tangential(xm.FLAT_KICK)
        sig = ValueTracker(0.3)

        # 1. Stay with A. Late in the rewind (noise 0.3 -> 0.01) real tips hug the circle; A's dot is far out.
        with self.beat() as b:
            k = Z0 / ZB
            flab = fp.labels["flat"]
            flab_t = zlabel("flat space", ZB, theme.BODY).next_to(P((0, 1.5)), LEFT, buff=0.2 / ZB)
            self.play(camera_to(self, FRAME_W / ZB, pivot, run_time=1.4),
                      *[Transform(m, restyled(m, k), run_time=1.4)
                        for m in (fp.plane, fp.tips, fp.kick, fp.pink, fp.yellow, fp.corner)],
                      Transform(flab, flab_t, run_time=1.4), circ.animate(run_time=1.4).set_stroke(width=2.5 * k),
                      g.fade_needles(0.15, keep=[xm.A], run_time=1.4),
                      FadeOut(VGroup(fp.labels["pink"], fp.labels["yellow"]), run_time=0.5))
            exact = [P(xm.tip(xm.COLD[s])) for s in sites]
            fuzzy = [d.get_center().copy() for d in fp.tips]
            fp.tips.add_updater(lambda m: [d.move_to(e + (sig.get_value() / 0.3) * (f - e))
                                           for d, e, f in zip(m, exact, fuzzy)])
            R = A_RADIUS_FRAC * g.cell
            vis = ValueTracker(0.0)                             # fades the live (always_redraw) band and readout
            band = always_redraw(lambda: Annulus(inner_radius=R * (1 - 0.4 * sig.get_value()),
                                                 outer_radius=R * (1 + 0.4 * sig.get_value()), stroke_width=0,
                                                 fill_color=MANIFOLD, fill_opacity=0.2 * vis.get_value())
                                 .move_to(pivot).set_z_index(-2))
            readout = pinned(self, lambda: label(f"noise level  σ = {sigma_str(sig.get_value())}", size=theme.BODY,
                                                 color=NOISE, font=theme.MONO).set_opacity(vis.get_value()),
                             (6.6, 3.45, 0))
            self.add(band, readout)
            self.play(vis.animate.set_value(1.0), run_time=0.6)
            self.play(sig.animate.set_value(0.01), run_time=max(2.0, b.duration * 0.35), rate_func=smooth)
            ring = Circle(radius=0.22 / ZB, stroke_color=theme.INK, stroke_width=3 / ZB).move_to(kp)
            sus = zlabel("very unlikely now", ZB, theme.CAPTION).next_to(kp, UR, buff=0.18 / ZB)
            self.play(Create(ring), FadeIn(sus, shift=0.1 * UP / ZB), run_time=0.8)

        # 2. DELIGHT: shrink the noise 10x, the pull grows 10x. The camera backs off once, twice, then gives up.
        with self.beat() as b:
            self.play(FadeOut(VGroup(ring, sus, flab)), sig.animate.set_value(0.3), run_time=0.6)
            base = 4 * V(rad_v)                                # the gain-4 PINK arrow from flat (x1)
            cams = [None, (FRAME_W / 4.2, pivot + LEFT * 0.12), (FRAME_W / 2.3, pivot + LEFT * 1.0), None]
            zooms = [ZB, 4.2, 2.3, 2.3]
            cur = fp.pink
            tag = None
            step = max(1.2, (b.duration - 0.6 - 1.0) / 3)
            for i in range(1, 4):
                s_, rel, Z = xm.BLOWUP_SIGMAS[i], xm.BLOWUP_REL[i], zooms[i]
                new = zarrow(kp, kp + rel * base, Z, OFFCIRCLE, stroke=8, ratio=0.3 if i < 3 else 0.02)
                anims = [ReplacementTransform(cur, new), sig.animate.set_value(s_)]
                if cams[i] is not None:
                    anims.append(camera_to(self, *cams[i], run_time=step * 0.75))
                if tag is not None:
                    anims.append(FadeOut(tag, run_time=0.3))
                if i < 3:
                    tag = zlabel(f"×{rel:.0f}", Z, theme.HEADING, OFFCIRCLE, font=theme.MONO)
                    tag.next_to(new.get_end(), UP, buff=0.25 / Z)
                else:
                    fr = self.camera.frame
                    kz = fr.width / FRAME_W
                    tag = label("×30", size=theme.HEADING, color=OFFCIRCLE, font=theme.MONO).scale(kz)
                    tag.move_to(fr.get_left() + RIGHT * 0.9 * kz + UP * (kp[1] - fr.get_center()[1] + 0.95 * kz))
                    off = label("off screen", size=theme.CAPTION, color=OFFCIRCLE).scale(kz).next_to(tag, RIGHT, buff=0.15 * kz)
                    tag = VGroup(tag, off)
                self.play(*anims, run_time=step * 0.75, rate_func=rush_from if i == 3 else smooth)
                self.play(FadeIn(tag, shift=0.1 * UP), run_time=step * 0.25)
                cur = new
                if i == 2:
                    same = zlabel("turn part: unchanged", Z, theme.CAPTION, SCORE)
                    same.next_to(fp.yellow, RIGHT, buff=0.25 / Z).shift(DOWN * 0.15 / Z)
                    self.play(FadeIn(same), run_time=0.4)
            self.wait(1.0)                                      # hold on the arrow that left the frame
            pink_line = cur

        # 3. The paper measured it in a flat model: Fig. 1a. The runaway arrow becomes the spike.
        with self.beat() as b:
            fp.tips.clear_updaters()
            fig = place(paper_figure("p07_0", height=4.0, caption_text="Fig. 1a, p. 7"), SLOT_FIG_LEFT)
            FP = figure_point(fig[0])
            spike = Ellipse(width=0.12 * fig[0].width, height=0.7 * fig[0].height, stroke_color=OFFCIRCLE,
                            stroke_width=5).move_to(FP(0.935, 0.42))
            t_model = fig_tag("flat-space model", color=theme.MUTED).move_to(FP(0.42, 0.3))
            t_y = fig_tag("rewind-arrow size", color=theme.INK, size=theme.SMALL).move_to(FP(0.2, 0.1))
            t_x = fig_tag("noise shrinks →", color=NOISE, size=theme.SMALL).move_to(FP(0.62, 0.78))
            self.play(camera_to(self, FRAME_W, ORIGIN, run_time=1.4), g.fade_needles(0.0, keep=[xm.A], run_time=1.4),
                      g.dots.animate(run_time=1.4).set_fill(opacity=0),
                      FadeOut(VGroup(tag, same), run_time=0.5), vis.animate(run_time=0.6).set_value(0.0))
            band.clear_updaters(), readout.clear_updaters()
            self.remove(band, readout)
            self.play(FadeIn(fig, shift=RIGHT * 0.3), run_time=0.8)
            self.play(ReplacementTransform(pink_line, spike), run_time=1.2)
            self.play(LaggedStart(FadeIn(t_y), FadeIn(t_x), FadeIn(t_model), lag_ratio=0.3),
                      run_time=max(1.2, b.duration * 0.25))

        # 4. So most of the network's effort goes to job one. The spike and A's YELLOW arrow become a pie.
        with self.beat() as b:
            figgrp = Group(fig, spike, t_model, t_y, t_x)
            self.play(figgrp.animate.scale(0.42).move_to([-5.0, 1.8, 0]), run_time=0.9)
            net = home_network()
            net.title.next_to(net.body.get_top(), DOWN, buff=0.12)
            pc = net.body.get_center() + DOWN * 0.2
            pie = EffortPie(0.85, radius=0.38, center=pc, labels=False)
            self.play(FadeIn(net, shift=LEFT * 0.2), run_time=0.7)
            ycopy = fp.yellow.copy()
            self.play(ReplacementTransform(spike.copy(), pie.pink), ReplacementTransform(ycopy, pie.yellow),
                      Create(pie.rim), spike.animate.set_stroke(opacity=0.35), run_time=1.3)
            l_pink = VGroup(label("stay on the circle", size=theme.CAPTION, color=OFFCIRCLE),
                            label("job 1: we already knew this", size=theme.SMALL, color=theme.MUTED)
                            ).arrange(DOWN, buff=0.08).next_to(net.body, DOWN, buff=0.22)
            l_yel = label("physics", size=theme.CAPTION, color=SCORE).next_to(net.body, UP, buff=0.18)
            note = label("illustration of the paper's argument (p. 7)", size=theme.SMALL, color=theme.MUTED)
            note.next_to(l_pink, DOWN, buff=0.25)
            note.set_x(min(note.get_x(), 6.5 - note.width / 2))
            self.play(FadeIn(l_pink, shift=0.1 * UP), run_time=0.7)
            self.play(FadeIn(l_yel, shift=0.1 * DOWN), FadeIn(note), run_time=0.7)

        # 5. Little effort left for physics: errors slip through. The average gauge holds; the jiggle gauge swings.
        with self.beat() as b:
            self.play(FadeOut(figgrp), cb.animate.scale(2.2).move_to([-2.3, 2.2, 0]), run_time=1.0)
            eg, jg = cb.gauge("energy"), cb.gauge("energy jiggle")
            self.play(Wiggle(pie.yellow, scale_value=1.2, rotation_angle=0.05 * TAU), run_time=0.9)
            src = pie.yellow.get_center()
            wire = DashedLine(src, eg.get_bottom() + DOWN * 0.05, stroke_color=SCORE, stroke_width=3, dash_length=0.1)
            self.play(Create(wire), run_time=0.6)
            self.play(Indicate(eg, color=theme.INK, scale_factor=1.06), run_time=0.7)   # the average: still on 'real'
            wire2 = DashedLine(src, jg.get_bottom() + DOWN * 0.05, stroke_color=SCORE, stroke_width=3, dash_length=0.1)
            self.play(Transform(wire, wire2), run_time=0.5)
            self.play(jg.tracker.animate.set_value(1.25), run_time=1.0, rate_func=rush_from)

        # 6. That's why the grid looked right. Then: everything fades but needle A on its circle. Prediction pause.
        with self.beat() as b:
            mb = model_card("B", side=1.5, tag="flat-space model").move_to([-2.3, -0.45, 0])
            self.play(FadeIn(mb, shift=0.15 * UP), run_time=0.8)
            self.wait(max(0.8, b.start + b.duration * 0.5 - self.now))     # fade on 'So what would you try instead?'
            t = H.end_of_blowup()
            flat_rest = VGroup(fp.tips, fp.kick, fp.yellow, fp.corner)
            self.play(FadeOut(VGroup(mb, cb, net, pie, l_pink, l_yel, note, wire)), FadeOut(flat_rest), run_time=0.8)
            self.play(FadeOut(fp.plane), nA.animate.set_alpha(1.0), g.dots.animate.set_fill(opacity=0),
                      t.camera_anim(self, run_time=1.6), circ.animate(run_time=1.6).set_stroke(width=2.5))
            self.wait(2.0)                                      # prediction pause: what would you try?
            print("handoff end_of_blowup mismatch:", H.mismatch(self, t))
