import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402

T_TWIST = 0.1                                   # the paper's white-box test temperature (Fig. 6)
F6_BOX = (0.515, 0.0, 1.0, 1.0)                 # Fig. 6 panel (b) inside p10_0.png
F6_H, F6_C = 3.6, np.array([3.35, 0.55, 0.0])
FIG8_W, FIG8_H = 2576, 1310                     # reference size the Fig. 8 read-offs were taken at
FIG2_W, FIG2_H = 2156, 1725                     # same for Fig. 2


def f6_frac(phi_deg, tug):
    """Fig. 6b data -> fractional coords of the cropped panel (read off the paper's axes)."""
    xd = 1420 + np.radians(phi_deg) * 171.8      # x pixel (of a 2576-wide render) for the angle
    yd = 467 - tug * 8.9                         # y pixel (of a 1002-high render) for the score
    return (xd / 2576 - F6_BOX[0]) / (F6_BOX[2] - F6_BOX[0]), yd / 1002


def shape(kind: str, color=WHITE, s: float = 0.13) -> VMobject:
    if kind == "dot":
        return Dot(radius=s * 0.6, color=color)
    if kind == "square":
        return Square(s, stroke_width=0, fill_color=color, fill_opacity=1)
    if kind == "tri":
        return Triangle(stroke_width=0, fill_color=color, fill_opacity=1).scale(s * 0.6)
    return Square(s * 0.85, stroke_width=0, fill_color=color, fill_opacity=1).rotate(PI / 4)


def vbracket(y0: float, y1: float, x: float, text: str, color=theme.INK) -> VGroup:
    br = VMobject(stroke_color=color, stroke_width=2.5).set_points_as_corners(
        [[x - 0.1, y0, 0], [x, y0, 0], [x, y1, 0], [x - 0.1, y1, 0]])
    t = label(text, size=theme.CAPTION, color=color)
    t.next_to(br, RIGHT, buff=0.1)
    plate = BackgroundRectangle(t, color=theme.BG, fill_opacity=0.9, buff=0.05)
    return VGroup(br, plate, t)


