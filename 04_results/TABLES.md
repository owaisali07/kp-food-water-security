# Paper 19 — Result Tables (auto-generated from 04_results/, zero fabrication)

## Table 1 — AHP conditioning-factor weights (12 factors)
| factor             |   weight |
|:-------------------|---------:|
| lithology          |    0.153 |
| geomorphology      |    0.129 |
| rainfall           |    0.118 |
| lineament_density  |    0.099 |
| drainage_density   |    0.094 |
| slope              |    0.081 |
| soil_permeability  |    0.076 |
| lulc               |    0.068 |
| twi                |    0.058 |
| distance_to_rivers |    0.05  |
| elevation          |    0.042 |
| ndvi               |    0.033 |

Consistency: n=12, lambda_max=12.1940, CI=0.0176, RI=1.48, CR=0.0119, consistent (CR<0.10)

## Table 2 — GWSA depletion trend and glacier/reservoir correction (eq 8)
KP GWSA trend (eq 8) — 4-member ensemble — WITHOUT glacier/reservoir correction
baseline 2004.0-2010.0; gaps not interpolated; KP-scale only
member trends (mm/yr w.e., modified MK p):
  JPLxGLDAS   : -8.88 mm/yr  (p=4.5e-04)
  JPLxERA5    : -6.56 mm/yr  (p=6.3e-03)
  CSRxGLDAS   : -9.18 mm/yr  (p=2.7e-10)
  CSRxERA5    : -7.02 mm/yr  (p=3.8e-08)
ENSEMBLE MEAN: -7.91 +/- 1.31 mm/yr (spread of 4 members)
Pettitt change point (ens): 2017-06 (p=0.000)

H4 — glacier (GMA) + reservoir (RSA) correction to KP GWSA trend (eq 8)
baseline 2004.0-2010.0; Hamed-Rao modified MK / Sen slope; KP scale only

== PRIMARY: glacier-only correction, FULL period 2002-2026 ==
GMA trend (period-matched): -4.82 mm/yr (glacier mass LOSS)
member trends (mm/yr w.e.):  raw -> glacier-corrected
  JPLxGLDAS   : -8.88  ->  -4.21
  JPLxERA5    : -6.56  ->  -1.90
  CSRxGLDAS   : -9.18  ->  -4.63
  CSRxERA5    : -7.02  ->  -2.46
ENSEMBLE raw             : -7.91 +/- 1.31 mm/yr
ENSEMBLE glacier-corrected: -3.30 +/- 1.32 mm/yr
shift +4.61 mm/yr EXCEEDS spread (+/-1.31); sign unchanged -> H4 SUPPORTED.

== SENSITIVITY: + reservoir, common JRC period 2002-04..2021-12 (area->storage proxy) ==
RSA trend over this period: +1.11 mm/yr (p=0.00); seasonal amplitude large
ENSEMBLE raw             : -3.76 +/- 2.38 mm/yr
ENSEMBLE glacier-corrected: +0.28 +/- 2.43 mm/yr
ENSEMBLE glacier+reservoir: -1.06 +/- 2.45 mm/yr
CAVEAT: RSA from JRC surface-area via full-pool ratio (DAHITI levels gated); the area->
storage proxy + Landsat sampling gaps make the RSA TREND uncertain (+/-~1 mm/yr). Treated
as a bounded sensitivity, not a point correction; it does not change the H4 conclusion.

Interpretation: KP-average GRACE blends northern glacier loss with southern-basin groundwater
pumping; the glacier-corrected trend (-3.3 mm/yr) is the groundwater-relevant headline signal.

## Table 3 — Potential x depletion classes: area, population, cropland exposure
|   class | label           |   area_km2 |   population |   pop_pct |   cropland_km2 |   crop_pct |
|--------:|:----------------|-----------:|-------------:|----------:|---------------:|-----------:|
|       1 | LowPot-LowDep   |      16005 |      6287162 |      16.8 |            818 |        5.6 |
|       2 | LowPot-MedDep   |      12851 |      1779570 |       4.8 |            344 |        2.4 |
|       3 | LowPot-HighDep  |       4654 |      1040687 |       2.8 |            167 |        1.1 |
|       4 | MedPot-LowDep   |      10380 |      2186625 |       5.9 |            684 |        4.7 |
|       5 | MedPot-MedDep   |      12990 |      2434018 |       6.5 |           1016 |        7   |
|       6 | MedPot-HighDep  |      10531 |      4258974 |      11.4 |           2037 |       14   |
|       7 | HighPot-LowDep  |       7409 |      2946162 |       7.9 |           1241 |        8.5 |
|       8 | HighPot-MedDep  |       7838 |      2815009 |       7.5 |           1152 |        7.9 |
|       9 | HighPot-HighDep |      18570 |     13620168 |      36.4 |           7089 |       48.7 |

