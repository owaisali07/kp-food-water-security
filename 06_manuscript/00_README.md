# Paper 19 — manuscript submission set (`06_manuscript/`)

Professional, submission-ready documents. Each is provided as **Word (.docx)** and **PDF**.
The Manuscript carries **continuous line numbers** (every line, restarting continuously) in
both formats, as required for peer review.

| File | Purpose |
|---|---|
| `Title_Page.docx` / `.pdf` | Title, authors, affiliation, corresponding author, ORCID, declarations (funding, competing interests, CRediT contributions, data & code availability) |
| `Manuscript.docx` / `.pdf` | Main manuscript — numbered sections 1–6, Abstract, keywords, 7 numbered figures, 9 numbered tables, numbered references [1]–[59]. Line-numbered. Times New Roman, 1.5 spacing |
| `Supplementary_Material.docx` / `.pdf` | S1 data provenance + SHA-256 checksums · S2 reproducibility · S3 deviations · S4 Crossref DOI verification · S5 extended diagnostic tables |
| `Cover_Letter.docx` / `.pdf` | Cover letter to the editor |
| `Highlights.docx` / `.pdf` | Five-point highlights |

## Notes
- **Figures** are publication-quality maps/charts (`05_figures/`, 600 dpi): clean km
  coordinates, scale bar, north arrow, district boundaries, a Pakistan locator inset and
  framed colorbars. Built by `03_code/p5_figures_pro.py`.
- **Documents** are generated from the authoritative content by `03_code/p5_build_docx.py`
  (Word) and converted to PDF with Microsoft Word. Every quantitative value traces to
  `04_results/`; no number is hand-entered.
- To regenerate: run `p5_figures_pro.py`, then `p5_build_docx.py`, then the docx→pdf step.
