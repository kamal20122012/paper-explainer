"""s09 circle: the reveal (turn, never stretch), the contrast, the arcade screen -> torus, and the scale bridge."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402

ZE = HOME_BLOWUP_END_ZOOM   # 3.0: blowup hands off here
ZC = 7.0                    # A alone, big: the turn
Z2 = 4.5                    # the split contrast (flat left, circle right)
SPLIT = 3.2                 # screen x of each half
SQ_C, SQ_S = np.array([0.9, 0.45, 0.0]), 3.4   # arcade screen / torus
TORUS_TXT = "torus"
YAW = 22.0                  # degrees of slow orbit after the torus closes


# ------------------------------------------------------------------ local helpers

def restyled(m, k: float):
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


def zbuild(mob, Z: float, at):
    """Prop built at screen size around ORIGIN -> shrunk for camera zoom Z and moved to `at`."""
    shrink(VGroup(mob), Z, about_point=ORIGIN)
    return mob.shift(np.asarray(at, float))


def pin(scene, m):
    """Keep m at its current SCREEN position and size while the camera moves."""
    fr = scene.camera.frame
    k0 = fr.width / FRAME_W
    home = (m.get_center() - fr.get_center()) / k0
    w0 = m.width / k0

    def upd(x):
        k = fr.width / FRAME_W
        x.set(width=w0 * k)
        x.move_to(fr.get_center() + home * k)
    m.add_updater(upd)
    return m


def torus_mesh_yaw(t: float, yaw: float = 0.0, center=SQ_C, nu: int = 36, nv: int = 18, S: float = SQ_S,
                   mark=(xm.A_DEG / 360, xm.B_DEG / 360)) -> VGroup:
    """kit.torus_mesh with an extra slow orbit (yaw, radians) after the bend; the WHITE (A, B) dot drawn on top."""
    us, vs = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)
    U, Vv = np.meshgrid(us, vs, indexing="ij")
    M = torus_view(t)
    if yaw:                                       # slow orbit: turn the donut toward face-on
        cy, sy = np.cos(yaw), np.sin(yaw)
        M = M @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Pt = square_to_torus(U, Vv, t, S) @ M.T
    mid = 0.5 * (Pt.reshape(-1, 3).max(0) + Pt.reshape(-1, 3).min(0))
    Pt = Pt - mid
    light = np.array([-0.45, 0.55, 1.0])
    light /= np.linalg.norm(light)
    faces = []
    for i in range(nu):
        for j in range(nv):
            q = [Pt[i, j], Pt[i + 1, j], Pt[i + 1, j + 1], Pt[i, j + 1]]
            n = np.cross(q[1] - q[0], q[3] - q[0])
            nn = np.linalg.norm(n)
            shade = abs(n @ light) / nn if nn > 1e-9 else 1.0
            faces.append((np.mean([p[2] for p in q]), q, shade))
    faces.sort(key=lambda f: f[0])
    g = VGroup()
    dark = ManimColor("#123A33")
    c = np.asarray(center, float)
    for _, q, sh in faces:
        pts = [np.array([p[0], p[1], 0]) + c for p in q]
        f = VMobject(stroke_color=interpolate_color(dark, MANIFOLD, 0.15), stroke_width=0.8,
                     fill_color=interpolate_color(dark, MANIFOLD, 0.25 + 0.75 * sh), fill_opacity=1)
        f.set_points_as_corners([*pts, pts[0]])
        g.add(f)
    p = square_to_torus(np.array(mark[0]), np.array(mark[1]), t, S) @ M.T - mid
    g.mark_point = np.array([p[0], p[1], 0]) + c
    g.add(Dot(g.mark_point, radius=0.1, color=WHITE))
    return g


def ringed_tile(theta, px: int = 640):
    """Raster of the ringed 8 x 8 grid (one 8-cell period, transparent), for the 64 x 64 field."""
    from PIL import Image, ImageDraw
    th = np.radians(np.asarray(theta, float))
    n = th.shape[0]
    img = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cell = px / n
    sand = tuple(int(255 * v) for v in ManimColor(SPIN).to_rgb()) + (255,)
    teal = tuple(int(255 * v) for v in ManimColor(MANIFOLD).to_rgb()) + (205,)
    w = max(2, int(round(cell * 0.07)))
    for c in range(n):
        for r in range(n):
            cx, cy = (c + 0.5) * cell, px - (r + 0.5) * cell
            rr = 0.44 * cell
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=teal, width=max(1, w // 2))
            ux, uy = np.cos(th[c, r]), -np.sin(th[c, r])
            L = 0.4 * cell
            hx, hy = cx + L * ux, cy + L * uy
            d.line([(cx - L * ux, cy - L * uy), (cx + 0.75 * L * ux, cy + 0.75 * L * uy)], fill=sand, width=w)
            hl, hw = 0.3 * 0.8 * cell, 0.3 * 0.8 * cell * 0.45
            bx, by = hx - hl * ux, hy - hl * uy
            d.polygon([(hx, hy), (bx - hw * uy, by + hw * ux), (bx + hw * uy, by - hw * ux)], fill=sand)
    m = ImageMobject(np.array(img))
    m.height = n * HOME_CELL
    return m


class OnTheCircle(NarratedScene):
    def construct(self):
        # hero:  needle A on its circle (b1-b3), then the pair (A, B) as one dot: square -> torus (b4-b6),
        #        then the ringed grid (b7-b8)
        # stage: camera on A (3 -> 7 -> split at 4.5 -> full frame); figures in SLOT_FIG_LEFT/RIGHT;
        #        arcade square / torus at (0.9, 0.45); dials on the left; grid at HOME center
        # exit:  H.end_of_circle(): ringed COLD grid at HOME center, 'manifold-aware' title above
        h = H.end_of_blowup(self)
        g, circ = h.grid, h.a_circle
        pivot = g.site(*xm.A)
        nA, nB = g.needle(*xm.A), g.needle(*xm.B)
        R = A_RADIUS_FRAC * g.cell
        w_shaft, w_head = nA.shaft.get_stroke_width(), nA.head.get_stroke_width()
        only_A = lambda d: np.where((np.arange(8)[:, None] == xm.A[0]) & (np.arange(8)[None, :] == xm.A[1]), d, 0.0)
        kicked = xm.wrap360(xm.A_DEG + xm.CIRCLE_KICK_DEG)

        # 1. The answer: noise TURNS A (350 -> 15, wrapping past 0). A wrapped bell painted along the circle.
        with self.beat() as b:
            self.wait(0.3)
            k = ZE / ZC
            dial = a_dial(g, zoom=ZC, readout=False)
            self.play(camera_to(self, FRAME_W / ZC, pivot, run_time=1.4), Transform(nA, restyled(nA, k), run_time=1.4),
                      circ.animate(run_time=1.4).set_stroke(width=2.5 * k))
            ang = ValueTracker(xm.A_DEG)
            rd_pos = dial.tick_labels[1].get_top() + UP * 0.12 / ZC
            readout = always_redraw(lambda: zlabel(deg_str(ang.get_value()), ZC, theme.HEADING, font=theme.MONO)
                                    .move_to(rd_pos, aligned_edge=DOWN))
            self.play(FadeIn(dial.ticks), FadeIn(dial.tick_labels), FadeIn(readout), run_time=0.7)
            km = zbuild(kick_mark(ORIGIN, R * ZC * 1.5, xm.A_DEG, xm.CIRCLE_KICK_DEG, amp=0.07, stroke=4, teeth=5),
                        ZC, pivot)
            k_lab = zlabel("a random turn", ZC, theme.CAPTION, NOISE).next_to(km, RIGHT, buff=0.15 / ZC).shift(UP * 0.1 / ZC)
            self.play(Create(km), FadeIn(k_lab), run_time=0.8)
            T = max(1.6, b.duration * 0.3)
            self.play(g.turn_by(only_A(xm.CIRCLE_KICK_DEG), run_time=T), ang.animate(run_time=T).set_value(kicked + 360))
            # the bell: where a kick from 350° can land, painted inside the circle, wrapping across 0°
            ths = np.linspace(xm.A_DEG - 80, xm.A_DEG + 80, 161)
            hh = np.exp(-xm.wrap(ths - xm.A_DEG) ** 2 / (2 * 22.0 ** 2))
            u = lambda d: np.array([np.cos(np.radians(d)), np.sin(np.radians(d)), 0.0])
            outer = [pivot + 0.96 * R * u(t) for t in ths]
            inner = [pivot + R * (0.96 - 0.4 * v) * u(t) for t, v in zip(ths[::-1], hh[::-1])]
            bell = VMobject(stroke_color=NOISE, stroke_width=2.5 / ZC, fill_color=NOISE, fill_opacity=0.35)
            bell.set_points_as_corners([*outer, *inner, outer[0]]).set_z_index(-1)
            aside = zlabel("wrapped normal noise (Eq. 9)", ZC, theme.CAPTION, theme.MUTED)
            aside.move_to(pivot + np.array([-6.5, -2.45, 0]) / ZC, aligned_edge=LEFT)
            self.play(DrawBorderThenFill(bell), FadeIn(aside), run_time=max(1.0, b.duration * 0.15))

        # 2. Contrast: the flat version slides out to the left; on the circle, one YELLOW turn and no in/out.
        with self.beat() as b:
            readout.clear_updaters()
            cam_c = pivot + LEFT * SPLIT / Z2
            left_c = pivot + LEFT * 2 * SPLIT / Z2
            k2 = ZC / Z2
            fl = flat_picture(g, zoom=Z2, fuzzy=True, split=True, labels=False).shift(left_c - pivot)
            ghostA = Needle(left_c, 0.8 * g.cell, xm.A_DEG, stroke=w_shaft * ZE / Z2).set_alpha(0.35)
            fl_tag = zlabel("flat", Z2, theme.BODY, theme.MUTED).next_to(fl.plane, UP, buff=0.05 / Z2)
            on_tag = zlabel("on the circle", Z2, theme.BODY, MANIFOLD).move_to(pivot).set_y(fl_tag.get_y())
            self.play(camera_to(self, FRAME_W / Z2, cam_c, run_time=1.3),
                      FadeOut(VGroup(km, k_lab, bell, aside, readout, dial.tick_labels), run_time=0.5),
                      Transform(nA, restyled(nA, k2), run_time=1.3), Transform(dial.ticks, restyled(dial.ticks, k2), run_time=1.3),
                      circ.animate(run_time=1.3).set_stroke(width=2.5 * ZE / Z2),
                      FadeIn(VGroup(fl, ghostA), target_position=pivot, scale=0.4, run_time=1.3))
            self.play(FadeIn(fl_tag), FadeIn(on_tag), run_time=0.5)
            yel = zbuild(turn_arrow(ORIGIN, R * Z2 * 1.2, kicked, -xm.CIRCLE_KICK_DEG, color=SCORE, stroke=6, tip=0.22),
                         Z2, pivot)
            one = zlabel("one job: turn", Z2, theme.CAPTION, SCORE).next_to(circ, DOWN, buff=0.35 / Z2)
            self.play(Create(yel), FadeIn(one), run_time=b.duration * 0.2)
            tipk = pivot + R * u(kicked)
            ghost = DashedVMobject(zarrow(tipk + 0.75 * R * u(kicked), tipk + 0.06 * R * u(kicked), Z2, OFFCIRCLE,
                                          stroke=6, ratio=0.35), num_dashes=6)
            self.play(Create(ghost), run_time=0.6)
            s = 0.2 / Z2
            cross = VGroup(Line(UL * s, DR * s), Line(DL * s, UR * s)).set_stroke(theme.INK, 5 / Z2).move_to(ghost)
            self.play(Create(cross), run_time=0.4)
            self.play(g.turn_by(only_A(-xm.CIRCLE_KICK_DEG), run_time=1.0), FadeOut(VGroup(ghost, cross), run_time=0.8))

        # 3. The paper agrees: each half grows into its panel of Fig. 1 as the camera pulls back.
        with self.beat() as b:
            fa = place(paper_figure("p07_0"), SLOT_FIG_LEFT)
            fb = place(paper_figure("p07_1"), SLOT_FIG_RIGHT)
            Pa, Pb = figure_point(fa[0]), figure_point(fb[0])
            self.play(camera_to(self, FRAME_W, ORIGIN, run_time=1.4),
                      FadeOut(VGroup(fl, ghostA, fl_tag, on_tag, yel, one, dial.ticks, circ), run_time=0.8),
                      nA.animate(run_time=0.8).set_alpha(0.0),
                      FadeIn(fa, target_position=left_c, scale=0.1, run_time=1.4),
                      FadeIn(fb, target_position=pivot, scale=0.1, run_time=1.4))
            nA.shaft.set_stroke(width=w_shaft)
            nA.head.set_stroke(width=w_head)
            ta = fig_tag("flat", color=theme.MUTED).move_to(Pa(0.3, 0.3))
            tb = fig_tag("on the circle", color=OURS).move_to(Pb(0.3, 0.3))
            ha = Ellipse(width=0.12 * fa[0].width, height=0.7 * fa[0].height, stroke_color=OFFCIRCLE,
                         stroke_width=4).move_to(Pa(0.935, 0.42))
            hb = Ellipse(width=0.2 * fb[0].width, height=0.24 * fb[0].height, stroke_color=OURS,
                         stroke_width=4).move_to(Pb(0.885, 0.15))
            cap = label("Fig. 1, p. 7", size=theme.CAPTION, color=theme.MUTED).move_to([0, -1.85, 0])
            scales = label("different axis scales", size=theme.SMALL, color=theme.MUTED).next_to(cap, DOWN, buff=0.1)
            self.play(FadeIn(ta), FadeIn(tb), FadeIn(cap), FadeIn(scales), Create(ha), run_time=0.8)
            self.wait(max(0.2, b.duration * 0.15))
            self.play(Create(hb), run_time=0.9)

        # 4. Two needles: A and B on their dials, then the dials unroll into the sides of a square.
        with self.beat() as b:
            cA, cB, rD = np.array([-5.3, 1.35, 0]), np.array([-5.3, -0.95, 0]), 0.68
            dA = TealDial(cA, rD, tick_labels=False, readout=False, stroke=3)
            dB = TealDial(cB, rD, tick_labels=False, readout=False, stroke=3)
            bA = BigNeedle(cA, rD, xm.A_DEG, stroke=4, tip_len=0.14)
            bB = BigNeedle(cB, rD, xm.B_DEG, stroke=4, tip_len=0.14)
            lA = label("A  350°", size=theme.CAPTION, color=SPIN).next_to(dA, RIGHT, buff=0.25)
            lB = label("B  10°", size=theme.CAPTION, color=SPIN).next_to(dB, RIGHT, buff=0.25)
            self.play(FadeOut(Group(fa, fb, ta, tb, ha, hb, cap, scales)), nA.animate.set_alpha(1), nB.animate.set_alpha(1),
                      run_time=0.7)
            self.play(FadeIn(VGroup(dA, bA), target_position=pivot, scale=0.3),
                      FadeIn(VGroup(dB, bB), target_position=g.site(*xm.B), scale=0.3),
                      nA.animate.set_alpha(0), nB.animate.set_alpha(0), run_time=1.0)
            self.play(FadeIn(lA), FadeIn(lB), run_time=0.5)
            self.wait(max(0.1, b.duration * 0.12))
            sq = AngleSquare(side=SQ_S, center=SQ_C)
            arcA = NumberLine360.as_circle(cA, rD, stroke=3)
            arcB = NumberLine360.as_circle(cB, rD, stroke=3)
            bl, br, tl = sq.sq.get_corner(DL), sq.sq.get_corner(DR), sq.sq.get_corner(UL)
            edgeA = Line(bl, br, stroke_color=MANIFOLD, stroke_width=3)
            edgeB = Line(bl, tl, stroke_color=MANIFOLD, stroke_width=3)
            mA = Dot(dA.point_at(xm.A_DEG), radius=0.07, color=SPIN)
            mB = Dot(dB.point_at(xm.B_DEG), radius=0.07, color=SPIN)
            self.remove(dA.circle, dB.circle)
            self.add(arcA, arcB, mA, mB)
            self.play(ReplacementTransform(arcA, edgeA), ReplacementTransform(arcB, edgeB),
                      mA.animate.move_to(sq.p(xm.A_DEG, 0)), mB.animate.move_to(sq.p(0, xm.B_DEG)),
                      FadeOut(VGroup(dA.ticks, dB.ticks, bA, bB)), lA.animate.next_to(sq.p(xm.A_DEG, 0), DOWN, buff=0.12),
                      lB.animate.next_to(sq.p(0, xm.B_DEG), LEFT, buff=0.15), run_time=1.6)
            gA = DashedLine(mA.get_center(), sq.p(xm.A_DEG, xm.B_DEG), stroke_color=theme.MUTED, stroke_width=2, dash_length=0.08)
            gB = DashedLine(mB.get_center(), sq.p(xm.A_DEG, xm.B_DEG), stroke_color=theme.MUTED, stroke_width=2, dash_length=0.08)
            self.play(Create(sq.sq), FadeOut(VGroup(lA, lB)), FadeIn(VGroup(sq.xlab, sq.ylab, sq.nums)), run_time=0.8)
            self.remove(edgeA, edgeB, dA, dB)
            self.play(Create(gA), Create(gB), run_time=0.5)
            self.play(GrowFromCenter(sq.dot), run_time=0.4)

        # 5. The arcade screen: off the right edge, back on the left; off the top, back at the bottom.
        with self.beat() as b:
            ta_, tb_ = ValueTracker(xm.A_DEG), ValueTracker(xm.B_DEG)
            sq.dot.add_updater(lambda d: d.move_to(sq.p(ta_.get_value() % 360, tb_.get_value() % 360)))
            glow = sq.edge_glow()
            self.play(FadeOut(VGroup(gA, gB, mA, mB)), run_time=0.4)
            self.wait(max(0.1, b.duration * 0.1))
            self.play(FadeIn(glow[0]), FadeIn(glow[1]), run_time=0.4)
            self.play(ta_.animate.set_value(xm.A_DEG + 360), run_time=max(1.6, b.duration * 0.3), rate_func=linear)
            self.play(FadeIn(glow[2]), FadeIn(glow[3]), run_time=0.4)
            self.play(tb_.animate.set_value(xm.B_DEG + 360), run_time=max(1.6, b.duration * 0.3), rate_func=linear)
            sq.dot.clear_updaters()

        # 6. DELIGHT: glue for real -- the square rolls into a tube, the tube bends into a torus, the dot rides along.
        with self.beat() as b:
            tt = ValueTracker(0.0)
            yaw = ValueTracker(0.0)
            mv = ValueTracker(0.0)
            mesh = always_redraw(lambda: torus_mesh_yaw(tt.get_value(), yaw.get_value()).set_opacity(mv.get_value()))
            self.add(mesh)
            self.play(FadeOut(VGroup(glow, sq.xlab, sq.ylab, sq.nums)), mv.animate.set_value(1.0), run_time=0.6)
            self.remove(sq.sq, sq.dot)
            t_word = b.start + b.duration * (b.text.find(TORUS_TXT) / len(b.text))
            roll = max(2.6, b.duration * 0.45)
            self.play(tt.animate.set_value(1.0), run_time=roll * 0.45, rate_func=smooth)
            self.play(tt.animate.set_value(2.0), run_time=roll * 0.55, rate_func=smooth)
            tor_lab = label("torus", size=theme.HEADING, color=MANIFOLD).move_to([4.9, 1.9, 0])
            wait_word = t_word - self.now
            if wait_word > 0:
                self.wait(wait_word)
            self.play(FadeIn(tor_lab, shift=0.1 * DOWN), yaw.animate(run_time=2.4, rate_func=smooth).set_value(np.radians(YAW)),
                      run_time=2.4)
            mesh.clear_updaters()
            final = torus_mesh_yaw(2.0, np.radians(YAW))
            pair = label("(A, B) = (350°, 10°)", size=theme.CAPTION, color=WHITE).move_to([4.9, -0.9, 0])
            lead = Line(pair.get_left() + LEFT * 0.1, final.mark_point, buff=0.12, stroke_color=WHITE, stroke_width=2)
            self.play(FadeIn(pair), Create(lead), run_time=0.7)

        # 7. Scale bridge: the torus to a corner; our grid returns, ringed; the camera backs out to 64 x 64.
        with self.beat() as b:
            rings = g.circles()
            self.play(mesh.animate.scale(0.36).move_to([-5.5, 2.65, 0]), FadeOut(VGroup(tor_lab, pair, lead)),
                      g.fade_needles(1.0, keep=[], run_time=1.0), g.dots.animate.set_fill(opacity=0.35), run_time=1.0)
            self.play(LaggedStart(*[Create(c) for c in rings], lag_ratio=0.01), run_time=max(1.2, b.duration * 0.15))
            two_t = label("2 needles: a torus", size=theme.SMALL, color=theme.MUTED).next_to(mesh, DOWN, buff=0.12)
            two = VGroup(BackgroundRectangle(two_t, color=theme.BG, fill_opacity=0.88, buff=0.08), two_t)
            ours = SurroundingRectangle(g, color=WHITE, buff=0.12, stroke_width=3)
            self.play(FadeIn(two), Create(ours), run_time=0.5)
            pin(self, mesh), pin(self, two)
            tile0 = ringed_tile(xm.COLD)
            gc = grid_center(g)
            P8 = 8 * g.cell
            tiles = Group()
            for i in range(-4, 4):
                for j in range(-4, 4):
                    if (i, j) != (0, 0):
                        tiles.add(tile0.copy().move_to(gc + np.array([i * P8, j * P8, 0])))
            tiles = Group(*sorted(tiles, key=lambda m: np.linalg.norm(m.get_center() - gc)))
            field_c = gc + np.array([-0.5 * P8, -0.5 * P8, 0])
            Wf = 8 * P8 * 1.06
            self.play(camera_to(self, Wf, field_c, run_time=max(2.4, b.duration * 0.35)),
                      ours.animate(run_time=max(2.4, b.duration * 0.35)).set_stroke(width=9),
                      LaggedStart(*[FadeIn(t) for t in tiles], lag_ratio=0.02, run_time=max(2.4, b.duration * 0.35)))
            panel_txt = VGroup(label("64 × 64 = 4,096 needles", size=theme.HEADING, color=theme.INK),
                               label("a 4,096-dimensional torus (p. 1)", size=theme.CAPTION, color=theme.MUTED)
                               ).arrange(DOWN, buff=0.12)
            panel = BackgroundRectangle(panel_txt, color=theme.BG, fill_opacity=0.88, buff=0.2)
            panel_grp = VGroup(panel, panel_txt)
            kz = self.camera.frame.width / FRAME_W
            panel_grp.scale(kz).move_to(self.camera.frame.get_center() + np.array([1.2, 2.75, 0]) * kz)
            self.play(FadeIn(panel_grp), run_time=0.7)

        # 8. Back in to our grid: noise, arrows and rewind all stay on the rings. The name: manifold-aware.
        with self.beat() as b:
            mesh.clear_updaters(), two.clear_updaters()
            self.play(camera_to(self, FRAME_W, ORIGIN, run_time=1.5), FadeOut(tiles, run_time=1.2),
                      FadeOut(VGroup(panel_grp, mesh, two, ours), run_time=0.6))
            rng = np.random.default_rng(9)
            d = rng.uniform(-40, 40, (8, 8))
            km = g.kick_marks(d)
            self.play(FadeIn(km), run_time=0.4)
            self.play(g.turn_by(d, run_time=0.9), FadeOut(km, run_time=0.9))
            arrows = g.score_arrows(-d, k=1.0)
            self.play(LaggedStart(*[Create(a) for a in arrows], lag_ratio=0.005), run_time=0.8)
            self.play(g.turn_to(xm.COLD, run_time=1.0), FadeOut(arrows, run_time=1.0))
            t = H.end_of_circle()
            title = t.title.copy()
            self.play(Write(title), run_time=1.2)
            self.remove(*[m for m in self.mobjects if isinstance(m, (ValueTracker, VectorizedPoint))])
            print("handoff end_of_circle mismatch:", H.mismatch(self, t))
