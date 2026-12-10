"""
AGGR Scenario Refinement with Reproducible Tie-Breaking Randomization (2030 & 2050)
Supporting the study on land-use change and carbon stock assessment in the Sila area (Southern Italy).

Author: Clemente Maesano
Version: 1.0
"""

__author__ = "Clemente Maesano"
__version__ = "1.0"

import os
import numpy as np
import pandas as pd
import rasterio


# ============================================================
# PATH
# ============================================================

BASE = os.path.expanduser(
    "~/Documenti/carbon_manu"
)

NEW_ROOT = os.path.join(
    BASE,
    "AGGR_corrected"
)

SCEN_DIR = os.path.join(
    NEW_ROOT,
    "scenarios"
)

DIAG_DIR = os.path.join(
    NEW_ROOT,
    "diagnostics"
)

os.makedirs(SCEN_DIR, exist_ok=True)
os.makedirs(DIAG_DIR, exist_ok=True)


BASELINE_PATH = os.path.join(
    BASE,
    "LULC_RF_MULTI_2022.tif"
)


CONFIG = {

    2030: {
        "bau": os.path.join(
            BASE,
            "risultati",
            "risultati_30.tif"
        ),

        "potential": os.path.join(
            BASE,
            "potential",
            "potential_30_from_0_0_to_1_0.tif"
        )
    },

    2050: {
        "bau": os.path.join(
            BASE,
            "risultati",
            "risultati_50.tif"
        ),

        "potential": os.path.join(
            BASE,
            "potential",
            "potential_50_from_0_0_to_1_0.tif"
        )
    }
}


NATURAL = 0
AGRICULTURE = 1

AGGR_FACTOR = 1.50
NODATA_OUT = -9999


# ============================================================
# BASELINE
# ============================================================

with rasterio.open(BASELINE_PATH) as src:

    baseline = src.read(1)

    profile = src.profile.copy()
    shape = src.shape
    crs = src.crs
    transform = src.transform
    baseline_nodata = src.nodata

    pixel_area_km2 = (
        abs(
            transform.a *
            transform.e
        )
        / 1_000_000
    )


valid_baseline = np.ones(
    shape,
    dtype=bool
)

if baseline_nodata is not None:
    valid_baseline &= (
        baseline != baseline_nodata
    )

valid_baseline &= (
    baseline != -9999
)


# ============================================================
# CONTROLLO GRIGLIA
# ============================================================

def check_grid(path):

    with rasterio.open(path) as src:

        if src.shape != shape:
            raise ValueError(
                f"Shape diversa: {path}"
            )

        if src.crs != crs:
            raise ValueError(
                f"CRS diverso: {path}"
            )

        if src.transform != transform:
            raise ValueError(
                f"Transform diverso: {path}"
            )


# ============================================================
# LETTURA POTENTIAL
# ============================================================

def read_potential(path):

    check_grid(path)

    with rasterio.open(path) as src:

        arr = src.read(1).astype(
            np.float32
        )

        nodata = src.nodata

        if nodata is not None:
            arr[arr == nodata] = np.nan

    return arr


# ============================================================
# SELEZIONE PIXEL
#
# Il potential rimane il criterio principale.
# La randomizzazione viene usata SOLO tra celle con
# esattamente lo stesso valore di potential.
# ============================================================

def select_top_pixels(
    mask,
    potential,
    n_pixels,
    seed=42
):

    if n_pixels <= 0:

        return np.array(
            [],
            dtype=np.int64
        )


    indices = np.flatnonzero(
        mask.ravel()
    )

    values = potential.ravel()[
        indices
    ]


    finite = np.isfinite(
        values
    )

    indices = indices[finite]
    values = values[finite]


    if n_pixels > len(indices):

        raise RuntimeError(
            f"Richiesti {n_pixels} pixel, "
            f"ma disponibili soltanto {len(indices)}."
        )


    # --------------------------------------------------------
    # Randomizza prima l'ordine
    # --------------------------------------------------------

    rng = np.random.default_rng(
        seed
    )

    permutation = rng.permutation(
        len(indices)
    )

    shuffled_indices = indices[
        permutation
    ]

    shuffled_values = values[
        permutation
    ]


    # --------------------------------------------------------
    # Sort stabile:
    # valori maggiori prima;
    # per valori uguali resta l'ordine randomizzato
    # --------------------------------------------------------

    order = np.argsort(
        -shuffled_values,
        kind="stable"
    )


    selected = shuffled_indices[
        order[:n_pixels]
    ]


    return selected


