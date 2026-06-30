"""
EDA Automation - Reports Page
==============================
Generates PDF or Excel EDA reports via the report.py module.
Shows a placeholder message if the module is not yet implemented.
"""

import os
import threading
import tkinter as tk
import tkinter.filedialog as fd
import customtkinter as ctk
import pandas as pd

from theme import Theme
from widgets import SectionHeader, Toast
import report


class ReportsPage(ctk.CTkFrame):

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
            title="📄  Reports",
            subtitle="Export a full EDA report for the loaded dataset.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 20))

        # ── PDF card ──────────────────────────────────────────────────────────
        pdf_card = self._make_card(outer, row=1,
                                   icon="📑", title="PDF Report",
                                   desc="Export a comprehensive PDF with charts, "
                                        "statistics, and data quality summary.")
        self._pdf_btn = ctk.CTkButton(
            pdf_card,
            text="Export PDF…",
            command=self._export_pdf,
            **Theme.BTN_PRIMARY, height=36, width=140,
        )
        self._pdf_btn.grid(row=2, column=0, sticky="w", padx=20, pady=(0, 18))

        # ── Excel card ────────────────────────────────────────────────────────
        xl_card = self._make_card(outer, row=2,
                                  icon="📊", title="Excel Report",
                                  desc="Export a multi-sheet Excel workbook with "
                                       "raw data, summary stats, and missing value analysis.")
        self._xl_btn = ctk.CTkButton(
            xl_card,
            text="Export Excel…",
            command=self._export_excel,
            **Theme.BTN_SUCCESS, height=36, width=140,
        )
        self._xl_btn.grid(row=2, column=0, sticky="w", padx=20, pady=(0, 18))

        # ── Status label ──────────────────────────────────────────────────────
        self._status_var = tk.StringVar(value="")
        ctk.CTkLabel(
            outer,
            textvariable=self._status_var,
            font=Theme.FONT_BODY,
            text_color=Theme.TEXT_SECONDARY,
            wraplength=600,
            justify="left",
        ).grid(row=3, column=0, sticky="w", pady=(16, 0))

    def _make_card(self, parent, row: int, icon: str, title: str, desc: str):
        card = ctk.CTkFrame(
            parent, fg_color=Theme.CARD_BG,
            corner_radius=Theme.CARD_RADIUS,
            border_width=1, border_color=Theme.CARD_BORDER,
        )
        card.grid(row=row, column=0, sticky="ew", pady=(0, 12))
        card.columnconfigure(0, weight=1)

        hdr = ctk.CTkFrame(card, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=20, pady=(16, 4))

        ctk.CTkLabel(hdr, text=icon, font=("Segoe UI Emoji", 22),
                     text_color=Theme.ACCENT).pack(side="left")
        ctk.CTkLabel(hdr, text=f"  {title}", font=Theme.FONT_SUBHEAD,
                     text_color=Theme.TEXT_PRIMARY).pack(side="left")

        ctk.CTkLabel(card, text=desc, font=Theme.FONT_BODY,
                     text_color=Theme.TEXT_SECONDARY,
                     wraplength=560, justify="left").grid(
            row=1, column=0, sticky="w", padx=20, pady=(0, 10))

        return card

    def _guard(self) -> bool:
        if self.app.df is None:
            Toast.show(self.app, "Please load a dataset first.", kind="warning")
            return False
        return True

    def _export_pdf(self):
        if not self._guard():
            return
        path = fd.asksaveasfilename(
            title="Save PDF Report",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
        )
        if not path:
            return

        df = self.app.df
        self._pdf_btn.configure(state="disabled", text="⏳ Exporting…")
        self._status_var.set("Generating PDF report…")

        def worker():
            try:
                report.generate_pdf(df, path)
                self.after(0, lambda: self._export_done("pdf", path))
            except Exception as exc:
                self.after(0, lambda e=exc: self._export_failed("pdf", e))

        threading.Thread(target=worker, daemon=True).start()

    def _export_excel(self):
        if not self._guard():
            return
        path = fd.asksaveasfilename(
            title="Save Excel Report",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
        )
        if not path:
            return

        df = self.app.df
        self._xl_btn.configure(state="disabled", text="⏳ Exporting…")
        self._status_var.set("Generating Excel report…")

        def worker():
            try:
                report.generate_excel(df, path)
                self.after(0, lambda: self._export_done("excel", path))
            except Exception as exc:
                self.after(0, lambda e=exc: self._export_failed("excel", e))

        threading.Thread(target=worker, daemon=True).start()

    def _export_done(self, kind: str, path: str):
        if kind == "pdf":
            self._pdf_btn.configure(state="normal", text="Export PDF…")
            self._status_var.set(f"✅  PDF saved to: {path}")
            Toast.show(self.app, "PDF report exported successfully!", kind="success")
        else:
            self._xl_btn.configure(state="normal", text="Export Excel…")
            self._status_var.set(f"✅  Excel saved to: {path}")
            Toast.show(self.app, "Excel report exported successfully!", kind="success")

    def _export_failed(self, kind: str, exc: Exception):
        if kind == "pdf":
            self._pdf_btn.configure(state="normal", text="Export PDF…")
        else:
            self._xl_btn.configure(state="normal", text="Export Excel…")
        self._status_var.set(f"✖  Error: {exc}")
        Toast.show(self.app, str(exc), kind="error")
