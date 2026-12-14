import math

from manim import *
from explainer_kit import *

# All numbers: Table 2, p.8 of arXiv 1706.03762 (newstest2014).
EN_DE = [  # (model, BLEU, ensemble?)
    ("ByteNet", 23.75, False),
    ("GNMT + RL", 24.6, False),
    ("ConvS2S", 25.16, False),
    ("MoE", 26.03, False),
    ("GNMT + RL ensemble", 26.30, True),
    ("ConvS2S ensemble", 26.36, True),
    ("Transformer (base)", 27.3, False),
    ("Transformer (big)", 28.4, False),
]
EN_FR = [
    ("Transformer (base)", 38.1, False),
    ("Deep-Att + PosUnk", 39.2, False),
    ("GNMT + RL", 39.92, False),
    ("Deep-Att + PosUnk ens.", 40.4, True),
    ("ConvS2S", 40.46, False),
    ("MoE", 40.56, False),
    ("GNMT + RL ensemble", 41.16, True),
    ("ConvS2S ensemble", 41.29, True),
    ("Transformer (big)", 41.8, False),
]
COST_DE = [  # training FLOPs, EN-DE column, most expensive first
    ("GNMT + RL ensemble", 1.8e20),
    ("ConvS2S ensemble", 7.7e19),
    ("GNMT + RL", 2.3e19),
    ("MoE", 2.0e19),
    ("ConvS2S", 9.6e18),
    ("Transformer (big)", 2.3e19),
    ("Transformer (base)", 3.3e18),
]


def hbars(rows, value_of, length=6.0, x0=-2.4, row_h=0.46, vmax=None, vmin=0.0, fmt=str, colors=None,
          size=20, ticks=None):
    """Horizontal bar chart: names right-aligned at x0, bars to the right.

    vmin > 0 truncates the axis; pass `ticks` so the axis is labelled honestly.
    """
    vmax = vmax or max(value_of(r) for r in rows)
    g = VGroup()
    for i, r in enumerate(rows):
        name, v = r[0], value_of(r)
        col = colors(r) if colors else theme.MUTED
        y = (len(rows) - 1) / 2 * row_h - i * row_h
        t = label(name, size=size, color=theme.INK if col != theme.MUTED else theme.MUTED)
        t.move_to([x0 - 0.2, y, 0], aligned_edge=RIGHT)
        bar = Rectangle(width=max(0.02, length * (v - vmin) / (vmax - vmin)), height=row_h * 0.62, stroke_width=0,
                        fill_color=col, fill_opacity=0.9).move_to([x0, y, 0], aligned_edge=LEFT)
        val = label(fmt(v) if callable(fmt) else fmt.format(v), size=size - 2, color=theme.INK)
        val.next_to(bar, RIGHT, buff=0.12)
        g.add(VGroup(t, bar, val))
    if ticks:
        y = (len(rows) - 1) / 2 * row_h - (len(rows) - 1) * row_h - row_h * 0.75
        axis = Line([x0, y, 0], [x0 + length, y, 0], stroke_color=theme.MUTED, stroke_width=1.5)
        tk = VGroup()
        for tv in ticks:
            x = x0 + length * (tv - vmin) / (vmax - vmin)
            tk.add(Line([x, y, 0], [x, y - 0.08, 0], stroke_color=theme.MUTED, stroke_width=1.5))
            tk.add(label(str(tv), size=18, color=theme.MUTED).next_to([x, y - 0.08, 0], DOWN, buff=0.06))
        if vmin > 0:  # axis doesn't start at zero: draw a break mark and say so
            brk = VGroup(*[Line([x0 + 0.12 + dx - 0.06, y - 0.12, 0], [x0 + 0.12 + dx + 0.06, y + 0.12, 0],
                                stroke_color=theme.INK, stroke_width=2) for dx in (0, 0.1)])
            note = label(f"axis starts at {vmin}", size=18, color=theme.MUTED)
            note.next_to([x0 + length, y, 0], DOWN, buff=0.45).align_to([x0 + length, 0, 0], RIGHT)
            tk.add(brk, note)
        g.axis = VGroup(axis, tk)
    return g


SYSTEM = theme.INK  # storyboard colors: system = the Transformer, baseline = prior work (MUTED)
SYSTEM_DIM = interpolate_color(theme.INK, theme.BG, 0.35)


def bleu_color(r):
    if r[0].startswith("Transformer (big)"):
        return SYSTEM
    if r[0].startswith("Transformer"):
        return SYSTEM_DIM
    return theme.MUTED


def cost_color(r):
    # The cost beat is about the base model: it gets the full system color.
    if r[0].startswith("Transformer (base)"):
        return SYSTEM
    if r[0].startswith("Transformer"):
        return SYSTEM_DIM
    return theme.MUTED


