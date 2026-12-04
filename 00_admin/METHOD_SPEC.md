# METHOD_SPEC.md — Binding checklist extracted from Paper19_Methodology_IEEE.html

Source of truth: `Manuscript/Paper19_Methodology_IEEE.html` (read 2026-12-03).
This file is a checklist only. If it ever disagrees with the HTML, the HTML wins.

## Global parameters
- Projection: **UTM zone 42N** (all layers).
- Resolution: **30 m** for KP; **10–30 m** for the Peshawar Basin.
- Study-area extent: KP ~31–37°N, 69–74°E, incl. 2018-merged districts.
- Peshawar Basin deep-dive districts: Peshawar, Charsadda, Nowshera, Mardan, Swabi.
- VIF screen: factors with **VIF > 5** are merged or removed.
- Random seeds fixed everywhere; SHA-256 + access date logged per input.

## Research questions
- RQ1: Where is groundwater potential highest across KP and the Peshawar Basin?
- RQ2: How fast is groundwater storage declining, and where?
- RQ3: Do high-potential alluvial basins also show the steepest declines?
- RQ4: Where should MAR and abstraction zoning be targeted **to protect drinking-water supply and irrigated food production**? (extended per master prompt)
- RQ5 (added): How much groundwater-dependent drinking-water supply and irrigated food production lies in high-potential, rapidly depleting zones?

## Hypotheses (Table IV + H6)
| H | Statement | Test | Supported if |
|---|---|---|---|
| H1 | Alluvial basins (Peshawar, Bannu, D.I.Khan) have highest potential | Share in high/very-high GWPZ | share > KP average |
| H2 | Same basins show steepest declines (paradox) | Spearman(potential, depletion velocity); bivariate | significant positive association |
| H3 | Data-driven models outperform AHP | AUC on spatially held-out wells | ensemble AUC > AHP AUC beyond bootstrap CI |
| H4 | Glacier+reservoir correction changes N-KP GRACE trend | GWSA trend ± GMA,RSA | trend changes beyond ensemble spread or flips sign |
| H5 | New ensemble improves on published 10 m AHP map [22] | AUC both maps on same wells incl. [23]; κ | ensemble AUC > benchmark AUC beyond bootstrap CI |
| H6 | Depletion hot spots over-overlap GW-dependent pop + irrigated cropland | concentration ratio CR, 1000× bootstrap | exposure share > area share AND 95% CI excludes 1 |

Abstract targets (AUC > 0.85; head decline 0.5–1.2 m/yr) are HYPOTHESES, not results.

## Part A — 12 conditioning factors (Table III)
1. Lithology — GSP maps / GLiM [29]; GLHYMPS [30] permeability prior; highest in alluvium
2. Geomorphology — DEM + GSP; landform classes
3. Lineament density — DEM 4-azimuth hillshades + Sentinel-2 band ratios, edited vs faults; eq (2)
4. Slope — DEM, degrees
5. Drainage density — MERIT Hydro network; eq (2)
6. Soil permeability — SoilGrids texture → permeability classes
7. LULC — WorldCover [26] + Dynamic World [27] change 2016–2025
8. Rainfall — CHIRPS [31] mean annual 1991–2025
9. Elevation — DEM
10. TWI — eq (1), a = specific upstream area (MERIT Hydro), β = slope
11. Distance to rivers — MERIT Hydro, Euclidean
12. NDVI — Sentinel-2 dry-season median 2017–2025

Moving-window area A for densities: STATE the window size when implemented (log in PROGRESS).

## Equations
- (1) TWI = ln(a / tan β)
- (2) D = (1/A) Σ_k L_k   (lineament/drainage density)
- (3) A·w = λmax·w ; CI = (λmax − n)/(n−1) ; CR = CI/RI ; n = 12 ; accept CR < 0.10
- (4) GWPI_i = Σ_{j=1..12} w_j · r_ij ; ratings r_ij ∈ 1..5
- (5) FR_jk = (N_jk/N)/(A_jk/A) ; productive = specific capacity > district median ; 70/30 split
- (6) P_i = Σ_m AUC_m·P_{i,m} / Σ_m AUC_m ; m ∈ {AHP,FR,RF,XGB} ; 5 quantile classes
- (7) κ = (p_o − p_e)/(1 − p_e) ; computed for KP, each district, each physiographic zone
- (8) GWSA = TWSA − SMSA − SWEA − CWSA − GMA − RSA ; re-baselined to common period
- (9) ΔS = S_y · Δh ; S_y sampled from lithology ranges
- (10) Mann–Kendall S + Sen slope β ; + modified MK [55] for autocorrelation; Pettitt change point

