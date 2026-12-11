"""Render the static site from data/*.json. Run: python3 scripts/build.py"""
import json, re, html, os, math
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = html.escape
load = lambda n: json.load(open(f'{ROOT}/data/{n}.json'))
PUBS = load('publications')
LAB = [x for x in PUBS['items'] if x.get('lab', True) and x.get('year')]  # works with Dr. Pirnia; members' other papers show on the team page only
PPL = load('people')
PEOPLE = {p['id']: p for p in PPL['people']}
PROJ = load('projects')
JOUR = load('journey')
EMAIL = 'mpirnia@uwaterloo.ca'
TYPE = {'journal': 'Journal', 'conference': 'Conference', 'report': 'Report', 'pedagogical': 'Teaching', 'thesis': 'Thesis', 'book': 'Book'}
AREAS = [('aviation', 'Electric aviation'), ('microgrids', 'Microgrids'), ('markets', 'Electricity markets'), ('ml', 'ML for power systems'),
         ('supply', 'Supply chains'), ('energy', 'Power and energy systems'), ('education', 'Engineering education')]
AREA = dict(AREAS, capstone='Capstone design')
SURNAME = re.compile(r'([^;,]+),')
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
LINKS = [('Google Scholar', 'https://scholar.google.com/citations?user=l4Ocvg4AAAAJ'), ('ORCID', 'https://orcid.org/0000-0002-9654-4365'),
         ('University profile', 'https://uwaterloo.ca/scholar/mpirnia'), ('LinkedIn', 'https://www.linkedin.com/in/mpirnia/'),
         ('WISA', 'https://uwaterloo.ca/sustainable-aeronautics/')]


def surnames(a):
    return ', '.join(s.strip() for s in SURNAME.findall(a))


def by_person(p):
    return [x for x in PUBS['items'] if any(a.strip().startswith(k) for a in x['authors'].split(';') for k in p['keys'])]


def day(d):
    y, m, dd = d.split('-')
    return f'{int(dd)} {MONTHS[int(m) - 1]} {y}'


def wsize(rel):
    """Width and height of a WebP, read from its header, so every <img> carries its size."""
    with open(f'{ROOT}/img/{rel}', 'rb') as f:
        b = f.read(30)
    kind = b[12:16]
    if kind == b'VP8 ':
        return int.from_bytes(b[26:28], 'little') & 0x3fff, int.from_bytes(b[28:30], 'little') & 0x3fff
    if kind == b'VP8L':
        v = int.from_bytes(b[21:25], 'little')
        return (v & 0x3fff) + 1, ((v >> 14) & 0x3fff) + 1
    return int.from_bytes(b[24:27], 'little') + 1, int.from_bytes(b[27:30], 'little') + 1


assert wsize('people/pirnia.webp') == (640, 640)


def img(rel, alt, r, cls='', lazy=True, extra=''):
    w, h = wsize(rel)
    c = f' class="{cls}"' if cls else ''
    return f'<img{c} src="{r}img/{rel}" width="{w}" height="{h}" alt="{E(alt)}"{" loading=\"lazy\"" if lazy else ""} decoding="async"{extra}>'


def obj(name, r, cls='', speed=None, drift=None, spin=None, lazy=False):
    a = ''.join(f' data-{k}="{v}"' for k, v in [('speed', speed), ('drift', drift), ('spin', spin)] if v is not None)
    return f'<span class="obj {cls}"{a} aria-hidden="true"><span class="obj__m">{img(f"3d/{name}.webp", "", r, lazy=lazy)}</span></span>'


def initials(name):
    return ''.join(w[0] for w in name.split()[:2])


def face(p, r, cls='face', lazy=True):
    if p.get('photo'):
        return f'<span class="{cls}">{img(f"people/{p["photo"]}.webp", "", r, lazy=lazy)}</span>'
    return f'<span class="{cls} {cls}--ini" aria-hidden="true">{initials(p["name"])}</span>'


def words(text, cls='w'):
    return ' '.join(f'<span class="{cls}">{E(w)}</span>' for w in text.split())


PLANE = '<path d="M-20 -1 L12 -4 Q22 -3 24 0 Q22 3 12 4 L-20 1 Z"/><path d="M-2 -3 L-10 -15 L-3 -15 L8 -3 Z"/><path d="M-2 3 L-10 15 L-3 15 L8 3 Z"/><path d="M-19 -1 L-24 -10 L-19 -10 L-13 -2 Z"/>'
PLANE_ICON = f'<svg class="plane-ic" viewBox="-26 -17 52 34" aria-hidden="true" focusable="false">{PLANE}</svg>'


# ---------- diagrams: real systems, drawn live ----------
def mini(kind):
    d = {
        'flight': '<path class="ln" d="M6 82 H60 C 80 82 90 74 104 62 C 140 32 170 26 206 24 H286 C 300 24 306 14 330 12 H354" fill="none"/><path class="lt" d="M6 88 H354"/><circle class="ac" cx="206" cy="24" r="5"/>',
        'routes': ''.join(f'<path class="lt" d="M60 60 Q {(60 + x) / 2} {min(60, y) - 26} {x} {y}" fill="none"/>' for x, y in [(150, 34), (230, 66), (300, 26), (340, 52)]) + ''.join(f'<circle class="{c}" cx="{x}" cy="{y}" r="{s}"/>' for x, y, c, s in [(60, 60, 'ac', 6), (150, 34, 'ln-f', 4), (230, 66, 'ln-f', 4), (300, 26, 'ln-f', 4), (340, 52, 'ln-f', 4)]),
        'microgrid': '<path class="ln" d="M10 48 H350"/><path class="lt" d="M70 48 V14 M160 48 V82 M250 48 V14 M320 48 V82"/><rect x="56" y="4" width="28" height="12" rx="3" class="ac"/><rect x="146" y="80" width="28" height="12" rx="3" class="vo"/><rect x="236" y="4" width="28" height="12" rx="3" class="vo"/><rect x="306" y="80" width="28" height="12" rx="3" class="ac"/>',
        'supply': '<path class="ln" d="M30 48 H330" stroke-dasharray="2 6"/>' + ''.join(f'<rect x="{x - 16}" y="32" width="32" height="32" rx="8" class="{c}"/>' for x, c in [(40, 'vo'), (140, 'ac'), (230, 'vo'), (320, 'ac')]),
        'grid': '<path class="ln" d="M20 70 H340"/>' + ''.join(f'<path class="lt" d="M{x} 70 V{y}"/><circle cx="{x}" cy="{y}" r="9" class="{c}"/>' for x, y, c in [(70, 30, 'vo'), (150, 22, 'ac'), (230, 34, 'vo'), (310, 26, 'ac')]),
        'nn': ''.join(f'<path class="lt" d="M{x1} {y1} L{x2} {y2}"/>' for x1, ys1, x2, ys2 in [(50, (22, 48, 74), 180, (14, 38, 58, 82)), (180, (14, 38, 58, 82), 310, (34, 62))] for y1 in ys1 for y2 in ys2) + ''.join(f'<circle cx="{x}" cy="{y}" r="6" class="{c}"/>' for x, ys, c in [(50, (22, 48, 74), 'vo'), (180, (14, 38, 58, 82), 'ln-f'), (310, (34, 62), 'ac')] for y in ys),
        'merit': '<path class="ln" d="M10 88 H80 V72 H150 V58 H220 V40 H290 V14 H350" fill="none"/><path class="ac-s" d="M196 4 V92" stroke-dasharray="5 4"/>',
        'anomaly': '<path class="ln" d="M6 60 L30 54 L54 58 L78 50 L102 56 L126 52 L150 20 L174 54 L198 50 L222 56 L246 52 L270 74 L294 52 L318 56 L354 50" fill="none"/><circle class="co" cx="150" cy="20" r="6"/><circle class="co" cx="270" cy="74" r="6"/>',
        'soh': '<path class="lt" d="M10 22 L30 30 L44 18 L60 40 L76 26 L92 46 L108 30 L124 52 L140 38 L156 58 L172 42 L188 64 L204 50 L220 70 L236 56 L252 76 L268 62 L284 80 L300 68 L316 84 L332 72 L350 88" fill="none"/><path class="ac-s" d="M10 26 C 120 40, 240 60, 350 80" fill="none" stroke-width="3"/>',
    }
    return f'<svg class="mini" viewBox="0 0 360 96" aria-hidden="true" focusable="false">{d[kind]}</svg>'


