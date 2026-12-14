from pathlib import Path

from manim import *
from explainer_kit import *

# Paper Figure 1, brightness-reduced copy of paper/figures/p03_0.png so it doesn't glare on the dark frame.
FIG1 = Path(__file__).resolve().parent / "assets" / "fig1_soft.png"

# Architecture parts are "system" (neutral); concept colors stay reserved for concepts.
ATTN = theme.INK
FFN = theme.INK
NORM = theme.MUTED


def norm_bar(y, width=3.6):
    bar = RoundedRectangle(corner_radius=0.08, width=width, height=0.34, stroke_color=NORM,
                           stroke_width=1.5, fill_color=NORM, fill_opacity=0.25).move_to(UP * y)
    t = label("Add & Norm", size=theme.SMALL, color=theme.INK).move_to(bar)
    return VGroup(bar, t)


def slab(text, color, width=2.6, height=0.48):
    box = RoundedRectangle(corner_radius=0.08, width=width, height=height, stroke_color=color,
                           stroke_width=2, fill_color=color, fill_opacity=0.18)
    return VGroup(box, label(text, size=theme.SMALL, color=theme.INK).move_to(box))


class Assembly(NarratedScene):
    def construct(self):
        # 1. Empty layer outline.
        with self.beat() as b:
            title = label("One Transformer layer", size=theme.HEADING).to_corner(UL, buff=0.5)
            outline = DashedVMobject(RoundedRectangle(corner_radius=0.25, width=5.0, height=4.4,
                                                      stroke_color=theme.MUTED, stroke_width=2),
                                     num_dashes=60).move_to(DOWN * 0.25)
            # Same words and tints as earlier scenes; equal gaps between boxes.
            toks = VGroup(*[Token(w, size=24) for w in ["animal", "street", "it"]]).arrange(RIGHT, buff=0.55)
            toks.move_to([0, -3.2, 0])
            for t, c in zip(toks, ["animal", "street", "it"]):
                t.tint(self.color(c))
            COLS = [t.get_x() for t in toks]
            self.play(Write(title), run_time=1.0)
            self.play(Create(outline), FadeIn(toks, shift=UP * 0.2), run_time=1.4)

        # 2. Multi-head attention: words gather from each other (lines cross).
        with self.beat() as b:
            attn = Block("Multi-Head Attention", color=ATTN, width=3.6, height=0.75).move_to(DOWN * 1.55)
            self.play(FadeIn(attn, shift=UP * 0.4), run_time=0.8)
            mix = VGroup(*[Line(t.get_top() + UP * 0.05, [x, attn.get_bottom()[1] - 0.02, 0],
                                stroke_color=ATTN, stroke_width=2, stroke_opacity=0.7)
                           for t in toks for x in COLS])
            self.play(LaggedStart(*[Create(l) for l in mix], lag_ratio=0.08), run_time=1.6)
            tag = label("words mix", size=theme.CAPTION, color=ATTN).next_to(attn, RIGHT, buff=0.45)
            self.play(FadeIn(tag), run_time=0.4)

        # 3. Feed-forward: each word on its own (parallel, no crossing).
        with self.beat() as b:
            ffn = Block("Feed-Forward", color=FFN, width=3.6, height=0.75).move_to(UP * 0.35)
            self.play(FadeIn(ffn, shift=UP * 0.4), run_time=0.8)
            straight = VGroup(*[Arrow([x, attn.get_top()[1], 0], [x, ffn.get_bottom()[1], 0], buff=0.04,
                                      stroke_width=3, color=FFN, tip_length=0.14) for x in COLS])
            self.play(LaggedStart(*[GrowArrow(a) for a in straight], lag_ratio=0.2), run_time=1.0)
            tag2 = label("each word alone", size=theme.CAPTION, color=FFN).next_to(ffn, RIGHT, buff=0.45)
            self.play(FadeIn(tag2), run_time=0.4)

        # 4. Residual shortcuts + Add & Norm.
        with self.beat() as b:
            n1, n2 = norm_bar(-0.75), norm_bar(1.2)
            self.play(VGroup(straight).animate.stretch_to_fit_height(0.01).set_opacity(0),
                      run_time=0.4)
            self.remove(straight)
            straight = VGroup(*[Arrow([x, n1.get_top()[1], 0], [x, ffn.get_bottom()[1], 0], buff=0.03,
                                      stroke_width=3, color=FFN, tip_length=0.12) for x in COLS])
            self.play(FadeIn(n1, scale=0.9), FadeIn(n2, scale=0.9), FadeIn(straight), run_time=0.8)
            r1 = elbow_arrow([[-1.9, -2.15, 0], [-2.25, -2.15, 0], [-2.25, -0.75, 0], [-1.82, -0.75, 0]])
            r2 = elbow_arrow([[-1.9, -0.45, 0], [-2.25, -0.45, 0], [-2.25, 1.2, 0], [-1.82, 1.2, 0]])
            self.play(Create(r1), run_time=1.0)
            self.play(Create(r2), run_time=1.0)
            short = label("shortcut:\ninput + output", size=theme.SMALL, color=theme.INK)
            short.next_to(outline, LEFT, buff=0.25).shift(DOWN * 0.3)
            self.play(FadeIn(short), run_time=0.5)
            out = VGroup(*[Arrow([x, n2.get_top()[1], 0], [x, 2.35, 0], buff=0.03, stroke_width=3,
                                 color=theme.INK, tip_length=0.12) for x in COLS])
            self.play(LaggedStart(*[GrowArrow(a) for a in out], lag_ratio=0.15), run_time=0.8)

        layer = VGroup(outline, attn, mix, tag, ffn, straight, tag2, n1, n2, r1, r2, short, out)

        # 5. Stack six → encoder.
        with self.beat() as b:
            enc_x = -4.2
            enc = VGroup(*[slab(f"layer {i + 1}", self.color("system")) for i in range(6)]).arrange(UP, buff=0.12)
            enc.move_to([enc_x, -0.55, 0])
            self.play(FadeOut(title), FadeOut(toks),
                      ReplacementTransform(layer, enc[0]), run_time=1.4)
            self.play(LaggedStart(*[FadeIn(s, shift=UP * 0.25) for s in enc[1:]], lag_ratio=0.25), run_time=1.8)
            enc_brace = Brace(enc, LEFT, color=theme.MUTED)
            enc_lbl = label("Encoder  ×6", size=theme.CAPTION, color=theme.INK).next_to(enc, UP, buff=0.3)
            enc_in = label("English sentence in", size=theme.CAPTION, color=theme.MUTED).next_to(enc, DOWN, buff=0.3)
            self.play(GrowFromCenter(enc_brace), FadeIn(enc_lbl), FadeIn(enc_in), run_time=0.8)

        # 6. Decoder, masked attention.
        with self.beat() as b:
            dec = VGroup(*[slab(f"layer {i + 1}", self.color("system")) for i in range(6)]).arrange(UP, buff=0.12)
            dec.move_to([0.6, -0.55, 0])
            dec_lbl = label("Decoder  ×6", size=theme.CAPTION, color=theme.INK).next_to(dec, UP, buff=0.3)
            dec_in = label("German, one word at a time", size=theme.CAPTION, color=theme.MUTED).next_to(dec, DOWN, buff=0.3)
            self.play(LaggedStart(*[FadeIn(s, shift=UP * 0.25) for s in dec], lag_ratio=0.15),
                      FadeIn(dec_lbl), FadeIn(dec_in), run_time=1.6)

            words = ["Das", "Tier", "überquerte", "die", "Straße"]
            n = len(words)
            vals = [[(0.3 + 0.7 * ((r * 7 + c * 3) % 5) / 4) if c <= r else 0 for c in range(n)] for r in range(n)]
            grid = Heatmap(vals, color=theme.INK, cell=0.42).move_to([5.2, -0.2, 0])
            rows = VGroup(*[label(w, size=theme.SMALL, color=theme.INK).next_to(grid.cells[i], LEFT, buff=0.12)
                            for i, w in enumerate(words)])
            colsl = VGroup(label("sees earlier words only", size=theme.SMALL, color=theme.INK)
                           .next_to(grid, UP, buff=0.2).align_to(rows, LEFT))
            tl, tr = grid.get_corner(UL), grid.get_corner(UR)
            # Staircase polygon over the cells strictly above the diagonal (future words).
            c = 0.4
            mask = Polygon(*[tl + RIGHT * c] + [tr, tr + DOWN * (n - 1) * c] +
                           sum([[tl + RIGHT * (k + 1) * c + DOWN * k * c, tl + RIGHT * k * c + DOWN * k * c]
                                for k in range(n - 1, 0, -1)], []) + [tl + RIGHT * c],
                           stroke_color=theme.MUTED, stroke_width=2, fill_color=theme.FAINT, fill_opacity=1)
            mask_lbl = label("masked: no peeking ahead", size=theme.SMALL, color=theme.INK).next_to(grid, DOWN, buff=0.3)
            mask_lbl.align_to(rows, LEFT)
            self.play(FadeIn(grid), FadeIn(rows), FadeIn(colsl), run_time=0.8)
            self.play(DrawBorderThenFill(mask), FadeIn(mask_lbl), run_time=1.2)

        # 7. Cross-attention: encoder output feeds every decoder layer.
        with self.beat() as b:
            bus_x = -1.45
            # Encoder's final layer output → vertical bus → every decoder layer.
            route = VGroup(
                Line(enc[-1].get_right(), [bus_x, enc[-1].get_y(), 0], stroke_color=theme.MUTED, stroke_width=3),
                Line([bus_x, enc[-1].get_y(), 0], [bus_x, dec[0].get_y(), 0], stroke_color=theme.MUTED, stroke_width=3),
            )
            taps = VGroup(*[Arrow([bus_x, s.get_y(), 0], s.get_left(), buff=0.02, stroke_width=3, color=theme.MUTED,
                                  tip_length=0.13) for s in dec])
            self.play(Create(route), run_time=1.0)
            self.play(LaggedStart(*[GrowArrow(a) for a in taps], lag_ratio=0.15), run_time=1.2)
            xl = label("cross-attention", size=theme.CAPTION, color=theme.INK)
            xl.next_to(dec, UP, buff=0.75).align_to(route[1], LEFT).shift(LEFT * 0.3)
            xl_ln = Line(xl.get_bottom() + DOWN * 0.05, [bus_x, dec[-1].get_top()[1] - 0.1, 0],
                         stroke_color=theme.MUTED, stroke_width=1.5)
            xl = VGroup(xl, xl_ln)
            self.play(FadeIn(xl), Indicate(enc_in, color=theme.INK), Indicate(dec_in, color=theme.INK), run_time=1.0)

        # 8. The paper's Figure 1: outlines + neutral labels (the figure keeps its own hues).
        with self.beat() as b:
            self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.7)
            img = ImageMobject(str(FIG1)).set_height(7.5).move_to(ORIGIN)
            P = figure_point(img)
            W, H = img.width, img.height

            OUTLINE = theme.BG  # dark outlines read on the light figure; labels stay neutral INK

            def box(x0, y0, x1, y1, color=OUTLINE):
                return Rectangle(width=(x1 - x0) * W + 0.1, height=(y1 - y0) * H + 0.1, stroke_color=color,
                                 stroke_width=5, fill_opacity=0).move_to(P((x0 + x1) / 2, (y0 + y1) / 2))

            src = label("Figure 1, Vaswani et al. 2017", size=theme.SMALL, color=theme.MUTED).to_corner(DR, buff=0.3)
            self.play(FadeIn(img), FadeIn(src), run_time=1.0)

            POS = self.color("position")
            left = [
                ([(0.203, 0.596, 0.44, 0.66), (0.558, 0.406, 0.795, 0.471), (0.558, 0.569, 0.795, 0.66)],
                 "multi-head attention", theme.INK, 0.0),
                ([(0.203, 0.431, 0.44, 0.496), (0.558, 0.267, 0.795, 0.332)], "feed-forward", theme.INK, 0.0),
                ([(0.203, 0.392, 0.44, 0.422), (0.203, 0.556, 0.44, 0.586), (0.558, 0.227, 0.795, 0.257),
                  (0.558, 0.366, 0.795, 0.397), (0.558, 0.529, 0.795, 0.559)], "add & norm\n(shortcuts)", theme.INK, 0.55),
                ([(0.19, 0.744, 0.27, 0.797), (0.73, 0.747, 0.81, 0.80)], "position waves", POS, 0.0),
            ]
            anims = []
            label_x = img.get_left()[0] - 0.35
            for bxs, text, col, dy in left:
                rs = VGroup(*[box(*bb, OUTLINE if col == theme.INK else col) for bb in bxs])
                t = label(text, size=theme.CAPTION, color=col)
                t.move_to([label_x - t.width / 2, rs[0].get_y() + dy, 0])
                ln = Line(t.get_right() + RIGHT * 0.08, rs[0].get_left(), stroke_color=col, stroke_width=2)
                anims.append(AnimationGroup(Create(rs), FadeIn(VGroup(t, ln))))
            right_x = img.get_right()[0] + 0.35
            for bb, text in [((0.558, 0.569, 0.795, 0.66), "masked: no peeking"),
                             ((0.558, 0.406, 0.795, 0.471), "cross-attention")]:
                r = box(*bb)
                t = label(text, size=theme.CAPTION, color=theme.INK)
                t.move_to([right_x + t.width / 2, r.get_y(), 0])
                ln = Line(t.get_left() + LEFT * 0.08, r.get_right(), stroke_color=theme.INK, stroke_width=2)
                anims.append(AnimationGroup(Create(r), FadeIn(VGroup(t, ln))))
            nx_t = label("×6 layers", size=theme.CAPTION, color=theme.INK)
            nx_t.move_to([right_x + nx_t.width / 2, P(0.9, 0.53)[1], 0])
            anims.append(FadeIn(VGroup(nx_t, Line(nx_t.get_left() + LEFT * 0.08, P(0.975, 0.49),
                                                  stroke_color=theme.INK, stroke_width=2))))
            self.play(LaggedStart(*anims, lag_ratio=0.45), run_time=max(3.0, b.duration - 2.0))
        self.wait(1.0)
