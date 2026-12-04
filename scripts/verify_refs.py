"""Verify every Paper 19 reference DOI (Crossref for articles, DataCite for datasets) and write IEEE-formatted strings
from the returned metadata to Literature_Review/references_verified.json. Nothing is typed by hand except the DOI list."""
import json, re, sys, time, requests
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'paper19-refcheck/1.0 (research script)'}
DOIS = [l.split('#')[0].strip() for l in open('scripts/doi_list.txt', encoding='utf-8') if l.split('#')[0].strip()]


def initials(given):
    parts = re.split(r'[\s]+', given.replace('.', '. ').strip())
    out = []
    for p in parts:
        if not p:
            continue
        out.append('-'.join(s[0] + '.' for s in p.split('-') if s))
    return ' '.join(out)


def names(auth):
    fam = lambda f: f.title() if f.isupper() else f
    n = [f"{initials(a.get('given', ''))} {fam(a.get('family', a.get('name', '')))}".strip() for a in auth
         if 'editor' not in (a.get('family', '') + a.get('given', '')).lower()]
    if len(n) > 6:
        return n[0] + ' <i>et al.</i>'
    return n[0] if len(n) == 1 else (', '.join(n[:-1]) + (',' if len(n) > 2 else '') + ' and ' + n[-1])


def typ_is_dataset(m):
    return m.get('type') in ('dataset', 'component', 'posted-content') or (m.get('container-title') or [''])[0] == (m.get('title') or [''])[0]


def crossref(doi):
    r = requests.get(f'https://api.crossref.org/works/{doi}', headers=H, timeout=60)
    if r.status_code != 200:
        return None
    m = r.json()['message']
    y = (m.get('published-print') or m.get('published-online') or m.get('issued'))['date-parts'][0][0]
    title = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m['title'][0])).strip()
    if m.get('subtitle'):
        title += ': ' + m['subtitle'][0].strip()
    title = title.split(' / ')[0]                                    # drop parallel-language titles
    j = (m.get('container-title') or [''])[0]
    if typ_is_dataset(m):
        s = f"{names(m.get('author', []))}, “{title},” {m.get('publisher', '')}, {(m.get('issued') or {}).get('date-parts', [[y]])[0][0]}, doi: {doi}."
        return dict(doi=doi, source='Crossref', year=y, title=title, journal=m.get('publisher'), first=(m.get('author') or [{}])[0].get('name', ''), ieee=s)
    typ = m.get('type'); s = f"{names(m.get('author', []))}, “{title},” "
    if typ in ('proceedings-article',):
        s += f"in <i>{(m.get('container-title') or [''])[0]}</i>, {y}"
        if m.get('page'):
            s += f", pp. {m['page'].replace('-', '–')}"
    elif typ in ('book-chapter',):
        s += f"in <i>{(m.get('container-title') or [''])[0]}</i>, {m.get('publisher', '')}, {y}"
        if m.get('page'):
            s += f", pp. {m['page'].replace('-', '–')}"
    else:
        s += f"<i>{j}</i>"
        if m.get('volume'):
            s += f", vol. {m['volume']}"
        if m.get('issue'):
            s += f", no. {m['issue']}"
        if m.get('page'):
            p = m['page']; s += (f", pp. {p.replace('-', '–')}" if '-' in p else f", Art. no. {p}")
        elif m.get('article-number'):
            s += f", Art. no. {m['article-number']}"
        s += f", {y}"
    s += f", doi: {doi}."
    return dict(doi=doi, source='Crossref', year=y, title=title, journal=(m.get('container-title') or [''])[0], first=(m.get('author') or [{}])[0].get('family', ''), ieee=s)


def datacite(doi):
    r = requests.get(f'https://api.datacite.org/dois/{doi}', headers=H, timeout=60)
    if r.status_code != 200:
        return None
    a = r.json()['data']['attributes']
    cr = a.get('creators', []); y = a.get('publicationYear'); t = a['titles'][0]['title']
    au = [{'given': c.get('givenName', ''), 'family': c.get('familyName', c.get('name', ''))} for c in cr]
    s = f"{names(au)}, “{t},” {a.get('publisher', '') if isinstance(a.get('publisher'), str) else a.get('publisher', {}).get('name', '')}, {y}, doi: {doi}."
    return dict(doi=doi, source='DataCite', year=y, title=t, journal=a.get('publisher'), first=au[0]['family'] if au else '', ieee=s)


out, bad = [], []
for d in DOIS:
    rec = crossref(d) or datacite(d)
    (out if rec else bad).append(rec or d); time.sleep(0.2)
json.dump(out, open('Literature_Review/references_verified.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for i, r in enumerate(out, 1):
    print(f"[{i}] {r['source'][0]} {r['first']} {r['year']} | {r['title'][:95]} | {str(r['journal'])[:35]}")
print('NOT FOUND:', bad)
