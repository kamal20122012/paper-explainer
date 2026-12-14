from manim import *
from explainer_kit import *

SENTENCE = "The animal didn't cross the street because it was too tired."


class Hook(NarratedScene):
    def construct(self):
        IT, ANIMAL, STREET = self.color("it"), self.color("animal"), self.color("street")

        s = Sentence(SENTENCE, size=34).move_to(DOWN * 0.3)
        it, animal, street, last = s.find("it"), s.find("animal"), s.find("street"), s[-1]

        # 1. The sentence types on.
        with self.beat() as b:
            self.play(LaggedStart(*[FadeIn(t, shift=UP * 0.15) for t in s], lag_ratio=0.18),
                      run_time=b.duration * 0.85)

        # 2. Which noun does "it" mean?
        with self.beat() as b:
            self.play(it.animate.tint(IT), run_time=0.6)
            arc = attention_arc(it, animal, color=IT, weight=0.9)
            self.play(Create(arc), run_time=1.0)
            self.play(animal.animate.tint(ANIMAL), run_time=0.6)

        # 3. Change one word.
        with self.beat() as b:
            wide = Token("wide.", size=34).move_to(last, aligned_edge=LEFT)
            self.play(FadeOut(arc), animal.animate.untint(), run_time=0.6)
            self.remove(arc)
            self.play(Indicate(last, color=theme.YELLOW), run_time=0.8)
            self.play(Transform(last, wide), run_time=0.8)

        # 4. ...and "it" flips to the street.
        with self.beat() as b:
            arc2 = attention_arc(it, street, color=IT, weight=0.9)
            self.play(Create(arc2), run_time=1.0)
            self.play(street.animate.tint(STREET), last.animate.tint(STREET), run_time=0.6)
            self.play(Indicate(last, color=STREET, scale_factor=1.15),
                      Indicate(street, color=STREET, scale_factor=1.15), run_time=1.0)
            self.play(Circumscribe(it, color=IT, buff=0.08), run_time=1.0)

        # 5. Every word should be able to look at every other word.
        with self.beat() as b:
            weights = {i: 0.12 for i in range(len(s))}
            weights[s.index_of("street")] = 1.0
            weights[s.index_of("wide") if any(t.word == "wide." for t in s) else len(s) - 1] = 0.6
            weights[s.index_of("cross")] = 0.35
            fan = VGroup(*[attention_arc(it, t, color=IT, weight=w, above=False, max_stroke=6)
                           for i, t in enumerate(s) if t is not it for w in [weights.get(i, 0.12)]])
            self.play(FadeOut(arc2), run_time=0.4)
            self.remove(arc2)
            self.play(LaggedStart(*[Create(a) for a in fan], lag_ratio=0.08), run_time=b.duration * 0.6)
            note = caption("illustrative weights", size=theme.SMALL).to_corner(DR, buff=0.4)
            self.play(FadeIn(note), run_time=0.4)

        # 6. The paper.
        with self.beat() as b:
            card = title_card(
                "Attention Is All You Need",
                "Vaswani, Shazeer, Parmar, Uszkoreit, Jones, Gomez, Kaiser, Polosukhin",
                "Google Brain & Google Research  ·  NeurIPS 2017  ·  arXiv 1706.03762",
            ).move_to(UP * 0.4)
            card[1].scale(0.8)
            # Don't .set_opacity() groups holding arcs or tinted boxes: fills turn solid.
            self.play(FadeOut(fan), FadeOut(note), s.animate.scale(0.55).to_edge(DOWN, buff=0.8), run_time=1.0)
            fan = VGroup()
            self.play(Write(card[0]), run_time=1.6)
            self.play(FadeIn(card[1:], shift=UP * 0.1), run_time=0.8)

        # 7. The Transformer, rebuilt from scratch.
        with self.beat() as b:
            SYS = self.color("system")
            block = Block("Transformer", color=SYS, width=3.6, height=1.0, size=theme.HEADING)
            self.play(FadeOut(VGroup(s, fan)), FadeOut(card[1:]), run_time=0.6)
            self.play(ReplacementTransform(card[0], block), run_time=1.2)
            names = ["GPT", "BERT", "T5", "Claude", "Gemini", "Llama", "Whisper", "ViT"]
            ring = VGroup(*[label(n, size=theme.CAPTION, color=theme.MUTED) for n in names])
            for k, m in enumerate(ring):
                ang = TAU * k / len(ring) + PI / 8
                m.move_to(block.get_center() + np.array([3.6 * np.cos(ang), 2.1 * np.sin(ang), 0]))
            links = VGroup(*[Line(block.get_center(), m.get_center(), stroke_color=theme.FAINT, stroke_width=1.5)
                             .scale(0.62) for m in ring])
            self.play(LaggedStart(*[AnimationGroup(Create(l), FadeIn(m, scale=0.8)) for l, m in zip(links, ring)],
                                  lag_ratio=0.15), run_time=2.2)
            ctx = caption("some models built on it", size=theme.SMALL).to_edge(DOWN, buff=0.4)
            self.play(FadeIn(ctx), run_time=0.4)
            self.play(block.box.animate.set_fill(SYS, opacity=0.3), rate_func=there_and_back, run_time=1.2)
        self.play(FadeOut(VGroup(ring, links, ctx)), FadeOut(block, scale=0.6), run_time=0.8)
