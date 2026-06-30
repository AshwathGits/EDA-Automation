"""
EDA Automation - Main UI Application
======================================
EDAApplication is the root CustomTkinter window.

Architecture:
  - Left sidebar with icon + label navigation items
  - Top header bar with dataset status
  - Right main content area (switches pages via frame stacking)
  - Global app.df holds the active Pandas DataFrame
  - app.on_dataset_loaded() broadcasts refresh to all pages

No preprocessing, visualization, or comparison logic is here.
Those calls live exclusively in their respective page modules.
"""

import sys
import os
import tkinter as tk
import customtkinter as ctk

# Add project root to path so all modules are importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from theme import Theme
from widgets import Toast

# Page imports
from pages.dashboard_page     import DashboardPage
from pages.upload_page         import UploadPage
from pages.preprocessing_page  import PreprocessingPage
from pages.visualization_page  import VisualizationPage
from pages.comparison_page     import ComparisonPage
from pages.reports_page        import ReportsPage
from pages.about_page          import AboutPage


# ── CustomTkinter global config ───────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


class EDAApplication(ctk.CTk):
    """
    Root application window.

    Responsible for:
      - Creating and laying out the sidebar, header, and content area
      - Instantiating all page frames
      - Handling navigation (show / hide page frames)
      - Storing the global DataFrame (self.df)
      - Broadcasting dataset changes to all pages
    """

    # Sidebar navigation items: (display_label, icon, page_key)
    _NAV_ITEMS = [
        ("Dashboard",           "🏠", "dashboard"),
        ("Upload Dataset",      "📂", "upload"),
        ("Data Preprocessing",  "🧹", "preprocessing"),
        ("Visualization",       "📊", "visualization"),
        ("Comparison & Analysis","📈","comparison"),
        ("Reports",             "📄", "reports"),
        ("About",               "ℹ",  "about"),
    ]

    def __init__(self):
        super().__init__()

        # ── Global state ──────────────────────────────────────────────────────
        self.df = None                  # Active Pandas DataFrame
        self._active_page: str = ""     # Currently visible page key
        self._pages: dict = {}          # page_key → page Frame
        self._nav_buttons: dict = {}    # page_key → sidebar button

        # ── Window setup ──────────────────────────────────────────────────────
        self.title("EDA Automation — Exploratory Data Analysis Platform")
        self.geometry("1280x800")
        self.minsize(960, 640)
        self.configure(fg_color=Theme.BG_DARK)

        # Window icon (graceful skip if assets missing)
        try:
            self.iconbitmap(os.path.join(os.path.dirname(__file__),
                                         "assets", "icon.ico"))
        except Exception:
            pass

        self._build_layout()
        self._build_sidebar()
        self._build_header()
        self._build_content()
        self._navigate("dashboard")

    # ── Layout skeleton ───────────────────────────────────────────────────────

    def _build_layout(self):
        """
        Three regions:
          col 0 (fixed 220 px) – sidebar
          col 1 (fill)         – main area
            row 0 (fixed 56 px) – header
            row 1 (fill)        – page content
        """
        self.columnconfigure(0, weight=0, minsize=Theme.SIDEBAR_WIDTH)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

    # ── Sidebar ───────────────────────────────────────────────────────────────

    def _build_sidebar(self):
        self._sidebar = ctk.CTkFrame(
            self,
            fg_color=Theme.SIDEBAR_BG,
            corner_radius=0,
            border_width=1,
            border_color=Theme.CARD_BORDER,
            width=Theme.SIDEBAR_WIDTH,
        )
        self._sidebar.grid(row=0, column=0, sticky="nsew")
        self._sidebar.grid_propagate(False)

        # ── Logo / brand ──────────────────────────────────────────────────────
        brand = ctk.CTkFrame(self._sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=18, pady=(24, 4))

        ctk.CTkLabel(
            brand, text="⚡",
            font=("Segoe UI Emoji", 24),
            text_color=Theme.ACCENT,
        ).pack(side="left")

        brand_txt = ctk.CTkFrame(brand, fg_color="transparent")
        brand_txt.pack(side="left", padx=8)

        ctk.CTkLabel(
            brand_txt, text="EDA",
            font=("Segoe UI", 16, "bold"),
            text_color=Theme.TEXT_PRIMARY,
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_txt, text="AUTOMATION",
            font=("Segoe UI", 8, "bold"),
            text_color=Theme.ACCENT,
        ).pack(anchor="w")

        # Divider
        ctk.CTkFrame(
            self._sidebar, height=1, fg_color=Theme.CARD_BORDER
        ).pack(fill="x", padx=12, pady=16)

        # ── Nav items ─────────────────────────────────────────────────────────
        ctk.CTkLabel(
            self._sidebar, text="NAVIGATION",
            font=("Segoe UI", 8, "bold"),
            text_color=Theme.TEXT_SECONDARY,
        ).pack(anchor="w", padx=20, pady=(0, 6))

        for label, icon, key in self._NAV_ITEMS:
            btn = ctk.CTkButton(
                self._sidebar,
                text=f"  {icon}   {label}",
                command=lambda k=key: self._navigate(k),
                fg_color="transparent",
                hover_color=Theme.SIDEBAR_HOVER,
                text_color=Theme.TEXT_SECONDARY,
                anchor="w",
                height=40,
                corner_radius=8,
                font=Theme.FONT_SIDEBAR,
            )
            btn.pack(fill="x", padx=10, pady=1)
            self._nav_buttons[key] = btn

        # ── Bottom section ────────────────────────────────────────────────────
        bottom = ctk.CTkFrame(self._sidebar, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=10, pady=16)

        ctk.CTkFrame(bottom, height=1, fg_color=Theme.CARD_BORDER).pack(fill="x", pady=(0, 12))

        self._dataset_indicator = ctk.CTkLabel(
            bottom,
            text="No dataset",
            font=Theme.FONT_SIDEBAR_SM,
            text_color=Theme.TEXT_SECONDARY,
        )
        self._dataset_indicator.pack(anchor="w", padx=10)

        ctk.CTkLabel(
            bottom,
            text="Final Year Project  v1.0",
            font=("Segoe UI", 8),
            text_color=Theme.SIDEBAR_SEL,
        ).pack(anchor="w", padx=10, pady=(6, 0))

    # ── Header ────────────────────────────────────────────────────────────────

    def _build_header(self):
        self._header = ctk.CTkFrame(
            self,
            fg_color=Theme.HEADER_BG,
            corner_radius=0,
            border_width=1,
            border_color=Theme.CARD_BORDER,
            height=Theme.HEADER_HEIGHT,
        )
        self._header.grid(row=0, column=1, sticky="new")
        self._header.grid_propagate(False)

        # Page title (left)
        self._page_title_var = tk.StringVar(value="Dashboard")
        self._page_title_lbl = ctk.CTkLabel(
            self._header,
            textvariable=self._page_title_var,
            font=Theme.FONT_SUBHEAD,
            text_color=Theme.TEXT_PRIMARY,
        )
        self._page_title_lbl.pack(side="left", padx=20, pady=14)

        # Right-hand status area
        right = ctk.CTkFrame(self._header, fg_color="transparent")
        right.pack(side="right", padx=16)

        self._df_status_var = tk.StringVar(value="No dataset loaded")
        ctk.CTkLabel(
            right,
            textvariable=self._df_status_var,
            font=Theme.FONT_SMALL,
            text_color=Theme.TEXT_SECONDARY,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkLabel(
            right,
            text="🗄",
            font=("Segoe UI Emoji", 14),
            text_color=Theme.TEXT_SECONDARY,
        ).pack(side="right")

    # ── Content area ──────────────────────────────────────────────────────────

    def _build_content(self):
        self._content = ctk.CTkFrame(
            self,
            fg_color=Theme.BG_DARK,
            corner_radius=0,
        )
        self._content.grid(row=0, column=1, sticky="nsew",
                           pady=(Theme.HEADER_HEIGHT, 0))
        self._content.rowconfigure(0, weight=1)
        self._content.columnconfigure(0, weight=1)

        # Instantiate all pages (they stay hidden until navigated to)
        self._pages = {
            "dashboard":    DashboardPage(self._content, self),
            "upload":       UploadPage(self._content, self),
            "preprocessing":PreprocessingPage(self._content, self),
            "visualization":VisualizationPage(self._content, self),
            "comparison":   ComparisonPage(self._content, self),
            "reports":      ReportsPage(self._content, self),
            "about":        AboutPage(self._content, self),
        }

        for page in self._pages.values():
            page.grid(row=0, column=0, sticky="nsew")
            page.grid_remove()

    # ── Navigation ────────────────────────────────────────────────────────────

    def _navigate(self, page_key: str):
        """Switch the visible content page and update sidebar highlights."""
        if self._active_page == page_key:
            return

        # Hide current page
        if self._active_page and self._active_page in self._pages:
            self._pages[self._active_page].grid_remove()

        # Show target page
        self._pages[page_key].grid()
        self._active_page = page_key

        # Update page title in header
        label = next(
            (lbl for lbl, _, k in self._NAV_ITEMS if k == page_key),
            page_key.title()
        )
        self._page_title_var.set(label)

        # Highlight active sidebar button
        for key, btn in self._nav_buttons.items():
            if key == page_key:
                btn.configure(
                    fg_color=Theme.SIDEBAR_SEL,
                    text_color=Theme.ACCENT,
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=Theme.TEXT_SECONDARY,
                )

    # ── Dataset broadcast ─────────────────────────────────────────────────────

    def on_dataset_loaded(self):
        """
        Called whenever self.df is updated.
        Broadcasts the new DataFrame to all pages that need to refresh.
        """
        if self.df is None:
            return

        df = self.df
        rows, cols = df.shape
        missing = int(df.isnull().sum().sum())

        # Header status
        status = f"{rows:,} rows × {cols} cols"
        if missing:
            status += f"  •  {missing:,} missing"
        self._df_status_var.set(status)

        # Sidebar indicator
        self._dataset_indicator.configure(
            text=f"📊  {rows:,} × {cols}",
            text_color=Theme.SUCCESS,
        )

        # ── Refresh each page ─────────────────────────────────────────────────
        self._pages["dashboard"].refresh(df)
        self._pages["preprocessing"].refresh_columns(df)
        self._pages["visualization"].refresh_columns(df)
        self._pages["comparison"].refresh_columns(df)

        # Navigate to dashboard after loading
        if self._active_page == "upload":
            self._navigate("dashboard")
