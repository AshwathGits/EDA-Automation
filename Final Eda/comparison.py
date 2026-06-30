from __future__ import annotations

from typing import Any, Dict, Iterable

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

from visualization import (
    VisualizationError,
    count_plot,
    pie_chart,
    scatter_plot,
)

sns.set_theme(style="whitegrid")

DEFAULT_FIGSIZE = (8, 6)


class ComparisonError(Exception):
    """Raised when a comparison or statistical analysis cannot be completed."""


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _validate_dataframe(df: pd.DataFrame) -> None:
    """Ensure the input is a non-empty pandas DataFrame."""
    if not isinstance(df, pd.DataFrame):
        raise ComparisonError("Input data must be a pandas DataFrame.")
    if df.empty:
        raise ComparisonError("The provided DataFrame is empty.")


def _validate_column(df: pd.DataFrame, column: str) -> None:
    """Ensure a single column exists in the DataFrame."""
    _validate_dataframe(df)
    if column not in df.columns:
        raise ComparisonError(f"Column '{column}' not found in DataFrame.")


def _is_numeric(df: pd.DataFrame, column: str) -> bool:
    """Return True if a column holds numeric data."""
    return pd.api.types.is_numeric_dtype(df[column])


def _build_group_graphs(
    df: pd.DataFrame, category_column: str, numeric_column: str
) -> Dict[str, plt.Figure]:
    """
    Build the trio of group-aware plots used for a categorical-vs-numeric
    comparison: a box plot, a violin plot, and a bar chart of group means.

    Returns
    -------
    dict
        {"box": Figure, "violin": Figure, "bar": Figure}
    """
    graphs: Dict[str, plt.Figure] = {}

    fig_box = Figure(figsize=DEFAULT_FIGSIZE)
    ax_box = fig_box.add_subplot(111)
    sns.boxplot(data=df, x=category_column, y=numeric_column, ax=ax_box)
    ax_box.set_title(f"{numeric_column} by {category_column} (Box Plot)")
    ax_box.set_xlabel(category_column)
    ax_box.set_ylabel(numeric_column)
    ax_box.tick_params(axis="x", rotation=45, labelsize=9)
    ax_box.grid(True, axis="y", alpha=0.3)
    fig_box.tight_layout()
    graphs["box"] = fig_box

    fig_violin = Figure(figsize=DEFAULT_FIGSIZE)
    ax_violin = fig_violin.add_subplot(111)
    sns.violinplot(data=df, x=category_column, y=numeric_column, ax=ax_violin)
    ax_violin.set_title(f"{numeric_column} by {category_column} (Violin Plot)")
    ax_violin.set_xlabel(category_column)
    ax_violin.set_ylabel(numeric_column)
    ax_violin.tick_params(axis="x", rotation=45, labelsize=9)
    ax_violin.grid(True, axis="y", alpha=0.3)
    fig_violin.tight_layout()
    graphs["violin"] = fig_violin

    mean_by_group = (
        df.groupby(category_column)[numeric_column].mean().sort_values(ascending=False)
    )
    fig_bar = Figure(figsize=DEFAULT_FIGSIZE)
    ax_bar = fig_bar.add_subplot(111)
    sns.barplot(x=mean_by_group.index.astype(str), y=mean_by_group.values, ax=ax_bar)
    ax_bar.set_title(f"Mean {numeric_column} by {category_column} (Bar Chart)")
    ax_bar.set_xlabel(category_column)
    ax_bar.set_ylabel(f"Mean {numeric_column}")
    ax_bar.tick_params(axis="x", rotation=45, labelsize=9)
    ax_bar.grid(True, axis="y", alpha=0.3)
    fig_bar.tight_layout()
    graphs["bar"] = fig_bar

    return graphs


# ---------------------------------------------------------------------------
# Standalone statistical utilities
# ---------------------------------------------------------------------------

def summary_statistics(df: pd.DataFrame) -> Dict[str, Any]:
    try:
        _validate_dataframe(df)
        numeric_df = df.select_dtypes(include=[np.number])
        categorical_df = df.select_dtypes(exclude=[np.number])

        return {
            "numeric": numeric_df.describe().T if not numeric_df.empty else pd.DataFrame(),
            "categorical": (
                categorical_df.describe().T if not categorical_df.empty else pd.DataFrame()
            ),
            "missing_values": df.isna().sum(),
        }
    except ComparisonError:
        raise
    except Exception as exc:
        raise ComparisonError(f"Failed to compute summary statistics: {exc}") from exc


