from manim import *
from explainer_kit import *

SENTENCE = "The animal didn't cross the street because it was too tired."
SENT_Y = -0.9


def rnn_cell(color):
    box = RoundedRectangle(corner_radius=0.1, width=0.95, height=0.6, stroke_color=color, stroke_width=3,
                           fill_color=color, fill_opacity=0.18)
    return VGroup(box, label("RNN", size=theme.SMALL, color=color).move_to(box))


class KeyInsight(NarratedScene):
    def construct(self):
        RNN, ANIMAL, IT = self.color("rnn"), self.color("animal"), self.color("it")
        CPU = self.color("compute")

        # Start where scene 2 ended: sentence over a recurrent chain.
        s = Sentence(SENTENCE, size=34).move_to(UP * 1.5)
        it, animal = s.find("it"), s.find("animal")
        it.tint(IT, 0.15)
        xs = [t.get_center()[0] for t in s]
        chain = VGroup(*[rnn_cell(RNN).scale(0.55).move_to([x, 0.35, 0]) for x in xs])
        for c in chain:
            c[1].set_opacity(0)
        links = VGroup(*[Arrow(chain[k].get_right(), chain[k + 1].get_left(), buff=0.02, stroke_width=2.5,
                               color=RNN, max_tip_length_to_length_ratio=0.5, tip_length=0.1)
                         for k in range(len(chain) - 1)])
        self.add(s, chain, links)

        # 1. Delete the chain, keep the words.
        with self.beat() as b:
            self.wait(max(0.3, b.duration * 0.45))
            self.play(Wiggle(VGroup(chain, links), scale_value=1.05, rotation_angle=0.02 * TAU), run_time=0.8)
            self.play(LaggedStart(*[FadeOut(m, shift=DOWN * 0.4, scale=0.6) for m in [*chain, *links]],
                                  lag_ratio=0.04), run_time=1.0)
            self.play(s.animate.move_to(UP * SENT_Y), run_time=0.8)

        # 2. Every word looks at every other word, in one step.
        with self.beat() as b:
            arcs = VGroup()
            for i in range(len(s)):
                for j in range(i + 1, len(s)):
                    arcs.add(attention_arc(s[i], s[j], color=theme.INK, weight=0.12, tip=False, max_stroke=4))
            self.play(LaggedStart(*[Create(a) for a in arcs], lag_ratio=0.004), run_time=min(2.0, b.duration * 0.5))
            step = label("all at once: one step", size=theme.BODY, color=theme.INK).to_edge(DOWN, buff=0.8)
            self.play(FadeIn(step, shift=UP * 0.1), run_time=0.6)

        # 3. 'it' and 'animal' are one hop apart.
        with self.beat() as b:
            hop = attention_arc(it, animal, color=IT, weight=1.0, max_stroke=6)
            self.play(Create(hop), animal.animate.tint(ANIMAL, 0.15), run_time=1.0)
            old = label("before: 6 steps", size=theme.BODY, color=RNN)
            new = label("now: 1 step", size=theme.BODY, color=IT)
            tally = VGroup(old, new).arrange(DOWN, aligned_edge=LEFT, buff=0.3).to_corner(UR, buff=0.6)
            self.play(FadeIn(old), run_time=0.5)
            strike = Line(old.get_left(), old.get_right(), stroke_color=RNN, stroke_width=4)
            self.play(Create(strike), run_time=0.4)
            self.play(FadeIn(new, shift=LEFT * 0.2), run_time=0.5)

        # 4. No waiting: everything at the same time.
        with self.beat() as b:
            gpu = gpu_grid(rows=4, cols=40, cell=0.14, color=CPU).to_edge(DOWN, buff=0.35)
            busy = label("cores busy: all of them", size=theme.CAPTION, color=CPU)
            busy.next_to(gpu, UP, buff=0.15)
            self.play(FadeOut(step), FadeIn(gpu), run_time=0.5)
            self.play(arcs.animate(rate_func=there_and_back).set_stroke(CPU, opacity=0.95, width=3),
                      gpu.animate.set_fill(gpu.core_color, opacity=1),
                      FadeIn(busy), run_time=1.6)
            self.play(arcs.animate(rate_func=there_and_back).set_stroke(CPU, opacity=0.95, width=3),
                      run_time=1.4)

        # 5. How does a word decide where to look?
        with self.beat() as b:
            self.play(FadeOut(arcs), FadeOut(hop), FadeOut(VGroup(tally, strike)), FadeOut(VGroup(gpu, busy)),
                      animal.animate.untint(), run_time=0.8)
            qm = label("?", size=120, color=IT, weight="BOLD").next_to(it, UP, buff=0.4)
            question = label("How does a word decide where to look?", size=theme.HEADING)
            question.to_edge(UP, buff=0.9)
            self.play(FadeIn(qm, scale=0.6), it.animate.tint(IT, 0.3), run_time=0.8)
            self.play(Write(question), run_time=1.4)
        self.wait(0.3)
