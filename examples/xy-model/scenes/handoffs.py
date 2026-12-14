"""handoffs: the exact frame at every scene boundary (storyboard v2). Scene N ends on it, scene N+1 starts on it.

Each `end_of_<scene_id>(scene=None)` returns a `Handoff`: a Group whose submobjects ARE the frame, plus
the camera state (.camera_width, .camera_center) and named parts (h.grid, h.a_circle, ...). Positions and
sizes come only from kit HOME_* constants.

Starting a scene (N+1):

    import handoffs as H
    h = H.end_of_hook(self)        # adds every mob AND sets the camera (same as: self.add(*h); h.apply_camera(self))
    g = h.grid                     # keep using THIS grid object (no copies); camera zooms act on it

Ending a scene (N): build the target and move your live objects onto it in the last beat, e.g.

    t = H.end_of_vortices()                        # target layout, never added itself
    self.play(to_home(g, "left"), FadeIn(t.plot), self.clear_stage(g, t.plot))   # carry / emerge / fade the rest
    self.play(t.camera_anim(self))                 # only if the boundary is zoomed (diffusion, flat, blowup)
    # optional check while drafting: print(H.mismatch(self, t))  -> [] when the frame matches

Rules: grids are compared by site positions and needle angles, so turn needles (g.turn_to) into the
handoff's theta, don't swap grids. Labels like 'illustration' are per-scene and NOT part of a handoff.
Captions are pinned by the runtime and are never part of a handoff.

Boundary catalogue (camera: default = width 14.22 at the origin)
    end_of_hook         COLD grid at HOME_GRID; A's TEAL circle; roadmap chips (first lit). default camera
    end_of_needles      COLD grid; 'the XY model' under it; grid-energy total right; 'wraps around' tag UR. default
    end_of_temperature  COLD grid; home thermometer at 0.8 with '≈ 0.9' tick and '?'; 'wraps around' tag. default
    end_of_vortices     COLD grid at HOME_GRID_LEFT; small StiffnessPlot (curve, ruler, ring 'transition'). default
    end_of_measure      COLD grid left; clipboard chip UL (5 gauges on 'real'); Fig. 2 in SLOT_FIG_MAIN,
                        Fig. 4 in SLOT_FIG_SMALL (no overlays). default
    end_of_diffusion    COLD grid at HOME_GRID, all needles but A veiled to 0.3; A's TEAL circle; PURPLE blob on
                        A's tip; clipboard chip UL (off camera). camera ZOOMED: width 14.22/3.5 on A's pivot
    end_of_flat         A's needle veiled to 0.35 + flat_picture: graph paper, fuzzy ring of 63 tips, WHITE kick dot at (1.25, -0.05),
                        PINK + YELLOW split arrows with right-angle mark and labels. same zoomed camera
    end_of_blowup       A alone on its TEAL circle (other needles alpha 0, site dots hidden, same grid object).
                        camera ZOOMED: width 14.22/3 on A's pivot
    end_of_circle       COLD grid at HOME_GRID with a TEAL ring on every needle; 'manifold-aware' title above. default
    end_of_build        ringed COLD grid at HOME_GRID_LEFT; 'manifold-aware' chip above it; U-Net box at HOME_NET with
                        noise/temperature dials; EffortPie all YELLOW inside. default
    end_of_sample       POLISHED grid at HOME_GRID; big 'energy jiggle' gauge at HOME_GAUGE on 'real'. default
    end_of_evidence     POLISHED grid at HOME_GRID_LEFT; clipboard chip UL; Fig9Plot at HOME_PLOT with fits and the
                        three stars (0.902 / 0.893 / 0.871). default
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403


class Handoff(Group):
    """A boundary frame: submobjects = what is on screen; .camera_width / .camera_center; named parts."""

    def __init__(self, *mobs, camera_width: float | None = None, camera_center=ORIGIN, **parts):
        super().__init__(*mobs)
        self.camera_width = float(camera_width or FRAME_W)
        self.camera_center = np.asarray(camera_center, float)
        self.parts = parts
        for k, v in parts.items():
            setattr(self, k, v)

    @property
    def zoom(self) -> float:
        return FRAME_W / self.camera_width

    def apply(self, scene):
        scene.add(*self.submobjects)
        self.apply_camera(scene)
        return self

    def apply_camera(self, scene):
        set_camera(scene, self.camera_width, self.camera_center)

    def camera_anim(self, scene, run_time: float = 1.2, **kw):
        return camera_to(scene, self.camera_width, self.camera_center, run_time=run_time, **kw)

    def as_dict(self) -> dict:
        return {"mobs": list(self.submobjects), "camera_width": self.camera_width,
                "camera_center": self.camera_center, **self.parts}


def _done(h: Handoff, scene):
    if scene is not None:
        h.apply(scene)
    return h


def mismatch(scene, h: Handoff, tol: float = 0.12) -> list[str]:
    """Drafting check: compare the scene's current frame with handoff h (camera, content box, grid)."""
    out = []
    fr = scene.camera.frame
    if abs(fr.width - h.camera_width) > tol:
        out.append(f"camera width {fr.width:.2f} != {h.camera_width:.2f}")
    if np.linalg.norm(fr.get_center() - h.camera_center) > tol:
        out.append(f"camera centre {fr.get_center().round(2)} != {h.camera_center.round(2)}")
    mobs = [m for m in scene.mobjects if not getattr(m, "_is_caption", False) and m is not fr]

    def box(ms):
        pts = [m.get_critical_point(d) for m in ms for d in (DL, UR) if m.has_points() or len(m.get_family()) > 1]
        return (np.min(pts, 0), np.max(pts, 0)) if pts else (np.zeros(3), np.zeros(3))
    (a0, a1), (b0, b1) = box(mobs), box(list(h.submobjects))
    if np.abs(a0 - b0).max() > 3 * tol or np.abs(a1 - b1).max() > 3 * tol:
        out.append(f"content box {a0[:2].round(2)}..{a1[:2].round(2)} != {b0[:2].round(2)}..{b1[:2].round(2)}")
    tg = h.parts.get("grid")
    grids = [m for m in scene.mobjects if isinstance(m, NeedleGrid)]
    if tg is not None and grids:
        g = min(grids, key=lambda m: np.linalg.norm(grid_center(m) - grid_center(tg)))
        if np.linalg.norm(grid_center(g) - grid_center(tg)) > tol or abs(g.cell - tg.cell) > 0.02:
            out.append(f"grid at {grid_center(g).round(2)} cell {g.cell:.2f} != {grid_center(tg).round(2)} {tg.cell:.2f}")
        if np.abs(xm.wrap(g.theta - tg.theta)).max() > 2:
            out.append("grid angles differ from the handoff theta")
    return out


