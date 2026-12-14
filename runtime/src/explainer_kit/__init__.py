"""explainer_kit: runtime for paper-explainer videos.

    from manim import *
    from explainer_kit import *

Exports NarratedScene, eq (LaTeX-free equations), the theme palette/type scale
(BLUE, INK, BODY, ...; these intentionally override manim's same-named colors),
and the component library (Token, Sentence, VectorCells, attention_arc, Bars,
Heatmap, Block, title_card, quote_card, caption, gpu_grid).
"""

from . import theme
from .components import *  # noqa: F401,F403
from .mathtex import eq  # noqa: F401
from .scene import NarratedScene  # noqa: F401
from .theme import *  # noqa: F401,F403
