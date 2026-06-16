"""
theme.py

Palette, dimensions and fonts in one place. The QSS is built from these
constants so that a color change happens only here. The style targets a
minimal, macOS-like look: lots of white space, thin borders, subtle shadows,
a single teal accent color.
"""

# ----------------------------------------------------------------------
# Colors
# ----------------------------------------------------------------------

BG = "#F4F4F3"            # main work area (light gray)
SURFACE = "#FFFFFF"       # cards, sidebar
SURFACE_ALT = "#FAFAF9"   # slightly highlighted surfaces
BORDER = "#E6E6E3"        # thin borders
BORDER_STRONG = "#D9D9D5"

TEXT = "#1C1C1A"          # primary text (almost black)
TEXT_MUTED = "#8A8A85"    # secondary / labels
TEXT_FAINT = "#B4B4AE"    # disabled / placeholder

PRIMARY = "#14A089"       # teal accent
PRIMARY_HOVER = "#118A76"
PRIMARY_PRESSED = "#0E7361"
PRIMARY_SOFT = "#E3F3EF"  # light teal background (mastered cards)
PRIMARY_SOFT_BORDER = "#BDE3DA"

CAMERA_BG = "#101312"     # dark live-camera panel
SUCCESS = "#14A089"
TRACK = "#ECECE9"         # empty part of the progress bar

# ----------------------------------------------------------------------
# Dimensions
# ----------------------------------------------------------------------

SIDEBAR_W = 232
RADIUS = 12
RADIUS_SM = 8
RADIUS_PILL = 999

# ----------------------------------------------------------------------
# Fonts
# ----------------------------------------------------------------------

FONT_FAMILY = '"Segoe UI", "SF Pro Display", -apple-system, Helvetica, Arial, sans-serif'


