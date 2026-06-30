"""
EDA Automation - About Page
=============================
Project information, team credits, and tech stack overview.
"""

import customtkinter as ctk
from theme import Theme
from widgets import SectionHeader


class AboutPage(ctk.CTkFrame):

    def __init__(self, parent, app):
        super().__init__(parent, fg_color=Theme.BG_DARK, corner_radius=0)
        self.app = app
        self._build()

    def _build(self):
        outer = ctk.CTkScrollableFrame(self, fg_color=Theme.BG_DARK)
        outer.pack(fill="both", expand=True, padx=20, pady=20)
        outer.columnconfigure(0, weight=1)

        SectionHeader(
            outer,
            title="ℹ  About",
            subtitle="EDA Automation — Final Year College Project",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 20))

        # ── Project card ──────────────────────────────────────────────────────
        proj = self._card(outer, row=1, title="Project Overview")
        self._para(proj, row=1,
                   text=(
                       "EDA Automation is a desktop application that streamlines "
                       "Exploratory Data Analysis on tabular datasets. It provides "
                       "automated and manual data preprocessing, rich visualizations, "
                       "column comparison tools, and exportable reports — all within "
                       "a modern dark-themed interface built with CustomTkinter."
                   ))

        # ── Tech stack card ───────────────────────────────────────────────────
        tech = self._card(outer, row=2, title="Technology Stack")
        stack = [
            ("Python 3.10+",      "Core language"),
            ("CustomTkinter",     "Modern dark-themed GUI framework"),
            ("Pandas",            "Data loading, transformation, and analysis"),
            ("NumPy",             "Numerical operations and array handling"),
            ("Matplotlib",        "Chart rendering backend"),
            ("Seaborn",           "Statistical visualization library"),
            ("scikit-learn",      "Feature scaling and encoding utilities"),
            ("openpyxl",          "Excel file read/write support"),
        ]
        for i, (lib, desc) in enumerate(stack):
            row_f = ctk.CTkFrame(tech, fg_color="transparent")
            row_f.grid(row=i + 1, column=0, sticky="ew", padx=20, pady=3)
            ctk.CTkLabel(row_f, text=f"• {lib}", font=("Segoe UI", 11, "bold"),
                         text_color=Theme.ACCENT, width=160, anchor="w").pack(side="left")
            ctk.CTkLabel(row_f, text=desc, font=Theme.FONT_BODY,
                         text_color=Theme.TEXT_SECONDARY).pack(side="left")

        # Padding at bottom
        ctk.CTkFrame(tech, fg_color="transparent", height=12).grid(
            row=len(stack) + 1, column=0)

        # ── Modules card ──────────────────────────────────────────────────────
        mods = self._card(outer, row=3, title="Module Architecture")
        modules = [
            ("main.py",              "Application entry point"),
            ("ui.py",                "Root window, sidebar, navigation"),
            ("theme.py",             "Centralized colour palette and fonts"),
            ("widgets.py",           "Reusable UI components (cards, tables, toasts)"),
            ("preprocessing.py",     "All data cleaning and transformation logic"),
            ("visualization.py",     "Chart generation (returns Matplotlib figures)"),
            ("comparison.py",        "Column comparison utilities"),
            ("report.py",            "PDF / Excel report generation (placeholder)"),
            ("pages/dashboard_page.py",      "Dataset overview and stat cards"),
            ("pages/upload_page.py",         "File upload and preview"),
            ("pages/preprocessing_page.py",  "AI + Manual preprocessing UI"),
            ("pages/visualization_page.py",  "Chart selector and canvas"),
            ("pages/comparison_page.py",     "Column comparison and GroupBy"),
            ("pages/reports_page.py",        "Report export UI"),
            ("pages/about_page.py",          "This page"),
        ]
        for i, (mod, desc) in enumerate(modules):
            row_f = ctk.CTkFrame(mods, fg_color="transparent")
            row_f.grid(row=i + 1, column=0, sticky="ew", padx=20, pady=2)
            ctk.CTkLabel(row_f, text=mod, font=Theme.FONT_MONO,
                         text_color=Theme.ACCENT, width=270, anchor="w").pack(side="left")
            ctk.CTkLabel(row_f, text=desc, font=Theme.FONT_SMALL,
                         text_color=Theme.TEXT_SECONDARY).pack(side="left")

        ctk.CTkFrame(mods, fg_color="transparent", height=12).grid(
            row=len(modules) + 1, column=0)

        # ── Version card ──────────────────────────────────────────────────────
        ver = self._card(outer, row=4, title="Version Info")
        self._para(ver, row=1, text="Version  :  1.0.0\nStatus   :  Final Year Project")

    # ── helpers ───────────────────────────────────────────────────────────────

    def _card(self, parent, row: int, title: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            parent, fg_color=Theme.CARD_BG,
            corner_radius=Theme.CARD_RADIUS,
            border_width=1, border_color=Theme.CARD_BORDER,
        )
        card.grid(row=row, column=0, sticky="ew", pady=(0, 12))
        card.columnconfigure(0, weight=1)
        ctk.CTkLabel(card, text=title, font=Theme.FONT_SUBHEAD,
                     text_color=Theme.TEXT_PRIMARY).grid(
            row=0, column=0, sticky="w", padx=20, pady=(14, 6))
        ctk.CTkFrame(card, height=1, fg_color=Theme.CARD_BORDER).grid(
            row=0, column=0, sticky="ew", padx=12, pady=(42, 0))
        return card

    def _para(self, card, row: int, text: str):
        ctk.CTkLabel(
            card, text=text,
            font=Theme.FONT_BODY, text_color=Theme.TEXT_SECONDARY,
            wraplength=620, justify="left",
        ).grid(row=row, column=0, sticky="w", padx=20, pady=(8, 16))
