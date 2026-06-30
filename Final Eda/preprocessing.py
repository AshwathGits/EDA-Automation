"""
preprocessing.py
================
InsightFlow AI – EDA Automation Application
Data Preprocessing Module

Provides a complete, modular suite of preprocessing utilities covering:
  - Dataset inspection
  - Missing value analysis and imputation
  - Duplicate handling
  - Data cleaning
  - Feature scaling
  - Categorical encoding
  - Outlier detection and removal
  - Dataset export

Design contract
---------------
* Every function accepts a Pandas DataFrame as its primary argument.
* Functions that modify data return a *new* DataFrame (no in-place mutation of
  the caller's object).
* Functions that compute metadata return a plain Python object (dict, int,
  list, …) rather than printing to stdout.
* No GUI, no file I/O inside functions (except save_dataset), no input() calls.

Dependencies: pandas, numpy, scikit-learn
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Tuple, Union

import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder, MinMaxScaler, StandardScaler

# ---------------------------------------------------------------------------
# Type alias for readability
# ---------------------------------------------------------------------------
DataFrameOrError = pd.DataFrame


# ===========================================================================
# 1. DATASET INFORMATION
# ===========================================================================

def dataset_info(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Return a structured summary of the DataFrame's core properties.

    Parameters
    ----------
    df : pd.DataFrame
        The dataset to inspect.

    Returns
    -------
    dict
        Keys: 'shape', 'columns', 'dtypes', 'missing_total',
              'duplicate_count', 'memory_usage_kb'.

    Raises
    ------
    TypeError
        If *df* is not a Pandas DataFrame.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    return {
        "shape": df.shape,
        "columns": df.columns.tolist(),
        "dtypes": df.dtypes.apply(str).to_dict(),
        "missing_total": int(df.isnull().sum().sum()),
        "duplicate_count": int(df.duplicated().sum()),
        "memory_usage_kb": round(df.memory_usage(deep=True).sum() / 1024, 3),
    }


def dataset_shape(df: pd.DataFrame) -> Tuple[int, int]:
    """
    Return the (rows, columns) dimensions of the DataFrame.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    tuple of int
        (number_of_rows, number_of_columns)

    Raises
    ------
    TypeError
        If *df* is not a Pandas DataFrame.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    return df.shape


def dataset_columns(df: pd.DataFrame) -> List[str]:
    """
    Return a list of all column names in the DataFrame.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    list of str

    Raises
    ------
    TypeError
        If *df* is not a Pandas DataFrame.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    return df.columns.tolist()


def dataset_datatypes(df: pd.DataFrame) -> Dict[str, str]:
    """
    Return a mapping of column name → dtype string for every column.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    dict
        {column_name: dtype_as_string, …}

    Raises
    ------
    TypeError
        If *df* is not a Pandas DataFrame.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    return df.dtypes.apply(str).to_dict()


def dataset_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Return a rich per-column summary table combining descriptive statistics,
    missing value counts, and unique-value counts.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    pd.DataFrame
        Columns: dtype | non_null | missing | missing_pct | unique |
                 mean | std | min | 25% | 50% | 75% | max
        Numeric aggregates are NaN for non-numeric columns.

    Raises
    ------
    TypeError
        If *df* is not a Pandas DataFrame.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    n_rows = len(df)
    records = []

    for col in df.columns:
        series = df[col]
        missing = int(series.isnull().sum())
        base = {
            "column": col,
            "dtype": str(series.dtype),
            "non_null": n_rows - missing,
            "missing": missing,
            "missing_pct": round(missing / n_rows * 100, 2) if n_rows else 0.0,
            "unique": int(series.nunique(dropna=True)),
        }

        # Numeric aggregates (only for numeric columns)
        if pd.api.types.is_numeric_dtype(series):
            desc = series.describe()
            base.update({
                "mean": round(desc.get("mean", np.nan), 4),
                "std":  round(desc.get("std",  np.nan), 4),
                "min":  desc.get("min",  np.nan),
                "25%":  desc.get("25%",  np.nan),
                "50%":  desc.get("50%",  np.nan),
                "75%":  desc.get("75%",  np.nan),
                "max":  desc.get("max",  np.nan),
            })
        else:
            base.update(
                {k: np.nan for k in ("mean", "std", "min", "25%", "50%", "75%", "max")}
            )

        records.append(base)

    summary_df = pd.DataFrame(records).set_index("column")
    return summary_df


