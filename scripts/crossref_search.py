"""Search Crossref for candidate literature (titles, DOIs) for Paper 19. Read-only queries; no personal data sent."""
import requests, sys, json
sys.stdout.reconfigure(encoding='utf-8')
H = {'User-Agent': 'paper19-litcheck/1.0 (research script)'}
Q = sys.argv[1:]
for q in Q:
    r = requests.get('https://api.crossref.org/works', params={'query.bibliographic': q, 'rows': 8, 'select': 'DOI,title,author,issued,container-title,is-referenced-by-count'}, headers=H, timeout=60)
    print('\n###', q)
    for it in r.json()['message']['items']:
        a = it.get('author', [{}])[0].get('family', '?'); y = it.get('issued', {}).get('date-parts', [[None]])[0][0]
        print(f"- {a} {y} | {it.get('title', [''])[0][:110]} | {(it.get('container-title') or [''])[0][:40]} | {it['DOI']} | cites {it.get('is-referenced-by-count')}")
