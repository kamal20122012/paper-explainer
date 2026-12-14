from manim import *
from explainer_kit import *

ICON_X = -4.7
TEXT_X = -2.6
ROWS_Y = [1.3, -0.5, -2.3]


def chain_icon(color):
    boxes = VGroup(*[RoundedRectangle(corner_radius=0.05, width=0.32, height=0.26, stroke_color=color,
                                      stroke_width=2.5, fill_color=color, fill_opacity=0.2) for _ in range(5)])
    boxes.arrange(RIGHT, buff=0.2)
    arrows = VGroup(*[Arrow(boxes[k].get_right(), boxes[k + 1].get_left(), buff=0.01, stroke_width=2, color=color,
                            tip_length=0.08, max_tip_length_to_length_ratio=0.5) for k in range(4)])
    return VGroup(boxes, arrows)


def all_to_all_icon(color):
    dots = VGroup(*[Dot(radius=0.07, color=theme.INK) for _ in range(5)]).arrange(RIGHT, buff=0.42)
    arcs = VGroup()
    for i in range(5):
        for j in range(i + 1, 5):
            a = ArcBetweenPoints(dots[i].get_top(), dots[j].get_top(), angle=-1.6,
                                 stroke_color=color, stroke_width=1.8).set_stroke(opacity=0.8)
            arcs.add(a)
    return VGroup(arcs, dots)


def heads_icon(pronoun, structure):
    # Neutral greys, except the two heads the video named: pronoun (it-arcs) and structure.
    greys = [ManimColor(c) for c in ("#B9BDC4", "#9EA3AB", "#83888F", "#6E737B", "#B9BDC4", "#9EA3AB")]
    colors = [pronoun, structure] + greys
    arcs = VGroup(*[ArcBetweenPoints(LEFT * 0.16, RIGHT * 0.16, angle=-1.6 - 0.4 * (k % 3),
                                     stroke_color=c, stroke_width=3.5) for k, c in enumerate(colors)])
    arcs.arrange_in_grid(2, 4, buff=(0.08, 0.12))
    return arcs


def waves_icon(color):
    return VGroup(*[FunctionGraph(lambda x, f=f: 0.08 * np.sin(f * x), x_range=[-0.45, 0.45],
                                  stroke_color=color, stroke_width=2).shift(DOWN * 0.15 * k + UP * 0.15)
                    for k, f in enumerate([22, 11, 5])])


def stack_icon(color):
    return VGroup(*[RoundedRectangle(corner_radius=0.03, width=0.7, height=0.08, stroke_color=color, stroke_width=1.5,
                                     fill_color=color, fill_opacity=0.35) for _ in range(6)]).arrange(UP, buff=0.04)


