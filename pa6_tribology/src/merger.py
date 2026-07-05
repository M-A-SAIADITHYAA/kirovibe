"""
merger.py
---------
Scans all CSVs in data/raw/, runs the validator on each one, merges only the
rows that pass validation into data/processed/master_dataset.csv, and prints
a comprehensive summary report.

Summary report includes
-----------------------
- Papers merged / skipped
- Total rows processed, rows accepted, rows rejected
- Which papers had rejections (with counts)
- Columns with the most missing values in the final dataset
- COF range and wear_rate_mm3Nm range in the final dataset

Usage
-----
    python src/merger.py
"""

import sys
import os
import glob
from datetime import date

import pandas as pd

# Allow running from either the project root or the src/ directory
_SRC_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_SRC_DIR)
for _p in (_SRC_DIR, _PROJECT_ROOT, os.path.join(_PROJECT_ROOT, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from schema import REQUIRED_COLUMNS
from validator import validate_file


# ---------------------------------------------------------------------------
# Paths (relative to project root)
# ---------------------------------------------------------------------------

RAW_DIR        = os.path.join(_PROJECT_ROOT, "data", "raw")
PROCESSED_DIR  = os.path.join(_PROJECT_ROOT, "data", "processed")
MASTER_CSV     = os.path.join(PROCESSED_DIR, "master_dataset.csv")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _passing_rows(df: pd.DataFrame, row_issues: list[list[str]]) -> pd.DataFrame:
    """Return only the rows that had zero validation issues."""
    mask = [len(issues) == 0 for issues in row_issues]
    return df[mask].copy()


def _print_separator(char: str = "=", width: int = 65) -> None:
    print(char * width)


# ---------------------------------------------------------------------------
# Main merge logic
# ---------------------------------------------------------------------------

def merge_all() -> None:
    # ---- discover raw CSVs -------------------------------------------------
    # Exclude any *_validated.csv files that the validator already wrote
    all_csvs = sorted(
        p for p in glob.glob(os.path.join(RAW_DIR, "*.csv"))
        if not p.endswith("_validated.csv")
    )

    if not all_csvs:
        print(f"[merger] No raw CSV files found in {RAW_DIR}. Nothing to merge.")
        return

    print(f"\n[merger] Found {len(all_csvs)} raw CSV(s) in {RAW_DIR}")

    # ---- per-paper stats ---------------------------------------------------
    paper_stats: list[dict] = []
    passing_frames: list[pd.DataFrame] = []

    for csv_path in all_csvs:
        paper_id = os.path.splitext(os.path.basename(csv_path))[0]
        print(f"\n[merger] Validating: {paper_id} …")

        try:
            df, row_issues = validate_file(csv_path)
        except SystemExit:
            # validate_file exits on missing columns; treat entire file as rejected
            paper_stats.append({
                "paper_id":     paper_id,
                "total_rows":   0,
                "accepted":     0,
                "rejected":     0,
                "status":       "schema_error",
            })
            print(f"  ✗ {paper_id} skipped — schema error (missing required columns)")
            continue

        total    = len(df)
        passing  = _passing_rows(df, row_issues)
        accepted = len(passing)
        rejected = total - accepted

        paper_stats.append({
            "paper_id":   paper_id,
            "total_rows": total,
            "accepted":   accepted,
            "rejected":   rejected,
            "status":     "merged" if accepted > 0 else "no_passing_rows",
        })

        if accepted > 0:
            passing_frames.append(passing)
            print(f"  ✓ {paper_id}: {accepted}/{total} rows accepted")
        else:
            print(f"  ✗ {paper_id}: 0/{total} rows accepted — not merged")

    # ---- build master dataset ---------------------------------------------
    if not passing_frames:
        print("\n[merger] No passing rows found across all files. Master dataset not created.")
        return

    master_df = pd.concat(passing_frames, ignore_index=True)

    # Add date_added column (ISO 8601 format)
    master_df["date_added"] = date.today().isoformat()

    # Ensure column order: required columns first, then any extras, then date_added
    ordered_cols = [c for c in REQUIRED_COLUMNS if c in master_df.columns]
    extra_cols   = [c for c in master_df.columns
                    if c not in REQUIRED_COLUMNS and c != "date_added"]
    final_cols   = ordered_cols + extra_cols + ["date_added"]
    master_df    = master_df[final_cols]

    os.makedirs(PROCESSED_DIR, exist_ok=True)
    master_df.to_csv(MASTER_CSV, index=False)
    print(f"\n[merger] Master dataset written to: {MASTER_CSV}")

    # ---- summary report ----------------------------------------------------
    _print_separator()
    print("MERGER SUMMARY REPORT")
    _print_separator()

    total_papers   = len(paper_stats)
    merged_papers  = sum(1 for s in paper_stats if s["status"] == "merged")
    total_rows_in  = sum(s["total_rows"] for s in paper_stats)
    total_accepted = sum(s["accepted"]   for s in paper_stats)
    total_rejected = sum(s["rejected"]   for s in paper_stats)

    print(f"  Papers found          : {total_papers}")
    print(f"  Papers merged         : {merged_papers}")
    print(f"  Papers skipped        : {total_papers - merged_papers}")
    print(f"  Total rows processed  : {total_rows_in}")
    print(f"  Rows accepted         : {total_accepted}")
    print(f"  Rows rejected         : {total_rejected}")

    # Papers with any rejections
    with_rejections = [s for s in paper_stats if s["rejected"] > 0]
    if with_rejections:
        print(f"\n  Papers with rejected rows ({len(with_rejections)}):")
        for s in with_rejections:
            print(f"    - {s['paper_id']}: {s['rejected']} row(s) rejected")

    # Columns with most missing values
    print(f"\n  Columns with missing values (top 5):")
    missing_counts = master_df.isnull().sum() + (master_df == "").sum()
    missing_counts = missing_counts[missing_counts > 0].sort_values(ascending=False)
    if missing_counts.empty:
        print("    (none — all columns fully populated)")
    else:
        for col, cnt in missing_counts.head(5).items():
            pct = 100.0 * cnt / len(master_df)
            print(f"    - {col}: {cnt} missing ({pct:.1f}%)")

    # COF range
    if "COF" in master_df.columns:
        cof_num = pd.to_numeric(master_df["COF"], errors="coerce")
        print(f"\n  COF range             : {cof_num.min():.4f} – {cof_num.max():.4f}")

    # Wear rate range
    if "wear_rate_mm3Nm" in master_df.columns:
        wr_num = pd.to_numeric(master_df["wear_rate_mm3Nm"], errors="coerce")
        print(f"  Wear rate range       : {wr_num.min():.4e} – {wr_num.max():.4e} mm³/(N·m)")

    print(f"\n  Master dataset rows   : {len(master_df)}")
    print(f"  Master dataset cols   : {len(master_df.columns)}")
    _print_separator()
    print()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    merge_all()
