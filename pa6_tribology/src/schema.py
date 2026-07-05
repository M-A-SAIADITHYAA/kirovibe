"""
schema.py
---------
Defines the canonical column list, allowed categorical values,
and valid numeric ranges for the PA6 tribology dataset.

All validators and mergers import from this single source of truth.
"""

# ---------------------------------------------------------------------------
# Required columns — every raw CSV must contain exactly these columns
# (order does not matter, but all must be present)
# ---------------------------------------------------------------------------
REQUIRED_COLUMNS = [
    "paper_id",
    "material_base",
    "filler_1_type",
    "filler_1_wt_pct",
    "filler_2_type",
    "filler_2_wt_pct",
    "load_N",
    "speed_ms",
    "distance_m",
    "PV_factor",
    "counterface",
    "test_type",
    "environment",
    "COF",
    "wear_rate_mm3Nm",
    "source_doi",
    "extraction_method",
    "confidence",
]

# ---------------------------------------------------------------------------
# Allowed values for categorical columns
# ---------------------------------------------------------------------------
ALLOWED_VALUES = {
    "material_base": {
        "PA6",
        "PA66",
        "PA6-PA66",
    },
    "filler_1_type": {
        "unfilled",
        "GF",
        "CF",
        "graphite",
        "MoS2",
        "PTFE",
        "wax",
        "SiC",
        "SiO2",
        "nano-zeolite",
        "GO",
        "TPU",
        "PPS",
        "wollastonite",
        "B2O3",
        "GnP",
        "MWCNT",
        "PBO",
        "Al2O3",
        "other",
    },
    "filler_2_type": {
        # same vocabulary as filler_1_type; "unfilled" = no second filler
        "unfilled",
        "GF",
        "CF",
        "graphite",
        "MoS2",
        "PTFE",
        "wax",
        "SiC",
        "SiO2",
        "nano-zeolite",
        "GO",
        "TPU",
        "PPS",
        "wollastonite",
        "B2O3",
        "GnP",
        "MWCNT",
        "PBO",
        "Al2O3",
        "other",
    },
    "counterface": {
        "steel",
        "PA6",
        "alumina",
        "cast-iron",
        "other",
    },
    "test_type": {
        "PoD",   # pin-on-disc
        "BoR",   # ball-on-ring
        "BoP",   # block-on-plate
    },
    "environment": {
        "dry",
        "humid",
        "water",
        "lubricated",
    },
    "extraction_method": {
        "table",  # data extracted from a table in the paper
        "WPD",    # WebPlotDigitizer used on a figure
        "text",   # value stated in running text
    },
    "confidence": {
        "high",
        "medium",
        "low",
    },
}

# ---------------------------------------------------------------------------
# Valid numeric ranges  {column: (min_inclusive, max_inclusive)}
# ---------------------------------------------------------------------------
NUMERIC_RANGES = {
    "load_N":            (1.0,    500.0),
    "speed_ms":          (0.01,   5.0),
    "distance_m":        (0.0,    100_000.0),
    "COF":               (0.01,   0.9),
    "wear_rate_mm3Nm":   (1e-8,   1e-2),
    "filler_1_wt_pct":  (0.0,    60.0),
    "filler_2_wt_pct":  (0.0,    60.0),
    # PV_factor is derived; no hard range enforced here but must be positive
    "PV_factor":         (0.0,    1e6),
}

# ---------------------------------------------------------------------------
# Columns that are allowed to be empty / NaN
# ---------------------------------------------------------------------------
NULLABLE_COLUMNS = {
    "filler_2_type",
    "filler_2_wt_pct",
    "PV_factor",       # may be computed later
    "source_doi",      # some papers have no DOI
    "notes",           # not required
}
