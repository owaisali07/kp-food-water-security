"""Build Manuscript/Paper19_Methodology_IEEE.html (IEEE two-column style shared with Papers 11-12).
References come from Literature_Review/references_verified.json (all DOIs verified on Crossref/DataCite); the script
fails if citations do not first appear in order 1..N or if any reference is uncited."""
import json, re, sys
from pathlib import Path
import latex2mathml.converter as l2m

ROOT = Path(__file__).resolve().parents[1]
REFS = json.load(open(ROOT / 'Literature_Review' / 'references_verified.json', encoding='utf-8'))
TITLE = ('Unraveling the Groundwater Crisis in Northwestern Pakistan: High-Resolution Potential Zonation and Rapid Depletion '
         'Trajectories Across Peshawar Valley and Khyber Pakhtunkhwa')
_eq = [0]


def eq(tex, numbered=True):
    m = l2m.convert(tex, display='block')
    if numbered:
        _eq[0] += 1
    return f'<div class="eq">{m}<span class="no">{f"({_eq[0]})" if numbered else ""}</span></div>'


def table(no, title, head, widths, rows):
    th = ''.join(f'<th style="width:{w}%">{h}</th>' for h, w in zip(head, widths))
    tr = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows)
    return (f'<div class="span"><table><caption><span class="tn">TABLE {no}</span><span class="tt">{title}</span></caption>'
            f'<thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>')


S1 = f"""
<h2>I. Related Work</h2>
<p>Groundwater is being depleted in many of the world’s major aquifers, and the losses are now visible from space [@famiglietti2014], [@rodell2018] and in
in-situ well records [@jasechko2024]. Pakistan is among the largest groundwater users. Tubewell development has outpaced regulation [@qureshi2020], water tables
in the Indus plains have fallen [@watto2016], and abstraction across the irrigated Indus basin has been quantified from remote sensing [@cheema2014].
Satellite gravimetry from the Gravity Recovery and Climate Experiment (GRACE) has been combined with physical models to manage Indus
groundwater [@iqbal2017], and GRACE and GRACE Follow-On (GRACE-FO) data show declining storage in the Indus basin [@dharpure2025]. Downscaled GRACE coupled with
a hydrological model improved storage estimates for the irrigated Indus basin [@arshad2022], following the approach that first revealed
groundwater depletion in north-western India [@rodell2009].</p>
<p>Groundwater potential zone (GWPZ) mapping uses remote sensing and geographic information systems (GIS) to rank where aquifers are
likely to be productive [@diazalcaide2019]. Multi-criteria decision methods weight thematic layers by expert judgement [@machiwal2011]. Comparisons show that the
analytical hierarchy process (AHP), frequency ratio (FR) and certainty factor models can disagree [@razandi2015], [@das2019], and machine-learning models
such as boosted regression trees and random forests (RF) often outperform knowledge-driven weights when well data are available [@naghibi2016],
[@rahmati2016].</p>
<p>In Khyber Pakhtunkhwa (KP), GWPZ studies have so far covered single districts or basins: Swat with the multi-influence-factor method
[@nasir2018], part of the Peshawar basin with hydrogeophysical surveys [@muhammad2017] and Dera Ismail Khan with AHP [@tabassum2025]. Urban growth has been linked to
aquifer depletion in Mardan [@yar2020], and AHP and FR have been compared in an agro-urban region of Pakistan [@arshad2020]. The only
province-wide product is a 10 m GWPZ map of KP released in 2024 by the GIS Laboratory of the Directorate General Soil and Water
Conservation and the International Water Management Institute (IWMI) [@sarwar2024]. It combines seven layers (rainfall, land cover, slope,
drainage density, geology, soil texture and lineament density) by AHP and reports an AUC of 0.70 against 300 depth-to-water-table points.
Three gaps remain. First, this map is knowledge-driven, uses seven layers and has not been compared with data-driven models or
validated against well yields, and no other study covers all of KP, from the glaciated north to the southern alluvial basins. Second,
the GRACE studies above work at the scale of the Indus basin and its irrigated plains, and none resolves KP or removes the glacier and
reservoir signals that contaminate storage anomalies in the north. Third, potential and depletion are studied separately, so the places
where high potential coincides with rapid decline, which matter most for managed aquifer recharge (MAR) and abstraction control, are not
identified. This study addresses these gaps with four questions: (RQ1) where is groundwater potential highest across KP and the Peshawar
Basin; (RQ2) how fast is groundwater storage declining, and where; (RQ3) do high-potential alluvial basins also show the steepest
declines; and (RQ4) where should MAR and abstraction zoning be targeted?</p>
"""