def correlation_analysis(df: pd.DataFrame, method: str = "pearson") -> Dict[str, Any]:
    """
    Compute the correlation matrix for all numeric columns and rank the
    strongest pairwise relationships.

    Parameters
    ----------
    method : str, optional
        One of 'pearson', 'spearman', 'kendall'.

    Returns
    -------
    dict
        {"correlation_matrix": pd.DataFrame, "strongest_pairs": pd.DataFrame}
    """
    try:
        _validate_dataframe(df)
        numeric_df = df.select_dtypes(include=[np.number])

        if numeric_df.shape[1] < 2:
            raise ComparisonError(
                "At least two numeric columns are required for correlation analysis."
            )

        corr_matrix = numeric_df.corr(method=method)

        pairs = (
            corr_matrix.where(~np.eye(len(corr_matrix), dtype=bool))
            .stack()
            .reset_index()
        )
        pairs.columns = ["column_1", "column_2", "correlation"]
        pairs["pair_key"] = pairs.apply(
            lambda row: frozenset([row["column_1"], row["column_2"]]), axis=1
        )
        pairs = pairs.drop_duplicates(subset="pair_key").drop(columns="pair_key")
        pairs["abs_correlation"] = pairs["correlation"].abs()
        pairs = (
            pairs.sort_values("abs_correlation", ascending=False)
            .drop(columns="abs_correlation")
            .reset_index(drop=True)
        )

        return {"correlation_matrix": corr_matrix, "strongest_pairs": pairs}
    except ComparisonError:
        raise
    except Exception as exc:
        raise ComparisonError(f"Failed to compute correlation analysis: {exc}") from exc


def group_analysis(
    df: pd.DataFrame, category_column: str, numeric_column: str
) -> Dict[str, Any]:
    """
    Perform group-wise statistical analysis of a numeric column across the
    categories of a categorical column (e.g. Gender vs Salary).

    Returns
    -------
    dict
        {
            "group_statistics": pd.DataFrame,  # mean/median/std/min/max/count per group
            "graphs": {"box": Figure, "violin": Figure, "bar": Figure},
        }
    """
    try:
        _validate_column(df, category_column)
        _validate_column(df, numeric_column)
        if not _is_numeric(df, numeric_column):
            raise ComparisonError(
                f"Column '{numeric_column}' must be numeric for group analysis."
            )

        clean_df = df[[category_column, numeric_column]].dropna()
        if clean_df.empty:
            raise ComparisonError("No valid data available after removing missing values.")

        group_stats = (
            clean_df.groupby(category_column)[numeric_column]
            .agg(mean="mean", median="median", std="std", min="min", max="max", count="count")
            .sort_values("mean", ascending=False)
        )

        graphs = _build_group_graphs(clean_df, category_column, numeric_column)

        return {"group_statistics": group_stats, "graphs": graphs}
    except ComparisonError:
        raise
    except VisualizationError as exc:
        raise ComparisonError(f"Visualization failed during group analysis: {exc}") from exc
    except Exception as exc:
        raise ComparisonError(f"Failed to perform group analysis: {exc}") from exc


def categorical_analysis(df: pd.DataFrame, col1: str, col2: str) -> Dict[str, Any]:
    """
    Analyze the relationship between two categorical columns
    (e.g. City vs Department).

    Returns
    -------
    dict
        {
            "crosstab": pd.DataFrame,
            "frequency_table": pd.DataFrame,
            "graphs": {"count": Figure, "pie": Figure},
        }
    """
    try:
        _validate_column(df, col1)
        _validate_column(df, col2)

        clean_df = df[[col1, col2]].dropna()
        if clean_df.empty:
            raise ComparisonError("No valid data available after removing missing values.")

        crosstab = pd.crosstab(clean_df[col1], clean_df[col2])
        frequency_table = (
            clean_df.groupby([col1, col2])
            .size()
            .reset_index(name="count")
            .sort_values("count", ascending=False)
            .reset_index(drop=True)
        )

        graphs = {
            "count": count_plot(clean_df, col1),
            "pie": pie_chart(clean_df, col2),
        }

        return {
            "crosstab": crosstab,
            "frequency_table": frequency_table,
            "graphs": graphs,
        }
    except ComparisonError:
        raise
    except VisualizationError as exc:
        raise ComparisonError(
            f"Visualization failed during categorical analysis: {exc}"
        ) from exc
    except Exception as exc:
        raise ComparisonError(f"Failed to perform categorical analysis: {exc}") from exc


