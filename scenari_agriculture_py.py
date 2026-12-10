"""
Scenario Generation for Natural-to-Agriculture Transitions (2030 & 2050)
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
# 1. CARTELLE
# ============================================================

BASE = os.path.expanduser(
    "~/Documenti/carbon_manu"
)

POT_DIR = os.path.join(
    BASE,
    "potential"
)

BAU_DIR = os.path.join(
    BASE,
    "risultati"
)

OUT_DIR = os.path.join(
    BASE,
    "scenari_agriculture"
)

os.makedirs(
    OUT_DIR,
    exist_ok=True
)


# ============================================================
# 2. BASELINE
# ============================================================

BASELINE_PATH = os.path.join(
    BASE,
    "LULC_RF_MULTI_2022.tif"
)


# ============================================================
# 3. CONFIGURAZIONE
# ============================================================

CONFIG = {

    2030: {

        "bau":
            os.path.join(
                BAU_DIR,
                "risultati_30.tif"
            ),

        "potential":
            os.path.join(
                POT_DIR,
                "potential_30_from_0_0_to_1_0.tif"
            )
    },


    2050: {

        "bau":
            os.path.join(
                BAU_DIR,
                "risultati_50.tif"
            ),

        "potential":
            os.path.join(
                POT_DIR,
                "potential_50_from_0_0_to_1_0.tif"
            )
    }
}


# ============================================================
# 4. CLASSI
# ============================================================

NATURAL = 0
AGRICULTURE = 1
BUILT_UP = 2
BARE_SOIL = 3
WATER = 4


CLASSES = {

    0: "Natural",
    1: "Agriculture",
    2: "Built-up",
    3: "Bare soil",
    4: "Water"

}


# ============================================================
# 5. FATTORI SCENARI
# ============================================================

CONS_FACTOR = 0.50
AGGR_FACTOR = 1.50

NODATA_OUT = -9999


# ============================================================
# 6. BASELINE 2022
# ============================================================

with rasterio.open(
    BASELINE_PATH
) as src:

    baseline = src.read(1)

    baseline_profile = (
        src.profile.copy()
    )

    baseline_shape = (
        src.shape
    )

    baseline_crs = (
        src.crs
    )

    baseline_transform = (
        src.transform
    )

    baseline_nodata = (
        src.nodata
    )

    pixel_area_m2 = abs(
        src.transform.a
        *
        src.transform.e
    )

    pixel_area_km2 = (
        pixel_area_m2
        /
        1_000_000
    )


valid_baseline = (
    baseline != baseline_nodata
)


# ============================================================
# 7. CONTROLLO GRIGLIA
# ============================================================

def check_grid(path):

    with rasterio.open(path) as src:

        if src.shape != baseline_shape:

            raise ValueError(
                f"Shape diversa:\n{path}"
            )

        if src.crs != baseline_crs:

            raise ValueError(
                f"CRS diverso:\n{path}"
            )

        if src.transform != baseline_transform:

            raise ValueError(
                f"Transform diverso:\n{path}"
            )


# ============================================================
# 8. LETTURA POTENTIAL
# ============================================================

def read_potential(path):

    check_grid(
        path
    )

    with rasterio.open(
        path
    ) as src:

        arr = src.read(
            1
        ).astype(
            np.float32
        )

        nodata = src.nodata


        if nodata is not None:

            arr[
                arr == nodata
            ] = np.nan


    return arr


# ============================================================
# 9. SELEZIONA PIXEL CON POTENZIALE PIÙ ALTO
# ============================================================

def select_top_pixels(
    mask,
    potential,
    n_pixels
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


    indices = indices[
        finite
    ]

    values = values[
        finite
    ]


    if n_pixels > len(indices):

        raise RuntimeError(

            f"\nPixel richiesti: {n_pixels}\n"
            f"Pixel disponibili: {len(indices)}"

        )


    if n_pixels == len(indices):

        return indices


    selected_local = np.argpartition(

        values,

        -n_pixels

    )[-n_pixels:]


    return indices[
        selected_local
    ]


# ============================================================
# 10. SALVA RASTER
# ============================================================

def save_raster(
    array,
    output_path
):

    profile = (
        baseline_profile.copy()
    )


    profile.update({

        "dtype":
            "int16",

        "count":
            1,

        "nodata":
            NODATA_OUT,

        "compress":
            "lzw"

    })


    output = array.astype(
        np.int16
    )


    output[
        ~valid_baseline
    ] = NODATA_OUT


    with rasterio.open(
        output_path,
        "w",
        **profile
    ) as dst:

        dst.write(
            output,
            1
        )


# ============================================================
# 11. RISULTATI
# ============================================================

summary_rows = []

diagnostics = []


# ============================================================
# 12. LOOP 2030 / 2050
# ============================================================

for year, cfg in CONFIG.items():


    print("\n")
    print("=" * 70)
    print("YEAR:", year)
    print("=" * 70)


    # --------------------------------------------------------
    # Legge BAU
    # --------------------------------------------------------

    check_grid(
        cfg["bau"]
    )


    with rasterio.open(
        cfg["bau"]
    ) as src:

        bau = src.read(1)

        bau_nodata = (
            src.nodata
        )


    valid = (
        valid_baseline.copy()
    )


    if bau_nodata is not None:

        valid &= (
            bau != bau_nodata
        )


    # --------------------------------------------------------
    # Legge transition potential
    #
    # Natural -> Agriculture
    # --------------------------------------------------------

    potential = read_potential(
        cfg["potential"]
    )


    # ========================================================
    # 13. TRANSIZIONE BAU NATURAL -> AGRICULTURE
    # ========================================================

    bau_nat_to_agri = (

        valid

        &

        (baseline == NATURAL)

        &

        (bau == AGRICULTURE)

    )


    n_bau = int(
        np.sum(
            bau_nat_to_agri
        )
    )


    bau_area = (
        n_bau
        *
        pixel_area_km2
    )


    print(
        "\nBAU Natural -> Agriculture:"
    )

    print(
        n_bau,
        "pixels"
    )

    print(
        round(
            bau_area,
            3
        ),
        "km²"
    )


    # ========================================================
    # 14. CONS
    # ========================================================
    #
    # Manteniamo soltanto il 50% delle conversioni
    # Natural -> Agriculture previste dal BAU.
    #
    # Manteniamo quelle con transition potential più alto.
    #
    # Le altre vengono riportate a Natural.
    # ========================================================

    cons = bau.copy()


    n_cons = int(
        round(
            n_bau
            *
            CONS_FACTOR
        )
    )


    selected_cons = select_top_pixels(

        bau_nat_to_agri,

        potential,

        n_cons

    )


    keep_cons = np.zeros(
        baseline_shape,
        dtype=bool
    )


    keep_cons.ravel()[
        selected_cons
    ] = True


    revert = (

        bau_nat_to_agri

        &

        (~keep_cons)

    )


    cons[
        revert
    ] = NATURAL


    # ========================================================
    # 15. AGGR
    # ========================================================
    #
    # Manteniamo tutte le conversioni BAU
    # +
    # aggiungiamo un ulteriore 50%.
    #
    # Le celle aggiuntive devono:
    #
    # - essere Natural nel 2022
    # - essere ancora Natural nel BAU
    # - avere potential valido
    # ========================================================

    aggr = bau.copy()


    n_aggr_target = int(
        round(
            n_bau
            *
            AGGR_FACTOR
        )
    )


    additional_needed = (

        n_aggr_target
        -
        n_bau

    )


    additional_candidates = (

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

        additional_candidates,

        potential,

        additional_needed

    )


    aggr.ravel()[
        selected_extra
    ] = AGRICULTURE


    actual_aggr = (

        n_bau

        +

        len(
            selected_extra
        )

    )


    # ========================================================
    # 16. STAMPA DIAGNOSTICA
    # ========================================================

    print(
        "\nCONS N -> A:"
    )

    print(
        n_cons,
        "pixels =",
        round(
            n_cons *
            pixel_area_km2,
            3
        ),
        "km²"
    )


    print(
        "\nBAU N -> A:"
    )

    print(
        n_bau,
        "pixels =",
        round(
            bau_area,
            3
        ),
        "km²"
    )


    print(
        "\nAGGR N -> A:"
    )

    print(
        actual_aggr,
        "pixels =",
        round(
            actual_aggr *
            pixel_area_km2,
            3
        ),
        "km²"
    )


    # ========================================================
    # 17. SCENARI
    # ========================================================

    scenarios = {

        "CONS":
            cons,

        "BAU":
            bau,

        "AGGR":
            aggr

    }


    # ========================================================
    # 18. SALVA RASTER + CALCOLA AREE
    # ========================================================

    for scenario_name, arr in scenarios.items():


        output_path = os.path.join(

            OUT_DIR,

            f"LULC_{year}_{scenario_name}.tif"

        )


        save_raster(

            arr,

            output_path

        )


        print(
            "\nSalvato:",
            output_path
        )


        total_pixels = int(
            np.sum(
                valid
            )
        )


        total_area = (

            total_pixels

            *

            pixel_area_km2

        )


        row = {

            "Year":
                year,

            "Scenario":
                scenario_name,

            "Total_area_km2":
                total_area

        }


        for code, name in CLASSES.items():


            n = int(
                np.sum(

                    valid

                    &

                    (arr == code)

                )
            )


            area = (
                n
                *
                pixel_area_km2
            )


            percentage = (

                area

                /

                total_area

                *

                100

            )


            clean = (
                name
                .replace(
                    " ",
                    "_"
                )
            )


            row[
                f"{clean}_km2"
            ] = area


            row[
                f"{clean}_percent"
            ] = percentage


        summary_rows.append(
            row
        )


    # ========================================================
    # 19. DIAGNOSTICA
    # ========================================================

    diagnostics.append({

        "Year":
            year,

        "CONS_Natural_to_Agriculture_km2":
            n_cons
            *
            pixel_area_km2,

        "BAU_Natural_to_Agriculture_km2":
            n_bau
            *
            pixel_area_km2,

        "AGGR_Natural_to_Agriculture_km2":
            actual_aggr
            *
            pixel_area_km2

    })


# ============================================================
# 20. CSV SCENARI
# ============================================================

summary_df = pd.DataFrame(
    summary_rows
)


order = {

    "CONS": 0,
    "BAU": 1,
    "AGGR": 2

}


summary_df[
    "_order"
] = summary_df[
    "Scenario"
].map(
    order
)


summary_df = (

    summary_df
    .sort_values(
        [
            "Year",
            "_order"
        ]
    )

    .drop(
        columns=[
            "_order"
        ]
    )

)


numeric_cols = (

    summary_df

    .select_dtypes(
        include=np.number
    )

    .columns

)


summary_df[
    numeric_cols
] = summary_df[
    numeric_cols
].round(
    3
)


summary_csv = os.path.join(

    OUT_DIR,

    "LULC_scenarios_2030_2050.csv"

)


summary_df.to_csv(

    summary_csv,

    index=False

)


# ============================================================
# 21. CSV DIAGNOSTICA
# ============================================================

diag_df = pd.DataFrame(
    diagnostics
)


diag_df = diag_df.round(
    3
)


diag_csv = os.path.join(

    OUT_DIR,

    "scenario_diagnostics.csv"

)


diag_df.to_csv(

    diag_csv,

    index=False

)


# ============================================================
# 22. OUTPUT
# ============================================================

print("\n\n")
print("=" * 90)
print("LULC SCENARIOS")
print("=" * 90)

print(
    summary_df.to_string(
        index=False
    )
)


print("\n")
print("=" * 90)
print("NATURAL -> AGRICULTURE SCENARIO PRESSURE")
print("=" * 90)

print(
    diag_df.to_string(
        index=False
    )
)


print("\nOutput folder:")
print(
    OUT_DIR
)