PROFILE = 'M40 330 H170 C 210 330 232 322 262 300 C 330 240 400 160 480 150 H820 C 860 150 884 84 960 82 H1180'
LEGS = [(40, 170), (170, 262), (262, 480), (480, 600), (600, 820), (820, 960), (960, 1180)]


def career_svg():
    ticks = ''.join(f'<g class="leg" data-leg="{i}" data-x0="{a}" data-x1="{b}"><path class="lt" d="M{a + 4} 372 H{b - 4}"/><text x="{a + 4}" y="396">{E(f["phase"])}</text></g>' for i, ((a, b), f) in enumerate(zip(LEGS, JOUR['flight'])))
    return f'''<svg class="fp__svg" viewBox="0 0 1200 410" role="img" aria-label="His career as a flight profile: taxi, take-off and climb through study, cruise through industry and lecturing, then a step climb into electric aviation and a new altitude as Associate Professor">
<path class="ground" d="M20 340 H1180"/><path class="fp__trail" d="{PROFILE}" pathLength="1"/><path class="fp__path" data-path d="{PROFILE}" pathLength="1"/>{ticks}
<g class="fp__plane" data-plane transform="translate(1100 82)">{PLANE}</g></svg>'''


PHASES = [('Taxi', 40, 190), ('Take-off', 190, 262), ('Climb', 262, 520), ('Cruise', 520, 820), ('Descent', 820, 1040), ('Landing', 1040, 1180)]
FLIGHT = 'M40 300 H190 C 220 300 236 296 260 282 C 340 210 400 120 520 100 H820 C 900 104 960 190 1040 270 C 1060 292 1080 300 1110 300 H1170'
MERIT = [('Hydro', 60, 180, 280), ('Nuclear', 180, 320, 250), ('Wind and solar', 320, 420, 230), ('Gas, combined cycle', 420, 560, 170), ('Gas, peaking', 560, 660, 90)]
CITIES = [('London', 95, 300, 300), ('Toronto', 90, 520, 230), ('Windsor', 270, 90, 370), ('Kingston', 330, 800, 150), ('Ottawa', 450, 900, 60), ('Montreal', 560, 1080, 90)]


