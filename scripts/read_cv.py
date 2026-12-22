"""Read Dr. Pirnia's CV (content/cv.pdf) into content/cv.json, which scripts/build.py turns into the site.

Only the public sections are read: current position, journal and conference papers, working papers, the
book, technical reports, pedagogical papers, conference talks, research funding and HQP training (students
and postdocs). Contact details, references and everything else in the CV are skipped on purpose.

    python3 scripts/read_cv.py                 # content/cv.pdf -> content/cv.json
    python3 scripts/read_cv.py some/other.pdf  # read another file
    python3 scripts/read_cv.py --selftest      # quick check of the parsing

Section headings sit in the CV's left column (bold); the reader finds them by position, so the order of the
sections and small changes to their names do not matter.
"""
import datetime, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f'{ROOT}/content/cv.json'
HEAD_X = 130    # headings start left of this x (points); the body starts right of it
GAP = 13.5      # a bigger vertical gap between two lines starts a new entry
MONTHS = {m: i + 1 for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}

# heading words -> what the section holds; the first rule that matches wins, unmatched sections are skipped
SECTIONS = [(r'REVIEW', '_skip'), (r'POSITION', 'position'), (r'JOURNAL', 'journal'), (r'WORKING', 'working'), (r'\bBOOK', 'book'),
            (r'PEDAGOG', 'pedagogical'), (r'TECHNICAL|REPORT', 'report'), (r'PRESENT|TALK|SEMINAR', 'talks'),
            (r'CONFERENCE', 'conference'), (r'FUND|GRANT', 'grants'), (r'HQP|SUPERVIS|TRAINING', 'people')]
GROUPS = [(r'post ?doc|pdf', 'pdf'), (r'ph\.?d', 'phd'), (r'masc|master|m\.a\.sc|meng', 'masc'), (r'undergrad|ura|usra', 'ura')]
UNPUBLISHED = r'submitted|under (?:\w+ )?revision|revis|to be submitted|\btbd\b|under review|in preparation|in press'


def clean(s):
    s = re.sub(r'˘(\w)', lambda m: unicodedata.normalize('NFC', m.group(1) + '\u0306'), s)  # LaTeX breve: o˘g -> oğ
    s = re.sub(r'\s+([,.;:])', r'\1', s)
    s = re.sub(r',(?=[A-Za-z])', ', ', s)
    s = re.sub(r'\b(\d) (st|nd|rd|th)\b', r'\1\2', s)  # 6 th -> 6th (superscripts)
    s = re.sub(r'([a-z])\((?=[A-Z]{2})', r'\1 (', s)  # Transition(EARNEST) -> Transition (EARNEST)
    return re.sub(r'\s+', ' ', s).strip()


def funder(s):
    """'X - WISA' -> 'X (WISA)', 'NRC - AI for ...' -> 'NRC: AI for ...', other dashes -> comma."""
    m = re.match(r'(.+?)\s+[-\u2013]\s+(.+)$', s)
    if not m:
        return s
    a, b = m.groups()
    if b.isupper():
        return f'{a} ({b})'
    return f'{a}: {b}' if a.isupper() else f'{a}, {b}'


def lines(pdf_path):
    """[(page, top, x0, bold, text, is_heading)] in reading order; heading words are split from body words."""
    import pdfplumber
    out = []
    with pdfplumber.open(pdf_path) as pdf:
        for pn, pg in enumerate(pdf.pages, 1):
            rows = {}  # words within 3 points of a row's top share the row (bullets sit a little higher)
            for w in sorted(pg.extract_words(x_tolerance=1.5, extra_attrs=['fontname']), key=lambda w: w['top']):
                if w['top'] > pg.height - 60 and re.fullmatch(r'\d+', w['text']):
                    continue  # page number
                top = next((t for t in rows if abs(t - w['top']) <= 3), w['top'])
                rows.setdefault(top, []).append(w)
            for top in sorted(rows):
                ws = sorted(rows[top], key=lambda w: w['x0'])
                for is_head, part in ((True, [w for w in ws if w['x0'] < HEAD_X]), (False, [w for w in ws if w['x0'] >= HEAD_X])):
                    if part:
                        out.append((pn, top, part[0]['x0'], 'BX' in part[0]['fontname'] or 'Bold' in part[0]['fontname'],
                                    clean(' '.join(w['text'] for w in part)), is_head))
    return out


