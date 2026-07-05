# PA6 Tribology Data Extraction Pipeline

A modular Python pipeline for collecting, validating, and merging tribological
experimental data from PA6 / PA66 research papers into a single unified CSV
dataset ready for analysis.

---

## Project Overview and Goal

The goal is to build a clean, reproducible dataset of friction and wear data
for polyamide-based (PA6, PA66, PA6-PA66) composites extracted from 35+ peer-
reviewed papers. Each row in the master dataset represents one tribological
measurement condition: a specific material composition tested at a specific
load, speed, and sliding distance.

The pipeline enforces a shared schema so that data from heterogeneous papers
can be compared directly.

---

## Project Structure

```
pa6_tribology/
├── papers/
│   ├── pdfs/               # Raw PDFs, named by paper_id (e.g. UNAL2012.pdf)
│   ├── figures/            # Cropped figure images for WebPlotDigitizer
│   │                       #   naming: PAPERID_figN.png  (e.g. UNAL2012_fig3.png)
│   └── index.csv           # Paper registry (35 papers pre-populated)
├── data/
│   ├── raw/                # One CSV per paper (e.g. UNAL2012.csv)
│   └── processed/
│       └── master_dataset.csv   # Merged, validated master dataset
├── src/
│   ├── schema.py           # Column definitions, valid ranges, allowed categories
│   ├── validator.py        # Validates a single raw CSV against the schema
│   ├── merger.py           # Merges all raw CSVs into master_dataset.csv
│   └── converter.py        # Unit conversion helper functions
└── README.md
```

---

## Step-by-Step Guide: Adding a New Paper

Follow these steps exactly to add a new paper to the dataset.

### Step 1 — Assign a paper_id

Use the convention **FIRSTAUTHORYEAR** (all caps, no spaces):
- `UNAL2012`  →  Unal et al., 2012
- `NEIS2017a` →  Neis et al., 2017, first paper
- `CHERNETS2023` → Chernets et al., 2023

If two papers share the same first-author and year, append `a` / `b`.

### Step 2 — Download and save the PDF

Save the full PDF to:
```
papers/pdfs/<PAPER_ID>.pdf
```
Example: `papers/pdfs/KIM2014.pdf`

### Step 3 — Update the paper registry

Open `papers/index.csv` and add (or update) the row for this paper_id,
filling in `full_title`, `authors`, `journal`, `year`, `doi`, `pdf_filename`,
`access_type`, and setting `extraction_status` to `in_progress`.

### Step 4 — Extract the data

For each experimental condition reported in the paper, extract one row.
Use the column definitions table below for units and allowed values.

**Choose the appropriate extraction method:**

| Source in paper    | `extraction_method` value |
|--------------------|--------------------------|
| Table              | `table`                  |
| Figure / graph     | `WPD`                    |
| Running text       | `text`                   |

**Use converter functions as needed** (see Unit Conversion Reference below).

### Step 5 — Create the raw CSV

Save the data to:
```
data/raw/<PAPER_ID>.csv
```
Example: `data/raw/KIM2014.csv`

The file must contain all required columns (see Full Column Definitions table).
Use `UNAL2012.csv` as a template.

### Step 6 — Validate the raw CSV

Run the validator from the project root:
```bash
python src/validator.py data/raw/<PAPER_ID>.csv
```

The validator will:
- Print a report: total rows, passing rows, failing rows, and specific issues
- Write `data/raw/<PAPER_ID>_validated.csv` with status and notes appended

Fix any reported issues in the raw CSV, then re-run until all rows pass.

### Step 7 — Merge into the master dataset

Run the merger from the project root:
```bash
python src/merger.py
```

The merger will:
- Validate every CSV in `data/raw/`
- Merge only passing rows into `data/processed/master_dataset.csv`
- Print a full summary (papers merged, row counts, COF / wear rate ranges)

### Step 8 — Mark extraction as done

Update `papers/index.csv` → set `extraction_status` to `done` and add any
relevant notes (e.g. number of rows, which figures were digitized).

---

## Full Column Definitions