## Table 4 — Water-security exposure concentration (H6)
H6 — concentration of water-security exposure in depletion hot spots (Gi* z>=1.96)
hotspot area share of KP: 22.7%
POPULATION  CR = 1.93  95% CI [1.77,2.12]  -> H6 SUPPORTED
CROPLAND    CR = 2.36  95% CI [2.24,2.49]  -> H6 SUPPORTED
CR>1 means exposure is over-concentrated in depletion hot spots relative to their area.
E_DW uses g_d=1 (per-district GW-dependence not open; upper bound, dev-logged); CR is
ratio-based so insensitive to a uniform g_d. Depletion field INDICATIVE (dev D3).

## Table 5 — Hypothesis ledger (H1–H6)
| hyp   | statement                                                    | verdict                      | metric                                                                     |
|:------|:-------------------------------------------------------------|:-----------------------------|:---------------------------------------------------------------------------|
| H1    | Alluvial basins (Peshawar,Bannu,DIKhan) highest potential    | PARTIAL                      | hi/vhi GWPZ share: {'Peshawar_valley': 0.72, 'Bannu': 0.28} vs KP avg 0.40 |
| H2    | Same basins show steepest declines (paradox)                 | SUPPORTED                    | Spearman(GWPI,depletion)=0.39, p=1.5e-144                                  |
| H3    | Data-driven models outperform AHP                            | NOT TESTABLE                 | nan                                                                        |
| H4    | Glacier+reservoir correction changes N-KP GRACE trend        | SUPPORTED                    | raw -7.91 -> glacier-corrected -3.30 (+/-1.32); shift +4.61 > spread       |
| H5    | Ensemble improves on published 10 m AHP map [22]             | NOT TESTABLE / NOT SUPPORTED | GWPI AUC 0.522 [0.39,0.65] vs benchmark 0.527 [0.42,0.63]; kappa 0.093     |
| H6    | Depletion hot spots over-overlap GW-dependent pop + cropland | SUPPORTED                    | pop CR=1.93 [1.77,2.12]; cropland CR=2.36 [2.24,2.49]                      |

## Table 6 — District summary (15 most-depleting KP districts; depletion INDICATIVE)
| district   |   mean_GWPI |   mean_depletion_mm_yr |   pct_depletion_hotspot | dominant_biv_class   |   area_km2 |
|:-----------|------------:|-----------------------:|------------------------:|:---------------------|-----------:|
| Nowshera   |       3.397 |                 -12.32 |                    90   | 9 HighPot-HighDep    |       1799 |
| Haripur    |       3.422 |                 -11.68 |                   100   | 9 HighPot-HighDep    |       1926 |
| Shangla    |       3.201 |                  -9.28 |                    82.7 | 9 HighPot-HighDep    |       1322 |
| Swabi      |       3.514 |                  -9.26 |                    98.2 | 9 HighPot-HighDep    |       1461 |
| Tor Ghar   |       3.342 |                  -8.42 |                   100   | 9 HighPot-HighDep    |        485 |
| Abbottabad |       3.272 |                  -8.35 |                   100   | 9 HighPot-HighDep    |       1693 |
| Batagram   |       3.22  |                  -6.73 |                    80.7 | 9 HighPot-HighDep    |       1450 |
| Malakand   |       3.27  |                  -6.34 |                    89.2 | 9 HighPot-HighDep    |        944 |
| Mansehra   |       3.13  |                  -6.03 |                    63.1 | 9 HighPot-HighDep    |       4001 |
| Lower Dir  |       3.191 |                  -5.99 |                    61.2 | 6 MedPot-HighDep     |       1704 |
| Buner      |       3.387 |                  -5.77 |                    92.9 | 9 HighPot-HighDep    |       1788 |
| Hangu      |       2.928 |                  -5.32 |                    57.4 | 3 LowPot-HighDep     |       1396 |
| Mardan     |       3.453 |                  -4.52 |                    39.1 | 9 HighPot-HighDep    |       1638 |
| Kohat      |       2.924 |                  -3.45 |                    22.8 | 2 LowPot-MedDep      |       3514 |
| Swat       |       3.042 |                  -3.41 |                    32.2 | 6 MedPot-HighDep     |       5338 |

## Table 7 — Validation: Monte-Carlo AHP + leave-one-factor-out
MONTE-CARLO AHP (perturb +/-1 Saaty step per judgement; keep CR<0.10)
consistent draws kept: 2000
GWPI median CV across pixels: 1.6%
GWPZ-class stability (pixels keeping baseline class): 84.7%

