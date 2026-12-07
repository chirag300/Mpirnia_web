"""Render the static site from data/*.json. Run: python3 scripts/build.py"""
import json, re, html, os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = html.escape
PUBS = json.load(open(f'{ROOT}/data/publications.json'))
LAB = [x for x in PUBS['items'] if x.get('lab', True) and x.get('year')]  # works with Dr. Pirnia; members' other papers show on the team page only
PPL = json.load(open(f'{ROOT}/data/people.json'))
PEOPLE = {p['id']: p for p in PPL['people']}
EMAIL = 'mpirnia@uwaterloo.ca'
TYPE = {'journal': 'Journal', 'conference': 'Conference', 'report': 'Report', 'pedagogical': 'Teaching', 'thesis': 'Thesis', 'book': 'Book'}
AREAS = [('aviation', 'Electric aviation'), ('microgrids', 'Microgrids'), ('markets', 'Electricity markets'), ('ml', 'ML for power systems'),
         ('supply', 'Supply chains'), ('energy', 'Power and energy systems'), ('education', 'Engineering education')]
SURNAME = re.compile(r'([^;,]+),')


def surnames(a):
    return ', '.join(s.strip() for s in SURNAME.findall(a))


def by_person(p):
    return [x for x in PUBS['items'] if any(a.strip().startswith(k) for a in x['authors'].split(';') for k in p['keys'])]


def pubs_in(area):
    return sorted([x for x in LAB if area in x['areas']], key=lambda x: -x['year'])


# ---------- diagrams (real systems, drawn live) ----------
def mini(kind, still=False):
    svgs = {
        'aviation': '<path class="ink" d="M4 84 H54 C 70 84 76 78 90 66 C 130 34 150 26 190 24 H270 C 300 24 318 40 336 70 C 342 80 346 84 356 84" fill="none" stroke-width="1.5"/><path class="soft" d="M4 88 H356" stroke-width="1"/><circle r="5" class="f-1"><animateMotion dur="7s" repeatCount="indefinite" path="M4 84 H54 C 70 84 76 78 90 66 C 130 34 150 26 190 24 H270 C 300 24 318 40 336 70 C 342 80 346 84 356 84"/></circle>',
        'microgrids': '<path class="ink" d="M10 48 H350" stroke-width="1.5"/><path class="mid" d="M70 48 V14 M160 48 V82 M250 48 V14 M320 48 V82" stroke-width="1"/><rect x="56" y="4" width="28" height="12" rx="3" class="f-2"/><rect x="146" y="80" width="28" height="12" rx="3" class="f-3"/><rect x="236" y="4" width="28" height="12" rx="3" class="f-4"/><rect x="306" y="80" width="28" height="12" rx="3" class="f-1"/><circle r="4" class="f-ink"><animateMotion dur="2.6s" repeatCount="indefinite" path="M70 14 V48 H320 V82"/></circle><circle r="4" class="f-ink"><animateMotion dur="3.2s" repeatCount="indefinite" path="M250 14 V48 H160 V82"/></circle>',
        'markets': '<path class="ink" d="M10 88 H80 V72 H150 V58 H220 V40 H290 V14 H350" fill="none" stroke-width="1.5"/><g class="slide"><path class="s4" d="M10 64 H350" stroke-width="2" stroke-dasharray="6 5"/></g><path class="soft" d="M10 4 V92 H354" fill="none"/>',
        'ml': ''.join(f'<path class="soft" d="M{x1} {y1} L{x2} {y2}" stroke-width="1"/>' for x1, ys1, x2, ys2 in [(40, (20, 48, 76), 180, (14, 38, 58, 82)), (180, (14, 38, 58, 82), 320, (30, 66))] for y1 in ys1 for y2 in ys2) + ''.join(f'<circle cx="{x}" cy="{y}" r="6" class="{c}"{a}/>' for x, y, c, a in [(40, 20, 'f-3', ''), (40, 48, 'f-3', ''), (40, 76, 'f-3', ''), (180, 14, 'f-ink blink', ''), (180, 38, 'f-ink blink', ' style="animation-delay:.3s"'), (180, 58, 'f-ink blink', ' style="animation-delay:.6s"'), (180, 82, 'f-ink blink', ' style="animation-delay:.9s"'), (320, 30, 'f-1', ''), (320, 66, 'f-1', '')]),
        'capstone': '<path class="mid" d="M10 22 L30 30 L44 18 L60 40 L76 26 L92 46 L108 30 L124 52 L140 38 L156 58 L172 42 L188 64 L204 50 L220 70 L236 56 L252 76 L268 62 L284 80 L300 68 L316 84 L332 72 L350 88" fill="none" stroke-width="1"/><path class="s4" d="M10 26 C 120 40, 240 60, 350 80" fill="none" stroke-width="2.5"/>',
    }
    body = svgs[kind]
    if still:  # cards elsewhere stay still; the lanes carry the motion
        body = re.sub(r'<animateMotion[^>]*/>', '', body).replace(' blink', '').replace('class="slide"', '')
        body = re.sub(r'<circle r="\d" class="f-[a-z0-9]+"></circle>', '', body)
    return f'<svg class="dg" viewBox="0 0 360 96" role="img" aria-label="{E(DIAG_LABEL[kind])}">{body}</svg>'


DIAG_LABEL = {'aviation': 'Diagram: an electric training flight, taxi to landing', 'microgrids': 'Diagram: power moving across a microgrid bus',
              'markets': 'Diagram: a merit-order supply curve with demand moving across it', 'ml': 'Diagram: a neural network mapping loads to dispatch',
              'capstone': 'Diagram: noisy raw battery health against the smoothed estimate'}

FLIGHT = 'M40 300 H190 C 220 300 236 296 260 282 C 340 210 400 120 520 100 H820 C 900 104 960 190 1040 270 C 1060 292 1080 300 1110 300 H1170'
PHASES = [('Taxi', 40, 190), ('Take-off', 190, 262), ('Climb', 262, 520), ('Cruise', 520, 820), ('Descent', 820, 1040), ('Landing', 1040, 1180)]


def flight_big():
    labels = ''.join(f'<g data-x0="{a}" data-x1="{b}" class="dim"><path class="mid" d="M{a} 336 H{b - 8}" stroke-width="2"/><text x="{a}" y="364" font-size="20">{n}</text></g>' for n, a, b in PHASES)
    return f'''<svg class="dg" viewBox="0 0 1200 380" role="img" aria-label="Diagram: the six flight phases the classifier labels, with the aircraft moving through them">
<path class="soft" d="M20 300 H1180" stroke-width="1"/><path data-profile class="ink" d="{FLIGHT}" fill="none" stroke-width="2"/>
<path class="s3" d="M520 100 H820" stroke-width="8" opacity=".5"/>{labels}<circle data-plane r="9" class="f-1"/></svg>'''


def microgrid_big():
    box = lambda x, y, t, c: f'<rect x="{x}" y="{y}" width="150" height="70" rx="14" class="f-paper {c}" stroke-width="1.5"/><text x="{x + 75}" y="{y + 42}" text-anchor="middle" font-size="19">{t}</text>'
    return f'''<svg class="dg" viewBox="0 0 760 520" role="img" aria-label="Diagram: a hangar microgrid with grid connection, solar, thermal storage, a battery, the hangar load and an e-plane charger">
<path class="ink" d="M40 260 H720" stroke-width="2.5"/>
<g class="gridline"><path class="mid" d="M115 130 V200 M115 230 V260" stroke-width="2"/></g><rect x="101" y="200" width="28" height="30" rx="5" class="f-paper breaker" stroke-width="2"/>
<path class="mid" d="M305 130 V260 M495 130 V260 M210 260 V390 M400 260 V390 M590 260 V390" stroke-width="2"/>
<g class="gridline">{box(40, 60, 'Utility grid', 'mid')}</g>{box(230, 60, 'Solar PV', 's2')}{box(420, 60, 'Thermal store', 's3')}
{box(135, 390, 'Battery', 's4')}{box(325, 390, 'Hangar load', 'mid')}{box(515, 390, 'E-plane charger', 's1')}
<path class="flow ink" d="M305 130 V260 H590 V390" fill="none" stroke-width="1.5"/>
<circle r="7" class="f-2"><animateMotion dur="2.8s" repeatCount="indefinite" path="M305 130 V260 H590 V390"/></circle>
<circle r="7" class="f-3"><animateMotion dur="3.4s" repeatCount="indefinite" path="M495 130 V260 H400 V390"/></circle>
<g class="gridflow"><circle r="7" class="f-ink"><animateMotion dur="2.4s" repeatCount="indefinite" path="M115 130 V260 H400 V390"/></circle><circle r="7" class="f-2"><animateMotion dur="3s" repeatCount="indefinite" path="M305 130 V260 H210 V390"/></circle></g>
<g class="islandflow"><circle r="7" class="f-4"><animateMotion dur="2.6s" repeatCount="indefinite" path="M210 390 V260 H590 V390"/></circle></g></svg>'''