S2 = f"""
<h2>II. Study Area and Data</h2>
<h3>A. Study Area</h3>
<p>KP lies between about 31° and 37°N and 69° and 74°E, including the districts merged into the province in 2018. It spans the
glaciated Hindu Kush and Karakoram ranges of Chitral, Swat, Dir and Kohistan; the intermontane Peshawar Basin, filled with Quaternary
alluvium of the Kabul and Swat rivers; and the southern basins of Kohat, Bannu and Dera Ismail Khan on the right bank of the Indus.
Rainfall comes from the summer monsoon in the east and from western disturbances in winter and spring, and snow and glacier melt sustain
river baseflow from the north. The Peshawar Basin (Peshawar, Charsadda, Nowshera, Mardan and Swabi districts) is analysed in more detail
because it combines rapid urban growth with intensive tubewell irrigation, and because open tubewell measurements exist for Peshawar
district [@adnan2022].</p>

<h3>B. Datasets</h3>
<p>Table I lists the datasets. Terrain derivatives come from the Copernicus 30 m digital elevation model (DEM) [@copdem2022]. Sentinel-2
imagery [@drusch2012] provides the normalised difference vegetation index (NDVI) and enhances lineaments. Land use and land cover come from ESA
WorldCover [@zanaga2022] and its 2016–2025 dynamics from Dynamic World [@brown2022]. Soil texture comes from SoilGrids 2.0 [@poggio2021]. Lithology is taken from
the Geological Survey of Pakistan (GSP) maps, with the global lithological map GLiM [@hartmann2012] as a fallback and GLHYMPS permeability and
porosity [@gleeson2014] as priors for hydraulic properties. Rainfall comes from CHIRPS [@funk2015] and GPM IMERG [@huffman2023], soil moisture and snow from
ERA5-Land [@munozsabater2021], and flow directions from MERIT Hydro [@yamazaki2019].</p>
<p>Terrestrial water storage anomalies (TWSA) come from GRACE [@tapley2004] and GRACE-FO [@landerer2020], using the mascon solutions of the Jet Propulsion
Laboratory (JPL) [@watkins2015] and the Center for Space Research (CSR) [@save2016]. Soil moisture, snow and canopy water are taken from the Global Land
Data Assimilation System (GLDAS) [@rodell2004]. Glacier mass change in the north comes from the global glacier elevation-change dataset [@hugonnet2021], and
reservoir storage is estimated from surface-water extent [@pekel2016] and altimetric water levels [@schwatke2015].</p>
<p>Two open datasets on Zenodo are used directly. The 10 m KP GWPZ map [@sarwar2024] (four classes: poor, moderate, high, very high;
CC BY 4.0) is the benchmark against which the new potential map is compared. A survey of 105 public water-supply tubewells in Peshawar
district (June–August 2012) [@adnan2022] gives coordinates, depth to the water table and discharge for each tubewell (CC BY 4.0), and serves
as an independent validation set for the Peshawar Basin. Both were downloaded on 1 December 2026 and their checksums match the
repository records. Further borewell yields, specific-capacity tests
and observation-well water tables are not openly archived. They must be requested from the KP Irrigation Department, the Public Health
Engineering Department (PHED), the Pakistan Council of Research in Water Resources (PCRWR) and the Water and Power Development
Authority (WAPDA). Table II shows which datasets are already available from the authors’ earlier projects and which must be downloaded
or requested.</p>
"""

