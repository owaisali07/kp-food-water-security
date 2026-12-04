"""Search Zenodo records (public API, read-only) for candidate groundwater datasets."""
import requests, sys
sys.stdout.reconfigure(encoding='utf-8')
for q in sys.argv[1:]:
    r = requests.get('https://zenodo.org/api/records', params={'q': q, 'size': 10, 'sort': 'bestmatch'}, headers={'User-Agent': 'paper19-datacheck/1.0'}, timeout=60)
    print('\n###', q, '| hits:', r.json()['hits']['total'])
    for h in r.json()['hits']['hits']:
        m = h['metadata']
        print(f"- {m.get('publication_date')} | {m['title'][:120]} | doi {h.get('doi')} | {h['links']['self_html']} | type {m.get('resource_type', {}).get('type')}")
