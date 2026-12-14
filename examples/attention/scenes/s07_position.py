from manim import *
from explainer_kit import *

SENTENCE = "The animal didn't cross the street because it was too tired."

D_MODEL = 16          # small d for the picture (paper: 512)
DIMS = [0, 1, 2, 3, 4, 5]   # i in PE(pos, 2i) = sin(pos / 10000^(2i/d))
POS_MAX = 50


def pe(pos: float, i: int, d: int = D_MODEL) -> float:
    return float(np.sin(pos / 10000 ** (2 * i / d)))


# Deterministic stand-in embeddings (illustrative).
EMB = {
    "dog": [0.9, -0.3, 0.5, 0.2, -0.7, 0.4],
    "bites": [-0.2, 0.8, -0.6, 0.7, 0.1, -0.4],
    "man": [0.4, 0.5, 0.9, -0.5, 0.3, 0.8],
}


class PositionalEncoding(NarratedScene):
    def construct(self):
        IT, ANIMAL, POS = self.color("it"), self.color("animal"), self.color("position")

        # 1. Attention is order-blind: shuffle the words, the arcs just follow.
        with self.beat() as b:
            s = Sentence(SENTENCE, size=32).move_to(DOWN * 0.3)
            it = s.find("it").tint(IT)
            s.find("animal").tint(ANIMAL)
            targets = {s.index_of("animal"): 1.0, s.index_of("tired"): 0.55, s.index_of("street"): 0.3,
                       s.index_of("cross"): 0.3}
            arcs = always_redraw(lambda: VGroup(*[
                attention_arc(it, s[k], color=IT, weight=w, max_stroke=6) for k, w in targets.items()]))
            self.play(FadeIn(s), run_time=0.6)
            self.play(Create(arcs), run_time=0.8)
            self.wait(0.6)
            order = [8, 2, 10, 0, 5, 7, 3, 1, 9, 4, 6]
            slots = [t.get_center().copy() for t in s]
            # Re-pack left-to-right with natural widths so tokens never overlap.
            gap = 0.22
            total = sum(s[k].width for k in order) + gap * (len(order) - 1)
            x = s.get_center()[0] - total / 2
            moves = []
            for k in order:
                tgt = np.array([x + s[k].width / 2, s[k].get_center()[1], 0])
                moves.append(s[k].animate.move_to(tgt))
                x += s[k].width + gap
            self.play(*moves, run_time=1.6, path_arc=0.6)
            cap = caption("shuffled: same arcs, same weights", size=theme.CAPTION).shift(UP * 0.4)
            self.play(FadeIn(cap), Indicate(it, color=IT), run_time=0.8)

        # 2. dog bites man == man bites dog, as far as attention is concerned.
        with self.beat() as b:
            arcs.clear_updaters()
            self.play(FadeOut(VGroup(s, arcs, cap)), run_time=0.5)
            rows = VGroup()
            for words, y in [("dog bites man", 1.5), ("man bites dog", -1.3)]:
                sent = Sentence(words, size=36, buff=0.9).move_to(UP * y)
                vecs = VGroup(*[VectorCells(EMB[t.word][:5], color=theme.INK, cell=0.3, direction=RIGHT)
                                .next_to(t, DOWN, buff=0.3) for t in sent])
                rows.add(VGroup(sent, vecs))
            out_l = label("attention output", size=theme.SMALL, color=theme.MUTED)
            out_l.next_to(rows[0][1], LEFT, buff=0.5)
            self.play(LaggedStart(FadeIn(rows[0][0]), FadeIn(rows[1][0]), lag_ratio=0.4), run_time=1.0)
            self.play(LaggedStart(*[FadeIn(v, shift=DOWN * 0.1) for r in rows for v in r[1]], lag_ratio=0.1),
                      FadeIn(out_l), run_time=1.4)
            # Matching outlines (local colors, outside the concept vocabulary).
            links = VGroup()
            for w, col in [("dog", theme.INK), ("man", theme.INK), ("bites", theme.INK)]:
                for r in rows:
                    v = r[1][r[0].index_of(w)]
                    links.add(SurroundingRectangle(v, color=col, buff=0.07, stroke_width=3, corner_radius=0.05))
            same = VGroup(*[label("same", size=theme.SMALL, color=links[2 * k].get_color())
                            .next_to(links[2 * k + 1], DOWN, buff=0.12) for k in range(3)])
            self.play(LaggedStart(*[Create(l) for l in links], lag_ratio=0.15), run_time=1.4)
            self.play(FadeIn(same), run_time=0.5)
            links.add(same)
            note = caption("same words in → same vectors out, just reordered  ·  illustrative vectors", size=theme.CAPTION)
            self.play(FadeIn(note), run_time=0.6)

        # 3. Add a position signal to every word vector.
        with self.beat() as b:
            self.play(FadeOut(VGroup(rows, links, note, out_l)), run_time=0.5)
            cols = VGroup()
            for p, w in enumerate(["dog", "bites", "man"], start=1):
                tok = Token(w, size=32)
                emb = VectorCells(EMB[w], color=theme.INK, cell=0.32)
                posv = [pe(p, i) for i in DIMS]
                pvec = VectorCells(posv, color=POS, cell=0.32)
                summed = VectorCells([e + q for e, q in zip(EMB[w], posv)],
                                     color=interpolate_color(theme.INK, POS, 0.5), cell=0.32)
                plus = label("+", size=theme.HEADING, color=theme.MUTED)
                eqs = label("=", size=theme.HEADING, color=theme.MUTED)
                body = VGroup(emb, plus, pvec, eqs, summed).arrange(RIGHT, buff=0.25)
                tok.next_to(emb, UP, buff=0.35)
                plab = label(f"position {p}", size=theme.SMALL, color=POS).next_to(pvec, DOWN, buff=0.2)
                cols.add(VGroup(tok, body, plab))
            cols.arrange(RIGHT, buff=1.0).move_to(DOWN * 0.1)
            for c in cols:
                c[0].next_to(c[1][0], UP, buff=0.35)
            cols.move_to(ORIGIN)
            ill = caption("word vectors illustrative · position values from the paper's formula", size=theme.SMALL)
            self.play(LaggedStart(*[AnimationGroup(FadeIn(c[0]), FadeIn(c[1][0])) for c in cols], lag_ratio=0.2),
                      FadeIn(ill), run_time=1.0)
            self.play(LaggedStart(*[AnimationGroup(FadeIn(c[1][1]), FadeIn(c[1][2], shift=LEFT * 0.2),
                                                   FadeIn(c[2])) for c in cols], lag_ratio=0.25), run_time=1.4)
            self.play(LaggedStart(*[AnimationGroup(FadeIn(c[1][3]), TransformFromCopy(VGroup(c[1][0], c[1][2]),
                                                                                    c[1][4]))
                                    for c in cols], lag_ratio=0.25), run_time=1.4)

        # 4. The paper's waves.
        with self.beat() as b:
            self.play(FadeOut(cols), FadeOut(ill), run_time=0.5)
            formula = eq(r"PE_{(pos,\,2i)} = \sin\left(\frac{pos}{10000^{\,2i/d}}\right)", color=theme.INK,
                         height=0.75).to_edge(UP, buff=0.3).shift(LEFT * 0.8)
            waves = VGroup()
            ys = [2.0 - 0.88 * k for k in range(len(DIMS))]
            for k, i in enumerate(DIMS):
                ax = Axes(x_range=[0, POS_MAX, 10], y_range=[-1.1, 1.1, 1], x_length=9, y_length=0.62,
                          tips=False, axis_config={"stroke_color": theme.FAINT, "stroke_width": 1.5,
                                                   "include_ticks": False})
                ax.move_to(np.array([-0.8, ys[k], 0]))
                g = ax.plot(lambda x, i=i: pe(x, i), x_range=[0, POS_MAX, 0.1], color=POS,
                            stroke_width=2.5, use_smoothing=False)
                g.set_stroke(opacity=1 - 0.09 * k)
                tag = label(f"dim {2 * i}", size=theme.SMALL, color=theme.MUTED).next_to(ax, LEFT, buff=0.25)
                waves.add(VGroup(ax, g, tag))
            fast = label("fast", size=theme.SMALL, color=POS).next_to(waves[0][2], UP, buff=0.2)
            slow = label("slow", size=theme.SMALL, color=POS).next_to(waves[-1][2], DOWN, buff=0.2)
            xlab = label("position in sentence  →", size=theme.SMALL, color=theme.MUTED)
            xlab.next_to(waves[-1][0], DOWN, buff=0.25)
            self.play(Write(formula), run_time=1.2)
            self.play(LaggedStart(*[AnimationGroup(Create(w[0]), Create(w[1]), FadeIn(w[2])) for w in waves],
                                  lag_ratio=0.18), FadeIn(fast), FadeIn(slow), FadeIn(xlab),
                      run_time=max(2.4, b.duration * 0.55))
            pos = ValueTracker(6)
            vline = always_redraw(lambda: DashedLine(
                waves[0][0].c2p(pos.get_value(), 1.3), waves[-1][0].c2p(pos.get_value(), -1.3),
                color=theme.INK, stroke_width=2, dash_length=0.08))
            self.play(Create(vline), run_time=0.6)

        # 5. Read across: a unique fingerprint per position.
        with self.beat() as b:
            dots = always_redraw(lambda: VGroup(*[
                Dot(w[0].c2p(pos.get_value(), pe(pos.get_value(), i)), radius=0.06, color=theme.INK)
                for w, i in zip(waves, DIMS)]))

            def barcode():
                cells = VGroup()
                for k, i in enumerate(DIMS):
                    v = pe(pos.get_value(), i)
                    sq = Square(0.55, stroke_color=POS, stroke_width=1.5)
                    sq.set_fill(interpolate_color(theme.BG, POS, (v + 1) / 2), opacity=1)
                    sq.move_to(np.array([5.6, ys[k], 0]))
                    cells.add(sq)
                return cells

            code = always_redraw(barcode)
            # Integer/DecimalNumber need LaTeX; use Text for live numbers.
            readout = always_redraw(lambda: label(f"pos = {int(round(pos.get_value()))}", size=theme.CAPTION,
                                                  color=theme.INK, font=theme.MONO)
                                    .move_to(np.array([5.6, ys[0] + 0.75, 0])))
            fp = label("fingerprint", size=theme.SMALL, color=POS).move_to(np.array([5.6, ys[-1] - 0.6, 0]))
            self.play(FadeIn(dots), FadeIn(code), FadeIn(readout), FadeIn(fp), run_time=0.8)
            self.play(pos.animate.set_value(19), run_time=b.duration * 0.3, rate_func=smooth)
            self.wait(0.4)
            self.play(pos.animate.set_value(41), run_time=b.duration * 0.35, rate_func=smooth)

        # 6. Learned positions work about as well.
        with self.beat() as b:
            for m in (vline, dots, code, readout):
                m.clear_updaters()
            self.play(FadeOut(VGroup(waves, formula, fast, slow, xlab, vline, dots, code, readout, fp)),
                      run_time=0.6)
            head = VGroup(label("position signal", size=theme.CAPTION, color=theme.MUTED),
                          label("BLEU (EN→DE dev)", size=theme.CAPTION, color=theme.MUTED))
            r1 = VGroup(label("sinusoidal waves", size=theme.BODY, color=POS),
                        label("25.8", size=theme.BODY, color=theme.INK))
            r2 = VGroup(label("learned vectors", size=theme.BODY, color=theme.INK),
                        label("25.7", size=theme.BODY, color=theme.INK))
            table = VGroup(head, r1, r2)
            for row in table:
                row[1].move_to(RIGHT * 2.8, coor_mask=[1, 0, 0])
                row[0].move_to(LEFT * 1.6, coor_mask=[1, 0, 0])
            table.arrange(DOWN, buff=0.45)
            for row in table:
                row[0].align_to(LEFT * 4.3, LEFT)
                row[1].align_to(RIGHT * 3.6, RIGHT)
            rule = Line(LEFT * 4.4, RIGHT * 3.7, stroke_color=theme.FAINT, stroke_width=1.5)
            rule.next_to(head, DOWN, buff=0.22)
            verdict = label("nearly identical", size=theme.HEADING, color=theme.INK, weight="BOLD")
            src = label("Table 3, row (E)", size=theme.SMALL, color=theme.MUTED)
            VGroup(table, rule).move_to(UP * 0.4)
            rule.next_to(head, DOWN, buff=0.22)
            verdict.next_to(table, DOWN, buff=0.7)
            src.next_to(verdict, DOWN, buff=0.2)
            self.play(FadeIn(head), Create(rule), run_time=0.6)
            self.play(LaggedStart(FadeIn(r1, shift=UP * 0.1), FadeIn(r2, shift=UP * 0.1), lag_ratio=0.5),
                      run_time=1.2)
            self.play(FadeIn(verdict, scale=0.9), FadeIn(src), run_time=0.8)
        self.play(FadeOut(Group(*self.mobjects)), run_time=0.6)
