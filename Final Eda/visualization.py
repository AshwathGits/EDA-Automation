"""
visualization.py

Visualization Module — EDA Automation Application.

This module provides a collection of reusable, modular plotting functions
built on top of Matplotlib and Seaborn. Every function:

    * Accepts a pandas DataFrame (and relevant column names) as input.
    * Returns a ``matplotlib.figure.Figure`` object — it never calls
      ``plt.show()`` and performs no GUI rendering.
    * Adds a descriptive title, axis labels, and gridlines where relevant.
    * Validates its inputs and raises a ``VisualizationError`` with a clear
      message if the request cannot be fulfilled (missing column, wrong
      dtype, empty data, etc.).

Design notes
------------
* No dataset loading happens in this module. The DataFrame is always
  supplied by the calling application.
* No GUI toolkit (Tkinter, Streamlit, etc.) is used or imported.
* Functions are intentionally independent of each other so they can be
  unit-tested and reused individually by the comparison module or any
  other part of the application.
"""

from __future__ import annotations

from typing import Iterable, Optional, Tuple

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import numpy as np
import pandas as pd
import seaborn as sns

sns.set_theme(style="whitegrid")

DEFAULT_FIGSIZE: Tuple[int, int] = (8, 6)
DEFAULT_WIDE_FIGSIZE: Tuple[int, int] = (10, 8)


class VisualizationError(Exception):
    """Raised when a requested visualization cannot be generated."""


# ---------------------------------------------------------------------------
# Internal validation helpers
# ---------------------------------------------------------------------------

def _validate_dataframe(df: pd.DataFrame) -> None:
    """Ensure the input is a non-empty pandas DataFrame."""
    if not isinstance(df, pd.DataFrame):
        raise VisualizationError("Input data must be a pandas DataFrame.")
    if df.empty:
        raise VisualizationError("The provided DataFrame is empty.")


def _validate_column(df: pd.DataFrame, column: str) -> None:
    """Ensure a single column exists in the DataFrame."""
    _validate_dataframe(df)
    if column not in df.columns:
        raise VisualizationError(f"Column '{column}' not found in DataFrame.")


def _validate_numeric_column(df: pd.DataFrame, column: str) -> None:
    """Ensure a column exists and holds numeric data."""
    _validate_column(df, column)
    if not pd.api.types.is_numeric_dtype(df[column]):
        raise VisualizationError(
            f"Column '{column}' must be numeric for this visualization."
        )


def _clean_series(df: pd.DataFrame, column: str) -> pd.Series:
    """Return a column with missing values removed, raising if empty."""
    series = df[column].dropna()
    if series.empty:
        raise VisualizationError(f"Column '{column}' has no valid (non-null) data.")
    return series


# ---------------------------------------------------------------------------
# Distribution plots
# ---------------------------------------------------------------------------

def histogram(
    df: pd.DataFrame, column: str, bins: int = 30, figsize: Tuple[int, int] = DEFAULT_FIGSIZE
) -> plt.Figure:
    """
    Plot a histogram of a numeric column.

    Parameters
    ----------
    df : pd.DataFrame
        Source data.
    column : str
        Numeric column to plot.
    bins : int, optional
        Number of histogram bins (default 30).
    figsize : tuple, optional
        Figure size in inches.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_numeric_column(df, column)
        data = _clean_series(df, column)

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        sns.histplot(data, bins=bins, kde=False, ax=ax, color="#4C72B0")
        ax.set_title(f"Histogram of {column}")
        ax.set_xlabel(column)
        ax.set_ylabel("Frequency")
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(
            f"Failed to generate histogram for '{column}': {exc}"
        ) from exc


def distribution_plot(
    df: pd.DataFrame, column: str, bins: int = 30, figsize: Tuple[int, int] = DEFAULT_FIGSIZE
) -> plt.Figure:
    """
    Plot a histogram overlaid with a KDE curve to show the full distribution
    shape of a numeric column.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_numeric_column(df, column)
        data = _clean_series(df, column)

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        sns.histplot(data, bins=bins, kde=True, ax=ax, color="#4C72B0")
        ax.set_title(f"Distribution Plot of {column}")
        ax.set_xlabel(column)
        ax.set_ylabel("Frequency")
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(
            f"Failed to generate distribution plot for '{column}': {exc}"
        ) from exc


def kde_plot(
    df: pd.DataFrame, column: str, figsize: Tuple[int, int] = DEFAULT_FIGSIZE
) -> plt.Figure:
    """
    Plot a Kernel Density Estimate (KDE) curve for a numeric column.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_numeric_column(df, column)
        data = _clean_series(df, column)
        if data.shape[0] < 2:
            raise VisualizationError(
                f"At least two data points are required to estimate density for '{column}'."
            )

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        sns.kdeplot(data, ax=ax, fill=True, color="#DD8452")
        ax.set_title(f"KDE Plot of {column}")
        ax.set_xlabel(column)
        ax.set_ylabel("Density")
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(
            f"Failed to generate KDE plot for '{column}': {exc}"
        ) from exc


def box_plot(
    df: pd.DataFrame, column: str, figsize: Tuple[int, int] = DEFAULT_FIGSIZE
) -> plt.Figure:
    """
    Plot a box plot showing the median, quartiles, and outliers of a
    numeric column.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_numeric_column(df, column)
        data = _clean_series(df, column)

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        sns.boxplot(y=data, ax=ax, color="#64B5CD")
        ax.set_title(f"Box Plot of {column}")
        ax.set_ylabel(column)
        ax.grid(True, axis="y", alpha=0.3)
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(
            f"Failed to generate box plot for '{column}': {exc}"
        ) from exc