# ============================================================
# SALVA RASTER
# ============================================================

def save_raster(
    array,
    path
):

    out_profile = profile.copy()

    out_profile.update({
        "dtype": "int16",
        "count": 1,
        "nodata": NODATA_OUT,
        "compress": "lzw"
    })

    out = array.astype(
        np.int16
    )

    out[
        ~valid_baseline
    ] = NODATA_OUT


    with rasterio.open(
        path,
        "w",
        **out_profile
    ) as dst:

        dst.write(
            out,
            1
        )


# ============================================================
# PROCESSING
# ============================================================

diagnostics = []


for year, cfg in CONFIG.items():

    print("\n" + "=" * 70)
    print(year)
    print("=" * 70)


    # --------------------------------------------------------
    # BAU
    # --------------------------------------------------------

    check_grid(
        cfg["bau"]
    )

    with rasterio.open(
        cfg["bau"]
    ) as src:

        bau = src.read(1)

        bau_nodata = src.nodata


    valid = valid_baseline.copy()

    if bau_nodata is not None:

        valid &= (
            bau != bau_nodata
        )


    # --------------------------------------------------------
    # POTENTIAL Natural -> Agriculture
    # --------------------------------------------------------

    potential = read_potential(
        cfg["potential"]
    )


    # --------------------------------------------------------
    # Conversione già prevista dal BAU
    # --------------------------------------------------------

    bau_n2a = (

        valid
        &
        (baseline == NATURAL)
        &
        (bau == AGRICULTURE)

    )


    n_bau = int(
        np.sum(
            bau_n2a
        )
    )


    n_target = int(
        round(
            n_bau *
            AGGR_FACTOR
        )
    )


    n_extra = (
        n_target -
        n_bau
    )


    # --------------------------------------------------------
    # Candidati extra:
    #
    # Natural nel 2022
    # Natural anche nel BAU
    # Potential valido
    # --------------------------------------------------------

    candidates = (

        valid
        &
        (baseline == NATURAL)
        &
        (bau == NATURAL)
        &
        np.isfinite(
            potential
        )

    )


    selected_extra = select_top_pixels(

        candidates,
        potential,
        n_extra,
        seed=42

    )


    # --------------------------------------------------------
    # CREA AGGR CORRETTO
    # --------------------------------------------------------

    aggr = bau.copy()

    aggr.ravel()[
        selected_extra
    ] = AGRICULTURE


    # --------------------------------------------------------
    # OUTPUT
    # --------------------------------------------------------

    output_path = os.path.join(
        SCEN_DIR,
        f"LULC_{year}_AGGR_corrected.tif"
    )

    save_raster(
        aggr,
        output_path
    )


    # --------------------------------------------------------
    # Raster diagnostico:
    # 1 = pixel aggiunti manualmente all'AGGR
    # --------------------------------------------------------

    added = np.zeros(
        shape,
        dtype=np.int16
    )

    added.ravel()[
        selected_extra
    ] = 1


    diagnostic_path = os.path.join(
        DIAG_DIR,
        f"AGGR_added_pixels_{year}.tif"
    )

    save_raster(
        added,
        diagnostic_path
    )


    actual_n2a = np.sum(

        valid
        &
        (baseline == NATURAL)
        &
        (aggr == AGRICULTURE)

    )


    diagnostics.append({

        "Year":
            year,

        "BAU_Natural_to_Agriculture_km2":
            n_bau *
            pixel_area_km2,

        "AGGR_target_km2":
            n_target *
            pixel_area_km2,

        "AGGR_actual_km2":
            actual_n2a *
            pixel_area_km2,

        "Extra_pixels":
            len(
                selected_extra
            )

    })


    print(
        "BAU N→Agriculture:",
        round(
            n_bau *
            pixel_area_km2,
            3
        ),
        "km²"
    )

    print(
        "AGGR corretto:",
        round(
            actual_n2a *
            pixel_area_km2,
            3
        ),
        "km²"
    )

    print(
        "Salvato:",
        output_path
    )


# ============================================================
# DIAGNOSTICA CSV
# ============================================================

diag = pd.DataFrame(
    diagnostics
)

diag = diag.round(3)

diag_path = os.path.join(
    DIAG_DIR,
    "AGGR_corrected_summary.csv"
)

diag.to_csv(
    diag_path,
    index=False
)

print("\n")
print(diag.to_string(index=False))

print("\nOutput:")
print(NEW_ROOT)