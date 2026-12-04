"""Literature_Review/: matrix (one row per reference, numbered as in the manuscript), topic folders and legally downloadable
open-access PDFs (only CC-licensed items with a PDF link in Crossref; each file checked to start with %PDF)."""
import csv, json, re, sys, time, requests
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parents[1]; LIT = ROOT / 'Literature_Review'
R = json.load(open(LIT / 'references_verified.json', encoding='utf-8'))             # DOI-list order (topic grouping)
ORDER = [r['key'] for r in json.load(open(LIT / 'references_in_citation_order.json', encoding='utf-8'))]   # manuscript numbering
H = {'User-Agent': 'paper19-litcheck/1.0 (research script)'}
F = {range(1, 11): '01_Groundwater_Depletion_and_Governance', range(11, 17): '02_Groundwater_Potential_Mapping_Methods',
     range(17, 22): '03_KP_and_Pakistan_Studies', range(22, 33): '04_Thematic_Datasets',
     range(33, 41): '05_GRACE_and_Storage_Components', range(41, 57): '06_Models_Statistics_and_MAR', range(57, 59): '03_KP_and_Pakistan_Studies', range(59, 60): '06_Models_Statistics_and_MAR'}
USE = {1: 'Motivation', 2: 'Motivation; GRACE trends', 3: 'Motivation; in-situ declines', 4: 'Pakistan governance context',
       5: 'Indus depletion context', 6: 'Abstraction in Indus basin', 7: 'GRACE in Indus (precedent)', 8: 'GRACE/GRACE-FO Indus decline (precedent)',
       9: 'Downscaled GRACE (precedent)', 10: 'GRACE depletion method precedent', 11: 'GWPZ review', 12: 'MCDM for GWPZ',
       13: 'AHP vs FR vs CF', 14: 'AHP vs FR vs IF', 15: 'ML for GWPZ', 16: 'RF/MaxEnt for GWPZ', 17: 'KP study (Swat); gap',
       18: 'KP study (Peshawar basin); gap', 19: 'KP study (D. I. Khan); gap', 20: 'KP urban depletion (Mardan); gap',
       21: 'Pakistan AHP+FR; gap', 41: 'TWI', 42: 'AHP weights and CR', 43: 'Frequency ratio', 44: 'Random forest', 45: 'XGBoost',
       46: 'Spatial block CV', 47: 'AUC', 48: 'Mascon evaluation; uncertainty', 49: 'Specific yield conversion', 50: 'Mann–Kendall',
       51: 'Sen slope', 52: 'Modified MK', 53: 'Change point', 54: 'GRACE downscaling', 55: 'Hot-spot analysis', 56: 'MAR context',
       57: 'Benchmark: published 10 m KP GWPZ map (Zenodo)', 58: 'Validation: Peshawar tubewells (Zenodo)', 59: 'Map agreement (kappa)'}
folder = lambda i: next(v for k, v in F.items() if i in k)
rows = []
for i, r in enumerate(R, 1):
    (LIT / folder(i)).mkdir(exist_ok=True); local = '(DOI only - not open access or no direct PDF link)'
    if r['source'] == 'Crossref':
        m = requests.get(f"https://api.crossref.org/works/{r['doi']}", headers=H, timeout=60).json()['message']
        cc = any('creativecommons' in (l.get('URL') or '') for l in m.get('license', []))
        links = [l['URL'] for l in m.get('link', []) if l.get('content-type') in ('application/pdf', 'unspecified')]
        if cc:
            for u in links:
                try:
                    x = requests.get(u, headers=H, timeout=90, allow_redirects=True)
                except requests.RequestException:
                    continue
                if x.status_code == 200 and x.content[:4] == b'%PDF':
                    name = re.sub(r'[^A-Za-z0-9]+', '', r['first'].title())[:20] + str(r['year']) + '_' + re.sub(r'[^A-Za-z0-9]+', '_', r['title'])[:50].strip('_') + '.pdf'
                    (LIT / folder(i) / name).write_bytes(x.content); local = f'{folder(i)}/{name}'; break
        time.sleep(0.2)
    elif r['source'] == 'DataCite':
        local = '(dataset; access via DOI)'
    rows.append(dict(Ref=ORDER.index(r['key']) + 1, Folder=folder(i), First_author=r['first'], Year=r['year'], Title=r['title'], Venue=r['journal'],
                     DOI=r['doi'], Use_in_paper=USE.get(i, 'Data description'), Local_PDF=local))
    print(i, local[:90])
rows.sort(key=lambda d: d['Ref'])
with open(LIT / 'Literature_Matrix.csv', 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print('PDFs downloaded:', sum(r['Local_PDF'].endswith('.pdf') for r in rows))
