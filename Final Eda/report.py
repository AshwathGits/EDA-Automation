"""
EDA Automation - Report Module
=================================
Generates a comprehensive PDF report and a multi-sheet Excel workbook
for the currently loaded (and optionally cleaned) DataFrame.

Public interface (used by pages/reports_page.py):

    generate_pdf(df, output_path)
    generate_excel(df, output_path)

Notes
-----
* All chart generation here uses ``matplotlib.figure.Figure`` directly
  (never ``pyplot.subplots`` / ``pyplot.show``) so it is safe to call
  this module from a background thread if the caller wants to.
* "Accuracy %" is reported as *data completeness*: the percentage of all
  cells in the DataFrame that are non-missing. This is the standard proxy
  for data quality used in EDA reports when no ground-truth labels exist
  to compute true classification/measurement accuracy against.
"""

from __future__ import annotations

import io
from datetime import datetime
from typing import Any, Dict, List

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")  # headless / thread-safe rendering for report charts
from matplotlib.figure import Figure


# ---------------------------------------------------------------------------
# Shared quality-metric helpers
# ---------------------------------------------------------------------------

def _quality_metrics(df: pd.DataFrame) -> Dict[str, Any]:
    rows, cols = df.shape
    missing_total = int(df.isnull().sum().sum())
    dupes = int(df.duplicated().sum())
    total_cells = rows * cols if rows and cols else 0

    duplicate_pct = (dupes / rows * 100) if rows else 0.0
    accuracy_pct = ((total_cells - missing_total) / total_cells * 100) if total_cells else 0.0
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    categorical_cols = df.select_dtypes(exclude="number").columns.tolist()

    return {
        "rows": rows,
        "cols": cols,
        "missing_total": missing_total,
        "duplicate_rows": dupes,
        "duplicate_pct": duplicate_pct,
        "accuracy_pct": accuracy_pct,
        "numeric_cols": numeric_cols,
        "categorical_cols": categorical_cols,
    }


def _column_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = len(df)
    records = []
    for col in df.columns:
        s = df[col]
        miss = int(s.isnull().sum())
        rec = {
            "Column": col,
            "DType": str(s.dtype),
            "Non-Null": rows - miss,
            "Missing": miss,
            "Missing %": round(miss / rows * 100, 2) if rows else 0.0,
            "Unique": int(s.nunique(dropna=True)),
        }
        if pd.api.types.is_numeric_dtype(s):
            valid = s.dropna()
            rec["Mean"] = round(float(valid.mean()), 4) if not valid.empty else None
            rec["Std"] = round(float(valid.std()), 4) if not valid.empty else None
            rec["Min"] = float(valid.min()) if not valid.empty else None
            rec["Max"] = float(valid.max()) if not valid.empty else None
        else:
            rec["Mean"] = rec["Std"] = rec["Min"] = rec["Max"] = None
        records.append(rec)
    return pd.DataFrame(records)


# ---------------------------------------------------------------------------
# PDF report
# ---------------------------------------------------------------------------

