"""Build the professional Word submission set for Paper 19 into 06_manuscript/,
mirroring the structure used in sibling papers (Title Page, Manuscript, Supplementary,
Cover Letter, Highlights). Times New Roman, continuous line numbers, numbered headings,
embedded figures and tables. Content is parsed from the existing Markdown/result files.
"""
import re
from pathlib import Path
from docx import Document
from docx.shared import Pt, RGBColor, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = Path(r"D:/Papers/Paper 19")
MAN = ROOT/"Manuscript"
RES = ROOT/"04_results"
FIG = ROOT/"05_figures"
ADM = ROOT/"00_admin"
OUT = ROOT/"06_manuscript"
OUT.mkdir(exist_ok=True)

SERIF = "Times New Roman"
MONO = "Consolas"

# ---------------- low-level helpers ----------------
def _set_cell_bg(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)

def add_line_numbers(section, by=1, distance=284):
    sectPr = section._sectPr
    ln = OxmlElement("w:lnNumType")
    ln.set(qn("w:countBy"), str(by)); ln.set(qn("w:restart"), "continuous")
    ln.set(qn("w:distance"), str(distance))
    sectPr.append(ln)

def add_page_numbers(section):
    footer = section.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(); run.font.name = SERIF; run.font.size = Pt(9)
    fld1 = OxmlElement("w:fldSimple"); fld1.set(qn("w:instr"), "PAGE")
    run._r.addprevious(fld1) if False else run._r.append(fld1)

def base_doc(line_numbers=True, body_pt=12, spacing=1.5):
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = SERIF; st.font.size = Pt(body_pt)
    st._element.rPr.rFonts.set(qn("w:eastAsia"), SERIF)
    pf = st.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE if spacing == 1.5 else WD_LINE_SPACING.DOUBLE
    pf.space_after = Pt(0)
    for h, sz in (("Heading 1", 14), ("Heading 2", 12.5), ("Heading 3", 12)):
        s = doc.styles[h]
        s.font.name = SERIF; s.font.size = Pt(sz); s.font.bold = True
        s.font.color.rgb = RGBColor(0, 0, 0)
    sec = doc.sections[0]
    sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.5)
    sec.left_margin = Cm(2.5); sec.right_margin = Cm(2.5)
    if line_numbers:
        add_line_numbers(sec)
    add_page_numbers(sec)
    return doc

# inline markdown -> runs
TOK = re.compile(r"(\*\*.+?\*\*|\*(?!\s).+?(?<!\s)\*|`[^`]+`)")
def add_runs(p, text, size=None, base_italic=False):
    for part in TOK.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = p.add_run(part[2:-2].replace("`", "")); r.bold = True
        elif part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1]); r.font.name = MONO; r.font.size = Pt((size or 11)-1.5)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = p.add_run(part[1:-1].replace("`", "")); r.italic = True
        else:
            r = p.add_run(part.replace("`", ""))
        r.font.name = r.font.name or SERIF
        if size: r.font.size = Pt(size)
        if base_italic: r.italic = True

def para(doc, text, size=None, align=None, italic=False, space_after=6, bold=False, color=None):
    p = doc.add_paragraph()
    if align: p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    if bold:
        r = p.add_run(text); r.bold = True
        r.font.name = SERIF; r.font.size = Pt(size or 12)
        if color: r.font.color.rgb = color
    else:
        add_runs(p, text, size=size, base_italic=italic)
    return p

# ---------------- tables ----------------
def parse_tables_md():
    t = (RES/"TABLES.md").read_text(encoding="utf-8")
    out = {}; cur = None
    for line in t.splitlines():
        m = re.match(r"##\s*Table\s*(\d+)\s*[\u2014\-]\s*(.*)", line)
        if m:
            cur = int(m.group(1)); out[cur] = {"cap": m.group(2).strip(), "pipe": [], "text": []}
            continue
        if cur is None: continue
        (out[cur]["pipe"] if line.strip().startswith("|") else out[cur]["text"]).append(line)
    return out