T1 = table('I', 'Datasets Used in This Study', ['Dataset', 'Variables', 'Resolution', 'Period', 'Licence; access', 'Source'],
           [16, 25, 14, 11, 19, 15], [
    ['Copernicus DEM GLO-30', 'Elevation, slope, curvature, TWI, drainage, lineaments, landforms', '30 m', 'Static', 'Free licence; OpenTopography/AWS', 'ESA [@copdem2022]'],
    ['Sentinel-2 L2A', 'NDVI; lineament enhancement; Peshawar Basin land use', '10–20 m; 5 days', '2017–2025', 'Copernicus free and open', 'ESA [@drusch2012]'],
    ['ESA WorldCover; Dynamic World', 'Land use/land cover; annual LULC dynamics', '10 m', '2020–2021; 2016–2025', 'CC BY 4.0', '[@zanaga2022]; [@brown2022]'],
    ['SoilGrids 2.0', 'Sand, silt, clay, bulk density (0–200 cm)', '250 m', 'Static', 'CC BY 4.0; ISRIC', '[@poggio2021]'],
    ['GSP geological maps; GLiM; GLHYMPS', 'Lithology, structure; permeability, porosity', '1:250 000; ~1:3.75 M', 'Static', 'GSP terms; CC BY', 'GSP; [@hartmann2012]; [@gleeson2014]'],
    ['CHIRPS v2.0; GPM IMERG V07', 'Precipitation', '0.05°; 0.1°', '1991–2025; 2003–2025', 'CC BY 4.0; NASA open data', '[@funk2015]; [@huffman2023]'],
    ['ERA5-Land', 'Soil moisture (4 layers), snow water equivalent', '0.1°; monthly', '2002–2025', 'CC BY 4.0; Copernicus CDS', 'ECMWF [@munozsabater2021]'],
    ['MERIT Hydro', 'Flow direction, upstream area, river network', '3 arc-sec', 'Static', 'CC BY-NC 4.0 or ODbL', '[@yamazaki2019]'],
    ['GRACE / GRACE-FO mascons (JPL RL06.3, CSR RL06.3)', 'TWSA', '0.5° / 0.25° grid (~300 km effective); monthly', '2002–2025', 'NASA open data; PO.DAAC, UT CSR', '[@tapley2004]–[@save2016]'],
    ['GLDAS-2.1 Noah; GLDAS-2.2 CLSM', 'Soil moisture, SWE, canopy water', '0.25°; monthly', '2002–2025', 'NASA open data; GES DISC', '[@rodell2004]'],
    ['Glacier elevation change', 'Glacier mass change (northern KP)', '100 m; 5-year means', '2000–2019', 'CC BY 4.0', '[@hugonnet2021]'],
    ['JRC Global Surface Water; DAHITI', 'Reservoir area and level (Tarbela, Warsak)', '30 m; virtual stations', '2002–2025', 'Free; free registration', '[@pekel2016]; [@schwatke2015]'],
    ['KP Groundwater Potential Zones 2024 (Zenodo)', 'GWPZ class (poor, moderate, high, very high); AHP of 7 layers', '10 m (UTM 43N, WGS 72BE)', '2024', 'CC BY 4.0; Zenodo', 'Soil & Water Conservation KP, IWMI [@sarwar2024]'],
    ['Peshawar tubewell survey (Zenodo)', 'Depth to water table, discharge, water quality at 105 tubewells', 'Point', 'Jun–Aug 2012', 'CC BY 4.0; Zenodo', '[@adnan2022]'],
    ['Borewell inventory; observation wells', 'Yield, specific capacity; depth to water table', 'Point', '2003–2025', 'Agency terms (on request)', 'KP Irrigation, PHED, PCRWR, WAPDA'],
])