| Column              | Type        | Units / Format          | Allowed / Range                               | Notes                                           |
|---------------------|-------------|-------------------------|-----------------------------------------------|-------------------------------------------------|
| `paper_id`          | string      | —                       | FIRSTAUTHORYEAR convention                    | Must match index.csv                            |
| `material_base`     | categorical | —                       | PA6, PA66, PA6-PA66                           | Base polymer only                               |
| `filler_1_type`     | categorical | —                       | See allowed list below                        | Primary filler; use `unfilled` if none          |
| `filler_1_wt_pct`   | numeric     | wt%                     | 0 – 60                                        | 0 for unfilled                                  |
| `filler_2_type`     | categorical | —                       | Same list as filler_1_type                    | Optional second filler; `unfilled` if none      |
| `filler_2_wt_pct`   | numeric     | wt%                     | 0 – 60                                        | 0 or empty if no second filler                  |
| `load_N`            | numeric     | N                       | 1 – 500                                       | Use `kgf_to_N()` if paper reports kgf           |
| `speed_ms`          | numeric     | m/s                     | 0.01 – 5                                      | Use `rpm_to_ms()` if paper reports rpm          |
| `distance_m`        | numeric     | m                       | 0 – 100 000                                   | Total sliding distance                          |
| `PV_factor`         | numeric     | MPa·m/s                 | 0 – 1 000 000                                 | Use `compute_PV()` to calculate; optional       |
| `counterface`       | categorical | —                       | steel, PA6, alumina, cast-iron, other         |                                                 |
| `test_type`         | categorical | —                       | PoD, BoR, BoP                                 | Pin-on-disc / Ball-on-ring / Block-on-plate     |
| `environment`       | categorical | —                       | dry, humid, water, lubricated                 |                                                 |
| `COF`               | numeric     | dimensionless           | 0.01 – 0.9                                    | Coefficient of friction (steady-state mean)     |
| `wear_rate_mm3Nm`   | numeric     | mm³/(N·m)               | 1×10⁻⁸ – 1×10⁻²                              | Specific wear rate; use converters if needed    |
| `source_doi`        | string      | DOI or URL              | —                                             | Full DOI preferred; URL acceptable              |
| `extraction_method` | categorical | —                       | table, WPD, text                              |                                                 |
| `confidence`        | categorical | —                       | high, medium, low                             | Subjective assessment of data quality           |

### Allowed filler types
`unfilled`, `GF`, `CF`, `graphite`, `MoS2`, `PTFE`, `wax`, `SiC`, `SiO2`,
`nano-zeolite`, `GO`, `TPU`, `PPS`, `wollastonite`, `B2O3`, `GnP`, `MWCNT`,
`PBO`, `Al2O3`, `other`

---

## Unit Conversion Reference

All converter functions are in `src/converter.py`.  Import them or run the
module directly (`python src/converter.py`) to see self-test output.

| Situation                                        | Function to use                                              |
|--------------------------------------------------|--------------------------------------------------------------|
| Paper reports load in kgf                        | `kgf_to_N(kgf)` → N                                         |
| Paper reports disc speed in rpm                  | `rpm_to_ms(rpm, disc_diameter_mm)` → m/s                    |
| Paper reports filler content in vol%             | `vol_to_wt(vol_pct, filler_density, matrix_density=1.14)` → wt% |
| Need to fill `PV_factor` column                  | `compute_PV(load_N, speed_ms, contact_area_mm2)` → (MPa, PV) |
| Paper reports wear volume, need specific rate    | `wear_volume_to_rate(wear_volume_mm3, load_N, distance_m)` → mm³/(N·m) |
| Paper reports mass loss in mg                    | `mass_loss_to_volume(mass_loss_mg, density_g_cm3=1.14)` → mm³, then use `wear_volume_to_rate()` |

All functions **print what they received and what they converted it to**, so
every conversion step is logged in the terminal for traceability.

---

## WebPlotDigitizer Workflow

Use WebPlotDigitizer (https://automeris.io/WebPlotDigitizer) when data is
only available in a figure (plot), not a table.

1. **Crop the figure** from the PDF (use any PDF viewer or screenshot tool).
   Save the image to:
   ```
   papers/figures/<PAPER_ID>_fig<N>.png
   ```
   Example: `papers/figures/UNAL2012_fig3.png`

2. **Open WebPlotDigitizer** and load the image file.

3. **Calibrate the axes** by clicking on known axis tick-mark positions and
   entering the corresponding values.

4. **Digitize the data points** manually (or use the automatic extraction
   feature for scatter plots / bar charts).

5. **Export the data** as CSV from WebPlotDigitizer.

6. **Transcribe manually** the relevant columns into your paper's raw CSV
   (`data/raw/<PAPER_ID>.csv`), setting `extraction_method` to `WPD` and
   `confidence` to `medium` (lower than table extraction).

7. **Note which figure** was digitized in `papers/index.csv` → `notes` column.

---

## Running the Pipeline

```bash
# Validate a single paper's raw CSV
python src/validator.py data/raw/UNAL2012.csv

# Merge all validated papers into master_dataset.csv
python src/merger.py

# Run converter self-test
python src/converter.py
```

All scripts must be run from the **project root** (`pa6_tribology/`).

---

## paper_id Naming Convention

Format: `FIRSTAUTHORYEAR`

- Use the **first author's surname** in ALL CAPS
- Append the **4-digit publication year**
- No spaces, no underscores (exception: `a`/`b` suffix for disambiguation)
- If a paper has no clear first author (dataset papers, standards), use a
  short descriptive keyword in caps, e.g. `SICPA62020`

Examples:
| paper_id         | Reference                                  |
|------------------|--------------------------------------------|
| `UNAL2012`       | Unal et al., Wear, 2012                    |
| `NEIS2017a`      | Neis et al., Wear, 2017 (first paper)      |
| `CHERNETS2023`   | Chernets et al., Tribology in Industry, 2023 |
| `KIM2014`        | Kim et al., Wear, 2014                     |
| `SICPA62020`     | Dataset paper, Data in Brief, 2020         |
