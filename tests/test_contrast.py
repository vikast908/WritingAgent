"""WCAG 2.2 AA contrast enforcement for the design system (docs/design.md).

The design manifest promises specific contrast ratios for its core foreground/background
pairs; this test computes them so a color change that drops a required pair below its
floor fails in CI instead of shipping. Body text ≥ 4.5:1, large/UI graphics ≥ 3:1.
"""
from pathlib import Path

from writingagent import ui, webui

MARK = "#ffe32e"           # the marker
INK, PAPER, WALL = "#17191d", "#ffffff", "#e9ebee"                 # light
DARK_INK, DARK_SURFACE, DARK_WALL = "#f0f2f5", "#16181c", "#0a0b0d"   # dark


def _mix(fg: str, bg: str, a: float) -> str:
    f, b = (([int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]) for c in (fg, bg))
    return "#" + "".join(f"{round(x * a + y * (1 - a)):02x}" for x, y in zip(f, b, strict=True))


def _lum(hex_: str) -> float:
    h = hex_.lstrip("#")
    chan = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4) for c in chan]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _ratio(a: str, b: str) -> float:
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def test_contrast_helper_matches_known_values():
    assert round(_ratio("#000000", "#ffffff"), 1) == 21.0
    assert round(_ratio("#ffffff", "#ffffff"), 1) == 1.0


def test_text_hierarchy_is_body_safe():
    for wall in (PAPER, WALL):                  # ink at 100 / 78 / 66 % on the sheet and the wall
        assert _ratio(INK, wall) >= 4.5
        assert _ratio(_mix(INK, wall, .78), wall) >= 4.5
        assert _ratio(_mix(INK, wall, .66), wall) >= 4.5
    for wall in (DARK_SURFACE, DARK_WALL):
        assert _ratio(DARK_INK, wall) >= 4.5
        assert _ratio(_mix(DARK_INK, wall, .66), wall) >= 4.5


def test_marker_carries_ink_never_the_other_way_round():
    assert _ratio(INK, MARK) >= 7               # button labels, highlighted words, the logo
    assert _ratio(MARK, DARK_SURFACE) >= 7      # in dark mode the marker is also the accent text
    # On white the marker is a fill. It must never be used as a text color there (design.md).
    assert _ratio(MARK, PAPER) < 3


def test_status_colors_on_their_surface():
    for c in ("#1b7a4b", "#9a5b00", "#c2281d", "#2f6690"):       # success, warning, error, info
        assert _ratio(c, PAPER) >= 4.5
    for c in ("#4cc38a", "#f0a34a", "#ff7a6b", "#7fb4dd"):
        assert _ratio(c, DARK_SURFACE) >= 4.5


def test_web_app_uses_these_values():
    css = (Path(webui.__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    for token in (f"--mark:{MARK}", f"--bg:{PAPER}", f"--sidebar:{WALL}", f"--fg:{INK}",
                  f"--bg:{DARK_SURFACE}", f"--sidebar:{DARK_WALL}", f"--fg:{DARK_INK}"):
        assert token in css, token


def test_tui_editorial_palette_is_readable_on_a_dark_terminal():
    theme = ui.THEMES["editorial"]
    assert theme["GOLD"].lower() == MARK
    for key in ("GOLD", "GOLD_HI", "INK", "PARCH", "ERR", "ON_CLR"):
        assert _ratio(theme[key], "#0c0c0c") >= 4.5, key
