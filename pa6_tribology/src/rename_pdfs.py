"""
rename_pdfs.py
--------------
Scans papers/pdfs/ for any PDF that is NOT already named <PAPER_ID>.pdf,
tries to auto-match it against papers/index.csv using keywords in the
filename, then prompts you interactively for anything it can't match.

Usage
-----
    python src/rename_pdfs.py

What it does
------------
1. Reads papers/index.csv to get all known paper_ids, titles, authors, DOIs.
2. Scans papers/pdfs/ for PDFs whose names don't match a known paper_id.
3. For each unrecognised file, tries fuzzy keyword matching against the index.
4. Shows you the top candidate(s) and asks you to confirm or enter the correct
   paper_id manually.
5. Renames the file to <PAPER_ID>.pdf in-place.
6. Prints a final summary of what was renamed and what was skipped.

Nothing is renamed without your confirmation (or explicit 'skip').
"""

import os
import sys
import csv
import re

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
_SRC_DIR      = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_SRC_DIR)
PDFS_DIR      = os.path.join(_PROJECT_ROOT, "papers", "pdfs")
INDEX_CSV     = os.path.join(_PROJECT_ROOT, "papers", "index.csv")


# ---------------------------------------------------------------------------
# Load index
# ---------------------------------------------------------------------------

def load_index() -> list[dict]:
    """Return all rows from papers/index.csv as a list of dicts."""
    if not os.path.isfile(INDEX_CSV):
        print(f"[ERROR] index.csv not found at {INDEX_CSV}")
        sys.exit(1)
    with open(INDEX_CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------------------
# Auto-matching logic
# ---------------------------------------------------------------------------

def _tokenise(text: str) -> set[str]:
    """Lowercase alphanumeric tokens of length >= 3."""
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) >= 3}


def score_match(filename_stem: str, paper: dict) -> int:
    """
    Score how well a filename matches a paper record.
    Each shared token between the filename and the paper's searchable fields
    contributes +1.  Returns total overlap count.
    """
    filename_tokens = _tokenise(filename_stem)

    # Build a searchable string from the paper's metadata
    searchable = " ".join([
        paper.get("paper_id", ""),
        paper.get("full_title", ""),
        paper.get("authors", ""),
        paper.get("journal", ""),
        paper.get("year", ""),
        paper.get("doi", ""),
    ])
    paper_tokens = _tokenise(searchable)

    return len(filename_tokens & paper_tokens)


def find_candidates(filename: str, papers: list[dict], top_n: int = 3) -> list[tuple[int, dict]]:
    """Return the top_n papers sorted by match score (descending)."""
    stem = os.path.splitext(filename)[0]
    scored = [(score_match(stem, p), p) for p in papers]
    scored.sort(key=lambda x: x[0], reverse=True)
    # Only return candidates with at least 1 matching token
    return [(s, p) for s, p in scored[:top_n] if s > 0]


# ---------------------------------------------------------------------------
# Interactive renaming
# ---------------------------------------------------------------------------

def already_named(filename: str, paper_ids: set[str]) -> bool:
    """True if the file is already named <PAPER_ID>.pdf."""
    stem = os.path.splitext(filename)[0].upper()
    return stem in paper_ids


def rename_interactively(papers: list[dict]) -> None:
    paper_ids = {p["paper_id"].upper() for p in papers}
    id_lookup = {p["paper_id"].upper(): p for p in papers}

    # ---- scan folder -------------------------------------------------------
    try:
        all_files = sorted(os.listdir(PDFS_DIR))
    except FileNotFoundError:
        print(f"[ERROR] PDFs directory not found: {PDFS_DIR}")
        sys.exit(1)

    pdfs = [f for f in all_files if f.lower().endswith(".pdf")]

    if not pdfs:
        print(f"\nNo PDF files found in {PDFS_DIR}")
        print("Paste your PDFs into that folder and run this script again.")
        return

    # Split into already-named and needs-renaming
    already_ok   = [f for f in pdfs if already_named(f, paper_ids)]
    needs_rename = [f for f in pdfs if not already_named(f, paper_ids)]

    print(f"\n{'='*60}")
    print(f"PDF RENAMER")
    print(f"{'='*60}")
    print(f"  Total PDFs found      : {len(pdfs)}")
    print(f"  Already correctly named: {len(already_ok)}")
    print(f"  Need renaming          : {len(needs_rename)}")

    if already_ok:
        print(f"\n  Already named correctly:")
        for f in already_ok:
            print(f"    ✓ {f}")

    if not needs_rename:
        print("\nNothing to rename. All done!")
        return

    print(f"\n{'─'*60}")
    print("For each file, confirm the best match or enter the paper_id manually.")
    print("Commands: press Enter to accept suggestion | type paper_id | 's' to skip")
    print(f"{'─'*60}\n")

    renamed = []
    skipped = []

    for filename in needs_rename:
        print(f"File: {filename}")

        candidates = find_candidates(filename, papers)

        if candidates:
            best_score, best_paper = candidates[0]
            print(f"  Best match  : {best_paper['paper_id']}  "
                  f"({best_paper['authors']}, {best_paper['year']})")
            print(f"  Title       : {best_paper['full_title'][:70]}...")
            print(f"  Match score : {best_score} token(s) in common")

            if len(candidates) > 1:
                print(f"  Other candidates:")
                for score, paper in candidates[1:]:
                    print(f"    - {paper['paper_id']} (score {score}): "
                          f"{paper['full_title'][:55]}...")

            default_id = best_paper["paper_id"].upper()
        else:
            print("  No automatic match found.")
            default_id = None

        # ---- prompt --------------------------------------------------------
        while True:
            if default_id:
                user_input = input(
                    f"\n  → Press Enter to accept [{default_id}], "
                    f"type a paper_id, or 's' to skip: "
                ).strip()
            else:
                user_input = input(
                    f"\n  → Type the paper_id for this file, or 's' to skip: "
                ).strip()

            if user_input.lower() == "s":
                print(f"  Skipped: {filename}\n")
                skipped.append(filename)
                break

            chosen_id = (user_input.upper() if user_input else default_id)

            if chosen_id is None:
                print("  Please enter a paper_id or 's' to skip.")
                continue

            if chosen_id not in id_lookup:
                print(f"  '{chosen_id}' is not in the index. "
                      f"Known IDs: use papers/index.csv as reference.")
                retry = input("  Try again? (y/n): ").strip().lower()
                if retry != "y":
                    print(f"  Skipped: {filename}\n")
                    skipped.append(filename)
                    break
                continue

            # Confirm rename
            new_name = f"{chosen_id}.pdf"
            new_path = os.path.join(PDFS_DIR, new_name)

            if os.path.exists(new_path) and new_name != filename:
                print(f"  [WARNING] {new_name} already exists in the folder.")
                overwrite = input("  Overwrite? (y/n): ").strip().lower()
                if overwrite != "y":
                    print(f"  Skipped: {filename}\n")
                    skipped.append(filename)
                    break

            old_path = os.path.join(PDFS_DIR, filename)
            os.rename(old_path, new_path)
            print(f"  ✓ Renamed: {filename}  →  {new_name}\n")
            renamed.append((filename, new_name))
            break

    # ---- final summary -----------------------------------------------------
    print(f"\n{'='*60}")
    print("RENAME SUMMARY")
    print(f"{'='*60}")
    print(f"  Renamed : {len(renamed)}")
    for old, new in renamed:
        print(f"    {old}  →  {new}")
    print(f"  Skipped : {len(skipped)}")
    for f in skipped:
        print(f"    {f}")
    print(f"{'='*60}\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    papers = load_index()
    rename_interactively(papers)
