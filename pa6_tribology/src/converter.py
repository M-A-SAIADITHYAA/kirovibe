"""
converter.py
------------
Unit conversion utility functions for the PA6 tribology pipeline.

All functions print a brief log of what was received and what was returned,
making it easy to trace conversions during data extraction.

Usage examples
--------------
    from src.converter import kgf_to_N, rpm_to_ms, vol_to_wt, compute_PV
    from src.converter import wear_volume_to_rate, mass_loss_to_volume
"""

import math


# ---------------------------------------------------------------------------
# 1. Force conversion
# ---------------------------------------------------------------------------

def kgf_to_N(kgf: float) -> float:
    """
    Convert kilogram-force to Newtons.

    Parameters
    ----------
    kgf : float
        Force in kgf (as commonly reported in older tribology papers).

    Returns
    -------
    float
        Equivalent force in Newtons.

    Formula: N = kgf × 9.81
    """
    result = kgf * 9.81
    print(f"[kgf_to_N]  Input: {kgf} kgf  →  Output: {result:.4f} N")
    return result


# ---------------------------------------------------------------------------
# 2. Speed conversion
# ---------------------------------------------------------------------------

def rpm_to_ms(rpm: float, disc_diameter_mm: float) -> float:
    """
    Convert rotational speed (rpm) to sliding speed (m/s) for a pin-on-disc
    test, using the disc diameter at the wear track.

    Parameters
    ----------
    rpm : float
        Rotational speed of the disc in revolutions per minute.
    disc_diameter_mm : float
        Diameter of the wear track on the disc in millimetres.

    Returns
    -------
    float
        Sliding speed in m/s.

    Formula: v = π × D_mm × N_rpm / 60 000
        (π × D converts circumference from mm, /60000 converts rpm→rps and mm→m)
    """
    result = math.pi * disc_diameter_mm * rpm / 60_000.0
    print(
        f"[rpm_to_ms]  Input: {rpm} rpm, disc_diameter={disc_diameter_mm} mm"
        f"  →  Output: {result:.6f} m/s"
    )
    return result


# ---------------------------------------------------------------------------
# 3. Volume fraction → weight fraction conversion
# ---------------------------------------------------------------------------

def vol_to_wt(
    vol_pct: float,
    filler_density: float,
    matrix_density: float = 1.14,
) -> float:
    """
    Convert filler volume percent to weight percent.

    Parameters
    ----------
    vol_pct : float
        Filler content in volume percent (0–100).
    filler_density : float
        Density of the filler in g/cm³.
    matrix_density : float, optional
        Density of the polymer matrix in g/cm³.
        Default 1.14 g/cm³ (typical for PA6).

    Returns
    -------
    float
        Filler content in weight percent.

    Formula (for a two-component system):
        w_f = (v_f × ρ_f) / (v_f × ρ_f + v_m × ρ_m) × 100
    where v_m = 1 − v_f  (fractions, not percent)
    """
    v_f = vol_pct / 100.0          # volume fraction of filler
    v_m = 1.0 - v_f               # volume fraction of matrix
    wt_filler = v_f * filler_density
    wt_matrix = v_m * matrix_density
    wt_pct = (wt_filler / (wt_filler + wt_matrix)) * 100.0
    print(
        f"[vol_to_wt]  Input: {vol_pct} vol%, filler_density={filler_density} g/cm³,"
        f" matrix_density={matrix_density} g/cm³  →  Output: {wt_pct:.4f} wt%"
    )
    return wt_pct


# ---------------------------------------------------------------------------
# 4. PV factor calculation
# ---------------------------------------------------------------------------