T2 = table('II', 'Data Status and Freely Available Alternatives', ['Dataset', 'Status (1 Dec. 2026)', 'Free alternative or fallback', 'Consequence if unavailable'],
           [20, 28, 24, 28], [
    ['Copernicus DEM', 'Northern KP tiles on disk (33.95–37.3°N); southern tiles to download', 'SRTM 1 arc-sec', 'None (download is free)'],
    ['SoilGrids; CHIRPS', 'Partial (northern extent) on disk; whole KP to download', 'HWSD v2; IMERG', 'None (download is free)'],
    ['GSP geological maps', 'Not on disk; purchase or request', 'GLiM [@hartmann2012]; Macrostrat (northern KP, on disk)', 'Coarser lithology factor; stated as limitation'],
    ['GRACE, GLDAS, ERA5-Land monthly', 'To download (free Earthdata / CDS login)', 'Two mascon solutions and two land models act as mutual checks', 'None'],
    ['Glacier elevation change', 'RGI 7.0 outlines on disk; elevation change to download', 'Regional mass-balance rates [@hugonnet2021]', 'Northern KP storage trend reported with and without correction'],
    ['KP GWPZ 10 m map; Peshawar tubewells', 'Downloaded from Zenodo (checksums verified)', '—', '—'],
    ['Borewell yield and specific capacity (all KP)', 'Not available; request from PHED, KP Irrigation, PCRWR', 'Peshawar tubewells [@adnan2022]; validation points of [@sarwar2024] (request from authors)', 'FR and ML trained only where wells exist; elsewhere AHP compared with [@sarwar2024]'],
    ['Observation-well water tables', 'Not available; request from KP Irrigation and WAPDA', 'GRACE-based storage only', 'Depletion validated only at basin scale; Peshawar deep-dive limited'],
])

S3 = f"""
<h2>III. Methodology</h2>
<h3>A. Framework</h3>
<p>Fig. 1 summarises the workflow. Part A prepares twelve conditioning factors. Part B maps groundwater potential with knowledge-driven
and data-driven models, combines them and benchmarks the result against the published 10 m KP map [@sarwar2024]. Part C estimates groundwater storage change from GRACE and from wells and derives depletion
trends. Part D overlays potential and depletion to identify MAR priority areas and abstraction-control zones. All layers are projected to
UTM zone 42N and resampled to 30 m for KP and 10–30 m for the Peshawar Basin.</p>

<h3>B. Part A: Conditioning Factors</h3>
<p>Table III lists the twelve factors. Slope, elevation and curvature are computed from the DEM [@copdem2022]. The topographic wetness index (TWI)
[@beven1979] describes the tendency of terrain to accumulate water,</p>
{eq(r'\mathrm{TWI}=\ln\left(\frac{a}{\tan\beta}\right)')}
<p class="noind">where <i>a</i> is the specific upstream area from MERIT Hydro [@yamazaki2019] and <i>β</i> the local slope. Lineaments are extracted
automatically from DEM hillshades illuminated from four azimuths and from Sentinel-2 [@drusch2012] band ratios, and edited against GSP fault maps.
Lineament and drainage densities are computed in a moving window of area <i>A</i>,</p>
{eq(r'D=\frac{1}{A}\sum_{k}L_k')}
<p class="noind">where <i>L<sub>k</sub></i> are the lengths of lineaments or stream segments inside the window. Soil permeability classes come from
SoilGrids texture [@poggio2021], rainfall from the 1991–2025 CHIRPS mean [@funk2015] and land use from WorldCover [@zanaga2022]. Factors with a variance inflation
factor above 5 are merged or removed.</p>
"""

T3 = table('III', 'Conditioning Factors and Their Derivation', ['Factor', 'Source', 'Derivation', 'Expected effect on potential'],
           [17, 20, 35, 28], [
    ['Lithology', 'GSP maps; GLiM [@hartmann2012]', 'Reclassified by aquifer type; GLHYMPS [@gleeson2014] permeability as prior', 'Highest in unconsolidated alluvium'],
    ['Geomorphology', 'DEM [@copdem2022]; GSP', 'Landform classes (alluvial plain, piedmont fan, terrace, hill, mountain)', 'Highest in plains and fans'],
    ['Lineament density', 'DEM hillshades; Sentinel-2 [@drusch2012]', 'Automatic extraction, edited; density (2)', 'Higher density, higher secondary porosity'],
    ['Slope', 'DEM', 'Degrees', 'Gentle slopes favour infiltration'],
    ['Drainage density', 'MERIT Hydro [@yamazaki2019]', 'Stream network; density (2)', 'Lower density, more infiltration'],
    ['Soil permeability', 'SoilGrids [@poggio2021]', 'Texture classes to permeability classes', 'Sandy soils favour recharge'],
    ['Land use/land cover', 'WorldCover [@zanaga2022]; Dynamic World [@brown2022]', 'Classes; change 2016–2025', 'Irrigated cropland and vegetation favour recharge; built-up reduces it'],
    ['Rainfall', 'CHIRPS [@funk2015]', 'Mean annual 1991–2025', 'More rain, more recharge'],
    ['Elevation', 'DEM', 'Metres above sea level', 'Lower valleys receive lateral inflow'],
    ['TWI', 'DEM; MERIT Hydro', 'Equation (1)', 'Higher TWI, wetter terrain'],
    ['Distance to rivers', 'MERIT Hydro', 'Euclidean distance', 'Closer to rivers, more induced recharge'],
    ['NDVI', 'Sentinel-2', 'Dry-season median 2017–2025', 'Persistent green cover indicates shallow water'],
])