def _veil_all_but(g: NeedleGrid, keep=(xm.A,), alpha: float = 0.3):
    for c in range(g.n):
        for r in range(g.n):
            if (c, r) not in keep:
                g.needle(c, r).set_alpha(alpha)
    return g


def _a_cam(zoom: float, g: NeedleGrid) -> dict:
    return dict(camera_width=FRAME_W / zoom, camera_center=g.site(*xm.A))


# ------------------------------------------------------------------------ boundaries

def end_of_hook(scene=None) -> Handoff:
    g = home_grid(xm.COLD)
    circ = a_circle(g)
    chips = roadmap_chips(0)
    return _done(Handoff(g, circ, chips, grid=g, a_circle=circ, chips=chips), scene)


def end_of_needles(scene=None) -> Handoff:
    g = home_grid(xm.COLD)
    name = xy_label()
    total = energy_total(xm.COLD)
    tag = wraps_tag()
    return _done(Handoff(g, name, total, tag, grid=g, xy_label=name, total=total, wraps=tag), scene)


def end_of_temperature(scene=None) -> Handoff:
    g = home_grid(xm.COLD)
    th = home_thermometer(xm.T_COLD)
    mk = th.marker(xm.T_BKT_NEAR, "≈ 0.9")
    q = label("?", size=theme.HEADING, color=theme.INK, weight="BOLD").next_to(mk, LEFT, buff=0.15)
    tag = wraps_tag()
    return _done(Handoff(g, th, mk, q, tag, grid=g, thermometer=th, T=th.T, marker=mk, question=q, wraps=tag), scene)


