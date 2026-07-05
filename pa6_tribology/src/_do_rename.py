"""
_do_rename.py  —  one-shot rename of all pasted PDFs to paper_id names.

Cross-reference logic:
  ScienceDirect PII codes decoded from filenames -> matched to DOIs in index
  Descriptive filenames matched to titles / keywords
  Three copies of S0043164817302752 -> NEIS2017a, NEIS2017b, KIM2014
    (all share DOI 10.1016/j.wear.2017.02.032; assigned by copy number)
"""

import os

PDFS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "papers", "pdfs"
)

RENAMES = {
    # ScienceDirect PII-based names
    "1-s2.0-S0043164812001007-main.pdf":           "UNAL2012.pdf",
    "1-s2.0-S0043164817302752-main.pdf":           "NEIS2017a.pdf",
    "1-s2.0-S0043164817302752-main (1).pdf":       "NEIS2017b.pdf",
    "1-s2.0-S0043164817302752-main (2).pdf":       "KIM2014.pdf",
    "1-s2.0-S0301679X20305727-main.pdf":           "GOPOSS2020.pdf",
    "1-s2.0-S0301679X23008472-main.pdf":           "GFRPA6PV2023.pdf",
    "1-s2.0-S0301679X24012076-main.pdf":           "NANOZEOLITE2024.pdf",
    "1-s2.0-S135983681832153X-main.pdf":           "CFPA6FFF2021.pdf",
    "1-s2.0-S1359836818332384-main.pdf":           "CASTPA6G2018.pdf",
    "1-s2.0-S2352340920305564-main.pdf":           "SICPA62020.pdf",
    # Descriptive filenames
    "2Influence of Load and Speed on Sliding Tribology of Silica-Polyamide Composites against AISI 4140 Steel.pdf":
        "SILICAPA62020.pdf",
    "3Prediction and optimization of tribological behavior of nylon composites using Taguchi analysis method.pdf":
        "SPRINGER2015.pdf",
    "4Improving the specific wear rate and coefficient of friction of polyamide 6 polymer and its composite by adding wax under self-operation condit.pdf":
        "UNAL2023.pdf",
    "7Experimental investigation on tribological behaviours of PA6, PA6-reinforced Al2 O 3 and PA6-reinforced graphite polymer composites.pdf":
        "SATHEESKUMAR2016.pdf",
    "Evaluation-of-Wear.pdf":                       "CHERNETSSWIC.pdf",
    "Experimental_investigation_on_the_mechanical_prope.pdf": "AUTAY2019.pdf",
    "Optimization_of_Wear_Parameters_of_Polya.pdf": "WOLLASTONITE2014.pdf",
    "Study_of_Friction_and_Wear_of_ABS_Zno_Po.pdf": "KULKARNI2014.pdf",
    "TSWJ2013-320837.pdf":                          "PMC2013.pdf",
    "ilide.info-ijems-25-1-89-97-pr_cd0d6623c81df000f96007f5fed82d06.pdf":
        "IJEMS2018.pdf",
    "materials-12-03452-v2.pdf":                    "PA66TEMP2019.pdf",
    "materials-15-06520.pdf":                       "RSMPA662022.pdf",
    "s11249-023-01774-9.pdf":                       "ABRASIVEGFPA6.pdf",
    "7-1526.pdf":                                   "CHERNETS2023.pdf",
    # validator.py accidentally dropped here — leave it, report as non-PDF
}

def main():
    print("\n" + "="*70)
    print("PDF RENAMER — one-shot")
    print("="*70)

    renamed, not_found = [], []

    for old, new in RENAMES.items():
        old_path = os.path.join(PDFS, old)
        new_path = os.path.join(PDFS, new)
        if os.path.exists(old_path):
            os.rename(old_path, new_path)
            print(f"  OK  {old[:60]:<62}  ->  {new}")
            renamed.append(new)
        else:
            not_found.append(old)

    # Report anything remaining that isn't already a paper_id.pdf
    known_new = set(RENAMES.values())
    remaining = [
        f for f in os.listdir(PDFS)
        if f.lower().endswith(".pdf") and f not in known_new
    ]

    print()
    print(f"  Renamed      : {len(renamed)}")
    if not_found:
        print(f"  Not found    : {len(not_found)}")
        for f in not_found:
            print(f"    - {f}")
    if remaining:
        print(f"  Still unmatched ({len(remaining)}) — rename manually:")
        for f in remaining:
            print(f"    - {f}")
    else:
        print("  All PDFs matched.")

    # Report non-PDF files that shouldn't be here
    non_pdf = [f for f in os.listdir(PDFS) if not f.lower().endswith(".pdf")]
    if non_pdf:
        print(f"\n  Non-PDF files found in pdfs/ (should be moved):")
        for f in non_pdf:
            print(f"    ! {f}")

    print("="*70 + "\n")

if __name__ == "__main__":
    main()