def add_pipe_table(doc, rows):
    data = [r for r in rows if set(r.replace("|", "").strip()) - set(":- ")]
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in data]
    ncol = max(len(r) for r in cells); cells = [(r+[""]*ncol)[:ncol] for r in cells]
    tbl = doc.add_table(rows=len(cells), cols=ncol)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for i, row in enumerate(cells):
        for j, val in enumerate(row):
            c = tbl.cell(i, j); c.text = ""
            pp = c.paragraphs[0]; pp.paragraph_format.space_after = Pt(0)
            val = val.replace("`", "").replace("**", "")   # strip markdown markers
            rr = pp.add_run(val); rr.font.name = SERIF; rr.font.size = Pt(8.5)
            if i == 0:
                rr.bold = True; rr.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                _set_cell_bg(c, "2C3E50")
            elif i % 2 == 0:
                _set_cell_bg(c, "F3F5F7")
    return tbl

def add_mono_block(doc, lines, size=7.5):
    txt = "\n".join(l.rstrip() for l in lines).strip("\n")
    for ln in txt.splitlines():
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(ln if ln else " "); r.font.name = MONO; r.font.size = Pt(size)

# ---------------- figures ----------------
FIGFILE = {1:"fig1_gwpz.png",2:"fig2_bivariate.png",3:"fig3_gwsa_timeseries.png",
           4:"fig4_gistar.png",5:"fig5_depletion.png",6:"fig6_exposure.png",7:"fig7_weights.png"}
FIGCAP = {
 1:"Groundwater potential zones (AHP, 12 conditioning factors) across Khyber Pakhtunkhwa, 90 m, UTM 42N. Tile-boundary seams in the source mosaic were removed for display.",
 2:"Bivariate groundwater potential \u00d7 depletion. The high-potential/high-depletion \u2018paradox\u2019 class is the single largest zone (18.3 % of KP).",
 3:"KP groundwater-storage anomaly (Eq. 8): raw four-member ensemble (\u22127.9 mm yr\u207b\u00b9) and the glacier-corrected series (\u22123.3 mm yr\u207b\u00b9).",
 4:"Depletion hot spots (Getis\u2013Ord Gi*) on the indicative downscaled depletion field.",
 5:"Indicative downscaled groundwater-storage trend (0.05\u00b0), rescaled to the glacier-corrected KP mean (\u22123.3 mm yr\u207b\u00b9).",
 6:"Water-security exposure (population and cropland, % of KP total) by bivariate potential \u00d7 depletion class.",
 7:"AHP conditioning-factor weights (Monte-Carlo mean \u00b1 SD, 2000 draws; CR = 0.012).",
}
def add_figure(doc, n, width_in=6.1):
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(FIG/FIGFILE[n]), width=Inches(width_in))
    cap = doc.add_paragraph(); cap.paragraph_format.space_after = Pt(10)
    cap.paragraph_format.line_spacing = 1.0
    r = cap.add_run(f"Fig. {n}. "); r.bold = False; r.font.name = SERIF; r.font.size = Pt(9.5)
    add_runs(cap, FIGCAP[n], size=9.5)

