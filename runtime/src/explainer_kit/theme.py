"""Visual identity shared by every scene: one palette, one type scale.

Consistency across scenes is what makes a generated video feel authored, so
scene code should pull colors and sizes from here instead of inventing them.
"""

from manim import ManimColor

# Background and neutrals
BG = ManimColor("#0F1117")
INK = ManimColor("#E8E6E3")  # primary text
MUTED = ManimColor("#8A8F98")  # secondary text, axes, captions
FAINT = ManimColor("#2A2E38")  # grid lines, inactive boxes

# Semantic accents: give each recurring *concept* one color for the whole video
# and keep it there (e.g. queries are always BLUE). Viewers learn the mapping.
BLUE = ManimColor("#58C4DD")
YELLOW = ManimColor("#F4D35E")
GREEN = ManimColor("#83C167")
RED = ManimColor("#FC6255")
PURPLE = ManimColor("#A98BF5")
ORANGE = ManimColor("#FF9F43")
TEAL = ManimColor("#5CD0B3")
PINK = ManimColor("#F28CB1")
SAND = ManimColor("#C8A27A")

ACCENTS = [BLUE, YELLOW, GREEN, RED, PURPLE, ORANGE, TEAL, PINK, SAND]

# Type scale (font_size values for manim Text)
TITLE = 56
HEADING = 40
BODY = 30
CAPTION = 22
SMALL = 18

FONT = "Helvetica Neue"
MONO = "Menlo"
