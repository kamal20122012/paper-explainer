from manim import *
from explainer_kit import *

SENTENCE = "The animal didn't cross the street because it was too tired."
WORDS = ["the", "animal", "didn't", "cross", "the2", "street", "because", "it", "was", "too", "tired"]
W = {w: i for i, w in enumerate(WORDS)}

# Neutral greys for the heads that carry no concept of their own.
GREYS = [ManimColor(c) for c in ["#C9CCD2", "#AEB2BA", "#959AA3", "#C0B8B0", "#A4ABB5", "#B9B9B9"]]

# Illustrative patterns: (src word, dst word, weight).
PATTERNS = [
    [("it", "animal", 1.0), ("it", "tired", 0.4), ("it", "street", 0.2)],             # pronouns
    [("cross", "animal", 0.9), ("cross", "street", 0.9)],                             # structure
    [(a, b, 0.6) for a, b in [("animal", "the"), ("cross", "didn't"), ("street", "the2"), ("tired", "too")]],
    [("tired", "was", 0.9), ("too", "tired", 0.5)],
    [("because", "cross", 0.8), ("because", "tired", 0.7)],
    [("the", "animal", 0.8), ("the2", "street", 0.8)],
    [("was", "it", 0.9), ("was", "tired", 0.6)],
    [("didn't", "cross", 0.9), ("it", "was", 0.4)],
]


def word_arcs(sent, pattern, color, max_stroke=6.0, above=True):
    return VGroup(*[attention_arc(sent[W[a]], sent[W[b]], color=color, weight=w, above=above,
                                  max_stroke=max_stroke) for a, b, w in pattern])


def dot_row(width=2.9, n=11):
    dots = VGroup(*[Square(0.18, stroke_width=0, fill_color=theme.MUTED, fill_opacity=0.9) for _ in range(n)])
    dots.arrange(RIGHT, buff=(width - n * 0.18) / (n - 1))
    return dots


def dot_arcs(dots, pattern, color, max_stroke=5.0):
    arcs = VGroup()
    for a, b, w in pattern:
        s, d = dots[W[a]].get_top(), dots[W[b]].get_top()
        span = abs(s[0] - d[0])
        ang = (1 if s[0] > d[0] else -1) * max(1.6, min(2.6, 1.4 + span * 0.35))
        arc = ArcBetweenPoints(s + UP * 0.04, d + UP * 0.04, angle=ang)
        stroke = 1.0 + (max_stroke - 1.0) * w
        arc.set_stroke(color, width=stroke, opacity=0.35 + 0.65 * w)
        arcs.add(arc)
    return arcs


