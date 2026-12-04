"""Fig. 1 of Paper 19: methodology flowchart (groundwater potential zonation x depletion trajectories, KP / Peshawar Basin).
Layout: numbered stage bands on the left; two modelling columns (static potential | dynamic depletion) with header bars; a central
lane for the data shared by both columns (wells, published 10 m map) so that every connector is short and none crosses another.
One list of elements drives both outputs: Figures/Fig1_Methodology_Flowchart.{png,pdf,svg} and an editable .drawio file.
No title inside the figure (journal artwork rules)."""
from pathlib import Path
from xml.sax.saxutils import escape
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

OUT = Path(__file__).resolve().parents[1] / 'Figures'
plt.rcParams['font.family'] = 'Arial'
INK = '#1d1d1f'
# (fill, edge) per element kind — muted, colour-blind-safe hues
COL = dict(data=('#e4eef8', '#1f4e79'), pot=('#fdf0e1', '#b05f12'), dep=('#f8e3e3', '#9e2a2b'), shared=('#ffffff', '#1f4e79'),
           integ=('#ebe5f5', '#5b3f8c'), val=('#eeeeee', '#4d4d4d'), out=('#e3f1df', '#2e6b30'))
W_, H_ = 100, 141
LX0, LX1, RX0, RX1 = 9, 45, 63, 99           # left / right modelling columns
LC, RC, MC = (LX0 + LX1) / 2, (RX0 + RX1) / 2, (LX1 + RX0) / 2
LW, RW = LX1 - LX0, RX1 - RX0

# stage bands: (y0, y1, label)
BANDS = [(1, 19, '1  DATA'), (19, 94, '2  MODELLING'), (94, 108, '3  INTEGRATION'), (108, 120, '4  VALIDATION'), (120, 140, '5  OUTPUTS')]
# header bars over the two columns: (x-centre, width, y, text, kind)
HEADERS = [(LC, LW, 21, 'GROUNDWATER POTENTIAL  (static)', 'pot'), (RC, RW, 21, 'GROUNDWATER DEPLETION  (dynamic)', 'dep')]
# boxes: (id, x-centre, y-top, width, height, kind, title, body)
B = [
    ('d1', LC, 3, LW, 14, 'data', 'Thematic and Earth-observation data',
     'Copernicus DEM 30 m · Sentinel-2 · WorldCover / Dynamic World\nSoilGrids · GSP geology / GLiM / GLHYMPS\nCHIRPS / IMERG · MERIT Hydro'),
    ('d2', RC, 3, RW, 14, 'data', 'Water-storage data',
     'GRACE / GRACE-FO mascons (JPL, CSR)\nGLDAS Noah / CLSM · ERA5-Land\nglacier mass change · reservoir area and level'),
    ('a1', LC, 27, LW, 11, 'pot', 'A  Twelve conditioning factors (30 m)',
     'lithology, geomorphology, lineament density, slope,\ndrainage density, soil permeability, LULC, rainfall,\nelevation, TWI, distance to rivers, NDVI; VIF < 5'),
    ('a2', LC, 41.5, LW, 9, 'pot', 'B1  Knowledge-driven: AHP', 'pairwise weights, CR < 0.10\n→ groundwater potential index (GWPI)'),
    ('a3', LC, 54.5, LW, 9, 'pot', 'B2  Data-driven: FR, RF, XGBoost', 'productive vs non-productive wells;\nspatial block cross-validation (25 km)'),
    ('a4', LC, 67.5, LW, 9, 'pot', 'B3  AUC-weighted ensemble', 'five GWPZ classes (quantiles);\nPeshawar Basin at 10–30 m'),
    ('a5', LC, 80.5, LW, 9, 'pot', 'B4  Benchmark against published map', 'area-matched 4 classes; confusion matrix,\nCohen’s κ by district and zone; AUC on same wells'),
    ('b1', RC, 27, RW, 11, 'dep', 'C1  Groundwater storage anomaly',
     'GWSA = TWSA − SMSA − SWEA − CWSA\n− glacier mass change − reservoir storage\n2 mascons × 2 land models (ensemble)'),
    ('b2', RC, 41.5, RW, 9, 'dep', 'C2  Downscaling to 0.05°', 'random forest on rainfall, ET, soil moisture,\nLULC; kept where sign agrees with wells'),
    ('b3', RC, 54.5, RW, 9, 'dep', 'C3  Well-based storage change', 'water-table decline Δh → ΔS = Sᵧ Δh;\nSᵧ sampled by lithology'),
    ('b4', RC, 67.5, RW, 9, 'dep', 'C4  Trends and change points', 'harmonic deseasonalisation; modified Mann–Kendall,\nSen slope, Pettitt'),
    ('b5', RC, 80.5, RW, 9, 'dep', 'C5  Depletion velocity and hot spots', 'mm/yr (GRACE) and m/yr (wells);\nGetis–Ord Gi* clusters of decline'),
    ('s1', MC, 52.5, 15, 13, 'shared', 'In-situ wells', 'borewell yield, specific\ncapacity, water tables\n(KP Irrigation, PHED,\nPCRWR, WAPDA; request)'),
    ('s2', MC, 78.5, 15, 13, 'shared', 'Zenodo (CC BY 4.0)', 'KP GWPZ map, 10 m\n(Sarwar et al. 2024)\nPeshawar tubewells,\nn = 105 (Adnan 2022)'),
    ('i1', (LX0 + RX1) / 2, 96.5, RX1 - LX0, 9.5, 'integ', 'D  Integration: potential × depletion',
     '3 × 3 bivariate classes · MAR priority (high potential, significant decline, gentle slope, permeable soil, seasonal runoff)\nabstraction-control zones (low potential, rapid decline) · summaries by district and union council'),
    ('v1', (LX0 + RX1) / 2, 110, RX1 - LX0, 8, 'val', 'Validation and uncertainty',
     'AUC on held-out wells and Peshawar tubewells · GRACE vs well storage · ensemble, Sᵧ and AHP-weight spread · leave-one-factor-out'),
    ('o1', 21.5, 126, 25, 11, 'out', 'GWPZ map', 'KP 30 m and Peshawar Basin\n10–30 m, with benchmark'),
    ('o2', 54, 126, 25, 11, 'out', 'Depletion trajectories', 'GRACE and well-based,\n2003–2025'),
    ('o3', 86.5, 126, 25, 11, 'out', 'Decision-support map', 'MAR priority and\nabstraction zoning'),
]
G = {b[0]: b for b in B}