def big(kind):
    """The live diagram on each project page. Returns (svg, controls, caption)."""
    if kind == 'flight':
        labels = ''.join(f'<g class="leg" data-x0="{a}" data-x1="{b}"><path class="lt" d="M{a + 4} 336 H{b - 6}"/><text x="{a + 4}" y="{362 + 26 * (i % 2)}">{n}</text></g>' for i, (n, a, b) in enumerate(PHASES))
        return (f'<svg viewBox="0 0 1200 400" role="img" aria-label="The six flight phases the classifier labels, with the e-plane moving through them as you scroll"><path class="ground" d="M20 300 H1180"/><path class="fp__trail" d="{FLIGHT}" pathLength="1"/><path class="fp__path" data-path d="{FLIGHT}" pathLength="1"/>{labels}<g class="fp__plane" data-plane transform="translate(670 100)">{PLANE}</g></svg>',
                '', 'Scroll to fly it. The classifier labels every tenth of a second of a training flight with one of these six phases.')
    if kind == 'routes':
        arcs = ''.join(f'<g class="city" data-km="{km}"><path class="arc" d="M560 300 Q {(560 + x) / 2} {min(300, y) - 120} {x} {y}" fill="none"/><circle cx="{x}" cy="{y}" r="11"/><text x="{x}" y="{y + 34}" text-anchor="middle">{n}</text></g>' for n, km, x, y in CITIES)
        return (f'<svg viewBox="0 0 1200 420" role="img" aria-label="Region of Waterloo with arcs to six cities; a range control shows which are within reach">{arcs}<circle class="home" cx="560" cy="300" r="16"/><text class="home-t" x="560" y="352" text-anchor="middle">Waterloo</text></svg>',
                '<label class="ctl"><span>Range</span><input type="range" min="60" max="600" step="10" value="300" data-range aria-describedby="routes-out"></label><output id="routes-out" data-out aria-live="polite"></output>',
                'Illustrative. Straight-line distances from the Region of Waterloo, rounded. The research finds which real routes fit a battery and a fleet.')
    if kind == 'microgrid':
        box = lambda x, y, t, c: f'<rect x="{x}" y="{y}" width="170" height="70" rx="18" class="node {c}"/><text x="{x + 85}" y="{y + 42}" text-anchor="middle">{t}</text>'
        return (f'''<svg viewBox="0 0 900 520" role="img" aria-label="A hangar microgrid: utility grid, solar, thermal storage, a battery, the hangar and an e-plane charger on one bus">
<path class="ln" d="M40 260 H860"/><g class="gridpart"><path class="lt" d="M125 130 V260"/>{box(40, 60, 'Utility grid', 'n-lt')}</g>
<path class="lt" d="M345 130 V260 M565 130 V260 M235 260 V390 M455 260 V390 M675 260 V390"/>{box(260, 60, 'Solar', 'n-vo')}{box(480, 60, 'Thermal store', 'n-lt')}
{box(150, 390, 'Battery', 'n-ac')}{box(370, 390, 'Hangar', 'n-lt')}{box(590, 390, 'E-plane charger', 'n-vo')}
<circle r="8" class="dot vo-f"><animateMotion dur="2.8s" repeatCount="indefinite" path="M345 130 V260 H675 V390"/></circle>
<circle r="8" class="dot ac-f"><animateMotion dur="3.4s" repeatCount="indefinite" path="M565 130 V260 H455 V390"/></circle>
<g class="gridflow"><circle r="8" class="dot ink-f"><animateMotion dur="2.4s" repeatCount="indefinite" path="M125 130 V260 H455 V390"/></circle></g>
<g class="islandflow"><circle r="8" class="dot ac-f"><animateMotion dur="2.6s" repeatCount="indefinite" path="M235 390 V260 H675 V390"/></circle></g></svg>''',
                '<div class="seg" role="group" aria-label="Operating mode"><button type="button" data-mode="grid" aria-pressed="true">Grid connected</button><button type="button" data-mode="island" aria-pressed="false">Islanded</button></div>',
                'Islanded, the grid drops out and the battery carries the charger. The energy management system decides these flows every few minutes.')
    if kind == 'supply':
        st = [('Feedstock', 'Biomass, waste and CO2', 'vo'), ('Pre-processing', 'Collected and prepared', 'lt'), ('Refinery', 'Converted to jet fuel', 'ac'), ('Blending', 'Mixed with fossil jet', 'lt'), ('Airport', 'Into the wing tanks', 'vo')]
        nodes = ''.join(f'<g class="stage" tabindex="0"><rect x="{40 + i * 230}" y="150" width="200" height="110" rx="22" class="node n-{c}"/><text x="{140 + i * 230}" y="198" text-anchor="middle">{n}</text><text class="sub" x="{140 + i * 230}" y="228" text-anchor="middle">{s}</text></g>' for i, (n, s, c) in enumerate(st))
        dots = ''.join(f'<circle r="7" class="dot {c}"><animateMotion dur="5s" begin="{b}s" repeatCount="indefinite" path="M140 205 H1060"/></circle>' for b, c in [(0, 'ink-f'), (1.6, 'ac-f'), (3.2, 'ink-f')])
        return (f'<svg viewBox="0 0 1200 400" role="img" aria-label="A sustainable aviation fuel supply chain in five stages, from feedstock to the airport"><path class="ln" d="M140 205 H1060" stroke-dasharray="3 10"/>{nodes}{dots}<text class="sub" x="600" y="330" text-anchor="middle">Where to build each stage, how big, and how to ship between them, under uncertain supply and demand</text></svg>',
                '', 'The model sites and sizes every stage at once, so the chain stays robust when feedstock or demand moves.')
    if kind == 'grid':
        srcs = [('Diesel', 120, 'diesel n-lt'), ('Solar', 340, 'green n-vo'), ('Wind', 560, 'green n-vo'), ('Battery', 780, 'green n-ac'), ('Hydrogen', 1000, 'green n-ac')]
        g = ''.join(f'<g class="{c.split()[0]}"><path class="lt" d="M{x + 70} 150 V250"/><rect x="{x}" y="80" width="140" height="70" rx="18" class="node {c.split()[1]}"/><text x="{x + 70}" y="122" text-anchor="middle">{n}</text></g>' for n, x, c in srcs)
        return (f'<svg viewBox="0 0 1200 400" role="img" aria-label="A remote community microgrid with a diesel generator, solar, wind, a battery and hydrogen storage">{g}<path class="ln" d="M100 250 H1100"/><rect x="460" y="290" width="280" height="70" rx="18" class="node n-lt"/><text x="600" y="332" text-anchor="middle">Community load</text><path class="lt" d="M600 250 V290"/></svg>',
                '<div class="seg" role="group" aria-label="Supply"><button type="button" data-mode="diesel" aria-pressed="true">Diesel today</button><button type="button" data-mode="clean" aria-pressed="false">Renewables and storage</button></div>',
                'The planning question: what mix of solar, wind, batteries and hydrogen lets a northern community switch its diesel off, at what cost.')
    if kind == 'nn':
        L = [(150, [90, 170, 250, 330]), (450, [60, 140, 220, 300, 380]), (750, [60, 140, 220, 300, 380]), (1050, [130, 210, 290])]
        edges = ''.join(f'<path class="edge" d="M{x1} {y1} L{x2} {y2}"/>' for (x1, ys1), (x2, ys2) in zip(L, L[1:]) for y1 in ys1 for y2 in ys2)
        nodes = ''.join(f'<circle class="neuron l{i}" cx="{x}" cy="{y}" r="16" style="--d:{i * .35 + j * .05:.2f}s"/>' for i, (x, ys) in enumerate(L) for j, y in enumerate(ys))
        lab = ''.join(f'<text x="{x}" y="420" text-anchor="middle">{t}</text>' for x, t in [(150, 'Loads'), (450, 'Hidden'), (750, 'Constraint layer'), (1050, 'Dispatch')])
        return (f'<svg viewBox="0 0 1200 440" role="img" aria-label="A neural network from loads to generator dispatch, with a constraint layer that keeps answers feasible"><rect x="690" y="24" width="120" height="380" rx="28" class="band"/>{edges}{nodes}{lab}</svg>',
                '', 'Loads go in, dispatch comes out in one pass. The constraint layer keeps every answer inside the grid’s limits, which is what makes it explainable.')
    if kind == 'merit':
        steps = ''.join(f'<g class="step" data-x0="{a}" data-x1="{b}" data-name="{n}"><rect x="{a}" y="{y}" width="{b - a}" height="{340 - y}" class="shade"/><path class="ln" d="M{a} {y} H{b}"/></g>' for n, a, b, y in MERIT)
        return (f'<svg viewBox="0 0 720 400" role="img" aria-label="Generators stacked from cheapest to costliest, with a demand line that sets which one clears the market"><path class="lt" d="M60 20 V340 H700" fill="none"/>{steps}<text x="60" y="380">Supply, cheapest first</text><text x="20" y="40" transform="rotate(-90 20 40)" text-anchor="end">Price</text><g data-demand><path class="ac-s" d="M60 20 V340" stroke-width="4" stroke-dasharray="10 7"/></g></svg>',
                '<label class="ctl"><span>Demand</span><input type="range" min="2" max="98" value="55" data-demand-in aria-describedby="merit-out"></label><output id="merit-out" data-out aria-live="polite"></output>',
                'Illustrative. Demand crosses the stack and the last unit needed sets the price. Storage and non-convex costs are what make real markets harder.')
    if kind == 'anomaly':
        pts = [(40 + i * 28, 210 + 26 * math.sin(i * .55) + 10 * math.sin(i * 1.7)) for i in range(40)]
        pts[13] = (pts[13][0], 70)
        pts[29] = (pts[29][0], 330)
        line = 'M' + ' L'.join(f'{x:.0f} {y:.0f}' for x, y in pts)
        return (f'<svg viewBox="0 0 1200 400" role="img" aria-label="An HVAC sensor trace with two readings flagged as faults"><path class="lt" d="M40 210 H1132" stroke-dasharray="4 8"/><path class="ln" d="{line}" fill="none"/>' + ''.join(f'<g class="flag"><circle cx="{pts[i][0]:.0f}" cy="{pts[i][1]:.0f}" r="13" class="co-f"/><text x="{pts[i][0] + 22:.0f}" y="{pts[i][1] + 6:.0f}">{t}</text></g>' for i, t in [(13, 'Fault flagged'), (29, 'Fault flagged')]) + '<rect class="scan" x="40" y="30" width="3" height="340"/></svg>',
                '', 'Illustrative. The model learns each unit’s normal rhythm from its sensors and flags readings that break it, before the unit fails.')
    if kind == 'soh':
        raw = ' '.join(f'L{40 + i * 14} {round(80 + i * 2.6 + 34 * math.sin(i * 1.7) * (0.6 + 0.4 * math.cos(i * 0.5)), 1)}' for i in range(80))
        return (f'<svg viewBox="0 0 1200 340" role="img" aria-label="Raw battery state-of-health readings jump around, while the latent estimate falls smoothly"><path class="lt" d="M40 20 V300 H1170" fill="none"/><path class="raw" d="M40 80 {raw[raw.index("L"):]}" fill="none"/><path class="ac-s draw" d="M40 86 C 400 150, 800 230, 1150 290" fill="none" stroke-width="5" pathLength="1"/><text x="1160" y="270" text-anchor="end">Latent state of health</text><text x="56" y="44">Raw readings</text></svg>',
                '', 'From a capstone team’s report: the latent estimate removes implausible swings in the raw battery readings.')
    raise KeyError(kind)


# ---------- page parts ----------
NAV = [('journey', 'Journey'), ('projects', 'Projects'), ('team', 'Team'), ('publications', 'Publications'), ('teaching', 'Teaching')]


def head(title, desc, r):
    return f'''<!doctype html>
<html lang="en" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:image" content="{r}img/hero/pirnia.webp">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='9' fill='%232A5CFF'/%3E%3Cpath d='M9 22 L23 16 L9 10 L12 16 Z' fill='%23D8F34A'/%3E%3C/svg%3E">
<link rel="preload" href="{r}fonts/poppins-800.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{r}fonts/poppins-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{r}css/site.css">
<script>document.documentElement.className = 'js' + (matchMedia('(prefers-reduced-motion: reduce)').matches ? ' still' : ''); setTimeout(function () {{ document.documentElement.classList.add('ready'); }}, 2500);</script>
</head>
'''


def nav(r, cur):
    links = ''.join(f'<li><a href="{r}{k}.html"{" aria-current=\"page\"" if k == cur else ""}>{n}</a></li>' for k, n in NAV)
    return f'''<a class="skip" href="#main">Skip to content</a>
<div class="cursor" aria-hidden="true"><span class="cursor__label"></span></div>
<header class="nav"><div class="nav__pill">
<a class="nav__mark" href="{r}index.html">{PLANE_ICON}<span>Pirnia Lab</span></a>
<nav aria-label="Main"><ul class="nav__links" id="menu">{links}</ul></nav>
<a class="btn btn--volt btn--sm nav__cta" href="mailto:{EMAIL}">Say hello</a>
<button class="nav__menu" type="button" aria-expanded="false" aria-controls="menu">Menu</button>
</div></header>
'''


