"""Design tokens: one place to change the look of the whole video."""

import os

from engine import load_font

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

# ---- palette -------------------------------------------------------------
INK = "#0A0B10"          # page
INK_DEEP = "#060709"
TEXT = "#F5F6F8"         # headline
BODY = "#A6ADBC"         # paragraph
MUTED = "#767E8F"        # kickers, labels
DIM = "#414857"          # hairlines, ghost numerals
LIME = "#C9FF4D"         # primary accent
VIOLET = "#8E7CFF"       # secondary accent
CARD = "#111319"

# ---- type ----------------------------------------------------------------
DISPLAY = "SpaceGrotesk-700.ttf"
DISPLAY_MED = "SpaceGrotesk-500.ttf"
SANS = "Inter-400.ttf"
SANS_MED = "Inter-600.ttf"
SANS_HEAVY = "Inter-800.ttf"

# logical sizes (px at 1080p)
T_KICKER = 22
T_H1 = 104
T_H2 = 78
T_BODY = 32
T_LABEL = 24
T_MONO_SMALL = 21
T_HUGE = 210


def font(name, size, ss):
    return load_font(os.path.join(FONTS, name), size, ss)


# ---- layout --------------------------------------------------------------
MARGIN = 150
COL = W_GUTTER = 24