def sections(ls):
    """{kind: [body lines]} using the left-column headings; a heading may span several lines."""
    out, label, kind, last_head, since = {}, '', None, None, []
    for ln in ls:
        pn, top, x, bold, text, is_head = ln
        if is_head:
            near = last_head and last_head[0] == pn and top - last_head[1] < GAP
            label = f'{label} {text}' if near else text
            last_head = (pn, top)
            if not near:
                since = []  # body lines read under this heading so far
            kind = next((k for pat, k in SECTIONS if re.search(pat, label, re.I)), '_skip')
            for k in out:  # the heading's later words can change which section its first lines belong to
                out[k] = [b for b in out[k] if not any(b is s for s in since)]
            if kind != '_skip':
                out.setdefault(kind, []).extend(since)
            continue
        since.append(ln)
        if kind and kind != '_skip':
            out.setdefault(kind, []).append(ln)
    return out


def entries(ls, start=None):
    """Split body lines into entries: by a vertical gap, or by a line that matches `start`."""
    out, prev = [], None
    for ln in ls:
        pn, top, x, bold, text, _ = ln
        new = prev is None or (start and re.match(start, text)) or (
            not start and (top - prev[1] > GAP if pn == prev[0] else re.search(r'\.$', out[-1][-1][4]) is not None))
        if new:
            out.append([])
        out[-1].append(ln)
        prev = (pn, top)
    return out


def join(texts):
    s = ''
    for t in texts:
        if s.endswith('-'):
            s = s[:-1] + t if t[:1].islower() else s + t  # Genera-tion -> Generation; AC-OPF, Covid-19 keep the hyphen
        else:
            s = f'{s} {t}' if s else t
    return clean(s)


def year_of(s):
    ys = re.findall(r'\b(?:19|20)\d{2}\b', s)
    return int(ys[-1]) if ys else None


def bib(text, kind):
    """One bibliography entry: authors, "title", venue and year."""
    text = re.sub(r'^[A-Z]{0,2}\d+\.?\s+', '', text)  # J12, C3, 4.
    m = re.search(r'[“"](.+?)[”"]', text) or re.search(r"``(.+?)''", text)
    if not m:
        return {'type': kind, 'authors': '', 'title': '', 'venue': clean(text.rstrip('.')), 'year': year_of(text), 'status': 'published'}
    authors, title, rest = text[:m.start()].strip(' ,'), m.group(1).strip(' ,'), text[m.end():].strip(' ,.')
    status = 'working' if kind == 'working' else ('submitted' if re.search(UNPUBLISHED, rest, re.I) else 'published')
    venue = re.sub(r'^(?:to be )?submitted to\s+', '', rest, flags=re.I)
    venue = re.sub(r',?\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s*(?=,\s*(?:19|20)\d{2}|\s+(?:19|20)\d{2}|$)', '', venue)
    venue = re.split(r'\s*(?:-\s*(?:under|third|second|first)\b|,\s*(?:IF|vol|Vol|pp|no)\b|,\s*,|,\s*(?:19|20)\d{2}\b|\s+(?:19|20)\d{2}\b)', venue)[0]
    return {'type': 'journal' if kind == 'working' else kind, 'authors': authors.replace('*', ''), 'title': title,
            'venue': venue.strip(' ,.'), 'year': year_of(rest), 'status': status}


def ym(token):
    """'Sep. 2025' -> '2025-09', '2018' -> '2018', 'present' -> None."""
    m = re.match(r'(?:([A-Za-z]{3,})\.?[\s-]*)?((?:19|20)\d{2})', token.strip())
    if not m:
        return None
    mon = MONTHS.get((m.group(1) or '')[:3].lower())
    return f'{m.group(2)}-{mon:02d}' if mon else m.group(2)


def span(s):
    """'Sep. 2023 - Dec-2024' -> ('2023-09', '2024-12'); '... - Present' -> (start, None)."""
    toks = re.findall(r'(?:[A-Za-z]{3,}\.?[\s-]*)?(?:19|20)\d{2}|present', s, re.I)
    start = ym(toks[0]) if toks else None
    end = None if len(toks) < 2 or toks[1].lower() == 'present' else ym(toks[1])
    return start, end