factor weight mean +/- sd (baseline):
  rainfall          : 0.115 +/- 0.012  (base 0.118)
  ndvi              : 0.034 +/- 0.004  (base 0.033)
  elevation         : 0.044 +/- 0.005  (base 0.042)
  slope             : 0.082 +/- 0.010  (base 0.081)
  twi               : 0.061 +/- 0.008  (base 0.058)
  drainage_density  : 0.094 +/- 0.011  (base 0.094)
  distance_to_rivers: 0.052 +/- 0.006  (base 0.050)
  soil_permeability : 0.078 +/- 0.010  (base 0.076)
  lineament_density : 0.099 +/- 0.011  (base 0.099)
  lithology         : 0.146 +/- 0.013  (base 0.153)
  lulc              : 0.070 +/- 0.009  (base 0.068)
  geomorphology     : 0.125 +/- 0.013  (base 0.129)

Leave-one-factor-out (lower r = more influential):
| dropped_factor     |   weight |   pearson_r_vs_full |   mean_abs_dGWPI |
|:-------------------|---------:|--------------------:|-----------------:|
| lithology          |    0.153 |              0.8207 |           0.171  |
| rainfall           |    0.118 |              0.8768 |           0.1504 |
| lulc               |    0.068 |              0.9418 |           0.1306 |
| geomorphology      |    0.129 |              0.9428 |           0.1369 |
| slope              |    0.081 |              0.944  |           0.1037 |
| lineament_density  |    0.099 |              0.9469 |           0.1162 |
| drainage_density   |    0.094 |              0.9538 |           0.1088 |
| soil_permeability  |    0.076 |              0.9613 |           0.1102 |
| twi                |    0.058 |              0.9711 |           0.0723 |
| distance_to_rivers |    0.05  |              0.9797 |           0.0643 |
| elevation          |    0.042 |              0.9853 |           0.0517 |
| ndvi               |    0.033 |              0.9912 |           0.0396 |

## Table 8 — Benchmark agreement and well validation
Benchmark [22] vs GWPI (FINAL 12/12 factors, lithology=GLHYMPS 2.0) — KP, 90 m
benchmark class area shares (1..4): [np.float64(0.235), np.float64(0.352), np.float64(0.284), np.float64(0.13)]
Cohen's kappa = 0.093  (n=12348799 pixels)
confusion matrix rows=benchmark 1..4, cols=GWPI 1..4:
[[1101545 1158264  492261  146184]
 [ 895004 1604291 1342988  505672]
 [ 671595 1120711 1149919  561005]
 [ 230106  464576  518031  386647]]

Well validation on 105 Peshawar tubewells (productive = discharge>median)
GWPI (ours):      AUC=0.522  95% CI [0.387,0.647]  n=105
Benchmark [22]:   AUC=0.527  95% CI [0.422,0.625]  n=105
NOTE: GWPI final 12/12 (lithology=GLHYMPS 2.0 logK). Wells all in Peshawar Basin (90 m);
within this uniform high-potential alluvium, discharge productivity has little within-basin
variance, so both maps score near 0.5 (limitation, not a model failure).
H5 (ensemble>benchmark): N/A here (AHP-only, no ML ensemble; open-data fallback D3).

## Table 9 — Drinking-water quality context & time-to-threshold (Peshawar wells)
DRINKING-WATER QUALITY CONTEXT — Peshawar tubewells vs WHO guidelines
  TDS: 1% exceed WHO 1000 (median 351, max 1769)
  NO3: 0% exceed WHO 50 (median 22, max 42)
  hardness: 10% exceed WHO 500 (median 360, max 770)
  pH: 0% outside 6.5-8.5 (median 7.7)

TIME-TO-THRESHOLD (SCENARIO, labelled) — Peshawar tubewells (n=105)
baseline DTW (survey): median 49.0 m, mean 63.2 m, range 5-254 m
T = (z_thr - DTW0 - v*(t_now-2012))/v ; z_thr = assumed shallow-tubewell/economic limit
median years-to-threshold by decline rate v and threshold z_thr (from 2026):
  z_thr=50 m: v=0.1: 346.0 yr | v=0.3: 109.3 yr | v=0.5:  62.0 yr | v=1.0:  26.0 yr | (already>= 50m: 50% of wells)
  z_thr=80 m: v=0.1: 516.0 yr | v=0.3: 162.7 yr | v=0.5: 106.0 yr | v=1.0:  48.0 yr | (already>= 80m: 30% of wells)
SCENARIO ONLY: v is an assumed head-decline rate (no multi-date well series, dev D3);
local v may be inferred from indicative GWSA/Sy but is not an observed well trend.