class Recap(NarratedScene):
    def construct(self):
        RNN, IT = self.color("rnn"), self.color("it")
        Q, K, V, POS = self.color("query"), self.color("key"), self.color("value"), self.color("position")
        SYS, ANIMAL, STRUCT = self.color("system"), self.color("animal"), self.color("structure")

        def row_text(text, y, t2c=None):
            t = Text(text, font_size=theme.BODY, color=theme.INK, font=theme.FONT, t2c=t2c or {})
            if t.width > 6.8 - TEXT_X - 0.3:
                t.scale_to_fit_width(6.8 - TEXT_X - 0.3)
            return t.move_to([TEXT_X, y, 0], aligned_edge=LEFT)

        # 1. Let's recap.
        with self.beat() as b:
            title = label("Recap", size=theme.TITLE, weight="BOLD").to_corner(UL, buff=0.6)
            rule = Line(LEFT, RIGHT, stroke_color=theme.FAINT, stroke_width=2).set_width(12.4)
            rule.next_to(title, DOWN, buff=0.25).align_to(title, LEFT)
            self.play(Write(title), Create(rule), run_time=min(1.2, b.duration))

        # 2. Old models: a chain, slow and forgetful.
        with self.beat() as b:
            icon = chain_icon(RNN).scale_to_fit_width(2.9).next_to([TEXT_X, ROWS_Y[0], 0], LEFT, buff=0.45)
            txt = row_text("Old models: a chain, slow and forgetful", ROWS_Y[0], {"slow and forgetful": RNN})
            self.play(FadeIn(icon[0], lag_ratio=0.2), Create(icon[1]), run_time=1.0)
            self.play(Write(txt), run_time=min(2.0, b.duration - 1.0))

        # 3. The Transformer: everyone looks at everyone, via queries, keys, values.
        with self.beat() as b:
            icon2 = all_to_all_icon(IT).scale_to_fit_width(2.9).next_to([TEXT_X, ROWS_Y[1] + 0.2, 0], LEFT, buff=0.45)
            qkv = VGroup(*[label(t, size=theme.CAPTION, color=c, weight="BOLD") for t, c in
                           (("q", Q), ("k", K), ("v", V))]).arrange(RIGHT, buff=0.35).next_to(icon2, DOWN, buff=0.15)
            txt2 = row_text("Every word sees every word: queries, keys, values", ROWS_Y[1],
                            {"queries": Q, "keys": K, "values": V})
            self.play(FadeIn(icon2[1]), Create(icon2[0], lag_ratio=0.1), run_time=1.0)
            self.play(FadeIn(qkv, lag_ratio=0.3), Write(txt2), run_time=min(2.2, b.duration - 1.0))

        # 4. Heads, waves, stacks.
        with self.beat() as b:
            heads = heads_icon(IT, STRUCT).scale_to_fit_height(0.62)
            waves = waves_icon(POS).scale_to_fit_height(0.62)
            stack = stack_icon(SYS).scale_to_fit_height(0.75)
            minis = VGroup(heads, waves, stack).arrange(RIGHT, buff=0.3)
            if minis.width > 3.2:
                minis.scale_to_fit_width(3.2)
            minis.next_to([TEXT_X, ROWS_Y[2], 0], LEFT, buff=0.45)
            parts = ["Many heads", "position waves", "stacked layers"]
            txt3 = row_text(" · ".join(parts), ROWS_Y[2], {"position waves": POS})
            per = max(0.6, (b.duration - 0.5) / 3)
            for k in range(3):
                self.play(FadeIn(minis[k], scale=0.7), run_time=per * 0.4)
                self.wait(per * 0.6)
            self.play(Write(txt3), run_time=0.5)

        # 5. End card.
        with self.beat() as b:
            everything = VGroup(title, rule, icon, txt, icon2, qkv, txt2, minis, txt3)
            self.play(FadeOut(everything, shift=UP * 0.3), run_time=0.8)
            card = title_card("Attention Is All You Need", "Vaswani et al.  ·  NeurIPS 2017",
                              "arXiv 1706.03762")
            line = label("…almost.", size=theme.HEADING, color=IT).next_to(card[0], DOWN, buff=0.15).align_to(card[0], RIGHT)
            card[1:].next_to(line, DOWN, buff=0.4).set_x(card[0].get_x())
            VGroup(card, line).shift(UP * 1.0)
            s = Sentence("The animal didn't cross the street because it was too tired.", size=26)
            s.move_to(DOWN * 1.7)
            it_t, animal_t = s.find("it"), s.find("animal")
            self.play(Write(card[0]), FadeIn(s, lag_ratio=0.05), run_time=1.2)
            snap = attention_arc(it_t, animal_t, color=IT, weight=1.0, max_stroke=5, above=False)
            self.play(it_t.animate.tint(IT), Create(snap), run_time=0.7)
            self.play(animal_t.animate.tint(ANIMAL), FadeIn(line, shift=LEFT * 0.2), run_time=0.6)
            self.play(FadeIn(card[1:], shift=UP * 0.1), run_time=0.6)
        self.wait(1.5)