def person(text, group):
    """'3. Pablo Verdugo Rivadeneira (PhD Candidate) Sep 2022 - present Research topic: ... Co-supervised with ...'"""
    text = re.sub(r'^\d+\.\s*', '', text)
    head, _, rest = text.partition('Research topic:')
    topic, _, cosup = rest.partition('Co-supervised with')
    m = re.match(r'(?P<name>[^(]+?)\s*\((?P<paren>[^)]*)\)\s*(?P<after>.*)$', head.strip())
    name, paren, after = (m.group('name'), m.group('paren'), m.group('after')) if m else (head, '', '')
    program = ''
    if ' - ' in name:
        name, program = name.split(' - ', 1)
    dated = re.search(r'(?:19|20)\d{2}', paren) and not re.search(r'[a-z]{4,}\s*-\s*on leave', paren, re.I)
    role = '' if dated else paren
    start, end = span(paren if dated else after)
    return {'name': clean(name), 'group': group, 'role': clean(role), 'program': clean(program), 'start': start, 'end': end,
            'topic': clean(topic).rstrip('.'), 'cosup': clean(cosup)}


def people(ls):
    out, group, cur = [], None, []

    def flush():
        if cur and group:
            out.append(person(join(t for *_, t, _h in cur), group))
        cur.clear()
    for ln in ls:
        text, bold = ln[4], ln[3]
        g = next((k for pat, k in GROUPS if re.search(pat, text, re.I)), None)
        if bold and g and re.search(r'[a-z]{4}', text) and not re.match(r'\d+\.', text):
            flush()
            group = g  # a sub-heading such as "PhD Students: Current and Graduated"
            continue
        if re.match(r'\d+\.\s', text):
            flush()
        if group:
            cur.append(ln)
    flush()
    return out


def grants(ls):
    """Each grant is: funder (status) / years / title / bullets. The years line anchors it."""
    texts = [ln[4] for ln in ls]
    yrs = [i for i, t in enumerate(texts) if re.fullmatch(r'(?:19|20)\d{2}(?:\s*[-–]\s*(?:19|20)\d{2})?', t)]
    out = []
    for n, i in enumerate(yrs):
        lo = i - 1
        while lo > 0 and not texts[lo - 1].startswith('•') and (n == 0 or lo - 1 > yrs[n - 1]):
            lo -= 1
        header = join(texts[lo:i])
        hi = yrs[n + 1] if n + 1 < len(yrs) else len(texts)
        body = texts[i + 1:hi]
        title_lines = []
        for t in body:
            if t.startswith('•'):
                break
            title_lines.append(t)
        bullets = join(t for t in body[len(title_lines):]).split('•')
        role = next((clean(re.sub(r'^\s*(?:Role|PI|Co-PI)\s*:\s*', '', b)) for b in bullets if re.match(r'\s*(Role|PI|Co-PI)\s*:', b)), '')
        if re.match(r'\s*PI\s*:', next((b for b in bullets if re.match(r'\s*(Role|PI|Co-PI)\s*:', b)), '')):
            role = 'Principal investigator'
        elif re.match(r'\s*Co-PI\s*:', next((b for b in bullets if re.match(r'\s*(Role|PI|Co-PI)\s*:', b)), '')):
            role = 'Co-principal investigator'
        ys = [int(y) for y in re.findall(r'(?:19|20)\d{2}', texts[i])]
        status = re.search(r'\((awarded|submitted|pending|declined)\)', header, re.I)
        if title_lines and header:
            # the title may have spilled into the next grant's header lines; cut it at the next header
            title = join(title_lines)
            out.append({'funder': funder(clean(re.sub(r'\((?:awarded|submitted|pending|declined)\)', '', header, flags=re.I))),
                        'title': title, 'start': ys[0], 'end': ys[-1],
                        'status': status.group(1).lower() if status else 'awarded', 'role': role.replace('Principle', 'Principal')})
    return out


def position(ls):
    """The first job under CURRENT POSITION, then any further titles (such as Associate Director)."""
    out = []
    for e in entries(ls):
        t = [ln[4] for ln in e]
        m = re.match(r'(.+?)\s+((?:19|20)\d{2})\s*[–-]\s*(present|(?:19|20)\d{2})', t[0], re.I)
        if not m or len(t) < 2:
            continue  # a job starts with "Organization ... 2015–present"
        out.append({'org': clean(m.group(1).split(',')[0]), 'title': t[1], 'unit': t[2] if len(t) > 2 and not t[2].startswith(('Joint', '•')) else '',
                    'start': int(m.group(2))})
    return out