class MultiHead(NarratedScene):
    def construct(self):
        IT = self.color("it")
        STRUCT = self.color("structure")
        head_colors = [IT, STRUCT] + GREYS

        s = Sentence(SENTENCE, size=32).move_to(DOWN * 0.2)
        s[W["it"]].tint(IT)

        # 1. Bridge from the equation scene: what we built is ONE head.
        with self.beat() as b:
            one = word_arcs(s, PATTERNS[0], IT)
            tag = label("everything so far = one attention head", size=theme.BODY, color=theme.INK).to_edge(UP, buff=0.8)
            self.play(FadeIn(s, shift=UP * 0.1), run_time=0.6)
            self.play(LaggedStart(*[Create(a) for a in one], lag_ratio=0.2), FadeIn(tag), run_time=1.6)
            single = label("one pattern", size=theme.CAPTION, color=theme.MUTED).next_to(s, DOWN, buff=0.9)
            self.play(FadeIn(single), run_time=0.5)

        # 2. Two kinds of relationship.
        with self.beat() as b:
            la = label("'it' → which noun?", size=theme.BODY, color=IT).to_edge(UP, buff=0.8)
            self.play(FadeOut(single), ReplacementTransform(tag, la), run_time=0.8)
            self.wait(0.8)
            hb = word_arcs(s, PATTERNS[1], STRUCT, above=False)
            lb = label("'cross' → who? what?", size=theme.BODY, color=STRUCT).to_edge(DOWN, buff=0.7)
            self.play(s[W["cross"]].animate.tint(STRUCT), run_time=0.4)
            self.play(LaggedStart(*[Create(x) for x in hb], lag_ratio=0.3), FadeIn(lb), run_time=1.6)

        # 3. Eight heads side by side: arcs-only small multiples (dots = words).
        with self.beat() as b:
            cells = VGroup()
            for k in range(8):
                dots = dot_row()
                col, row = k % 4, k // 4
                dots.move_to(np.array([-4.95 + 3.3 * col, 0.4 - 2.6 * row, 0]))
                arcs = dot_arcs(dots, PATTERNS[k], head_colors[k])
                if k == 0:
                    dots[W["it"]].set_fill(IT)
                hl = label(f"head {k + 1}", size=theme.SMALL, color=head_colors[k]).next_to(dots, DOWN, buff=0.2)
                cells.add(VGroup(dots, arcs, hl))
            legend = label("each square = one word of the sentence", size=theme.SMALL, color=theme.MUTED)
            legend.to_edge(DOWN, buff=0.35)
            ref = s.copy()
            self.play(FadeOut(VGroup(one, hb, la, lb)), run_time=0.5)
            self.play(ref.animate.scale(0.62).to_edge(UP, buff=0.45), FadeOut(s), run_time=0.8)
            self.play(LaggedStart(*[FadeIn(c[0]) for c in cells], lag_ratio=0.08),
                      LaggedStart(*[Create(c[1]) for c in cells], lag_ratio=0.12),
                      LaggedStart(*[FadeIn(c[2]) for c in cells], lag_ratio=0.08),
                      FadeIn(legend), run_time=max(2.0, b.duration * 0.55))

        # 4. Heads specialise.
        with self.beat() as b:
            dim = veil(*cells[2:], opacity=0.8)
            boxes = VGroup()
            for k, name in [(0, "pronouns"), (1, "structure")]:
                bx = SurroundingRectangle(cells[k], color=head_colors[k], buff=0.15, corner_radius=0.1, stroke_width=2.5)
                tg = label(name, size=theme.CAPTION, color=head_colors[k], weight="BOLD").next_to(bx, UP, buff=0.12)
                boxes.add(VGroup(bx, tg))
            note = label("patterns illustrative · see the paper's appendix figures", size=theme.SMALL, color=theme.MUTED)
            note.to_edge(DOWN, buff=0.35)
            self.play(FadeIn(dim), FadeOut(legend), run_time=0.8)
            self.play(LaggedStart(*[AnimationGroup(Create(x[0]), FadeIn(x[1])) for x in boxes], lag_ratio=0.5),
                      FadeIn(note), run_time=1.6)

        # 5. Each head emits a strip; strips concatenate; W_O mixes.
        with self.beat() as b:
            strips = VGroup(*[VectorCells([0.4 + 0.6 * ((k * 3 + j * 5) % 7) / 6 for j in range(4)],
                                          color=head_colors[k], cell=0.3, direction=RIGHT) for k in range(8)])
            for k, st in enumerate(strips):
                st.move_to(cells[k][0])
            self.play(FadeOut(VGroup(dim, boxes, note, ref)), run_time=0.4)
            self.play(*[ReplacementTransform(cells[k], strips[k]) for k in range(8)], run_time=0.9)
            target = strips.copy().arrange(RIGHT, buff=0.0).move_to(UP * 2.1)
            self.play(LaggedStart(*[strips[k].animate.move_to(target[k]) for k in range(8)], lag_ratio=0.12),
                      run_time=1.6)
            br = Brace(strips, UP, buff=0.08, color=theme.MUTED)
            bt = label("concatenate", size=theme.CAPTION, color=theme.MUTED).next_to(br, UP, buff=0.08)
            self.play(GrowFromCenter(br), FadeIn(bt), run_time=0.5)
            wo = Block("", color=theme.INK, width=2.0, height=0.9).move_to(UP * 0.2)
            wo.add(eq(r"W^O", color=theme.INK, height=0.42).move_to(wo))
            a1 = Arrow(strips.get_bottom(), wo.get_top(), buff=0.1, color=theme.MUTED, stroke_width=3)
            out = VectorCells([0.5, 0.9, 0.3, 0.7, 0.6, 0.8, 0.4, 0.95, 0.55, 0.7, 0.35, 0.85],
                              color=theme.INK, cell=0.3, direction=RIGHT).next_to(wo, DOWN, buff=0.8)
            a2 = Arrow(wo.get_bottom(), out.get_top(), buff=0.1, color=theme.MUTED, stroke_width=3)
            ol = label("one vector per word, all heads mixed", size=theme.CAPTION, color=theme.MUTED)
            ol.next_to(out, DOWN, buff=0.25)
            self.play(GrowArrow(a1), FadeIn(wo), run_time=0.7)
            self.play(TransformFromCopy(strips, out), GrowArrow(a2), run_time=1.1)
            self.play(FadeIn(ol), run_time=0.4)

        # 6. 8 × 64 = 512: same total width.
        with self.beat() as b:
            self.play(FadeOut(VGroup(strips, br, bt, wo, a1, a2, out, ol)), run_time=0.6)
            total_w = 10.0
            big = Rectangle(width=total_w, height=0.55, stroke_width=0, fill_color=theme.MUTED, fill_opacity=0.6)
            big_l = label("one big head: 512 numbers", size=theme.CAPTION, color=theme.INK)
            big_g = VGroup(big_l, big).arrange(DOWN, buff=0.2, aligned_edge=LEFT).move_to(UP * 1.4)
            segs = VGroup(*[Rectangle(width=total_w / 8, height=0.55, stroke_width=2, stroke_color=theme.BG,
                                      fill_color=head_colors[k], fill_opacity=0.85) for k in range(8)])
            segs.arrange(RIGHT, buff=0)
            nums = VGroup(*[label("64", size=theme.SMALL, color=theme.BG, weight="BOLD").move_to(sg) for sg in segs])
            seg_l = label("eight heads × 64 numbers", size=theme.CAPTION, color=theme.INK)
            seg_g = VGroup(seg_l, VGroup(segs, nums)).arrange(DOWN, buff=0.2, aligned_edge=LEFT).move_to(DOWN * 0.5)
            seg_g.align_to(big_g, LEFT)
            mathline = eq(r"8 \times 64 = 512", color=theme.INK, height=0.45).move_to(DOWN * 2.1 + LEFT * 1.2)
            cost = label("≈ same compute", size=theme.CAPTION, color=theme.MUTED).next_to(mathline, RIGHT, buff=0.5)
            self.play(FadeIn(big_l), GrowFromEdge(big, LEFT), run_time=1.0)
            self.play(FadeIn(seg_l), LaggedStart(*[GrowFromEdge(sg, LEFT) for sg in segs], lag_ratio=0.1), run_time=1.4)
            self.play(FadeIn(nums), run_time=0.4)
            self.play(Write(mathline), FadeIn(cost), run_time=1.0)
            src = label("Table 3 (dev set): 1 head 24.9 BLEU  ·  8 heads 25.8 BLEU", size=theme.SMALL, color=theme.MUTED)
            src.to_edge(DOWN, buff=0.35)
            self.play(FadeIn(src), run_time=0.5)
        self.play(FadeOut(Group(*self.mobjects)), run_time=0.6)