MERIT = [('Hydro', 60, 180, 280), ('Nuclear', 180, 320, 250), ('Wind and solar', 320, 420, 230), ('Gas, combined cycle', 420, 560, 170), ('Gas, peaking', 560, 660, 90)]


def merit_big():
    steps = ''.join(f'<g data-step data-x0="{a}" data-x1="{b}" data-name="{n}"><rect x="{a}" y="{y}" width="{b - a}" height="{340 - y}" class="f-shade"/><path class="ink" d="M{a} {y} H{b}" stroke-width="2.5"/></g>' for n, a, b, y in MERIT)
    return f'''<svg class="dg" viewBox="0 0 720 400" role="img" aria-label="Diagram, illustrative: generators stacked from cheapest to costliest, with a demand line that sets which one clears the market">
<path class="soft" d="M60 20 V340 H700" fill="none" stroke-width="1"/>{steps}
<text x="60" y="380" font-size="18">Supply, cheapest first</text><text x="20" y="40" font-size="18" transform="rotate(-90 20 40)" text-anchor="end">Price</text>
<g data-demand><path class="s1" d="M60 20 V340" stroke-width="3" stroke-dasharray="8 6"/></g></svg>'''


def ml_big():
    buses = [(140, 90), (360, 60), (560, 140), (470, 300), (220, 290)]
    lines = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0), (1, 3)]
    ls = ''.join(f'<path class="line l{i} s4" d="M{buses[a][0]} {buses[a][1]} L{buses[b][0]} {buses[b][1]}" stroke-width="5"/>' for i, (a, b) in enumerate(lines))
    bs = ''.join(f'<circle cx="{x}" cy="{y}" r="16" class="f-paper ink" stroke-width="2"/><text x="{x}" y="{y + 6}" text-anchor="middle" font-size="16">{i + 1}</text>' for i, (x, y) in enumerate(buses))
    return f'''<svg class="dg ml" viewBox="0 0 700 380" role="img" aria-label="Diagram, illustrative: a five-bus network whose line flows are found either step by step by a solver or in one pass by a neural network">{ls}{bs}</svg>'''


def soh_big():
    import math
    raw = ' '.join(f'L{40 + i * 14} {round(80 + i * 2.6 + 34 * math.sin(i * 1.7) * (0.6 + 0.4 * math.cos(i * 0.5)), 1)}' for i in range(80))
    return f'''<svg class="dg" viewBox="0 0 1200 340" role="img" aria-label="Diagram, illustrative: raw battery state-of-health readings jump around, while the latent estimate falls smoothly">
<path class="soft" d="M40 20 V300 H1170" fill="none"/><path class="mid" d="M40 80 {raw[raw.index('L'):]}" fill="none" stroke-width="1.2"/>
<path class="s4" d="M40 86 C 400 150, 800 230, 1150 290" fill="none" stroke-width="4"/>
<text x="1160" y="276" text-anchor="end" font-size="20">Latent state of health</text><text x="56" y="44" font-size="20">Raw readings</text></svg>'''


# ---------- page parts ----------
def head(title, desc, r):
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="{r}css/site.css">
<script>document.documentElement.classList.add('js');</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>'''


def nav(r, cur):
    items = [('Research', f'{r}index.html#research', 'research'), ('Publications', f'{r}publications.html', 'publications'),
             ('Team', f'{r}team.html', 'team'), ('Teaching', f'{r}teaching.html', 'teaching'), ('Contact', '#contact', 'contact')]
    li = ''.join(f'<li><a href="{h}"{" aria-current=\"page\"" if k == cur else ""}>{n}</a></li>' for n, h, k in items)
    return f'''<div class="nav-wrap"><div class="container"><nav class="nav" aria-label="Main">
<a class="wordmark" href="{r}index.html" aria-label="Mehrdad Pirnia, home">Mehrdad Pirnia <small>University of Waterloo</small></a>
<ul>{li}</ul></nav></div></div>'''


MAPJS = ''.join(f'<script src="js/vendor/{x}.min.js"></script>' for x in ['d3-dispatch', 'd3-quadtree', 'd3-timer', 'd3-force']) + '<script src="js/map.js"></script>'


def foot(r):
    return f'''<footer class="foot" id="contact"><div class="container">
