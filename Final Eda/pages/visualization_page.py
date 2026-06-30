"""
EDA Automation - Visualization Page
======================================
Renders all chart types from visualization.py.

Changes vs original:
  • Heatmap / Correlation Matrix  – optionally filter to a user-selected
    subset of columns (multi-select list).
  • Two-column plots (Scatter, Line, Box-Group, Violin-Group) now expose
    both an X-column AND a Y-column selector in the UI.
  • All single-column selectors are unchanged.
"""

from __future__ import annotations

import tkinter as tk
import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd
import threading

from theme import Theme
from widgets import SectionHeader, Toast
import visualization as viz


# ─────────────────────────────────────────────────────────────────────────────
# Chart catalogue
# ─────────────────────────────────────────────────────────────────────────────

# Each entry:
#   (display_name, requires, description)
#   requires: "single" | "dual" | "multi" | "none"
#     single – one column selector (numeric)
#     dual   – X + Y column selectors
#     multi  – column multi-select (heatmap family)
#     none   – uses entire dataframe (pair plot)

_CHARTS = [
    # Distribution
    ("Histogram",          "single", "Distribution of a numeric column."),
    ("Distribution Plot",  "single", "Histogram + KDE overlay."),
    ("KDE Plot",           "single", "Smooth kernel density estimate."),
    ("Box Plot",           "single", "Median, quartiles, and outliers."),
    ("Violin Plot",        "single", "Distribution shape + density."),
    # Categorical
    ("Bar Chart",          "single", "Frequency of each category."),
    ("Pie Chart",          "single", "Proportional breakdown by category."),
    # Two-column relationship
    ("Scatter Plot",       "dual",   "Relationship between two numeric columns."),
    ("Line Chart",         "dual",   "Y over X — ordered by X column."),
    # Multi-column / whole-df
    ("Heatmap",            "multi",  "Correlation heatmap for selected numeric columns."),
    ("Correlation Matrix", "multi",  "Lower-triangular correlation matrix."),
    ("Pair Plot",          "none",   "Pairwise scatter grid (all numeric columns)."),
]

_CHART_NAMES = [c[0] for c in _CHARTS]
_CHART_META  = {c[0]: (c[1], c[2]) for c in _CHARTS}


# ─────────────────────────────────────────────────────────────────────────────
# Scrollable column multi-select widget
# ─────────────────────────────────────────────────────────────────────────────

