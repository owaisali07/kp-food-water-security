# Submission package — Paper 19

**Title:** Groundwater potential, GRACE-derived depletion, and drinking-water and food-security
exposure in Khyber Pakhtunkhwa, Pakistan: a reproducible open-data assessment

**Authors:** Owais Ali, Muhammad Shahid Iqbal (corresponding: shahid.iqbal@grel.ist.edu.pk)
Department of Space Science, Institute of Space Technology, Islamabad, Pakistan.

## Contents
| File | Description |
|---|---|
| `Paper19_Manuscript.pdf` | **Formatted, numbered manuscript PDF** (figures, tables, references, page numbers) |
| `Paper19_Supplementary.pdf` | **Supplementary material PDF** (provenance + checksums, reproducibility, deviations, DOI verification, extended tables) |
| `Paper19_Manuscript.tex` | Manuscript in Springer Nature `sn-jnl` LaTeX format |
| `Paper19_Manuscript.md` | Authoritative manuscript (Markdown; identical content) |
| `figures/fig1_gwpz.png` … `fig7_weights.png` | 7 main figures, 600 dpi |
| `TABLES.md` | All result tables (auto-generated from `04_results/`) |
| `REPRODUCIBILITY.md` | Environment, datasets, pipeline, seeds |
| `DATA_PROVENANCE.md`, `SHA256SUMS.txt` | Input dataset provenance + checksums |
| `NUMBERS_LEDGER.csv` | Every headline number traced to its source result file |
| `references_clean.txt`, `crossref_check.txt` | Reference list + Crossref DOI verification |
| `DEVIATIONS.md` | Documented methodology fallbacks |
| `requirements.txt` | Pinned Python environment |

## Figure list
1. GWPI / groundwater-potential zones (90 m).
2. Bivariate potential × depletion (3×3); high-potential/high-depletion is the largest class.
3. KP GWSA time series — raw ensemble vs glacier-corrected.
4. Getis-Ord Gi* depletion hot spots.
5. Indicative downscaled depletion (0.05°).
6. Population & cropland exposure by bivariate class.
7. AHP conditioning-factor weights.

## Note on the LaTeX file
`Paper19_Manuscript.tex` targets the Springer Nature `sn-jnl` document class. It must be
compiled with Springer's article template bundle present (`sn-jnl.cls` and its support files,
from the Springer Nature LaTeX template). The file was generated programmatically from the
Markdown source with full Unicode→LaTeX mapping and `\cite{}`/`\bibitem{}` cross-references (57 of 59
references cited in-text, resolving to a 59-item `thebibliography`; the 2 uncited entries —
Dynamic World and IMERG — are alternative datasets not used, retained for completeness). It
has **not** been compile-checked in this environment because a TeX distribution and
`sn-jnl.cls` were not available here. A structural pre-flight (environment nesting, math-mode
`$` balance, `\cite`↔`\bibitem` key matching, figure-path existence, brace balance) passed
with no errors. Run `pdflatex` (×2, for references) after adding the class file.

## Zero-fabrication statement
No quantitative value in the manuscript is hand-entered. Each is produced by code in
`03_code/`, written to `04_results/`, and audited in `NUMBERS_LEDGER.csv`. The reference list
was DOI-verified against Crossref (`crossref_check.txt`).
