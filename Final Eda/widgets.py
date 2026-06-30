"""
EDA Automation - Reusable Widget Library
==========================================
Custom widget classes used across all pages.
Keeps the UI code DRY and ensures visual consistency.
"""

import tkinter as tk
import customtkinter as ctk
from theme import Theme


# ─────────────────────────────────────────────────────────────────────────────
# Stat Card
# ─────────────────────────────────────────────────────────────────────────────

class StatCard(ctk.CTkFrame):
    """
    A metric card with a coloured accent strip, large number, and label.
    Used on the Dashboard page.
    """

    def __init__(self, parent, label: str, value: str = "—",
                 accent_color: str = Theme.ACCENT, **kwargs):
        super().__init__(
            parent,
            fg_color=Theme.CARD_BG,
            corner_radius=Theme.CARD_RADIUS,
            border_width=1,
            border_color=Theme.CARD_BORDER,
            **kwargs
        )
        self.accent_color = accent_color
        self._build(label, value)

    def _build(self, label: str, value: str):
        # Top accent strip
        self._strip = ctk.CTkFrame(
            self, height=4, corner_radius=0,
            fg_color=self.accent_color
        )
        self._strip.pack(fill="x", side="top")

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=14)

        self._value_var = tk.StringVar(value=value)
        self._num_lbl = ctk.CTkLabel(
            inner,
            textvariable=self._value_var,
            font=Theme.FONT_CARD_NUM,
            text_color=Theme.TEXT_PRIMARY,
        )
        self._num_lbl.pack(anchor="w")

        self._lbl = ctk.CTkLabel(
            inner,
            text=label.upper(),
            font=Theme.FONT_CARD_LBL,
            text_color=Theme.TEXT_SECONDARY,
        )
        self._lbl.pack(anchor="w", pady=(2, 0))

    def update_value(self, value: str):
        """Refresh the displayed metric."""
        self._value_var.set(str(value))


# ─────────────────────────────────────────────────────────────────────────────
# Section Header
# ─────────────────────────────────────────────────────────────────────────────

class SectionHeader(ctk.CTkFrame):
    """A divider + title that separates content blocks."""

    def __init__(self, parent, title: str, subtitle: str = "", **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._build(title, subtitle)

    def _build(self, title: str, subtitle: str):
        ctk.CTkLabel(
            self, text=title,
            font=Theme.FONT_SUBHEAD,
            text_color=Theme.TEXT_PRIMARY,
        ).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(
                self, text=subtitle,
                font=Theme.FONT_SMALL,
                text_color=Theme.TEXT_SECONDARY,
            ).pack(anchor="w", pady=(2, 0))
        ctk.CTkFrame(
            self, height=1, fg_color=Theme.CARD_BORDER
        ).pack(fill="x", pady=(8, 0))


# ─────────────────────────────────────────────────────────────────────────────
# Status Badge
# ─────────────────────────────────────────────────────────────────────────────

class StatusBadge(ctk.CTkLabel):
    """Coloured pill-shaped status label."""

    PRESETS = {
        "success": (Theme.SUCCESS, "#052E16"),
        "warning": (Theme.WARNING, "#2D1B00"),
        "error":   (Theme.ERROR,   "#2D0000"),
        "info":    (Theme.INFO,    "#0C2340"),
    }

    def __init__(self, parent, text: str, status: str = "info", **kwargs):
        color, bg = self.PRESETS.get(status, (Theme.ACCENT, "#1A1740"))
        super().__init__(
            parent,
            text=f"  {text}  ",
            font=Theme.FONT_BADGE,
            text_color=color,
            fg_color=bg,
            corner_radius=20,
            **kwargs
        )


# ─────────────────────────────────────────────────────────────────────────────
# Data Table (Treeview wrapper)
# ─────────────────────────────────────────────────────────────────────────────

class DataTable(ctk.CTkFrame):
    """
    Scrollable Treeview table with dark styling.
    Wraps ttk.Treeview inside a styled CTkFrame.
    """

    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            fg_color=Theme.TABLE_BG,
            corner_radius=Theme.CARD_RADIUS,
            border_width=1,
            border_color=Theme.CARD_BORDER,
            **kwargs
        )
        self._build()

    def _build(self):
        import tkinter.ttk as ttk

        # Style
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "EDA.Treeview",
            background=Theme.TABLE_BG,
            foreground=Theme.TEXT_PRIMARY,
            fieldbackground=Theme.TABLE_BG,
            rowheight=28,
            font=Theme.FONT_SMALL,
            borderwidth=0,
        )
        style.configure(
            "EDA.Treeview.Heading",
            background=Theme.TABLE_HDR,
            foreground=Theme.TEXT_SECONDARY,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            borderwidth=0,
        )
        style.map(
            "EDA.Treeview",
            background=[("selected", Theme.ACCENT_GLOW)],
            foreground=[("selected", Theme.TEXT_PRIMARY)],
        )

        self._tree = ttk.Treeview(self, style="EDA.Treeview", selectmode="browse")

        # Scrollbars
        vsb = ttk.Scrollbar(self, orient="vertical",   command=self._tree.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self._tree.xview)
        self._tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self._tree.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        vsb.grid(row=0, column=1, sticky="ns",  pady=4)
        hsb.grid(row=1, column=0, sticky="ew",  padx=4)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def load_dataframe(self, df, max_rows: int = 200):
        """Populate the table from a Pandas DataFrame."""
        # Clear existing
        self._tree.delete(*self._tree.get_children())
        self._tree["columns"] = list(df.columns)
        self._tree["show"] = "headings"

        for col in df.columns:
            self._tree.heading(col, text=col)
            width = max(len(str(col)) * 9, 80)
            self._tree.column(col, width=width, minwidth=60)

        # Alternating row colours
        self._tree.tag_configure("odd",  background=Theme.TABLE_BG)
        self._tree.tag_configure("even", background="#1C2030")

        for i, (_, row) in enumerate(df.head(max_rows).iterrows()):
            tag = "even" if i % 2 == 0 else "odd"
            self._tree.insert("", "end", values=list(row), tags=(tag,))

    @property
    def tree(self):
        return self._tree


