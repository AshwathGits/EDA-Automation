"""
EDA Automation - Comparison & Analysis Page
============================================
Side-by-side column comparison using box plots, violin plots, and
descriptive statistics. Also supports groupby aggregations.
"""

import tkinter as tk
import customtkinter as ctk
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import threading

from theme import Theme
from widgets import SectionHeader, Toast
import visualization as viz


class ComparisonPage(ctk.CTkFrame):

    def __init__(self, parent, app):
        super().__init__(parent, fg_color=Theme.BG_DARK, corner_radius=0)
        self.app = app
        self._numeric_cols: list[str] = []
        self._all_cols:     list[str] = []
        self._canvas_widget = None
        self._current_fig   = None
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=0, minsize=300)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # ── Controls ──────────────────────────────────────────────────────────
        ctrl = ctk.CTkScrollableFrame(
            self, fg_color=Theme.SIDEBAR_BG, corner_radius=0,
            border_width=1, border_color=Theme.CARD_BORDER, width=300,
        )
        ctrl.grid(row=0, column=0, sticky="nsew")
        ctrl.columnconfigure(0, weight=1)

        SectionHeader(ctrl, title="📈  Comparison & Analysis",
                      subtitle="Compare columns side by side.").grid(
            row=0, column=0, sticky="ew", padx=16, pady=(16, 12))

        # Analysis type
        ctk.CTkLabel(ctrl, text="Analysis Type", font=Theme.FONT_BODY,
                     text_color=Theme.TEXT_SECONDARY).grid(
            row=1, column=0, sticky="w", padx=16)

        self._type_var = tk.StringVar(value="Box Plot Comparison")
        self._type_var.trace_add("write", self._on_type_change)
        ctk.CTkOptionMenu(
            ctrl, variable=self._type_var,
            values=["Box Plot Comparison", "Violin Comparison",
                    "Descriptive Stats", "GroupBy Aggregation"],
            command=self._on_type_change,
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        ).grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 12))

        # Column A
        ctk.CTkLabel(ctrl, text="Column A (numeric)", font=Theme.FONT_BODY,
                     text_color=Theme.TEXT_SECONDARY).grid(
            row=3, column=0, sticky="w", padx=16)
        self._col_a_var = tk.StringVar()
        self._col_a_menu = ctk.CTkOptionMenu(
            ctrl, variable=self._col_a_var,
            values=["— load dataset —"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        )
        self._col_a_menu.grid(row=4, column=0, sticky="ew", padx=16, pady=(4, 8))

        # Column B
        ctk.CTkLabel(ctrl, text="Column B (numeric)", font=Theme.FONT_BODY,
                     text_color=Theme.TEXT_SECONDARY).grid(
            row=5, column=0, sticky="w", padx=16)
        self._col_b_var = tk.StringVar()
        self._col_b_menu = ctk.CTkOptionMenu(
            ctrl, variable=self._col_b_var,
            values=["— load dataset —"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        )
        self._col_b_menu.grid(row=6, column=0, sticky="ew", padx=16, pady=(4, 8))

        # GroupBy controls (hidden by default)
        self._groupby_frame = ctk.CTkFrame(ctrl, fg_color="transparent")
        self._groupby_frame.grid(row=7, column=0, sticky="ew", padx=16)
        self._groupby_frame.columnconfigure(0, weight=1)
        self._groupby_frame.grid_remove()

        ctk.CTkLabel(self._groupby_frame, text="Group By (categorical)",
                     font=Theme.FONT_BODY, text_color=Theme.TEXT_SECONDARY).grid(
            row=0, column=0, sticky="w")
        self._grp_var = tk.StringVar()
        self._grp_menu = ctk.CTkOptionMenu(
            self._groupby_frame, variable=self._grp_var,
            values=["— load dataset —"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        )
        self._grp_menu.grid(row=1, column=0, sticky="ew", pady=(4, 8))

        ctk.CTkLabel(self._groupby_frame, text="Aggregate Column (numeric)",
                     font=Theme.FONT_BODY, text_color=Theme.TEXT_SECONDARY).grid(
            row=2, column=0, sticky="w")
        self._agg_col_var = tk.StringVar()
        self._agg_col_menu = ctk.CTkOptionMenu(
            self._groupby_frame, variable=self._agg_col_var,
            values=["— load dataset —"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        )
        self._agg_col_menu.grid(row=3, column=0, sticky="ew", pady=(4, 8))

        ctk.CTkLabel(self._groupby_frame, text="Aggregation Function",
                     font=Theme.FONT_BODY, text_color=Theme.TEXT_SECONDARY).grid(
            row=4, column=0, sticky="w")
        self._agg_fn_var = tk.StringVar(value="mean")
        ctk.CTkOptionMenu(
            self._groupby_frame, variable=self._agg_fn_var,
            values=["mean", "sum", "count", "median", "min", "max", "std"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        ).grid(row=5, column=0, sticky="ew", pady=(4, 0))

        ctk.CTkFrame(ctrl, height=1, fg_color=Theme.CARD_BORDER).grid(
            row=8, column=0, sticky="ew", padx=12, pady=10)

        self._run_btn = ctk.CTkButton(
            ctrl, text="▶  Run Analysis",
            command=self._run,
            **Theme.BTN_PRIMARY, height=40)
        self._run_btn.grid(row=9, column=0, sticky="ew", padx=16)

        self._status = ctk.CTkLabel(ctrl, text="", font=Theme.FONT_SMALL,
                                     text_color=Theme.TEXT_SECONDARY)
        self._status.grid(row=10, column=0, sticky="w", padx=16, pady=(6, 0))

        # ── Canvas ────────────────────────────────────────────────────────────
        right = ctk.CTkFrame(self, fg_color=Theme.BG_DARK, corner_radius=0)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        hdr = ctk.CTkFrame(right, fg_color=Theme.HEADER_BG, corner_radius=0,
                            border_width=1, border_color=Theme.CARD_BORDER, height=44)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        self._title_var = tk.StringVar(value="No analysis run yet")
        ctk.CTkLabel(hdr, textvariable=self._title_var, font=Theme.FONT_BODY,
                     text_color=Theme.TEXT_PRIMARY).pack(side="left", padx=16, pady=10)

        self._canvas_frame = ctk.CTkFrame(right, fg_color=Theme.CARD_BG, corner_radius=0)
        self._canvas_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=12)
        self._canvas_frame.rowconfigure(0, weight=1)
        self._canvas_frame.columnconfigure(0, weight=1)

        self._placeholder = ctk.CTkLabel(
            self._canvas_frame,
            text="📈\n\nSelect columns and click 'Run Analysis'.",
            font=Theme.FONT_SUBHEAD, text_color=Theme.TEXT_SECONDARY)
        self._placeholder.grid(row=0, column=0)

        # Stats text box (for Descriptive Stats / GroupBy)
        self._stats_box = tk.Text(
            self._canvas_frame,
            bg=Theme.TABLE_BG, fg=Theme.TEXT_PRIMARY,
            font=Theme.FONT_MONO, bd=0, relief="flat",
            padx=14, pady=12, state="disabled",
        )

    def refresh_columns(self, df: pd.DataFrame):
        self._numeric_cols = df.select_dtypes(include="number").columns.tolist()
        self._all_cols     = df.columns.tolist()
        cat_cols           = df.select_dtypes(exclude="number").columns.tolist()

        num_opts = self._numeric_cols or ["— no numeric —"]
        cat_opts = cat_cols           or ["— no categorical —"]
        all_opts = self._all_cols     or ["— no columns —"]

        self._col_a_menu.configure(values=num_opts)
        self._col_a_var.set(num_opts[0])
        self._col_b_menu.configure(values=num_opts)
        self._col_b_var.set(num_opts[1] if len(num_opts) > 1 else num_opts[0])

        self._grp_menu.configure(values=cat_opts)
        self._grp_var.set(cat_opts[0])
        self._agg_col_menu.configure(values=num_opts)
        self._agg_col_var.set(num_opts[0])

    def _on_type_change(self, *_):
        t = self._type_var.get()
        if t == "GroupBy Aggregation":
            self._groupby_frame.grid()
        else:
            self._groupby_frame.grid_remove()

    def _run(self):
        if self.app.df is None:
            Toast.show(self.app, "Please load a dataset first.", kind="warning")
            return

        self._run_btn.configure(state="disabled", text="⏳ Running…")
        df   = self.app.df
        atype = self._type_var.get()

        def worker():
            try:
                if atype in ("Box Plot Comparison", "Violin Comparison"):
                    fig = self._make_comparison_plot(df, atype)
                    self.after(0, lambda: self._show_fig(fig, atype))
                elif atype == "Descriptive Stats":
                    text = self._descriptive_stats(df)
                    self.after(0, lambda: self._show_text(text, atype))
                elif atype == "GroupBy Aggregation":
                    text = self._groupby(df)
                    self.after(0, lambda: self._show_text(text, atype))
            except Exception as exc:
                self.after(0, lambda e=exc: self._error(str(e)))

        threading.Thread(target=worker, daemon=True).start()

    def _make_comparison_plot(self, df: pd.DataFrame, atype: str):
        col_a = self._col_a_var.get()
        col_b = self._col_b_var.get()
        if col_a not in df.columns or col_b not in df.columns:
            raise ValueError("Selected columns not found in dataset.")

        import seaborn as sns
        import numpy as np

        plot_df = df[[col_a, col_b]].dropna()
        melted  = plot_df.melt(var_name="Column", value_name="Value")

        fig = Figure(figsize=(8, 6))
        ax = fig.add_subplot(111)
        if "Box" in atype:
            sns.boxplot(data=melted, x="Column", y="Value", ax=ax,
                        palette=[Theme.ACCENT, Theme.INFO])
        else:
            sns.violinplot(data=melted, x="Column", y="Value", ax=ax,
                           palette=[Theme.ACCENT, Theme.INFO])
        ax.set_title(f"{atype}: {col_a} vs {col_b}")
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return fig

    def _descriptive_stats(self, df: pd.DataFrame) -> str:
        col_a = self._col_a_var.get()
        col_b = self._col_b_var.get()
        lines = []
        for col in [col_a, col_b]:
            if col not in df.columns:
                continue
            s = df[col].dropna()
            lines.append(f"{'─'*40}")
            lines.append(f"  {col}")
            lines.append(f"{'─'*40}")
            lines.append(f"  Count   : {len(s):,}")
            lines.append(f"  Mean    : {s.mean():.4f}")
            lines.append(f"  Median  : {s.median():.4f}")
            lines.append(f"  Std Dev : {s.std():.4f}")
            lines.append(f"  Min     : {s.min()}")
            lines.append(f"  Max     : {s.max()}")
            lines.append(f"  25%     : {s.quantile(0.25):.4f}")
            lines.append(f"  75%     : {s.quantile(0.75):.4f}")
            lines.append(f"  Skew    : {s.skew():.4f}")
            lines.append(f"  Kurt    : {s.kurtosis():.4f}")
            lines.append("")
        return "\n".join(lines)

    def _groupby(self, df: pd.DataFrame) -> str:
        grp_col = self._grp_var.get()
        agg_col = self._agg_col_var.get()
        fn      = self._agg_fn_var.get()
        if grp_col not in df.columns or agg_col not in df.columns:
            raise ValueError("Selected columns not found in dataset.")
        result = df.groupby(grp_col)[agg_col].agg(fn).reset_index()
        result.columns = [grp_col, f"{fn}({agg_col})"]
        return result.to_string(index=False)

    def _show_fig(self, fig, title):
        self._stats_box.grid_remove()
        if self._canvas_widget:
            self._canvas_widget.get_tk_widget().destroy()
            self._canvas_widget = None
        if self._current_fig:
            self._current_fig.clf()
            self._current_fig = None
        self._placeholder.grid_remove()

        canvas = FigureCanvasTkAgg(fig, master=self._canvas_frame)
        canvas.draw()
        w = canvas.get_tk_widget()
        w.configure(bg=Theme.CARD_BG)
        w.grid(row=0, column=0, sticky="nsew")
        self._canvas_widget = canvas
        self._current_fig   = fig
        self._title_var.set(title)
        self._run_btn.configure(state="normal", text="▶  Run Analysis")
        self._status.configure(text="Done.", text_color=Theme.SUCCESS)

    def _show_text(self, text, title):
        if self._canvas_widget:
            self._canvas_widget.get_tk_widget().destroy()
            self._canvas_widget = None
        if self._current_fig:
            self._current_fig.clf()
            self._current_fig = None
        self._placeholder.grid_remove()

        self._stats_box.configure(state="normal")
        self._stats_box.delete("1.0", "end")
        self._stats_box.insert("end", text)
        self._stats_box.configure(state="disabled")
        self._stats_box.grid(row=0, column=0, sticky="nsew")

        self._title_var.set(title)
        self._run_btn.configure(state="normal", text="▶  Run Analysis")
        self._status.configure(text="Done.", text_color=Theme.SUCCESS)

    def _error(self, msg):
        self._run_btn.configure(state="normal", text="▶  Run Analysis")
        self._status.configure(text=f"Error: {msg}", text_color=Theme.ERROR)
        Toast.show(self.app, msg, kind="error")