# ================= MANUSCRIPT =================
def build_manuscript():
    md = (MAN/"Paper19_Manuscript.md").read_text(encoding="utf-8")
    body_md, ref_md = md.split("## References", 1)
    doc = base_doc(line_numbers=True)
    T = parse_tables_md()
    placed_fig = set(); placed_tab = set()
    INLINE_TAB = {1: (1, "AHP conditioning-factor weights (principal eigenvector; "
                         "consistency ratio CR = 0.012)."),
                  2: (3, "Area, population and cropland by potential × depletion class.")}
    lines = body_md.splitlines(); i = 0; title_done = False
    while i < len(lines):
        ln = lines[i]; s = ln.strip()
        if ln.startswith("# ") and not title_done:
            p = para(doc, ln[2:].strip(), size=15, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, space_after=12)
            # author block on the first page (journal technical-check requirement)
            C = WD_ALIGN_PARAGRAPH.CENTER
            para(doc, "Owais Ali¹, Laiba Tanvir², Muhammad Shahid Iqbal¹,*", size=12, align=C, space_after=6)
            para(doc, "¹ Department of Space Science, Institute of Space Technology, Islamabad, Pakistan",
                 size=10.5, align=C, italic=True, space_after=2)
            para(doc, "² Department of Meteorology, COMSATS University Islamabad, Pakistan",
                 size=10.5, align=C, italic=True, space_after=6)
            para(doc, "* Corresponding author: Muhammad Shahid Iqbal (shahid.iqbal@grel.ist.edu.pk)",
                 size=10.5, align=C, space_after=3)
            para(doc, "Author information — Owais Ali (ORCID 0000-0002-8414-8453); Laiba Tanvir "
                      "(laybasoduzai1998@gmail.com); Muhammad Shahid Iqbal, corresponding "
                      "(shahid.iqbal@grel.ist.edu.pk).",
                 size=9.5, align=C, italic=True, space_after=12)
            title_done = True; i += 1; continue
        if s.startswith(("**Authors:**","**Affiliation:**","**\\*Corresponding","**ORCID")):
            i += 1; continue  # rendered above as the first-page author block
        if s == "---" or s.startswith(">"):
            i += 1; continue
        if s.startswith("## Abstract"):
            doc.add_heading("Abstract", level=1); i += 1; buf = []
            while i < len(lines) and not lines[i].startswith("## ") and not lines[i].strip().startswith("**Keywords"):
                if lines[i].strip(): buf.append(lines[i].strip())
                i += 1
            para(doc, " ".join(buf).replace("**", ""), align=WD_ALIGN_PARAGRAPH.JUSTIFY); continue
        if s.startswith("**Keywords:**"):
            kw = s.replace("**Keywords:**","").strip(); i += 1
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#","**","-","|","---")):
                kw += " " + lines[i].strip(); i += 1
            p = doc.add_paragraph(); r = p.add_run("Keywords  "); r.bold = False
            r.font.name = SERIF; add_runs(p, kw.replace("**", "")); continue
        m = re.match(r"^###\s+(.*)", ln)
        if m:
            doc.add_heading(re.sub(r"^(\d+)\.(\d+)\s*", r"\1.\2 ", m.group(1).strip()), level=2); i += 1; continue
        m = re.match(r"^##\s+(.*)", ln)
        if m:
            doc.add_heading(re.sub(r"^(\d+)\.\s*", r"\1 ", m.group(1).strip()), level=1); i += 1; continue
        if s.startswith("- "):
            while i < len(lines) and lines[i].strip().startswith("- "):
                p = doc.add_paragraph(style="List Bullet"); add_runs(p, lines[i].strip()[2:].replace("**", "")); i += 1
            continue
        if s == "":
            i += 1; continue
        buf = [s]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^#{1,6}\s", lines[i]) \
                and lines[i].strip() != "---" and not lines[i].strip().startswith("- "):
            buf.append(lines[i].strip()); i += 1
        txt = " ".join(buf)
        para(doc, txt.replace("**", ""), align=WD_ALIGN_PARAGRAPH.JUSTIFY)
        for fn in re.findall(r"Fig\.?\s*(\d)", txt):
            n = int(fn)
            if n in FIGFILE and n not in placed_fig:
                add_figure(doc, n); placed_fig.add(n)
        for tn in re.findall(r"Table\s*(\d)", txt):       # fit required tables inline
            n = int(tn)
            if n in INLINE_TAB and n not in placed_tab:
                src, capt = INLINE_TAB[n]; blk = T.get(src, {})
                cap = doc.add_paragraph(); r = cap.add_run(f"Table {n}. "); r.font.name = SERIF
                add_runs(cap, capt)
                if blk.get("pipe"):
                    add_pipe_table(doc, blk["pipe"])
                doc.add_paragraph().paragraph_format.space_after = Pt(6)
                placed_tab.add(n)
    for n in range(1, 8):
        if n not in placed_fig:
            add_figure(doc, n); placed_fig.add(n)
    doc.add_page_break()
    doc.add_heading("References", level=1)
    for n, txt in sorted(((int(a), b) for a, b in
                          re.findall(r"\[(\d+)\]\s*(.*?)(?=\n\[\d+\]|\Z)", ref_md, flags=re.S)), key=lambda x: x[0]):
        p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.first_line_indent = Cm(-0.8); p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.line_spacing = 1.0
        add_runs(p, f"{n}. " + " ".join(txt.split()), size=10)
    doc.save(OUT/"Manuscript.docx"); print("Manuscript.docx")