def generate_pdf(df: pd.DataFrame, output_path: str) -> None:
    """
    Generate a comprehensive PDF EDA report: data quality summary,
    column summary table, and key charts (missing values, correlation
    heatmap, and histograms for up to 4 numeric columns).
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            Image as RLImage, PageBreak,
        )
    except ImportError as exc:
        raise RuntimeError(
            "PDF export requires the 'reportlab' package. "
            "Install it with: pip install reportlab"
        ) from exc

    metrics = _quality_metrics(df)
    summary_df = _column_summary(df)

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        leftMargin=1.5 * cm, rightMargin=1.5 * cm,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=styles["Title"], fontSize=20, spaceAfter=4,
    )
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], spaceBefore=14, spaceAfter=6)
    body = styles["BodyText"]

    story: List[Any] = []

    # ── Title page ───────────────────────────────────────────────────────────
    story.append(Paragraph("Exploratory Data Analysis Report", title_style))
    story.append(Paragraph(
        f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}", body))
    story.append(Spacer(1, 12))

    # ── Data quality summary ────────────────────────────────────────────────
    story.append(Paragraph("Data Quality Summary", h2))
    quality_rows = [
        ["Metric", "Value"],
        ["Rows", f"{metrics['rows']:,}"],
        ["Columns", f"{metrics['cols']:,}"],
        ["Missing values (total cells)", f"{metrics['missing_total']:,}"],
        ["Duplicate rows", f"{metrics['duplicate_rows']:,}"],
        ["Duplicate %", f"{metrics['duplicate_pct']:.2f}%"],
        ["Accuracy % (data completeness)", f"{metrics['accuracy_pct']:.2f}%"],
        ["Numeric columns", str(len(metrics["numeric_cols"]))],
        ["Categorical columns", str(len(metrics["categorical_cols"]))],
    ]
    qtable = Table(quality_rows, colWidths=[9 * cm, 6 * cm])
    qtable.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#252A3D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F3F8")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(qtable)

    # ── Column summary table ────────────────────────────────────────────────
    story.append(Paragraph("Column Summary", h2))
    cols_for_table = ["Column", "DType", "Non-Null", "Missing", "Missing %", "Unique"]
    table_data = [cols_for_table] + summary_df[cols_for_table].astype(str).values.tolist()
    ctable = Table(table_data, repeatRows=1)
    ctable.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#252A3D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F3F8")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(ctable)
    story.append(PageBreak())

    # ── Charts ───────────────────────────────────────────────────────────────
    story.append(Paragraph("Visual Overview", h2))

    def _fig_to_rlimage(fig: Figure, width_cm: float = 16) -> RLImage:
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=140, bbox_inches="tight")
        buf.seek(0)
        return RLImage(buf, width=width_cm * cm, height=width_cm * 0.62 * cm)

    # Missing values bar chart
    if metrics["missing_total"] > 0:
        miss_counts = df.isnull().sum()
        miss_counts = miss_counts[miss_counts > 0].sort_values(ascending=False)
        fig = Figure(figsize=(8, 4))
        ax = fig.add_subplot(111)
        ax.bar(miss_counts.index.astype(str), miss_counts.values, color="#F87171")
        ax.set_title("Missing Values by Column")
        ax.tick_params(axis="x", rotation=45, labelsize=8)
        fig.tight_layout()
        story.append(_fig_to_rlimage(fig))
        story.append(Spacer(1, 10))

    # Correlation heatmap
    numeric_df = df.select_dtypes(include=[np.number])
    if numeric_df.shape[1] >= 2:
        import seaborn as sns
        corr = numeric_df.corr(method="pearson")
        fig = Figure(figsize=(7, 6))
        ax = fig.add_subplot(111)
        sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", ax=ax, square=True)
        ax.set_title("Correlation Heatmap")
        fig.tight_layout()
        story.append(_fig_to_rlimage(fig, width_cm=14))
        story.append(Spacer(1, 10))

    # Histograms for up to 4 numeric columns
    for col in metrics["numeric_cols"][:4]:
        data = df[col].dropna()
        if data.empty:
            continue
        fig = Figure(figsize=(7, 3.5))
        ax = fig.add_subplot(111)
        ax.hist(data, bins=30, color="#6C63FF", edgecolor="white", linewidth=0.4)
        ax.set_title(f"Distribution of {col}")
        fig.tight_layout()
        story.append(_fig_to_rlimage(fig, width_cm=14))
        story.append(Spacer(1, 8))

    doc.build(story)


# ---------------------------------------------------------------------------
# Excel report
# ---------------------------------------------------------------------------

def generate_excel(df: pd.DataFrame, output_path: str) -> None:
    """
    Generate a multi-sheet Excel workbook:
      - Raw Data
      - Summary Stats (numeric describe())
      - Column Summary (dtype / missing / unique per column)
      - Data Quality (rows, cols, missing, duplicates, duplicate %, accuracy %)
      - Missing Values (per-column missing counts/percentages)
    """
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    metrics = _quality_metrics(df)
    summary_df = _column_summary(df)

    header_fill = PatternFill(start_color="252A3D", end_color="252A3D", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    def _style_header(ws):
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

    def _autosize(ws, df_written: pd.DataFrame):
        for i, col in enumerate(df_written.columns, start=1):
            max_len = max(
                [len(str(col))] + [len(str(v)) for v in df_written[col].astype(str).values[:200]]
            )
            ws.column_dimensions[get_column_letter(i)].width = min(max_len + 3, 45)

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        # Raw data
        df.to_excel(writer, sheet_name="Raw Data", index=False)
        _style_header(writer.sheets["Raw Data"])
        _autosize(writer.sheets["Raw Data"], df)

        # Numeric summary stats
        numeric_df = df.select_dtypes(include=[np.number])
        if not numeric_df.empty:
            stats_df = numeric_df.describe().T.reset_index().rename(columns={"index": "Column"})
            stats_df.to_excel(writer, sheet_name="Summary Stats", index=False)
            _style_header(writer.sheets["Summary Stats"])
            _autosize(writer.sheets["Summary Stats"], stats_df)

        # Per-column summary
        summary_df.to_excel(writer, sheet_name="Column Summary", index=False)
        _style_header(writer.sheets["Column Summary"])
        _autosize(writer.sheets["Column Summary"], summary_df)

        # Data quality overview (includes Duplicate % and Accuracy %)
        quality_df = pd.DataFrame({
            "Metric": [
                "Rows", "Columns", "Missing Values (total cells)",
                "Duplicate Rows", "Duplicate %", "Accuracy % (data completeness)",
                "Numeric Columns", "Categorical Columns",
            ],
            "Value": [
                metrics["rows"], metrics["cols"], metrics["missing_total"],
                metrics["duplicate_rows"], round(metrics["duplicate_pct"], 2),
                round(metrics["accuracy_pct"], 2),
                len(metrics["numeric_cols"]), len(metrics["categorical_cols"]),
            ],
        })
        quality_df.to_excel(writer, sheet_name="Data Quality", index=False)
        _style_header(writer.sheets["Data Quality"])
        _autosize(writer.sheets["Data Quality"], quality_df)

        # Missing values breakdown
        miss = df.isnull().sum()
        miss_df = pd.DataFrame({
            "Column": miss.index,
            "Missing Count": miss.values,
            "Missing %": (miss.values / len(df) * 100).round(2) if len(df) else 0,
        }).sort_values("Missing Count", ascending=False).reset_index(drop=True)
        miss_df.to_excel(writer, sheet_name="Missing Values", index=False)
        _style_header(writer.sheets["Missing Values"])
        _autosize(writer.sheets["Missing Values"], miss_df)
