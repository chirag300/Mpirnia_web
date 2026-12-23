"""Weekly publication sync for mpirnia.com.

Reads OpenAlex for Dr. Pirnia and for every person in content/people.json, and Google Scholar for
Dr. Pirnia's profile when it answers. New works are appended to content/publications.json; existing
entries are never edited or removed. Then run scripts/build.py to regenerate the pages.
The site workflow runs this before every build and does not commit the result, so each build reads afresh.

    python3 scripts/update_publications.py            # sync
    python3 scripts/update_publications.py --selftest # quick check of the parsing
"""
import datetime, json, os, re, sys, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBS, PEOPLE = f'{ROOT}/content/publications.json', f'{ROOT}/content/people.json'
PIRNIA = 'A5000420621'            # OpenAlex author id
SCHOLAR = 'l4Ocvg4AAAAJ'          # Google Scholar profile id
UW = 'https://ror.org/01aff2v68'  # University of Waterloo
MAILTO = 'mpirnia@uwaterloo.ca'   # OpenAlex asks for a contact address

AREA_WORDS = [('aviation', r'aircraft|aviation|airport|e-plane|electric plane|flight'), ('microgrids', r'microgrid'),
              ('markets', r'market|pric|tariff|reserve|equilibri'), ('ml', r'neural|learning|data-driven'),
              ('supply', r'supply chain'), ('education', r'graduate attribute|engineering education')]


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': f'mpirnia-site (mailto:{MAILTO})'})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


def norm(t):
    return re.sub(r'[^a-z0-9]', '', (t or '').lower())


def fmt_author(name):
    parts = name.split()
    return f"{parts[-1]}, {''.join(p[0] + '.' for p in parts[:-1])}" if len(parts) > 1 else name


def areas(title):
    return [k for k, pat in AREA_WORDS if re.search(pat, title, re.I)] or ['energy']


def aid(a):
    return (a.get('author') or {}).get('id') or ''  # OpenAlex leaves some authors without an id


def from_openalex(w, lab, today):
    loc = w.get('primary_location') or {}
    src = loc.get('source') or {}
    venue, kind = src.get('display_name') or '', w.get('type')
    is_conf = src.get('type') == 'conference' or re.search(r'conference|proceedings|meeting|symposium', venue, re.I)
    return {'type': 'conference' if is_conf else {'dissertation': 'thesis', 'book': 'book'}.get(kind, 'journal'),
            'title': w['title'], 'venue': venue, 'year': w.get('publication_year'),
            'status': 'preprint' if kind == 'preprint' or re.search(r'arxiv|ssrn', venue, re.I) else 'published',
            'authors': '; '.join(fmt_author(a['author']['display_name']) for a in w.get('authorships', [])),
            'url': w.get('doi') or loc.get('landing_page_url') or '', 'areas': areas(w['title']),
            'isNew': (w.get('publication_year') or 0) >= int(today[:4]), 'added': today, 'lab': lab, 'source': 'openalex'}


def works(author):
    out, cursor = [], '*'
    while cursor:
        d = get(f'https://api.openalex.org/works?filter=author.id:{author}&per_page=200&cursor={cursor}&mailto={MAILTO}')
        out += d['results']
        cursor = d['meta'].get('next_cursor') if d['results'] else None
    return out


def find_author(name):
    q = urllib.parse.quote(name)
    r = get(f'https://api.openalex.org/authors?search={q}&filter=affiliations.institution.ror:{UW}&mailto={MAILTO}')['results']
    return r[0]['id'].rsplit('/', 1)[1] if r else None


def at_uw(w, author):
    """True when this author is listed with a University of Waterloo affiliation on this work."""
    return any(aid(a).endswith(author) and any(i.get('ror') == UW for i in a.get('institutions', [])) for a in w.get('authorships', []))


def scholar(today):
    try:
        from scholarly import scholarly
        a = scholarly.fill(scholarly.search_author_id(SCHOLAR), sections=['publications'])
    except Exception as e:  # Scholar often blocks automated reads; OpenAlex still runs
        print('Google Scholar skipped:', e)
        return []
    out = []
    for p in a.get('publications', []):
        b = p.get('bib', {})
        if b.get('title'):
            out.append({'type': 'journal', 'title': b['title'], 'venue': b.get('citation', ''), 'year': int(b['pub_year']) if str(b.get('pub_year', '')).isdigit() else None,
                        'status': 'published', 'authors': '', 'url': f"https://scholar.google.com/citations?view_op=view_citation&citation_for_view={p.get('author_pub_id', '')}",
                        'areas': areas(b['title']), 'isNew': str(b.get('pub_year')) >= today[:4], 'added': today, 'lab': True, 'source': 'scholar'})
    return out


def main():
    today = datetime.date.today().isoformat()
    data = json.load(open(PUBS))
    items = data['items']
    seen = {norm(x['title']) for x in items}
    for x in items:  # "New" means published this year
        x['isNew'] = (x.get('year') or 0) >= int(today[:4]) and x.get('source') in ('openalex', 'scholar')
    found = []
    for w in works(PIRNIA):
        if w.get('title') and norm(w['title']) not in seen:
            found.append(from_openalex(w, True, today)); seen.add(norm(w['title']))
    for p in json.load(open(PEOPLE))['people']:
        if p['id'] == 'pirnia':
            continue
        # shortcut: picks the first Waterloo-affiliated OpenAlex match for the name; add "openalex": "A..." to a person in people.json to pin it
        author = p.get('openalex') or find_author(p['name'])
        if not author:
            continue
        for w in works(author):
            if w.get('title') and norm(w['title']) not in seen and at_uw(w, author):
                lab = any(aid(a).endswith(PIRNIA) for a in w.get('authorships', []))
                found.append(from_openalex(w, lab, today)); seen.add(norm(w['title']))
    for s in scholar(today):
        if norm(s['title']) not in seen:
            found.append(s); seen.add(norm(s['title']))
    data['items'] = items + [f for f in found if f['year']]
    data['synced'] = today
    json.dump(data, open(PUBS, 'w'), ensure_ascii=False)
    print(f'{len(found)} new works, {len(data["items"])} in total')


def selftest():
    assert fmt_author('Mehrdad Pirnia') == 'Pirnia, M.'
    assert fmt_author('Claudio A. Cañizares') == 'Cañizares, C.A.'
    assert areas('Energy management for airport thermo-electrical microgrids') == ['aviation', 'microgrids']
    assert areas('Nuclear power in society') == ['energy']
    w = {'title': 'A test', 'type': 'preprint', 'publication_year': 2026, 'doi': 'https://doi.org/10/x',
         'primary_location': {'source': {'display_name': 'arXiv', 'type': 'repository'}},
         'authorships': [{'author': {'display_name': 'Elham Soufiani', 'id': 'https://openalex.org/A1'}, 'institutions': [{'ror': UW}]}]}
    r = from_openalex(w, False, '2026-12-05')
    assert r['status'] == 'preprint' and r['authors'] == 'Soufiani, E.' and r['type'] == 'journal' and at_uw(w, 'A1')
    w['authorships'].append({'author': {'display_name': 'No Id', 'id': None}})  # OpenAlex sometimes sends these
    assert at_uw(w, 'A1') and not any(aid(a).endswith(PIRNIA) for a in w['authorships'])
    print('selftest ok')


if __name__ == '__main__':
    selftest() if '--selftest' in sys.argv else main()
