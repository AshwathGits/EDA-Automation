"""
EDA Automation - Dashboard Page
=================================
Shows a high-level overview of the loaded dataset:
  - 6 stat cards (rows, cols, missing, duplicates, numeric cols, categorical cols)
  - Column summary table
  - First-rows preview table
"""

import tkinter as tk
import customtkinter as ctk
import pandas as pd

from theme import Theme
from widgets import SectionHeader, StatCard, DataTable


class DashboardPage(ctk.CTkFrame):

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
            title="🏠  Dashboard",
            subtitle="Dataset overview and quick statistics.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 16))

        # ── Stat cards ────────────────────────────────────────────────────────
        cards_frame = ctk.CTkFrame(outer, fg_color="transparent")
        cards_frame.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        for i in range(4):
            cards_frame.columnconfigure(i, weight=1)

        labels = ["Rows", "Columns", "Missing Values", "Duplicates",
                  "Numeric Cols", "Categorical Cols", "Duplicate %", "Accuracy %"]
        card_colors = (Theme.CARD_COLORS * 2)[:len(labels)]
        self._cards = []
        for i, (label, color) in enumerate(zip(labels, card_colors)):
            card = StatCard(cards_frame, label=label, accent_color=color)
            card.grid(row=i // 4, column=i % 4, sticky="ew", padx=4, pady=(0, 8))
            self._cards.append(card)

        # ── No dataset placeholder ────────────────────────────────────────────
        self._placeholder = ctk.CTkLabel(
            outer,
            text="📂\n\nNo dataset loaded.\nGo to Upload Dataset to get started.",
            font=Theme.FONT_SUBHEAD,
            text_color=Theme.TEXT_SECONDARY,
        )
        self._placeholder.grid(row=2, column=0, pady=60)

        # ── Column summary table ──────────────────────────────────────────────
        self._summary_section = ctk.CTkFrame(outer, fg_color="transparent")
        self._summary_section.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        self._summary_section.columnconfigure(0, weight=1)
        self._summary_section.grid_remove()

        SectionHeader(
            self._summary_section,
            title="Column Summary",
            subtitle="dtype, missing count, unique values, and statistics per column.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 8))

        self._summary_table = DataTable(self._summary_section)
        self._summary_table.grid(row=1, column=0, sticky="ew")
        self._summary_table.configure(height=220)

        # ── Preview table ─────────────────────────────────────────────────────
        self._preview_section = ctk.CTkFrame(outer, fg_color="transparent")
        self._preview_section.grid(row=4, column=0, sticky="ew")
        self._preview_section.columnconfigure(0, weight=1)
        self._preview_section.grid_remove()

        SectionHeader(
            self._preview_section,
            title="Data Preview",
            subtitle="First 200 rows of the loaded dataset.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 8))

        self._preview_table = DataTable(self._preview_section)
        self._preview_table.grid(row=1, column=0, sticky="ew")
        self._preview_table.configure(height=280)

    def refresh(self, df: pd.DataFrame):
        """Called by app.on_dataset_loaded()."""
        self._placeholder.grid_remove()
        self._summary_section.grid()
        self._preview_section.grid()

        rows, cols = df.shape
        missing    = int(df.isnull().sum().sum())
        dupes      = int(df.duplicated().sum())
        num_cols   = int(df.select_dtypes(include="number").shape[1])
        cat_cols   = int(df.select_dtypes(exclude="number").shape[1])

        total_cells   = rows * cols if rows and cols else 0
        duplicate_pct = (dupes / rows * 100) if rows else 0.0
        # "Accuracy" here = data completeness: the % of all cells that are
        # non-missing (valid). It's the standard proxy for data quality
        # used when there's no ground-truth label to compare against.
        accuracy_pct  = ((total_cells - missing) / total_cells * 100) if total_cells else 0.0

        values = [
            f"{rows:,}", str(cols), f"{missing:,}", f"{dupes:,}",
            str(num_cols), str(cat_cols),
            f"{duplicate_pct:.1f}%", f"{accuracy_pct:.1f}%",
        ]
        for card, val in zip(self._cards, values):
            card.update_value(val)

        # Column summary
        import numpy as np
        records = []
        for col in df.columns:
            s = df[col]
            miss = int(s.isnull().sum())
            rec = {
                "Column": col,
                "DType": str(s.dtype),
                "Non-Null": rows - miss,
                "Missing": miss,
                "Missing%": f"{miss/rows*100:.1f}%",
                "Unique": int(s.nunique(dropna=True)),
            }
            if pd.api.types.is_numeric_dtype(s):
                rec["Mean"]   = f"{s.mean():.3f}" if not s.dropna().empty else "—"
                rec["Std"]    = f"{s.std():.3f}"  if not s.dropna().empty else "—"
                rec["Min"]    = f"{s.min()}"       if not s.dropna().empty else "—"
                rec["Max"]    = f"{s.max()}"       if not s.dropna().empty else "—"
            else:
                rec["Mean"] = rec["Std"] = rec["Min"] = rec["Max"] = "—"
            records.append(rec)

        summary_df = pd.DataFrame(records)
        self._summary_table.load_dataframe(summary_df, max_rows=500)
        self._preview_table.load_dataframe(df, max_rows=200)