def build_qss() -> str:
    """Global QSS string for QApplication.setStyleSheet."""
    return f"""
    * {{
        font-family: {FONT_FAMILY};
        color: {TEXT};
        outline: none;
    }}

    QWidget#root {{
        background: {BG};
    }}

    QStackedWidget {{ background: {BG}; }}
    QWidget#page {{ background: {BG}; }}

    /* ---------------- Sidebar ---------------- */

    QWidget#sidebar {{
        background: {SURFACE};
        border-right: 1px solid {BORDER};
    }}

    QLabel#logoTitle {{
        font-size: 16px;
        font-weight: 700;
        color: {TEXT};
    }}
    QLabel#logoSub {{
        font-size: 11px;
        color: {TEXT_MUTED};
    }}
    QLabel#logoMark {{
        background: {PRIMARY};
        border-radius: 9px;
        color: white;
        font-size: 16px;
        font-weight: 700;
    }}

    QLabel#navSection {{
        color: {TEXT_FAINT};
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1px;
    }}

    QPushButton#navItem {{
        background: transparent;
        border: none;
        border-radius: {RADIUS_SM}px;
        padding: 9px 12px;
        text-align: left;
        font-size: 14px;
        color: {TEXT};
    }}
    QPushButton#navItem:hover {{
        background: {SURFACE_ALT};
    }}
    QPushButton#navItem:checked {{
        background: {PRIMARY_SOFT};
        color: {PRIMARY_PRESSED};
        font-weight: 600;
    }}

    QLabel#userName {{ font-size: 13px; font-weight: 600; }}
    QLabel#userMeta {{ font-size: 11px; color: {TEXT_MUTED}; }}
    QWidget#userCard {{
        background: {SURFACE_ALT};
        border: 1px solid {BORDER};
        border-radius: {RADIUS}px;
    }}
    QLabel#avatar {{
        background: {TEXT};
        color: white;
        border-radius: 16px;
        font-size: 12px;
        font-weight: 700;
    }}

    /* ---------------- Cards ---------------- */

    QFrame#card {{
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: {RADIUS}px;
    }}
    QFrame#cardSoft {{
        background: {PRIMARY_SOFT};
        border: 1px solid {PRIMARY_SOFT_BORDER};
        border-radius: {RADIUS}px;
    }}

    /* ---------------- Typo helpers ---------------- */

    QLabel#h1 {{ font-size: 26px; font-weight: 700; }}
    QLabel#h2 {{ font-size: 18px; font-weight: 700; }}
    QLabel#eyebrow {{
        font-size: 11px; font-weight: 700; letter-spacing: 1px; color: {TEXT_MUTED};
    }}
    QLabel#muted {{ color: {TEXT_MUTED}; font-size: 13px; }}
    QLabel#statValue {{ font-size: 28px; font-weight: 700; }}
    QLabel#statLabel {{ color: {TEXT_MUTED}; font-size: 13px; }}
    QLabel#statHint {{ color: {TEXT_FAINT}; font-size: 12px; }}

    /* ---------------- Buttons ---------------- */

    QPushButton#primary {{
        background: {PRIMARY};
        color: white;
        border: none;
        border-radius: {RADIUS_SM}px;
        padding: 10px 18px;
        font-size: 14px;
        font-weight: 600;
    }}
    QPushButton#primary:hover {{ background: {PRIMARY_HOVER}; }}
    QPushButton#primary:pressed {{ background: {PRIMARY_PRESSED}; }}
    QPushButton#primary:disabled {{ background: {BORDER_STRONG}; color: {TEXT_FAINT}; }}

    QPushButton#ghost {{
        background: transparent;
        color: {TEXT_MUTED};
        border: none;
        border-radius: {RADIUS_SM}px;
        padding: 10px 16px;
        font-size: 14px;
        font-weight: 600;
    }}
    QPushButton#ghost:hover {{ color: {TEXT}; background: {SURFACE_ALT}; }}

    QPushButton#link {{
        background: transparent; border: none;
        color: {PRIMARY}; font-size: 13px; font-weight: 600;
    }}
    QPushButton#link:hover {{ color: {PRIMARY_HOVER}; }}

    QPushButton#nextRep {{
        background: {PRIMARY};
        color: white;
        border: none;
        border-radius: {RADIUS_SM}px;
        padding: 7px 14px;
        font-size: 12px;
        font-weight: 700;
    }}
    QPushButton#nextRep:hover {{ background: {PRIMARY_HOVER}; }}
    QPushButton#nextRep:pressed {{ background: {PRIMARY_PRESSED}; }}

    QPushButton#repArrow {{
        background: {PRIMARY_SOFT};
        color: {PRIMARY};
        border: none;
        border-radius: 11px;
        font-size: 14px;
        font-weight: 700;
        padding: 0;
    }}
    QPushButton#repArrow:hover {{ background: {PRIMARY}; color: white; }}
    QPushButton#repArrow:pressed {{ background: {PRIMARY_PRESSED}; color: white; }}

    /* ---------------- Chips / pills ---------------- */

    QLabel#chip {{
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: {RADIUS_PILL}px;
        padding: 5px 12px;
        font-size: 12px;
        font-weight: 600;
    }}

    QPushButton#chipBtn {{
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: {RADIUS_PILL}px;
        padding: 6px 14px;
        font-size: 12px;
        font-weight: 600;
        color: {TEXT};
    }}
    QPushButton#chipBtn:hover {{ border-color: {PRIMARY}; color: {PRIMARY}; }}
    QPushButton#chipBtn:checked {{
        background: {PRIMARY_SOFT};
        border-color: {PRIMARY_SOFT_BORDER};
        color: {PRIMARY_PRESSED};
    }}

    QPushButton#segment {{
        background: transparent;
        border: none;
        border-radius: 7px;
        padding: 6px 14px;
        font-size: 13px;
        color: {TEXT_MUTED};
        font-weight: 600;
    }}
    QPushButton#segment:checked {{
        background: {SURFACE};
        color: {TEXT};
    }}
    QWidget#segmentBar {{
        background: {TRACK};
        border-radius: 9px;
    }}

    /* ---------------- Scrollbar ---------------- */

    QScrollArea {{ border: none; background: transparent; }}
    QScrollBar:vertical {{
        background: transparent; width: 10px; margin: 4px 2px 4px 0;
    }}
    QScrollBar::handle:vertical {{
        background: {BORDER_STRONG}; border-radius: 4px; min-height: 36px;
    }}
    QScrollBar::handle:vertical:hover {{ background: {TEXT_FAINT}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
    """