def box_edges(bid):
    _, x, y, w, h, *_ = G[bid]
    return dict(top=(x, y), bottom=(x, y + h), left=(x - w / 2, y + h / 2), right=(x + w / 2, y + h / 2), cx=x, y0=y, y1=y + h)


# connectors as polylines (arrow at the last point); solid = main flow, dashed = data from the central lane
C = []
for a, b in [('d1', 'a1'), ('a1', 'a2'), ('a2', 'a3'), ('a3', 'a4'), ('a4', 'a5'), ('d2', 'b1'), ('b1', 'b2'), ('b2', 'b3'), ('b3', 'b4'), ('b4', 'b5')]:
    C.append(([box_edges(a)['bottom'], box_edges(b)['top']], False))
C += [([box_edges('a5')['bottom'], (LC, 96.5)], False), ([box_edges('b5')['bottom'], (RC, 96.5)], False),
      ([box_edges('i1')['bottom'], box_edges('v1')['top']], False)]
yb = 123                                                     # output bus
C += [([box_edges('v1')['bottom'], (54, yb)], False)]
for o in ('o1', 'o3'):
    C.append(([(54, yb), (G[o][1], yb), (G[o][1], 126)], False))
C.append(([(54, yb), (54, 126)], False))
ys1, ys2 = box_edges('s1'), box_edges('s2')
C += [([(MC - 7.5, G['a3'][2] + 4.5), (LX1, G['a3'][2] + 4.5)], True),       # wells -> B2
      ([(MC + 7.5, G['b3'][2] + 4.5), (RX0, G['b3'][2] + 4.5)], True),       # wells -> C3
      ([(MC - 7.5, G['a5'][2] + 4.5), (LX1, G['a5'][2] + 4.5)], True)]       # published map -> B4


def draw():
    fig = plt.figure(figsize=(7.2, 7.2 * H_ / W_)); ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W_); ax.set_ylim(H_, 0); ax.axis('off')
    for i, (y0, y1, lab) in enumerate(BANDS):
        ax.add_patch(Rectangle((0.5, y0), W_ - 1, y1 - y0, fc='#f7f7f7' if i % 2 == 0 else '#ffffff', ec='none', zorder=0))
        ax.add_patch(Rectangle((0.5, y0), 5.2, y1 - y0, fc='#2b2b2b', ec='white', lw=0.8, zorder=1))
        ax.text(3.1, (y0 + y1) / 2, lab, rotation=90, ha='center', va='center', color='white', fontsize=6.4, fontweight='bold', zorder=2)
    for x, w, y, t, k in HEADERS:
        ax.add_patch(FancyBboxPatch((x - w / 2, y), w, 3.4, boxstyle='round,pad=0,rounding_size=0.8', fc=COL[k][1], ec='none', zorder=5))
        ax.text(x, y + 1.75, t, ha='center', va='center', color='white', fontsize=6.6, fontweight='bold', zorder=6)
    for pts, dashed in C:
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color='#6b6b6b' if dashed else '#3a3a3a', lw=0.8, ls=(0, (3, 2)) if dashed else '-', zorder=2, solid_capstyle='butt')
        ax.annotate('', xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle='-|>,head_length=0.45,head_width=0.22',
                    color='#6b6b6b' if dashed else '#3a3a3a', lw=0.8, shrinkA=0, shrinkB=0), zorder=3)
    for bid, x, y, w, h, k, title, body in B:
        fc, ec = COL[k]
        ax.add_patch(FancyBboxPatch((x - w / 2, y), w, h, boxstyle='round,pad=0,rounding_size=1.0', fc=fc, ec=ec,
                                    lw=1.3 if k == 'shared' else 0.9, ls='--' if k == 'shared' else '-', zorder=4))
        if k not in ('shared',):
            ax.add_patch(Rectangle((x - w / 2 + 0.25, y + 0.9), 0.9, h - 1.8, fc=ec, ec='none', zorder=5))   # accent strip
        nl = body.count('\n') + 1
        ty = y + h / 2 - nl * 0.95 - 0.1
        ax.text(x, ty, title, ha='center', va='center', fontsize=6.5, fontweight='bold', color=INK, zorder=6)
        ax.text(x, ty + 1.45 + nl * 0.95, body, ha='center', va='center', fontsize=5.6, color=INK, linespacing=1.3, zorder=6)
    for ext in ('png', 'pdf', 'svg'):
        fig.savefig(OUT / f'Fig1_Methodology_Flowchart.{ext}', dpi=600, facecolor='white')
    plt.close(fig)