<p class="foot__statement">Write to <a href="mailto:{EMAIL}">{EMAIL}</a></p>
<button class="btn btn--quiet copy" type="button" data-copy="{EMAIL}">Copy address</button>
<div class="foot__grid">
<p>Department of Management Science and Engineering, University of Waterloo. Office CPH 4303, 200 University Avenue West, Waterloo, ON N2L 3G1, Canada.</p>
<ul><li><a href="{r}index.html#research">Research</a></li><li><a href="{r}publications.html">Publications</a></li><li><a href="{r}team.html">Team</a></li><li><a href="{r}teaching.html">Teaching and talks</a></li></ul>
<ul><li><a href="https://scholar.google.com/citations?user=l4Ocvg4AAAAJ&amp;hl=en">Google Scholar</a></li><li><a href="https://orcid.org/0000-0002-9654-4365">ORCID</a></li><li><a href="https://uwaterloo.ca/management-science-engineering/profile/mpirnia">University profile</a></li><li><a href="https://uwaterloo.ca/sustainable-aeronautics/">WISA</a></li></ul>
</div></div></footer>
<script src="{r}js/site.js"></script>{MAPJS if r == "" else ""}
<script>window.hallmarkSlots = (m) => {{ for (const [k, v] of Object.entries(m)) {{ const s = document.querySelector(`[data-slot="${{k}}"]`); if (!s) continue; const im = new Image(); im.src = typeof v === 'string' ? v : v.src; im.alt = (typeof v === 'object' && v.alt) || s.dataset.alt || ''; s.querySelectorAll(':scope > img').forEach((o) => o.remove()); s.prepend(im); }} }};
document.querySelectorAll('[data-slot] img').forEach((i) => {{ if (i.complete && !i.naturalWidth) i.remove(); else i.addEventListener('error', () => i.remove(), {{ once: true }}); }});</script>
</body>
</html>'''


def photo(p, r, cls='person__img', lazy=True):
    if p.get('photo'):
        return f'<div class="{cls}" data-slot="{p["id"]}" data-alt="Portrait of {E(p["name"])}"><img src="{r}img/people/{p["photo"]}.webp" width="640" height="640" alt="{E(p["name"])}"{" loading=\"lazy\"" if lazy else ""}></div>'
    ini = ''.join(w[0] for w in p['name'].split()[:2])
    return f'<div class="{cls}" data-slot="{p["id"]}" data-alt="Portrait of {E(p["name"])}"><span class="mono" data-keep aria-hidden="true">{ini}</span></div>'


def person_card(p, r, extra='', topic=True):
    t = f'<p>{E(p["topic"])}</p>' if topic else ''
    return f'<li class="person" data-reveal>{photo(p, r)}<div><h3>{E(p["name"])}</h3><p class="role">{E(p["role"])}</p>{t}{extra}</div></li>'


def paper_rows(items, r):
    out = []
    for x in items:
        tags = (['<span class="tag tag--new">New from sync</span>'] if x['isNew'] else []) + [f'<span class="tag">{TYPE[x["type"]]}</span>'] + ([f'<span class="tag">{x["status"].capitalize()}</span>'] if x['status'] != 'published' else [])
        t = f'<a href="{E(x["url"])}">{E(x["title"])}</a>' if x['url'] else E(x['title'])
        venue = ', '.join(v for v in [x['venue'], str(x['year'])] if v)
        out.append(f'<article class="pub" data-item data-type="{x["type"]}" data-area="{" ".join(x["areas"])}"><h3>{t}</h3><p class="by">{E(surnames(x["authors"]))}</p><p class="in">{E(venue)}</p><div class="tags">{"".join(tags)}</div></article>')
    return ''.join(out)


def next_areas(r, skip):
    cards = [(k, n, f'{r}research/{k}.html') for k, n in RESEARCH if k != skip][:4]
    return '<section class="sec band"><div class="container"><div class="head"><h2>More research</h2></div><ul class="next">' + ''.join(f'<li><a class="clear" href="{h}" data-reveal>{mini(k, still=True)}<h3>{n}</h3></a></li>' for k, n, h in cards) + '</ul></div></section>'


RESEARCH = [('aviation', 'Electric and sustainable aviation'), ('microgrids', 'Microgrids'), ('markets', 'Electricity markets'), ('ml', 'ML for power systems'), ('capstone', 'Capstone projects')]
LANE_LINE = {
    'aviation': 'Batteries, airport microgrids and regional routes for electric training aircraft in Canada.',
    'microgrids': 'Local grids that pair generation, storage and loads, from northern communities to aircraft hangars.',
    'markets': 'Pricing under non-convexities, storage in energy and reserve markets, and market design.',
    'ml': 'Neural networks that solve optimal power flow and quadratic programs, built to be explained.',
    'capstone': 'Final-year teams building HVAC fault detection and battery health tools for e-planes.'}


def team_for(area, r):
    ps = [p for p in PPL['people'] if area in p['areas']]
    ps.sort(key=lambda p: (not p['current'], ['faculty', 'pdf', 'phd', 'masc', 'ura'].index(p['group'])))
    return f'<section class="sec"><div class="container"><div class="head"><h2>People on this work</h2></div><ul class="people">' + ''.join(person_card(p, r) for p in ps) + '</ul></div></section>'


def papers_section(area, r, title='Papers'):
    items = pubs_in(area)
    return f'''<section class="sec band" id="papers"><div class="container"><div class="head"><h2>{title}</h2><p class="lead">{len(items)} so far. New ones are added by the weekly update from Google Scholar and OpenAlex.</p></div>