def hqp_counts(ls):
    for a, b in zip(ls, ls[1:]):
        heads, nums = a[4].split(), b[4].split()
        if len(heads) == len(nums) and all(n.isdigit() for n in nums) and not any(h.isdigit() for h in heads):
            return dict(zip(heads, map(int, nums)))
    return {}


def read(pdf_path):
    s = sections(lines(pdf_path))
    pubs = []
    for kind in ('journal', 'working', 'book', 'conference', 'report', 'pedagogical'):
        start = r'[A-Z]\d+\s' if kind == 'journal' else None
        pubs += [bib(join(ln[4] for ln in e), kind) for e in entries(s.get(kind, []), start)]
    talks = [bib(join(ln[4] for ln in e), 'talk') for e in entries(s.get('talks', []))]
    return {'read': datetime.date.today().isoformat(), 'source': os.path.basename(pdf_path),
            'positions': position(s.get('position', [])), 'hqp_counts': hqp_counts(s.get('people', [])),
            'people': people(s.get('people', [])), 'publications': [p for p in pubs if p['title'] or p['venue']],
            'talks': [t for t in talks if t['venue']], 'grants': grants(s.get('grants', []))}


def check(cv):
    """Stop rather than publish a site that lost its team or its papers because the CV layout changed."""
    problems = [f'found no {k}' for k in ('positions', 'people', 'publications') if not cv[k]]
    problems += [f'person without a name or dates: {p}' for p in cv['people'] if not p['name'] or not p['start']]
    if problems:
        sys.exit('Could not read the CV: ' + '; '.join(problems))


def selftest():
    assert clean('Beylunio˘glu ,  M.') == 'Beylunioğlu, M.'
    assert funder('Aeronautics - WISA') == 'Aeronautics (WISA)' and funder('NRC - AI for X') == 'NRC: AI for X'
    assert funder('Fund \u2013 Transformation') == 'Fund, Transformation' and funder('NSERC-NSF Grant') == 'NSERC-NSF Grant'
    assert span('Sep. 2023 - Dec-2024') == ('2023-09', '2024-12') and span('Sep 2022 - present') == ('2022-09', None)
    assert span('2018 - 2023') == ('2018', '2023') and span('July 2023- July 2024') == ('2023-07', '2024-07')
    b = bib('J4 P. Verdugo*, M. Pirnia, C. Canizares, “Physics-Based RL for Airport Microgrids”, Submitted to IEEE '
            'Transactions on Smart Grids- under first revision, 2025.', 'journal')
    assert b['status'] == 'submitted' and b['venue'] == 'IEEE Transactions on Smart Grids' and b['year'] == 2025, b
    b = bib('J21 H. Shavandi, M. Pirnia, J.D. Fuller, “Extended Opportunity Cost Model”, Applied Energy Journal, IF:11.446, vol. 240, 2019.', 'journal')
    assert b['authors'] == 'H. Shavandi, M. Pirnia, J.D. Fuller' and b['venue'] == 'Applied Energy Journal' and b['status'] == 'published', b
    p = person('5. Marzieh Mozafari (PhD Candidate - ON LEAVE) Sep. 2023 - Sep. 2024 Research topic: Bilevel models', 'phd')
    assert p['role'] == 'PhD Candidate - ON LEAVE' and p['start'] == '2023-09' and p['topic'] == 'Bilevel models', p
    p = person('7. Hongyi XU - MITACS-Globalink (June 2025 - Aug. 2025) Research topic: Microgrids', 'ura')
    assert p['name'] == 'Hongyi XU' and p['program'] == 'MITACS-Globalink' and p['end'] == '2025-08', p
    p = person('3. Pablo Verdugo Rivadeneira (PhD Candidate) Sep 2022 - present Research topic: E-planes Co-supervised with Dr. Claudio Canizares', 'phd')
    assert p['end'] is None and p['cosup'] == 'Dr. Claudio Canizares', p
    print('selftest ok')


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        selftest()
    else:
        src = next((a for a in sys.argv[1:] if not a.startswith('-')), f'{ROOT}/content/cv.pdf')
        cv = read(src)
        check(cv)
        with open(OUT, 'w') as f:
            json.dump(cv, f, ensure_ascii=False, indent=1)
        print(f"read {src}: {len(cv['people'])} people, {len(cv['publications'])} papers, {len(cv['talks'])} talks, {len(cv['grants'])} grants")