def end_of_vortices(scene=None) -> Handoff:
    g = home_grid(xm.COLD, "left")
    plot = StiffnessPlot()
    return _done(Handoff(g, plot, grid=g, plot=plot), scene)


def end_of_measure(scene=None) -> Handoff:
    g = home_grid(xm.COLD, "left")
    cb = clipboard_chip()
    f2 = place(paper_figure("p07_2", height=4.0, caption_text="Fig. 2, p. 7"), SLOT_FIG_MAIN)
    f4 = place(paper_figure("p08_1", height=2.0, caption_text="Fig. 4, p. 8"), SLOT_FIG_SMALL)
    return _done(Handoff(g, cb, f2, f4, grid=g, clipboard=cb, fig2=f2, fig4=f4), scene)


def end_of_diffusion(scene=None) -> Handoff:
    g = _veil_all_but(home_grid(xm.COLD))
    circ = a_circle(g)
    blob = noise_blob(g.needle(*xm.A).tip_point(), radius=0.06)
    cb = clipboard_chip()
    return _done(Handoff(g, circ, blob, cb, grid=g, a_circle=circ, blob=blob, clipboard=cb,
                         **_a_cam(HOME_A_ZOOM, g)), scene)


def end_of_flat(scene=None) -> Handoff:
    g = _veil_all_but(home_grid(xm.COLD))
    g.needle(*xm.A).set_alpha(0.35)          # A is now represented by its tip dot
    circ = a_circle(g)
    flat = flat_picture(g, zoom=HOME_A_ZOOM)
    cb = clipboard_chip()
    return _done(Handoff(g, flat, circ, cb, grid=g, a_circle=circ, flat=flat, clipboard=cb,
                         **_a_cam(HOME_A_ZOOM, g)), scene)


def end_of_blowup(scene=None) -> Handoff:
    g = _veil_all_but(home_grid(xm.COLD), alpha=0.0)
    g.dots.set_opacity(0)
    circ = a_circle(g)
    return _done(Handoff(g, circ, grid=g, a_circle=circ, **_a_cam(HOME_BLOWUP_END_ZOOM, g)), scene)


def end_of_circle(scene=None) -> Handoff:
    g = home_grid(xm.COLD)
    rings = g.circles()
    title = label("manifold-aware", size=theme.HEADING, color=theme.INK).move_to([0, HOME_TITLE_Y, 0])
    return _done(Handoff(g, rings, title, grid=g, rings=rings, title=title), scene)


def end_of_build(scene=None) -> Handoff:
    g = home_grid(xm.COLD, "left")
    rings = g.circles()
    tag = chip("manifold-aware", theme.INK, size=theme.SMALL).next_to(g, UP, buff=0.25)
    net = home_network(unet=True)
    pie = EffortPie(0.0, radius=0.32, labels=False).move_to(net.body.get_center() + DOWN * 0.15)
    phys = label("physics", size=theme.SMALL, color=SCORE).next_to(net.body, DOWN, buff=0.15)
    return _done(Handoff(g, rings, tag, net, pie, phys, grid=g, rings=rings, chip=tag, net=net, pie=pie,
                         pie_label=phys), scene)


def end_of_sample(scene=None) -> Handoff:
    g = home_grid(xm.POLISHED)
    gauge = home_gauge("energy jiggle", 0.6)
    return _done(Handoff(g, gauge, grid=g, gauge=gauge), scene)


def end_of_evidence(scene=None) -> Handoff:
    g = home_grid(xm.POLISHED, "left")
    cb = clipboard_chip()
    fig9 = Fig9Plot()
    return _done(Handoff(g, cb, fig9, grid=g, clipboard=cb, fig9=fig9, stars=fig9.stars), scene)


BOUNDARIES = ["hook", "needles", "temperature", "vortices", "measure", "diffusion", "flat", "blowup",
              "circle", "build", "sample", "evidence"]


def end_of(scene_id: str, scene=None) -> Handoff:
    return globals()[f"end_of_{scene_id}"](scene)
