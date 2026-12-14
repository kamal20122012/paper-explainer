from manim import *
from explainer_kit import *

SENTENCE = "The animal didn't cross the street because it was too tired."
SENT_Y = 1.5
CELL_Y = 0.35
MEM_Y = -0.75


def rnn_cell(color):
    box = RoundedRectangle(corner_radius=0.1, width=0.95, height=0.6, stroke_color=color, stroke_width=3,
                           fill_color=color, fill_opacity=0.18)
    return VGroup(box, label("RNN", size=theme.SMALL, color=color).move_to(box))


def mem_bar(t, animal_color, width=4.2, h=0.55, decay=0.55):
    """Fixed-width memory: each word read so far owns a slice; older slices shrink."""
    ws = [decay ** (t - i) for i in range(t + 1)]
    tot = sum(ws)
    greys = [ManimColor("#5A606C"), ManimColor("#3E434E")]
    segs = VGroup()
    for i, w in enumerate(ws):
        c = animal_color if i == 1 else (ManimColor("#9AA0AA") if i == t else greys[i % 2])
        segs.add(Rectangle(width=max(width * w / tot, 0.002), height=h, stroke_width=0, fill_color=c,
                           fill_opacity=0.9 if i in (1, t) else 0.8))
    segs.arrange(RIGHT, buff=0)
    outline = Rectangle(width=width, height=h, stroke_color=theme.MUTED, stroke_width=2).move_to(segs)
    return VGroup(segs, outline)


