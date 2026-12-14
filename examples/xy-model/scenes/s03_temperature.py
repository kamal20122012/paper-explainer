import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import *  # noqa: E402,F403
import handoffs as H  # noqa: E402

PILE_X = {"tidy": -5.15, "messy": -3.7}
PILE_BASE = -2.0          # bottom edge of the lowest photo
PHOTO = 0.62              # photo side
STEP = 0.22               # each new photo sits this much higher on its pile
SHOTS = ["tidy", "tidy", "messy", "tidy", "tidy", "messy", "tidy"]
UNIT = 0.28               # bar height per photo (b3 counts -> b4 bars)


def how_often(T: float) -> float:
    """Schematic messy-vs-tidy frequency (illustration): 0 when frozen, ~0.8 when very hot, ~0.28 at 0.8."""
    return float(np.exp(-(0.9 / max(T, 1e-3)) ** 2))


def smoothstep(u: float) -> float:
    u = float(np.clip(u, 0, 1))
    return u * u * (3 - 2 * u)


def wild_frac(T: float) -> float:
    """How far from orderly toward wild the grid is: flips over 0.84..0.96 (illustration of the transition)."""
    return smoothstep((T - 0.84) / 0.12)


def photo(theta) -> VGroup:
    m = mini_grid(theta, side=PHOTO)
    bg = Square(PHOTO + 0.12, stroke_width=0, fill_color=theme.BG, fill_opacity=1).set_z_index(-1)
    return VGroup(bg, m)