def foot(r):
    links = ''.join(f'<li><a href="{u}">{n}</a></li>' for n, u in LINKS)
    pages = ''.join(f'<li><a href="{r}{k}.html">{n}</a></li>' for k, n in NAV)
    return f'''<footer class="foot" data-bg="ink">
<div class="container foot__grid">
<div class="foot__say"><h2>Write to him about a project, a course or a talk.</h2><a class="btn btn--volt" href="mailto:{EMAIL}">{EMAIL}</a></div>
<div class="foot__cols"><div><h3>Find him</h3><p>CPH 4303, Department of Management Science and Engineering, University of Waterloo, 200 University Ave W, Waterloo, Ontario</p></div>
<div><h3>Elsewhere</h3><ul>{links}</ul></div><div><h3>This site</h3><ul><li><a href="{r}index.html">Home</a></li>{pages}</ul></div></div>
</div>
<div class="foot__mark" aria-hidden="true">PIRNIA</div>
<p class="container foot__small">Publications update every Monday from Google Scholar and OpenAlex. Photos from Dr. Pirnia’s LinkedIn posts and the University of Waterloo. 3D objects from Microsoft Fluent Emoji, MIT licence.</p>
</footer>
<script src="{r}js/vendor/gsap.min.js" defer></script><script src="{r}js/vendor/ScrollTrigger.min.js" defer></script><script src="{r}js/vendor/lenis.min.js" defer></script><script src="{r}js/site.js" defer></script>
</body>
</html>
'''


def page(path, title, desc, cur, body):
    r = '../' * path.count('/')
    os.makedirs(os.path.dirname(f'{ROOT}/{path}') or ROOT, exist_ok=True)
    doc = head(title, desc, r) + f'<body data-page="{cur or "home"}">\n' + nav(r, cur) + f'<main id="main">{body(r)}</main>\n' + foot(r)
    parts = re.split(r'(<script.*?</script>|<style.*?</style>|<[^>]+>)', doc, flags=re.S)  # curly apostrophes in text only
    doc = ''.join(p if p.startswith('<') else re.sub(r"(?<=\w)'(?=\w)", '’', p) for p in parts)
    with open(f'{ROOT}/{path}', 'w') as f:
        f.write(doc)


def sec(cls, bg, inner, id_='', label=''):
    i = f' id="{id_}"' if id_ else ''
    a = f' aria-label="{E(label)}"' if label else ''
    return f'<section class="sec {cls}" data-bg="{bg}"{i}{a}>{inner}</section>\n'


def snap(rel, alt, r, cap='', tilt=0, speed=None, cls='', lazy=True):
    s = f' data-speed="{speed}"' if speed is not None else ''
    c = f'<figcaption>{E(cap)}</figcaption>' if cap else ''
    return f'<figure class="snap {cls}" style="--tilt:{tilt}deg"{s}>{img(rel, alt, r, lazy=lazy)}{c}</figure>'


def btn(href, text, kind='volt', cursor=''):
    c = f' data-cursor="{cursor}"' if cursor else ''
    return f'<a class="btn btn--{kind}" href="{href}"{c}>{text}</a>'


def board(items, r, limit=None):
    rows = ''.join(f'''<li class="row" data-item data-type="{x["type"]}" data-area="{" ".join(x["areas"])}"><span class="row__y">{x["year"]}</span>
<span class="row__t">{f'<a href="{E(x["url"])}">{E(x["title"])}</a>' if x["url"] else E(x["title"])}<span class="row__by">{E(surnames(x["authors"]))}</span></span>
<span class="row__v">{E(x["venue"] or "")}</span><span class="row__k">{"New" if x.get("isNew") else TYPE[x["type"]]}{"" if x["status"] == "published" else ", " + x["status"]}</span></li>''' for x in items[:limit])
    return f'<ol class="rows">{rows}</ol>'


def flap(text, cls=''):
    return f'<span class="flap {cls}" aria-label="{E(text)}">' + ''.join(f'<span class="flap__c" aria-hidden="true">{E(c) if c != " " else "&nbsp;"}</span>' for c in text) + '</span>'


def badge(p, r, i=0, lazy=True):
    back = ' '.join(v for v in [p['topic'] + '.', p['years']] if v)
    return f'''<li class="badge" style="--h:{70 + 40 * (i % 3)}px"><span class="badge__strap" aria-hidden="true"></span>
<button type="button" class="badge__card" aria-pressed="false"><span class="badge__in">
<span class="badge__face badge__front"><span class="badge__clip" aria-hidden="true"></span>{face(p, r, "badge__img", lazy)}<span class="badge__name">{E(p["name"])}</span><span class="badge__role">{E(p["role"])}</span></span>
<span class="badge__face badge__back"><span class="badge__topic">{E(back)}</span></span></span></button></li>'''


def rail(ps, r, cls=''):
    return f'<ul class="rail {cls}" data-rail>' + ''.join(badge(p, r, i, 'hero' not in cls or i > 5) for i, p in enumerate(ps)) + '</ul>'


CREW = ['pirnia', 'elham', 'fei', 'chirag', 'marzieh', 'aamer', 'joshua']


# ---------- home ----------
STATEMENT = 'He started out improving operations at a telecom in Vancouver, priced electricity markets in California, and now flies an electric plane over Waterloo to learn what the grid will have to carry. His group builds the optimization and AI in between.'
WALL = [('pablo-defence', 'Pablo Verdugo-Rivadeneira’s PhD defence, with Claudio Cañizares', 'Pablo defends, 2026'),
        ('chile-group', 'With hosts and engineers in Santiago, Chile', 'Santiago, 2024'),
        ('summit-2023', 'The group at the WISA Summit', 'WISA Summit, 2023'),
        ('eplane-cockpit', 'In the Velis Electro cockpit with pilot Aidan Albrechtas', 'Over Waterloo, 2026'),
        ('cors-2026', 'Group members with the CORS OR Challenge award', 'CORS, Kingston, 2026'),
        ('spain-talk', 'Sharing the group’s research in Spain', 'Barcelona, 2026'),
        ('summit-2024-panel', 'Chairing the electric aviation panel', 'WISA Summit, 2024')]


