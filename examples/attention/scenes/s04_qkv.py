import sys
from pathlib import Path

from manim import *
from explainer_kit import *
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from qkv_data import (  # noqa: E402
    WORDS, IT_IDX, Q_IT, KEYS, VALUES, X_ANIMAL, SCORES, WEIGHTS, BLEND,
    K_WIDE, Q_IT_WIDE, SCORES_WIDE, WEIGHTS_WIDE, percents,
)

XS = [-4.8, -2.4, 0.0, 2.4, 4.8]
ROW_Y = 0.9
BASE_Y = -2.55


def meq(tex, color=theme.INK, cap=0.32):
    return eq(tex, color=color, cap=cap)


def num_col(vals, color, cell=0.46, width=0.85, fmt="{:.1f}", size=22):
    g = VGroup()
    for v in vals:
        sq = Rectangle(width=width, height=cell, stroke_color=color, stroke_width=2, fill_color=color,
                       fill_opacity=0.12)
        t = Text(fmt.format(v), font=theme.MONO, font_size=size, color=theme.INK).move_to(sq)
        if t.width > width * 0.88:
            t.scale_to_fit_width(width * 0.88)
        g.add(VGroup(sq, t))
    return g.arrange(DOWN, buff=0)


def matrix_icon(seed, color, cell=0.15):
    rng = np.random.default_rng(seed)
    return Heatmap(rng.uniform(-1, 1, (4, 4)), color=color, cell=cell)


def bars_for(vals, unit, colors, texts):
    bars, nums = VGroup(), VGroup()
    for i, v in enumerate(vals):
        h = max(0.04, abs(v) * unit)
        r = Rectangle(width=0.6, height=h, stroke_width=0, fill_color=colors[i], fill_opacity=0.9)
        r.move_to([XS[i], BASE_Y, 0], aligned_edge=DOWN if v >= 0 else UP)
        bars.add(r)
        n = label(texts[i], size=theme.CAPTION, font=theme.MONO)
        n.next_to(r, UP if v >= 0 else DOWN, buff=0.1)
        nums.add(n)
    return bars, nums


