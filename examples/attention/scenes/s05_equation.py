import sys
from pathlib import Path

from manim import *
from explainer_kit import *
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from qkv_data import (  # noqa: E402
    WORDS, IT_IDX, QS, KEYS, VALUES, SCORES, GRID, GRID_W, OUT, RAW_SCALE, softmax, percents,
)

NAMES = [w.rstrip(".") for w in WORDS]
CELL = 0.8
STRIP_CELL = 1.05


def meq(tex, color=theme.INK, cap=0.32):
    return eq(tex, color=color, cap=cap)


def matrix_rows(mat, color, cell=0.34):
    return VGroup(*[VectorCells(r, color=color, cell=cell, direction=RIGHT) for r in mat]).arrange(DOWN, buff=0)


def matrix_cols(mat, color, cell=0.34):
    return VGroup(*[VectorCells(r, color=color, cell=cell, direction=DOWN) for r in mat]).arrange(RIGHT, buff=0)


def num_grid(mat, cell=CELL, fmt="{:.2f}", color=theme.INK):
    """Grid of numbered cells; brightness encodes value. .cells[r][c] = VGroup(square, text)."""
    flat = np.asarray(mat).ravel()
    lo, hi = flat.min(), flat.max()
    rows = VGroup()
    for r in mat:
        row = VGroup()
        for v in r:
            sq = Square(cell, stroke_width=1, stroke_color=theme.FAINT)
            a = (v - lo) / ((hi - lo) or 1)
            sq.set_fill(interpolate_color(theme.BG, color, 0.06 + 0.5 * a), opacity=1)
            t = label(fmt.format(v), size=theme.SMALL, font=theme.MONO).move_to(sq)
            if t.width > cell * 0.86:
                t.scale_to_fit_width(cell * 0.86)
            row.add(VGroup(sq, t))
        rows.add(row.arrange(RIGHT, buff=0))
    g = rows.arrange(DOWN, buff=0)
    g.cells = rows
    return g


def col_labels(cols_mob, names, base_buff=0.12):
    """Labels above columns, staggered in two heights so neighbours never collide."""
    out = VGroup()
    for i, n in enumerate(names):
        lab = label(n, size=theme.SMALL, color=theme.MUTED)
        lab.next_to(cols_mob[i], UP, buff=base_buff + (0.32 if i % 2 else 0))
        out.add(lab)
    return out