def home(r):
    objs = ''.join(obj(n, r, f'obj--{c}', speed=s, drift=d, spin=sp) for n, c, s, d, sp in [
        ('small-airplane', 'a', -0.55, 0.05, -25), ('battery', 'b', -0.3, -0.08, 30), ('high-voltage', 'c', -0.7, 0.12, 45),
        ('sun', 'd', -0.2, 0.1, -60), ('globe-showing-americas', 'e', -0.45, -0.12, 40), ('gear', 'f', -0.6, 0.08, 120), ('cloud', 'g', -0.15, -0.05, 0)])
    giant = ''.join(f'<span class="giant__ch">{c}</span>' for c in 'PIRNIA')
    hero = sec('hero', 'sky', f'''<div class="giant" aria-hidden="true" data-speed="-0.12">{giant}</div>
<div class="container hero__grid">
<div class="hero__text"><h1 class="hero__h">Mehrdad Pirnia</h1><p class="hero__lede">Optimization and AI for power grids and electric flight, at Waterloo.</p>
<div class="acts">{btn(f"{r}journey.html", "Follow his journey", cursor="Board")}<a class="link" href="{r}projects.html">See the projects</a></div></div>
<figure class="hero__portrait" data-speed="0.08">{img("hero/pirnia.webp", "Mehrdad Pirnia, smiling, in a dark blazer and white shirt", r, lazy=False, extra=' fetchpriority="high"')}</figure>
<svg class="spin" viewBox="0 0 200 200" aria-hidden="true"><defs><path id="ring" d="M100 100 m-78 0 a78 78 0 1 1 156 0 a78 78 0 1 1 -156 0"/></defs><text textLength="486" lengthAdjust="spacing"><textPath href="#ring" textLength="486" lengthAdjust="spacing">Associate Professor at Waterloo and Associate Director of WISA, </textPath></text><g transform="translate(100 100) scale(1.5)">{PLANE}</g></svg>
<div class="objs">{objs}</div></div>''')

    chips = ''.join(f'<li class="chip" style="--r:{t}deg">{c}</li>' for c, t in [('Associate Professor, Management Science and Engineering', -3), ('Associate Director, WISA', 2), ('PhD, Waterloo, 2014', -1), ('PEng', 4)])
    intro = sec('intro', 'white', f'''<div class="container intro__grid">
<p class="scatter intro__text">{words(STATEMENT)}</p>
<ul class="chips">{chips}</ul>
<div class="intro__snaps">{snap("moments/eplane-ramp.webp", "Mehrdad Pirnia beside the Velis Electro on the ramp", r, "With the Velis Electro", -4, -0.1)}{snap("moments/class-selfie.webp", "Mehrdad Pirnia taking a selfie with his MSE 100 class", r, "MSE 100, Case Day", 5, 0.08)}</div>
</div>''')

    cards = ''.join(f'''<li><a class="icard" href="{r}projects/{p["slug"]}.html" data-cursor="Open">
<span class="icard__in"><span class="icard__face icard__front"><span class="icard__code">{p["code"]}</span>{obj(p["obj"], r, "icard__obj", lazy=True)}
<h3 class="icard__t">{E(p["title"])}</h3><span class="icard__area">{AREA[p["area"]]}, {p["years"].lower()}</span>{mini(p["diagram"])}</span>
<span class="icard__face icard__back"><span class="icard__q">{E(p["question"])}</span><span class="icard__go">Open the project</span></span></span></a></li>''' for p in PROJ['projects'])
    fleet = sec('fleet', 'blue', f'''<div class="container fleet__head"><h2 class="heading">Nine projects in flight</h2><p>From battery data logged mid-air to prices on the Ontario grid. Hover a card to flip it.</p><a class="link" href="{r}projects.html">All projects</a></div>
<div class="fleet__track" data-track><ul class="fleet__row">{cards}</ul></div>''', 'projects')

    legs = ''.join(f'<li class="fp__leg" data-leg="{i}"><span class="fp__ph">{E(f["phase"])}</span><span class="fp__yr">{E(f["years"])}</span><span class="fp__ti">{E(f["title"])}</span></li>' for i, f in enumerate(JOUR['flight']))
    flight = sec('flightpath', 'sky', f'''<div class="container"><div class="head"><h2 class="heading">A career in seven legs</h2><p>From a telecom floor to a new cruising altitude, and still climbing.</p></div>
<figure class="fp" data-fp="scrub">{career_svg()}<ol class="fp__legs">{legs}</ol></figure>
<div class="acts">{btn(f"{r}journey.html", "Read the whole journey", "ink", "Board")}</div></div>''')

    wall = ''.join(snap(f'moments/{k}.webp', a, r, c, t, s) for (k, a, c), t, s in zip(WALL, [-5, 3, -2, 6, -4, 2, -6], [0.1, -0.12, 0.06, -0.08, 0.14, -0.05, 0.09]))
    people = sec('wall', 'white', f'''<div class="container"><div class="head"><h2 class="heading">People along the way</h2><p>Defences, panels, flights and the whole group at a summit, from his own posts.</p></div>
<div class="wall__pile">{wall}</div><div class="acts">{btn(f"{r}journey.html#moments", "All 31 moments", "ink")}</div></div>''')

    crew = sec('crew', 'volt', f'''<div class="container"><div class="head"><h2 class="heading">The crew</h2><p>His postdoc and current students. Tap a badge to see what each one works on.</p></div></div>
{rail([PEOPLE[k] for k in CREW], r)}<div class="container acts">{btn(f"{r}team.html", "Meet the whole team", "ink")}</div>''')

    latest = sorted(LAB, key=lambda x: (-x['year'], x['title']))
    pubs = sec('board', 'ink', f'''<div class="container"><div class="head"><h2 class="heading">{flap("Latest papers")}</h2><p>Updated every Monday from Google Scholar and OpenAlex.</p></div>
{board(latest, r, 5)}<div class="acts">{btn(f"{r}publications.html", f"All {len(LAB)} publications")}</div></div>''')
    return hero + intro + fleet + flight + people + crew + pubs


page('index.html', 'Mehrdad Pirnia, University of Waterloo', 'Dr. Mehrdad Pirnia, Associate Professor at the University of Waterloo: optimization and AI for power grids, electricity markets and electric aviation.', '', home)


# ---------- journey ----------
KINDS = {'talk': 'Talk', 'trip': 'Trip', 'people': 'People', 'flight': 'Flight', 'award': 'Award', 'paper': 'Paper', 'teaching': 'Teaching', 'media': 'In the news', 'role': 'Role'}


def and_list(xs):
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def link_label(u):
    for k, t in [('youtube', 'Watch the video'), ('cbc.ca', 'Read it on CBC'), ('uwaterloo.ca/news', 'Read it in Waterloo News'), ('uwaterloo.ca', 'Read it on the Waterloo site'),
                 ('sciencedirect', 'Read the paper'), ('ieee', 'Read the paper'), ('arxiv', 'Read the paper'), ('lnkd.in', 'Open his post')]:
        if k in u:
            return t
    return 'Read the story'


def moment(m, r, i):
    ph = snap(m['photo'], m['title'], r, tilt=(-3, 2, -1, 3)[i % 4]) if m.get('photo') else obj({"paper": "bookmark-tabs", "media": "newspaper", "talk": "microphone"}.get(m["kind"], "sparkles"), r, "moment__obj", lazy=True)
    w = f'<p class="moment__with">With {E(and_list(m["with"]))}</p>' if m.get('with') else ''
    lk = f'<a class="link" href="{E(m["link"])}">{link_label(m["link"])}</a>' if m.get('link') else ''
    return f'''<li class="moment {("is-l", "is-r")[i % 2]}" data-item data-kind="{m["kind"]}">{ph}<div class="moment__body"><p class="moment__meta"><time datetime="{m["date"]}">{day(m["date"])}</time><span class="tag">{KINDS[m["kind"]]}</span></p>
<h3>{E(m["title"])}</h3><p class="moment__place">{E(m["place"])}</p><p>{E(m["text"])}</p>{w}{lk}</div></li>'''