def drawio():
    s = 8.5
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for i, (y0, y1, lab) in enumerate(BANDS):
        cells.append(f'<mxCell id="band{i}" value="" style="rounded=0;fillColor={"#F7F7F7" if i % 2 == 0 else "#FFFFFF"};strokeColor=none;" '
                     f'vertex="1" parent="1"><mxGeometry x="{0.5 * s:.0f}" y="{y0 * s:.0f}" width="{(W_ - 1) * s:.0f}" height="{(y1 - y0) * s:.0f}" as="geometry"/></mxCell>')
        cells.append(f'<mxCell id="lab{i}" value="{escape(lab)}" style="rounded=0;fillColor=#2B2B2B;strokeColor=#FFFFFF;fontColor=#FFFFFF;'
                     f'fontStyle=1;fontSize=9;horizontal=0;fontFamily=Helvetica;" vertex="1" parent="1"><mxGeometry x="{0.5 * s:.0f}" '
                     f'y="{y0 * s:.0f}" width="{5.2 * s:.0f}" height="{(y1 - y0) * s:.0f}" as="geometry"/></mxCell>')
    for i, (x, w, y, t, k) in enumerate(HEADERS):
        cells.append(f'<mxCell id="hdr{i}" value="{escape(t)}" style="rounded=1;arcSize=20;fillColor={COL[k][1]};strokeColor=none;fontColor=#FFFFFF;'
                     f'fontStyle=1;fontSize=9;fontFamily=Helvetica;" vertex="1" parent="1"><mxGeometry x="{(x - w / 2) * s:.0f}" y="{y * s:.0f}" '
                     f'width="{w * s:.0f}" height="{3.4 * s:.0f}" as="geometry"/></mxCell>')
    for bid, x, y, w, h, k, title, body in B:
        fc, ec = COL[k]
        val = escape(f'<b>{title}</b><br><font style="font-size:8px">' + body.replace('\n', '<br>') + '</font>', {'"': '&quot;'})
        dash = 'dashed=1;strokeWidth=1.5;' if k == 'shared' else ''
        cells.append(f'<mxCell id="{bid}" value="{val}" style="rounded=1;arcSize=6;whiteSpace=wrap;html=1;fillColor={fc};strokeColor={ec};{dash}'
                     f'fontFamily=Helvetica;fontSize=9;" vertex="1" parent="1"><mxGeometry x="{(x - w / 2) * s:.0f}" y="{y * s:.0f}" '
                     f'width="{w * s:.0f}" height="{h * s:.0f}" as="geometry"/></mxCell>')
    for i, (pts, dashed) in enumerate(C):
        way = ''.join(f'<mxPoint x="{px * s:.0f}" y="{py * s:.0f}"/>' for px, py in pts[1:-1])
        st = 'dashed=1;strokeColor=#6B6B6B;' if dashed else 'strokeColor=#3A3A3A;'
        cells.append(f'<mxCell id="e{i}" style="endArrow=block;endSize=5;html=1;rounded=0;{st}" edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
                     f'<mxPoint x="{pts[0][0] * s:.0f}" y="{pts[0][1] * s:.0f}" as="sourcePoint"/><mxPoint x="{pts[-1][0] * s:.0f}" '
                     f'y="{pts[-1][1] * s:.0f}" as="targetPoint"/>' + (f'<Array as="points">{way}</Array>' if way else '') + '</mxGeometry></mxCell>')
    xml = ('<mxfile host="drawio" type="device"><diagram id="fig1" name="Fig1_Methodology"><mxGraphModel grid="0" page="1" '
           f'pageWidth="{W_ * s:.0f}" pageHeight="{H_ * s:.0f}" background="#FFFFFF"><root>' + '\n'.join(cells) + '</root></mxGraphModel></diagram></mxfile>')
    (OUT / 'Fig1_Methodology_Flowchart.drawio').write_text(xml, encoding='utf-8')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True); draw(); drawio(); print('saved Fig1 png/pdf/svg/drawio in', OUT)
