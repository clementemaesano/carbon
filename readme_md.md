# Land-Use Change, Scenario Generation, and Carbon Stock Assessment in the Sila Area (Southern Italy)

[![Version](https://img.shields.io/badge/version-1.0-blue.svg)](https://github.com/)
[![Python](https://img.shields.io/badge/Python-3.8%2B-green.svg)](https://www.python.org/)

## Overview

This repository contains the code and processing scripts supporting the study on **land-use and land-cover (LULC) change, future scenario generation (2030 and 2050), and carbon stock assessment** in the **Sila area (Calabria, Southern Italy)**.

The overall workflow integrates:
1. **Random Forest (RF) Classification**: Multi-temporal LULC mapping (baseline 2022) across five land-cover classes (`Natural`, `Agriculture`, `Built-up`, `Bare soil`, `Water`).
2. **MOLUSCE-based Scenario Development**: Business-As-Usual (BAU) projections and transition potential modeling (`Natural` $\rightarrow$ `Agriculture`) for 2030 and 2050.
3. **Custom Scenario Generation (Python)**: Post-processing of BAU projections and transition potential maps to generate **Conservative (CONS)** and **Aggressive (AGGR)** agricultural expansion scenarios, including tie-breaking randomization for cells with identical transition potential.
4. **InVEST Carbon Storage and Sequestration**: Assessment of carbon stock dynamics across the generated LULC scenarios.

---

## Repository Structure

```text
.
├── scenari_agriculture.py   # Generates CONS (0.5x), BAU (1.0x), and AGGR (1.5x) scenarios for 2030 & 2050
├── 01_correct_aggr.py       # Refines the AGGR scenario using reproducible random tie-breaking (seed=42)
└── README.md                # Project documentation
```

---

## LULC Classes

| Code | Class Name  |
| :--- | :---------- |
| `0`  | Natural     |
| `1`  | Agriculture |
| `2`  | Built-up    |
| `3`  | Bare soil   |
| `4`  | Water       |

---

## Scripts Description

### 1. `scenari_agriculture.py`
Generates future LULC scenarios for **2030** and **2050** starting from the 2022 baseline (`LULC_RF_MULTI_2022.tif`), the MOLUSCE BAU projections, and the `Natural` $\rightarrow$ `Agriculture` transition potential rasters:
- **CONS (Conservative, factor `0.50`)**: Retains only the top 50% of BAU `Natural` $\rightarrow$ `Agriculture` conversions with the highest transition potential; remaining pixels revert to `Natural`.
- **BAU (Business-As-Usual, factor `1.00`)**: Baseline MOLUSCE projection.
- **AGGR (Aggressive, factor `1.50`)**: Retains all BAU conversions and adds an additional 50% of `Natural` pixels with the highest transition potential.

**Outputs:**
- Scenario rasters (`LULC_{year}_{CONS|BAU|AGGR}.tif`)
- Area summary table (`LULC_scenarios_2030_2050.csv`)
- Transition diagnostics (`scenario_diagnostics.csv`)

### 2. `01_correct_aggr.py`
Refines the **AGGR** scenario (`1.50` factor) by introducing a deterministic randomization step (`seed=42`) **only among candidate pixels sharing the exact same transition potential value**. This prevents spatial artifacts caused by row-major tie-breaking during pixel selection.

**Outputs:**
- Corrected AGGR rasters (`LULC_{year}_AGGR_corrected.tif`)
- Diagnostic rasters highlighting newly added pixels (`AGGR_added_pixels_{year}.tif`)
- Summary table (`AGGR_corrected_summary.csv`)

---

## Requirements

The scripts require Python 3.8+ and the following libraries:
- `numpy`
- `pandas`
- `rasterio`

Install dependencies via pip:
```bash
pip install numpy pandas rasterio
```

---

## Usage

1. Ensure your input directory (default: `~/Documenti/carbon_manu`) contains:
   - `LULC_RF_MULTI_2022.tif`
   - `risultati/risultati_30.tif` and `risultati/risultati_50.tif`
   - `potential/potential_30_from_0_0_to_1_0.tif` and `potential/potential_50_from_0_0_to_1_0.tif`
2. Update the `BASE` path variable in the scripts if your data is stored in a different location.
3. Run the scripts:
```bash
python scenari_agriculture.py
python 01_correct_aggr.py
```

---

## Author & Version

- **Author:** Clemente Maesano
- **Version:** 1.0