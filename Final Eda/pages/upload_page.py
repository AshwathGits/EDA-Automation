"""
EDA Automation - Upload Page
==============================
Allows the user to load a CSV, Excel, or JSON file into the app.
Displays a preview of the loaded data before confirming.
"""

import os
import tkinter as tk
import tkinter.filedialog as fd
import customtkinter as ctk
import pandas as pd

from theme import Theme
from widgets import SectionHeader, StatCard, Toast, DataTable


class UploadPage(ctk.CTkFrame):

    def __init__(self, parent, app):
        super().__init__(parent, fg_color=Theme.BG_DARK, corner_radius=0)
        self.app = app
        self._pending_df = None
        self._build()

    def _build(self):
        outer = ctk.CTkScrollableFrame(self, fg_color=Theme.BG_DARK)
        outer.pack(fill="both", expand=True, padx=20, pady=20)
        outer.columnconfigure(0, weight=1)

        SectionHeader(
            outer,
            title="📂  Upload Dataset",
            subtitle="Load a CSV, Excel (.xlsx), or JSON file to begin analysis.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 20))

        # ── Drop / Browse card ────────────────────────────────────────────────
        upload_card = ctk.CTkFrame(
            outer, fg_color=Theme.CARD_BG,
            corner_radius=Theme.CARD_RADIUS,
            border_width=1, border_color=Theme.CARD_BORDER,
        )
        upload_card.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        upload_card.columnconfigure(0, weight=1)

        ctk.CTkLabel(
            upload_card,
            text="📁",
            font=("Segoe UI Emoji", 40),
            text_color=Theme.ACCENT,
        ).grid(row=0, column=0, pady=(28, 8))

        ctk.CTkLabel(
            upload_card,
            text="Browse for a dataset file",
            font=Theme.FONT_SUBHEAD,
            text_color=Theme.TEXT_PRIMARY,
        ).grid(row=1, column=0)

        ctk.CTkLabel(
            upload_card,
            text="Supported formats: .csv  •  .xlsx  •  .json",
            font=Theme.FONT_SMALL,
            text_color=Theme.TEXT_SECONDARY,
        ).grid(row=2, column=0, pady=(4, 16))

        ctk.CTkButton(
            upload_card,
            text="Browse File…",
            command=self._browse,
            **Theme.BTN_PRIMARY,
            height=42, width=180,
        ).grid(row=3, column=0, pady=(0, 28))

        # ── File info ─────────────────────────────────────────────────────────
        self._file_var = tk.StringVar(value="No file selected.")
        ctk.CTkLabel(
            outer,
            textvariable=self._file_var,
            font=Theme.FONT_SMALL,
            text_color=Theme.TEXT_SECONDARY,
        ).grid(row=2, column=0, sticky="w", pady=(0, 12))

        # ── Stat cards (shown after load) ─────────────────────────────────────
        self._stats_frame = ctk.CTkFrame(outer, fg_color="transparent")
        self._stats_frame.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        for i in range(4):
            self._stats_frame.columnconfigure(i, weight=1)
        self._stats_frame.grid_remove()

        labels = ["Rows", "Columns", "Missing Values", "Duplicates"]
        self._stat_cards = []
        for i, (lbl, color) in enumerate(zip(labels, Theme.CARD_COLORS)):
            c = StatCard(self._stats_frame, label=lbl, accent_color=color)
            c.grid(row=0, column=i, sticky="ew", padx=4)
            self._stat_cards.append(c)

        # ── Preview + confirm ─────────────────────────────────────────────────
        self._preview_frame = ctk.CTkFrame(outer, fg_color="transparent")
        self._preview_frame.grid(row=4, column=0, sticky="ew")
        self._preview_frame.columnconfigure(0, weight=1)
        self._preview_frame.grid_remove()

        SectionHeader(self._preview_frame, title="Preview").grid(
            row=0, column=0, sticky="ew", pady=(0, 8))

        self._table = DataTable(self._preview_frame)
        self._table.grid(row=1, column=0, sticky="ew")
        self._table.configure(height=300)

        btn_row = ctk.CTkFrame(self._preview_frame, fg_color="transparent")
        btn_row.grid(row=2, column=0, sticky="w", pady=(12, 0))

        ctk.CTkButton(
            btn_row,
            text="✅  Load This Dataset",
            command=self._confirm_load,
            **Theme.BTN_SUCCESS,
            height=38,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row,
            text="✖  Cancel",
            command=self._cancel,
            **Theme.BTN_DANGER,
            height=38,
        ).pack(side="left")

    # ── Handlers ──────────────────────────────────────────────────────────────

    def _browse(self):
        path = fd.askopenfilename(
            title="Select Dataset",
            filetypes=[
                ("Data files", "*.csv *.xlsx *.json"),
                ("CSV files",  "*.csv"),
                ("Excel files","*.xlsx"),
                ("JSON files", "*.json"),
                ("All files",  "*.*"),
            ],
        )
        if not path:
            return

        try:
            ext = os.path.splitext(path)[-1].lower()
            if ext == ".csv":
                df = pd.read_csv(path)
            elif ext in (".xlsx", ".xls"):
                df = pd.read_excel(path)
            elif ext == ".json":
                df = pd.read_json(path)
            else:
                Toast.show(self.app, f"Unsupported file type: {ext}", kind="error")
                return
        except Exception as exc:
            Toast.show(self.app, f"Failed to read file: {exc}", kind="error")
            return

        self._pending_df = df
        self._file_var.set(f"📄  {os.path.basename(path)}  ({os.path.getsize(path)//1024} KB)")

        rows, cols = df.shape
        missing    = int(df.isnull().sum().sum())
        dupes      = int(df.duplicated().sum())
        for card, val in zip(self._stat_cards, [f"{rows:,}", str(cols), f"{missing:,}", f"{dupes:,}"]):
            card.update_value(val)

        self._stats_frame.grid()
        self._table.load_dataframe(df)
        self._preview_frame.grid()

    def _confirm_load(self):
        if self._pending_df is None:
            return
        self.app.df = self._pending_df
        self._pending_df = None
        self.app.on_dataset_loaded()
        Toast.show(self.app, "Dataset loaded successfully!", kind="success")

    def _cancel(self):
        self._pending_df = None
        self._stats_frame.grid_remove()
        self._preview_frame.grid_remove()
        self._file_var.set("No file selected.")