class QueryKeyValue(NarratedScene):
    def construct(self):
        Q, K, V = self.color("query"), self.color("key"), self.color("value")
        IT, ANIMAL, STREET = self.color("it"), self.color("animal"), self.color("street")

        # 1. Library analogy -------------------------------------------------
        with self.beat() as b:
            qcard = VGroup(
                RoundedRectangle(corner_radius=0.15, width=3.4, height=1.5, stroke_color=Q,
                                 fill_color=Q, fill_opacity=0.1),
                label("Something that\ngets tired?", size=theme.BODY),
            )
            qcard[1].move_to(qcard[0])
            qcard.move_to(LEFT * 4.3 + UP * 0.6)
            qtag = label("your question", size=theme.SMALL, color=Q).next_to(qcard, DOWN, buff=0.2)

            books = VGroup()
            for name, contents, x in [("Animals", "cats, dogs…", 0.3),
                                      ("Roads", "streets…", 2.4),
                                      ("Weather", "rain, wind…", 4.5)]:
                spine = Rectangle(width=0.95, height=2.6, stroke_color=K, stroke_width=2,
                                  fill_color=K, fill_opacity=0.12)
                t = label(name, size=26).rotate(PI / 2).move_to(spine)
                page = RoundedRectangle(corner_radius=0.08, width=1.8, height=0.6, stroke_color=V,
                                        fill_color=V, fill_opacity=0.1)
                pt = label(contents, size=18).move_to(page)
                book = VGroup(VGroup(spine, t), VGroup(page, pt).next_to(spine, DOWN, buff=0.25))
                book.move_to(RIGHT * x + UP * 0.3)
                books.add(book)
            spine_tag = label("label on the spine", size=theme.SMALL, color=K).next_to(books, UP, buff=0.25)
            page_tag = label("contents inside", size=theme.SMALL, color=V).next_to(books, DOWN, buff=0.25)

            self.play(FadeIn(qcard, shift=RIGHT * 0.2), FadeIn(qtag), run_time=1.0)
            self.play(LaggedStart(*[FadeIn(bk[0], shift=UP * 0.2) for bk in books], lag_ratio=0.2),
                      FadeIn(spine_tag), run_time=1.4)
            self.play(LaggedStart(*[FadeIn(bk[1]) for bk in books], lag_ratio=0.2), FadeIn(page_tag),
                      run_time=1.2)
            match = Arrow(qcard.get_right(), books[0][0].get_left(), buff=0.15, color=Q, stroke_width=4)
            self.play(GrowArrow(match), Indicate(books[0][0], color=K, scale_factor=1.05), run_time=1.2)

        # 2. Every word gets a query ------------------------------------------
        with self.beat() as b:
            src = label("five words from:  The animal didn't cross the street because it was too tired.",
                        size=theme.SMALL, color=theme.MUTED).to_edge(UP, buff=0.3)
            toks = Sentence(WORDS, size=32)
            for t, x in zip(toks, XS):
                t.move_to([x, ROW_Y, 0])
            it = toks[IT_IDX]
            qvec = VectorCells(Q_IT, color=Q, cell=0.3).next_to(it, UP, buff=0.3)
            qlab = VGroup(label("query", size=theme.CAPTION, color=Q),
                          label("what am I looking for?", size=theme.SMALL, color=theme.MUTED)
                          ).arrange(DOWN, aligned_edge=LEFT, buff=0.08).next_to(qvec, RIGHT, buff=0.25)

            self.play(FadeOut(VGroup(qcard, qtag, books, spine_tag, page_tag, match)), run_time=0.6)
            self.play(FadeIn(src), LaggedStart(*[FadeIn(t, shift=UP * 0.1) for t in toks], lag_ratio=0.1),
                      run_time=1.0)
            self.play(it.animate.tint(IT), run_time=0.5)
            self.play(FadeIn(qvec, shift=UP * 0.3), run_time=0.8)
            self.play(FadeIn(qlab, shift=RIGHT * 0.1), run_time=0.6)

        # 3. Keys and values for every word ------------------------------------
        with self.beat() as b:
            kvecs, vvecs = VGroup(), VGroup()
            for i, t in enumerate(toks):
                k = VectorCells(KEYS[i], color=K, cell=0.26)
                v = VectorCells(VALUES[i], color=V, cell=0.26)
                VGroup(k, v).arrange(RIGHT, buff=0.12).next_to(t, DOWN, buff=0.25)
                kvecs.add(k)
                vvecs.add(v)
            klab = VGroup(Square(0.22, stroke_color=K, fill_color=K, fill_opacity=0.6),
                          label("key: what do I have to offer?", size=theme.CAPTION)).arrange(RIGHT, buff=0.2)
            vlab = VGroup(Square(0.22, stroke_color=V, fill_color=V, fill_opacity=0.6),
                          label("value: what I'll pass along if chosen", size=theme.CAPTION)).arrange(RIGHT, buff=0.2)
            legend = VGroup(klab, vlab).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to(DOWN * 2.6)
            self.play(LaggedStart(*[FadeIn(k, shift=DOWN * 0.15) for k in kvecs], lag_ratio=0.12),
                      FadeIn(klab), run_time=1.4)
            self.wait(max(0.1, b.duration * 0.35 - 1.4))
            self.play(LaggedStart(*[FadeIn(v, shift=DOWN * 0.15) for v in vvecs], lag_ratio=0.12),
                      FadeIn(vlab), run_time=1.4)

        # 4. Made by three learned matrices -------------------------------------
        with self.beat() as b:
            rows = VGroup()
            for name, color, out_vals, seed in [("W_Q", Q, None, 1), ("W_K", K, KEYS[0], 2), ("W_V", V, VALUES[0], 3)]:
                x = VectorCells(X_ANIMAL, color=theme.MUTED, cell=0.26, direction=RIGHT)
                mat = VGroup(matrix_icon(seed, color), meq(name, color=color, cap=0.3)).arrange(RIGHT, buff=0.1)
                outv = VectorCells(out_vals if out_vals is not None else [0.8, -0.2, 0.5, 0.6],
                                   color=color, cell=0.26, direction=RIGHT)
                row = VGroup(x, meq(r"\times", cap=0.3), mat, meq("=", cap=0.3), outv).arrange(RIGHT, buff=0.22)
                rows.add(row)
            rows.arrange(DOWN, buff=0.22, aligned_edge=LEFT).move_to(DOWN * 2.45)
            xlab = label("'animal' as numbers", size=theme.SMALL, color=theme.MUTED).next_to(rows, LEFT, buff=0.3)
            outlab = VGroup(*[label(n, size=theme.SMALL, color=c) for n, c in
                              [("query", Q), ("key", K), ("value", V)]])
            for lab, row in zip(outlab, rows):
                lab.next_to(row, RIGHT, buff=0.2)

            self.play(FadeOut(legend), Circumscribe(toks[0], color=ANIMAL, buff=0.06), run_time=0.8)
            self.play(FadeIn(xlab), LaggedStart(*[FadeIn(r[:3]) for r in rows], lag_ratio=0.25), run_time=1.4)
            self.play(LaggedStart(*[FadeIn(VGroup(r[3:], l), shift=RIGHT * 0.15) for r, l in zip(rows, outlab)],
                                  lag_ratio=0.25), run_time=1.2)
            self.play(Indicate(kvecs[0], color=K), Indicate(vvecs[0], color=V), run_time=1.0)

        # 5. Dot product: query of "it" with key of "animal" --------------------
        with self.beat() as b:
            self.play(FadeOut(VGroup(rows, xlab, outlab)), run_time=0.5)
            qc = num_col(Q_IT, Q)
            kc = num_col(KEYS[0], K)
            prods = KEYS[0] * Q_IT
            pc = num_col(prods, theme.MUTED, fmt="{:.2f}")
            times, equals = meq(r"\times", cap=0.3), meq("=", cap=0.3)
            panel = VGroup(qc, times, kc, equals, pc).arrange(RIGHT, buff=0.3).move_to(LEFT * 1.2 + DOWN * 2.3)
            heads = VGroup(label("query of 'it'", size=theme.SMALL, color=Q).next_to(qc, UP, buff=0.12),
                           label("key of 'animal'", size=theme.SMALL, color=K).next_to(kc, UP, buff=0.12))
            heads[0].shift(LEFT * 0.25)
            heads[1].shift(RIGHT * 0.25)
            sumline = Line(pc.get_corner(DL) + DOWN * 0.08, pc.get_corner(DR) + DOWN * 0.08, color=theme.INK)
            plus = label("add:", size=theme.SMALL, color=theme.MUTED).next_to(pc, RIGHT, buff=0.3)
            score = VGroup(label("score =", size=theme.BODY),
                           label(f"{SCORES[0]:.2f}", size=theme.BODY, color=theme.INK, font=theme.MONO)
                           ).arrange(RIGHT, buff=0.15).next_to(plus, RIGHT, buff=0.3)

            self.play(TransformFromCopy(qvec, qc), FadeIn(heads[0]), run_time=1.0)
            self.play(TransformFromCopy(kvecs[0], kc), FadeIn(heads[1]), FadeIn(times), run_time=1.0)
            self.play(FadeIn(equals), LaggedStart(*[
                AnimationGroup(Indicate(qc[i], color=Q, scale_factor=1.1), Indicate(kc[i], color=K, scale_factor=1.1),
                               FadeIn(pc[i], shift=LEFT * 0.2)) for i in range(4)], lag_ratio=0.5), run_time=2.4)
            self.play(FadeIn(plus), Create(sumline), run_time=0.5)
            self.play(TransformFromCopy(pc, score[1]), FadeIn(score[0]), run_time=1.0)
            dp = label("a dot product", size=theme.CAPTION, color=theme.MUTED).next_to(score, DOWN, buff=0.25)
            self.play(FadeIn(dp), run_time=0.5)

        # 6. Score against every word -------------------------------------------
        with self.beat() as b:
            gray = [ANIMAL] + [theme.MUTED] * 4
            sbars, snums = bars_for(SCORES, 0.55, gray, [f"{v:.2f}" for v in SCORES])
            axis = Line([-5.6, BASE_Y, 0], [5.6, BASE_Y, 0], stroke_color=theme.FAINT, stroke_width=2)
            slab = label("score", size=theme.CAPTION, color=theme.MUTED).move_to([-6.25, BASE_Y + 0.3, 0])

            self.play(FadeOut(VGroup(qc, kc, pc, times, equals, heads, sumline, plus, dp)),
                      score[1].animate.move_to(snums[0]), FadeOut(score[0]), run_time=0.8)
            self.play(Create(axis), FadeIn(slab), run_time=0.4)
            self.play(LaggedStart(*[GrowFromEdge(r, DOWN if SCORES[i] >= 0 else UP) for i, r in enumerate(sbars)],
                                  lag_ratio=0.15),
                      LaggedStart(*[FadeIn(n) for n in snums[1:]], lag_ratio=0.15),
                      ReplacementTransform(score[1], snums[0]), run_time=1.6)
            self.play(Indicate(sbars[0], color=ANIMAL, scale_factor=1.08), Indicate(toks[0], color=ANIMAL), run_time=1.0)

        # 7. Softmax ------------------------------------------------------------
        with self.beat() as b:
            pct = percents(WEIGHTS)
            wbars, wnums = bars_for(WEIGHTS, 2.4, gray, [f"{p}%" for p in pct])
            wlab = label("weight", size=theme.CAPTION, color=theme.MUTED).move_to(slab)
            note = VGroup(meq(r"\mathrm{softmax}", cap=0.3),
                          label(f"all positive  ·  {' + '.join(str(p) for p in pct)} = 100%",
                                size=theme.CAPTION, color=theme.MUTED)).arrange(RIGHT, buff=0.35)
            note.to_edge(DOWN, buff=0.3)
            self.play(FadeIn(note[0], shift=UP * 0.2), run_time=0.6)
            self.play(ReplacementTransform(sbars, wbars), ReplacementTransform(snums, wnums),
                      ReplacementTransform(slab, wlab), run_time=1.6)
            self.play(FadeIn(note[1]), run_time=0.6)

        # 8. Blend the values: the payoff ----------------------------------------
        with self.beat() as b:
            self.play(FadeOut(qlab), FadeOut(note), run_time=0.4)
            target = qvec.get_center()
            result = VectorCells(BLEND, color=V, cell=0.34).move_to(target)
            flying = VGroup(*[v.copy() for v in vvecs])
            self.play(FadeOut(qvec), LaggedStart(*[
                c.animate.move_to(target).set_fill(opacity=float(0.15 + 0.85 * WEIGHTS[i] / WEIGHTS.max()))
                .scale(0.5 + 0.5 * WEIGHTS[i] / WEIGHTS.max())
                for i, c in enumerate(flying)], lag_ratio=0.12), run_time=1.6)
            self.play(ReplacementTransform(flying, result), run_time=0.6)
            rlab = label("new 'it'", size=theme.CAPTION, color=IT).next_to(result, RIGHT, buff=0.25)
            p = percents(WEIGHTS)
            mix = VGroup(
                meq("v_{new\\ it}", color=IT, cap=0.36), meq("=", cap=0.36),
                meq(f"{p[0] / 100:.2f}", color=ANIMAL, cap=0.36), meq("v_{animal}", color=ANIMAL, cap=0.36),
                meq("+", cap=0.36), meq(f"{p[4] / 100:.2f}\\,v_{{tired}}", color=theme.MUTED, cap=0.36),
                meq("+", cap=0.36), meq(f"{p[3] / 100:.2f}\\,v_{{it}}", color=theme.MUTED, cap=0.36),
                meq("+\\ldots", color=theme.MUTED, cap=0.36),
            ).arrange(RIGHT, buff=0.14).to_edge(DOWN, buff=0.35)
            mix[3].shift(LEFT * 0.06)
            self.play(FadeIn(rlab), FadeIn(mix, shift=UP * 0.1), run_time=0.8)
            # 'it' visibly becomes mostly 'animal': box takes animal's purple, text keeps its orange.
            self.play(it.box.animate.set_stroke(ANIMAL, width=4).set_fill(ANIMAL, opacity=0.45),
                      Indicate(mix[2:4], color=ANIMAL, scale_factor=1.15),
                      Indicate(toks[0], color=ANIMAL), run_time=1.2)
            arc = attention_arc(it, toks[0], color=IT, weight=float(WEIGHTS[0] / WEIGHTS.max()))
            self.play(Create(arc), run_time=0.8)

        # 9. Payoff of the hook: tired -> wide ------------------------------------
        with self.beat() as b:
            wide = Token("wide.", size=32).move_to(toks[4])
            pw = percents(WEIGHTS_WIDE)
            colors_w = [theme.MUTED, theme.MUTED, STREET, theme.MUTED, theme.MUTED]
            nbars, nnums = bars_for(WEIGHTS_WIDE, 2.4, colors_w, [f"{x}%" for x in pw])
            kwide = VectorCells(K_WIDE, color=K, cell=0.26).move_to(kvecs[4])
            qwide = VectorCells(Q_IT_WIDE, color=Q, cell=0.34).move_to(result)
            qcap = label("query of 'it' (it has already seen 'wide')", size=theme.SMALL, color=Q
                         ).next_to(qwide, LEFT, buff=0.25)
            illus = caption("illustrative numbers", size=theme.SMALL).to_corner(DR, buff=0.35)
            src_wide = label("five words from:  The animal didn't cross the street because it was too wide.",
                             size=theme.SMALL, color=theme.MUTED).move_to(src)
            self.play(FadeOut(mix), FadeOut(rlab), Transform(toks[4], wide.tint(STREET)), FadeIn(illus),
                      Transform(src, src_wide), run_time=0.9)
            self.play(Transform(kvecs[4], kwide), Indicate(kvecs[4], color=K), run_time=0.8)
            self.play(ReplacementTransform(result, qwide), FadeIn(qcap), run_time=0.8)
            self.play(ReplacementTransform(wbars, nbars), ReplacementTransform(wnums, nnums), run_time=1.4)
            arc2 = attention_arc(it, toks[2], color=IT, weight=1.0)
            self.play(ReplacementTransform(arc, arc2),
                      toks[2].animate.tint(STREET),
                      it.box.animate.set_stroke(STREET, width=4).set_fill(STREET, opacity=0.45), run_time=1.2)

        # 10. Builds up over several layers ---------------------------------------
        with self.beat() as b:
            self.play(FadeOut(qcap), FadeOut(qwide), run_time=0.4)
            row = VGroup(toks, kvecs, vvecs)
            layers = VGroup(*[RoundedRectangle(corner_radius=0.2, width=row.width + 0.8, height=row.height + 0.7,
                                               stroke_color=theme.FAINT, stroke_width=2, fill_opacity=0)
                              .move_to(row).shift(UP * 0.18 * k + RIGHT * 0.18 * k) for k in range(3)])
            llabs = VGroup(*[label(f"layer {k + 1}", size=theme.SMALL, color=theme.INK)
                             .next_to(layers[k].get_corner(UL) + RIGHT * (0.3 + 1.25 * k), UR, buff=0.06)
                             for k in range(3)])
            self.play(LaggedStart(*[Create(l) for l in layers], lag_ratio=0.25), run_time=1.0)
            arcs = [attention_arc(it, toks[2], color=IT, weight=w) for w in (0.25, 0.6, 1.0)]
            self.play(Transform(arc2, arcs[0]), run_time=0.4)
            for k in range(3):
                self.play(layers[k].animate.set_stroke(theme.MUTED, width=3), FadeIn(llabs[k]),
                          Transform(arc2, arcs[k]), run_time=0.7)
            self.wait(0.4)
            # back to the 'tired' sentence for the rest of the video
            tired = Token("tired.", size=32).move_to(toks[4])
            back_bars, back_nums = bars_for(WEIGHTS, 2.4, gray, [f"{x}%" for x in percents(WEIGHTS)])
            kback = VectorCells(KEYS[4], color=K, cell=0.26).move_to(kvecs[4])
            self.play(FadeOut(layers), FadeOut(llabs), FadeOut(arc2),
                      Transform(toks[4], tired), Transform(kvecs[4], kback),
                      Transform(src, label("five words from:  The animal didn't cross the street because it was too tired.",
                                           size=theme.SMALL, color=theme.MUTED).move_to(src)),
                      toks[2].animate.untint(), it.animate.tint(IT),
                      ReplacementTransform(nbars, back_bars), ReplacementTransform(nnums, back_nums),
                      run_time=1.0)

        # 11. The matrices are learned -------------------------------------------
        with self.beat() as b:
            mats = VGroup()
            for name, color, seed in [("W_Q", Q, 11), ("W_K", K, 12), ("W_V", V, 13)]:
                m = matrix_icon(seed, color, cell=0.3)
                mats.add(VGroup(m, meq(name, color=color, cap=0.34)).arrange(DOWN, buff=0.2))
            mats.arrange(RIGHT, buff=1.2).move_to(DOWN * 2.2 + LEFT * 1.5)
            learned = label("learned from millions\nof example sentences", size=theme.CAPTION,
                            color=theme.MUTED).next_to(mats, RIGHT, buff=0.6)
            self.play(FadeOut(VGroup(back_bars, back_nums, wlab, axis, illus)), run_time=0.6)
            self.play(LaggedStart(*[FadeIn(m, shift=UP * 0.2) for m in mats], lag_ratio=0.2), run_time=1.0)
            self.play(FadeIn(learned), run_time=0.5)
            for step in range(4):
                new = VGroup()
                for k, (color, m) in enumerate(zip([Q, K, V], mats)):
                    new.add(matrix_icon(100 + 10 * step + k, color, cell=0.3).move_to(m[0]))
                self.play(*[Transform(m[0], h) for m, h in zip(mats, new)], run_time=0.6)
            link = attention_arc(toks[IT_IDX], toks[0], color=IT, weight=0.9)
            self.play(Create(link), toks[0].animate.tint(ANIMAL), run_time=1.0)
            nobody = label("nobody wrote this rule", size=theme.CAPTION, color=theme.INK).next_to(link, UP, buff=0.1)
            self.play(FadeIn(nobody), run_time=0.5)
        self.play(FadeOut(Group(*self.mobjects)), run_time=0.8)
