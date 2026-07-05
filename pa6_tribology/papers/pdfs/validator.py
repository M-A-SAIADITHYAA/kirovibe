"""
validator.py
------------
Validates a single raw CSV file against the PA6 tribology schema.

Checks performed
----------------
1. All required columns are present.
2. No missing values in non-nullable columns.
3. Categorical columns contain only allowed values.
4. Numeric columns fall within defined valid ranges.

Output
------
- Prints a validation report to stdout (total rows, passing, failing, per-row
  details for every failure).
- Writes a <basename>_validated.csv next to the input file with two appended
  columns: `validation_status` ("pass" | "fail") and `validation_notes`
  (semicolon-separated list of issues, empty string if none).

Usage
-----
    python src/validator.py data/raw/UNAL2012.csv
"""

import sys
import os
import pandas as pd

# Allow running from either the project root or the src/ directory
_SRC_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_SRC_DIR)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from schema import REQUIRED_COLUMNS, ALLOWED_VALUES, NUMERIC_RANGES, NULLABLE_COLUMNS


# ---------------------------------------------------------------------------
# Core validation logic
# ---------------------------------------------------------------------------

def validate_row(row: pd.Series, row_number: int) -> list[str]:
    """
    Validate a single DataFrame row.

    Parameters
    ----------
    row : pd.Series
        One row from the raw CSV.
    row_number : int
        1-based row index for human-readable reporting.

    Returns
    -------
    list[str]
        List of issue strings.  Empty list means the row is valid.
    """
    issues = []

    # --- 1. Missing values in non-nullable columns --------------------------
    for col in REQUIRED_COLUMNS:
        if col in NULLABLE_COLUMNS:
            continue  # allowed to be empty
        if col not in row.index:
            continue  # missing column handled at file level, not row level
        val = row[col]
        if pd.isna(val) or str(val).strip() == "":
            issues.append(f"row {row_number}: '{col}' is missing/empty")

    # --- 2. Categorical columns ---------------------------------------------
    for col, allowed in ALLOWED_VALUES.items():
        if col not in row.index:
            continue
        val = row[col]
        if pd.isna(val) or str(val).strip() == "":
            if col not in NULLABLE_COLUMNS:
                # already flagged above; skip duplicate
                pass
            continue
        str_val = str(val).strip()
        if str_val not in allowed:
            sorted_allowed = sorted(allowed)
            issues.append(
                f"row {row_number}: {col}='{str_val}' not in allowed list "
                f"{sorted_allowed}"
            )

    # --- 3. Numeric range checks --------------------------------------------
    for col, (lo, hi) in NUMERIC_RANGES.items():
        if col not in row.index:
            continue
        val = row[col]
        if pd.isna(val):
            if col not in NULLABLE_COLUMNS:
                # already reported under missing check
                pass
            continue
        try:
            num = float(val)
        except (ValueError, TypeError):
            issues.append(
                f"row {row_number}: {col}='{val}' cannot be parsed as a number"
            )
            continue
        if num < lo:
            issues.append(
                f"row {row_number}: {col}={num} is below minimum {lo}"
            )
        elif num > hi:
            issues.append(
                f"row {row_number}: {col}={num} exceeds maximum {hi}"
            )

    return issues


def validate_file(csv_path: str) -> tuple[pd.DataFrame, list[list[str]]]:
    """
    Load a raw CSV and validate every row.

    Parameters
    ----------
    csv_path : str
        Path to the raw CSV file.

    Returns
    -------
    (df, row_issues) : tuple
        df          : Original DataFrame (unchanged).
        row_issues  : List of issue-lists, one per row (index-aligned).
    """
    df = pd.read_csv(csv_path, dtype=str)

    # ---- check required columns -------------------------------------------
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    extra_cols   = [c for c in df.columns if c not in REQUIRED_COLUMNS
                    and c not in ("validation_status", "validation_notes")]

    if missing_cols:
        print(f"\n[ERROR] Missing required columns: {missing_cols}")
        print("Validation cannot proceed until all required columns are present.")
        sys.exit(1)

    if extra_cols:
        print(f"[WARNING] Unexpected extra columns found (will be kept): {extra_cols}")

    # ---- row-level validation ---------------------------------------------
    row_issues: list[list[str]] = []
    for idx, row in df.iterrows():
        row_number = idx + 2   # +1 for 0-index, +1 for header row in file
        issues = validate_row(row, row_number)
        row_issues.append(issues)

    return df, row_issues


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def print_report(csv_path: str, df: pd.DataFrame, row_issues: list[list[str]]) -> None:
    """Print a human-readable validation report to stdout."""
    total   = len(df)
    failing = sum(1 for issues in row_issues if issues)
    passing = total - failing

    print("\n" + "=" * 65)
    print(f"VALIDATION REPORT — {os.path.basename(csv_path)}")
    print("=" * 65)
    print(f"  Total rows   : {total}")
    print(f"  Passing rows : {passing}")
    print(f"  Failing rows : {failing}")

    if failing == 0:
        print("\n  ✓ All rows passed validation.")
    else:
        print(f"\n  Failing row details ({failing} rows):")
        print("  " + "-" * 61)
        for issues in row_issues:
            for msg in issues:
                print(f"  ✗ {msg}")

    print("=" * 65 + "\n")


# ---------------------------------------------------------------------------
# Write validated CSV
# ---------------------------------------------------------------------------

def write_validated_csv(
    csv_path: str,
    df: pd.DataFrame,
    row_issues: list[list[str]],
) -> str:
    """
    Append `validation_status` and `validation_notes` columns, then write
    a _validated.csv file next to the original.

    Returns
    -------
    str
        Path to the written validated CSV.
    """
    out_df = df.copy()
    statuses = []
    notes    = []

    for issues in row_issues:
        if issues:
            statuses.append("fail")
            # strip the leading "row N: " prefix for the notes column
            clean = [i.split(": ", 1)[1] if ": " in i else i for i in issues]
            notes.append("; ".join(clean))
        else:
            statuses.append("pass")
            notes.append("")

    out_df["validation_status"] = statuses
    out_df["validation_notes"]  = notes

    base, _ = os.path.splitext(csv_path)
    out_path = base + "_validated.csv"
    out_df.to_csv(out_path, index=False)
    print(f"[validator] Validated file written to: {out_path}")
    return out_path


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) < 2:
        print("Usage: python src/validator.py data/raw/<PAPER_ID>.csv")
        sys.exit(1)

    csv_path = sys.argv[1]

    if not os.path.isfile(csv_path):
        print(f"[ERROR] File not found: {csv_path}")
        sys.exit(1)

    print(f"\n[validator] Reading: {csv_path}")
    df, row_issues = validate_file(csv_path)
    print_report(csv_path, df, row_issues)
    write_validated_csv(csv_path, df, row_issues)


if __name__ == "__main__":
    main()
