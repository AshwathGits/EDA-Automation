"""
EDA Automation - Theme Configuration
======================================
Centralized color palette, fonts, and style constants.
All UI components import from here for visual consistency.
"""


class Theme:
    """
    Professional dark-slate theme inspired by analytics platforms.
    Uses a deep navy-to-slate sidebar with electric indigo accents
    and warm off-white content areas.
    """

    # ── Core palette ─────────────────────────────────────────────────────────
    BG_DARK       = "#0F1117"   # App-level background (near-black)
    SIDEBAR_BG    = "#13151E"   # Sidebar base
    SIDEBAR_HOVER = "#1C1F2E"   # Sidebar item hover
    SIDEBAR_SEL   = "#252A3D"   # Selected sidebar item fill
    ACCENT        = "#6C63FF"   # Electric indigo – primary accent
    ACCENT_LIGHT  = "#8B85FF"   # Lighter tint for hover states
    ACCENT_GLOW   = "#3D37B3"   # Deeper shade for pressed states

    HEADER_BG     = "#1A1D2A"   # Top header bar
    CARD_BG       = "#1E2130"   # Stat / content cards
    CARD_BORDER   = "#2A2F45"   # Subtle card border
    TABLE_BG      = "#181B28"   # Treeview / table background
    TABLE_HDR     = "#252A3D"   # Table header row

    # ── Text ─────────────────────────────────────────────────────────────────
    TEXT_PRIMARY   = "#EAEDF8"  # Main body text
    TEXT_SECONDARY = "#8A90AC"  # Muted / sub-label text
    TEXT_ACCENT    = "#6C63FF"  # Accent-coloured text
    TEXT_DARK      = "#0F1117"  # Text on light surfaces (unused here)

    # ── Status colours ───────────────────────────────────────────────────────
    SUCCESS  = "#4ADE80"   # Green
    WARNING  = "#FBBF24"   # Amber
    ERROR    = "#F87171"   # Red
    INFO     = "#38BDF8"   # Sky blue

    # ── Card accent strips (top border colour per card) ──────────────────────
    CARD_COLORS = [
        "#6C63FF",  # indigo  – rows
        "#38BDF8",  # sky     – cols
        "#F87171",  # red     – missing
        "#FBBF24",  # amber   – duplicates
        "#4ADE80",  # green   – numeric
        "#C084FC",  # violet  – categorical
    ]

    # ── Fonts ─────────────────────────────────────────────────────────────────
    FONT_HEADING   = ("Segoe UI", 18, "bold")
    FONT_SUBHEAD   = ("Segoe UI", 13, "bold")
    FONT_BODY      = ("Segoe UI", 11)
    FONT_SMALL     = ("Segoe UI", 9)
    FONT_MONO      = ("Consolas", 10)
    FONT_SIDEBAR   = ("Segoe UI", 12)
    FONT_SIDEBAR_SM= ("Segoe UI", 10)
    FONT_CARD_NUM  = ("Segoe UI", 26, "bold")
    FONT_CARD_LBL  = ("Segoe UI", 10)
    FONT_BADGE     = ("Segoe UI", 9, "bold")

    # ── Sizing ────────────────────────────────────────────────────────────────
    SIDEBAR_WIDTH  = 220
    HEADER_HEIGHT  = 56
    CARD_RADIUS    = 12   # corner radius for CustomTkinter widgets
    BTN_RADIUS     = 8

    # ── Button presets ────────────────────────────────────────────────────────
    BTN_PRIMARY = {
        "fg_color": "#6C63FF",
        "hover_color": "#8B85FF",
        "text_color": "#FFFFFF",
        "corner_radius": 8,
        "font": ("Segoe UI", 11, "bold"),
    }
    BTN_SECONDARY = {
        "fg_color": "#252A3D",
        "hover_color": "#2E3450",
        "text_color": "#EAEDF8",
        "corner_radius": 8,
        "border_width": 1,
        "border_color": "#2A2F45",
        "font": ("Segoe UI", 11),
    }
    BTN_SUCCESS = {
        "fg_color": "#166534",
        "hover_color": "#15803D",
        "text_color": "#FFFFFF",
        "corner_radius": 8,
        "font": ("Segoe UI", 11, "bold"),
    }
    BTN_DANGER = {
        "fg_color": "#7F1D1D",
        "hover_color": "#991B1B",
        "text_color": "#FFFFFF",
        "corner_radius": 8,
        "font": ("Segoe UI", 11, "bold"),
    }
