"""Gallery of the shared kit and every handoff frame (not in the storyboard). One page per second.
Render from the project dir:
    UV_PROJECT_ENVIRONMENT=$HOME/.cache/paper-explainer/venv uv run --project ../../runtime \
        manim -ql scenes/s00_kit.py KitGallery
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402


class KitGallery(MovingCameraScene):
    def page(self, title, *mobs, h=None):
        for m in self.mobjects:
            m.clear_updaters() if not isinstance(m, (Thermometer, Gauge, Clipboard)) else None
        self.remove(*self.mobjects)
        set_camera(self)
        if h is not None:
            h.apply(self)
        fr = self.camera.frame
        k = fr.width / FRAME_W
        guide = DashedLine(LEFT * 7.1 + UP * CAPTION_TOP, RIGHT * 7.1 + UP * CAPTION_TOP, stroke_color=theme.RED,
                           stroke_width=2)
        t = label(title, size=theme.CAPTION, color=theme.MUTED).to_corner(UL, buff=0.2)
        for m in (guide, t):
            m.scale(k, about_point=ORIGIN).shift(fr.get_center())
        guide.set_stroke(width=2 * k)
        self.add(guide, t, *mobs)
        self.wait(1.0)

    def construct(self):
        self.camera.background_color = theme.BG

        # 1. needle A furniture -------------------------------------------------------------
        g = home_grid(xm.COLD)
        nl = NumberLine360(width=5.0, center=RIGHT * 4.0 + DOWN * 1.2)
        d1, d2 = nl.dot(350), nl.dot(10)
        br = nl.bracket(10, 350, "340?")
        self.page("1  home_grid(center), a_circle, roadmap_chips, NumberLine360 + bracket, noise_blob",
                  g, a_circle(g), roadmap_chips(0), nl, d1, d2, br,
                  noise_blob(g.needle(*xm.A).tip_point(), 0.12), xy_label().shift(LEFT * 4.2 + UP * 0.6))

        # 2. A's dial at the needles zoom ------------------------------------------------------
        g = home_grid(xm.COLD)
        g2 = _veil(g)
        dial = a_dial(g, HOME_A_ZOOM_NEEDLES)
        self.page("2  a_dial(g, zoom 2.2), camera on A", g2, dial)
        self.camera.frame.set(width=FRAME_W / HOME_A_ZOOM_NEEDLES).move_to(g.site(*xm.A))
        self.wait(1.0)

        # 3. stiffness: twist + spring, big and small plot -------------------------------------
        g = home_grid(xm.twisted(), "left")
        big = StiffnessPlot(width=5.0, height=3.4, center=RIGHT * 3.4 + UP * 0.6)
        self.page("3  home_grid(left, twisted), twist_handle, pushback(1 / 0.1), StiffnessPlot + dots_at",
                  g, twist_handle(g), pushback(g, 1.0), pushback(g, 0.1).shift(DOWN * 1.4), big,
                  big.dots_at([0.4, 0.7, 1.1, 1.5], color=SCORE))

        # 4. measurements ---------------------------------------------------------------------
        E = [xm.energy(t) for t in xm.COLD_VARIANTS]
        el = EnergyLine(-115, -110, width=5.0, center=RIGHT * 3.2 + DOWN * 1.6, ticks=[-115, -112.5, -110],
                        fmt="{:.1f}")
        cb = home_clipboard(values={"energy": 0.6, "energy jiggle": 1.2}, where="tr")
        mA = model_card("A", side=1.6).move_to(LEFT * 5.0 + UP * 1.0)
        mB = model_card("B", side=1.6, tag="flat-space model").move_to(LEFT * 2.6 + UP * 1.0)
        self.page("4  EnergyLine dots/avg/spread, home_clipboard(tr), model_card, mini_grid, temp_chip",
                  el, el.dots(E), el.avg_tick(E), el.spread(E), cb, mA, mB,
                  mini_grid(xm.HOT, 1.0).move_to(LEFT * 5.0 + DOWN * 1.7), mini_grid(xm.FRESH, 1.0).move_to(LEFT * 3.6 + DOWN * 1.7),
                  temp_chip(1.3).shift(DOWN * 0.0 + LEFT * 6.0))

        # 5. circle scene: arcade screen and torus ------------------------------------------------
        sq = AngleSquare(side=3.2, center=LEFT * 3.0 + UP * 0.5)
        self.page("5  AngleSquare + edge_glow, torus_mesh(t = 1.0 and 2.0)", sq, sq.edge_glow(),
                  torus_mesh(1.0, center=RIGHT * 1.6 + UP * 0.5, S=2.6),
                  torus_mesh(2.0, center=RIGHT * 4.9 + UP * 0.5, S=2.6))

        # 6. network, pies, Fig 9 -------------------------------------------------------------------
        nb = home_network()
        self.page("6  home_network, EffortPie(0.85 / 0), Fig9Plot (default home)", nb,
                  EffortPie(0.85, center=LEFT * 5.2 + UP * 2.0), EffortPie(0.0, center=LEFT * 3.2 + UP * 2.0),
                  Fig9Plot(center=LEFT * 1.2 + DOWN * 0.3, width=4.0, height=2.6))

        # 7. hook clipboard at home beside the centred grid ----------------------------------------
        g = home_grid(xm.COLD)
        self.page("7  home_clipboard('home') beside home_grid, temp_chip", g, home_clipboard(), temp_chip())

        # 8.. every handoff frame -------------------------------------------------------------------
        for sid in H.BOUNDARIES:
            h = H.end_of(sid)
            self.page(f"handoff end_of_{sid}   zoom {h.zoom:.1f}", h=h)


def _veil(g):
    for c in range(8):
        for r in range(8):
            if (c, r) != xm.A:
                g.needle(c, r).set_alpha(0.3)
    return g
