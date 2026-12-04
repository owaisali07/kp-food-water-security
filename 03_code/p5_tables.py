"""Phase 3: assemble manuscript tables (markdown) from the real result CSVs/txt only.
Output: 04_results/TABLES.md
"""
import pandas as pd
from config import RESULTS

def md(df):
    return df.to_markdown(index=False)

def main():
    out = ["# Paper 19 — Result Tables (auto-generated from 04_results/, zero fabrication)\n"]

    # Table 1: AHP weights + consistency
    w = pd.read_csv(RESULTS/"ahp_weights.csv")
    w["weight"] = w["weight"].round(3)
    cons = (RESULTS/"ahp_consistency.txt").read_text().strip()
    out += ["## Table 1 — AHP conditioning-factor weights (12 factors)", md(w),
            f"\nConsistency: {cons}\n"]

    # Table 2: GWSA trends + H4
    out += ["## Table 2 — GWSA depletion trend and glacier/reservoir correction (eq 8)",
            (RESULTS/"gwsa_kp_trend.txt").read_text().strip(), "",
            (RESULTS/"h4_corrections.txt").read_text().strip(), ""]

    # Table 3: bivariate + management zones + exposure
    ex = pd.read_csv(RESULTS/"exposure_by_class.csv")
    out += ["## Table 3 — Potential x depletion classes: area, population, cropland exposure", md(ex), ""]

    # Table 4: concentration ratios (H6)
    out += ["## Table 4 — Water-security exposure concentration (H6)",
            (RESULTS/"exposure_CR.txt").read_text().strip(), ""]

    # Table 5: hypotheses ledger
    h = pd.read_csv(RESULTS/"HYPOTHESES.csv")
    out += ["## Table 5 — Hypothesis ledger (H1–H6)", md(h[["hyp","statement","verdict","metric"]]), ""]

    # Table 6: district summary (top 15 by depletion)
    d = pd.read_csv(RESULTS/"district_summary.csv").head(15)
    out += ["## Table 6 — District summary (15 most-depleting KP districts; depletion INDICATIVE)",
            md(d), ""]

    # Table 7: validation (MC + LOFO)
    lofo = pd.read_csv(RESULTS/"lofo.csv")
    out += ["## Table 7 — Validation: Monte-Carlo AHP + leave-one-factor-out",
            (RESULTS/"ahp_montecarlo.txt").read_text().strip(), "",
            "Leave-one-factor-out (lower r = more influential):", md(lofo), ""]

    # Table 8: benchmark + well AUC
    out += ["## Table 8 — Benchmark agreement and well validation",
            (RESULTS/"benchmark_kappa.txt").read_text().strip(), "",
            (RESULTS/"well_auc.txt").read_text().strip(), ""]

    # Table 9: DW quality + time-to-threshold
    out += ["## Table 9 — Drinking-water quality context & time-to-threshold (Peshawar wells)",
            (RESULTS/"dw_quality.txt").read_text().strip(), "",
            (RESULTS/"time_to_threshold.txt").read_text().strip(), ""]

    (RESULTS/"TABLES.md").write_text("\n".join(out)+"\n", encoding="utf-8")
    print("wrote 04_results/TABLES.md with 9 tables")

if __name__ == "__main__":
    main()