def violin_plot(
    df: pd.DataFrame, column: str, figsize: Tuple[int, int] = DEFAULT_FIGSIZE
) -> plt.Figure:
    """
    Plot a violin plot showing the full distribution shape and density of
    a numeric column.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_numeric_column(df, column)
        data = _clean_series(df, column)

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        sns.violinplot(y=data, ax=ax, color="#CCB974")
        ax.set_title(f"Violin Plot of {column}")
        ax.set_ylabel(column)
        ax.grid(True, axis="y", alpha=0.3)
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(
            f"Failed to generate violin plot for '{column}': {exc}"
        ) from exc


# ---------------------------------------------------------------------------
# Categorical plots
# ---------------------------------------------------------------------------

def bar_chart(
    df: pd.DataFrame, column: str, top_n: int = 20, figsize: Tuple[int, int] = DEFAULT_FIGSIZE
) -> plt.Figure:
    """
    Plot a bar chart of value counts for a column (numeric or categorical).

    Parameters
    ----------
    top_n : int, optional
        Limit the chart to the N most frequent categories (default 20),
        to keep the plot readable for high-cardinality columns.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_column(df, column)
        counts = df[column].dropna().value_counts().head(top_n)
        if counts.empty:
            raise VisualizationError(f"No valid data to plot for column '{column}'.")

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        sns.barplot(x=counts.index.astype(str), y=counts.values, ax=ax, color="#55A868")
        ax.set_title(f"Bar Chart of {column}")
        ax.set_xlabel(column)
        ax.set_ylabel("Count")
        ax.tick_params(axis="x", rotation=45, labelsize=9)
        ax.grid(True, axis="y", alpha=0.3)
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(
            f"Failed to generate bar chart for '{column}': {exc}"
        ) from exc


def count_plot(
    df: pd.DataFrame, column: str, top_n: int = 20, figsize: Tuple[int, int] = DEFAULT_FIGSIZE
) -> plt.Figure:
    """
    Plot the frequency of each category in a categorical column.

    Parameters
    ----------
    top_n : int, optional
        Limit the chart to the N most frequent categories (default 20).

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_column(df, column)
        data = df[column].dropna()
        if data.empty:
            raise VisualizationError(f"No valid data to plot for column '{column}'.")

        top_categories = data.value_counts().head(top_n).index
        filtered = data[data.isin(top_categories)]

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        sns.countplot(x=filtered, order=top_categories, ax=ax, color="#937860")
        ax.set_title(f"Count Plot of {column}")
        ax.set_xlabel(column)
        ax.set_ylabel("Count")
        ax.tick_params(axis="x", rotation=45, labelsize=9)
        ax.grid(True, axis="y", alpha=0.3)
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(
            f"Failed to generate count plot for '{column}': {exc}"
        ) from exc


def pie_chart(
    df: pd.DataFrame, column: str, top_n: int = 10, figsize: Tuple[int, int] = DEFAULT_FIGSIZE
) -> plt.Figure:
    """
    Plot a pie chart of category proportions for a column.

    Parameters
    ----------
    top_n : int, optional
        Limit the chart to the N most frequent categories (default 10),
        grouping keeps the chart readable for high-cardinality columns.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_column(df, column)
        counts = df[column].dropna().value_counts().head(top_n)
        if counts.empty:
            raise VisualizationError(f"No valid data to plot for column '{column}'.")

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        ax.pie(
            counts.values,
            labels=counts.index.astype(str),
            autopct="%1.1f%%",
            startangle=90,
            wedgeprops={"edgecolor": "white", "linewidth": 0.5},
        )
        ax.set_title(f"Pie Chart of {column}")
        ax.axis("equal")
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(
            f"Failed to generate pie chart for '{column}': {exc}"
        ) from exc


# ---------------------------------------------------------------------------
# Relationship plots
# ---------------------------------------------------------------------------

