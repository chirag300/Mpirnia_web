# mpirnia.com

Website of Dr. Mehrdad Pirnia, University of Waterloo. A static site: plain HTML, CSS and JavaScript, served by GitHub Pages.

The home page is a live research map. Dr. Pirnia is at the centre with the five research areas around him, each with a one-line description (`TAG` in `scripts/build.py`); these always show. Each area's projects, people and partners are laid out around it but hidden as faint dots. A soft spotlight follows the pointer and reveals whatever is under it (on a phone it sweeps down the map as you scroll), hovering an area sphere reveals all of its own, and the Show all details switch reveals everything. Anything revealed can be clicked for its details. On screens without room for every name, a face is captioned when it is nearest the spotlight or hovered.

## Editing

Every page is generated from the files in `data/`. Change the data, then rebuild:

```
python3 scripts/build.py
```

- `data/people.json`: team members (role, years, topic, research areas, photo).
- `data/publications.json`: every publication. The weekly update appends to it; you can also edit it by hand.
- Page text, research themes and the links between areas: `scripts/build.py`.

### Adding a photo

Save a square photo as `img/people/<name>.webp`, set `"photo": "<name>"` for that person in `data/people.json`, and rebuild. Nine people have no photo yet and show their initials.

## Publications update themselves

`.github/workflows/update-publications.yml` runs every Monday, and on demand from the Actions tab (Run workflow). It:

1. reads OpenAlex for Dr. Pirnia and for every person in `data/people.json`,
2. reads Dr. Pirnia's Google Scholar profile when Google allows it (Scholar often blocks automated reads; OpenAlex covers the rest),
3. adds anything new to `data/publications.json`, tagged "New from sync" for 90 days,
4. rebuilds the pages and commits the change, which republishes the site.

Papers with Dr. Pirnia go on the publications page and the research pages. A member's other papers show on their entry on the team page. If a member is matched to the wrong OpenAlex profile, add `"openalex": "A..."` (their OpenAlex author id) to that person in `data/people.json`.

## Publishing

Settings, Pages, Build and deployment: Source "Deploy from a branch", branch `main`, folder `/ (root)`. The site then lives at https://chirag300.github.io/Mpirnia_web/ (GitHub Pages needs the repository to be public, or a GitHub Pro account for a private one). To use mpirnia.com, enter it under Custom domain and point the domain's DNS at GitHub Pages.