class Evidence(NarratedScene):
    def construct(self):
        # hero:  one test per beat, each landing on our polished grid's world: twist A, read the tug, compare.
        # stage: grid HOME_GRID -> HOME_GRID_LEFT (b2 on); evidence in the right two-thirds (figures, Fig. 9 at HOME_PLOT).
        # exit:  end_of_evidence(): POLISHED grid left, clipboard chip UL, Fig9Plot with fits and the three stars.
        h = H.end_of_sample(self)
        g, gauge = h.grid, h.gauge
        t = H.end_of_evidence()
        A = xm.A
        watch = list(xm.TWIST_WATCH)                       # B (7,6), next-nearest (7,7), distant (2,1)
        sites = [A] + watch
        kinds = {A: "dot", watch[0]: "square", watch[1]: "tri", watch[2]: "diamond"}
        names = {A: "A", watch[0]: "B", watch[1]: "next-nearest", watch[2]: "far"}
        tag = illustration_tag(corner=DL)

        # 1. The gauge files into the clipboard; freeze the grid and twist A once around.
        with self.beat() as b:
            cb = t.clipboard
            slot = cb.gauge("energy jiggle")
            gauge.arc.clear_updaters(); gauge.pointer.clear_updaters()
            self.play(FadeIn(cb), gauge.animate.scale(slot.width / gauge.width).move_to(slot).set_opacity(0),
                      FadeIn(tag), run_time=1.0)
            self.remove(gauge)
            rA = g.ring(*A, color=WHITE, stroke=4)
            rings = VGroup(*[g.ring(*w) for w in watch])
            marks = VGroup(*[shape(kinds[s]).move_to(g.site(*s) + np.array([0.32, 0.32, 0])) for s in sites])
            paper = label("paper: 64 × 64 grid, temperature 0.1", size=theme.CAPTION, color=theme.MUTED) \
                .move_to([0, HOME_UNDER_GRID_Y, 0])
            self.play(Create(rA), FadeIn(marks[0]), run_time=0.6)
            self.play(LaggedStart(*[Create(r) for r in rings], lag_ratio=0.3), FadeIn(marks[1:]), FadeIn(paper),
                      run_time=1.0)
            d = np.zeros((8, 8)); d[A] = xm.wrap(0 - g.theta[A])
            self.play(g.turn_by(d), run_time=0.4)
            d = np.zeros((8, 8)); d[A] = 360
            self.play(g.turn_by(d), run_time=max(2.2, b.duration - 3.6), rate_func=linear)

        # 2. Theory: as A turns again, the tugs trace live on axes laid exactly where Fig. 6b will land.
        with self.beat() as b:
            deco = VGroup(rA, rings, marks)
            self.play(to_home(g, "left", deco), FadeOut(paper), run_time=1.0)
            img_w = F6_H * (F6_BOX[2] - F6_BOX[0]) * 5400 / ((F6_BOX[3] - F6_BOX[1]) * 2100)
            ul = F6_C + np.array([-img_w / 2, F6_H / 2, 0])

            def m(phi, tug):
                fx, fy = f6_frac(phi, tug)
                return ul + np.array([fx * img_w, -fy * F6_H, 0])

            axes = VGroup(Line(m(0, 0), m(370, 0), stroke_color=theme.INK, stroke_width=2),
                          Line(m(0, -45), m(0, 45), stroke_color=theme.INK, stroke_width=2))
            xt = VGroup(*[label(f"{v}°", size=theme.SMALL, color=theme.MUTED).next_to(m(v, -45), DOWN, buff=0.08)
                          for v in (0, 180, 360)])
            xl = label("angle of A", size=theme.CAPTION, color=theme.MUTED).next_to(xt, DOWN, buff=0.05)
            yl = label("tug", size=theme.CAPTION, color=theme.MUTED).next_to(m(0, 45), LEFT, buff=0.15)
            th = label("dashed = theory", size=theme.CAPTION, color=theme.INK).next_to(m(180, 45), UP, buff=0.1)
            self.play(Create(axes), FadeIn(xt), FadeIn(xl), FadeIn(yl), FadeIn(th), run_time=0.8)
            phis, cur = xm.twist_curves(g.theta, T=T_TWIST, site=A, watch=watch)
            phi = ValueTracker(0.0)
            style = {A: (WHITE, 5), watch[0]: (theme.INK, 3.5), watch[1]: (theme.MUTED, 3), watch[2]: (theme.MUTED, 3)}

            def live(site):
                col, w = style[site]
                ys = cur[site]

                def f():
                    n = max(2, int(np.searchsorted(phis, max(phi.get_value(), 2.0))) + 1)
                    v = VMobject(stroke_color=col, stroke_width=w).set_points_as_corners(
                        [m(x, y) for x, y in zip(phis[:n], ys[:n])])
                    return DashedVMobject(v, num_dashes=max(2, n // 3), dashed_ratio=0.6)
                return always_redraw(f)

            curves = {s: live(s) for s in sites}
            for c in curves.values():
                self.add(c)
            follow = lambda mob: mob.set_angle(phi.get_value())
            g.needle(*A).add_updater(follow)
            self.play(phi.animate.set_value(360), run_time=max(3.0, b.duration * 0.6), rate_func=linear)
            g.needle(*A).remove_updater(follow)
            g.needle(*A).set_angle(0.0); g.theta[A] = 0.0
            for c in curves.values():
                c.clear_updaters()
            ends = VGroup(*[shape(kinds[s]).move_to(m(372, cur[s][-1]) + RIGHT * 0.12) for s in sites])
            if abs(ends[2].get_y() - ends[3].get_y()) < 0.25:
                ends[2].shift(UP * 0.1); ends[3].shift(DOWN * 0.1)
            self.play(FadeIn(ends), run_time=0.5)
            self.remove(phi)

        # 3. DELIGHT: Fig. 6b fades in under our axes; our theory curves slide onto the paper's, the model on them.
        with self.beat() as b:
            f6 = crop_fig("p10_0", F6_BOX, F6_H).move_to(F6_C)
            f6.set_z_index(-5)
            c6 = label("Fig. 6b, p. 10", size=theme.SMALL, color=theme.MUTED).next_to(f6, DOWN, buff=0.1)
            self.play(FadeOut(VGroup(axes, xt, xl, yl, th, ends)), FadeIn(f6), FadeIn(c6), run_time=0.9)
            ph = np.linspace(0, 360, 181)
            r = np.radians(ph)
            paper = {A: 39.7 * np.sin(r + 0.29), watch[0]: -9.95 * np.sin(r + 0.177) - 6.75,
                     watch[1]: np.full_like(r, 5.4), watch[2]: np.full_like(r, -3.5)}
            targets = []
            for s in sites:
                v = VMobject(stroke_color=style[s][0], stroke_width=style[s][1] + 1).set_points_as_corners(
                    [m(x, y) for x, y in zip(ph, paper[s])])
                v.set_stroke(color=theme.BG, width=style[s][1] + 6, background=True)
                targets.append(DashedVMobject(v, num_dashes=60, dashed_ratio=0.6))
            self.play(*[ReplacementTransform(curves[s], tg) for s, tg in zip(sites, targets)],
                      run_time=1.6, rate_func=smooth)
            self.wait(0.6)
            ok = fig_tag("model (solid) on theory (dashed)", OURS).next_to(f6, UP, buff=0.12)
            self.play(FadeOut(VGroup(*targets)), FadeIn(ok), run_time=0.9)
            self.wait(1.0)                                             # hold
            # the flat-space model, small at right
            f5 = crop_fig("p09_0", (0.08, 0.05, 0.49, 0.97), 2.3).move_to([5.25, 0.85, 0])
            g6 = Group(f6, c6, ok)
            f5t = fig_tag("flat-space model").next_to(f5, UP, buff=0.12)
            f5n = VGroup(label("Fig. 5a, p. 9; our reading:", size=theme.SMALL, color=theme.MUTED),
                         label("the paper's text and caption", size=theme.SMALL, color=theme.MUTED),
                         label("disagree on labels", size=theme.SMALL, color=theme.MUTED)) \
                .arrange(DOWN, buff=0.06).next_to(f5, DOWN, buff=0.12)
            self.play(g6.animate.scale(0.82).move_to([0.95, 0.55, 0]), run_time=0.8)
            self.play(FadeIn(f5, shift=LEFT * 0.3), FadeIn(f5t), FadeIn(f5n), run_time=0.8)

        # 4. Our puzzle answered: Fig. 2, the green model curve on the black truth; model A reads 'real'.
        with self.beat() as b:
            self.play(FadeOut(Group(g6, f5, f5t, f5n)), FadeOut(deco), g.fade_needles(0.3), FadeOut(tag),
                      run_time=0.6)
            f2 = place(paper_figure("p07_2", height=4.0, caption_text="Fig. 2, p. 7"), SLOT_FIG_MAIN)
            f2.shift(LEFT * 0.25)
            P = figure_point(f2.img)
            q = lambda x, y: P(x / FIG2_W, y / FIG2_H)
            self.play(FadeIn(f2), run_time=0.7)
            dim = VGroup(Polygon(q(380, 225), q(1150, 225), q(1150, 60), q(380, 60), stroke_width=0,
                                 fill_color=WHITE, fill_opacity=0.78),
                         Polygon(q(380, 225), q(1420, 225), q(1420, 1290), q(380, 1290), stroke_width=0,
                                 fill_color=WHITE, fill_opacity=0.78))
            ft = fig_tag("flat-space model").move_to(q(700, 520))
            gp = [(224, 1456), (414, 1460), (605, 1453), (795, 1433), (980, 1380), (1080, 1315), (1177, 1345),
                  (1367, 1410), (1557, 1460), (1747, 1484)]
            line = VMobject().set_points_as_corners([q(x, y) for x, y in gp])
            halo = VGroup(line.copy().set_stroke(OURS, 16, opacity=0.28), line.copy().set_stroke(OURS, 5, opacity=0.9))
            self.play(FadeIn(dim), FadeIn(ft), run_time=0.7)
            self.play(Create(halo), run_time=1.1)
            card = model_card("A", xm.COLD, side=1.3).move_to([5.45, 1.35, 0])
            jig = Gauge("energy jiggle", color=HEAT, real=0.6, radius=0.48).next_to(card, DOWN, buff=0.35)
            self.play(FadeIn(card, shift=LEFT * 0.6), FadeIn(jig, shift=LEFT * 0.6), run_time=0.8)
            self.play(jig.tracker.animate.set_value(0.6), run_time=1.0)
            jig.arc.clear_updaters(); jig.pointer.clear_updaters()

        # 5. Vortices: model samples, bound pairs below the transition, apart above; our markers join the legend.
        with self.beat() as b:
            self.play(FadeOut(Group(f2, dim, ft, halo, card, jig)), run_time=0.5)
            f7 = place(paper_figure("p11_0", height=4.0, caption_text="model samples, Fig. 7, p. 11"), SLOT_FIG_MAIN)
            P = figure_point(f7.img)
            ours = defect_markers(g, opacity=0.8)
            self.play(FadeIn(f7), FadeIn(ours), run_time=0.7)
            fly = VGroup(ours.vortices[0].copy(), ours.antivortices[0].copy())
            self.play(fly[0].animate.scale(1.15).move_to(P(0.335, 0.945)),
                      fly[1].animate.scale(1.15).move_to(P(0.37, 0.945)), run_time=1.1)
            t1 = fig_tag("bound pairs", theme.INK, theme.SMALL).move_to(P(0.40, 0.92))
            t2 = fig_tag("coming apart", theme.INK, theme.SMALL).move_to(P(0.80, 0.92))
            self.play(FadeIn(t1), run_time=0.6)
            self.play(FadeIn(t2), run_time=0.6)

        # 6. Sizes it never saw fan out of the network; the 8 x 8 one is our grid's size.
        with self.beat() as b:
            self.play(FadeOut(Group(f7, fly, t1, t2, ours)), run_time=0.5)
            net = NetworkBox("U-Net", unet=True, width=1.5, height=1.0).move_to([1.0, 2.25, 0])
            net.title.set_color(theme.MUTED)
            trained = label("trained on 64 × 64 only", size=theme.BODY, color=theme.INK) \
                .next_to(net, RIGHT, buff=0.4).shift(UP * 0.1)
            zs = label("zero-shot (p. 10)", size=theme.CAPTION, color=theme.MUTED).next_to(trained, DOWN, buff=0.1) \
                .align_to(trained, LEFT)
            self.play(Create(net.body), FadeIn(net.title), FadeIn(trained), FadeIn(zs), run_time=0.8)
            sizes = (8, 16, 24, 32, 48)
            sides = (0.62, 0.8, 1.0, 1.2, 1.5)
            thumbs = Group()
            for L, sd in zip(sizes, sides):
                im = mini_grid(xm.POLISHED, side=sd) if L == 8 else grid_image(xm.metropolis(L, 0.85, 150, L), side=sd)
                cap = label(f"{L} × {L}", size=theme.SMALL, color=theme.INK).next_to(im, DOWN, buff=0.1)
                thumbs.add(Group(im, cap))
            thumbs.arrange(RIGHT, buff=0.3, aligned_edge=DOWN).move_to([2.3, -0.75, 0])
            self.play(LaggedStart(*[GrowFromPoint(th, net.body.get_center()) for th in thumbs], lag_ratio=0.2),
                      run_time=2.0)
            ours8 = fig_tag("our grid's size", theme.INK, theme.SMALL).next_to(thumbs[0], UP, buff=0.15)
            self.play(FadeIn(ours8), g.fade_needles(1.0), run_time=0.8)

        # 7. Fig. 8: the stiffness crossing at each size (rings); the rings lift onto Fig. 9 and the fits run out.
        with self.beat() as b:
            self.play(FadeOut(Group(net, trained, zs, thumbs, ours8)), run_time=0.5)
            f8 = place(paper_figure("p11_1", height=4.0, caption_text="stiffness at each size, Fig. 8, p. 11"),
                       SLOT_FIG_MAIN)
            P = figure_point(f8.img)
            self.play(FadeIn(f8), g.turn_to(xm.POLISHED), run_time=0.6)
            rings8 = VGroup()
            for i, Tc in enumerate(xm.FIG9["mc"][1]):
                col, row = i % 3, i // 3
                x = 174 + 856.5 * col + (Tc - 0.25) * 366.3
                y = 538 + 651 * row - (2 * Tc / np.pi) * 447
                rings8.add(Circle(radius=0.11, stroke_color=WHITE, stroke_width=4).move_to(P(x / FIG8_W, y / FIG8_H)))
            self.play(LaggedStart(*[Create(r) for r in rings8], lag_ratio=0.25), run_time=1.6)
            self.wait(0.4)
            f9 = t.fig9
            mc_marks = f9.marks[:6]
            self.play(FadeOut(f8), Create(f9.ax), FadeIn(f9.labels), run_time=0.8)
            self.play(*[r.animate.move_to(mk) for r, mk in zip(rings8, mc_marks)], run_time=1.2)
            self.play(FadeIn(mc_marks), FadeIn(f9.marks[6:]), FadeOut(rings8), run_time=0.7)
            self.play(LaggedStart(*[Create(f) for f in f9.fits], lag_ratio=0.3), run_time=max(1.5, b.duration * 0.15))

        # 8. The three answers land at the infinite-grid edge, one by one.
        with self.beat() as b:
            stars = t.stars
            for k in ("mc", "mala", "ode"):
                s, lab, ln = stars[k]
                self.play(GrowFromCenter(s), FadeIn(lab, shift=RIGHT * 0.1), Create(ln), run_time=0.9)
                self.wait(0.35)
            ax = f9.ax
            x0 = ax.c2p(0, 0.9)[0]
            b1 = vbracket(ax.c2p(0, 0.902)[1], ax.c2p(0, 0.893)[1], x0 + 0.2, "≈1%")
            b3 = vbracket(ax.c2p(0, 0.902)[1], ax.c2p(0, 0.871)[1], x0 + 1.4, "≈3%")
            self.play(Create(b1[0]), FadeIn(b1[1:]), run_time=0.7)
            self.play(Create(b3[0]), FadeIn(b3[1:]), run_time=0.7)
            self.wait(max(0.8, b.duration * 0.15))
            self.play(FadeOut(VGroup(b1, b3)), run_time=0.5)

        print("MISMATCH evidence:", H.mismatch(self, t))