def journey(r):
    hero = sec('hero hero--sub', 'sky', f'''<div class="container sub__grid">
<div class="sub__text"><h1 class="sub__h">The journey so far</h1><p class="hero__lede">From a telecom floor in Vancouver to electric planes over Waterloo.</p><div class="acts">{btn("#flight", "Start at take-off", cursor="Go")}</div></div>
<div class="ticket" data-tilt><div class="ticket__main"><p class="ticket__who"><span>Passenger</span><b>Mehrdad Pirnia</b></p>
<div class="ticket__route"><p><b>YVR</b><span>Vancouver, 2005</span></p>{PLANE_ICON}<p><b>YKF</b><span>Waterloo, today</span></p></div>
<dl class="ticket__meta"><div><dt>Seat</dt><dd>Associate Professor</dd></div><div><dt>Class</dt><dd>Optimization</dd></div><div><dt>Legs</dt><dd>{len(JOUR["flight"])}</dd></div></dl></div>
<div class="ticket__stub" aria-hidden="true"><b>YKF</b><span class="bars"></span></div></div>
<div class="objs">{obj("airplane-departure", r, "obj--h1", -0.4, 0.05, -20)}{obj("world-map", r, "obj--h2", -0.25, -0.06, 15)}{obj("admission-tickets", r, "obj--h3", -0.6, 0.1, 40)}</div></div>''')

    legs = ''.join(f'<li class="fp__leg" data-leg="{i}"><span class="fp__ph">{E(f["phase"])}</span><span class="fp__yr">{E(f["years"])}</span><h3 class="fp__ti">{E(f["title"])}</h3><span class="fp__pl">{E(f["place"])}</span><p>{E(f["text"])}</p></li>' for i, f in enumerate(JOUR['flight']))
    flight = sec('fly', 'white', f'''<div class="fly__pin"><div class="container"><div class="head"><h2 class="heading">Seven legs, one climb</h2></div>
<figure class="fp fp--big" data-fp="pin">{career_svg()}<ol class="fp__legs fp__legs--story">{legs}</ol></figure></div></div>''', 'flight')

    ms = JOUR['moments']
    kc = Counter(m['kind'] for m in ms)
    chips = '<button type="button" data-key="kind" data-val="all" aria-pressed="true">All {}</button>'.format(len(ms)) + ''.join(f'<button type="button" data-key="kind" data-val="{k}" aria-pressed="false">{n} {kc[k]}</button>' for k, n in KINDS.items() if kc[k])
    items, year = [], None
    for i, m in enumerate(ms):
        if m['date'][:4] != year:
            year = m['date'][:4]
            items.append(f'<li class="yr" data-group-head aria-hidden="true">{year}</li>')
        items.append(moment(m, r, i))
    moments = sec('moments', 'sky', f'''<div class="container" data-filter><div class="head"><h2 class="heading">Moments</h2><p>{len(ms)} moments from his posts: talks, defences, awards, flights and the people he met.</p></div>
<div class="tools"><div class="seg seg--wrap" role="group" aria-label="Show">{chips}</div><span class="count" data-count aria-live="polite"></span></div>
<div class="contrail"><span class="contrail__plane" aria-hidden="true">{PLANE_ICON}</span><ol class="timeline">{"".join(items)}</ol></div><p class="empty" data-empty hidden>Nothing of that kind yet.</p></div>''', 'moments')

    passes = ''.join(f'''<li class="pass" style="--r:{(-2, 1, -1, 2, 0)[i % 5]}deg"><div class="pass__main"><p class="pass__route"><b>YKF</b>{PLANE_ICON}<b>{t["to"]}</b></p>
<p class="pass__cities"><span>Waterloo</span><span>{E(t["city"])}</span></p><p class="pass__event">{E(t["event"])}</p>
<dl class="pass__meta"><div><dt>Role</dt><dd>{E(t["role"])}</dd></div><div><dt>Year</dt><dd>{t["year"]}</dd></div></dl></div><div class="pass__stub" aria-hidden="true"><b>{t["to"]}</b><span class="bars"></span></div></li>''' for i, t in enumerate(JOUR['trips']))
    trips = sec('passes', 'blue', f'''<div class="container"><div class="head"><h2 class="heading">Boarding passes</h2><p>{len(JOUR["trips"])} trips away from Waterloo to talk about the work, printed from YKF, where the e-plane flies.</p></div><ul class="pass__grid">{passes}</ul></div>''')

    half = (len(JOUR['met']) + 1) // 2
    row = lambda xs: ''.join(f'<li><b>{E(n)}</b><span>{E(c)}</span></li>' for n, c in xs)
    met = sec('met', 'white', f'''<div class="container"><div class="head"><h2 class="heading">Met along the way</h2><p>Advisors, co-authors, hosts, panelists and pilots named in his posts.</p></div></div>
<div class="marquee"><ul class="marquee__row">{row(JOUR["met"][:half])}</ul><ul class="marquee__row" aria-hidden="true">{row(JOUR["met"][:half])}</ul></div>
<div class="marquee marquee--rev"><ul class="marquee__row">{row(JOUR["met"][half:])}</ul><ul class="marquee__row" aria-hidden="true">{row(JOUR["met"][half:])}</ul></div>''')

    news = ''.join(f'<li><a class="news" href="{E(u)}" data-cursor="Read"><span class="news__t">{E(t)}</span><span class="news__s">{E(s)}</span><span class="news__go" aria-hidden="true">{PLANE_ICON}</span></a></li>' for t, s, u in JOUR['media'])
    media = sec('media', 'volt', f'<div class="container"><div class="head"><h2 class="heading">In the news</h2><p>Electric flight, mostly, on TV, radio and the page.</p></div><ul class="newslist">{news}</ul></div>')
    return hero + flight + moments + trips + met + media


page('journey.html', 'His journey, Mehrdad Pirnia', 'From a telecom in Vancouver to electric planes over Waterloo: Dr. Mehrdad Pirnia’s career, talks, trips and the people he met.', 'journey', journey)


# ---------- projects ----------
def projects(r):
    hero = sec('hero hero--sub', 'sky', f'''<div class="container sub__grid"><div class="sub__text"><h1 class="sub__h">Projects</h1><p class="hero__lede">Nine lines of work, from cockpit data to market prices.</p><div class="acts">{btn("#list", "See them all", cursor="Go")}</div></div>
<div class="orbit" aria-hidden="true">{"".join(obj(p["obj"], r, f"orbit__o orbit__o--{i}", -0.1 * (i % 4) - 0.2, None, 30 * (i % 3) - 30) for i, p in enumerate(PROJ["projects"]))}</div></div>''')
    rows = ''.join(f'''<li><a class="prow" href="{r}projects/{p["slug"]}.html" data-img="{r}img/{p["hero"]}" data-cursor="Open"><span class="prow__code">{p["code"]}</span><span class="prow__t">{E(p["title"])}</span><span class="prow__line">{E(p["line"])}</span><span class="prow__meta"><span>{AREA[p["area"]]}</span><span>{E(p["years"])}</span></span></a></li>''' for p in PROJ['projects'])
    lst = sec('plist', 'white', f'<div class="container"><ol class="prows">{rows}</ol></div><div class="peek" aria-hidden="true"><img src="{r}img/{PROJ["projects"][0]["hero"]}" alt=""></div>', 'list', 'All projects')
    other = ''.join(f'<li class="thread">{face(PEOPLE[pid], r, "thread__img")}<div><h3>{E(t)}</h3><p>{E(d)}</p></div></li>' for t, d, pid in PROJ['other'])
    oth = sec('others', 'sky', f'<div class="container"><div class="head"><h2 class="heading">Other threads</h2><p>Smaller lines of work, each led by one student or postdoc.</p></div><ul class="threads">{other}</ul></div>')
    return hero + lst + oth


page('projects.html', 'Projects, Pirnia Lab', 'Electric planes, airport microgrids, neural power-flow solvers, electricity markets and more: the projects of Dr. Mehrdad Pirnia’s group.', 'projects', projects)