def recommend_graph(df: pd.DataFrame, col1: str, col2: str) -> str:
    """
    Recommend the most suitable graph type(s) for a pair of columns based
    on their detected data types. Does not generate the graphs itself —
    see ``compare_columns`` for the full analysis and figures.

    Returns
    -------
    str
        A human-readable recommendation.
    """
    try:
        _validate_column(df, col1)
        _validate_column(df, col2)

        col1_numeric = _is_numeric(df, col1)
        col2_numeric = _is_numeric(df, col2)

        if col1_numeric and col2_numeric:
            return (
                f"'{col1}' and '{col2}' are both numeric. Recommended: Scatter Plot "
                "(with an optional regression trend line) and a correlation summary."
            )

        if col1_numeric != col2_numeric:
            category_column = col1 if not col1_numeric else col2
            numeric_column = col2 if not col1_numeric else col1
            return (
                f"'{category_column}' is categorical and '{numeric_column}' is numeric. "
                "Recommended: Box Plot, Violin Plot, and a Bar Chart of group means."
            )

        return (
            f"'{col1}' and '{col2}' are both categorical. Recommended: Count Plot, "
            "Pie Chart, and a Crosstab/Frequency Table."
        )
    except ComparisonError:
        raise
    except Exception as exc:
        raise ComparisonError(f"Failed to generate graph recommendation: {exc}") from exc


# ---------------------------------------------------------------------------
# Main comparison engine
# ---------------------------------------------------------------------------

def compare_columns(df: pd.DataFrame, col1: str, col2: str) -> Dict[str, Any]:
    """
    Automatically detect the data types of two columns and run the
    appropriate comparative analysis.

    Detected comparison types
    --------------------------
    * Numeric vs Numeric
          -> correlation, scatter plot, descriptive stats, regression trend
    * Categorical vs Numeric
          -> group statistics, box/violin/bar plots
    * Categorical vs Categorical
          -> crosstab, frequency table, count/pie plots

    Returns
    -------
    dict
        {
            "graph": matplotlib.figure.Figure or Dict[str, Figure],
                # a single Figure for numeric-vs-numeric comparisons,
                # or a dict of named Figures (e.g. {"box": ..., "violin": ...})
                # for categorical comparisons that require multiple plots.
            "summary": dict,        # comparison type and key descriptive info
            "statistics": dict,     # detailed statistical results/tables
            "recommendation": str,  # human-readable graph recommendation
        }
    """
    try:
        _validate_column(df, col1)
        _validate_column(df, col2)

        recommendation = recommend_graph(df, col1, col2)
        col1_numeric = _is_numeric(df, col1)
        col2_numeric = _is_numeric(df, col2)

        # --- Case 1: Numeric vs Numeric -------------------------------------------------
        if col1_numeric and col2_numeric:
            clean_df = df[[col1, col2]].dropna()
            if clean_df.empty:
                raise ComparisonError("No valid data available after removing missing values.")

            correlation = clean_df[col1].corr(clean_df[col2])
            descriptive_stats = {
                col: {
                    "mean": clean_df[col].mean(),
                    "median": clean_df[col].median(),
                    "std": clean_df[col].std(),
                    "min": clean_df[col].min(),
                    "max": clean_df[col].max(),
                }
                for col in (col1, col2)
            }

            regression_trend = None
            if len(clean_df) >= 2:
                try:
                    slope, intercept, r_value, p_value, std_err = stats.linregress(
                        clean_df[col1], clean_df[col2]
                    )
                    regression_trend = {
                        "slope": slope,
                        "intercept": intercept,
                        "r_value": r_value,
                        "p_value": p_value,
                        "std_err": std_err,
                    }
                except Exception:
                    regression_trend = None

            graph = scatter_plot(clean_df, col1, col2)

            return {
                "graph": graph,
                "summary": {
                    "comparison_type": "numeric_vs_numeric",
                    "correlation": correlation,
                },
                "statistics": {
                    "descriptive": descriptive_stats,
                    "regression_trend": regression_trend,
                },
                "recommendation": recommendation,
            }

        # --- Case 2: Categorical vs Numeric -----------------------------------------------
        if col1_numeric != col2_numeric:
            category_column = col1 if not col1_numeric else col2
            numeric_column = col2 if not col1_numeric else col1

            group_result = group_analysis(df, category_column, numeric_column)

            return {
                "graph": group_result["graphs"],
                "summary": {
                    "comparison_type": "categorical_vs_numeric",
                    "category_column": category_column,
                    "numeric_column": numeric_column,
                },
                "statistics": {"group_statistics": group_result["group_statistics"]},
                "recommendation": recommendation,
            }

        # --- Case 3: Categorical vs Categorical -------------------------------------------
        cat_result = categorical_analysis(df, col1, col2)
        return {
            "graph": cat_result["graphs"],
            "summary": {
                "comparison_type": "categorical_vs_categorical",
                "column_1": col1,
                "column_2": col2,
            },
            "statistics": {
                "crosstab": cat_result["crosstab"],
                "frequency_table": cat_result["frequency_table"],
            },
            "recommendation": recommendation,
        }

    except ComparisonError:
        raise
    except Exception as exc:
        raise ComparisonError(
            f"Failed to compare columns '{col1}' and '{col2}': {exc}"
        ) from exc