<div>{paper_rows(items, r)}</div><p style="margin-top:var(--space-xl)"><a class="link" href="{r}publications.html">All publications</a></p></div></section>'''


def page(path, title, desc, cur, body):
    r = '../' * path.count('/')
    os.makedirs(os.path.dirname(f'{ROOT}/{path}'), exist_ok=True)
    doc = head(title, desc, r) + nav(r, cur) + f'<main id="main">{body(r)}</main>' + foot(r)
    parts = re.split(r'(<script.*?</script>|<style.*?</style>|<[^>]+>)', doc, flags=re.S)  # curly apostrophes in text only
    doc = ''.join(p if p.startswith('<') else re.sub(r"(?<=\w)'(?=\w)", '\u2019', p) for p in parts)
    with open(f'{ROOT}/{path}', 'w') as f:
        f.write(doc)


# ---------- home ----------
NEWS = [('Apr 2026', 'New paper on chance-constrained storage in energy and reserve markets', 'Electric Power Systems Research', 'https://www.sciencedirect.com/science/article/pii/S0378779626004025'),
        ('Nov 2025', 'Electric planes approved for Canadian pilot training', 'myScience', 'https://www.myscience.ca/news/wire/electric_planes_approved_for_canadian_pilot_training-2025-waterloo'),
        ('Feb 2025', 'WISA helps electric planes take off', 'Waterloo News', 'https://uwaterloo.ca/news/wisa-helps-electric-planes-take'),
        ('2025', 'University of Waterloo e-planes and battery testing for regional flights', 'CBC News', 'https://www.cbc.ca/news/canada/kitchener-waterloo/university-of-waterloo-eplanes-battery-testing-regional-flights-1.7483071'),
        ('2025', "International e-plane flight to Vancouver: Beta's ALIA visit", 'WISA blog', 'https://uwaterloo.ca/sustainable-aeronautics/blog/international-e-plane-flight-vancouver-betas-alia-visit')]
COURSES = [('MSE 100', 'Management Engineering Concepts', '2024', 'Decision making, process analysis, teamwork, project management and a small-group design project.'),
           ('MSE 271', 'Advanced Calculus and Numerical Methods', '2024', 'Differential equations, vector calculus and numerical methods for management engineering.'),
           ('MSE 446', 'Introduction to Machine Learning', '2025, 2026', 'Supervised and unsupervised learning in R and Python, from regression to neural networks.'),
           ('MSE 623', 'Big Data Analytics', '2026', 'Machine learning tools from clustering to deep learning, paper presentations and a research project.')]
TALKS = [
 (2025, 'Explainability of neural network solvers on the optimal power flow problem', 'AI and DX Electric Power Summit, Stanford'),
 (2024, 'ML-based algorithm for solving the transmission network expansion planning problem', 'International Symposium on Mathematical Programming, Montreal'),
 (2024, 'Chance constraint models for the operations of storage systems in energy and reserve markets', 'European Conference on Operational Research, Copenhagen'),
 (2024, 'Optimal dispatch of energy storage for energy and reserve markets under uncertainty', 'CORS, London, Ontario'),
 (2024, 'Electric planes: optimal routing and fleet assignment for domestic flights', 'CORS, London, Ontario'),
 (2024, 'Towards sustainable transportation: an optimization model for electric plane and high speed rail integration', 'IISE, Orlando'),
 (2024, 'Robust optimal design of sustainable aviation fuel supply chain', 'CORS, London, Ontario'),
 (2024, 'An explainable neural network model for DC-OPF problem with global guarantees', 'CORS, London, Ontario'),
 (2023, 'Operations and planning optimization models for microgrids', 'CORS, Montreal'),
 (2023, 'Optimal operation of distributed energy storage for improving reliability, emission, profitability', 'IISE'),
 (2023, 'Robust training for ML boosted AC-OPF', 'AAAI, Washington, DC'),
 (2022, 'Electricity capacity planning models with inverse optimization-based operational cost approximation', 'INFORMS Annual Meeting, Indianapolis'),
 (2022, 'Chance constrained models for energy systems', 'CORS/INFORMS International Conference, Vancouver'),
 (2022, 'Long term capacity expansion planning models with inverse optimization-based operational cost approximation', 'CORS/INFORMS, Vancouver'),
 (2022, 'Constraint-guided neural networks', 'CORS/INFORMS, Vancouver'),
 (2022, 'Robust training for ML boosted AC-OPF', 'CORS/INFORMS, Vancouver'),
 (2022, 'Evaluating the contribution of house batteries and solar panel systems to reducing carbon footprint', 'CORS/INFORMS, Vancouver'),
 (2022, 'Constraint-guided deep neural network for solving optimal power flow', 'Power Systems Computation Conference, Porto'),
 (2022, 'A privacy preserving energy management system for cooperative multiple microgrids', 'Bulk Power Systems Dynamics and Control Symposium, Banff'),
 (2022, 'Integration of renewable energy sources for low emission microgrids in Canadian remote communities', 'Bulk Power Systems Dynamics and Control Symposium, Banff'),
 (2022, 'WISA Talks: data analytics and optimization', 'WISA Talks, video', 'https://www.youtube.com/watch?v=9twIP_7UhtY'),
 (2021, 'Machine learning for fresh produce logistics', 'Waterloo.AI Industry Day, Waterloo'),
 (2021, 'Chance-constraint model for the operation of energy storage', 'INFORMS Annual Meeting, Anaheim'),
 (2021, 'Multistage stochastic optimization and GIS for planning of multiple microgrids', 'CORS Energy and Environment Chapter, virtual'),
 (2021, 'Solving power system problems using machine learning', 'CORS Energy and Environment Chapter, virtual'),
 (2021, 'Data-driven model for generation expansion planning with operational constraints', 'CORS Energy and Environment Chapter, virtual'),
 (2021, 'Electrification of Canadian northern communities, using low emission microgrids', 'Energy Modelling Initiative, virtual'),
 (2020, 'Chance-constrained model for the operation of electric storage in energy and reserve markets', 'INFORMS Annual Meeting, virtual'),
 (2020, 'Multicommodity nonconvex equilibrium models', 'INFORMS Annual Meeting, virtual'),
 (2019, 'Energy Modelling Initiative', 'Montreal'),
 (2019, 'Behavior of storage capacities in response to market prices', 'INFORMS Annual Meeting, Seattle'),
 (2019, 'What clinical skills do I need? Building a clinical course recommendation system', 'Toronto Machine Learning Series, Toronto'),
 (2018, 'A data-driven model to include short term operational constraints in a generation expansion model for Ontario', 'INFORMS, Phoenix'),
 (2017, 'A mixed complementarity problem extension to find near equilibrium electricity prices for non-convex unit commitment models', 'INFORMS, Houston'),
 (2013, 'An affine arithmetic method to solve the stochastic optimal power flow problem in microgrids', 'INFORMS, Minneapolis'),
 (2013, 'A novel affine arithmetic method to solve optimal power flow problems with uncertainties in microgrids', 'IEEE PES General Meeting, Vancouver'),
 (2013, 'An affine arithmetic method to solve stochastic optimal power flow problems', 'FERC conference, Washington, DC'),
 (2013, 'A case-based learning approach to teach engineering economics', 'Opportunities and New Directions Conference, Waterloo'),
 (2012, 'An affine arithmetic method to solve the stochastic power flow problem based on a mixed complementarity formulation', 'IEEE PES General Meeting, San Diego'),
 (2012, 'Affine arithmetic method in power system applications', 'FERC conference, Washington, DC'),
 (2012, 'Stochastic optimal transmission line switching', 'CORS International Conference, Niagara Falls'),
 (2011, 'A novel optimization approach to solve power flow problem using complementarity conditions', 'IEEE PES General Meeting, Detroit'),
 (2011, 'An affine arithmetic method for stochastic power flow analysis', "CORS, St. John's"),
 (2010, "Effect of FIT mechanism on social welfare in Ontario's electricity market", 'Optimization Days, Montreal'),
 (2010, "A market approach to obtain feed in tariff prices in Ontario's electricity market", 'Sharing Discovery Conference, Waterloo'),
 (2010, "Effect of FIT mechanism on social welfare in Ontario's electricity market", 'INFORMS, Austin'),
 (2009, 'A novel approach for calculating capacity payments in electricity markets', 'INFORMS, San Diego'),
 (2009, 'Capacity pricing in electric generation expansion', 'CORS-INFORMS Annual Meeting, Toronto')]
assert len(TALKS) == 48


THEMES = {
    'aviation': [('studies', 'Electric plane studies', 'How the Pipistrel Velis Electro performs in pilot training, measured in Canadian weather.'),
                 ('regional', 'Regional routes', 'Route networks, fleet assignment and policy scenarios for short regional flights.'),
                 ('airport', 'Airport infrastructure', 'Hangar microgrids and sustainable aviation fuel supply chains for airports.'),
                 ('phases', 'Flight-phase classification', 'Machine learning that labels taxi, take-off, climb, cruise, descent and landing.')],
    'microgrids': [('thermo', 'Thermo-electrical microgrids', 'Hangars and buildings managed for heat and power together, with phase-change storage.'),
                   ('rl', 'Learning-based energy management', 'Reinforcement learning with constraint enforcement for airport microgrids.'),
                   ('planning', 'Multi-microgrid planning', 'Stochastic optimization with geographic information for networks of microgrids.'),
                   ('coop', 'Cooperative operation', 'Affine arithmetic and privacy-preserving energy management.')],
    'markets': [('nonconvex', 'Non-convex pricing', 'Near-equilibrium prices when unit commitment makes the market non-convex.'),
                ('storage', 'Storage in reserve markets', 'Chance-constrained operation of storage with uncertain wind power.'),
                ('policy', 'Market design and policy', 'Feed-in tariffs, capacity pricing and the pandemic in Ontario.'),
                ('expansion', 'Expansion planning', 'Generation expansion models that carry short-term operational limits.')],
    'ml': [('opf', 'Neural OPF solvers', 'Constraint-guided networks for optimal power flow.'),
           ('explain', 'Explainable by design', 'Closed-form solutions to quadratic programs, with global guarantees.'),
           ('data', 'Solver-free data', 'Training data for power flow networks without running a solver.'),
           ('forecast', 'Forecasting and decisions', 'Load and renewable forecasting and support for operators.')],
    'capstone': [('anomalyze', 'Anomalyze', 'HVAC fault detection and a diagnostic dashboard for Alert Labs.'),
                 ('awair', 'AWAIR', 'Remote detection of HVAC abnormalities for Alert Labs.'),
                 ('electrifly', 'ElectriFly', 'Battery data and management for electric planes.'),
                 ('group18', 'Group 18', 'A latent state-of-health estimate for e-plane batteries.')]}
TAG = {'aviation': 'Batteries, airports and routes', 'microgrids': 'Local grids with storage', 'markets': 'Pricing and market design',
       'ml': 'Neural nets for power flow', 'capstone': 'Student teams with industry'}
SHORT = {'aviation': 'Electric aviation', 'microgrids': 'Microgrids', 'markets': 'Electricity markets', 'ml': 'ML for power systems', 'capstone': 'Capstone projects'}
PARTNERS = [('wisa', 'WISA', ['aviation'], 'Waterloo Institute for Sustainable Aeronautics. Dr. Pirnia is its Associate Director.'),
            ('wwfc', 'WWFC', ['aviation'], 'Waterloo Wellington Flight Centre, which hosts the electric plane that students train on.'),
            ('sealand', 'Sealand Aviation', ['aviation'], 'Partner on the electric aviation research.'),
            ('alertlabs', 'Alert Labs', ['capstone', 'ml'], 'Industry collaborator on HVAC fault detection.'),
            ('nrstor', 'NRStor', ['markets'], 'Technical reports on Tesla Powerwalls, reliability and emissions.')]
BRIDGES = [('aviation', 'microgrids', 'Airport microgrids that charge e-planes'), ('aviation', 'ml', 'ML classification of flight stages'),
           ('microgrids', 'ml', 'Reinforcement learning for energy management'), ('markets', 'microgrids', 'Energy storage under uncertainty'),
           ('capstone', 'aviation', 'Battery health for the Velis Electro'), ('capstone', 'ml', 'HVAC fault detection with Alert Labs')]


def map_data(r):
    pp = lambda x: [{'t': y['title'], 'url': y['url'], 'y': y['year']} for y in x if y['url']][:4]
    img = lambda p: f'{r}img/people/{p["photo"]}.webp' if p.get('photo') else ''
    d = {'center': {'img': f'{r}img/people/pirnia.webp', 'role': 'Associate Professor, Management Science and Engineering, University of Waterloo. Associate Director, WISA.',
                    'blurb': 'AI, optimization and stochastic methods for the operation and planning of energy and transportation systems.', 'url': f'{r}publications.html',
                    'papers': pp(sorted(LAB, key=lambda x: -x['year'])), 'hint': 'Associate Professor, University of Waterloo'},
         'areas': [{'id': k, 'label': n, 'short': SHORT[k], 'tag': TAG[k], 'blurb': LANE_LINE[k], 'url': f'{r}research/{k}.html', 'papers': pp(pubs_in(k)),
                    'count': f'{len(pubs_in(k))} papers' if pubs_in(k) else '4 projects', 'hint': LANE_LINE[k]} for k, n in RESEARCH],
         'themes': [{'id': f'{a}-{i}', 'label': n, 'area': a, 'blurb': t, 'hint': t, 'url': f'{r}research/{a}.html'} for a, ts in THEMES.items() for i, n, t in ts],
         'people': [{'id': p['id'], 'label': p['name'], 'img': img(p), 'initials': ''.join(w[0] for w in p['name'].split()[:2]),
                     'role': p['role'] + (', ' + p['years'] if p['years'] else ''), 'blurb': p['topic'], 'areas': p['areas'],
                     'papers': pp(sorted(by_person(p), key=lambda x: -x['year'])), 'url': f'{r}team.html'}
                    for p in PPL['people'] if p['id'] != 'pirnia'],
         'partners': [{'id': i, 'label': n, 'areas': a, 'blurb': t, 'hint': t} for i, n, a, t in PARTNERS],
         'bridges': [{'a': a, 'b': b, 'label': t} for a, b, t in BRIDGES]}
    return json.dumps(d, ensure_ascii=False).replace('</', '<\\/')


def orb(k):
    return f'<span class="orb" style="--c:var(--c-{k})" aria-hidden="true"></span>'


def initials(name):
    return ''.join(w[0] for w in name.split()[:2])


def home(r):
    name = '<br>'.join('<span class="word">' + ''.join(f'<span style="--i:{i + j * 8}">{ch}</span>' for i, ch in enumerate(w)) + '</span>' for j, w in enumerate('Mehrdad Pirnia'.split()))
    legend = ''.join(f'<button type="button" data-area="{k}" aria-pressed="false"><span class="swatch" style="--c:var(--c-{k})"></span>{SHORT[k]}</button>' for k, _ in RESEARCH)

    def faces(k):
        out = []
        for p in [p for p in PPL['people'] if k in p['areas']][:6]:
            if p['photo']:
                out.append(f'<img src="{r}img/people/{p["photo"]}.webp" width="48" height="48" alt="{E(p["name"])}" title="{E(p["name"])}" loading="lazy">')
            else:
                out.append(f'<span title="{E(p["name"])}">{initials(p["name"])}</span>')
        return ''.join(out)

    atlas = ''.join(
        f'<li data-reveal><h3>{orb(k)}<a href="{r}research/{k}.html">{n}</a></h3>'
        f'<div><p>{LANE_LINE[k]}</p><p class="themes-inline">{", ".join(t for _, t, _ in THEMES[k])}</p></div>'
        f'<div class="faces">{faces(k)}</div></li>' for k, n in RESEARCH)
    bridges = ''.join(
        f'<li class="bridge {"clay" if i % 2 == 0 else "glass"}" style="border-radius:var(--radius-card)" data-reveal>{orb(a)}'
        f'<span class="bridge__line" aria-hidden="true"></span>{orb(b)}<p class="bridge__label">{E(t)}</p>'
        f'<p class="bridge__areas">{SHORT[a]} and {SHORT[b]}</p></li>' for i, (a, b, t) in enumerate(BRIDGES))
    latest = [x for x in sorted(LAB, key=lambda x: (-x['year'], not x['isNew'])) if x['url']][:10]
    tick = ''.join(f'<a href="{E(x["url"])}">{E(x["title"])}<span>{E(x["venue"])}, {x["year"]}</span></a>' for x in latest)
    tick2 = tick.replace('<a ', '<a tabindex="-1" ')
    cards = ''.join(
        f'<li><a class="paper clay" href="{E(x["url"])}" data-reveal><h3>{E(x["title"])}</h3><div class="meta">'
        + ''.join(orb(a) for a in x['areas'] if a in SHORT)
        + f'<span>{E(x["venue"])}, {x["year"]}</span>'
        + ('<span class="tag tag--new">New from sync</span>' if x['isNew'] else '')
        + '</div></a></li>' for x in latest[:3])
    ppl = [p for p in PPL['people'] if p['photo'] and p['id'] != 'pirnia']
    ppl = sorted(ppl, key=lambda p: (not p['current'], ['faculty', 'pdf', 'phd', 'masc', 'ura'].index(p['group'])))[:12]
    mosaic = ''.join(
        f'<li><figure class="tilt"><img src="{r}img/people/{p["photo"]}.webp" width="640" height="640" alt="{E(p["name"])}" loading="lazy">'
        f'<figcaption class="glass"><b>{E(p["name"])}</b>{E(p["role"].split(",")[0])}</figcaption></figure></li>' for p in ppl)
    zoom = ('<button class="btn btn--quiet btn--sm" type="button" data-zoom="in" aria-label="Zoom in">+</button>'
            '<button class="btn btn--quiet btn--sm" type="button" data-zoom="out" aria-label="Zoom out">&minus;</button>'
            '<button class="btn btn--quiet btn--sm" type="button" data-zoom="reset">Reset</button>'
            '<button class="btn btn--quiet btn--sm" type="button" data-pause>Pause</button>')
    split_head = 'style="grid-template-columns:minmax(0,1fr) auto;align-items:end"'
    return f'''