S3b = f"""
<h3>C. Part B: Groundwater Potential Models</h3>
<p><i>1) AHP:</i> Factor weights are derived from a pairwise comparison matrix <b>A</b> on Saaty’s 1–9 scale [@saaty1977]. The weight vector
<b>w</b> is the principal eigenvector, and the judgements are accepted when the consistency ratio is below 0.10:</p>
{eq(r'\mathbf{A}\mathbf{w}=\lambda_{\max}\mathbf{w},\qquad \mathrm{CI}=\frac{\lambda_{\max}-n}{n-1},\qquad \mathrm{CR}=\frac{\mathrm{CI}}{\mathrm{RI}}')}
<p class="noind">where <i>n</i> = 12 and RI is the random consistency index. Each factor class receives a rating <i>r<sub>ij</sub></i> from 1 to 5,
and the groundwater potential index of cell <i>i</i> is</p>
{eq(r'\mathrm{GWPI}_i=\sum_{j=1}^{12}w_j\,r_{ij}')}

<p><i>2) Frequency ratio:</i> Wells are labelled productive when their specific capacity exceeds the median of their district and
non-productive otherwise; 70% are used for training and 30% for testing. For class <i>k</i> of factor <i>j</i> [@oh2011],</p>
{eq(r'\mathrm{FR}_{jk}=\frac{N_{jk}/N}{A_{jk}/A}')}
<p class="noind">where <i>N<sub>jk</sub></i> is the number of productive wells and <i>A<sub>jk</sub></i> the area of the class, and <i>N</i> and
<i>A</i> are the totals. The FR index is the sum of the class ratios of a cell over all factors.</p>

<p><i>3) Machine learning and ensemble:</i> RF [@breiman2001] and extreme gradient boosting (XGBoost) [@chen2016] classify productive and non-productive
wells from the twelve factors. Hyperparameters are tuned by spatial block cross-validation with 25 km blocks [@roberts2017], which avoids the
optimism of random splits when wells cluster. Performance is measured by the area under the receiver operating characteristic curve
(AUC) [@hanley1982]. The final potential map is the AUC-weighted mean of the normalised AHP, FR, RF and XGBoost outputs,</p>
{eq(r'P_i=\frac{\sum_{m}\mathrm{AUC}_m\,P_{i,m}}{\sum_{m}\mathrm{AUC}_m}')}
<p class="noind">classified into five GWPZ classes (very low to very high) at quantiles. Permutation importance shows which factors drive the
data-driven models. If well data cannot be obtained, only the AHP map is produced and it is reported without AUC validation.</p>

<p><i>4) Benchmark against the existing 10 m map:</i> The KP GWPZ map [@sarwar2024] is reprojected from WGS 72BE / UTM 43N to the
analysis grid by nearest-neighbour resampling, with the datum shift applied explicitly. To compare like with like, the new ensemble
map is reclassified into four classes with the same area shares as the benchmark. Agreement is measured with the confusion matrix and
Cohen’s kappa [@cohen1960],</p>
{eq(r'\kappa=\frac{p_o-p_e}{1-p_e}')}
<p class="noind">where <i>p<sub>o</sub></i> is the observed and <i>p<sub>e</sub></i> the chance agreement, computed for KP, for each district and
for each physiographic zone. Both maps are then scored on the same independent wells, including the 105 Peshawar tubewells
[@adnan2022], where discharge above the district median defines a productive well. This shows whether the extra factors and the
data-driven models improve on the published AHP map and where the two disagree.</p>

<h3>D. Part C: Depletion Trajectories</h3>
<p><i>1) GRACE groundwater storage:</i> Groundwater storage anomalies (GWSA) are obtained by subtracting the other storage terms from
TWSA:</p>
{eq(r'\mathrm{GWSA}=\mathrm{TWSA}-\mathrm{SMSA}-\mathrm{SWEA}', numbered=False)}
{eq(r'\qquad\qquad-\mathrm{CWSA}-\mathrm{GMA}-\mathrm{RSA}')}
<p class="noind">where SMSA, SWEA and CWSA are the soil-moisture, snow and canopy anomalies from GLDAS [@rodell2004] (ERA5-Land [@munozsabater2021] as a check), GMA is
glacier mass change from the glacier elevation-change dataset [@hugonnet2021] and RSA is the storage anomaly of Tarbela and Warsak reservoirs
(surface area [@pekel2016] × level change [@schwatke2015]). Removing GMA matters because glacier loss in the north would otherwise appear as groundwater
depletion. The two mascon solutions [@watkins2015], [@save2016] and two land models form a four-member ensemble, and the spread of the four members is the
GWSA uncertainty, following the evaluation of mascon products in [@scanlon2016]. Monthly gaps, including the 2017–2018 gap between GRACE and
GRACE-FO, are not interpolated for trend estimation.</p>
<p><i>2) Well-based storage:</i> Water-table changes Δ<i>h</i> at observation wells are converted to storage change with the specific yield
<i>S<sub>y</sub></i> of the screened lithology [@bhanja2017],</p>
{eq(r'\Delta S=S_y\,\Delta h')}
<p class="noind">with <i>S<sub>y</sub></i> sampled from lithology-specific ranges so that its uncertainty propagates into the storage estimate.</p>
<p><i>3) Trends and change points:</i> Series are deseasonalised by harmonic regression. Monotonic trends are tested with the Mann–Kendall
statistic [@mann1945],</p>
{eq(r'S=\sum_{i=1}^{n-1}\sum_{j=i+1}^{n}\mathrm{sgn}\left(x_j-x_i\right),\qquad \beta=\mathrm{median}\left(\frac{x_j-x_i}{j-i}\right)')}
<p class="noind">where <i>β</i> is Sen’s slope [@sen1968], reported as the depletion velocity in mm yr<sup>−1</sup> of water equivalent (GRACE) or m
yr<sup>−1</sup> of head (wells). Serial correlation is handled with the modified Mann–Kendall test [@hamed1998], and the Pettitt test [@pettitt1979] locates
changes in the rate of decline.</p>
<p><i>4) Downscaling:</i> Because GRACE resolves only about 300 km, GWSA is downscaled to 0.05° with an RF model trained on rainfall,
evapotranspiration, soil moisture, land use and the GWPZ factors [@seyoum2019]. The downscaled field is checked against well-based storage and is
interpreted only where it agrees in sign with the wells.</p>

<h3>E. Part D: Integration and Decision Support</h3>
<p>Potential (five classes merged to low, medium, high) and depletion velocity (tertiles) are combined into nine bivariate classes. Hot
spots of decline are identified with the Getis–Ord <i>G<sub>i</sub></i>* statistic [@ord1995]. Cells with high potential, significant
decline, gentle slope, permeable soil and nearby seasonal runoff are classed as MAR priority areas [@dillon2019]. Cells with low potential and
rapid decline are classed as abstraction-control zones. Results are summarised by district and, for the Peshawar Basin, by union council,
so that they can be used by the KP Irrigation Department and PHED.</p>
"""