# ─────────────────────────────────────────────────────────────────────────────
# Toast Notification
# ─────────────────────────────────────────────────────────────────────────────

class Toast:
    """
    Lightweight ephemeral notification that appears at the
    bottom-right of the root window and fades away.
    """

    _COLORS = {
        "success": Theme.SUCCESS,
        "warning": Theme.WARNING,
        "error":   Theme.ERROR,
        "info":    Theme.ACCENT,
    }

    @classmethod
    def show(cls, root: tk.Tk, message: str, kind: str = "info", duration: int = 3000):
        color = cls._COLORS.get(kind, Theme.ACCENT)
        popup = tk.Toplevel(root)
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)

        # Position – bottom right with margin
        root.update_idletasks()
        rw = root.winfo_width()
        rh = root.winfo_height()
        rx = root.winfo_x()
        ry = root.winfo_y()
        popup.geometry(f"+{rx + rw - 320}+{ry + rh - 80}")

        frame = tk.Frame(popup, bg=Theme.CARD_BG, bd=0)
        frame.pack()

        strip = tk.Frame(frame, bg=color, width=4)
        strip.pack(side="left", fill="y")

        tk.Label(
            frame, text=message,
            bg=Theme.CARD_BG, fg=Theme.TEXT_PRIMARY,
            font=Theme.FONT_BODY, padx=14, pady=12,
            wraplength=260, justify="left"
        ).pack(side="left")

        popup.after(duration, popup.destroy)


# ─────────────────────────────────────────────────────────────────────────────
# Loading Overlay
# ─────────────────────────────────────────────────────────────────────────────

class LoadingOverlay(ctk.CTkFrame):
    """Full-frame semi-transparent overlay with a spinner label."""

    def __init__(self, parent, message: str = "Processing…"):
        super().__init__(
            parent,
            fg_color=("#000000"),
            corner_radius=0,
        )
        ctk.CTkLabel(
            self, text="⏳  " + message,
            font=Theme.FONT_SUBHEAD,
            text_color=Theme.TEXT_PRIMARY,
        ).place(relx=0.5, rely=0.5, anchor="center")

    def show(self):
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.lift()
        self.update()

    def hide(self):
        self.place_forget()
