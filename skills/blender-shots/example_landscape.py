from manim import *
from explainer_kit import *

class Landscape(NarratedScene):
    def construct(self):
        fx = Footage.for_scene(self).play_from(self)
        self.add(fx)
        with self.beat():
            lab = Text("two kinds of image", font=FONT, font_size=30, color=INK).to_edge(UP)
            self.play(FadeIn(lab))
        with self.beat():
            n = Text("noise level rising", font=FONT, font_size=30, color=YELLOW).to_edge(UP)
            self.play(ReplacementTransform(lab, n))
