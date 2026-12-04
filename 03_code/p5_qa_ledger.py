"""Phase 5 QA: NUMBERS_LEDGER — ground every headline number in the manuscript to a source file.
For each claim: confirm the value exists in its source result file AND appears in the manuscript text.
Flags any claim where the manuscript value is NOT found in the source (possible fabrication) or not in
the manuscript (possible omission). Zero-fabrication audit.
Output: 00_admin/NUMBERS_LEDGER.csv
"""
import pandas as pd
from config import RESULTS, ROOT, ADMIN

MS = (ROOT/"Manuscript"/"Paper19_Manuscript.md").read_text(encoding="utf-8", errors="replace")

def src(fn):
    p = RESULTS/fn
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""

# (quantity, source_file, source_value, manuscript_form[rounded as it appears in prose])
LEDGER = [
    ("KP area km2", "gma_kp.txt", "100,916", "100,916"),
    ("KP glacier area km2", "glacier_kp_area.txt", "2324.8", "2,325"),
    ("KP glaciers n", "glacier_kp_area.txt", "3723", "3,723"),
    ("AHP CR", "ahp_consistency.txt", "0.0119", "0.012"),
    ("lithology weight", "ahp_weights.csv", "0.1525", "0.153"),
    ("GWPI range max", "gwpi_report.txt", "4.70", "4.70"),
    ("benchmark kappa", "benchmark_kappa.txt", "0.093", "0.093"),
    ("GWPI well AUC", "well_auc.txt", "0.522", "0.522"),
    ("benchmark well AUC", "well_auc.txt", "0.527", "0.527"),
    ("TWSA trend mm/yr", "grace_kp_twsa_trend.txt", "-9.74", "-9.7"),
    ("GWSA raw ensemble mm/yr", "gwsa_kp_trend.txt", "-7.9", "-7.9"),
    ("GMA trend mm/yr", "h4_corrections.txt", "-4.82", "-4.82"),
    ("glacier-corrected GWSA mm/yr", "h4_corrections.txt", "-3.30", "-3.3"),
    ("bivariate HighPot-HighDep km2", "integration_report.txt", "18570", "18,570"),
    ("bivariate HighPot-HighDep pct", "integration_report.txt", "18.3", "18.3"),
    ("Gi* sig hotspot km2", "integration_report.txt", "23017", "23,017"),
    ("MAR priority km2", "integration_report.txt", "18570", "18,570"),
    ("abstraction control km2", "integration_report.txt", "15185", "15,185"),
    ("population CR", "exposure_CR.txt", "1.93", "1.93"),
    ("cropland CR", "exposure_CR.txt", "2.36", "2.36"),
    ("paradox pop", "exposure_by_class.csv", "13620168", "13.6 million"),
    ("paradox cropland km2", "exposure_by_class.csv", "7089", "7,089"),
    ("MC GWPI CV", "ahp_montecarlo.txt", "1.6", "1.6"),
    ("MC class stability", "ahp_montecarlo.txt", "84.7", "84.7"),
    ("wells DTW median m", "peshawar_wells_qc.txt", "49.0", "49 m"),
]

def norm(s):  # compare ignoring thousands separators and unicode/ASCII minus
    return s.replace(",", "").replace("−", "-").replace(" ", "").replace(" ", "")

def main():
    rows = []
    for q, fn, val, msform in LEDGER:
        s = src(fn)
        in_src = (val in s) or (norm(val) in norm(s))
        in_ms = (msform in MS) or (norm(msform) in norm(MS))
        status = "OK" if (in_src and in_ms) else ("SRC_MISSING" if not in_src else "MS_MISSING")
        rows.append({"quantity": q, "source_value": val, "manuscript_form": msform,
                     "source_file": fn, "in_source": in_src, "in_manuscript": in_ms,
                     "status": status})
    df = pd.DataFrame(rows)
    df.to_csv(ADMIN/"NUMBERS_LEDGER.csv", index=False)
    print(df.to_string(index=False))
    bad = df[df.status != "OK"]
    print(f"\n{len(df)} claims checked; {len(bad)} need attention")
    if len(bad):
        print(bad[["quantity","source_value","manuscript_form","status"]].to_string(index=False))

if __name__ == "__main__":
    main()