def grow(rows):
    return [GrowFromEdge(r[1], LEFT) for r in rows]


class Results(NarratedScene):
    def construct(self):
        # 1. Did it work?
        with self.beat() as b:
            q = label("Did it work?", size=theme.TITLE, weight="BOLD")
            sub = label("WMT 2014 translation benchmarks", size=theme.BODY, color=theme.MUTED)
            card = VGroup(q, sub).arrange(DOWN, buff=0.35)
            self.play(Write(q), run_time=1.0)
            self.play(FadeIn(sub, shift=UP * 0.1), run_time=0.6)

        # 2. EN→DE.
        with self.beat() as b:
            head = label("English → German", size=theme.HEADING).to_edge(UP, buff=0.45)
            src = caption("BLEU, newstest2014 · Table 2 of the paper", size=theme.SMALL)
            chart = hbars(EN_DE, lambda r: r[1], vmin=20, vmax=30, ticks=[20, 25, 30], colors=bleu_color, length=5.6)
            self.play(FadeOut(card, shift=UP * 0.3), FadeIn(head), FadeIn(src), run_time=0.7)
            self.play(LaggedStart(*[FadeIn(r[0]) for r in chart], lag_ratio=0.05), FadeIn(chart.axis), run_time=0.6)
            self.play(LaggedStart(*grow(chart), lag_ratio=0.12), run_time=2.2)
            self.play(LaggedStart(*[FadeIn(r[2]) for r in chart], lag_ratio=0.05), run_time=0.6)
            best_prev, big = chart[5][1], chart[7][1]
            ens = VGroup(*[label("ensemble", size=18, color=theme.MUTED)
                           .next_to(chart[i][2], RIGHT, buff=0.15) for i in (4, 5)])
            delta = label("+2.0 over best ensemble", size=theme.CAPTION, color=SYSTEM)
            delta.next_to(chart[7][2], RIGHT, buff=0.3)
            self.play(FadeIn(ens), run_time=0.5)
            self.play(Indicate(chart[7], color=SYSTEM, scale_factor=1.04), FadeIn(delta, shift=LEFT * 0.2),
                      run_time=1.0)

        # 3. EN→FR.
        with self.beat() as b:
            head2 = label("English → French", size=theme.HEADING).to_edge(UP, buff=0.45)
            chart2 = hbars(EN_FR, lambda r: r[1], vmin=36, vmax=42, ticks=[36, 38, 40, 42], colors=bleu_color, row_h=0.43, length=5.6)
            ens2 = VGroup(*[label("ensemble", size=18, color=theme.MUTED).next_to(chart2[i][2], RIGHT, buff=0.15)
                            for i, r in enumerate(EN_FR) if r[2]])
            rec = label("best single model", size=theme.CAPTION, color=SYSTEM)
            rec.next_to(chart2[-1][2], RIGHT, buff=0.3)
            self.play(FadeOut(VGroup(chart, chart.axis, ens, delta)), ReplacementTransform(head, head2), run_time=0.6)
            self.play(LaggedStart(*[FadeIn(r[0]) for r in chart2], lag_ratio=0.05), FadeIn(chart2.axis), run_time=0.5)
            self.play(LaggedStart(*grow(chart2), lag_ratio=0.1), run_time=1.8)
            self.play(FadeIn(VGroup(*[r[2] for r in chart2])), FadeIn(ens2), run_time=0.5)
            self.play(Indicate(chart2[-1], color=SYSTEM, scale_factor=1.04), FadeIn(rec, shift=LEFT * 0.2),
                      run_time=1.0)

        # 4. Training cost (log scale).
        with self.beat() as b:
            head3 = label("Training cost (English → German)", size=theme.HEADING).to_edge(UP, buff=0.45)
            src3 = caption("FLOPs, log scale · Table 2 of the paper", size=theme.SMALL)
            lo = 17.5  # log10 baseline for bar length

            def sci(v):
                e = int(math.floor(math.log10(v)))
                return f"{v / 10 ** e:.1f}×10^{e}".replace("^18", "¹⁸").replace("^19", "¹⁹").replace("^20", "²⁰")

            chart3 = hbars(COST_DE, lambda r: math.log10(r[1]) - lo, vmax=21 - lo, length=5.6, x0=-1.8,
                           row_h=0.52, colors=cost_color, fmt=lambda v: "")
            for row, r in zip(chart3, COST_DE):
                row[2].become(label(sci(r[1]), size=18, color=theme.INK).next_to(row[1], RIGHT, buff=0.12))
            chart3.shift(DOWN * 0.25)
            gpu = label("big model: 3.5 days on 8 P100 GPUs", size=theme.CAPTION, color=theme.MUTED)
            gpu.next_to(head3, DOWN, buff=0.3)
            self.play(FadeOut(VGroup(chart2, chart2.axis, ens2, rec)), ReplacementTransform(head2, head3),
                      Transform(src, src3), run_time=0.6)
            self.play(FadeIn(gpu, shift=DOWN * 0.1), run_time=0.6)
            self.play(LaggedStart(*[FadeIn(r[0]) for r in chart3], lag_ratio=0.05), run_time=0.5)
            self.play(LaggedStart(*grow(chart3), lag_ratio=0.12), run_time=2.0)
            self.play(FadeIn(VGroup(*[r[2] for r in chart3])), run_time=0.5)
            # Base model: 27.3 BLEU (> every ensemble, best 26.36) at 3.3e18 FLOPs,
            # about 1/23 of ConvS2S ensemble (7.7e19) and 1/55 of GNMT+RL ensemble (1.8e20).
            note = label("base model: 27.3 BLEU, above every ensemble,\nfor about 1/23 to 1/55 of their compute",
                         size=theme.CAPTION, color=SYSTEM)
            note.next_to(chart3[-1][2], RIGHT, buff=0.35)
            if note.get_right()[0] > 6.7:
                note.next_to(chart3, DOWN, buff=0.3)
            for i in (0, 1):  # the two ensembles it is compared with
                chart3[i][0].set_color(theme.INK)
            self.play(Indicate(chart3[-1], color=SYSTEM, scale_factor=1.05), FadeIn(note),
                      Circumscribe(VGroup(chart3[0], chart3[1]), color=theme.MUTED, buff=0.06), run_time=1.4)

        # 5. Legacy timeline (context, not from the paper).
        with self.beat() as b:
            self.play(FadeOut(VGroup(chart3, gpu, note, src, head3)), run_time=0.6)
            line = Line(LEFT * 5.5, RIGHT * 5.5, stroke_color=theme.MUTED, stroke_width=2)
            pts = [(-4.5, "2017", "Transformer", SYSTEM),
                   (-0.5, "2018", "BERT · GPT", SYSTEM),
                   (4.0, "today", "most large language models", SYSTEM)]
            dots, tops, bots = VGroup(), VGroup(), VGroup()
            for x, yr, what, col in pts:
                d = Dot([x, 0, 0], radius=0.11, color=col)
                dots.add(d)
                tops.add(label(yr, size=theme.CAPTION, color=theme.MUTED).next_to(d, UP, buff=0.3))
                bots.add(label(what, size=theme.BODY, color=col).next_to(d, DOWN, buff=0.3))
            self.play(Create(line), run_time=0.6)
            for i in range(3):
                self.play(FadeIn(dots[i], scale=0.5), FadeIn(tops[i]), FadeIn(bots[i], shift=UP * 0.1),
                          run_time=0.7)
                if i < 2:
                    self.wait(0.6)
            ctx = caption("context, not from the paper", size=theme.SMALL)
            self.play(FadeIn(ctx), run_time=0.4)

        # 6. The cost: n² comparisons.
        with self.beat() as b:
            self.play(FadeOut(VGroup(line, dots, tops, bots, ctx)), run_time=0.5)
            title = label("The price: every word × every word", size=theme.HEADING).to_edge(UP, buff=0.5)
            self.play(FadeIn(title), run_time=0.5)
            cell = 0.17
            grids, labels_ = [], []
            xs = [-5.0, -2.2, 1.9]
            for n, x in zip([4, 8, 16], xs):
                g = VGroup(*[Square(cell, stroke_width=0.8, stroke_color=theme.BG, fill_color=theme.INK,
                                    fill_opacity=0.55) for _ in range(n * n)])
                g.arrange_in_grid(n, n, buff=0).move_to([x, -0.2, 0])
                g.align_to(DOWN * 1.6, DOWN)
                t = VGroup(label(f"{n} words", size=theme.CAPTION, color=theme.INK),
                           label(f"{n * n} scores", size=theme.CAPTION, color=theme.MUTED)).arrange(DOWN, buff=0.1)
                t.next_to(g, DOWN, buff=0.25)
                grids.append(g)
                labels_.append(t)
            for g, t in zip(grids, labels_):
                self.play(FadeIn(g, lag_ratio=0.02), FadeIn(t), run_time=0.9)
            cx = eq(r"O(n^2 \cdot d)", color=theme.INK, cap=0.42).move_to([5.0, 1.2, 0])
            cite = label("per layer · Table 1", size=theme.SMALL, color=theme.MUTED).next_to(cx, DOWN, buff=0.2)
            self.play(Write(cx), FadeIn(cite), run_time=1.0)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.6)