def line_chart(
    df: pd.DataFrame, x_column: str, y_column: str, figsize: Tuple[int, int] = DEFAULT_FIGSIZE
) -> plt.Figure:
    """
    Plot a line chart of ``y_column`` ordered by ``x_column``.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_column(df, x_column)
        _validate_numeric_column(df, y_column)

        plot_df = df[[x_column, y_column]].dropna()
        if plot_df.empty:
            raise VisualizationError(
                "No valid data points remain after removing missing values."
            )
        try:
            plot_df = plot_df.sort_values(by=x_column)
        except TypeError:
            # x_column has mixed/unorderable types — plot in original order.
            pass

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        ax.plot(
            plot_df[x_column], plot_df[y_column], marker="o", linewidth=1.5, color="#C44E52"
        )
        ax.set_title(f"Line Chart: {y_column} over {x_column}")
        ax.set_xlabel(x_column)
        ax.set_ylabel(y_column)
        ax.tick_params(axis="x", rotation=45, labelsize=9)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(
            f"Failed to generate line chart for '{x_column}' vs '{y_column}': {exc}"
        ) from exc


def scatter_plot(
    df: pd.DataFrame, x_column: str, y_column: str, figsize: Tuple[int, int] = DEFAULT_FIGSIZE
) -> plt.Figure:
    """
    Plot a scatter plot showing the relationship between two numeric
    columns.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_numeric_column(df, x_column)
        _validate_numeric_column(df, y_column)

        plot_df = df[[x_column, y_column]].dropna()
        if plot_df.empty:
            raise VisualizationError(
                "No valid data points remain after removing missing values."
            )

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        sns.scatterplot(data=plot_df, x=x_column, y=y_column, ax=ax, color="#8172B2", alpha=0.7)
        ax.set_title(f"Scatter Plot: {x_column} vs {y_column}")
        ax.set_xlabel(x_column)
        ax.set_ylabel(y_column)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(
            f"Failed to generate scatter plot for '{x_column}' vs '{y_column}': {exc}"
        ) from exc


def pair_plot(
    df: pd.DataFrame, columns: Optional[Iterable[str]] = None, hue: Optional[str] = None
) -> plt.Figure:
    """
    Plot pairwise relationships between all (or selected) numeric columns
    in a grid of scatter plots and histograms.

    Parameters
    ----------
    columns : iterable of str, optional
        Specific numeric columns to include. Defaults to all numeric
        columns in the DataFrame.
    hue : str, optional
        Categorical column used to color points by group.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_dataframe(df)
        subset = df if columns is None else df[list(columns)]
        numeric_df = subset.select_dtypes(include=[np.number])

        if numeric_df.shape[1] < 2:
            raise VisualizationError(
                "At least two numeric columns are required to generate a pair plot."
            )

        plot_columns = list(numeric_df.columns)
        if hue is not None:
            _validate_column(df, hue)
            plot_columns = plot_columns + [hue]

        plot_data = df[plot_columns].dropna()
        if plot_data.empty:
            raise VisualizationError("No valid data remains after removing missing values.")

        grid = sns.pairplot(plot_data, hue=hue, diag_kind="hist")
        grid.fig.suptitle("Pair Plot", y=1.02)
        return grid.fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(f"Failed to generate pair plot: {exc}") from exc


# ---------------------------------------------------------------------------
# Correlation plots
# ---------------------------------------------------------------------------

def heatmap(
    df: pd.DataFrame,
    columns: Optional[Iterable[str]] = None,
    method: str = "pearson",
    figsize: Tuple[int, int] = DEFAULT_WIDE_FIGSIZE,
) -> plt.Figure:
    """
    Plot a heatmap of the correlation between numeric columns.

    Parameters
    ----------
    columns : iterable of str, optional
        Specific columns to include. Defaults to all numeric columns.
    method : str, optional
        Correlation method: 'pearson', 'spearman', or 'kendall'.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_dataframe(df)
        subset = df if columns is None else df[list(columns)]
        numeric_df = subset.select_dtypes(include=[np.number])

        if numeric_df.shape[1] < 2:
            raise VisualizationError(
                "At least two numeric columns are required to generate a heatmap."
            )

        corr = numeric_df.corr(method=method)

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", ax=ax, square=True, cbar=True)
        ax.set_title("Correlation Heatmap")
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(f"Failed to generate heatmap: {exc}") from exc


def correlation_matrix(
    df: pd.DataFrame, method: str = "pearson", figsize: Tuple[int, int] = DEFAULT_WIDE_FIGSIZE
) -> plt.Figure:
    """
    Plot a lower-triangular correlation matrix between all numeric columns,
    annotated with correlation coefficients.

    Returns
    -------
    matplotlib.figure.Figure
    """
    try:
        _validate_dataframe(df)
        numeric_df = df.select_dtypes(include=[np.number])

        if numeric_df.shape[1] < 2:
            raise VisualizationError(
                "At least two numeric columns are required to compute a correlation matrix."
            )

        corr = numeric_df.corr(method=method)
        mask = np.triu(np.ones_like(corr, dtype=bool), k=1)

        fig = Figure(figsize=figsize)
        ax = fig.add_subplot(111)
        sns.heatmap(
            corr, mask=mask, annot=True, fmt=".2f", cmap="vlag", ax=ax, square=True, linewidths=0.5
        )
        ax.set_title(f"Correlation Matrix ({method.title()})")
        fig.tight_layout()
        return fig
    except VisualizationError:
        raise
    except Exception as exc:
        raise VisualizationError(f"Failed to generate correlation matrix: {exc}") from exc