<section class="map" data-map aria-label="Research map">
<canvas role="img" aria-label="Interactive map: Dr. Mehrdad Pirnia at the centre, linked to five research areas. Each area's themes, people and partners are revealed under the pointer, or all at once with the Show all details switch. The same map is written out below."></canvas>
<div class="map__intro">
<h1 class="kin" aria-label="Mehrdad Pirnia">{name}</h1>
<p class="lead">Optimization and AI for cleaner power grids, energy markets and electric flight.</p>
<p class="map__help">Each area's projects, people and partners are hidden around it. Move your pointer over the map, or scroll past it, to reveal them, and click any of them for details.</p>
<button class="switch" type="button" role="switch" aria-checked="false" data-showall hidden><span class="switch__track" aria-hidden="true"></span>Show all details</button>
</div>
<div class="map__ctrl glass">{zoom}</div>
<div class="map__legend glass" role="group" aria-label="Open a research area">{legend}</div>
<div class="tip glass" aria-hidden="true"></div>
<aside class="panel" aria-live="polite" aria-hidden="true"><button class="btn btn--quiet btn--sm panel__close" type="button">Close</button><div data-body></div></aside>
<script type="application/json" id="map-data">{map_data(r)}</script>
</section>

<section class="sec" id="research"><div class="container">
<div class="head"><h2>Five research areas</h2><p class="lead">The map above, written out. Each area opens into its own page with its people, papers and a live diagram of the system it studies.</p></div>
<ul class="atlas">{atlas}</ul>
</div></section>

<section class="sec band"><div class="container">
<div class="head"><h2>Where the areas meet</h2><p class="lead">Much of the work sits on a bridge between two areas.</p></div>
<ul class="bridges">{bridges}</ul>
</div></section>

<section class="sec" id="publications">
<div class="container"><div class="head" {split_head}><h2>New papers, found every week</h2><button class="btn btn--quiet btn--sm" type="button" data-hold="ticker">Pause</button><p class="lead" style="grid-column:1/-1">A weekly job reads Google Scholar and OpenAlex for Dr. Pirnia and everyone in the group, and adds what is new.</p></div></div>
<div class="ticker" id="ticker"><div class="ticker__track">{tick}</div><div class="ticker__track" aria-hidden="true">{tick2}</div></div>
<div class="container"><ul class="papers">{cards}</ul><p style="margin-top:var(--space-xl)"><a class="link" href="{r}publications.html">All publications</a></p></div>
</section>