T4 = table('IV', 'Hypotheses and How They Are Tested', ['Hypothesis', 'Test', 'Supported if'], [34, 36, 30], [
    ['H1: alluvial basins (Peshawar, Bannu, D. I. Khan) have the highest groundwater potential', 'Share of each basin in the high and very high GWPZ classes', 'Share in these basins exceeds the KP average'],
    ['H2: the same basins show the steepest declines (potential–depletion paradox)', 'Spearman correlation of potential with depletion velocity; bivariate classes', 'Significant positive association between high potential and fast decline'],
    ['H3: data-driven models outperform AHP', 'AUC on spatially held-out wells', 'Ensemble AUC exceeds AHP AUC beyond the bootstrap interval'],
    ['H4: glacier and reservoir correction changes the GRACE trend in northern KP', 'GWSA trend with and without GMA and RSA', 'Trend changes in magnitude beyond the ensemble spread or changes sign'],
    ['H5: the new ensemble improves on the published 10 m AHP map [@sarwar2024]', 'AUC of both maps on the same independent wells (incl. Peshawar tubewells [@adnan2022]); Cohen’s κ', 'Ensemble AUC exceeds benchmark AUC beyond the bootstrap interval'],
])

S4 = f"""
<h2>IV. Validation and Uncertainty</h2>
<p>Potential maps are validated on the 30% test wells and on spatial blocks never used in training, with AUC, sensitivity and
specificity; the AHP, FR, RF, XGBoost and ensemble maps and the published 10 m map [@sarwar2024] are compared on the same test sets,
and the 105 Peshawar tubewells [@adnan2022] are kept out of all training. GRACE-based GWSA is compared with
well-based storage averaged over the Peshawar Basin and other basins with wells (correlation of anomalies and agreement of trends).
Uncertainty is propagated through four sources: the spread of the GRACE–land-model ensemble, the range of <i>S<sub>y</sub></i>, AHP
judgements (Monte Carlo perturbation of the pairwise matrix, keeping CR &lt; 0.10) and the choice of factors (leave-one-factor-out
maps). Table IV lists the hypotheses and their tests. Target accuracies stated in the abstract (AUC &gt; 0.85; head declines of
0.5–1.2 m yr<sup>−1</sup> in urban-agricultural corridors) are hypotheses to be tested, not results.</p>
"""