class Temperature(NarratedScene):
    def construct(self):
        # hero:  the grid and the ORANGE thermometer that drives it (shaking, photo piles, the flip near 0.9).
        # stage: grid at HOME_GRID; thermometer at HOME_THERMO; photo piles in the empty left third;
        #        A/B readouts in the band above the grid (as in needles).
        # exit:  H.end_of_temperature(): COLD grid; thermometer at 0.8 with '≈ 0.9' tick and '?'; 'wraps around'.
        h = H.end_of_needles(self)
        g, name, total, wraps = h.grid, h.xy_label, h.total, h.wraps
        tag = illustration_tag(corner=UL).set_z_index(50)
        T = ValueTracker(0.05)
        th = home_thermometer(tracker=T)

        # 1. Energy alone: every needle lines up (the total drops to its floor). The thermometer arrives, near 0.
        with self.beat() as b:
            live = always_redraw(lambda: energy_total(value=xm.energy(g.theta)))
            self.remove(total)
            self.add(live)
            self.play(FadeOut(name, run_time=0.5), FadeIn(tag, run_time=0.5))
            self.play(g.turn_to(xm.FROZEN), run_time=max(2.0, b.duration * 0.4), rate_func=smooth)
            live.clear_updaters()
            self.wait(0.3)
            self.play(FadeOut(live, shift=RIGHT * 0.2, run_time=0.5),
                      FadeIn(th, shift=LEFT * 0.4, run_time=0.9))

        # 2. Temperature = shaking: the thermometer climbs, the jitter and the ORANGE wiggles grow with it.
        with self.beat() as b:
            amp = ValueTracker(4.0)
            wig = always_redraw(lambda: g.wiggles(amp.get_value()))
            self.add(wig)
            rng = np.random.default_rng(3)
            steps = max(5, int(b.duration * 0.85 / 0.5))
            dt = b.duration * 0.85 / steps
            for k in range(1, steps + 1):
                Tk = 0.05 + (xm.T_COLD - 0.05) * k / steps
                target = xm.wrap360(rng.normal(0, 40 * Tk, (8, 8)))
                self.play(T.animate.set_value(Tk), amp.animate.set_value(4 + 26 * Tk),
                          g.turn_to(target), run_time=dt, rate_func=linear)

        # 3. Snap photos now and then: each flash drops a copy on the 'tidy' or 'messy' pile; tidy grows faster.
        with self.beat() as b:
            wig.clear_updaters()
            self.play(FadeOut(wig), run_time=0.3)
            self.remove(amp)
            heads = VGroup(*[label(k, size=theme.CAPTION, color=theme.INK).move_to([x, PILE_BASE - 0.35, 0])
                             for k, x in PILE_X.items()])
            boltz = VGroup(label("Boltzmann distribution", size=theme.CAPTION, color=theme.MUTED),
                           label("p ∝ e^(−E/T)", size=theme.CAPTION, color=theme.MUTED, font=theme.MONO))
            boltz.arrange(DOWN, buff=0.12).move_to([np.mean(list(PILE_X.values())), 2.2, 0])
            self.play(FadeIn(heads, shift=UP * 0.15), run_time=0.5)
            piles = {"tidy": VGroup(), "messy": VGroup()}
            rng = np.random.default_rng(11)
            per = max(0.75, (b.duration - 1.6) / len(SHOTS))
            tidy_i, messy_i = 0, 0
            for kind in SHOTS:
                if kind == "tidy":
                    state = xm.COLD_VARIANTS[tidy_i]
                    tidy_i += 1
                else:
                    state = xm.hot_grid(seed=40 + messy_i)
                    messy_i += 1
                self.play(g.turn_to(state), run_time=per * 0.35)
                flash = Square(g.width + 0.3, stroke_width=0, fill_color=WHITE, fill_opacity=0.16).move_to(g)
                snap = photo(state)
                snap.scale(g.width / PHOTO).move_to(g)
                n = len(piles[kind])
                dest = np.array([PILE_X[kind], PILE_BASE + PHOTO / 2 + n * STEP, 0])
                self.add(flash)
                self.play(FadeOut(flash), run_time=per * 0.2)
                self.play(snap.animate.scale(PHOTO / g.width).rotate(np.radians(rng.uniform(-6, 6)))
                          .move_to(dest), run_time=per * 0.45, rate_func=smooth)
                snap.set_z_index(n)
                piles[kind].add(snap)
            self.play(FadeIn(boltz), run_time=0.6)

        # 4. Turn the heat down: only tidy photos. Crank it up: the piles level off. The grid follows live.
        with self.beat() as b:
            H0 = UNIT * SHOTS.count("tidy")

            def bar(kind):
                hgt = H0 if kind == "tidy" else max(0.01, H0 * how_often(T.get_value()))
                return Rectangle(width=PHOTO, height=hgt, stroke_width=0, fill_color=theme.INK,
                                 fill_opacity=0.85).move_to([PILE_X[kind], PILE_BASE + hgt / 2, 0])
            bars = {k: bar(k) for k in PILE_X}
            self.play(*[ReplacementTransform(piles[k], bars[k]) for k in PILE_X], run_time=0.8)
            bars["messy"].add_updater(lambda m: m.become(bar("messy")))
            base = xm.COLD_VARIANTS[len(SHOTS)]

            def follow(m):
                t = T.get_value()
                if t <= xm.T_COLD:
                    m.set_angles(xm.lerp_angle(xm.FROZEN, base, t / xm.T_COLD))
                else:
                    m.set_angles(xm.lerp_angle(base, xm.HOT, wild_frac(t)))
            self.play(g.turn_to(base), T.animate.set_value(xm.T_COLD), run_time=0.5)
            g.add_updater(follow)
            leg = max(1.6, b.duration * 0.33)
            self.play(T.animate.set_value(0.05), run_time=leg, rate_func=smooth)
            self.wait(0.3)
            self.play(T.animate.set_value(2.0), run_time=leg * 1.1, rate_func=smooth)
            g.clear_updaters()
            bars["messy"].clear_updaters()

        # 5. In between, at a cool 0.8: the needles relax into our grid; A and B read 350 and 10.
        with self.beat() as b:
            self.play(FadeOut(VGroup(bars["tidy"], bars["messy"], heads, boltz)), run_time=0.5)
            self.play(T.animate.set_value(xm.T_COLD), g.turn_to(xm.COLD), run_time=max(1.6, b.duration * 0.4),
                      rate_func=smooth)
            pA, pB = g.site(*xm.A), g.site(*xm.B)
            rA = label("A  350°", size=theme.BODY, color=theme.INK, font=theme.MONO).move_to([pA[0] - 0.8, 3.2, 0])
            rB = label("B  10°", size=theme.BODY, color=theme.INK, font=theme.MONO).move_to([pB[0] + 0.8, 3.2, 0])
            lA = DashedLine(rA.get_bottom() + DOWN * 0.05, g.needle(*xm.A).tip_point() + UP * 0.08,
                            stroke_color=theme.MUTED, stroke_width=1.5, dash_length=0.06)
            lB = DashedLine(rB.get_bottom() + DOWN * 0.05, g.needle(*xm.B).tip_point() + UP * 0.08,
                            stroke_color=theme.MUTED, stroke_width=1.5, dash_length=0.06)
            self.play(FadeIn(rA), FadeIn(rB), Create(lA), Create(lB), run_time=0.7)

        # 6. At a hot 1.3 shaking wins: the needles turn (not fade) into the hot grid.
        with self.beat() as b:
            self.play(FadeOut(VGroup(rA, rB, lA, lB)), run_time=0.4)
            self.play(T.animate.set_value(xm.T_HOT), g.turn_to(xm.HOT), run_time=max(1.8, b.duration * 0.55),
                      rate_func=smooth)

        # 7. DELIGHT: scrub the thermometer across 0.9, slower each time; the grid flips with it; rest at 0.8.
        with self.beat() as b:
            t = H.end_of_temperature()
            mk = th.marker(xm.T_BKT_NEAR, "≈ 0.9")
            self.play(FadeIn(mk, shift=RIGHT * 0.1), run_time=0.5)

            def follow2(m):
                m.set_angles(xm.lerp_angle(xm.COLD, xm.HOT, wild_frac(T.get_value())))
            g.add_updater(follow2)
            path = [(0.8, 0.9), (1.0, 0.8), (0.8, 0.95), (0.97, 1.15), (0.83, 1.35), (0.95, 1.55), (0.8, 1.7)]
            scale = min(1.0, max(0.7, (b.duration - 2.4) / sum(d for _, d in path)))
            for v, d in path:
                self.play(T.animate.set_value(v), run_time=d * scale, rate_func=smooth)
            g.clear_updaters()
            g.set_angles(xm.COLD)
            q = t.question
            self.wait(0.5)
            self.play(FadeIn(q, scale=1.4), FadeOut(tag), run_time=0.6)
            self.remove(T)
            print("HANDOFF temperature:", H.mismatch(self, t))