class BeforeRNN(NarratedScene):
    def construct(self):
        RNN, ANIMAL, IT = self.color("rnn"), self.color("animal"), self.color("it")
        CPU = self.color("compute")

        s = Sentence(SENTENCE, size=34).move_to(UP * SENT_Y)
        animal, it = s.find("animal"), s.find("it")
        xs = [t.get_center()[0] for t in s]
        cell = rnn_cell(RNN).move_to([xs[0], CELL_Y, 0])
        feed = Arrow(s[0].get_bottom(), cell.get_top(), buff=0.06, stroke_width=3, color=RNN,
                     max_tip_length_to_length_ratio=0.35)

        def feed_to(i):
            return Arrow(s[i].get_bottom(), [xs[i], CELL_Y + 0.3, 0], buff=0.06, stroke_width=3, color=RNN,
                         max_tip_length_to_length_ratio=0.35)

        # 1. One word at a time, left to right.
        with self.beat() as b:
            self.add(s)
            self.play(FadeIn(cell, shift=UP * 0.2), GrowArrow(feed), s[0].animate.tint(RNN, 0.12), run_time=0.8)
            step = max(0.6, (b.duration - 1.2) / 2)
            for i in (1, 2):
                if i == 1:
                    s[0].untint()
                self.play(cell.animate.move_to([xs[i], CELL_Y, 0]), Transform(feed, feed_to(i)),
                          s[i - 1].animate.untint(),
                          s[i].animate.tint(ANIMAL if i == 1 else RNN, 0.12), run_time=step * 0.8)
                self.wait(step * 0.2)

        # 2. A single fixed-size memory rides along.
        with self.beat() as b:
            mem = mem_bar(2, ANIMAL).move_to([xs[2], MEM_Y, 0])
            link = Line(cell.get_bottom(), mem.get_top(), stroke_color=RNN, stroke_width=3)
            mem_lbl = label("memory: a fixed-size list of numbers", size=theme.CAPTION, color=theme.MUTED)
            mem_lbl.next_to(mem, DOWN, buff=0.2)
            self.play(FadeIn(mem, shift=DOWN * 0.15), Create(link), FadeIn(mem_lbl), run_time=1.0)
            self.wait(max(0.2, b.duration * 0.35 - 1.0))
            new_mem = mem_bar(3, ANIMAL).move_to([xs[3], MEM_Y, 0])
            self.play(cell.animate.move_to([xs[3], CELL_Y, 0]), Transform(feed, feed_to(3)),
                      s[2].animate.untint(), s[3].animate.tint(RNN, 0.12),
                      Transform(mem, new_mem),
                      link.animate.put_start_and_end_on([xs[3], CELL_Y - 0.3, 0], [xs[3], MEM_Y + 0.28, 0]),
                      mem_lbl.animate.next_to(new_mem, DOWN, buff=0.2), run_time=1.2)

        # 3. Six steps later, 'animal' has been squeezed through memory again and again.
        with self.beat() as b:
            counter = label("'animal' was 2 steps ago", size=theme.CAPTION, color=ANIMAL)
            counter.next_to(mem_lbl, DOWN, buff=0.25)
            self.play(FadeIn(counter), run_time=0.4)
            steps = list(range(4, 8))
            step = max(0.7, (b.duration - 0.8) / len(steps))
            for i in steps:
                new_mem = mem_bar(i, ANIMAL).move_to([xs[i], MEM_Y, 0])
                tgt = IT if i == 7 else RNN
                new_counter = label(f"'animal' was {i - 1} steps ago", size=theme.CAPTION, color=ANIMAL)
                new_counter.next_to(new_mem, DOWN, buff=0.2 + mem_lbl.height + 0.25)
                self.play(cell.animate.move_to([xs[i], CELL_Y, 0]), Transform(feed, feed_to(i)),
                          s[i - 1].animate.untint(),
                          s[i].animate.tint(tgt, 0.15), Transform(mem, new_mem),
                          link.animate.put_start_and_end_on([xs[i], CELL_Y - 0.3, 0], [xs[i], MEM_Y + 0.28, 0]),
                          mem_lbl.animate.next_to(new_mem, DOWN, buff=0.2),
                          Transform(counter, new_counter), run_time=step * 0.75)
                self.wait(step * 0.25)

        # 4. Problem one.
        with self.beat() as b:
            p1 = label("1 · Long paths forget", size=theme.BODY, color=RNN).to_corner(UL, buff=0.5)
            purple = mem[0][1]
            self.play(Write(p1), run_time=0.9)
            pointer = CurvedArrow(animal.get_bottom() + DOWN * 0.05, purple.get_left() + LEFT * 0.05,
                                  angle=0.9, color=ANIMAL, stroke_width=3, tip_length=0.15)
            what = label("all that's left of 'animal'", size=theme.CAPTION, color=ANIMAL)
            what.move_to([animal.get_center()[0] + 0.6, MEM_Y - 0.55, 0])
            self.play(animal.animate.tint(ANIMAL, 0.15), Create(pointer), FadeIn(what), run_time=1.0)
            self.play(Indicate(purple, color=ANIMAL, scale_factor=2.5), run_time=1.0)

        # 5. Problem two: no parallelism.
        with self.beat() as b:
            p2 = label("2 · No parallelism", size=theme.BODY, color=RNN).to_corner(UR, buff=0.5)
            chain = VGroup(*[rnn_cell(RNN).scale(0.55).move_to([x, CELL_Y, 0]) for x in xs])
            for c in chain:
                c[1].set_opacity(0)
            links = VGroup(*[Arrow(chain[k].get_right(), chain[k + 1].get_left(), buff=0.02, stroke_width=2.5,
                                   color=RNN, max_tip_length_to_length_ratio=0.5, tip_length=0.1)
                             for k in range(len(chain) - 1)])
            gpu = gpu_grid(rows=5, cols=32, cell=0.17, color=CPU).move_to(DOWN * 1.9)
            gpu_lbl = label("a GPU: thousands of cores that could work at once", size=theme.CAPTION,
                            color=theme.MUTED).next_to(gpu, DOWN, buff=0.2)
            busy = label("cores busy: 1", size=theme.CAPTION, color=CPU).next_to(gpu, UP, buff=0.2)
            self.play(Write(p2), FadeOut(VGroup(cell, feed, mem, link, mem_lbl, counter, pointer, what)),
                      s[7].animate.untint(),
                      animal.animate.untint(), run_time=0.8)
            self.play(FadeIn(chain, lag_ratio=0.05), Create(links), FadeIn(gpu), FadeIn(gpu_lbl), FadeIn(busy), run_time=1.2)
            per = max(0.25, (b.duration - 2.4) / len(chain))
            for k, c in enumerate(chain):
                core = gpu[k]
                prev = [chain[k - 1][0].animate.set_fill(RNN, 0.18)] if k else []
                prev_core = [gpu[k - 1].animate.set_fill(theme.FAINT, 1)] if k else []
                self.play(c[0].animate.set_fill(RNN, 0.85), core.animate.set_fill(gpu.core_color, 1),
                          *prev, *prev_core, run_time=per)
            # Leave the last core lit: the frame should still say "one at a time".

        # 6. The paper's own words.
        with self.beat() as b:
            q = quote_card(
                "This inherent sequential nature precludes\nparallelization within training examples.",
                "Vaswani et al. 2017, p. 2", width=10.5, highlight="sequential nature", highlight_color=RNN,
            ).move_to(DOWN * 1.9)
            self.play(FadeOut(VGroup(gpu, gpu_lbl, busy)), chain[-1][0].animate.set_fill(RNN, 0.18), run_time=0.5)
            self.play(FadeIn(q, shift=UP * 0.15), run_time=1.0)

        # 7. Attention as a bolt-on to the chain.
        with self.beat() as b:
            self.play(FadeOut(q), run_time=0.5)
            peek_cell = chain[7]
            self.play(peek_cell[0].animate.set_fill(IT, 0.6).set_stroke(IT), s[7].animate.tint(IT, 0.15), run_time=0.6)
            peeks = VGroup(*[
                attention_arc(peek_cell, chain[k], color=IT, weight=0.85 if k == 1 else 0.2, above=False,
                              max_stroke=4.5)
                for k in range(7)
            ])
            self.play(LaggedStart(*[Create(p) for p in peeks], lag_ratio=0.15), run_time=1.6)
            tag = label("attention: a peek back, bolted onto the chain", size=theme.CAPTION, color=IT)
            tag.move_to(DOWN * 2.6)
            note = label("the chain is still there", size=theme.CAPTION, color=RNN).next_to(tag, DOWN, buff=0.25)
            self.play(FadeIn(tag, shift=UP * 0.1), run_time=0.6)
            self.play(FadeIn(note), Indicate(VGroup(chain, links), color=RNN, scale_factor=1.03), run_time=1.2)
        self.wait(0.3)