## Part B — potential models
1. AHP: pairwise matrix, eigenvector weights, CI/CR, ratings 1–5, GWPI eq(4). Save matrix+weights+CR.
2. FR + RF + XGBoost with **25 km spatial-block CV**, AUC — ONLY IF training wells exist.
   AUC-weighted ensemble eq(6), 5 quantile classes, permutation importance.
   **If no well data: AHP map only, reported without AUC validation. H3 → not testable.**
3. Benchmark [22]: reproject WGS72BE/UTM43N → grid, EXPLICIT datum shift, check ≥5 control features
   vs DEM; reclass ensemble to 4 classes equal area shares; confusion matrix + κ (KP/district/zone).
4. Score every map + [22] on 105 Peshawar tubewells [23] (productive = discharge > district median);
   AUC with bootstrap CI. These wells NEVER enter training.

## Part C — depletion
1. GWSA eq(8). 4-member ensemble = {JPL,CSR} × {2 land models}. Spread = uncertainty.
   NO interpolation across gaps incl. 2017–2018. mm/yr w.e. (GRACE), m/yr head (wells).
   GRACE native ~3° (~100,000 km² ≈ size of KP) → report at KP / large-basin scale ONLY.
   Never interpret raw GRACE for Peshawar Basin. Discuss Punjab + NW-India leakage.
2. Well storage eq(9) with Sy ranges — if wells available.
3. Harmonic deseasonalise → modified MK + Sen slope + Pettitt.
4. RF downscaling to 0.05°: train coarse, predict fine, residual correction to conserve mass.
   Interpret only where sign agrees with wells; else label indicative.
5. H4: trends with and without GMA, RSA.

## Part D — integration
- 3×3 bivariate: potential {low,med,high} × depletion tertiles.
- Getis–Ord Gi* on depletion velocity.
- MAR priority = high potential + significant decline + gentle slope + permeable soil + near seasonal runoff.
- Abstraction-control = low potential + rapid decline.
- Summarise by district; Peshawar Basin by union council (fallback tehsil).

## Part D.5 — Water-security exposure (ONLY permitted addition; master prompt §3)
- E_DW(c) = Σ_i pop_i · g_d(i) for cells i in bivariate class c; g_d = district GW-dependence share.
- Food: irrigated cropland (ha) + district crop-production share in top depletion tertile & each bivariate class.
- CR = (exposure share in hot spots)/(area share of hot spots); 1000× bootstrap CI → tests H6.
- Time-to-threshold (scenario, labelled): T = (z_thr − DTW_2012 − v·(t_now−2012))/v ;
  v = downscaled GWSA trend / Sy (Sy from lithology); report median + 90% interval.
- DW quality context (Discussion only): [23] params vs NSDWQ + WHO, descriptive stats.

## Data-integrity rules (NON-NEGOTIABLE)
- GLDAS: if product assimilates GRACE (DA1 does) it is NOT independent → use **GLDAS-2.1 CLSM (no DA)**
  as second land model; log deviation; DA version = sensitivity only.
- GRACE resolution: report KP/large-basin only; never raw GRACE for Peshawar.
- Glacier [40] ends 2019 → extend to 2025 at 2015–2019 regional rate; carry uncertainty; H4 ± correction.
- [22] CRS = WGS 72BE / UTM 43N (EPSG:32443) → explicit datum shift; check ≥5 control features.

## Fallbacks (Table II) — log every use in DEVIATIONS.md
- No borewell/specific-capacity data → AHP map only; validate AHP + [22] on 105 Peshawar tubewells;
  H3 = "not testable with open data"; do NOT invent training wells.
- No observation-well series → validate depletion at basin scale only; downscaled field = indicative.
- No GSP maps → GLiM + Macrostrat (where on disk); state as limitation.

## Validation & uncertainty
- Monte Carlo AHP perturbation (keep CR<0.10); leave-one-factor-out maps; Sy ranges; ensemble spread.
- Write `04_results/HYPOTHESES.csv`: hypothesis, test, statistic, CI, verdict.