def refs_html():
    return '<h2>References</h2>\n<div class="refs"><ol>\n' + '\n'.join(f'<li>{r["ieee"]}</li>' for r in REFS) + '\n</ol></div>'


body = S1 + S2 + '</div>' + T1 + T2 + '<div class="cols">' + S3 + '</div>' + T3 + '<div class="cols">' + S3b + '</div>' + T4 +        '<div class="cols">' + S4
KEY = {r['key']: r for r in REFS}
order = []
for k in re.findall(r'\[@([a-z0-9]+)\]', body):
    assert k in KEY, f'unknown citation key {k}'
    if k not in order:
        order.append(k)
missing = [k for k in KEY if k not in order]
assert not missing, f'uncited references: {missing}'
NUM = {k: i + 1 for i, k in enumerate(order)}
body = re.sub(r'\[@([a-z0-9]+)\]–\[@([a-z0-9]+)\]', lambda m: f'[{NUM[m.group(1)]}]–[{NUM[m.group(2)]}]', body)
body = re.sub(r'\[@([a-z0-9]+)\]', lambda m: f'[{NUM[m.group(1)]}]', body)
REFS = [KEY[k] for k in order]
body += refs_html()
seen = order
html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Paper 19 – Methodology and Data (IEEE draft)</title>
<link rel="stylesheet" href="ieee.css">
</head>
<body>

<div class="title">{TITLE}</div>
<div class="subtitle">Methodology and Data — Draft Manuscript Section</div>
<div class="author">[Author Name]<br><span class="aff">[Department, Institution, City, Country]</span><br><span class="em">[email address]</span></div>

<div class="cols">
{body}
</div>

<div class="fig">
<img src="../Figures/Fig1_Methodology_Flowchart.png" alt="Methodology flowchart">
<div class="cap">Fig. 1. Methodological framework for groundwater potential zonation and depletion trajectories across Khyber Pakhtunkhwa and
the Peshawar Basin: conditioning factors (A), knowledge- and data-driven potential models, their ensemble and the benchmark against the published 10 m KP map (B), GRACE- and well-based
depletion trajectories (C), and integration into managed-aquifer-recharge and abstraction-control zones (D), with validation and
uncertainty.</div>
</div>

</body>
</html>
"""
(ROOT / 'Manuscript' / 'Paper19_Methodology_IEEE.html').write_text(html, encoding='utf-8')
json.dump(REFS, open(ROOT / 'Literature_Review' / 'references_in_citation_order.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('written; equations:', _eq[0], '| references cited in order:', len(seen))