<section class="sec band" id="team"><div class="container">
<div class="head" {split_head}><h2>The people on the map</h2><a class="btn btn--quiet" href="{r}team.html">Meet everyone</a></div>
<ul class="mosaic">{mosaic}</ul>
</div></section>'''


page('index.html', 'Mehrdad Pirnia, University of Waterloo', 'Dr. Mehrdad Pirnia studies optimization and AI for power grids, electricity markets, microgrids and electric aviation at the University of Waterloo.', 'home', home)


# ---------- research pages ----------
def research_hero(r, title, lead, visual, primary=('Read the papers', '#papers'), quiet=None, area='aviation'):
    q = f'<a class="btn btn--quiet" href="{quiet[1]}">{quiet[0]}</a>' if quiet else ''
    return f'''<header class="hero">
<canvas class="drift" data-color="--c-{area}" aria-hidden="true"></canvas>
<div class="container hero__grid"><div class="hero__text"><p class="cap">{orb(area)} Research area</p><h1>{title}</h1><p class="lead">{lead}</p>
<div class="actions"><a class="btn" href="{primary[1]}">{primary[0]}</a>{q}</div></div>{visual}</div>
<button class="btn btn--quiet btn--sm pause" type="button" data-pause>Pause</button></header>'''


def aviation(r):
    hero = research_hero(r, 'Electric and sustainable aviation', 'Advancing electric aircraft technology for Canadian aviation.',
        f'<figure class="hero-photo"><div class="hero-photo__img" data-slot="aviation-hero" data-alt="The Velis Electro on the runway"><img src="{r}img/scenes/velis-electro-studies.webp" width="1024" height="527" alt="Pipistrel Velis Electro on the runway at sunrise" fetchpriority="high" style="object-position:58% 50%"></div></figure>',
        quiet=('Flight phases', '#flight'))
    pir = PEOPLE['pirnia']
    blogs = [("International e-plane flight to Vancouver: Beta's ALIA visit", 'Parker, 2025', 'https://uwaterloo.ca/sustainable-aeronautics/blog/international-e-plane-flight-vancouver-betas-alia-visit'),
             ('Celebrating 5 years of electric aviation: now available in Canada at Waterloo, ON and Campbell River, BC', 'Parker, June 2025', 'https://uwaterloo.ca/sustainable-aeronautics/blog/celebrating-5-years-electric-aviation-now-available-canada'),
             ('Electric plane performance in 2024: how many hours can flight schools expect from the Pipistrel Velis Electro?', 'Parker and Pham, September 2024', 'https://uwaterloo.ca/sustainable-aeronautics/blog/electric-plane-performance-2024-how-many-hours-can-flight'),
             ('Cutting carbon in flight training: can electric planes offer a 90% reduction?', 'Parker, Kearns, Pirnia and Song, 2024', 'https://uwaterloo.ca/sustainable-aeronautics/blog/cutting-carbon-flight-training-can-electric-planes-offer-90'),
             ('Why fly electric? Stakeholder perceptions of e-plane knowledge, motivations and barriers', 'Parker and Edwards, International Journal of Sustainable Aviation, 2022', 'https://doi.org/10.1504/IJSA.2022.10050619'),
             ('Flight school perceptions of electric planes for training', 'Edwards and Parker, 2022', 'https://publications.waset.org/10012393/pdf')]
    def chip(n):
        p = next((q for q in PPL['people'] if q['name'].split()[-1] == n.split('. ')[1] and q['name'][0] == n[0] and q['photo']), None)
        face = f'<img src="{r}img/people/{p["photo"]}.webp" width="36" height="36" alt="" loading="lazy">' if p else f'<span class="ini" aria-hidden="true">{n[0]}{n.split(". ")[1][0]}</span>'
        return f'<li>{face}{E(n)}</li>'
    groups = ''.join(f'<div><h3>{g}</h3><ul class="names">{"".join(chip(n) for n in ns)}</ul></div>' for g, ns in PPL['partners'].items())
    return hero + f'''
<section class="sec"><div class="container">
<div class="head"><h2>Two years of battery data</h2><p class="lead">From WISA's tests of the e-plane at the Waterloo Wellington Flight Centre, reported in February 2025.</p></div>
<ul class="facts"><li data-reveal><b>300+</b><span>pilot-training flights recorded across spring, summer and fall</span></li><li data-reveal><b>0.1 s</b><span>between battery and flight readings</span></li><li data-reveal><b>10,000 ft</b><span>with steady power from circuit height, and no overheating</span></li><li data-reveal><b>$250,000</b><span>Research for Impact funding from the Government of Canada through FedDev Ontario</span></li></ul>
</div></section>

<section class="sec band" id="flight" data-loop><div class="container">
<div class="head"><h2>Every flight, split into its phases</h2><p class="lead">A machine-learning classifier labels each stretch of logged data as taxi, take-off, climb, cruise, descent or landing.</p></div>
<figure class="vis-wide clear" data-flight>{flight_big()}<figcaption class="vis-bar"><span class="cap">From the group's work on ML classification of electric plane flight stages.</span><button class="btn btn--quiet" type="button" data-loop-toggle>Pause</button></figcaption></figure>
</div></section>

<section class="sec--l"><div class="container">
<figure class="quote" data-reveal><blockquote>“The use of e-planes would enable Canada to expand its internationally competitive pilot-training industry without increasing emissions.”</blockquote>
<figcaption><img src="{r}img/people/{pir['photo']}.webp" width="52" height="52" alt="" loading="lazy">Dr. Mehrdad Pirnia, Associate Director, WISA</figcaption></figure>
</div></section>

<section class="sec band"><div class="container">
<div class="head"><h2>Three questions the group works on</h2></div>
<article class="stream"><figure><div class="stream__img" data-slot="studies" data-alt="Velis Electro on the tarmac"><img src="{r}img/scenes/velis-electro-hero.webp" width="1024" height="723" alt="Pipistrel Velis Electro on the tarmac" loading="lazy"></div></figure>
<div class="stream__text"><h3 style="font-size:var(--text-section)">How e-planes perform in training</h3><p>Operational performance and pilot training on the Pipistrel Velis Electro, with data gathered in varied Canadian weather to support Transport Canada's evaluation of electric aircraft for flight training.</p><p class="find">Battery degradation can be severe during long idle spells, while heavier use does not necessarily mean more wear.</p></div></article>
<article class="stream stream--flip"><figure><div class="stream__img" data-slot="regional" data-alt="Electric float plane in flight"><img src="{r}img/scenes/regional-integration-flight.webp" width="1024" height="371" alt="An electric float plane in flight over the coast" loading="lazy"></div></figure>
<div class="stream__text"><h3 style="font-size:var(--text-section)">Where they can fly regional routes</h3><p>Route networks, fleet assignment and policy scenarios for electric aircraft on short regional flights and services to remote communities.</p><p class="find">“E-planes could be used for shorter flights between regional airports and provide services to remote Canadian communities.” Dr. Mehrdad Pirnia</p></div></article>
<article class="stream"><figure><div class="stream__img" data-slot="airport" data-alt="Airport terminal and aircraft"><img src="{r}img/scenes/airport-infrastructure.webp" width="1024" height="435" alt="An airport terminal with aircraft at the gates" loading="lazy"></div></figure>
<div class="stream__text"><h3 style="font-size:var(--text-section)">What airports need to charge them</h3><p>Thermo-electrical microgrid models for hangars that balance on-site generation, storage and charging, and robust supply chains for sustainable aviation fuel.</p><p><a class="link" href="{r}research/microgrids.html">The hangar microgrid</a></p></div></article>
</div></section>
{papers_section('aviation', r)}
<section class="sec"><div class="container"><div class="head"><h2>Blogs, media and earlier studies</h2></div>
<ul class="rows">{''.join(f'<li><a class="row" href="{u}"><span class="when">{m.split(", ")[-1]}</span><h3>{E(t)}</h3><span class="src">{E(", ".join(m.split(", ")[:-1]) or m)}</span></a></li>' for t, m, u in blogs)}</ul></div></section>
{team_for('aviation', r).replace('</ul></div></section>', '</ul><div class="groups">' + groups + '</div></div></section>')}
{next_areas(r, 'aviation')}'''


def microgrids(r):
    vis = f'''<figure class="panel-vis clear" data-modes data-state="grid" data-loop><style>[data-state="grid"] .islandflow, [data-state="island"] .gridflow {{ display: none; }} [data-state="island"] .gridline {{ opacity: 0.3; }} [data-state="island"] .breaker {{ stroke: var(--spec-1); }}</style>