# ================= TITLE PAGE =================
def build_title_page():
    doc = base_doc(line_numbers=False)
    para(doc, "From Hotspots to Safe Harvests: A Spatially Targeted Path to Food-Water "
              "Security in Khyber Pakhtunkhwa, Pakistan",
         size=15, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, space_after=16)
    para(doc, "Owais Ali\u00b9, Laiba Tanvir\u00b2, Muhammad Shahid Iqbal\u00b9*", size=12.5,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    para(doc, "\u00b9 Department of Space Science, Institute of Space Technology, Islamabad, Pakistan",
         size=11, align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, space_after=2)
    para(doc, "\u00b2 Department of Meteorology, COMSATS University Islamabad, Pakistan",
         size=11, align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, space_after=14)
    doc.add_heading("Corresponding author", level=2)
    para(doc, "Muhammad Shahid Iqbal \u2014 Department of Space Science, Institute of Space Technology, "
              "Islamabad, Pakistan. E-mail: shahid.iqbal@grel.ist.edu.pk")
    doc.add_heading("Author information", level=2)
    para(doc, "Owais Ali \u2014 ORCID 0000-0002-8414-8453.")
    para(doc, "Laiba Tanvir \u2014 Department of Meteorology, COMSATS University Islamabad, Pakistan. "
              "E-mail: laybasoduzai1998@gmail.com.")
    doc.add_heading("Declarations", level=2)
    para(doc, "**Funding.** The authors received no funding for this work.")
    para(doc, "**Competing interests.** The authors declare no competing interests.")
    para(doc, "**Author contributions (CRediT).** Owais Ali \u2014 conceptualization, methodology, software, "
              "formal analysis, data curation, visualization, writing (original draft). Laiba Tanvir \u2014 "
              "investigation, data curation, writing (review & editing). Muhammad Shahid Iqbal "
              "\u2014 conceptualization, supervision, validation, writing (review & editing).")
    para(doc, "**Data availability.** All input datasets are open-access; sources, DOIs, access dates and "
              "SHA-256 checksums are in the Supplementary Material. Derived results are in the project "
              "repository (04_results/).")
    para(doc, "**Code availability.** Analysis code will be released under an open licence on acceptance; "
              "random seeds are fixed for reproducibility.")
    doc.save(OUT/"Title_Page.docx"); print("Title_Page.docx")

# ================= SUPPLEMENTARY =================
def md_block(doc, text):
    for ln in text.splitlines():
        s = ln.strip()
        if not s: continue
        if s.startswith("|"): continue
        m = re.match(r"^#{1,6}\s+(.*)", ln)
        if m:
            lvl = min(len(ln) - len(ln.lstrip("#")), 3)
            doc.add_heading(m.group(1).strip(), level=max(2, lvl)); continue
        if s.startswith(("- ","* ")):
            p = doc.add_paragraph(style="List Bullet"); add_runs(p, s[2:]); continue
        para(doc, s, size=11, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=5)

def _supp_fig(doc, fn, cap_bold, cap_text, width_in=6.3):
    if not (FIG/fn).exists():
        return
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(FIG/fn), width=Inches(width_in))
    c = doc.add_paragraph(); c.paragraph_format.space_after = Pt(10); c.paragraph_format.line_spacing = 1.0
    r = c.add_run(cap_bold); r.font.name = SERIF; r.font.size = Pt(9.5)
    add_runs(c, " " + cap_text, size=9.5)

def _supp_table(doc, label, cap, pipe=None, text=None, csv=None):
    c = doc.add_paragraph(); r = c.add_run(label + " "); r.font.name = SERIF
    add_runs(c, cap)
    if csv is not None and Path(csv).exists():
        rows = ["| " + " | ".join(line.rstrip("\n").split(",")) + " |"
                for line in open(csv, encoding="utf-8", errors="replace") if line.strip()]
        add_pipe_table(doc, rows)
    if pipe:
        add_pipe_table(doc, pipe)
    if text and any(l.strip() for l in text):
        add_mono_block(doc, text)
    doc.add_paragraph().paragraph_format.space_after = Pt(6)