class TheEquation(NarratedScene):
    def construct(self):
        Q, K, V = self.color("query"), self.color("key"), self.color("value")
        IT, ANIMAL = self.color("it"), self.color("animal")
        COMPUTE = self.color("compute")

        # Equation assembled from parts so each piece can be pointed at.
        cap = 0.42
        lhs = meq(r"\mathrm{Attention}(Q,K,V)", cap=cap)
        eqsign = meq("=", cap=cap)
        sm = meq(r"\mathrm{softmax}", cap=cap)
        num = meq(r"QK^T", cap=cap)
        den = meq(r"\sqrt{d_k}", cap=cap)
        bar = Line(LEFT, RIGHT, stroke_width=3, color=theme.INK)
        bar.set_width(max(num.width, den.width) + 0.15)
        frac = VGroup(num, bar, den).arrange(DOWN, buff=0.1)
        lp, rp = meq("(", cap=cap), meq(")", cap=cap)
        for p in (lp, rp):
            p.stretch_to_fit_height(frac.height * 1.08)
        vv = meq("V", cap=cap)
        full = VGroup(lhs, eqsign, sm, lp, frac, rp, vv).arrange(RIGHT, buff=0.12)
        eqsign.shift(RIGHT * 0.08)
        VGroup(sm, lp, frac, rp, vv).shift(RIGHT * 0.16)
        for m in (lhs, eqsign, sm, vv, lp, rp):
            m.set_y(bar.get_y())
        full.move_to(UP * 1.4)

        # 1. The formula, next to the 'it' scores we just computed -----------
        with self.beat() as b:
            strip = VGroup(*[VGroup(Square(STRIP_CELL, stroke_width=1.5, stroke_color=IT,
                                           fill_color=interpolate_color(theme.BG, theme.INK, 0.06), fill_opacity=1),
                                    label(f"{v:.2f}", size=theme.CAPTION, font=theme.MONO))
                             for v in SCORES])
            for c in strip:
                c[1].move_to(c[0])
            strip.arrange(RIGHT, buff=0).move_to(DOWN * 1.4)
            slabs = VGroup(*[label(n, size=theme.SMALL, color=ANIMAL if i == 0 else theme.MUTED)
                             .next_to(strip[i], DOWN, buff=0.15) for i, n in enumerate(NAMES)])
            stitle = label("the 'it' scores from before", size=theme.CAPTION, color=IT).next_to(strip, UP, buff=0.25)
            self.play(FadeIn(strip), FadeIn(slabs), FadeIn(stitle), run_time=0.8)
            self.play(Write(full), run_time=min(2.6, b.duration * 0.5))
            seen = label("every piece: something you've already seen", size=theme.CAPTION,
                         color=theme.MUTED).next_to(full, UP, buff=0.5)
            self.play(FadeIn(seen, shift=DOWN * 0.1), run_time=0.6)

        # 2. Q times K transpose: the whole score grid ---------------------------
        with self.beat() as b:
            self.play(FadeOut(seen), FadeOut(stitle), full.animate.scale(0.75).to_edge(UP, buff=0.3), run_time=0.8)
            self.play(num[0].animate.set_color(Q), num[1:].animate.set_color(K), run_time=0.5)

            qm = matrix_rows(QS, Q)
            ktm = matrix_cols(KEYS, K)
            grid = num_grid(GRID)
            times, equals = meq(r"\times", cap=0.3), meq("=", cap=0.3)
            row = VGroup(qm, times, ktm, equals, grid).arrange(RIGHT, buff=0.35).move_to(DOWN * 0.55 + RIGHT * 0.6)
            rlabels = VGroup(*[label(n, size=theme.SMALL, color=IT if i == IT_IDX else theme.MUTED)
                               .next_to(qm[i], LEFT, buff=0.15) for i, n in enumerate(NAMES)])
            for lab in rlabels:
                lab.align_to(rlabels, RIGHT)
            gcl = col_labels(grid.cells[0], NAMES)
            gcl[0].set_color(ANIMAL)
            names = VGroup(meq("Q", color=Q, cap=0.3).next_to(qm, DOWN, buff=0.25),
                           meq("K^T", color=K, cap=0.3).next_to(ktm, DOWN, buff=0.25),
                           label("every score", size=theme.CAPTION, color=theme.MUTED).next_to(grid, DOWN, buff=0.25))
            names[1].align_to(names[0], DOWN)

            self.play(FadeIn(qm), FadeIn(rlabels), FadeIn(names[0]), FadeOut(slabs), run_time=0.8)
            self.play(FadeIn(times), FadeIn(ktm), FadeIn(names[1]), run_time=0.7)
            # The strip from s04 drops into the 'it' row; the other rows fill in around it.
            self.play(FadeIn(equals), Transform(strip, grid.cells[IT_IDX].copy()), run_time=1.0)
            others = VGroup(*[grid.cells[r] for r in range(5) if r != IT_IDX])
            self.play(LaggedStart(*[FadeIn(r, shift=DOWN * 0.1) for r in others], lag_ratio=0.15),
                      FadeIn(gcl), FadeIn(names[2]), run_time=1.0)
            self.remove(strip)
            self.add(grid.cells[IT_IDX])
            cell = grid.cells[IT_IDX][0]
            hl = VGroup(SurroundingRectangle(qm[IT_IDX], color=IT, buff=0.03),
                        SurroundingRectangle(ktm[0], color=ANIMAL, buff=0.03),
                        SurroundingRectangle(cell, color=theme.INK, buff=0.02, stroke_width=3))
            call = label("2.48 = 'it' · 'animal', from before", size=theme.CAPTION,
                         color=theme.INK).next_to(names[2], DOWN, buff=0.15)
            self.play(Create(hl), FadeIn(call, shift=UP * 0.1), run_time=1.0)

        # 3. One big matrix multiplication -------------------------------------
        with self.beat() as b:
            gpu = gpu_grid(rows=3, cols=24, cell=0.12)
            one = label("one matrix multiplication: all 25 scores at once", size=theme.CAPTION, color=theme.INK)
            VGroup(gpu, one).arrange(RIGHT, buff=0.3).to_edge(DOWN, buff=0.3)
            glab = label("GPU cores", size=theme.CAPTION, color=theme.MUTED).move_to(one, aligned_edge=LEFT)
            self.play(FadeOut(hl), FadeOut(call), FadeOut(names[2]), FadeIn(gpu), FadeIn(glab), run_time=0.6)
            flash = SurroundingRectangle(grid, buff=0, stroke_width=0, fill_color=COMPUTE, fill_opacity=0.35)
            self.play(FadeIn(flash), *[sq.animate.set_fill(COMPUTE, opacity=1) for sq in gpu], run_time=0.7)
            self.play(ReplacementTransform(glab, one), run_time=0.6)
            self.play(FadeOut(flash), *[sq.animate.set_fill(theme.FAINT, opacity=1) for sq in gpu], run_time=0.8)

        # 4. Softmax row by row, then times V ---------------------------------
        with self.beat() as b:
            self.play(FadeOut(VGroup(gpu, one)), Circumscribe(sm, color=theme.INK, buff=0.06), run_time=0.8)
            wgrid = num_grid(GRID_W).move_to(grid)
            self.play(LaggedStart(*[Transform(grid.cells[r], wgrid.cells[r]) for r in range(5)], lag_ratio=0.25),
                      run_time=1.6)
            wname = label("weights: each row sums to 1", size=theme.CAPTION, color=theme.MUTED
                          ).next_to(grid, DOWN, buff=0.25)
            self.play(FadeIn(wname), run_time=0.4)
            # Clear Q and K^T; slide the weights left and multiply by V.
            shift = LEFT * (grid.get_left()[0] + 4.6)
            self.play(FadeOut(VGroup(qm, times, ktm, equals, names[0], names[1])),
                      VGroup(grid, gcl, wname).animate.shift(shift),
                      *[lab.animate.next_to(grid.cells[i].copy().shift(shift), LEFT, buff=0.15)
                        for i, lab in enumerate(rlabels)], run_time=0.8)
            vm = matrix_rows(VALUES, V)
            om = matrix_rows(OUT, V)
            t2, e2 = meq(r"\times", cap=0.3), meq("=", cap=0.3)
            VGroup(t2, vm, e2, om).arrange(RIGHT, buff=0.35).next_to(grid, RIGHT, buff=0.35)
            vname = meq("V", color=V, cap=0.3).next_to(vm, DOWN, buff=0.25)
            oname = label("new word vectors", size=theme.CAPTION, color=theme.MUTED).next_to(om, DOWN, buff=0.25)
            olab = label("new 'it'", size=theme.CAPTION, color=IT).next_to(om[IT_IDX], RIGHT, buff=0.2)
            self.play(vv.animate.set_color(V), FadeIn(t2), FadeIn(vm), FadeIn(vname), run_time=0.7)
            self.play(FadeIn(e2), TransformFromCopy(vm, om), FadeIn(oname), run_time=1.0)
            self.play(FadeIn(olab), Indicate(om[IT_IDX], color=ANIMAL), run_time=0.8)

        # 5. The last piece: divide by sqrt(d_k) -------------------------------
        with self.beat() as b:
            mats = VGroup(grid, gcl, wname, rlabels, t2, vm, e2, om, vname, oname, olab)
            self.play(FadeOut(mats), run_time=0.6)
            self.play(full.animate.scale(1 / 0.75).move_to(UP * 1.2), run_time=0.8)
            self.play(Circumscribe(den, color=theme.INK, buff=0.08), den.animate.scale(1.12), run_time=1.2)
            dk = VGroup(meq("d_k", cap=0.34),
                        label("= how many numbers in each key vector", size=theme.CAPTION, color=theme.MUTED)
                        ).arrange(RIGHT, buff=0.2).next_to(full, DOWN, buff=0.6)
            self.play(FadeIn(dk, shift=UP * 0.1), run_time=0.6)

        # 6. Large dot products make softmax collapse ---------------------------
        with self.beat() as b:
            self.play(FadeOut(dk), full.animate.scale(0.75).to_edge(UP, buff=0.3), run_time=0.7)
            c = ValueTracker(1.0)
            base_y, width, gap = -2.7, 0.8, 0.9
            x0 = -(len(NAMES) - 1) * (width + gap) / 2

            def chart():
                w = softmax(SCORES * c.get_value())
                pct = percents(w)
                g = VGroup()
                for i, wi in enumerate(w):
                    x = x0 + i * (width + gap)
                    r = Rectangle(width=width, height=max(0.03, 3.0 * wi), stroke_width=0,
                                  fill_color=ANIMAL if i == 0 else theme.MUTED, fill_opacity=0.9)
                    r.move_to([x, base_y, 0], aligned_edge=DOWN)
                    t = label(f"{pct[i]}%", size=theme.CAPTION, font=theme.MONO).next_to(r, UP, buff=0.08)
                    g.add(r, t)
                return g

            bars = always_redraw(chart)
            words = VGroup(*[label(n, size=theme.SMALL, color=ANIMAL if i == 0 else theme.MUTED)
                             .move_to([x0 + i * (width + gap), base_y - 0.3, 0]) for i, n in enumerate(NAMES)])
            axis = Line([x0 - 0.7, base_y, 0], [-x0 + 0.7, base_y, 0], stroke_color=theme.FAINT, stroke_width=2)
            title = label("softmax weights for 'it'", size=theme.CAPTION, color=IT).move_to(
                [x0 - 0.4, 1.95, 0], aligned_edge=LEFT)
            readout = always_redraw(lambda: label(f"scores × {c.get_value():.1f}", size=theme.CAPTION,
                                                  font=theme.MONO, color=theme.INK)
                                    .move_to([-x0 + 0.4, 1.95, 0], aligned_edge=RIGHT))
            self.play(FadeIn(axis), FadeIn(words), FadeIn(bars), FadeIn(title), FadeIn(readout), run_time=0.8)
            why = label("64 numbers per key: add 64 products and raw scores come out about 8× larger",
                        size=theme.CAPTION, color=theme.MUTED).move_to(UP * 1.35)
            self.play(FadeIn(why), run_time=0.6)
            self.play(c.animate.set_value(RAW_SCALE), run_time=max(2.0, b.duration - 3.0), rate_func=smooth)

        # 7. Vanishing gradients; divide by sqrt(64) = 8 ------------------------
        with self.beat() as b:
            stall = label("almost all weight on one word  →  gradients ≈ 0, learning stalls",
                          size=theme.CAPTION, color=theme.INK).move_to(UP * 1.35)
            self.play(ReplacementTransform(why, stall), run_time=0.6)
            self.wait(min(2.0, b.duration * 0.3))
            fix = meq(r"\div\sqrt{64}\ =\ \div\,8", cap=0.4).move_to(UP * 1.35)
            self.play(FadeOut(stall), FadeIn(fix), Circumscribe(den, color=theme.INK, buff=0.06), run_time=0.8)
            self.play(c.animate.set_value(1.0), run_time=2.0, rate_func=smooth)
            gentle = label("back to 59%: every word still gets some say", size=theme.CAPTION,
                           color=theme.INK).next_to(fix, DOWN, buff=0.25)
            self.play(FadeIn(gentle), run_time=0.6)
        bars.clear_updaters()
        readout.clear_updaters()
        self.play(FadeOut(Group(*self.mobjects)), run_time=0.8)