<div class="vis-bar"><div class="seg"><button type="button" data-mode="grid" aria-pressed="true" data-note="Solar feeds the hangar and charger, the grid tops up, surplus charges the battery.">Grid-connected</button><button type="button" data-mode="island" aria-pressed="false" data-note="The breaker opens. Solar, the battery and thermal storage carry the hangar and charger.">Islanded</button></div><button class="btn btn--quiet btn--sm" type="button" data-loop-toggle>Pause</button></div>{microgrid_big()}<figcaption class="cap" data-note>Solar feeds the hangar and charger, the grid tops up, surplus charges the battery.</figcaption></figure>'''
    themes = [('Thermo-electrical microgrids', 'Multi-zone models of hangars and buildings that manage electricity and heat together, with phase-change thermal storage.'),
              ('Learning-based energy management', 'Physics-based reinforcement learning with constraint enforcement for airport microgrids that charge electric planes.'),
              ('Multi-microgrid planning', 'Two-stage stochastic optimization with geographic information to decide where and how to build networks of microgrids.'),
              ('Cooperative and private operation', 'Affine arithmetic and privacy-preserving energy management for microgrids that share resources.')]
    return research_hero(r, 'Microgrids', 'Local energy systems that pair generation, storage and loads, run under uncertainty.', vis, area='microgrids') + f'''
<section class="sec"><div class="container"><div class="head"><h2>From northern communities to hangars</h2></div>
<ul class="themes">{''.join(f'<li data-reveal><h3>{t}</h3><p>{b}</p></li>' for t, b in themes)}</ul></div></section>
{papers_section('microgrids', r)}{team_for('microgrids', r)}{next_areas(r, 'microgrids')}'''


def markets(r):
    vis = f'<figure class="panel-vis clear" data-merit>{merit_big()}<figcaption class="vis-bar"><label class="range">Demand<input type="range" min="0" max="100" value="62" aria-describedby="merit-note"></label><span class="cap" id="merit-note">Illustrative. The unit that sets the price: <output>Gas, combined cycle</output></span></figcaption></figure>'
    themes = [('Pricing under non-convexities', 'Opportunity-cost and near-equilibrium models that find prices when unit commitment makes the market non-convex.'),
              ('Storage in energy and reserve markets', 'Chance-constrained models for operating electric storage when wind power is uncertain.'),
              ('Market design and policy', 'Feed-in tariffs, capacity pricing and the pandemic’s effect on demand, supply and emissions in Ontario.'),
              ('Planning with operations in mind', 'Generation expansion models that carry short-term operational constraints, learned from data.')]
    return research_hero(r, 'Electricity markets', 'Market design, pricing and grid operation, studied with optimization, stochastic methods and AI.', vis, area='markets') + f'''
<section class="sec--l"><div class="container"><p class="foot__statement" data-reveal style="max-width:26ch">Before joining Waterloo, Dr. Pirnia worked at the California ISO and ALSTOM Grid, and interned at the Federal Energy Regulatory Commission.</p></div></section>
<section class="sec band"><div class="container"><div class="head"><h2>Wholesale, retail and storage</h2></div>
<ul class="themes">{''.join(f'<li data-reveal><h3>{t}</h3><p>{b}</p></li>' for t, b in themes)}</ul></div></section>
{papers_section('markets', r)}{team_for('markets', r)}{next_areas(r, 'markets')}'''


def ml(r):
    vis = f'''<figure class="panel-vis clear" data-modes data-state="nn" data-loop><style>.ml .line {{ opacity: 0.25; }} [data-state="nn"] .ml .line {{ animation: once 3s var(--ease-out) infinite; }} [data-state="solver"] .ml .line {{ animation: iterate 3s steps(6) infinite; }} .ml .l1, .ml .l4 {{ animation-delay: .2s !important; }} @keyframes once {{ 10%, 80% {{ opacity: 1; }} }} @keyframes iterate {{ 20% {{ opacity: .9; }} 40% {{ opacity: .3; }} 60% {{ opacity: .8; }} 100% {{ opacity: 1; }} }} @media (prefers-reduced-motion: reduce) {{ .ml .line {{ opacity: 1; animation: none !important; }} }}</style>
<div class="vis-bar"><div class="seg"><button type="button" data-mode="nn" aria-pressed="true" data-note="Illustrative. A trained network returns the line flows in one pass.">Neural network</button><button type="button" data-mode="solver" aria-pressed="false" data-note="Illustrative. A solver reaches the flows step by step.">Solver</button></div><button class="btn btn--quiet btn--sm" type="button" data-loop-toggle>Pause</button></div>{ml_big()}<figcaption class="cap" data-note>Illustrative. A trained network returns the line flows in one pass.</figcaption></figure>'''
    themes = [('Neural solvers for optimal power flow', 'Constraint-guided deep networks and robust training for AC and DC optimal power flow.'),
              ('Explainable by design', 'Networks that recover closed-form solutions to quadratic programs and carry global guarantees.'),
              ('Data without a solver', 'Generating training data for power flow networks without running a solver for every sample.'),
              ('Forecasting and decision support', 'Load and renewable forecasting, anomaly detection and optimization under uncertainty for operators.')]
    return research_hero(r, 'ML for power systems', 'Neural networks that solve optimal power flow, trained to respect the grid’s limits.', vis, area='ml') + f'''
<section class="sec"><div class="container"><div class="head"><h2>Fast answers operators can check</h2></div>
<ul class="themes">{''.join(f'<li data-reveal><h3>{t}</h3><p>{b}</p></li>' for t, b in themes)}</ul></div></section>
{papers_section('ml', r)}{team_for('ml', r)}{next_areas(r, 'ml')}'''


CAP = [('Anomalyze', 'William Girdwood, John Greenough, Ella Kennedy, Manjary Muruganandan, Kiranjit Nagra', 'A hybrid fault-detection and decision-support system for Alert Labs HVAC units: anomaly detection, supervised learning and a diagnostic dashboard.', 'anomalyze-team9-final-design-review-report.pdf', None),
       ('AWAIR', 'Vyomesh Iyengar, Inesh Jacob, Andre Larocque, Swetaa Suresh, Rodrigo Tiscareno, Lauren Yoshida', 'Remote detection of HVAC abnormalities for Alert Labs, with predictive maintenance and a technician interface built on IoT data.', 'awair-team2-fdr-report.pdf', None),
       ('ElectriFly', 'Meenakshi Andoorveedu, Vikram Bhatt, Nayeema Nonta, Peter Twarecki, Joanna Yang', 'Battery data preparation, visualization and management for electric planes, with Pipistrel, Transport Canada, WISA and WWFC as stakeholders.', 'team-electrifly-msci-402-fdr-1.pdf', 'https://electrifly.uwaterloo.ca'),
       ('Group 18', 'Ben Fogerty, Chintan Desai, Shailleze Mahenrenathan, Sher Verma, Sneh Shah', 'A battery-health decision-support system for electric aircraft: event-level records, a condition-aware latent state of health and short-term degradation forecasts.', 'group18-final-design-report.pdf', None)]


def capstone(r):
    vis = f'<figure class="panel-vis clear">{soh_big()}<figcaption class="cap">From Group 18: the latent estimate removes implausible swings in the raw readings.</figcaption></figure>'
    rows = ''.join(f'''<li data-reveal><div class="row" style="grid-template-columns:minmax(0,3fr) minmax(0,6fr) minmax(0,3fr)"><h3 style="font-size:var(--text-section)">{n}</h3><div style="display:grid;gap:var(--space-sm)"><p>{d}</p><p class="cap">{E(t)}</p></div><div class="actions" style="justify-content:end"><a class="link" href="{r}capstone-projects/{f}">Final report</a>{f'<a class="link" href="{w}">Project site</a>' if w else ''}</div></div></li>''' for n, t, d, f, w in CAP)
    return research_hero(r, 'Capstone projects', 'Final-year design teams working with Alert Labs, WISA and the Waterloo Wellington Flight Centre.', vis, primary=('See the projects', '#projects'), area='capstone') + f'''