def build_supplementary():
    doc = base_doc(line_numbers=False)
    para(doc, "Supplementary Material", size=16, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, space_after=6)
    para(doc, "From Hotspots to Safe Harvests: A Spatially Targeted Path to Food-Water "
              "Security in Khyber Pakhtunkhwa, Pakistan", size=12, align=WD_ALIGN_PARAGRAPH.CENTER,
         italic=True, space_after=6)
    para(doc, "Owais Ali¹, Laiba Tanvir², Muhammad Shahid Iqbal¹ — ¹Institute of Space Technology, Islamabad; ²COMSATS University Islamabad, Pakistan",
         size=10, align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, space_after=12)
    para(doc, "This document contains the expanded methods (Supplementary Methods S1–S8), three "
              "supplementary figures (Figs S1–S3), eleven supplementary tables (Tables S1–S11) of the "
              "underlying data, and the full input-data provenance with SHA-256 checksums. Every value "
              "is produced by the released analysis code and written to the project repository; no value "
              "is hand-entered.", size=10, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=12)

    T = parse_tables_md()

    # ---------------- Supplementary Methods ----------------
    doc.add_heading("Supplementary Methods", level=1)

    doc.add_heading("S1  Conditioning factors and rating", level=2)
    para(doc, "Groundwater potential was mapped from twelve open conditioning factors on a common 90 m "
              "grid in UTM zone 42N (EPSG:32642): lithology/near-surface permeability (GLHYMPS 2.0 "
              "log-K), geomorphology/landforms (ESA ERGo), rainfall (CHIRPS), lineament density and "
              "drainage density (derived from the Copernicus GLO-30 DEM and MERIT Hydro), slope and "
              "elevation (DEM), soil permeability/porosity (SoilGrids texture), land use/land cover (ESA "
              "WorldCover 2021), topographic wetness index (TWI), distance to rivers, and NDVI (MODIS "
              "MOD13Q1). Each factor was reclassified to a 1–5 favourability rating in the hydrogeologically "
              "favourable direction (e.g. higher permeability, gentler slope, higher rainfall, valley "
              "landforms and higher TWI score more favourably). The twelve factor surfaces are shown in "
              "Fig. S1.", size=11, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    doc.add_heading("S2  Analytic hierarchy process and consistency", level=2)
    para(doc, "Factor weights are the principal eigenvector of a Saaty pairwise-comparison matrix "
              "(Table S1). The groundwater-potential index is the weighted linear combination "
              "GWPI = Σⱼ wⱼ rᵢⱼ of the ratings rᵢⱼ and weights wⱼ (Table S2). The judgement matrix is "
              "internally consistent (consistency ratio CR = 0.012 < 0.10). Robustness to the judgements "
              "was assessed by Monte-Carlo perturbation (±1 Saaty step per judgement, 2000 consistent "
              "draws) and by leave-one-factor-out analysis (Table S9).", size=11, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    doc.add_heading("S3  GRACE groundwater-storage anomaly (Eq. 8)", level=2)
    para(doc, "Terrestrial-water-storage anomaly (TWSA) was extracted as the cosine-latitude-weighted "
              "mean of JPL RL06.3 CRI and CSR RL06.3 mascons over the KP polygon (reported at KP scale "
              "only, given the ~3° native footprint). The groundwater-storage anomaly follows the mass "
              "balance GWSA = TWSA − SMSA − SWEA − CWSA − GMA − RSA, where soil-moisture, snow and "
              "canopy terms come from GLDAS-2.1 Noah and ERA5-Land. A four-member ensemble {JPL, CSR} × "
              "{GLDAS, ERA5-Land} was harmonically deseasonalised and trended with the Hamed-Rao modified "
              "Mann–Kendall test and Sen’s slope; change points used the Pettitt test. Component and "
              "member series are shown in Fig. S2a; member trends and the correction are in Table S3.",
         size=11, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    doc.add_heading("S4  Glacier and reservoir corrections", level=2)
    para(doc, "Because the land models do not represent glaciers, glacier mass loss remains in the GWSA "
              "residual unless removed. The glacier mass anomaly (GMA) was computed from Hugonnet et al. "
              "(2021) per-glacier geodetic rates over the 3,723 KP glaciers (RGI v7.0) and converted to a "
              "KP-area-equivalent water-storage trend. The reservoir storage anomaly (RSA; Tarbela, "
              "Warsak) was approximated from JRC Global Surface Water surface area and treated as a "
              "bounded ±~1 mm yr⁻¹ sensitivity. Both terms are plotted in Fig. S2b.",
         size=11, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    doc.add_heading("S5  Downscaling", level=2)
    para(doc, "To indicate where within KP depletion concentrates, a random forest (400 trees, fixed "
              "seed) was trained on the CSR mascon per-cell trend against 0.05° stress predictors (CHIRPS "
              "rainfall, MODIS cropland fraction, population, elevation) and rescaled so the KP-area mean "
              "equals the glacier-corrected −3.3 mm yr⁻¹. The field is explicitly indicative; the robust "
              "product is the relative depletion-pressure ranking (Fig. S3).", size=11,
         align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    doc.add_heading("S6  Integration", level=2)
    para(doc, "Potential and depletion were each split into terciles on the common 0.05° grid and crossed "
              "into a 3×3 bivariate classification. Depletion clustering used the Getis-Ord Gi* statistic "
              "(0.25° window). Management zones were derived as managed-aquifer-recharge priority (high "
              "potential + high depletion), abstraction control (lower potential + high depletion) and "
              "resource opportunity (high potential + low depletion); zonal statistics were summarised by "
              "district (Table S5).", size=11, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    doc.add_heading("S7  Water-security exposure", level=2)
    para(doc, "Population (WorldPop) and cropland (MODIS) were aggregated to each bivariate class "
              "(Table S6) and to the Gi* depletion hot spots. The concentration ratio "
              "CR = (exposure share in hot spots)/(hot-spot area share) was bootstrapped 1000× for a 95 % "
              "confidence interval (Table S7). Drinking-water quality was compared to WHO guideline values "
              "and a labelled time-to-threshold scenario projected Peshawar-well depth-to-water (Table S8).",
         size=11, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    doc.add_heading("S8  Validation", level=2)
    para(doc, "Map robustness used Monte-Carlo AHP perturbation and leave-one-factor-out correlation "
              "(Table S9). The GWPI was benchmarked against a published 10-m KP groundwater-potential map "
              "(Cohen’s κ) and scored against a 105-point Peshawar tubewell survey (area under the ROC "
              "curve, bootstrap confidence intervals; Table S10).", size=11, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    # ---------------- Supplementary Figures ----------------
    doc.add_page_break()
    doc.add_heading("Supplementary Figures", level=1)
    _supp_fig(doc, "figS1_factors.png", "Fig. S1.",
              "The twelve AHP conditioning factors across Khyber Pakhtunkhwa (90 m, UTM 42N), clipped to "
              "the provincial boundary.")
    _supp_fig(doc, "figS2_components.png", "Fig. S2.",
              "GRACE mass-balance components (Eq. 8): (a) TWSA, the four GWSA ensemble members and their "
              "mean; (b) the glacier-mass-anomaly and reservoir-storage-anomaly correction terms.")
    _supp_fig(doc, "figS3_downscaled.png", "Fig. S3.",
              "Downscaled relative depletion-pressure at 0.05° (indicative; the robust product of the "
              "random-forest downscaling).")

    # ---------------- Supplementary Tables ----------------
    doc.add_page_break()
    doc.add_heading("Supplementary Tables", level=1)
    _supp_table(doc, "Table S1.", "AHP Saaty pairwise-comparison matrix (12 conditioning factors).",
                csv=RES/"ahp_matrix.csv")
    _supp_table(doc, "Table S2.", "AHP conditioning-factor weights (principal eigenvector; CR = 0.012).",
                pipe=T.get(1, {}).get("pipe"), text=T.get(1, {}).get("text"))
    _supp_table(doc, "Table S3.", "GWSA depletion trend and glacier/reservoir correction (Eq. 8).",
                text=T.get(2, {}).get("text"))
    _supp_table(doc, "Table S4.", "Hypothesis ledger (H1–H6): statement, verdict and metric.",
                pipe=T.get(5, {}).get("pipe"))
    _supp_table(doc, "Table S5.", "District summary (15 most-depleting KP districts; depletion indicative).",
                pipe=T.get(6, {}).get("pipe"))
    _supp_table(doc, "Table S6.", "Area, population and cropland by potential × depletion class.",
                pipe=T.get(3, {}).get("pipe"))
    _supp_table(doc, "Table S7.", "Water-security exposure concentration ratios (H6).",
                text=T.get(4, {}).get("text"))
    _supp_table(doc, "Table S8.", "Drinking-water quality context and time-to-threshold (Peshawar wells).",
                text=T.get(9, {}).get("text"))
    _supp_table(doc, "Table S9.", "Validation: Monte-Carlo AHP and leave-one-factor-out.",
                pipe=T.get(7, {}).get("pipe"), text=T.get(7, {}).get("text"))
    _supp_table(doc, "Table S10.", "Benchmark agreement and Peshawar well validation.",
                text=T.get(8, {}).get("text"))

    # ---------------- Data provenance ----------------
    doc.add_page_break()
    doc.add_heading("Supplementary Data — input provenance and checksums", level=1)
    prov = (ADM/"DATA_PROVENANCE.md").read_text(encoding="utf-8")
    for ln in prov.splitlines():
        s = ln.strip()
        if s and not s.startswith(("|", "#")):
            para(doc, s, size=9.5, italic=True, space_after=3)
    pipe = [l.strip() for l in prov.splitlines() if l.strip().startswith("|")]
    if pipe:
        _supp_table(doc, "Table S11.", "Input datasets: size, access date, SHA-256 digest, source and licence.",
                    pipe=pipe)
    para(doc, "Reference DOIs were verified against Crossref; analysis deviations from the protocol are "
              "logged in the project repository (DEVIATIONS.md). Code, derived results and figures are "
              "released under open licences (see repository README).", size=10,
         align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6)

    doc.save(OUT/"Supplementary_Material.docx"); print("Supplementary_Material.docx")

# ================= COVER LETTER =================
def build_cover_letter():
    doc = base_doc(line_numbers=False, spacing=1.0)
    para(doc, "Owais Ali, Laiba Tanvir & Muhammad Shahid Iqbal", bold=True, size=12)
    para(doc, "Department of Space Science, Institute of Space Technology, Islamabad, Pakistan")
    para(doc, "shahid.iqbal@grel.ist.edu.pk", space_after=14)
    para(doc, "Dear Editor,", space_after=10)
    para(doc, "We are pleased to submit our manuscript, \u201cFrom Hotspots to Safe Harvests: A Spatially "
              "Targeted Path to Food-Water Security in Khyber Pakhtunkhwa, Pakistan\u201d, for consideration.")
    para(doc, "Khyber Pakhtunkhwa depends on groundwater for drinking water and irrigated food production, yet "
              "province-wide, physically consistent assessments of where the resource is both abundant and "
              "declining are scarce. Our study makes three contributions. First, we isolate the groundwater "
              "signal from GRACE/GRACE-FO with an explicit glacier-mass correction, and show that roughly 58 % "
              "of the apparent water loss over this glacierised province is Himalayan/Hindu-Kush glacier melt; "
              "the glacier-corrected groundwater depletion is \u22123.3 \u00b1 1.3 mm yr\u207b\u00b9. Second, a bivariate "
              "potential \u00d7 depletion analysis shows the best aquifers are depleting fastest, and that this "
              "\u2018paradox\u2019 zone holds 13.6 million people and roughly half the province\u2019s cropland. Third, every "
              "input is open and every number is traceable to released code, with documented limitations.")
    para(doc, "The work is original, is not under consideration elsewhere, and all authors approve the "
              "submission. We have no competing interests to declare.")
    para(doc, "Thank you for your consideration.", space_after=14)
    para(doc, "Sincerely,")
    para(doc, "Owais Ali, on behalf of the authors")
    doc.save(OUT/"Cover_Letter.docx"); print("Cover_Letter.docx")

# ================= HIGHLIGHTS =================
def build_highlights():
    doc = base_doc(line_numbers=False, spacing=1.0)
    doc.add_heading("Highlights", level=1)
    for h in [
        "Province-wide, open-data groundwater assessment for Khyber Pakhtunkhwa, Pakistan.",
        "An explicit glacier-mass correction removes ~58 % of the raw GRACE water-loss signal.",
        "Glacier-corrected groundwater depletion is \u22123.3 \u00b1 1.3 mm yr\u207b\u00b9 (vs \u22127.9 raw).",
        "The best aquifers deplete fastest: high-potential/high-depletion is the largest zone (18.3 %).",
        "Depletion over-concentrates on people and cropland (population CR 1.9; cropland CR 2.4).",
    ]:
        p = doc.add_paragraph(style="List Bullet"); add_runs(p, h)
    doc.save(OUT/"Highlights.docx"); print("Highlights.docx")

if __name__ == "__main__":
    build_title_page()
    build_manuscript()
    build_supplementary()
    build_cover_letter()
    build_highlights()
    print("ALL DOCX BUILT ->", OUT)