def project(p, nxt):
    def body(r):
        hero = sec('hero hero--sub phero', 'sky', f'''<div class="container sub__grid"><div class="sub__text"><h1 class="sub__h">{E(p["title"])}</h1><p class="hero__lede">{E(p["line"])}</p>
<ul class="tags"><li class="tag tag--code">{p["code"]}</li><li class="tag">{AREA[p["area"]]}</li><li class="tag">{E(p["years"])}</li><li class="tag">{E(p["status"])}</li></ul><div class="acts">{btn("#how", "How it works", cursor="Go")}<a class="link" href="{r}projects.html">All projects</a></div></div>
<div class="phero__pic">{snap(p["hero"], p["title"], r, tilt=-3, speed=0.06, cls="snap--big", lazy=False)}{obj(p["obj"], r, "phero__obj", -0.35, 0.04, 35)}</div></div>''')
        q = sec('question', 'white', f'<div class="container"><p class="scatter statement">{words(p["question"])}</p></div>')
        steps = ''.join(f'<li class="step-card" style="--r:{(-4, 3, -2)[i]}deg"><span class="step-card__n">0{i + 1}</span><p>{E(a)}</p></li>' for i, a in enumerate(p['approach']))
        how = sec('how', 'sky', f'<div class="container"><div class="head"><h2 class="heading">The approach</h2></div><ol class="steps">{steps}</ol></div>', 'how')
        svg, ctl, cap = big(p['diagram'])
        dia = sec('dia', 'blue', f'<div class="container"><div class="head"><h2 class="heading">See it work</h2></div><figure class="dia dia--{p["diagram"]}" data-dia="{p["diagram"]}" data-state="{"grid" if p["diagram"] == "microgrid" else "diesel"}">{svg}<div class="dia__bar">{ctl}<figcaption>{cap}</figcaption></div></figure></div>')
        quote = f'<blockquote class="quote"><p>{E(p["quote"])}</p><footer>Mehrdad Pirnia, in Waterloo News, February 2025</footer></blockquote>' if p['quote'] else ''
        facts = ''.join(f'<li class="fact"><b>{E(v)}</b><span>{E(t)}</span></li>' for v, t in p['facts'])
        found = sec('found', 'white', f'<div class="container found__grid"><div><h2 class="heading">What it found</h2><p class="found__t">{E(p["finding"])}</p>{quote}</div><ul class="facts">{facts}</ul></div>')
        photos = ''
        if p['photos']:
            photos = sec('strip', 'white', '<div class="container strip__row">' + ''.join(snap(f, a, r, a, (-4, 3, -2, 5, -3)[i % 5], (0.08, -0.1, 0.05, -0.06, 0.1)[i % 5]) for i, (f, a) in enumerate(p['photos'])) + '</div>', label='Photos')
        ppl = [PEOPLE[k] for k in p['people']]
        partners = ''.join(f'<li class="chip">{E(x)}</li>' for x in p['partners'])
        crew = sec('crew crew--proj', 'volt', f'<div class="container"><div class="head"><h2 class="heading">Who works on it</h2><p>Tap a badge to see what each person works on.</p></div></div>{rail(ppl, r)}<div class="container"><h3 class="small-h">With</h3><ul class="chips chips--flat">{partners}</ul></div>')
        mine = sorted([x for x in LAB if re.search(p['pubs'], x['title'], re.I)], key=lambda x: (-x['year'], x['title'])) if p['pubs'] != '^$' else []
        papers = sec('board', 'ink', f'<div class="container"><div class="head"><h2 class="heading">{flap("Papers")}</h2><p>{len(mine)} from this project so far.</p></div>{board(mine, r)}</div>', 'papers') if mine else ''
        teams = ''
        if p['slug'] == 'capstone':
            teams = sec('teams', 'white', '<div class="container"><div class="head"><h2 class="heading">Four teams, four final reports</h2></div><ul class="teamlist">' + ''.join(f'<li class="team-card"><h3>{E(n)}</h3><p>{E(d)}</p><p class="small">{E(t)}</p><div class="acts"><a class="link" href="{r}capstone-projects/{f}">Final report</a>{f'<a class="link" href="{w}">Project site</a>' if w else ""}</div></li>' for n, t, d, f, w in PROJ['capstone_teams']) + '</ul></div>')
        links = ''.join(f'<li><a class="news" href="{E(u)}" data-cursor="Read"><span class="news__t">{E(t)}</span><span class="news__s">{E(s)}</span><span class="news__go" aria-hidden="true">{PLANE_ICON}</span></a></li>' for t, s, u in p['links'])
        more = sec('media', 'white', f'<div class="container"><div class="head"><h2 class="heading">Read more</h2></div><ul class="newslist">{links}</ul></div>') if p['links'] else ''
        nx = sec('next-sec', 'blue', f'<div class="container"><a class="next" href="{r}projects/{nxt["slug"]}.html" data-cursor="Next"><span class="next__l">Next project</span><span class="next__t">{E(nxt["title"])}</span>{obj(nxt["obj"], r, "next__obj", lazy=True)}</a></div>')
        return hero + q + how + dia + found + photos + crew + teams + papers + more + nx
    page(f'projects/{p["slug"]}.html', f'{p["title"]}, Pirnia Lab', p['line'], 'projects', body)


for i, p in enumerate(PROJ['projects']):
    project(p, PROJ['projects'][(i + 1) % len(PROJ['projects'])])

# the old research pages now point at their projects
for old, new in [('aviation', 'electric-plane'), ('microgrids', 'airport-microgrids'), ('markets', 'markets-storage'), ('ml', 'neural-solvers'), ('capstone', 'capstone')]:
    with open(f'{ROOT}/research/{old}.html', 'w') as f:
        f.write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title><meta name="description" content="This page moved."><meta http-equiv="refresh" content="0; url=../projects/{new}.html"><link rel="canonical" href="../projects/{new}.html"></head><body><p>This page moved to <a href="../projects/{new}.html">its project page</a>.</p></body></html>\n')


# ---------- team ----------
GROUP = {'faculty': 'Faculty', 'pdf': 'Postdoctoral fellows', 'phd': 'PhD', 'masc': 'MASc', 'ura': 'Undergraduate researchers'}


def team(r):
    cur = [p for p in PPL['people'] if p['current']]
    c = Counter(p['current'] for p in PPL['people'])
    hero = sec('hero hero--sub thero', 'volt', f'''<div class="container"><div class="sub__text"><h1 class="sub__h">Team</h1><p class="hero__lede">{c[True]} on the crew now and {c[False]} alumni, from undergraduates to postdocs.</p></div></div>
{rail(cur, r, "rail--hero")}''')
    cards = {g: [] for g in GROUP}
    for p in sorted(PPL['people'], key=lambda p: (list(GROUP).index(p['group']), not p['current'])):
        mine = sorted(by_person(p), key=lambda x: -x['year']) if p['id'] != 'pirnia' else []
        det = f'<details><summary>{len(mine)} publication{"s" if len(mine) != 1 else ""}</summary><ul>' + ''.join(f'<li>{E(x["title"])}, {x["year"]}</li>' for x in mine[:6]) + '</ul></details>' if mine else ''
        extra = ''.join(f'<p class="small">{E(v)}</p>' for v in [p['years'], f"Co-supervised with {p['cosup']}" if p['cosup'] else '', f"Before: {p['prev']}" if p['prev'] else ''] if v)
        cards[p['group']].append(f'<li class="member" data-item data-status="{"current" if p["current"] else "alumni"}" data-role="{p["group"]}">{face(p, r, "member__img")}<div class="member__body"><h3>{E(p["name"])}</h3><p class="member__role">{E(p["role"])}</p><p>{E(p["topic"])}</p>{extra}{det}</div></li>')
    seg = lambda key, opts, cur: f'<div class="seg" role="group" aria-label="{key}">' + ''.join(f'<button type="button" data-key="{key}" data-val="{v}" aria-pressed="{str(v == cur).lower()}">{n}</button>' for v, n in opts) + '</div>'
    groups = ''.join(f'<div class="dir-group" data-group><h2 class="dir-h">{GROUP[g]}</h2><ul class="dir">' + ''.join(cs) + '</ul></div>' for g, cs in cards.items())
    directory = sec('directory', 'sky', f'''<div class="container" data-filter><div class="head"><h2 class="heading">Everyone, past and present</h2></div>
<div class="tools">{seg('status', [('current', 'Current'), ('alumni', 'Alumni'), ('all', 'Everyone')], 'all')}{seg('role', [('all', 'All roles')] + list(GROUP.items()), 'all')}<label class="visually-hidden" for="tq">Search people</label><input class="search" id="tq" type="search" placeholder="Search by name or topic" autocomplete="off"><span class="count" data-count aria-live="polite"></span></div>
{groups}<p class="empty" data-empty hidden>No one matches. Try a surname or a topic such as microgrids.</p></div>''')
    pt = ''.join(f'<li class="collab"><h3>{E(k)}</h3><p>{E(", ".join(v))}</p></li>' for k, v in PPL['partners'].items())
    collab = sec('collab-sec', 'white', f'<div class="container"><div class="head"><h2 class="heading">Also on the e-plane work</h2><p>Pilots, engineers and students named on the electric aviation papers.</p></div><ul class="collabs">{pt}</ul></div>')
    return hero + directory + collab


page('team.html', 'Team, Pirnia Lab', 'Current members and alumni of Dr. Mehrdad Pirnia’s group at the University of Waterloo.', 'team', team)