# ===========================================================================
# 2. MISSING VALUES
# ===========================================================================

def missing_values(df: pd.DataFrame) -> pd.Series:
    """
    Return the count of missing values per column.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    pd.Series
        Index = column names; values = missing-value counts (int).
        Only columns with at least one missing value are included.

    Raises
    ------
    TypeError
        If *df* is not a Pandas DataFrame.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    counts = df.isnull().sum()
    return counts[counts > 0]


def missing_percentage(df: pd.DataFrame) -> pd.Series:
    """
    Return the percentage of missing values per column.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    pd.Series
        Index = column names; values = percentage (float, 0–100).
        Only columns with at least one missing value are included.

    Raises
    ------
    TypeError
        If *df* is not a Pandas DataFrame.
    ValueError
        If the DataFrame has zero rows.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")
    if len(df) == 0:
        raise ValueError("DataFrame is empty; cannot compute percentages.")

    pct = (df.isnull().sum() / len(df)) * 100
    pct = pct[pct > 0].round(2)
    return pct


def fill_mean(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """
    Fill missing values in *column* with the column's arithmetic mean.

    Only applicable to numeric columns.

    Parameters
    ----------
    df : pd.DataFrame
    column : str
        Name of the column to impute.

    Returns
    -------
    pd.DataFrame
        A copy of *df* with missing values filled.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame, or *column* is not numeric.
    KeyError
        If *column* does not exist in *df*.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")
    if column not in df.columns:
        raise KeyError(f"Column '{column}' not found in DataFrame.")
    if not pd.api.types.is_numeric_dtype(df[column]):
        raise TypeError(
            f"Column '{column}' is not numeric (dtype={df[column].dtype}). "
            "Use fill_mode() for categorical columns."
        )

    result = df.copy()
    mean_val = result[column].mean()
    result[column] = result[column].fillna(mean_val)
    return result


def fill_median(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """
    Fill missing values in *column* with the column's median.

    Preferred over fill_mean() when the column is skewed or contains outliers.

    Parameters
    ----------
    df : pd.DataFrame
    column : str

    Returns
    -------
    pd.DataFrame
        A copy of *df* with missing values filled.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame, or *column* is not numeric.
    KeyError
        If *column* does not exist in *df*.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")
    if column not in df.columns:
        raise KeyError(f"Column '{column}' not found in DataFrame.")
    if not pd.api.types.is_numeric_dtype(df[column]):
        raise TypeError(
            f"Column '{column}' is not numeric (dtype={df[column].dtype})."
        )

    result = df.copy()
    median_val = result[column].median()
    result[column] = result[column].fillna(median_val)
    return result


def fill_mode(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """
    Fill missing values in *column* with the column's mode (most frequent value).

    Works for both numeric and categorical columns. If multiple modes exist,
    the first (smallest / alphabetically first) is used.

    Parameters
    ----------
    df : pd.DataFrame
    column : str

    Returns
    -------
    pd.DataFrame
        A copy of *df* with missing values filled.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    KeyError
        If *column* does not exist in *df*.
    ValueError
        If *column* contains no non-null values (mode cannot be computed).
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")
    if column not in df.columns:
        raise KeyError(f"Column '{column}' not found in DataFrame.")

    mode_series = df[column].mode()
    if mode_series.empty:
        raise ValueError(
            f"Column '{column}' has no non-null values; mode cannot be computed."
        )

    result = df.copy()
    mode_val = mode_series.iloc[0]
    result[column] = result[column].fillna(mode_val)
    return result


def fill_custom(df: pd.DataFrame, column: str, value: Any) -> pd.DataFrame:
    """
    Fill missing values in *column* with a caller-supplied constant *value*.

    Parameters
    ----------
    df : pd.DataFrame
    column : str
    value : any scalar
        The constant to substitute for NaN entries.

    Returns
    -------
    pd.DataFrame
        A copy of *df* with missing values filled.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    KeyError
        If *column* does not exist in *df*.
    ValueError
        If *value* is None (use a meaningful fill value instead).
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")
    if column not in df.columns:
        raise KeyError(f"Column '{column}' not found in DataFrame.")
    if value is None:
        raise ValueError(
            "fill_custom() does not accept None as a fill value. "
            "Use drop_missing_rows() to remove nulls instead."
        )

    result = df.copy()
    result[column] = result[column].fillna(value)
    return result


def drop_missing_rows(df: pd.DataFrame) -> pd.DataFrame:
    """
    Drop every row that contains at least one missing value.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    pd.DataFrame
        A copy of *df* with incomplete rows removed, index reset.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    return df.dropna(axis=0).reset_index(drop=True)


def drop_missing_columns(df: pd.DataFrame, threshold: float = 0.5) -> pd.DataFrame:
    """
    Drop columns whose fraction of missing values exceeds *threshold*.

    Parameters
    ----------
    df : pd.DataFrame
    threshold : float, default 0.5
        Columns with a missing-value rate strictly above this value are removed.
        Must be in the range (0, 1].

    Returns
    -------
    pd.DataFrame
        A copy of *df* with high-missingness columns removed.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    ValueError
        If *threshold* is not in (0, 1].
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")
    if not (0 < threshold <= 1):
        raise ValueError(f"threshold must be in (0, 1]; got {threshold}.")

    missing_frac = df.isnull().mean()
    cols_to_keep = missing_frac[missing_frac <= threshold].index.tolist()
    return df[cols_to_keep].copy()


# ===========================================================================
# 3. DUPLICATE HANDLING
# ===========================================================================

def duplicate_count(df: pd.DataFrame) -> int:
    """
    Return the number of fully duplicate rows in *df*.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    int
        Count of duplicate rows (rows after the first occurrence).

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    return int(df.duplicated().sum())


def remove_duplicates(df: pd.DataFrame, keep: str = "first") -> pd.DataFrame:
    """
    Remove duplicate rows from *df*, keeping the first occurrence by default.

    Parameters
    ----------
    df : pd.DataFrame
    keep : {'first', 'last', False}, default 'first'
        Passed directly to pd.DataFrame.drop_duplicates().
        Use False to drop *all* copies of duplicated rows.

    Returns
    -------
    pd.DataFrame
        A copy of *df* with duplicates removed, index reset.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    ValueError
        If *keep* is not one of the accepted values.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")
    if keep not in ("first", "last", False):
        raise ValueError(f"keep must be 'first', 'last', or False; got {keep!r}.")

    return df.drop_duplicates(keep=keep).reset_index(drop=True)


# ===========================================================================
# 4. DATA CLEANING
# ===========================================================================

def rename_column(df: pd.DataFrame, old_name: str, new_name: str) -> pd.DataFrame:
    """
    Rename a single column in *df*.

    Parameters
    ----------
    df : pd.DataFrame
    old_name : str
        Current column name.
    new_name : str
        Desired column name.

    Returns
    -------
    pd.DataFrame
        A copy of *df* with the column renamed.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame, or names are not strings.
    KeyError
        If *old_name* does not exist in *df*.
    ValueError
        If *new_name* already exists in *df* (prevents silent overwrites).
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")
    if not isinstance(old_name, str) or not isinstance(new_name, str):
        raise TypeError("Both old_name and new_name must be strings.")
    if old_name not in df.columns:
        raise KeyError(f"Column '{old_name}' not found in DataFrame.")
    if new_name in df.columns and new_name != old_name:
        raise ValueError(
            f"Column '{new_name}' already exists. Choose a different name."
        )

    return df.rename(columns={old_name: new_name})


def change_datatype(
    df: pd.DataFrame, column: str, datatype: Union[str, type]
) -> pd.DataFrame:
    """
    Cast *column* to the specified *datatype*.

    Parameters
    ----------
    df : pd.DataFrame
    column : str
    datatype : str or Python type
        Any value accepted by pd.Series.astype(), e.g. 'int64', 'float32',
        'str', 'category', int, float.

    Returns
    -------
    pd.DataFrame
        A copy of *df* with the column recast.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    KeyError
        If *column* does not exist.
    ValueError
        If the cast fails (e.g. converting non-numeric strings to int).
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")
    if column not in df.columns:
        raise KeyError(f"Column '{column}' not found in DataFrame.")

    result = df.copy()
    try:
        result[column] = result[column].astype(datatype)
    except (ValueError, TypeError) as exc:
        raise ValueError(
            f"Cannot cast column '{column}' to {datatype!r}: {exc}"
        ) from exc

    return result


# ===========================================================================
# 5. FEATURE SCALING
# ===========================================================================

def normalize(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply Min-Max normalization to all numeric columns, scaling values to [0, 1].

    Non-numeric columns are left unchanged.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    pd.DataFrame
        A copy of *df* with numeric columns normalized.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    ValueError
        If *df* contains no numeric columns.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not numeric_cols:
        raise ValueError("DataFrame contains no numeric columns to normalize.")

    result = df.copy()
    scaler = MinMaxScaler()
    result[numeric_cols] = scaler.fit_transform(result[numeric_cols])
    return result


def standardize(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply Z-score standardization to all numeric columns (mean=0, std=1).

    Non-numeric columns are left unchanged.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    pd.DataFrame
        A copy of *df* with numeric columns standardized.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    ValueError
        If *df* contains no numeric columns.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not numeric_cols:
        raise ValueError("DataFrame contains no numeric columns to standardize.")

    result = df.copy()
    scaler = StandardScaler()
    result[numeric_cols] = scaler.fit_transform(result[numeric_cols])
    return result


# ===========================================================================
# 6. ENCODING
# ===========================================================================

def label_encode(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """
    Apply scikit-learn LabelEncoder to *column*, replacing string/category
    values with integer codes (0, 1, 2, …).

    Parameters
    ----------
    df : pd.DataFrame
    column : str

    Returns
    -------
    pd.DataFrame
        A copy of *df* with *column* integer-encoded.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    KeyError
        If *column* does not exist.
    TypeError
        If *column* is already numeric (encoding is unnecessary).
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")
    if column not in df.columns:
        raise KeyError(f"Column '{column}' not found in DataFrame.")
    if pd.api.types.is_numeric_dtype(df[column]):
        raise TypeError(
            f"Column '{column}' is already numeric; label encoding is not required."
        )

    result = df.copy()
    le = LabelEncoder()

    non_null_mask = result[column].notna()
    encoded_values = le.fit_transform(
        result.loc[non_null_mask, column].astype(str)
    )

    # Cast to nullable integer so NaN rows survive alongside integer codes.
    # This is required in pandas >= 3.x which enforces strict native str dtypes.
    result[column] = pd.array([None] * len(result), dtype="Int64")
    result.loc[non_null_mask, column] = encoded_values
    return result


def one_hot_encode(df: pd.DataFrame, drop_first: bool = False) -> pd.DataFrame:
    """
    Apply one-hot encoding to *all* object/category columns in *df*.

    Parameters
    ----------
    df : pd.DataFrame
    drop_first : bool, default False
        If True, drop the first dummy variable per column to avoid
        multicollinearity (useful before linear models).

    Returns
    -------
    pd.DataFrame
        A copy of *df* with categorical columns expanded into dummy variables.
        Numeric columns are unchanged.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    ValueError
        If no categorical/object columns are found.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    # pandas >= 3.x: native 'str' dtype is separate from 'object'; include both.
    cat_cols = df.select_dtypes(include=["object", "category", "str"]).columns.tolist()
    if not cat_cols:
        raise ValueError(
            "No object/category columns found; one-hot encoding has nothing to do."
        )

    return pd.get_dummies(df, columns=cat_cols, drop_first=drop_first)


# ===========================================================================
# 7. OUTLIER DETECTION & REMOVAL
# ===========================================================================

def detect_outliers_iqr(df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """
    Detect outliers in every numeric column using the IQR (Tukey fence) method.

    An observation is an outlier if it falls below Q1 − 1.5·IQR or
    above Q3 + 1.5·IQR.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    dict
        {column_name: {'Q1': float, 'Q3': float, 'IQR': float,
                        'lower_fence': float, 'upper_fence': float,
                        'outlier_count': int, 'outlier_indices': list}}
        Only numeric columns are included.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    ValueError
        If *df* contains no numeric columns.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not numeric_cols:
        raise ValueError("No numeric columns found for IQR outlier detection.")

    report = {}
    for col in numeric_cols:
        series = df[col].dropna()
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        outlier_mask = (df[col] < lower) | (df[col] > upper)
        outlier_indices = df.index[outlier_mask].tolist()

        report[col] = {
            "Q1": round(q1, 4),
            "Q3": round(q3, 4),
            "IQR": round(iqr, 4),
            "lower_fence": round(lower, 4),
            "upper_fence": round(upper, 4),
            "outlier_count": len(outlier_indices),
            "outlier_indices": outlier_indices,
        }

    return report


def remove_outliers_iqr(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove rows containing IQR outliers in *any* numeric column.

    Uses the same Tukey fence method as detect_outliers_iqr().

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    pd.DataFrame
        A copy of *df* with outlier rows removed, index reset.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    ValueError
        If *df* contains no numeric columns.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not numeric_cols:
        raise ValueError("No numeric columns found for IQR outlier removal.")

    mask = pd.Series(True, index=df.index)   # keep-mask; start with all True
    for col in numeric_cols:
        q1 = df[col].quantile(0.25)
        q3 = df[col].quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        col_mask = df[col].between(lower, upper, inclusive="both") | df[col].isna()
        mask = mask & col_mask

    return df[mask].reset_index(drop=True)


# ===========================================================================
# 8. SAVE DATASET
# ===========================================================================

def save_dataset(
    df: pd.DataFrame,
    filename: str,
    index: bool = False,
) -> str:
    """
    Save *df* to a file. The output format is inferred from *filename*'s
    extension (.csv, .xlsx, .json, .parquet).

    Parameters
    ----------
    df : pd.DataFrame
    filename : str
        Target file path including extension.
    index : bool, default False
        Whether to write the row index to the file.

    Returns
    -------
    str
        Absolute path of the saved file.

    Raises
    ------
    TypeError
        If *df* is not a DataFrame.
    ValueError
        If the file extension is not supported.
    OSError
        If the directory cannot be created or the file cannot be written.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pd.DataFrame, got {type(df).__name__}.")

    ext = os.path.splitext(filename)[-1].lower()
    supported = {".csv", ".xlsx", ".json", ".parquet"}
    if ext not in supported:
        raise ValueError(
            f"Unsupported extension '{ext}'. Choose from: {sorted(supported)}."
        )

    # Ensure the parent directory exists
    parent = os.path.dirname(os.path.abspath(filename))
    os.makedirs(parent, exist_ok=True)

    try:
        if ext == ".csv":
            df.to_csv(filename, index=index)
        elif ext == ".xlsx":
            df.to_excel(filename, index=index, engine="openpyxl")
        elif ext == ".json":
            df.to_json(filename, orient="records", indent=2)
        elif ext == ".parquet":
            df.to_parquet(filename, index=index, engine="pyarrow")
    except Exception as exc:
        raise OSError(f"Failed to save dataset to '{filename}': {exc}") from exc

    return os.path.abspath(filename)


# ===========================================================================
# TESTING  (only runs when the script is executed directly)
# ===========================================================================

if __name__ == "__main__":
    import traceback

    # ── Build a realistic test DataFrame ────────────────────────────────────
    np.random.seed(42)
    n = 120

    raw_data = {
        "Age":        np.where(
                          np.random.rand(n) < 0.07,
                          np.nan,
                          np.random.randint(22, 65, n).astype(float)
                      ),
        "Salary":     np.where(
                          np.random.rand(n) < 0.05,
                          np.nan,
                          np.random.normal(55_000, 15_000, n)
                      ),
        "Department": np.random.choice(
                          ["Engineering", "Sales", "HR", "Marketing", None],
                          n,
                          p=[0.35, 0.25, 0.20, 0.15, 0.05]
                      ),
        "Experience": np.random.randint(1, 20, n).astype(float),
        "Score":      np.random.uniform(0, 100, n),
        "JoinYear":   np.random.randint(2010, 2024, n),
        "Email":      np.where(np.random.rand(n) < 0.6, None, "user@company.com"),
    }

    # Add a few extreme outliers manually
    raw_data["Salary"][5]  = 500_000   # extreme high
    raw_data["Salary"][10] = -10_000   # extreme low
    raw_data["Age"][20]    = 120       # impossible age

    sample_df = pd.DataFrame(raw_data)

    # Add duplicate rows
    sample_df = pd.concat(
        [sample_df, sample_df.iloc[:5]], ignore_index=True
    )

    # ── Helper to pretty-print section headers ───────────────────────────────
    SEP = "─" * 65

    def header(title: str) -> None:
        print(f"\n{SEP}\n  {title}\n{SEP}")

    def run(label: str, func, *args, **kwargs):
        """Execute *func*, print label + result or traceback."""
        try:
            result = func(*args, **kwargs)
            print(f"\n▸ {label}")
            if isinstance(result, pd.DataFrame):
                print(result.to_string())
            elif isinstance(result, pd.Series):
                print(result.to_string())
            elif isinstance(result, dict):
                for k, v in result.items():
                    print(f"    {k}: {v}")
            else:
                print(f"    {result}")
        except Exception:
            print(f"\n▸ {label}  [ERROR]")
            traceback.print_exc()

    # ──────────────────────────────────────────────────────────────────────────
    header("1 · DATASET INFORMATION")
    run("dataset_info()",       dataset_info,       sample_df)
    run("dataset_shape()",      dataset_shape,      sample_df)
    run("dataset_columns()",    dataset_columns,    sample_df)
    run("dataset_datatypes()",  dataset_datatypes,  sample_df)
    run("dataset_summary()",    dataset_summary,    sample_df)

    # ──────────────────────────────────────────────────────────────────────────
    header("2 · MISSING VALUES")
    run("missing_values()",     missing_values,     sample_df)
    run("missing_percentage()", missing_percentage, sample_df)
    run("fill_mean(Age)",       fill_mean,          sample_df, "Age")
    run("fill_median(Salary)",  fill_median,        sample_df, "Salary")
    run("fill_mode(Department)",fill_mode,          sample_df, "Department")
    run("fill_custom(Email,'N/A')", fill_custom,    sample_df, "Email", "N/A")
    run("drop_missing_rows()",  drop_missing_rows,  sample_df)
    run("drop_missing_columns(threshold=0.4)",
        drop_missing_columns, sample_df, threshold=0.4)

    # ──────────────────────────────────────────────────────────────────────────
    header("3 · DUPLICATE HANDLING")
    run("duplicate_count()",    duplicate_count,    sample_df)
    run("remove_duplicates()",  remove_duplicates,  sample_df)

    # ──────────────────────────────────────────────────────────────────────────
    header("4 · DATA CLEANING")
    run("rename_column(JoinYear→YearJoined)",
        rename_column, sample_df, "JoinYear", "YearJoined")
    run("change_datatype(Age → int64)",
        change_datatype, drop_missing_rows(sample_df), "Age", "int64")

    # ──────────────────────────────────────────────────────────────────────────
    header("5 · FEATURE SCALING")
    clean = drop_missing_rows(sample_df)
    run("normalize()",          normalize,          clean)
    run("standardize()",        standardize,        clean)

    # ──────────────────────────────────────────────────────────────────────────
    header("6 · ENCODING")
    run("label_encode(Department)",
        label_encode, fill_mode(sample_df, "Department"), "Department")
    run("one_hot_encode()",
        one_hot_encode, fill_mode(sample_df, "Department"))

    # ──────────────────────────────────────────────────────────────────────────
    header("7 · OUTLIER DETECTION & REMOVAL  (IQR)")
    run("detect_outliers_iqr()", detect_outliers_iqr, sample_df)
    run("remove_outliers_iqr()",
        remove_outliers_iqr, sample_df)

    # ──────────────────────────────────────────────────────────────────────────
    header("8 · SAVE DATASET")
    run("save_dataset(.csv)",
        save_dataset, clean, "/tmp/insightflow_clean.csv")
    run("save_dataset(.json)",
        save_dataset, clean, "/tmp/insightflow_clean.json")

    # ──────────────────────────────────────────────────────────────────────────
    header("9 · EXCEPTION HANDLING CHECKS")

    def expect_error(label: str, exc_type: type, func, *args, **kwargs) -> None:
        try:
            func(*args, **kwargs)
            print(f"\n▸ {label}  ✗ Expected {exc_type.__name__} but none raised")
        except exc_type as e:
            print(f"\n▸ {label}  ✓ Correctly raised {exc_type.__name__}: {e}")
        except Exception as e:
            print(f"\n▸ {label}  ✗ Wrong exception type {type(e).__name__}: {e}")

    expect_error("fill_mean on non-numeric col",
                 TypeError, fill_mean, sample_df, "Department")
    expect_error("fill_median on missing col",
                 KeyError, fill_median, sample_df, "NonExistentColumn")
    expect_error("fill_custom with None value",
                 ValueError, fill_custom, sample_df, "Age", None)
    expect_error("change_datatype bad cast",
                 ValueError, change_datatype, sample_df, "Department", "int64")
    expect_error("label_encode on numeric col",
                 TypeError, label_encode, sample_df, "Age")
    expect_error("save_dataset bad extension",
                 ValueError, save_dataset, sample_df, "output.txt")
    expect_error("normalize on non-DataFrame",
                 TypeError, normalize, [1, 2, 3])
    expect_error("rename_column duplicate name",
                 ValueError, rename_column, sample_df, "Age", "Salary")

    print(f"\n{SEP}\n  All tests complete.\n{SEP}\n")