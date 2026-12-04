"""Build Paper 19 deliverable PDFs with reportlab (full Unicode via DejaVu fonts):
  Manuscript/Paper19_Manuscript.pdf   -- numbered manuscript, figures, tables, refs
  Manuscript/Paper19_Supplementary.pdf -- provenance, reproducibility, deviations, extended tables
Content is parsed from the existing Markdown/result files; no numbers are invented.
"""
import re, os
from pathlib import Path
import matplotlib
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                                Image, Table, TableStyle, Preformatted, KeepTogether,
                                PageBreak, HRFlowable)

ROOT = Path(r"D:/Papers/Paper 19")
MAN = ROOT/"Manuscript"
RES = ROOT/"04_results"
FIG = ROOT/"05_figures"
ADM = ROOT/"00_admin"

# ---- fonts ----
FD = Path(matplotlib.__file__).parent/"mpl-data"/"fonts"/"ttf"
pdfmetrics.registerFont(TTFont("DJ", str(FD/"DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DJ-B", str(FD/"DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DJ-I", str(FD/"DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFont(TTFont("DJ-BI", str(FD/"DejaVuSans-BoldOblique.ttf")))
pdfmetrics.registerFont(TTFont("DJM", str(FD/"DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("DJ", normal="DJ", bold="DJ-B", italic="DJ-I", boldItalic="DJ-BI")

# ---- styles ----
def S(name, **kw):
    kw.setdefault("fontName", "DJ")
    return ParagraphStyle(name, **kw)
st_title = S("title", fontName="DJ-B", fontSize=15, leading=19, alignment=TA_CENTER, spaceAfter=10)
st_auth  = S("auth", fontSize=10.5, leading=14, alignment=TA_CENTER, spaceAfter=3)
st_affil = S("affil", fontName="DJ-I", fontSize=9, leading=12, alignment=TA_CENTER, spaceAfter=2)
st_h1    = S("h1", fontName="DJ-B", fontSize=12.5, leading=15, spaceBefore=12, spaceAfter=5)
st_h2    = S("h2", fontName="DJ-B", fontSize=10.5, leading=13, spaceBefore=8, spaceAfter=3)
st_body  = S("body", fontSize=9.6, leading=13.6, alignment=TA_JUSTIFY, spaceAfter=6)
st_abs   = S("abs", fontSize=9.3, leading=13, alignment=TA_JUSTIFY, spaceAfter=6)
st_kw    = S("kw", fontSize=9, leading=12, alignment=TA_JUSTIFY, spaceAfter=6, textColor=colors.HexColor("#333333"))
st_cap   = S("cap", fontSize=8.4, leading=11, alignment=TA_JUSTIFY, spaceBefore=3, spaceAfter=10,
             textColor=colors.HexColor("#222222"))
st_ref   = S("ref", fontSize=8.3, leading=11, alignment=TA_LEFT, leftIndent=14, firstLineIndent=-14, spaceAfter=2)
st_cell  = S("cell", fontSize=7.3, leading=9)
st_cellb = S("cellb", fontName="DJ-B", fontSize=7.3, leading=9)
st_note  = S("note", fontName="DJ-I", fontSize=8, leading=11, spaceAfter=6, textColor=colors.HexColor("#444444"))

# ---- inline markdown -> reportlab markup ----
def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def rl(text):
    store = []
    def put(html):
        store.append(html); return f"\x01{len(store)-1}\x01"
    text = re.sub(r"`([^`]+)`", lambda m: put('<font name="DJM" size="8.4">%s</font>' % _esc(m.group(1))), text)
    text = re.sub(r"\*\*(.+?)\*\*", lambda m: put("<b>%s</b>" % _esc(m.group(1))), text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", lambda m: put("<i>%s</i>" % _esc(m.group(1))), text)
    text = _esc(text)
    for _ in range(6):                       # restore repeatedly to resolve nesting
        new = re.sub(r"\x01(\d+)\x01", lambda m: store[int(m.group(1))], text)
        if new == text:
            break
        text = new
    return text

# ---- page frame with footer ----
def make_doc(path, title):
    doc = BaseDocTemplate(str(path), pagesize=A4,
                          leftMargin=2*cm, rightMargin=2*cm, topMargin=1.8*cm, bottomMargin=1.8*cm,
                          title=title, author="Owais Ali; Laiba Tanvir; Muhammad Shahid Iqbal")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main")
    def footer(canvas, d):
        canvas.saveState()
        canvas.setFont("DJ", 7.5)
        canvas.setFillColor(colors.HexColor("#888888"))
        canvas.drawCentredString(A4[0]/2, 1.0*cm, f"{title}  \u00b7  page {d.page}")
        canvas.restoreState()
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=footer)])
    return doc

# ---- pipe-table parsing (from TABLES.md) ----
def parse_tables_md():
    t = (RES/"TABLES.md").read_text(encoding="utf-8")
    out = {}
    cur = None
    for line in t.splitlines():
        m = re.match(r"##\s*Table\s*(\d+)\s*[\u2014\-]\s*(.*)", line)
        if m:
            cur = int(m.group(1)); out[cur] = {"cap": m.group(2).strip(), "pipe": [], "text": []}
            continue
        if cur is None:
            continue
        if line.strip().startswith("|"):
            out[cur]["pipe"].append(line.strip())
        else:
            out[cur]["text"].append(line)
    return out

def pipe_flow(rows, avail):
    data = [r for r in rows if set(r.replace("|", "").strip()) - set(":- ")]
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in data]
    ncol = max(len(r) for r in cells)
    cells = [(r + [""]*ncol)[:ncol] for r in cells]
    head, body = cells[0], cells[1:]
    tdata = [[Paragraph(rl(h), st_cellb) for h in head]]
    for r in body:
        tdata.append([Paragraph(rl(c), st_cell) for c in r])
    # column widths: first wider
    w0 = avail*0.30 if ncol > 1 else avail
    rest = (avail - w0)/(ncol-1) if ncol > 1 else 0
    cw = [w0] + [rest]*(ncol-1)
    tbl = Table(tdata, colWidths=cw, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "DJ-B"),
        ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f3f5f7")]),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("LEFTPADDING", (0,0), (-1,-1), 3), ("RIGHTPADDING", (0,0), (-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ]))
    return tbl

def freetext_flow(lines):
    txt = "\n".join(l.rstrip() for l in lines).strip("\n")
    txt = re.sub(r"\n{3,}", "\n\n", txt)
    return Preformatted(txt, S("pre", fontName="DJM", fontSize=6.3, leading=7.6))

# ---- figure captions ----
FIGCAP = {
 1: "Groundwater potential index / zones (AHP, 12 factors) across Khyber Pakhtunkhwa, 90 m (EPSG:32642). Tile-boundary seams in the source mosaic were removed for display (see Methods / Deviations D11).",
 2: "Bivariate potential \u00d7 depletion classification (3\u00d73). The high-potential/high-depletion \u201cparadox\u201d class is the single largest zone (18.3 % of KP).",
 3: "KP groundwater-storage anomaly (GWSA, Eq. 8): raw four-member ensemble (\u22127.9 mm yr\u207b\u00b9) versus the glacier-corrected series (\u22123.3 mm yr\u207b\u00b9).",
 4: "Getis\u2013Ord Gi* depletion hot spots (z-score) on the indicative downscaled depletion field.",
 5: "Indicative downscaled groundwater-storage trend at 0.05\u00b0, rescaled to the glacier-corrected KP mean (\u22123.3 mm yr\u207b\u00b9).",
 6: "Water-security exposure (population and cropland, % of KP) by bivariate potential \u00d7 depletion class.",
 7: "AHP conditioning-factor weights (Monte-Carlo mean \u00b1 SD, 2000 draws; CR = 0.012).",
}
FIGFILE = {1:"fig1_gwpz.png",2:"fig2_bivariate.png",3:"fig3_gwsa_timeseries.png",
           4:"fig4_gistar.png",5:"fig5_depletion.png",6:"fig6_exposure.png",7:"fig7_weights.png"}

def fig_flow(n, avail):
    ip = FIG/FIGFILE[n]
    from PIL import Image as PImage
    iw, ih = PImage.open(ip).size
    w = avail*0.82
    h = w*ih/iw
    maxh = 20*cm
    if h > maxh:
        h = maxh; w = h*iw/ih
    img = Image(str(ip), width=w, height=h)
    img.hAlign = "CENTER"
    cap = Paragraph(f"<b>Fig. {n}.</b> {rl(FIGCAP[n])}", st_cap)
    return KeepTogether([Spacer(1, 4), img, Spacer(1, 2), cap])

# ================= MAIN MANUSCRIPT =================
def build_manuscript():
    md = (MAN/"Paper19_Manuscript.md").read_text(encoding="utf-8")
    body_md, ref_md = md.split("## References", 1)
    avail = A4[0] - 4*cm
    story = []
    placed_figs = set()
    lines = body_md.splitlines()
    i = 0
    title_done = False
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if ln.startswith("# ") and not title_done:
            story.append(Paragraph(rl(ln[2:].strip()), st_title)); title_done = True; i += 1; continue
        if s.startswith("**Authors:**"):
            story.append(Paragraph(rl(s.replace("**Authors:**","").strip()), st_auth)); i += 1; continue
        if s.startswith("**Affiliation:**"):
            story.append(Paragraph(rl(s.replace("**Affiliation:**","").strip()), st_affil)); i += 1; continue
        if s.startswith("**\\*Corresponding") or s.startswith("**ORCID"):
            clean = s.replace("**", "").replace("\\*", "*")
            story.append(Paragraph(rl(clean), st_affil)); i += 1; continue
        if s == "---" or s.startswith(">"):
            i += 1; continue
        if s.startswith("## Abstract"):
            story.append(Spacer(1,8)); story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#999999")))
            story.append(Paragraph("Abstract", st_h1)); i += 1
            buf = []
            while i < len(lines) and not lines[i].startswith("## ") and not lines[i].strip().startswith("**Keywords"):
                if lines[i].strip(): buf.append(lines[i].strip())
                i += 1
            story.append(Paragraph(rl(" ".join(buf).replace("**","")), st_abs)); continue
        if s.startswith("**Keywords:**"):
            kw = s.replace("**Keywords:**","").strip(); i += 1
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#","**","-","|","---")):
                kw += " " + lines[i].strip(); i += 1
            story.append(Paragraph("Keywords: " + rl(kw.replace("**","")), st_kw))
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#999999")))
            continue
        m = re.match(r"^###\s+(.*)", ln)
        if m:
            story.append(Paragraph(rl(m.group(1).strip()), st_h2)); i += 1; continue
        m = re.match(r"^##\s+(.*)", ln)
        if m:
            story.append(Paragraph(rl(m.group(1).strip()), st_h1)); i += 1; continue
        if s.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:]); i += 1
            for it in items:
                story.append(Paragraph("\u2022 " + rl(it), S("li", fontSize=9.4, leading=12.8,
                             leftIndent=10, firstLineIndent=-8, spaceAfter=2, alignment=TA_JUSTIFY)))
            story.append(Spacer(1,4)); continue
        if s == "":
            i += 1; continue
        # paragraph
        buf = [s]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^#{1,6}\s", lines[i]) \
                and lines[i].strip() != "---" and not lines[i].strip().startswith("- "):
            buf.append(lines[i].strip()); i += 1
        para = " ".join(buf)
        story.append(Paragraph(rl(para.replace("**","")), st_body))
        for fn in re.findall(r"Fig\.?\s*(\d)", para):
            n = int(fn)
            if n in FIGFILE and n not in placed_figs:
                story.append(fig_flow(n, avail)); placed_figs.add(n)
    # leftover figures
    for n in range(1, 8):
        if n not in placed_figs:
            story.append(fig_flow(n, avail)); placed_figs.add(n)

    # references
    story.append(PageBreak())
    story.append(Paragraph("References", st_h1))
    for n, txt in sorted(((int(a), b) for a, b in
                          re.findall(r"\[(\d+)\]\s*(.*?)(?=\n\[\d+\]|\Z)", ref_md, flags=re.S)), key=lambda x: x[0]):
        story.append(Paragraph(f"[{n}] " + rl(" ".join(txt.split())), st_ref))

    # tables
    T = parse_tables_md()
    story.append(PageBreak())
    story.append(Paragraph("Tables", st_h1))
    story.append(Paragraph("All values are produced by the analysis code in <font name='DJM' size='8'>03_code/</font> "
                           "and written to <font name='DJM' size='8'>04_results/</font>; no value is hand-entered.", st_note))
    for n in sorted(T):
        blk = T[n]
        flows = [Paragraph(f"<b>Table {n}.</b> {rl(blk['cap'])}", st_cap)]
        if blk["pipe"]:
            flows.append(pipe_flow(blk["pipe"], avail))
        extra = [l for l in blk["text"] if l.strip()]
        if extra and not blk["pipe"]:
            flows.append(freetext_flow(blk["text"]))
        elif extra and blk["pipe"]:
            # trailing note lines after a pipe table
            note = " ".join(l.strip() for l in extra)
            if note:
                flows.append(Paragraph(rl(note), st_note))
        story.append(KeepTogether(flows) if n not in (2,) else flows[0])
        if n == 2:
            for f in flows[1:]:
                story.append(f)
        story.append(Spacer(1, 8))

    doc = make_doc(MAN/"Paper19_Manuscript.pdf", "Paper 19 \u2014 Groundwater potential & depletion, Khyber Pakhtunkhwa")
    doc.build(story)
    print("built Paper19_Manuscript.pdf")

# ================= SUPPLEMENTARY =================
def md_section(story, text, h1):
    story.append(Paragraph(h1, st_h1))
    for ln in text.splitlines():
        s = ln.strip()
        if not s:
            continue
        if s.startswith("| ") or s.startswith("|---") or set(s) <= set("|-: "):
            continue  # tables handled separately
        m = re.match(r"^#{1,6}\s+(.*)", ln)
        if m:
            story.append(Paragraph(rl(m.group(1)), st_h2)); continue
        if s.startswith("- ") or s.startswith("* "):
            story.append(Paragraph("\u2022 " + rl(s[2:]), S("li2", fontSize=8.8, leading=12,
                         leftIndent=10, firstLineIndent=-8, spaceAfter=2, alignment=TA_JUSTIFY))); continue
        story.append(Paragraph(rl(s), S("sb", fontSize=8.9, leading=12.4, alignment=TA_JUSTIFY, spaceAfter=4)))

def build_supplementary():
    avail = A4[0] - 4*cm
    story = []
    story.append(Paragraph("Supplementary Material", st_title))
    story.append(Paragraph("From Hotspots to Safe Harvests: A Spatially Targeted Path to Food-Water "
                           "Security in Khyber Pakhtunkhwa, Pakistan", st_auth))
    story.append(Paragraph("Owais Ali, Muhammad Shahid Iqbal \u2014 Institute of Space Technology, Islamabad", st_affil))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#999999")))
    story.append(Spacer(1,6))

    # S1 provenance (render the markdown table properly)
    prov = (ADM/"DATA_PROVENANCE.md").read_text(encoding="utf-8")
    story.append(Paragraph("S1. Data provenance and checksums", st_h1))
    for ln in prov.splitlines():
        s = ln.strip()
        if s.startswith("|"):
            continue
        if s.startswith("#"):
            continue
        if s:
            story.append(Paragraph(rl(s), st_note))
    pipe = [l.strip() for l in prov.splitlines() if l.strip().startswith("|")]
    if pipe:
        story.append(pipe_flow(pipe, avail))
    story.append(Spacer(1,8))

    # S2 reproducibility
    story.append(PageBreak())
    md_section(story, (ROOT/"07_submission"/"REPRODUCIBILITY.md").read_text(encoding="utf-8"),
               "S2. Reproducibility")

    # S3 deviations
    story.append(PageBreak())
    md_section(story, (ADM/"DEVIATIONS.md").read_text(encoding="utf-8"), "S3. Deviations from the methodology")

    # S4 reference verification
    story.append(PageBreak())
    story.append(Paragraph("S4. Reference DOI verification (Crossref)", st_h1))
    cc = (RES/"crossref_check.txt").read_text(encoding="utf-8", errors="replace")
    story.append(freetext_flow(cc.splitlines()))

    # S5 extended diagnostic tables (free-text result dumps)
    story.append(PageBreak())
    story.append(Paragraph("S5. Extended diagnostic tables", st_h1))
    story.append(Paragraph("Full analysis output for the tables summarised in the main text.", st_note))
    T = parse_tables_md()
    for n in sorted(T):
        blk = T[n]
        story.append(Paragraph(f"<b>Table {n} (full).</b> {rl(blk['cap'])}", st_cap))
        if blk["pipe"]:
            story.append(pipe_flow(blk["pipe"], avail))
        extra = [l for l in blk["text"] if l.strip()]
        if extra:
            story.append(freetext_flow(blk["text"]))
        story.append(Spacer(1, 8))

    doc = make_doc(MAN/"Paper19_Supplementary.pdf", "Paper 19 \u2014 Supplementary Material")
    doc.build(story)
    print("built Paper19_Supplementary.pdf")

if __name__ == "__main__":
    build_manuscript()
    build_supplementary()
