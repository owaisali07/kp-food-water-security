"""Part B: AHP weights for the 12 conditioning factors (eq 3-4).
Pairwise matrix on Saaty's 1-9 scale from hydrogeological importance ranking for KP.
Computes principal eigenvector weights, lambda_max, CI, CR (must be < 0.10, n=12).
Outputs: 04_results/ahp_matrix.csv, ahp_weights.csv.
"""
import numpy as np, pandas as pd
from config import RESULTS, AHP_CR_MAX

# Importance ranking (most -> least influential on GW potential in KP), highest score = most important
FACTORS = ["lithology", "geomorphology", "rainfall", "lineament_density", "drainage_density",
           "slope", "soil_permeability", "lulc", "twi", "distance_to_rivers", "elevation", "ndvi"]
SCORE = {"lithology": 9.0, "geomorphology": 8.0, "rainfall": 7.0, "lineament_density": 6.0,
         "drainage_density": 5.5, "slope": 5.0, "soil_permeability": 4.5, "lulc": 4.0,
         "twi": 3.5, "distance_to_rivers": 3.0, "elevation": 2.5, "ndvi": 2.0}
RI_TABLE = {1:0,2:0,3:0.58,4:0.90,5:1.12,6:1.24,7:1.32,8:1.41,9:1.45,10:1.49,11:1.51,12:1.48}

def to_saaty(ratio):
    """Map a raw importance ratio to the nearest Saaty integer 1..9 (reciprocal if <1)."""
    if ratio >= 1:
        return float(min(9, max(1, round(ratio))))
    return 1.0 / min(9, max(1, round(1.0 / ratio)))

def build_matrix():
    n = len(FACTORS)
    A = np.ones((n, n))
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            A[i, j] = to_saaty(SCORE[FACTORS[i]] / SCORE[FACTORS[j]])
    # enforce exact reciprocity (upper drives lower)
    for i in range(n):
        for j in range(i + 1, n):
            A[j, i] = 1.0 / A[i, j]
    return A

def ahp(A):
    n = A.shape[0]
    w, v = np.linalg.eig(A)
    k = np.argmax(w.real)
    lam = w[k].real
    vec = np.abs(v[:, k].real); vec = vec / vec.sum()
    CI = (lam - n) / (n - 1)
    CR = CI / RI_TABLE[n]
    return vec, lam, CI, CR

def main():
    A = build_matrix()
    weights, lam, CI, CR = ahp(A)
    pd.DataFrame(A, index=FACTORS, columns=FACTORS).to_csv(RESULTS / "ahp_matrix.csv")
    wdf = pd.DataFrame({"factor": FACTORS, "weight": weights}).sort_values("weight", ascending=False)
    wdf.to_csv(RESULTS / "ahp_weights.csv", index=False)
    print("AHP weights (sorted):")
    print(wdf.to_string(index=False))
    print(f"\nlambda_max={lam:.4f}  CI={CI:.4f}  RI={RI_TABLE[12]}  CR={CR:.4f}  "
          f"({'OK <0.10' if CR < AHP_CR_MAX else 'FAIL >=0.10'})")
    (RESULTS / "ahp_consistency.txt").write_text(
        f"n=12, lambda_max={lam:.4f}, CI={CI:.4f}, RI={RI_TABLE[12]}, CR={CR:.4f}, "
        f"{'consistent (CR<0.10)' if CR < AHP_CR_MAX else 'INCONSISTENT'}\n")

if __name__ == "__main__":
    main()
