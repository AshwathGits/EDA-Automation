"""
EDA Automation - Preprocessing Page
=====================================
Provides two preprocessing modes:
  • AI Mode   – Automatically analyses the dataset and applies all
                necessary preprocessing steps with a full audit log.
  • Manual Mode – The original step-by-step manual controls.

The AI mode uses the same preprocessing.py functions; it just decides
which ones to call and in what order based on dataset characteristics.
"""

import tkinter as tk
import customtkinter as ctk
import pandas as pd
import threading

from theme import Theme
from widgets import SectionHeader, StatCard, Toast, DataTable
import preprocessing as pp


# ═══════════════════════════════════════════════════════════════════════════════
# Helper – scrollable log panel
# ═══════════════════════════════════════════════════════════════════════════════

class _LogPanel(ctk.CTkFrame):
    """Scrollable text log for the AI preprocessing audit trail."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color=Theme.TABLE_BG,
                         corner_radius=Theme.CARD_RADIUS,
                         border_width=1, border_color=Theme.CARD_BORDER,
                         **kwargs)
        self._text = tk.Text(
            self,
            bg=Theme.TABLE_BG, fg=Theme.TEXT_PRIMARY,
            font=Theme.FONT_MONO,
            bd=0, relief="flat",
            wrap="word",
            state="disabled",
            padx=12, pady=10,
        )
        vsb = ctk.CTkScrollbar(self, command=self._text.yview)
        self._text.configure(yscrollcommand=vsb.set)

        self._text.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # Tag colours
        self._text.tag_configure("head",  foreground=Theme.ACCENT,    font=("Consolas", 10, "bold"))
        self._text.tag_configure("ok",    foreground=Theme.SUCCESS)
        self._text.tag_configure("warn",  foreground=Theme.WARNING)
        self._text.tag_configure("skip",  foreground=Theme.TEXT_SECONDARY)
        self._text.tag_configure("error", foreground=Theme.ERROR)

    def clear(self):
        self._text.configure(state="normal")
        self._text.delete("1.0", "end")
        self._text.configure(state="disabled")

    def append(self, line: str, tag: str = ""):
        self._text.configure(state="normal")
        self._text.insert("end", line + "\n", tag or ())
        self._text.see("end")
        self._text.configure(state="disabled")


# ═══════════════════════════════════════════════════════════════════════════════
# Main Page
# ═══════════════════════════════════════════════════════════════════════════════

class PreprocessingPage(ctk.CTkFrame):
    """
    Full preprocessing page with AI / Manual mode toggle.
    """

    def __init__(self, parent, app):
        super().__init__(parent, fg_color=Theme.BG_DARK, corner_radius=0)
        self.app = app
        self._columns: list[str] = []
        self._mode = tk.StringVar(value="ai")   # "ai" | "manual"
        self._build()

    # ──────────────────────────────────────────────────────────────────────────
    # Layout
    # ──────────────────────────────────────────────────────────────────────────

    def _build(self):
        # ── outer scroll container ────────────────────────────────────────────
        outer = ctk.CTkScrollableFrame(self, fg_color=Theme.BG_DARK)
        outer.pack(fill="both", expand=True, padx=20, pady=20)
        outer.columnconfigure(0, weight=1)

        # ── Page heading ──────────────────────────────────────────────────────
        SectionHeader(
            outer,
            title="🧹  Data Preprocessing",
            subtitle="Clean and transform your dataset before analysis.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 16))

        # ── Mode toggle ───────────────────────────────────────────────────────
        toggle_row = ctk.CTkFrame(outer, fg_color=Theme.CARD_BG,
                                  corner_radius=Theme.CARD_RADIUS,
                                  border_width=1, border_color=Theme.CARD_BORDER)
        toggle_row.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        toggle_row.columnconfigure((0, 1, 2), weight=1)

        ctk.CTkLabel(
            toggle_row,
            text="Preprocessing Mode",
            font=Theme.FONT_SUBHEAD,
            text_color=Theme.TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=14)

        seg = ctk.CTkSegmentedButton(
            toggle_row,
            values=["🤖  AI Auto", "🛠  Manual"],
            command=self._on_mode_change,
            font=Theme.FONT_BODY,
            selected_color=Theme.ACCENT,
            selected_hover_color=Theme.ACCENT_LIGHT,
            unselected_color=Theme.CARD_BG,
            unselected_hover_color=Theme.SIDEBAR_HOVER,
            text_color=Theme.TEXT_PRIMARY,
            fg_color=Theme.SIDEBAR_BG,
        )
        seg.set("🤖  AI Auto")
        seg.grid(row=0, column=1, pady=14)

        self._mode_desc = ctk.CTkLabel(
            toggle_row,
            text="AI will automatically detect and fix issues.",
            font=Theme.FONT_SMALL,
            text_color=Theme.TEXT_SECONDARY,
        )
        self._mode_desc.grid(row=0, column=2, sticky="e", padx=20, pady=14)

        # ── Stacked panels (AI / Manual) ──────────────────────────────────────
        self._ai_panel     = self._build_ai_panel(outer)
        self._manual_panel = self._build_manual_panel(outer)

        self._ai_panel.grid(row=2, column=0, sticky="ew")
        self._manual_panel.grid(row=2, column=0, sticky="ew")
        self._manual_panel.grid_remove()   # start in AI mode

    # ──────────────────────────────────────────────────────────────────────────
    # AI Panel
    # ──────────────────────────────────────────────────────────────────────────

    def _build_ai_panel(self, parent) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.columnconfigure(0, weight=1)

        # Options card
        opts_card = ctk.CTkFrame(frame, fg_color=Theme.CARD_BG,
                                  corner_radius=Theme.CARD_RADIUS,
                                  border_width=1, border_color=Theme.CARD_BORDER)
        opts_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        opts_card.columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(opts_card, text="AI Options",
                     font=Theme.FONT_SUBHEAD,
                     text_color=Theme.TEXT_PRIMARY).grid(
            row=0, column=0, columnspan=4, sticky="w", padx=20, pady=(14, 8))

        # Toggle checkboxes for each AI step
        self._ai_opts = {}
        ai_options = [
            ("remove_dupes",   "Remove Duplicates"),
            ("fill_missing",   "Fill Missing Values"),
            ("drop_high_miss", "Drop High-Missingness Cols (>50%)"),
            ("remove_outliers","Remove Outliers (IQR)"),
            ("normalize",      "Normalize Numeric Columns"),
            ("encode_cats",    "Encode Categorical Columns"),
        ]
        for idx, (key, label) in enumerate(ai_options):
            col = idx % 2
            row = (idx // 2) + 1
            var = tk.BooleanVar(value=True)
            self._ai_opts[key] = var
            ctk.CTkCheckBox(
                opts_card, text=label, variable=var,
                font=Theme.FONT_BODY,
                text_color=Theme.TEXT_PRIMARY,
                fg_color=Theme.ACCENT,
                hover_color=Theme.ACCENT_LIGHT,
                checkmark_color="#FFFFFF",
            ).grid(row=row, column=col * 2, columnspan=2,
                   sticky="w", padx=20, pady=4)

        ctk.CTkFrame(opts_card, height=1, fg_color=Theme.CARD_BORDER).grid(
            row=5, column=0, columnspan=4, sticky="ew", padx=12, pady=(10, 0))

        self._ai_run_btn = ctk.CTkButton(
            opts_card,
            text="🚀  Run AI Preprocessing",
            command=self._run_ai,
            **Theme.BTN_PRIMARY,
            height=40,
        )
        self._ai_run_btn.grid(row=6, column=0, columnspan=2,
                               padx=20, pady=14, sticky="w")

        self._ai_status_lbl = ctk.CTkLabel(
            opts_card, text="",
            font=Theme.FONT_SMALL,
            text_color=Theme.TEXT_SECONDARY,
        )
        self._ai_status_lbl.grid(row=6, column=2, columnspan=2,
                                  padx=20, pady=14, sticky="e")

        # Log card
        log_card = ctk.CTkFrame(frame, fg_color=Theme.CARD_BG,
                                 corner_radius=Theme.CARD_RADIUS,
                                 border_width=1, border_color=Theme.CARD_BORDER)
        log_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        log_card.columnconfigure(0, weight=1)

        hdr = ctk.CTkFrame(log_card, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 4))
        ctk.CTkLabel(hdr, text="AI Preprocessing Log",
                     font=Theme.FONT_SUBHEAD,
                     text_color=Theme.TEXT_PRIMARY).pack(side="left")
        ctk.CTkButton(hdr, text="Clear Log", command=lambda: self._ai_log.clear(),
                      **Theme.BTN_SECONDARY, width=90, height=28).pack(side="right")

        self._ai_log = _LogPanel(log_card)
        self._ai_log.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
        self._ai_log.configure(height=260)

        # Preview card
        self._ai_preview_card = ctk.CTkFrame(
            frame, fg_color=Theme.CARD_BG,
            corner_radius=Theme.CARD_RADIUS,
            border_width=1, border_color=Theme.CARD_BORDER)
        self._ai_preview_card.grid(row=2, column=0, sticky="ew")
        self._ai_preview_card.columnconfigure(0, weight=1)

        ctk.CTkLabel(self._ai_preview_card, text="Preview (first 200 rows after AI preprocessing)",
                     font=Theme.FONT_SUBHEAD,
                     text_color=Theme.TEXT_PRIMARY).grid(
            row=0, column=0, sticky="w", padx=16, pady=(12, 6))

        self._ai_table = DataTable(self._ai_preview_card)
        self._ai_table.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
        self._ai_table.configure(height=260)

        # Apply / Discard buttons
        btn_row = ctk.CTkFrame(self._ai_preview_card, fg_color="transparent")
        btn_row.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 14))

        self._ai_apply_btn = ctk.CTkButton(
            btn_row,
            text="✅  Apply to Dataset",
            command=self._apply_ai_result,
            state="disabled",
            **Theme.BTN_SUCCESS,
            height=36,
        )
        self._ai_apply_btn.pack(side="left", padx=(0, 8))

        self._ai_discard_btn = ctk.CTkButton(
            btn_row,
            text="✖  Discard",
            command=self._discard_ai_result,
            state="disabled",
            **Theme.BTN_DANGER,
            height=36,
        )
        self._ai_discard_btn.pack(side="left")

        self._ai_result_df = None   # stores pending result before apply
        return frame

    # ──────────────────────────────────────────────────────────────────────────
    # Manual Panel  (original controls)
    # ──────────────────────────────────────────────────────────────────────────

    def _build_manual_panel(self, parent) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.columnconfigure(0, weight=1)

        # ── Missing values ────────────────────────────────────────────────────
        mv_card = self._card(frame, "Missing Values", row=0)
        mv_card.columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(mv_card, text="Column:", font=Theme.FONT_BODY,
                     text_color=Theme.TEXT_SECONDARY).grid(
            row=1, column=0, sticky="w", padx=(16, 4), pady=8)

        self._mv_col_var = tk.StringVar()
        self._mv_col_menu = ctk.CTkOptionMenu(
            mv_card, variable=self._mv_col_var,
            values=["— load dataset —"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        )
        self._mv_col_menu.grid(row=1, column=1, sticky="ew", padx=4, pady=8)

        ctk.CTkLabel(mv_card, text="Strategy:", font=Theme.FONT_BODY,
                     text_color=Theme.TEXT_SECONDARY).grid(
            row=1, column=2, sticky="w", padx=(16, 4), pady=8)

        self._mv_strat_var = tk.StringVar(value="mean")
        ctk.CTkOptionMenu(
            mv_card,
            variable=self._mv_strat_var,
            values=["mean", "median", "mode", "drop rows", "drop column"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        ).grid(row=1, column=3, sticky="ew", padx=(4, 16), pady=8)

        ctk.CTkButton(mv_card, text="Apply", command=self._apply_missing,
                      **Theme.BTN_PRIMARY, height=34, width=90).grid(
            row=2, column=0, columnspan=4, sticky="w", padx=16, pady=(0, 14))

        # ── Duplicates ────────────────────────────────────────────────────────
        dup_card = self._card(frame, "Duplicate Rows", row=1)

        self._dup_count_var = tk.StringVar(value="Load a dataset to see duplicates.")
        ctk.CTkLabel(dup_card, textvariable=self._dup_count_var,
                     font=Theme.FONT_BODY, text_color=Theme.TEXT_SECONDARY).grid(
            row=1, column=0, sticky="w", padx=16, pady=8)

        ctk.CTkButton(dup_card, text="Remove Duplicates",
                      command=self._remove_dupes,
                      **Theme.BTN_PRIMARY, height=34).grid(
            row=2, column=0, sticky="w", padx=16, pady=(0, 14))

        # ── Outliers ──────────────────────────────────────────────────────────
        out_card = self._card(frame, "Outlier Removal (IQR)", row=2)

        ctk.CTkLabel(out_card, text="Remove rows where any numeric column has extreme outliers.",
                     font=Theme.FONT_BODY, text_color=Theme.TEXT_SECONDARY).grid(
            row=1, column=0, sticky="w", padx=16, pady=8)

        ctk.CTkButton(out_card, text="Remove Outliers",
                      command=self._remove_outliers,
                      **Theme.BTN_PRIMARY, height=34).grid(
            row=2, column=0, sticky="w", padx=16, pady=(0, 14))

        # ── Feature Scaling ───────────────────────────────────────────────────
        sc_card = self._card(frame, "Feature Scaling", row=3)
        sc_card.columnconfigure((0, 1, 2), weight=1)

        ctk.CTkLabel(sc_card, text="Method:", font=Theme.FONT_BODY,
                     text_color=Theme.TEXT_SECONDARY).grid(
            row=1, column=0, sticky="w", padx=(16, 4), pady=8)

        self._scale_var = tk.StringVar(value="normalize")
        ctk.CTkOptionMenu(
            sc_card, variable=self._scale_var,
            values=["normalize", "standardize"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        ).grid(row=1, column=1, sticky="ew", padx=4, pady=8)

        ctk.CTkButton(sc_card, text="Apply Scaling",
                      command=self._apply_scaling,
                      **Theme.BTN_PRIMARY, height=34).grid(
            row=2, column=0, columnspan=3, sticky="w", padx=16, pady=(0, 14))

        # ── Encoding ──────────────────────────────────────────────────────────
        enc_card = self._card(frame, "Categorical Encoding", row=4)
        enc_card.columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(enc_card, text="Column:", font=Theme.FONT_BODY,
                     text_color=Theme.TEXT_SECONDARY).grid(
            row=1, column=0, sticky="w", padx=(16, 4), pady=8)

        self._enc_col_var = tk.StringVar()
        self._enc_col_menu = ctk.CTkOptionMenu(
            enc_card, variable=self._enc_col_var,
            values=["— load dataset —"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        )
        self._enc_col_menu.grid(row=1, column=1, sticky="ew", padx=4, pady=8)

        ctk.CTkLabel(enc_card, text="Method:", font=Theme.FONT_BODY,
                     text_color=Theme.TEXT_SECONDARY).grid(
            row=1, column=2, sticky="w", padx=(16, 4), pady=8)

        self._enc_meth_var = tk.StringVar(value="label")
        ctk.CTkOptionMenu(
            enc_card, variable=self._enc_meth_var,
            values=["label", "one-hot"],
            fg_color=Theme.CARD_BG,
            button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_LIGHT,
            text_color=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY,
        ).grid(row=1, column=3, sticky="ew", padx=(4, 16), pady=8)

        ctk.CTkButton(enc_card, text="Apply Encoding",
                      command=self._apply_encoding,
                      **Theme.BTN_PRIMARY, height=34).grid(
            row=2, column=0, columnspan=4, sticky="w", padx=16, pady=(0, 14))

        # ── Data Preview ──────────────────────────────────────────────────────
        prev_card = self._card(frame, "Dataset Preview", row=5)
        prev_card.columnconfigure(0, weight=1)

        self._manual_table = DataTable(prev_card)
        self._manual_table.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
        self._manual_table.configure(height=260)

        return frame

    # ──────────────────────────────────────────────────────────────────────────
    # Helper – build a card frame
    # ──────────────────────────────────────────────────────────────────────────

    def _card(self, parent, title: str, row: int) -> ctk.CTkFrame:
        card = ctk.CTkFrame(parent, fg_color=Theme.CARD_BG,
                             corner_radius=Theme.CARD_RADIUS,
                             border_width=1, border_color=Theme.CARD_BORDER)
        card.grid(row=row, column=0, sticky="ew", pady=(0, 12))
        card.columnconfigure(0, weight=1)
        ctk.CTkLabel(card, text=title, font=Theme.FONT_SUBHEAD,
                     text_color=Theme.TEXT_PRIMARY).grid(
            row=0, column=0, sticky="w", padx=16, pady=(12, 0))
        ctk.CTkFrame(card, height=1, fg_color=Theme.CARD_BORDER).grid(
            row=0, column=0, columnspan=10, sticky="ew", padx=12, pady=(40, 0))
        return card

    # ──────────────────────────────────────────────────────────────────────────
    # Mode switching
    # ──────────────────────────────────────────────────────────────────────────

    def _on_mode_change(self, value: str):
        if "AI" in value:
            self._mode.set("ai")
            self._mode_desc.configure(text="AI will automatically detect and fix issues.")
            self._manual_panel.grid_remove()
            self._ai_panel.grid()
        else:
            self._mode.set("manual")
            self._mode_desc.configure(text="Apply transformations step-by-step.")
            self._ai_panel.grid_remove()
            self._manual_panel.grid()
            self._refresh_manual_preview()

    # ──────────────────────────────────────────────────────────────────────────
    # Column refresh (called by app after dataset load)
    # ──────────────────────────────────────────────────────────────────────────

    def refresh_columns(self, df: pd.DataFrame):
        self._columns = df.columns.tolist()
        cat_cols = df.select_dtypes(exclude="number").columns.tolist()
        all_cols = self._columns or ["— no columns —"]
        cat_cols_opts = cat_cols or ["— no categorical cols —"]

        self._mv_col_menu.configure(values=all_cols)
        self._mv_col_var.set(all_cols[0])

        self._enc_col_menu.configure(values=cat_cols_opts)
        self._enc_col_var.set(cat_cols_opts[0])

        # Duplicate count
        n = pp.duplicate_count(df)
        self._dup_count_var.set(f"Found {n} duplicate row(s) in the dataset.")

        self._refresh_manual_preview()

    # ──────────────────────────────────────────────────────────────────────────
    # AI Preprocessing
    # ──────────────────────────────────────────────────────────────────────────

    def _run_ai(self):
        if self.app.df is None:
            Toast.show(self.app, "Please load a dataset first.", kind="warning")
            return

        self._ai_run_btn.configure(state="disabled", text="⏳ Running…")
        self._ai_log.clear()
        self._ai_apply_btn.configure(state="disabled")
        self._ai_discard_btn.configure(state="disabled")
        self._ai_result_df = None
        self._ai_status_lbl.configure(text="Running…", text_color=Theme.INFO)

        opts = {k: v.get() for k, v in self._ai_opts.items()}

        def worker():
            try:
                result_df, log_lines = _ai_preprocess(self.app.df.copy(), opts)
                self.after(0, lambda: self._ai_done(result_df, log_lines))
            except Exception as exc:
                self.after(0, lambda e=exc: self._ai_error(e))

        threading.Thread(target=worker, daemon=True).start()

    def _ai_done(self, result_df: pd.DataFrame, log_lines: list[tuple[str, str]]):
        self._ai_result_df = result_df
        for line, tag in log_lines:
            self._ai_log.append(line, tag)

        r0, c0 = self.app.df.shape
        r1, c1 = result_df.shape
        self._ai_status_lbl.configure(
            text=f"{r0}×{c0}  →  {r1}×{c1}",
            text_color=Theme.SUCCESS,
        )
        self._ai_table.load_dataframe(result_df)
        self._ai_apply_btn.configure(state="normal")
        self._ai_discard_btn.configure(state="normal")
        self._ai_run_btn.configure(state="normal", text="🚀  Run AI Preprocessing")
        Toast.show(self.app, "AI preprocessing complete! Review the preview below.", kind="success")

    def _ai_error(self, exc: Exception):
        self._ai_log.append(f"ERROR: {exc}", "error")
        self._ai_status_lbl.configure(text="Failed", text_color=Theme.ERROR)
        self._ai_run_btn.configure(state="normal", text="🚀  Run AI Preprocessing")
        Toast.show(self.app, f"AI preprocessing failed: {exc}", kind="error")

    def _apply_ai_result(self):
        if self._ai_result_df is None:
            return
        self.app.df = self._ai_result_df
        self.app.on_dataset_loaded()
        self._ai_apply_btn.configure(state="disabled")
        self._ai_discard_btn.configure(state="disabled")
        Toast.show(self.app, "AI-preprocessed dataset applied.", kind="success")

    def _discard_ai_result(self):
        self._ai_result_df = None
        self._ai_apply_btn.configure(state="disabled")
        self._ai_discard_btn.configure(state="disabled")
        self._ai_log.append("── Result discarded. Original dataset unchanged. ──", "warn")

    # ──────────────────────────────────────────────────────────────────────────
    # Manual operations
    # ──────────────────────────────────────────────────────────────────────────

    def _guard(self) -> pd.DataFrame | None:
        """Return app.df or show a warning."""
        if self.app.df is None:
            Toast.show(self.app, "Please load a dataset first.", kind="warning")
            return None
        return self.app.df

    def _apply_missing(self):
        df = self._guard()
        if df is None:
            return
        col   = self._mv_col_var.get()
        strat = self._mv_strat_var.get()
        try:
            if strat == "mean":
                df = pp.fill_mean(df, col)
            elif strat == "median":
                df = pp.fill_median(df, col)
            elif strat == "mode":
                df = pp.fill_mode(df, col)
            elif strat == "drop rows":
                df = pp.drop_missing_rows(df)
            elif strat == "drop column":
                df = df.drop(columns=[col])
            self.app.df = df
            self.app.on_dataset_loaded()
            Toast.show(self.app, f"Missing values in '{col}' handled ({strat}).", kind="success")
        except Exception as exc:
            Toast.show(self.app, str(exc), kind="error")

    def _remove_dupes(self):
        df = self._guard()
        if df is None:
            return
        try:
            before = len(df)
            df = pp.remove_duplicates(df)
            removed = before - len(df)
            self.app.df = df
            self.app.on_dataset_loaded()
            Toast.show(self.app, f"Removed {removed} duplicate row(s).", kind="success")
        except Exception as exc:
            Toast.show(self.app, str(exc), kind="error")

    def _remove_outliers(self):
        df = self._guard()
        if df is None:
            return
        try:
            before = len(df)
            df = pp.remove_outliers_iqr(df)
            removed = before - len(df)
            self.app.df = df
            self.app.on_dataset_loaded()
            Toast.show(self.app, f"Removed {removed} outlier row(s).", kind="success")
        except Exception as exc:
            Toast.show(self.app, str(exc), kind="error")

    def _apply_scaling(self):
        df = self._guard()
        if df is None:
            return
        try:
            if self._scale_var.get() == "normalize":
                df = pp.normalize(df)
            else:
                df = pp.standardize(df)
            self.app.df = df
            self.app.on_dataset_loaded()
            Toast.show(self.app, f"Feature scaling applied ({self._scale_var.get()}).", kind="success")
        except Exception as exc:
            Toast.show(self.app, str(exc), kind="error")

    def _apply_encoding(self):
        df = self._guard()
        if df is None:
            return
        col  = self._enc_col_var.get()
        meth = self._enc_meth_var.get()
        try:
            if meth == "label":
                df = pp.label_encode(df, col)
            else:
                df = pp.one_hot_encode(df)
            self.app.df = df
            self.app.on_dataset_loaded()
            Toast.show(self.app, f"Encoding applied to '{col}' ({meth}).", kind="success")
        except Exception as exc:
            Toast.show(self.app, str(exc), kind="error")

    def _refresh_manual_preview(self):
        if self.app.df is not None:
            self._manual_table.load_dataframe(self.app.df)


# ═══════════════════════════════════════════════════════════════════════════════
# AI Preprocessing Engine  (pure function – no GUI side effects)
# ═══════════════════════════════════════════════════════════════════════════════

def _ai_preprocess(
    df: pd.DataFrame,
    opts: dict[str, bool],
) -> tuple[pd.DataFrame, list[tuple[str, str]]]:
    """
    Analyse *df* and apply the selected preprocessing steps automatically.

    Returns
    -------
    (cleaned_df, log_lines)
        log_lines is a list of (text, tag) tuples for _LogPanel.
    """
    log: list[tuple[str, str]] = []

    def log_head(msg):   log.append((msg, "head"))
    def log_ok(msg):     log.append((f"  ✔  {msg}", "ok"))
    def log_warn(msg):   log.append((f"  ⚠  {msg}", "warn"))
    def log_skip(msg):   log.append((f"  –  {msg}", "skip"))
    def log_err(msg):    log.append((f"  ✖  {msg}", "error"))

    log_head("═" * 55)
    log_head("  EDA AUTOMATION — AI PREPROCESSING REPORT")
    log_head("═" * 55)
    log_head(f"\nDataset: {df.shape[0]} rows × {df.shape[1]} columns\n")

    # ── 1. Drop high-missingness columns ──────────────────────────────────────
    log_head("[ 1 ] Drop High-Missingness Columns (threshold > 50%)")
    if opts.get("drop_high_miss"):
        before_cols = df.shape[1]
        df = pp.drop_missing_columns(df, threshold=0.5)
        dropped = before_cols - df.shape[1]
        if dropped:
            log_ok(f"Dropped {dropped} column(s) with >50% missing values.")
        else:
            log_skip("No columns exceeded 50% missing — nothing dropped.")
    else:
        log_skip("Skipped (disabled by user).")

    # ── 2. Remove duplicates ──────────────────────────────────────────────────
    log_head("\n[ 2 ] Remove Duplicate Rows")
    if opts.get("remove_dupes"):
        n_dup = pp.duplicate_count(df)
        if n_dup:
            df = pp.remove_duplicates(df)
            log_ok(f"Removed {n_dup} duplicate row(s).")
        else:
            log_skip("No duplicate rows found.")
    else:
        log_skip("Skipped (disabled by user).")

    # ── 3. Fill missing values ─────────────────────────────────────────────────
    log_head("\n[ 3 ] Fill Missing Values")
    if opts.get("fill_missing"):
        mv = pp.missing_values(df)
        if mv.empty:
            log_skip("No missing values found in any column.")
        else:
            for col, count in mv.items():
                pct = round(count / len(df) * 100, 1)
                try:
                    if pd.api.types.is_numeric_dtype(df[col]):
                        skewness = abs(df[col].skew())
                        if skewness > 1.0:
                            df = pp.fill_median(df, col)
                            log_ok(f"'{col}': filled {count} ({pct}%) with median "
                                   f"[skew={skewness:.2f} → skewed].")
                        else:
                            df = pp.fill_mean(df, col)
                            log_ok(f"'{col}': filled {count} ({pct}%) with mean "
                                   f"[skew={skewness:.2f} → symmetric].")
                    else:
                        df = pp.fill_mode(df, col)
                        log_ok(f"'{col}': filled {count} ({pct}%) with mode "
                               f"[categorical].")
                except Exception as exc:
                    log_err(f"'{col}': failed — {exc}")
    else:
        log_skip("Skipped (disabled by user).")

    # ── 4. Remove outliers ────────────────────────────────────────────────────
    log_head("\n[ 4 ] Outlier Removal (IQR Method)")
    if opts.get("remove_outliers"):
        outlier_info = pp.detect_outliers_iqr(df)
        total_outliers = sum(v for v in outlier_info.values() if isinstance(v, (int, float)))
        if total_outliers:
            before_rows = len(df)
            df = pp.remove_outliers_iqr(df)
            removed = before_rows - len(df)
            log_ok(f"Removed {removed} outlier row(s) across "
                   f"{len(outlier_info)} numeric column(s).")
            for col, cnt in outlier_info.items():
                if cnt:
                    log_ok(f"  · '{col}': {cnt} outlier(s) detected.")
        else:
            log_skip("No IQR outliers detected.")
    else:
        log_skip("Skipped (disabled by user).")

    # ── 5. Normalize numeric columns ──────────────────────────────────────────
    log_head("\n[ 5 ] Normalize Numeric Columns (Min–Max)")
    if opts.get("normalize"):
        num_cols = df.select_dtypes(include="number").columns.tolist()
        if len(num_cols) >= 1:
            try:
                df = pp.normalize(df)
                log_ok(f"Normalized {len(num_cols)} numeric column(s): "
                       f"{', '.join(num_cols[:6])}{'…' if len(num_cols) > 6 else ''}.")
            except Exception as exc:
                log_err(f"Normalization failed — {exc}")
        else:
            log_skip("No numeric columns found to normalize.")
    else:
        log_skip("Skipped (disabled by user).")

    # ── 6. Encode categorical columns ─────────────────────────────────────────
    log_head("\n[ 6 ] Encode Categorical Columns")
    if opts.get("encode_cats"):
        cat_cols = df.select_dtypes(exclude="number").columns.tolist()
        if cat_cols:
            for col in cat_cols:
                n_unique = df[col].nunique()
                try:
                    if n_unique <= 10:
                        # Low cardinality → one-hot
                        before_cols = df.shape[1]
                        df = pp.one_hot_encode(df)
                        added = df.shape[1] - before_cols
                        log_ok(f"'{col}': one-hot encoded "
                               f"({n_unique} unique → {added} new column(s)).")
                        # After one-hot, remaining cat cols are gone; break
                        break
                    else:
                        # High cardinality → label encode
                        df = pp.label_encode(df, col)
                        log_ok(f"'{col}': label encoded ({n_unique} unique values).")
                except Exception as exc:
                    log_err(f"'{col}': encoding failed — {exc}")
        else:
            log_skip("No categorical columns to encode.")
    else:
        log_skip("Skipped (disabled by user).")

    # ── Summary ───────────────────────────────────────────────────────────────
    log_head("\n═" * 28)
    log_head(f"  DONE  →  {df.shape[0]} rows × {df.shape[1]} cols")
    log_head("═" * 55)

    return df, log