def compute_PV(
    load_N: float,
    speed_ms: float,
    contact_area_mm2: float,
) -> tuple[float, float]:
    """
    Compute contact pressure and PV factor for a tribology test.

    Parameters
    ----------
    load_N : float
        Normal load in Newtons.
    speed_ms : float
        Sliding speed in m/s.
    contact_area_mm2 : float
        Nominal contact area in mm².

    Returns
    -------
    (pressure_MPa, PV_factor) : tuple[float, float]
        pressure_MPa : contact pressure in MPa (= N/mm² = N / area_mm²)
        PV_factor    : product of pressure (MPa) × velocity (m/s)

    Notes
    -----
    PV factor is used as a combined severity parameter in polymer tribology.
    """
    pressure_MPa = load_N / contact_area_mm2    # N/mm² = MPa
    PV_factor = pressure_MPa * speed_ms
    print(
        f"[compute_PV]  Input: load={load_N} N, speed={speed_ms} m/s,"
        f" contact_area={contact_area_mm2} mm²"
        f"  →  pressure={pressure_MPa:.4f} MPa, PV_factor={PV_factor:.4f} MPa·m/s"
    )
    return pressure_MPa, PV_factor


# ---------------------------------------------------------------------------
# 5. Wear volume → specific wear rate
# ---------------------------------------------------------------------------

def wear_volume_to_rate(
    wear_volume_mm3: float,
    load_N: float,
    distance_m: float,
) -> float:
    """
    Convert measured wear volume to specific wear rate.

    Parameters
    ----------
    wear_volume_mm3 : float
        Total wear volume in mm³.
    load_N : float
        Normal load in Newtons.
    distance_m : float
        Total sliding distance in metres.

    Returns
    -------
    float
        Specific wear rate in mm³/(N·m).

    Formula: k = V / (F × s)
    """
    if load_N <= 0 or distance_m <= 0:
        raise ValueError(
            f"load_N ({load_N}) and distance_m ({distance_m}) must both be > 0"
        )
    rate = wear_volume_mm3 / (load_N * distance_m)
    print(
        f"[wear_volume_to_rate]  Input: wear_volume={wear_volume_mm3} mm³,"
        f" load={load_N} N, distance={distance_m} m"
        f"  →  wear_rate={rate:.4e} mm³/(N·m)"
    )
    return rate


# ---------------------------------------------------------------------------
# 6. Mass loss → wear volume
# ---------------------------------------------------------------------------

def mass_loss_to_volume(
    mass_loss_mg: float,
    density_g_cm3: float = 1.14,
) -> float:
    """
    Convert specimen mass loss to wear volume.

    Parameters
    ----------
    mass_loss_mg : float
        Mass loss of the worn specimen in milligrams.
    density_g_cm3 : float, optional
        Density of the material in g/cm³.
        Default 1.14 g/cm³ (typical for unfilled PA6).

    Returns
    -------
    float
        Wear volume in mm³.

    Unit chain:
        mass_loss_mg  →  /1000  →  mass_loss_g
        volume_cm3 = mass_loss_g / density_g_cm3
        volume_mm3 = volume_cm3 × 1000   (1 cm³ = 1000 mm³)
    """
    mass_loss_g = mass_loss_mg / 1000.0
    volume_cm3 = mass_loss_g / density_g_cm3
    volume_mm3 = volume_cm3 * 1000.0
    print(
        f"[mass_loss_to_volume]  Input: mass_loss={mass_loss_mg} mg,"
        f" density={density_g_cm3} g/cm³"
        f"  →  wear_volume={volume_mm3:.6f} mm³"
    )
    return volume_mm3


# ---------------------------------------------------------------------------
# Quick self-test when run directly
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("converter.py — self-test")
    print("=" * 60)

    print("\n--- kgf_to_N ---")
    kgf_to_N(5.0)

    print("\n--- rpm_to_ms ---")
    rpm_to_ms(300, 60)      # 300 rpm, 60 mm disc → ~0.942 m/s

    print("\n--- vol_to_wt ---")
    vol_to_wt(10.0, filler_density=2.26)  # graphite ~2.26 g/cm³

    print("\n--- compute_PV ---")
    compute_PV(50.0, 0.4, 25.0)           # 50 N, 0.4 m/s, 5×5 mm pin

    print("\n--- wear_volume_to_rate ---")
    wear_volume_to_rate(0.5, 50.0, 1000.0)

    print("\n--- mass_loss_to_volume ---")
    mass_loss_to_volume(12.5)             # 12.5 mg mass loss, PA6 density