<section class="sec" id="projects"><div class="container"><div class="head"><h2>Four teams, four final reports</h2></div><ul class="rows">{rows}</ul></div></section>
{next_areas(r, 'capstone')}'''


page('research/aviation.html', 'Electric and sustainable aviation, Pirnia group', 'Battery data, flight phases, regional routes and airport microgrids for electric training aircraft in Canada.', 'research', aviation)
page('research/microgrids.html', 'Microgrids, Pirnia group', 'Thermo-electrical microgrids, learning-based energy management and multi-microgrid planning.', 'research', microgrids)
page('research/markets.html', 'Electricity markets, Pirnia group', 'Pricing under non-convexities, storage in energy and reserve markets, and market design.', 'research', markets)
page('research/ml.html', 'ML for power systems, Pirnia group', 'Neural networks for optimal power flow and quadratic programs, built to be explained.', 'research', ml)
page('research/capstone.html', 'Capstone projects, Pirnia group', 'Final-year design projects on HVAC fault detection and electric aircraft battery health.', 'research', capstone)


# ---------- team ----------
GROUP = {'faculty': 'Faculty', 'pdf': 'Postdoctoral fellows', 'phd': 'PhD', 'masc': 'MASc', 'ura': 'Undergraduate researchers'}


def team(r):
    cards = {g: [] for g in GROUP}
    for p in sorted(PPL['people'], key=lambda p: (['faculty', 'pdf', 'phd', 'masc', 'ura'].index(p['group']), not p['current'])):
        mine = sorted(by_person(p), key=lambda x: -x['year']) if p['id'] != 'pirnia' else []
        det = f'<details><summary>{len(mine)} publication{"s" if len(mine) != 1 else ""}</summary><ul>' + ''.join(f'<li>{E(x["title"])}, {x["year"]}</li>' for x in mine[:6]) + '</ul></details>' if mine else ''
        extra = ''.join(f'<p>{E(v)}</p>' for v in [p['years'], f"Co-supervised with {p['cosup']}" if p['cosup'] else '', f"Before: {p['prev']}" if p['prev'] else ''] if v) + det
        cards[p['group']].append(person_card(p, r, extra).replace('<li class="person" data-reveal>', f'<li class="person" data-item data-status="{"current" if p["current"] else "alumni"}" data-role="{p["group"]}">'))
    seg = lambda key, opts, cur: '<div class="seg">' + ''.join(f'<button type="button" data-key="{key}" data-val="{v}" aria-pressed="{str(v == cur).lower()}">{n}</button>' for v, n in opts) + '</div>'
    c = Counter(p['current'] for p in PPL['people'])
    return f'''<header class="hero hero--sub"><div class="container hero__grid"><div class="hero__text"><h1>Team</h1><p class="lead">{c[True]} current members and {c[False]} alumni, from undergraduate researchers to postdoctoral fellows.</p></div></div></header>
<section class="sec--s" data-filter><div class="container">
<div class="tools clear">{seg('status', [('current', 'Current'), ('alumni', 'Alumni'), ('all', 'Everyone')], 'all')}{seg('role', [('all', 'All roles')] + list(GROUP.items()), 'all')}<label class="visually-hidden" for="tq">Search people</label><input class="search" id="tq" type="search" placeholder="Search by name or topic" autocomplete="off"><span class="cap" data-count aria-live="polite"></span></div>
{''.join(f'<div class="dir-group" data-group><h2>{GROUP[g]}</h2><ul class="dir">' + ''.join(cs) + '</ul></div>' for g, cs in cards.items())}<p class="empty" data-empty hidden>No one matches. Try a surname or a topic such as microgrids.</p>
</div></section>'''


page('team.html', 'Team, Pirnia group', 'Current members and alumni of Dr. Mehrdad Pirnia’s group at the University of Waterloo.', 'team', team)


# ---------- publications ----------
def publications(r):
    items = sorted(LAB, key=lambda x: -x['year'])
    years = []
    for x in items:
        if not years or years[-1][0] != x['year']: years.append((x['year'], []))
        years[-1][1].append(x)
    tc = Counter(x['type'] for x in items)
    seg = lambda key, opts: '<div class="seg">' + ''.join(f'<button type="button" data-key="{key}" data-val="{v}" aria-pressed="{str(v == "all").lower()}">{n}</button>' for v, n in opts) + '</div>'
    groups = ''.join(f'<div class="year" data-group><h2>{y}</h2><div>{paper_rows(xs, r)}</div></div>' for y, xs in years)
    n_new = sum(x['isNew'] for x in items)
    return f'''<header class="hero hero--sub"><div class="container hero__grid"><div class="hero__text"><h1>Publications</h1><p class="lead">{len(items)} papers, reports and theses, updated each week from Google Scholar and OpenAlex. The last update found {n_new} new.</p></div></div></header>
<section class="sec--s" data-filter><div class="container">
<div class="tools clear"><label class="visually-hidden" for="pq">Search publications</label><input class="search" id="pq" type="search" placeholder="Title, author or venue" autocomplete="off">{seg('type', [('all', 'All types')] + [(k, f'{v} {tc[k]}') for k, v in TYPE.items() if tc[k]])}<span class="cap" data-count aria-live="polite"></span></div>
<div class="tools clear" style="position:static">{seg('area', [('all', 'All areas')] + AREAS)}</div>
{groups}<p class="empty" data-empty hidden>Nothing matches. Clear the search or pick another type.</p>
</div></section>'''


page('publications.html', 'Publications, Pirnia group', 'Journal papers, conference papers, reports and theses by Dr. Mehrdad Pirnia and his group.', 'publications', publications)


# ---------- teaching ----------
def teaching(r):
    courses = ''.join(f'<li class="course clear"><b>{c}</b><div style="display:grid;gap:var(--space-sm)"><h3>{t}</h3><p class="cap">{d}</p><p class="cap">Taught {y}</p></div></li>' for c, t, y, d in COURSES)
    years = []
    for t in TALKS:
        if not years or years[-1][0] != t[0]: years.append((t[0], []))
        years[-1][1].append(t)
    talks = ''.join(f'<div class="year"><h2>{y}</h2><ul class="rows">' + ''.join(f'<li><{"a" if len(t) > 3 else "div"} class="row" style="grid-template-columns:minmax(0,8fr) minmax(0,4fr)"{f" href={chr(34)}{t[3]}{chr(34)}" if len(t) > 3 else ""}><span class="t">{E(t[1])}</span><span class="src">{E(t[2])}</span></{"a" if len(t) > 3 else "div"}></li>' for t in ts) + '</ul></div>' for y, ts in years)
    return f'''<header class="hero hero--sub"><div class="container hero__grid"><div class="hero__text"><h1>Teaching and talks</h1><p class="lead">Four courses in Management Science and Engineering, and 48 talks since 2009.</p></div></div></header>
<section class="sec--s"><div class="container"><div class="head"><h2>Courses</h2></div><ul class="courses">{courses}</ul></div></section>
<section class="sec band"><div class="container"><div class="head"><h2>Talks</h2></div>{talks}</div></section>'''


page('teaching.html', 'Teaching and talks, Mehrdad Pirnia', 'Courses taught by Dr. Mehrdad Pirnia and his talks since 2009.', 'teaching', teaching)
print('built')