class _ColumnMultiSelect(ctk.CTkFrame):
    """Checkbox list for picking a subset of columns."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color=Theme.TABLE_BG,
                         corner_radius=8,
                         border_width=1, border_color=Theme.CARD_BORDER,
                         **kwargs)
        self._vars: dict[str, tk.BooleanVar] = {}
        self._inner = ctk.CTkScrollableFrame(self, fg_color="transparent", height=130)
        self._inner.pack(fill="both", expand=True, padx=4, pady=4)

    def set_columns(self, columns: list[str]):
        for w in self._inner.winfo_children():
            w.destroy()
        self._vars.clear()
        for col in columns:
            var = tk.BooleanVar(value=True)
            self._vars[col] = var
            ctk.CTkCheckBox(
                self._inner, text=col, variable=var,
                font=Theme.FONT_SMALL,
                text_color=Theme.TEXT_PRIMARY,
                fg_color=Theme.ACCENT,
                hover_color=Theme.ACCENT_LIGHT,
                checkmark_color="#FFFFFF",
            ).pack(anchor="w", pady=1)

    def get_selected(self) -> list[str]:
        return [col for col, var in self._vars.items() if var.get()]

    def select_all(self):
        for var in self._vars.values():
            var.set(True)

    def deselect_all(self):
        for var in self._vars.values():
            var.set(False)


# ─────────────────────────────────────────────────────────────────────────────
# Visualization Page
# ─────────────────────────────────────────────────────────────────────────────

class VisualizationPage(ctk.CTkFrame):

    def __init__(self, parent, app):
        super().__init__(parent, fg_color=Theme.BG_DARK, corner_radius=0)
        self.app = app
        self._all_columns:     list[str] = []
        self._numeric_columns: list[str] = []
        self._cat_columns:     list[str] = []
        self._canvas_widget = None
        self._current_fig   = None
        self._build()

    # ─────────────────────────────────────────────────────────────────────────
    # Layout
    # ─────────────────────────────────────────────────────────────────────────

    def _build(self):
        self.columnconfigure(0, weight=0, minsize=310)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._build_controls()
        self._build_canvas_area()

    # ── Left controls panel ───────────────────────────────────────────────────

    def _build_controls(self):
        ctrl = ctk.CTkScrollableFrame(
            self,
            fg_color=Theme.SIDEBAR_BG,
            corner_radius=0,
            border_width=1,
            border_color=Theme.CARD_BORDER,
            width=310,
        )
        ctrl.grid(row=0, column=0, sticky="nsew")
        ctrl.columnconfigure(0, weight=1)

        # Heading
        SectionHeader(ctrl, title="📊  Visualization",
                      subtitle="Choose a chart and configure options.").grid(
            row=0, column=0, sticky="ew", padx=16, pady=(16, 12))

        # ── Chart type selector ───────────────────────────────────────────────
        ctk.CTkLabel(ctrl, text="Chart Type", font=Theme.FONT_BODY,
                     text_color=Theme.TEXT_SECONDARY).grid(
            row=1, column=0, sticky="w", padx=16)

        self._chart_var = tk.StringVar(value=_CHART_NAMES[0])
        self._chart_var.trace_add("write", self._on_chart_change)

        self._chart_menu = ctk.CTkOptionMenu(
            ctrl,
            variable=self._chart_var,
            values=_CHART_NAMES,
            command=self._on_chart_change,
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        )
        self._chart_menu.grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 12))

        self._chart_desc = ctk.CTkLabel(
            ctrl, text="", font=Theme.FONT_SMALL,
            text_color=Theme.TEXT_SECONDARY, wraplength=270, justify="left")
        self._chart_desc.grid(row=3, column=0, sticky="w", padx=16, pady=(0, 8))

        # Divider
        ctk.CTkFrame(ctrl, height=1, fg_color=Theme.CARD_BORDER).grid(
            row=4, column=0, sticky="ew", padx=12, pady=4)

        # ── Single column selector ────────────────────────────────────────────
        self._single_frame = ctk.CTkFrame(ctrl, fg_color="transparent")
        self._single_frame.grid(row=5, column=0, sticky="ew", padx=16, pady=4)
        self._single_frame.columnconfigure(0, weight=1)

        ctk.CTkLabel(self._single_frame, text="Column",
                     font=Theme.FONT_BODY, text_color=Theme.TEXT_SECONDARY).grid(
            row=0, column=0, sticky="w")

        self._col_var = tk.StringVar()
        self._col_menu = ctk.CTkOptionMenu(
            self._single_frame,
            variable=self._col_var,
            values=["— load dataset —"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        )
        self._col_menu.grid(row=1, column=0, sticky="ew", pady=(2, 0))

        # ── Dual column selectors (X + Y) ─────────────────────────────────────
        self._dual_frame = ctk.CTkFrame(ctrl, fg_color="transparent")
        self._dual_frame.grid(row=6, column=0, sticky="ew", padx=16, pady=4)
        self._dual_frame.columnconfigure(0, weight=1)

        ctk.CTkLabel(self._dual_frame, text="X Column (horizontal axis)",
                     font=Theme.FONT_BODY, text_color=Theme.TEXT_SECONDARY).grid(
            row=0, column=0, sticky="w")

        self._x_col_var = tk.StringVar()
        self._x_col_menu = ctk.CTkOptionMenu(
            self._dual_frame,
            variable=self._x_col_var,
            values=["— load dataset —"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        )
        self._x_col_menu.grid(row=1, column=0, sticky="ew", pady=(2, 8))

        ctk.CTkLabel(self._dual_frame, text="Y Column (vertical axis)",
                     font=Theme.FONT_BODY, text_color=Theme.TEXT_SECONDARY).grid(
            row=2, column=0, sticky="w")

        self._y_col_var = tk.StringVar()
        self._y_col_menu = ctk.CTkOptionMenu(
            self._dual_frame,
            variable=self._y_col_var,
            values=["— load dataset —"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        )
        self._y_col_menu.grid(row=3, column=0, sticky="ew", pady=(2, 0))

        # ── Multi-column selector (heatmap / corr) ────────────────────────────
        self._multi_frame = ctk.CTkFrame(ctrl, fg_color="transparent")
        self._multi_frame.grid(row=7, column=0, sticky="ew", padx=16, pady=4)
        self._multi_frame.columnconfigure(0, weight=1)

        multi_header = ctk.CTkFrame(self._multi_frame, fg_color="transparent")
        multi_header.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(multi_header, text="Select Columns",
                     font=Theme.FONT_BODY, text_color=Theme.TEXT_SECONDARY).pack(side="left")
        ctk.CTkButton(multi_header, text="All", width=40, height=24,
                      command=lambda: self._multi_select.select_all(),
                      **Theme.BTN_SECONDARY).pack(side="right", padx=(4, 0))
        ctk.CTkButton(multi_header, text="None", width=44, height=24,
                      command=lambda: self._multi_select.deselect_all(),
                      **Theme.BTN_SECONDARY).pack(side="right")

        self._multi_select = _ColumnMultiSelect(self._multi_frame)
        self._multi_select.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        ctk.CTkLabel(self._multi_frame,
                     text="Needs ≥ 2 numeric columns selected.",
                     font=Theme.FONT_SMALL, text_color=Theme.TEXT_SECONDARY).grid(
            row=2, column=0, sticky="w", pady=(2, 0))

        # ── Correlation method (for heatmap/matrix) ───────────────────────────
        self._corr_frame = ctk.CTkFrame(ctrl, fg_color="transparent")
        self._corr_frame.grid(row=8, column=0, sticky="ew", padx=16, pady=4)
        self._corr_frame.columnconfigure(0, weight=1)

        ctk.CTkLabel(self._corr_frame, text="Correlation Method",
                     font=Theme.FONT_BODY, text_color=Theme.TEXT_SECONDARY).grid(
            row=0, column=0, sticky="w")

        self._corr_var = tk.StringVar(value="pearson")
        ctk.CTkOptionMenu(
            self._corr_frame,
            variable=self._corr_var,
            values=["pearson", "spearman", "kendall"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        ).grid(row=1, column=0, sticky="ew", pady=(2, 0))

        # Divider
        ctk.CTkFrame(ctrl, height=1, fg_color=Theme.CARD_BORDER).grid(
            row=9, column=0, sticky="ew", padx=12, pady=8)

        # ── Generate button ───────────────────────────────────────────────────
        self._gen_btn = ctk.CTkButton(
            ctrl,
            text="📈  Generate Chart",
            command=self._generate,
            **Theme.BTN_PRIMARY,
            height=42,
        )
        self._gen_btn.grid(row=10, column=0, sticky="ew", padx=16, pady=(0, 8))

        self._status_lbl = ctk.CTkLabel(
            ctrl, text="",
            font=Theme.FONT_SMALL, text_color=Theme.TEXT_SECONDARY)
        self._status_lbl.grid(row=11, column=0, sticky="w", padx=16)

        # Set initial visibility
        self._on_chart_change(self._chart_var.get())

    # ── Right canvas area ─────────────────────────────────────────────────────

    def _build_canvas_area(self):
        right = ctk.CTkFrame(self, fg_color=Theme.BG_DARK, corner_radius=0)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        # Toolbar
        toolbar = ctk.CTkFrame(right, fg_color=Theme.HEADER_BG,
                                corner_radius=0,
                                border_width=1, border_color=Theme.CARD_BORDER,
                                height=44)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.grid_propagate(False)

        self._chart_title_var = tk.StringVar(value="No chart generated yet")
        ctk.CTkLabel(toolbar, textvariable=self._chart_title_var,
                     font=Theme.FONT_BODY, text_color=Theme.TEXT_PRIMARY).pack(
            side="left", padx=16, pady=10)

        # Canvas container
        self._canvas_frame = ctk.CTkFrame(right, fg_color=Theme.CARD_BG,
                                           corner_radius=0)
        self._canvas_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=12)
        self._canvas_frame.rowconfigure(0, weight=1)
        self._canvas_frame.columnconfigure(0, weight=1)

        self._placeholder = ctk.CTkLabel(
            self._canvas_frame,
            text="📈\n\nSelect a chart type and click\n'Generate Chart' to visualize your data.",
            font=Theme.FONT_SUBHEAD,
            text_color=Theme.TEXT_SECONDARY,
        )
        self._placeholder.grid(row=0, column=0)

    # ─────────────────────────────────────────────────────────────────────────
    # Column refresh (called by app after dataset load)
    # ─────────────────────────────────────────────────────────────────────────

    def refresh_columns(self, df: pd.DataFrame):
        self._all_columns     = df.columns.tolist()
        self._numeric_columns = df.select_dtypes(include="number").columns.tolist()
        self._cat_columns     = df.select_dtypes(exclude="number").columns.tolist()

        all_opts  = self._all_columns     or ["— no columns —"]
        num_opts  = self._numeric_columns or ["— no numeric —"]

        # Single column menu (defaults to numeric; categorical charts swap it below)
        self._col_menu.configure(values=all_opts)
        self._col_var.set(all_opts[0])

        # Dual menus – both default to numeric
        self._x_col_menu.configure(values=num_opts)
        self._x_col_var.set(num_opts[0])
        self._y_col_menu.configure(values=num_opts)
        if len(num_opts) > 1:
            self._y_col_var.set(num_opts[1])
        else:
            self._y_col_var.set(num_opts[0])

        # Multi-select (numeric only)
        self._multi_select.set_columns(self._numeric_columns)

        self._on_chart_change(self._chart_var.get())

    # ─────────────────────────────────────────────────────────────────────────
    # Chart-type change – update control visibility
    # ─────────────────────────────────────────────────────────────────────────

    def _on_chart_change(self, value, *_):
        chart = self._chart_var.get()
        req, desc = _CHART_META.get(chart, ("single", ""))
        self._chart_desc.configure(text=desc)

        self._single_frame.grid_remove()
        self._dual_frame.grid_remove()
        self._multi_frame.grid_remove()
        self._corr_frame.grid_remove()

        if req == "single":
            # For categorical charts, show all columns; for numeric, numeric only
            cat_charts = {"Bar Chart", "Pie Chart"}
            if chart in cat_charts:
                opts = self._all_columns or ["— load dataset —"]
            else:
                opts = self._numeric_columns or ["— load dataset —"]
            self._col_menu.configure(values=opts)
            if opts:
                self._col_var.set(opts[0])
            self._single_frame.grid()

        elif req == "dual":
            # Scatter always numeric×numeric; Line allows any X
            num_opts = self._numeric_columns or ["— load dataset —"]
            all_opts = self._all_columns     or ["— load dataset —"]
            if chart == "Line Chart":
                self._x_col_menu.configure(values=all_opts)
                self._x_col_var.set(all_opts[0] if all_opts else "")
            else:
                self._x_col_menu.configure(values=num_opts)
                self._x_col_var.set(num_opts[0] if num_opts else "")
            self._y_col_menu.configure(values=num_opts)
            self._y_col_var.set(num_opts[1] if len(num_opts) > 1 else (num_opts[0] if num_opts else ""))
            self._dual_frame.grid()

        elif req == "multi":
            self._multi_frame.grid()
            self._corr_frame.grid()

        # "none" → no selector shown (pair plot uses all numeric)

    # ─────────────────────────────────────────────────────────────────────────
    # Generate chart
    # ─────────────────────────────────────────────────────────────────────────

    def _generate(self):
        if self.app.df is None:
            Toast.show(self.app, "Please load a dataset first.", kind="warning")
            return

        self._gen_btn.configure(state="disabled", text="⏳ Generating…")
        self._status_lbl.configure(text="")

        chart = self._chart_var.get()
        df    = self.app.df

        # Pair Plot uses seaborn's sns.pairplot(), which internally touches
        # pyplot/Tk state and is NOT safe to build on a background thread.
        # Run it synchronously on the main thread instead.
        if chart == "Pair Plot":
            try:
                fig = self._make_figure(chart, df)
                self._show_figure(fig, chart)
            except viz.VisualizationError as exc:
                self._chart_error(str(exc))
            except Exception as exc:
                self._chart_error(str(exc))
            return

        def worker():
            try:
                fig = self._make_figure(chart, df)
                self.after(0, lambda: self._show_figure(fig, chart))
            except viz.VisualizationError as exc:
                self.after(0, lambda e=exc: self._chart_error(str(e)))
            except Exception as exc:
                self.after(0, lambda e=exc: self._chart_error(str(e)))

        threading.Thread(target=worker, daemon=True).start()

    def _make_figure(self, chart: str, df: pd.DataFrame) -> Figure:
        req = _CHART_META[chart][0]

        if req == "single":
            col = self._col_var.get()
            if chart == "Histogram":         return viz.histogram(df, col)
            if chart == "Distribution Plot": return viz.distribution_plot(df, col)
            if chart == "KDE Plot":          return viz.kde_plot(df, col)
            if chart == "Box Plot":          return viz.box_plot(df, col)
            if chart == "Violin Plot":       return viz.violin_plot(df, col)
            if chart == "Bar Chart":         return viz.bar_chart(df, col)
            if chart == "Pie Chart":         return viz.pie_chart(df, col)

        elif req == "dual":
            x = self._x_col_var.get()
            y = self._y_col_var.get()
            if chart == "Scatter Plot": return viz.scatter_plot(df, x, y)
            if chart == "Line Chart":   return viz.line_chart(df, x, y)

        elif req == "multi":
            selected = self._multi_select.get_selected()
            method   = self._corr_var.get()
            if chart == "Heatmap":
                return viz.heatmap(df, columns=selected if selected else None, method=method)
            if chart == "Correlation Matrix":
                # Pass selected columns if any, else all
                sub = df[selected] if selected else df
                return viz.correlation_matrix(sub, method=method)

        elif req == "none":
            return viz.pair_plot(df)

        raise viz.VisualizationError(f"Unknown chart: {chart}")

    def _show_figure(self, fig: Figure, chart: str):
        # Clear old canvas
        if self._canvas_widget is not None:
            self._canvas_widget.get_tk_widget().destroy()
            self._canvas_widget = None
        if self._current_fig is not None:
            self._current_fig.clf()

        self._placeholder.grid_remove()

        canvas = FigureCanvasTkAgg(fig, master=self._canvas_frame)
        canvas.draw()
        widget = canvas.get_tk_widget()
        widget.configure(bg=Theme.CARD_BG)
        widget.grid(row=0, column=0, sticky="nsew")

        self._canvas_widget = canvas
        self._current_fig   = fig
        self._chart_title_var.set(chart)
        self._gen_btn.configure(state="normal", text="📈  Generate Chart")
        self._status_lbl.configure(text="Chart generated.", text_color=Theme.SUCCESS)

    def _chart_error(self, message: str):
        self._gen_btn.configure(state="normal", text="📈  Generate Chart")
        self._status_lbl.configure(text=f"Error: {message}", text_color=Theme.ERROR)
        Toast.show(self.app, message, kind="error")