# ---------- publications ----------
def publications(r):
    items = sorted(LAB, key=lambda x: (-x['year'], x['title']))
    tc = Counter(x['type'] for x in items)
    seg = lambda key, opts: f'<div class="seg seg--wrap" role="group" aria-label="{key}">' + ''.join(f'<button type="button" data-key="{key}" data-val="{v}" aria-pressed="{str(v == "all").lower()}">{n}</button>' for v, n in opts) + '</div>'
    n_new = sum(x['isNew'] for x in items)
    hero = sec('hero hero--sub pubhero', 'ink', f'''<div class="container"><div class="sub__text"><h1 class="sub__h">{flap("Publications")}</h1><p class="hero__lede">{len(items)} papers, reports and theses, refreshed every Monday from Google Scholar and OpenAlex.{f" The last refresh found {n_new} new." if n_new else ""}</p>
<div class="acts">{btn("#list", "Search them", cursor="Go")}<a class="link" href="{LINKS[0][1]}">Google Scholar</a></div></div></div>''')
    years = []
    for x in items:
        if not years or years[-1][0] != x['year']:
            years.append((x['year'], []))
        years[-1][1].append(x)
    groups = ''.join(f'<div class="year" data-group><h2 class="year__h">{y}</h2>{board(xs, r)}</div>' for y, xs in years)
    lst = sec('publist', 'white', f'''<div class="container" data-filter><div class="tools"><label class="visually-hidden" for="pq">Search publications</label><input class="search" id="pq" type="search" placeholder="Title, author or venue" autocomplete="off">{seg('type', [('all', 'All types')] + [(k, f'{v} {tc[k]}') for k, v in TYPE.items() if tc[k]])}<span class="count" data-count aria-live="polite"></span></div>
<div class="tools tools--quiet">{seg('area', [('all', 'All areas')] + AREAS)}</div>{groups}<p class="empty" data-empty hidden>Nothing matches. Clear the search or pick another type.</p></div>''', 'list')
    return hero + lst


page('publications.html', 'Publications, Pirnia Lab', 'Journal papers, conference papers, reports and theses by Dr. Mehrdad Pirnia and his group.', 'publications', publications)


# ---------- teaching ----------
COURSES = [('MSE 100', 'Management Engineering Concepts', 'MSCI 100 2021 to 2023, MSE 100 2024', 'Decision making, process analysis, teamwork, project management and a small-group design project, with a Case Day on campus energy.', 'light-bulb'),
           ('MSE 271', 'Advanced Calculus and Numerical Methods', 'MSCI 271 2021, MSE 271 2024 and 2026', 'Differential equations, vector calculus and numerical methods for management engineering.', 'straight-ruler'),
           ('MSCI 253', 'Probability and Statistics 2', '2021 and 2022', 'The second course in probability and statistics for management engineers.', 'abacus'),
           ('MSCI 331', 'Introduction to Optimization', '2021', 'Formulating and solving optimization models, the backbone of his research.', 'bullseye'),
           ('MSE 332', 'Deterministic Optimization Models and Methods', '2026', 'Deterministic optimization models and the methods that solve them.', 'puzzle-piece'),
           ('MSE 446', 'Introduction to Machine Learning', 'MSCI 446 2021 and 2024, MSE 446 2025 and 2026', 'Supervised and unsupervised learning in R and Python, from regression to neural networks.', 'laptop'),
           ('MSE 623', 'Big Data Analytics', '2026', 'Machine learning tools from clustering to deep learning, paper presentations and a research project.', 'bar-chart'),
           ('WatSPEED', 'Supervised Machine Learning', '2023', 'An eight-week course for professionals on implementing and evaluating supervised learning.', 'telescope'),
           ('WatSPEED', 'Neural Networks', '2026', 'Eight hands-on weeks for professionals: TensorFlow, Keras and PyTorch, CNNs, transformers built step by step, reinforcement learning, SHAP and LIME.', 'thought-balloon')]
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
 (2009, 'A novel approach for calculating capacity payments in electric generation expansion', 'INFORMS, San Diego'),
 (2009, 'Capacity pricing in electric generation expansion', 'CORS-INFORMS Annual Meeting, Toronto')]
assert len(TALKS) == 48


def teaching(r):
    hero = sec('hero hero--sub', 'sky', f'''<div class="container sub__grid"><div class="sub__text"><h1 class="sub__h">Teaching</h1><p class="hero__lede">From first-year concepts to machine learning, plus case days and {len(TALKS)} talks since 2009.</p><div class="acts">{btn("#courses", "See the courses", cursor="Go")}</div></div>
<div class="phero__pic">{snap("moments/class-selfie.webp", "Mehrdad Pirnia taking a selfie with his first-year class", r, "MSE 100, fall 2024", -3, 0.06, "snap--big", False)}{obj("graduation-cap", r, "phero__obj", -0.35, 0.04, -25)}{obj("light-bulb", r, "phero__obj phero__obj--2", -0.55, -0.05, 30)}</div></div>''')
    cards = ''.join(f'''<li><button type="button" class="flip" aria-pressed="false"><span class="flip__in"><span class="flip__face flip__front">{obj(o, r, "flip__obj", lazy=True)}<span class="course__code{" course__code--long" if len(c) > 7 else ""}">{c}</span><span class="course__t">{E(t)}</span><span class="course__y">{E(y)}</span></span>
<span class="flip__face flip__back"><span class="course__code">{c}</span><span class="course__d">{E(d)}</span></span></span></button></li>''' for c, t, y, d, o in COURSES)
    courses = sec('courses', 'white', f'<div class="container"><div class="head"><h2 class="heading">Courses</h2><p>Tap or hover a card to turn it over.</p></div><ul class="flips">{cards}</ul></div>', 'courses')
    tm = [m for m in JOUR['moments'] if m['kind'] == 'teaching' and m.get('photo')]
    room = ''.join(f'<li class="room">{snap(m["photo"], m["title"], r, tilt=(-3, 2, -2, 3)[i % 4], speed=(0.06, -0.08, 0.05, -0.04)[i % 4])}<h3>{E(m["title"])}</h3><p>{E(m["text"])}</p></li>' for i, m in enumerate(tm))
    classroom = sec('classroom', 'sky', f'<div class="container"><div class="head"><h2 class="heading">In the classroom</h2><p>Case days, games and guests that put first-year engineers in front of real problems.</p></div><ul class="rooms">{room}</ul></div>')
    book = sec('book', 'volt', f'''<div class="container book__grid"><div class="book3d" aria-hidden="true"><div class="book3d__in"><div class="book3d__front"><b>Engineering Economics</b><span>Financial Decision Making for Engineers</span><span class="book3d__by">Fraser, Jewkes, Pirnia, Schmitt</span></div><div class="book3d__spine"></div><div class="book3d__pages"></div></div></div>
<div><h2 class="heading">The textbook</h2><p class="lead">Co-author of Engineering Economics: Financial Decision Making for Engineers, Pearson Education Canada, sixth and seventh editions.</p></div></div>''')
    years = []
    for t in TALKS:
        if not years or years[-1][0] != t[0]:
            years.append((t[0], []))
        years[-1][1].append(t)
    talk = lambda t: f'<li class="talk">' + (f'<a href="{t[3]}">{E(t[1])}</a>' if len(t) > 3 else f'<span>{E(t[1])}</span>') + f'<span class="talk__v">{E(t[2])}</span></li>'
    talks = ''.join(f'<div class="year"><h3 class="year__h">{y}</h3><ul class="talks">{"".join(talk(t) for t in ts)}</ul></div>' for y, ts in years)
    tk = sec('talklist', 'white', f'<div class="container"><div class="head"><h2 class="heading">{len(TALKS)} talks</h2><p>Conference talks and invited seminars, newest first.</p></div>{talks}</div>', 'talks')
    return hero + courses + classroom + book + tk


page('teaching.html', 'Teaching and talks, Mehrdad Pirnia', 'Courses taught by Dr. Mehrdad Pirnia, his textbook, classroom events and his talks since 2009.', 'teaching', teaching)
print('built')
